"""Rotina diária.

  python -m automacao.principal gerar --data 2027-01-04     # monta o post e manda a prévia
  python -m automacao.principal publicar --data 2027-01-04  # publica se aprovado

Com SIMULADO=1 (padrão) nada sai da máquina: os arquivos ficam em saida/<data>/.
"""
import argparse
import json
import sys
from datetime import datetime, timedelta, timezone

from . import config, simulado
from .calendario import pauta_do_dia
from .carrossel import montar
from .curadoria import escrever, faixa_preco
from .modelos import Produto

BRASILIA = timezone(timedelta(hours=-3))


def coletar_candidatos(pauta) -> list[Produto]:
    from . import mercadolivre, shopee
    vistos, candidatos = set(), []
    import time
    for b in pauta.buscas:
        time.sleep(2)  # a API da Shopee erra mais com pedidos seguidos
        for p in shopee.buscar(b.termo) + mercadolivre.buscar(b.termo):
            if p.link not in vistos:
                vistos.add(p.link)
                candidatos.append(p)
    return candidatos


def gerar(data: str, previa_real: bool = False) -> int:
    """previa_real: busca produtos de verdade e manda a prévia no Telegram, mesmo no modo simulado."""
    pauta = pauta_do_dia(data)
    if pauta is None:
        print(f"Sem post no calendário para {data}.")
        return 0
    if pauta.formato != "carrossel":
        print(f"{data} é dia de Reels ({pauta.tema}). Reels entram na fase 2; nada gerado hoje.")
        return 0

    pasta = config.SAIDA / data
    quantidade = 7 if pauta.tema.startswith("7 ") else 5
    if config.SIMULADO and not previa_real:
        candidatos = simulado.produtos(pauta, pasta / "fotos")
    else:
        candidatos = coletar_candidatos(pauta)
        print(f"{len(candidatos)} produtos encontrados nas buscas: {[b.termo for b in pauta.buscas]}")
    texto = escrever(pauta, candidatos, quantidade)

    itens = [{"nome": e.nome_curto, "beneficio": e.beneficio, "preco": faixa_preco(e.produto.preco),
              "imagem_url": e.produto.imagem_url, "link": e.produto.link, "loja": e.produto.loja,
              "pagina": e.produto.pagina}
             for e in texto.produtos]
    laminas = montar(pasta, texto.titulo_capa, itens, config.PERFIL)

    post = {"id": data, "tema": pauta.tema, "formato": pauta.formato, "legenda": texto.legenda,
            "produtos": itens, "laminas": [l.name for l in laminas]}
    (pasta / "post.json").write_text(json.dumps(post, ensure_ascii=False, indent=2), encoding="utf-8")
    (pasta / "legenda.txt").write_text(texto.legenda, encoding="utf-8")
    _pagina_de_links(pasta, pauta.tema, itens)
    _pagina_da_bio()

    if config.SIMULADO and not previa_real:
        print(f"[simulado] {len(laminas)} lâminas, legenda e página de links salvas em {pasta}")
        return 0
    if previa_real:
        from . import telegram
        telegram.avisar(f"PRÉVIA DE TESTE (não será publicada): {pauta.tema}")
        telegram.enviar_previa(data, laminas, texto.legenda)
        print("Prévia de teste enviada no Telegram.")
        return 0
    if config.EXIGIR_APROVACAO:
        from . import telegram
        telegram.enviar_previa(data, laminas, texto.legenda)
        print("Prévia enviada no Telegram.")
    return 0


def _pagina_de_links(pasta, tema: str, itens: list[dict]) -> None:
    """Página simples com os links do dia, para o link da bio."""
    linhas = "".join(f'<li><a href="{i["link"]}">{n}. {i["nome"]} ({i["preco"]})</a></li>'
                     for n, i in enumerate(itens, 1))
    (pasta / "index.html").write_text(
        f'<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
        f'<title>{tema}</title><h1>{tema}</h1><ol>{linhas}</ol>', encoding="utf-8")


def _pagina_da_bio() -> None:
    """saida/index.html: os links dos últimos 15 posts, mais recente primeiro. É o link da bio."""
    blocos = []
    for arq in sorted(config.SAIDA.glob("*/post.json"), reverse=True)[:15]:
        post = json.loads(arq.read_text(encoding="utf-8"))
        links = "".join(f'<li><a href="{i["link"]}">{i["nome"]} ({i["preco"]})</a></li>' for i in post["produtos"])
        blocos.append(f"<h2>{post['tema']}</h2><ol>{links}</ol>")
    (config.SAIDA / "index.html").write_text(
        '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
        f'<title>Achados</title><h1>Links dos achados</h1>{"".join(blocos)}', encoding="utf-8")


def publicar(data: str) -> int:
    caminho = config.SAIDA / data / "post.json"
    if not caminho.exists():
        print(f"Nenhum post gerado para {data}.")
        return 0
    post = json.loads(caminho.read_text(encoding="utf-8"))
    if post.get("publicado"):
        print("Já publicado.")
        return 0
    if config.SIMULADO:
        print("[simulado] publicação pulada: nada é enviado ao Instagram no modo simulado.")
        return 0

    from . import instagram, publicacao_web, telegram
    if config.EXIGIR_APROVACAO:
        decisao = telegram.decisao(data)
        post["decisao"] = decisao
        if decisao != "aprovar":
            caminho.write_text(json.dumps(post, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"Sem aprovação ({decisao or 'sem resposta'}); não publiquei.")
            return 0
    urls = [publicacao_web.url(data, nome) for nome in post["laminas"]]
    post["publicado"] = instagram.publicar_carrossel(urls, post["legenda"])
    caminho.write_text(json.dumps(post, ensure_ascii=False, indent=2), encoding="utf-8")
    if config.EXIGIR_APROVACAO:
        telegram.avisar(f"Publicado no Instagram: {post['tema']}")
    print(f"Publicado: {post['publicado']}")
    return 0


def testar() -> int:
    """Confere as conexões já configuradas, sem publicar nada."""
    if config.TELEGRAM_TOKEN and config.TELEGRAM_CHAT_ID:
        from . import telegram
        telegram.avisar("Teste da automação @elagarimpa0: o Telegram está funcionando ✅")
        print("Telegram: mensagem de teste enviada.")
    else:
        print("Telegram: segredos ainda não configurados.")
    if config.IG_TOKEN and config.IG_USER_ID:
        from . import instagram
        try:
            c = instagram.conta()
            print(f"Instagram: token OK, conta @{c['username']} (id {c['id']}) via {c['base']}")
            print(f"Instagram: limite de publicação: {instagram.limite_publicacao()}")
        except RuntimeError as erro:
            print(f"Instagram: FALHOU. {erro}")
    else:
        print("Instagram: segredos ainda não configurados.")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("acao", choices=["gerar", "publicar", "testar", "previa"])
    ap.add_argument("--data", default=datetime.now(BRASILIA).strftime("%Y-%m-%d"))
    args = ap.parse_args()
    if args.acao == "testar":
        return testar()
    if args.acao == "previa":
        return gerar(args.data, previa_real=True)
    return gerar(args.data) if args.acao == "gerar" else publicar(args.data)


if __name__ == "__main__":
    sys.exit(main())

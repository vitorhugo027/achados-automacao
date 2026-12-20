import hashlib
import json

from automacao import config, principal, shopee
from automacao.calendario import pauta_do_dia
from automacao.curadoria import escolher, faixa_preco, nome_curto
from automacao.modelos import Produto


def test_faixa_preco():
    assert faixa_preco(18.9) == "menos de R$20"
    assert faixa_preco(250) == "cerca de R$250"


def test_nome_curto_limpa_titulo_de_marketplace():
    assert nome_curto("Kit 3 Organizador De Pia Banheiro Envio Imediato") == "Organizador de pia banheiro"


def test_assinatura_shopee(monkeypatch):
    monkeypatch.setattr(config, "SHOPEE_APP_ID", "123")
    monkeypatch.setattr(config, "SHOPEE_SECRET", "abc")
    cab = shopee._assinar('{"q":1}')
    ts = cab["Authorization"].split("Timestamp=")[1].split(",")[0]
    esperado = hashlib.sha256(f'123{ts}{{"q":1}}abc'.encode()).hexdigest()
    assert cab["Authorization"].endswith(f"Signature={esperado}")


def test_escolhe_um_por_tipo_e_ignora_nota_baixa():
    pauta = pauta_do_dia("2027-01-04")
    termos = [b.termo for b in pauta.buscas]
    cands = [Produto(f"P{t}{i}", 10, f"l{t}{i}", "", "shopee", vendas=100 * (i + 1), nota=4.8, busca=t)
             for t in termos for i in range(2)]
    cands.append(Produto("Ruim", 5, "ruim", "", "shopee", vendas=99999, nota=3.0, busca=termos[0]))
    escolhidos = escolher(pauta, cands, 5)
    assert [e.produto.busca for e in escolhidos] == termos
    assert all(e.produto.link != "ruim" for e in escolhidos)
    assert all(e.produto.nome.endswith("1") for e in escolhidos)  # o mais vendido de cada tipo


def test_gera_carrossel_simulado(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "SIMULADO", True)
    monkeypatch.setattr(config, "SAIDA", tmp_path)
    assert principal.gerar("2027-01-04") == 0
    post = json.loads((tmp_path / "2027-01-04" / "post.json").read_text())
    assert len(post["laminas"]) == 7  # capa + 5 produtos + final
    assert "#publi" in post["legenda"]
    assert "Links dos achados" in (tmp_path / "index.html").read_text()


def test_dia_de_reels_nao_gera(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "SIMULADO", True)
    monkeypatch.setattr(config, "SAIDA", tmp_path)
    assert principal.gerar("2027-01-05") == 0
    assert not (tmp_path / "2027-01-05").exists()


def test_telegram_so_vale_clique_do_dono(monkeypatch):
    from automacao import telegram
    monkeypatch.setattr(config, "TELEGRAM_CHAT_ID", "42")
    updates = [
        {"callback_query": {"id": "a", "from": {"id": 7}, "data": "aprovar:2027-01-04"}},
        {"callback_query": {"id": "b", "from": {"id": 42}, "data": "recusar:2027-01-04"}},
        {"callback_query": {"id": "c", "from": {"id": 42}, "data": "aprovar:2027-01-04"}},
        {"callback_query": {"id": "d", "from": {"id": 42}, "data": "aprovar:2027-01-09"}},
    ]
    monkeypatch.setattr(telegram, "_api", lambda metodo, **k: updates if metodo == "getUpdates" else True)
    assert telegram.decisao("2027-01-04") == "aprovar"
    assert telegram.decisao("2027-01-06") is None


def test_acha_video_no_html_da_pagina(monkeypatch):
    from automacao import video

    class Resp:
        status_code = 200
        text = ('"video_info_list":[{"url":"https:\\/\\/down-ws-br.vod.susercontent.com\\/api\\/v4\\/x.16000081.mp4"},'
                '{"url":"https://mms.vod.susercontent.com/api/v4/x.default.mp4"}] "https://outro.site/a.mp4"')
    monkeypatch.setattr(video.requests, "get", lambda *a, **k: Resp())
    assert video.url_do_video("https://shopee.com.br/product/1/2") == "https://mms.vod.susercontent.com/api/v4/x.default.mp4"

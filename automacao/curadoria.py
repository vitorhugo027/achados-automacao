"""Escolhe os produtos e monta a legenda por regras (sem custo de IA)."""
import re
from dataclasses import dataclass

from .modelos import Pauta, Produto

NOTA_MINIMA = 4.8  # só produtos perto das 5 estrelas
LIXO = re.compile(r"\b(kit|promo[çc][aã]o|oferta|original|novo|envio imediato|pronta entrega|frete gr[aá]tis|premium|atacado)\b", re.I)


@dataclass
class Escolhido:
    produto: Produto
    nome_curto: str
    beneficio: str


@dataclass
class TextoPost:
    titulo_capa: str
    produtos: list[Escolhido]
    legenda: str


def faixa_preco(preco: float) -> str:
    for teto in (10, 15, 20, 25, 30, 40, 50, 70, 100, 150, 200):
        if preco < teto:
            return f"menos de R${teto}"
    return f"cerca de R${round(preco)}"


def nome_curto(nome: str, max_palavras: int = 4) -> str:
    limpo = LIXO.sub(" ", re.sub(r"[\[\]()|/+\-–]", " ", nome))
    palavras = [p for p in limpo.split() if not re.fullmatch(r"\d+(un|pcs|pçs)?", p, re.I)]
    return " ".join(palavras[:max_palavras]).capitalize() or nome[:30]


def pontuacao(p: Produto) -> float:
    return p.vendas * p.nota + p.comissao * 1000


def escolher(pauta: Pauta, candidatos: list[Produto], quantidade: int) -> list[Escolhido]:
    bons = sorted([p for p in candidatos if not p.nota or p.nota >= NOTA_MINIMA], key=pontuacao, reverse=True)
    beneficios = {b.termo: b.beneficio for b in pauta.buscas}
    escolhidos, usados = [], set()
    # 1º: o melhor de cada termo de busca (um item por tipo)
    for b in pauta.buscas:
        for p in bons:
            if p.busca == b.termo and p.link not in usados:
                escolhidos.append(p); usados.add(p.link); break
    # 2º: completa com os melhores restantes
    for p in bons:
        if len(escolhidos) >= quantidade:
            break
        if p.link not in usados:
            escolhidos.append(p); usados.add(p.link)
    return [Escolhido(p, nome_curto(p.nome), beneficios.get(p.busca, "")) for p in escolhidos[:quantidade]]


def escrever(pauta: Pauta, candidatos: list[Produto], quantidade: int) -> TextoPost:
    escolhidos = escolher(pauta, candidatos, quantidade)
    if len(escolhidos) < quantidade:
        raise RuntimeError(f"Só achei {len(escolhidos)} produtos bons para '{pauta.tema}'")
    itens = []
    for n, e in enumerate(escolhidos, start=1):
        detalhe = f": {e.beneficio}" if e.beneficio else ""
        itens.append(f"{n}. {e.nome_curto}{detalhe} ({faixa_preco(e.produto.preco)})")
    legenda = (
        f"{pauta.gancho}\n\n" + "\n".join(itens) + "\n\n"
        "Salva pra não esquecer e comenta o número do seu favorito 💬\n"
        "Links na bio.\n\n"
        "#publi | contém links de afiliado\n\n" + " ".join(f"#{h}" for h in pauta.hashtags)
    )
    return TextoPost(pauta.tema, escolhidos, legenda)

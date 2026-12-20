"""Produtos do Mercado Livre vêm de uma lista mantida à mão (dados/produtos_mercadolivre.csv),
porque o programa de afiliados do ML não oferece API pública para gerar links."""
import csv
from .config import DADOS
from .modelos import Produto


def buscar(termo: str) -> list[Produto]:
    caminho = DADOS / "produtos_mercadolivre.csv"
    palavras = [p for p in termo.lower().split() if len(p) > 2]
    achados = []
    with open(caminho, encoding="utf-8") as f:
        for linha in csv.DictReader(f):
            texto = f"{linha['nome']} {linha['tags']}".lower()
            if any(p in texto for p in palavras):
                achados.append(Produto(linha["nome"], float(linha["preco"]), linha["link_afiliado"],
                                       linha["imagem_url"], "mercadolivre", busca=termo))
    return achados

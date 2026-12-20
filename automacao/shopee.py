"""Busca de produtos pela Open API de afiliados da Shopee (GraphQL).

O formato da assinatura e os campos seguem a documentação do painel de afiliados.
Confirme os nomes dos campos com as suas credenciais na primeira execução real.
"""
import hashlib
import json
import time

import requests

from . import config
from .modelos import Produto

CONSULTA = """
query Busca($keyword: String, $sortType: Int, $limit: Int) {
  productOfferV2(keyword: $keyword, sortType: $sortType, page: 1, limit: $limit) {
    nodes { productName priceMin commissionRate imageUrl offerLink ratingStar sales }
  }
}
"""
ORDEM_MAIS_VENDIDOS = 2


def _assinar(corpo: str) -> dict:
    ts = str(int(time.time()))
    base = f"{config.SHOPEE_APP_ID}{ts}{corpo}{config.SHOPEE_SECRET}"
    assinatura = hashlib.sha256(base.encode()).hexdigest()
    return {
        "Authorization": f"SHA256 Credential={config.SHOPEE_APP_ID}, Timestamp={ts}, Signature={assinatura}",
        "Content-Type": "application/json",
    }


def buscar(termo: str, limite: int = 15) -> list[Produto]:
    corpo = json.dumps({
        "query": CONSULTA,
        "variables": {"keyword": termo, "sortType": ORDEM_MAIS_VENDIDOS, "limit": limite},
    }, separators=(",", ":"))
    r = requests.post(config.SHOPEE_ENDPOINT, data=corpo, headers=_assinar(corpo), timeout=30)
    r.raise_for_status()
    dados = r.json()
    if dados.get("errors"):
        raise RuntimeError(f"Shopee respondeu com erro: {dados['errors']}")
    produtos = []
    for n in dados["data"]["productOfferV2"]["nodes"]:
        produtos.append(Produto(
            nome=n["productName"],
            preco=float(n["priceMin"]),
            link=n["offerLink"],
            imagem_url=n["imageUrl"],
            loja="shopee",
            vendas=int(n.get("sales") or 0),
            nota=float(n.get("ratingStar") or 0),
            comissao=float(n.get("commissionRate") or 0),
            busca=termo,
        ))
    return produtos

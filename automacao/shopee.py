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

# Argumentos escritos direto na consulta: a API da Shopee responde "System Error" (10000)
# com frequência quando recebe "variables".
CONSULTA = (
    "{ productOfferV2(keyword: %s, sortType: %d, page: 1, limit: %d) "
    "{ nodes { itemId shopId productName priceMin commissionRate imageUrl offerLink ratingStar sales } } }"
)
ORDEM_MAIS_VENDIDOS = 2
ERROS_TEMPORARIOS = {10000, 10030}


def _assinar(corpo: str) -> dict:
    ts = str(int(time.time()))
    base = f"{config.SHOPEE_APP_ID}{ts}{corpo}{config.SHOPEE_SECRET}"
    assinatura = hashlib.sha256(base.encode()).hexdigest()
    return {
        "Authorization": f"SHA256 Credential={config.SHOPEE_APP_ID}, Timestamp={ts}, Signature={assinatura}",
        "Content-Type": "application/json",
    }


def _consultar(termo: str, limite: int, tentativas: int = 5) -> list[dict]:
    consulta = CONSULTA % (json.dumps(termo, ensure_ascii=False), ORDEM_MAIS_VENDIDOS, limite)
    for tentativa in range(1, tentativas + 1):
        corpo = json.dumps({"query": consulta}, separators=(",", ":"), ensure_ascii=False)
        r = requests.post(config.SHOPEE_ENDPOINT, data=corpo.encode(), headers=_assinar(corpo), timeout=30)
        r.raise_for_status()
        dados = r.json()
        nos = ((dados.get("data") or {}).get("productOfferV2") or {}).get("nodes")
        if nos is not None:
            return nos
        erros = dados.get("errors") or []
        codigos = {(e.get("extensions") or {}).get("code") for e in erros}
        if codigos & ERROS_TEMPORARIOS and tentativa < tentativas:
            time.sleep(4 * tentativa)
            continue
        raise RuntimeError(f"Shopee respondeu com erro para '{termo}': {erros}")
    return []


def buscar(termo: str, limite: int = 15) -> list[Produto]:
    try:
        nos = _consultar(termo, limite)
    except RuntimeError as erro:
        print(erro)  # um termo com erro não derruba o post inteiro
        return []
    produtos = []
    for n in nos:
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
            pagina=f"https://shopee.com.br/product/{n['shopId']}/{n['itemId']}" if n.get("itemId") else "",
        ))
    return produtos

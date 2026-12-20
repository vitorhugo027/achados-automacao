"""Testa de onde dá para pegar vídeos de um produto da Shopee (anúncio e avaliações)."""
import json
import sys

import requests

SHOP, ITEM = sys.argv[1], sys.argv[2]
CAB = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
    "Accept": "application/json", "Referer": f"https://shopee.com.br/product/{SHOP}/{ITEM}",
    "X-API-SOURCE": "pc", "X-Requested-With": "XMLHttpRequest", "X-Shopee-Language": "pt-BR",
}
URLS = {
    "item_get": f"https://shopee.com.br/api/v4/item/get?itemid={ITEM}&shopid={SHOP}",
    "pdp_get_pc": f"https://shopee.com.br/api/v4/pdp/get_pc?item_id={ITEM}&shop_id={SHOP}",
    "avaliacoes": f"https://shopee.com.br/api/v2/item/get_ratings?itemid={ITEM}&shopid={SHOP}&type=0&filter=3&limit=20&offset=0",
    "pagina": f"https://shopee.com.br/product/{SHOP}/{ITEM}",
}
for nome, url in URLS.items():
    try:
        r = requests.get(url, headers=CAB, timeout=30)
        texto = r.text
        mp4 = texto.count(".mp4")
        print(f"{nome}: HTTP {r.status_code}, {len(texto)} bytes, '.mp4' aparece {mp4}x, início: {texto[:160]!r}")
    except Exception as e:
        print(f"{nome}: falhou {e}")

"""Lista os campos que a API de afiliados da Shopee oferece para cada produto (procura campos de vídeo)."""
import hashlib
import json
import os
import time

import requests

APP, SEGREDO = os.environ["SHOPEE_APP_ID"], os.environ["SHOPEE_SECRET"]
for tipo in ("ProductOfferV2", "ProductOfferConnectionV2"):
    corpo = json.dumps({"query": '{ __type(name: "%s") { fields { name type { name kind ofType { name } } } } }' % tipo},
                       separators=(",", ":"))
    ts = str(int(time.time()))
    assinatura = hashlib.sha256(f"{APP}{ts}{corpo}{SEGREDO}".encode()).hexdigest()
    r = requests.post("https://open-api.affiliate.shopee.com.br/graphql", data=corpo, timeout=30, headers={
        "Authorization": f"SHA256 Credential={APP}, Timestamp={ts}, Signature={assinatura}",
        "Content-Type": "application/json"})
    print("CAMPOS", tipo, r.status_code, r.text[:3000])

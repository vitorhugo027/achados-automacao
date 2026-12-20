"""Publicação pela API oficial do Instagram (conta profissional)."""
import time

import requests

from . import config

# O token pode vir do login do Instagram (graph.instagram.com) ou do login do Facebook /
# usuário do sistema (graph.facebook.com). Descobrimos qual funciona na primeira chamada.
HOSTS = ["https://graph.instagram.com/v24.0", "https://graph.facebook.com/v24.0"]
_base: str | None = None


def conta() -> dict:
    """Confere o token e devolve {'base', 'username', 'id'} da conta que ele controla."""
    global _base
    erros = []
    for host in ([config.IG_API] if config.IG_API not in HOSTS else []) + HOSTS:
        r = requests.get(f"{host}/{config.IG_USER_ID}", timeout=30,
                         params={"fields": "id,username", "access_token": config.IG_TOKEN})
        if r.ok and r.json().get("username"):
            _base = host
            return {"base": host, **r.json()}
        erros.append(f"{host}: {r.status_code} {r.text[:200]}")
    raise RuntimeError("Token do Instagram não funcionou:\n" + "\n".join(erros))


def _api() -> str:
    return _base or conta()["base"]


def limite_publicacao() -> dict:
    r = requests.get(f"{_api()}/{config.IG_USER_ID}/content_publishing_limit", timeout=30,
                     params={"fields": "quota_usage,config", "access_token": config.IG_TOKEN})
    return r.json()


def _post(caminho: str, **params) -> dict:
    params["access_token"] = config.IG_TOKEN
    r = requests.post(f"{_api()}/{caminho}", data=params, timeout=60)
    if r.status_code >= 400:
        raise RuntimeError(f"Instagram recusou {caminho}: {r.text}")
    return r.json()


def _esperar(container_id: str, limite_s: int = 300) -> None:
    inicio = time.time()
    while time.time() - inicio < limite_s:
        r = requests.get(f"{_api()}/{container_id}",
                         params={"fields": "status_code", "access_token": config.IG_TOKEN}, timeout=30)
        status = r.json().get("status_code")
        if status == "FINISHED":
            return
        if status == "ERROR":
            raise RuntimeError(f"Instagram não processou a mídia {container_id}: {r.text}")
        time.sleep(10)
    raise TimeoutError(f"Mídia {container_id} não ficou pronta em {limite_s}s")


def publicar_carrossel(urls: list[str], legenda: str) -> str:
    filhos = []
    for url in urls[:10]:  # limite da API: 10 itens
        tipo = {"media_type": "VIDEO", "video_url": url} if url.endswith(".mp4") else {"image_url": url}
        filhos.append(_post(f"{config.IG_USER_ID}/media", is_carousel_item="true", **tipo)["id"])
    for f in filhos:
        _esperar(f)
    pai = _post(f"{config.IG_USER_ID}/media", media_type="CAROUSEL", children=",".join(filhos), caption=legenda)["id"]
    _esperar(pai)
    return _post(f"{config.IG_USER_ID}/media_publish", creation_id=pai)["id"]


def publicar_reels(url_video: str, legenda: str, url_capa: str | None = None) -> str:
    extra = {"cover_url": url_capa} if url_capa else {}
    c = _post(f"{config.IG_USER_ID}/media", media_type="REELS", video_url=url_video, caption=legenda, **extra)["id"]
    _esperar(c)
    return _post(f"{config.IG_USER_ID}/media_publish", creation_id=c)["id"]

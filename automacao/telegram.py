"""Aprovação pelo Telegram (grátis). O bot manda a prévia com botões e lê a resposta por polling,
então não precisa de servidor."""
import json
from pathlib import Path

import requests

from . import config


def _api(metodo: str, **kwargs) -> dict:
    r = requests.post(f"https://api.telegram.org/bot{config.TELEGRAM_TOKEN}/{metodo}", timeout=60, **kwargs)
    dados = r.json()
    if not dados.get("ok"):
        raise RuntimeError(f"Telegram recusou {metodo}: {dados}")
    return dados["result"]


def enviar_previa(post_id: str, laminas: list[Path], legenda: str) -> None:
    for inicio in range(0, len(laminas), 10):  # álbum de até 10 fotos
        lote = laminas[inicio:inicio + 10]
        arquivos = {f"f{i}": open(c, "rb") for i, c in enumerate(lote)}
        midia = [{"type": "video" if c.suffix == ".mp4" else "photo", "media": f"attach://f{i}"}
                 for i, c in enumerate(lote)]
        _api("sendMediaGroup", data={"chat_id": config.TELEGRAM_CHAT_ID, "media": json.dumps(midia)}, files=arquivos)
    teclado = {"inline_keyboard": [[
        {"text": "✅ Aprovar", "callback_data": f"aprovar:{post_id}"},
        {"text": "❌ Recusar", "callback_data": f"recusar:{post_id}"},
    ]]}
    _api("sendMessage", data={"chat_id": config.TELEGRAM_CHAT_ID, "text": legenda[:4000],
                              "reply_markup": json.dumps(teclado)})


def decisao(post_id: str) -> str | None:
    """Lê os cliques recentes e devolve a última decisão sobre o post: 'aprovar', 'recusar' ou None."""
    resultado = None
    for upd in _api("getUpdates", data={"allowed_updates": json.dumps(["callback_query"])}):
        cq = upd.get("callback_query")
        if not cq or str(cq["from"]["id"]) != str(config.TELEGRAM_CHAT_ID):
            continue  # só vale clique do dono
        acao, _, pid = cq.get("data", "").partition(":")
        if pid == post_id and acao in ("aprovar", "recusar"):
            resultado = acao
            try:
                _api("answerCallbackQuery", data={"callback_query_id": cq["id"], "text": "Recebido!"})
            except RuntimeError:
                pass  # clique antigo já expirou; a decisão continua valendo
    return resultado


def avisar(texto: str) -> None:
    _api("sendMessage", data={"chat_id": config.TELEGRAM_CHAT_ID, "text": texto})

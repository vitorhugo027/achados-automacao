"""Configuração lida de variáveis de ambiente (segredos do GitHub Actions)."""
import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DADOS = RAIZ / "dados"
SAIDA = RAIZ / "saida"


def env(nome: str, padrao: str | None = None) -> str | None:
    valor = os.environ.get(nome)
    return valor if valor else padrao


# Modo simulado: não chama nenhuma API externa e não publica nada.
SIMULADO = env("SIMULADO", "1") == "1"
PERFIL = env("PERFIL", "@elagarimpa0")

# Shopee (programa de afiliados -> Open API, grátis)
SHOPEE_APP_ID = env("SHOPEE_APP_ID")
SHOPEE_SECRET = env("SHOPEE_SECRET")
SHOPEE_ENDPOINT = env("SHOPEE_ENDPOINT", "https://open-api.affiliate.shopee.com.br/graphql")

# Instagram (Instagram API com login do Instagram, grátis)
IG_USER_ID = env("IG_USER_ID")
IG_TOKEN = env("IG_TOKEN")
IG_API = env("IG_API", "https://graph.instagram.com/v24.0")  # detectado automaticamente em instagram.conta()

# Imagens públicas: GitHub Pages deste repositório (grátis em repositório público).
# Ex.: https://seuusuario.github.io/achados
URL_PUBLICA = env("URL_PUBLICA")

# Aprovação pelo Telegram (grátis)
TELEGRAM_TOKEN = env("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = env("TELEGRAM_CHAT_ID")
EXIGIR_APROVACAO = env("EXIGIR_APROVACAO", "1") == "1"

# Clipes com IA grátis (Hugging Face). Se falhar, usa a foto animada.
VIDEO_IA = env("VIDEO_IA", "0") == "1"

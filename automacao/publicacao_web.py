"""As imagens ficam públicas pelo GitHub Pages do próprio repositório (grátis).
O workflow faz commit de saida/<data>/ e o Pages serve em URL_PUBLICA/saida/<data>/..."""
from . import config


def url(data: str, arquivo: str) -> str:
    return f"{config.URL_PUBLICA.rstrip('/')}/saida/{data}/{arquivo}"

"""Produtos de mentira para testar o fluxo inteiro sem nenhuma conta conectada."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .modelos import Pauta, Produto

CORES = [(186, 220, 230), (240, 210, 190), (210, 230, 200), (230, 205, 230), (245, 230, 180)]
FONTE = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def produtos(pauta: Pauta, pasta: Path) -> list[Produto]:
    pasta.mkdir(parents=True, exist_ok=True)
    fonte = ImageFont.truetype(FONTE, 54) if Path(FONTE).exists() else ImageFont.load_default(54)
    lista = []
    termos = [b.termo for b in pauta.buscas] or ["achado"]
    for i in range(8):
        termo = termos[i % len(termos)]
        img = Image.new("RGB", (900, 900), CORES[i % len(CORES)])
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((200, 200, 700, 700), radius=60, outline=(80, 80, 80), width=8)
        d.text((450, 450), f"FOTO {i + 1}", font=fonte, fill=(80, 80, 80), anchor="mm")
        caminho = pasta / f"produto_{i + 1}.jpg"
        img.save(caminho, "JPEG", quality=85)
        nome = f"{termo.title()} Premium Kit Envio Imediato"
        lista.append(Produto(nome, 12.9 + 4 * i, f"https://exemplo.invalid/{i}", str(caminho), "shopee",
                             vendas=1000 - 50 * i, nota=4.8, busca=termo))
    return lista

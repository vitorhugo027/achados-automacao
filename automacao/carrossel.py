"""Monta as lâminas do carrossel (1080x1350) com a identidade visual do perfil."""
from io import BytesIO
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont, ImageOps

LARGURA, ALTURA = 1080, 1350
FUNDO = (250, 246, 240)
TINTA = (34, 34, 34)
DESTAQUE = (238, 77, 45)  # laranja de "achado"
SUAVE = (110, 110, 110)

FONTES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]
FONTES_REG = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
]


def _fonte(tamanho: int, negrito: bool = True):
    for caminho in (FONTES if negrito else FONTES_REG):
        if Path(caminho).exists():
            return ImageFont.truetype(caminho, tamanho)
    return ImageFont.load_default(tamanho)


def _quebrar(draw, texto: str, fonte, largura_max: int) -> list[str]:
    linhas, atual = [], ""
    for palavra in texto.split():
        tentativa = f"{atual} {palavra}".strip()
        if draw.textlength(tentativa, font=fonte) <= largura_max:
            atual = tentativa
        else:
            if atual:
                linhas.append(atual)
            atual = palavra
    if atual:
        linhas.append(atual)
    return linhas


def _texto_centralizado(draw, y: int, texto: str, fonte, cor, largura_max=940, espaco=1.2) -> int:
    for linha in _quebrar(draw, texto, fonte, largura_max):
        w = draw.textlength(linha, font=fonte)
        draw.text(((LARGURA - w) / 2, y), linha, font=fonte, fill=cor)
        y += int(fonte.size * espaco)
    return y


def baixar_imagem(url: str) -> Image.Image:
    if url.startswith("file://") or Path(url).exists():
        return Image.open(url.removeprefix("file://")).convert("RGB")
    r = requests.get(url, timeout=30)
    r.raise_for_status()
    return Image.open(BytesIO(r.content)).convert("RGB")


def capa(titulo: str, fotos: list[Image.Image], perfil: str) -> Image.Image:
    img = Image.new("RGB", (LARGURA, ALTURA), FUNDO)
    d = ImageDraw.Draw(img)
    # mosaico com até 4 fotos dos produtos
    lado = 470
    posicoes = [(60, 520), (550, 520), (60, 820), (550, 820)]
    for foto, (x, y) in zip(fotos[:4], posicoes):
        miniatura = ImageOps.fit(foto, (lado, 280))
        img.paste(miniatura, (x, y))
    d.rounded_rectangle((60, 90, 1020, 140), radius=25, fill=DESTAQUE)
    _texto_centralizado(d, 97, "ACHADOS QUE FACILITAM A ROTINA", _fonte(30), (255, 255, 255))
    _texto_centralizado(d, 190, titulo.upper(), _fonte(84), TINTA, espaco=1.12)
    _texto_centralizado(d, 1160, "salva pra não esquecer  →", _fonte(40), DESTAQUE)
    _texto_centralizado(d, 1260, perfil, _fonte(28, False), SUAVE)
    return img


def lamina_produto(numero: int, nome: str, beneficio: str, preco: str, foto: Image.Image) -> Image.Image:
    img = Image.new("RGB", (LARGURA, ALTURA), FUNDO)
    d = ImageDraw.Draw(img)
    img.paste(ImageOps.fit(foto, (960, 860)), (60, 60))
    d.ellipse((90, 90, 210, 210), fill=DESTAQUE)
    num = str(numero)
    f = _fonte(70)
    d.text((150 - d.textlength(num, font=f) / 2, 105), num, font=f, fill=(255, 255, 255))
    y = _texto_centralizado(d, 960, nome, _fonte(64), TINTA)
    y = _texto_centralizado(d, y + 10, beneficio, _fonte(40, False), SUAVE)
    d.rounded_rectangle((340, 1200, 740, 1280), radius=40, fill=TINTA)
    _texto_centralizado(d, 1215, preco, _fonte(40), (255, 255, 255))
    return img


def final(perfil: str) -> Image.Image:
    img = Image.new("RGB", (LARGURA, ALTURA), DESTAQUE)
    d = ImageDraw.Draw(img)
    y = _texto_centralizado(d, 420, "Qual você levaria?", _fonte(96), (255, 255, 255))
    y = _texto_centralizado(d, y + 30, "Comenta o número que eu te mando o link no direct", _fonte(48, False), (255, 255, 255))
    _texto_centralizado(d, y + 120, "links também na bio", _fonte(40), TINTA)
    _texto_centralizado(d, 1240, perfil, _fonte(30, False), (255, 255, 255))
    return img


def montar(pasta: Path, titulo: str, itens: list[dict], perfil: str, com_video: bool = True) -> list[Path]:
    """itens: [{nome, beneficio, preco, imagem_url, video?}] -> salva as lâminas e devolve os caminhos.
    Capa em arte (foto), depois um vídeo por produto: o vídeo enviado por você (item['video'])
    ou, se não houver, a foto do produto animada."""
    from . import video
    pasta.mkdir(parents=True, exist_ok=True)
    fotos = [baixar_imagem(i["imagem_url"]) for i in itens]
    capa(titulo, fotos, perfil).save(pasta / "lamina_01.jpg", "JPEG", quality=90)
    caminhos = [pasta / "lamina_01.jpg"]
    temporarios = pasta / "temporarios"
    temporarios.mkdir(exist_ok=True)
    for n, (item, foto) in enumerate(zip(itens, fotos), start=1):
        destino = pasta / f"lamina_{n + 1:02d}"
        if not com_video:
            lamina_produto(n, item["nome"], item["beneficio"], item["preco"], foto).save(
                destino.with_suffix(".jpg"), "JPEG", quality=90)  # a API do Instagram aceita só JPEG
            caminhos.append(destino.with_suffix(".jpg"))
            continue
        fonte = Path(item["video"]) if item.get("video") else None
        if fonte is None or not fonte.exists():
            foto.save(temporarios / f"foto_{n}.jpg", "JPEG", quality=95)
            from . import config
            if config.VIDEO_IA:
                from . import ia_video
                fonte = ia_video.gerar(temporarios / f"foto_{n}.jpg", temporarios / f"ia_{n}.mp4")
        if fonte is None or not fonte.exists():
            fonte = video.video_da_foto(temporarios / f"foto_{n}.jpg", temporarios / f"animada_{n}.mp4")
        arte = video.sobreposicao_produto(n, item["nome"], item["beneficio"], item["preco"])
        caminhos.append(video.montar_lamina(fonte, arte, destino.with_suffix(".mp4")))
    fim = pasta / f"lamina_{len(itens) + 2:02d}.jpg"
    final(perfil).save(fim, "JPEG", quality=90)
    caminhos.append(fim)
    return caminhos

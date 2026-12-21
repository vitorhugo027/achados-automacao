"""Lâminas em vídeo (1080x1350, até 12 s, sem áudio original) com o texto do achado por cima.
O vídeo vem de um arquivo enviado por você ou, se não houver, da foto do produto animada."""
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw

from . import carrossel as c

LARGURA, ALTURA = c.LARGURA, c.ALTURA
DURACAO = 12


def video_da_foto(foto: Path, saida: Path, segundos: int = 8) -> Path:
    """Transforma a foto do produto num vídeo curto com zoom lento (efeito Ken Burns)."""
    quadros = segundos * 30
    filtro = (f"scale={LARGURA * 2}:{ALTURA * 2}:force_original_aspect_ratio=increase,crop={LARGURA * 2}:{ALTURA * 2},"
              f"zoompan=z='min(zoom+0.0009,1.22)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={quadros}"
              f":s={LARGURA}x{ALTURA}:fps=30")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", str(foto), "-vf", filtro,
                    "-t", str(segundos), "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", str(saida)],
                   check=True)
    return saida


def _gradiente(img: Image.Image, y0: int, y1: int, subir: bool) -> None:
    d = ImageDraw.Draw(img)
    for y in range(y0, y1):
        t = (y - y0) / (y1 - y0)
        alfa = int(200 * ((1 - t) if subir else t))
        d.line([(0, y), (LARGURA, y)], fill=(0, 0, 0, alfa))


def sobreposicao_produto(numero: int, nome: str, beneficio: str, preco: str) -> Image.Image:
    img = Image.new("RGBA", (LARGURA, ALTURA), (0, 0, 0, 0))
    _gradiente(img, 900, ALTURA, subir=False)
    d = ImageDraw.Draw(img)
    d.ellipse((50, 50, 170, 170), fill=c.DESTAQUE)
    f = c._fonte(70)
    d.text((110, 110), str(numero), font=f, fill="white", anchor="mm")
    y = 1030
    for linha in c._quebrar(d, nome, c._fonte(62), 960):
        d.text((60, y), linha, font=c._fonte(62), fill="white")
        y += 72
    if beneficio:
        d.text((60, y + 4), beneficio, font=c._fonte(38, False), fill=(235, 235, 235))
    d.rounded_rectangle((60, 1235, 420, 1305), radius=35, fill=c.DESTAQUE)
    d.text((240, 1270), preco, font=c._fonte(36), fill="white", anchor="mm")
    return img


def sobreposicao_capa(titulo: str, perfil: str) -> Image.Image:
    img = Image.new("RGBA", (LARGURA, ALTURA), (0, 0, 0, 0))
    _gradiente(img, 0, 640, subir=True)
    _gradiente(img, 1050, ALTURA, subir=False)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((60, 70, 1020, 120), radius=25, fill=c.DESTAQUE)
    d.text((540, 95), "ACHADOS QUE FACILITAM A ROTINA", font=c._fonte(30), fill="white", anchor="mm")
    y = 170
    for linha in c._quebrar(d, titulo.upper(), c._fonte(88), 960):
        w = d.textlength(linha, font=c._fonte(88))
        d.text(((LARGURA - w) / 2, y), linha, font=c._fonte(88), fill="white")
        y += 100
    d.text((540, 1230), "arrasta pro lado  →", font=c._fonte(44), fill="white", anchor="mm")
    d.text((540, 1295), perfil, font=c._fonte(30, False), fill=(230, 230, 230), anchor="mm")
    return img


def montar_lamina(video: Path, sobreposicao: Image.Image, saida: Path, inicio: float = 0.0) -> Path:
    """Corta o vídeo em 4:5, limita a DURACAO, tira o áudio original e põe a arte por cima."""
    arte = saida.with_suffix(".png")
    sobreposicao.save(arte)
    filtro = (f"[0:v]scale={LARGURA}:{ALTURA}:force_original_aspect_ratio=increase,"
              f"crop={LARGURA}:{ALTURA},fps=30,setsar=1[v];[v][1:v]overlay=0:0,format=yuv420p[out]")
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-ss", str(inicio), "-t", str(DURACAO), "-i", str(video),
        "-i", str(arte), "-f", "lavfi", "-t", str(DURACAO), "-i", "anullsrc=r=44100:cl=stereo",
        "-filter_complex", filtro, "-map", "[out]", "-map", "2:a", "-shortest",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-profile:v", "high",
        "-c:a", "aac", "-b:a", "64k", "-movflags", "+faststart", str(saida),
    ], check=True)
    arte.unlink()
    return saida

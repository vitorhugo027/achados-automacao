"""Clipe curto gerado por IA a partir da foto do produto, usando espaços gratuitos do Hugging Face.

Sem conta e sem custo: usa a cota grátis diária dos espaços (ZeroGPU). Se a cota acabar ou a fila
estiver cheia, devolve None e a lâmina cai para a foto animada.
"""
import os
import shutil
import time
from pathlib import Path

ESPACOS = [
    ("zerogpu-aoti/wan2-2-fp8da-aoti-faster", "/generate_video"),
    ("multimodalart/wan2-1-fast", "/generate_video"),
    ("Lightricks/ltx-video-distilled", "/image_to_video"),
]
PROMPT = ("Realistic lifestyle commercial shot: a woman's hands naturally using the product shown in the image "
          "in a bright, clean, modern kitchen. Smooth natural motion, soft daylight, shallow depth of field, "
          "aesthetic, satisfying, high quality.")
NEGATIVO = "text, watermark, logo, blurry, distorted hands, extra fingers, low quality, static, jittery"

_esgotados: set[str] = set()


def _achar_mp4(resultado) -> str | None:
    if isinstance(resultado, str) and resultado.endswith(".mp4"):
        return resultado
    if isinstance(resultado, dict):
        for v in resultado.values():
            achado = _achar_mp4(v)
            if achado:
                return achado
    if isinstance(resultado, (list, tuple)):
        for v in resultado:
            achado = _achar_mp4(v)
            if achado:
                return achado
    return None


def gerar(foto: Path, saida: Path, descricao: str = "") -> Path | None:
    try:
        from gradio_client import Client, handle_file
    except ImportError:
        print("IA: gradio_client não instalado")
        return None
    prompt = PROMPT + (f" Product: {descricao}." if descricao else "")
    for espaco, rota in ESPACOS:
        if espaco in _esgotados:
            continue
        inicio = time.time()
        try:
            cliente = Client(espaco, verbose=False, token=os.environ.get("HF_TOKEN") or None)
            if rota == "/image_to_video":
                resultado = cliente.predict(prompt=prompt, negative_prompt=NEGATIVO,
                                            input_image_filepath=handle_file(str(foto)), api_name=rota)
            else:
                resultado = cliente.predict(input_image=handle_file(str(foto)), prompt=prompt,
                                            negative_prompt=NEGATIVO, api_name=rota)
            caminho = _achar_mp4(resultado)
            if caminho:
                shutil.copy(caminho, saida)
                print(f"IA: clipe gerado em {espaco} ({time.time() - inicio:.0f}s)")
                return saida
            print(f"IA: {espaco} respondeu sem vídeo: {str(resultado)[:200]}")
        except Exception as erro:
            texto = str(erro)
            print(f"IA: {espaco} falhou ({time.time() - inicio:.0f}s): {type(erro).__name__}: {texto[:250]}")
            if "quota" in texto.lower() or "exceeded" in texto.lower():
                _esgotados.add(espaco)
    return None

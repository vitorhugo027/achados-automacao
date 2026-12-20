import csv
from .config import DADOS
from .modelos import Busca, Pauta


def pauta_do_dia(data: str) -> Pauta | None:
    with open(DADOS / "calendario.csv", encoding="utf-8") as f:
        for linha in csv.DictReader(f):
            if linha["data"] != data:
                continue
            buscas = []
            for item in linha["buscas"].split("|"):
                termo, _, beneficio = item.partition(":")
                if termo.strip():
                    buscas.append(Busca(termo.strip(), beneficio.strip()))
            return Pauta(linha["data"], linha["formato"], linha["pilar"], linha["tema"],
                         linha["gancho"], buscas, linha["hashtags"].split())
    return None

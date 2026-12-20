from dataclasses import dataclass, asdict, field


@dataclass
class Produto:
    nome: str
    preco: float
    link: str            # link de afiliado
    imagem_url: str
    loja: str            # "shopee" ou "mercadolivre"
    vendas: int = 0
    nota: float = 0.0
    comissao: float = 0.0
    busca: str = ""      # termo de busca que trouxe o produto
    pagina: str = ""     # página do produto (para achar o vídeo do anúncio)

    def dict(self):
        return asdict(self)


@dataclass
class Busca:
    termo: str
    beneficio: str = ""


@dataclass
class Pauta:
    data: str
    formato: str
    pilar: str
    tema: str
    gancho: str = ""
    buscas: list[Busca] = field(default_factory=list)
    hashtags: list[str] = field(default_factory=list)

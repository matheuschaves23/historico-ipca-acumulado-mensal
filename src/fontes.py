from abc import ABC, abstractmethod

import pandas as pd
import requests

from exceptions import ErroExtracao
from utils.decorators import retry

from datetime import date

URL_MESES = "https://servicodados.ibge.gov.br/api/v3/agregados/7060/periodos"
URL_VALORES = "https://apisidra.ibge.gov.br/values"

# Códigos das variáveis da Tabela 7060 no SIDRA
VARIAVEIS = {
    "63": "Variação mensal",
    "69": "Variação acumulada no ano",
    "2265": "Variação acumulada em 12 meses",
    "66": "Peso mensal",
}

COLUNAS = {"D3N": "mes", "D2N": "variavel", "D4N": "categoria", "V": "valor"}


class Fonte(ABC):
    """Estratégia de leitura dos dados brutos (padrão Strategy)."""

    @abstractmethod
    def ler(self) -> pd.DataFrame:
        """Retorna os dados brutos com as colunas: mes, variavel, categoria, valor."""


class FonteAPI(Fonte):
    """Lê a Tabela 7060 direto da API do SIDRA (IBGE)."""

    def __init__(self, anos: int = 3, meses_por_consulta: int = 12, hoje: date | None = None):
        self.anos = anos
        self.meses_por_consulta = meses_por_consulta
        self.hoje = hoje or date.today()

    @retry(tentativas=3, intervalo=5, excecoes=(requests.RequestException,))
    def _baixar_json(self, url: str):
        resposta = requests.get(url, timeout=60)
        resposta.raise_for_status()
        return resposta.json()

    def _listar_meses(self) -> list[str]:
        dados = self._baixar_json(URL_MESES)
        primeiro_ano = self.hoje.year - (self.anos - 1)
        meses = sorted(mes["id"] for mes in dados if int(mes["id"][:4]) >= primeiro_ano)
        if not meses:
            raise ErroExtracao(f"A API não tem dados a partir de {primeiro_ano}.")
        return meses

    def ler(self) -> pd.DataFrame:
        try:
            meses = self._listar_meses()
            registros = []
            for codigo, nome in VARIAVEIS.items():
                print(f"  Baixando {nome}...")
                for inicio in range(0, len(meses), self.meses_por_consulta):
                    lote = meses[inicio : inicio + self.meses_por_consulta]
                    url = (
                        f"{URL_VALORES}/t/7060/n1/all/v/{codigo}"
                        f"/p/{','.join(lote)}/c315/all/h/n"
                    )
                    registros.extend(self._baixar_json(url))
        except requests.RequestException as erro:
            raise ErroExtracao(f"Não foi possível acessar a API do IBGE: {erro}") from erro

        dados = pd.DataFrame(registros).rename(columns=COLUNAS)
        return dados[list(COLUNAS.values())]


if __name__ == "__main__":
    from utils.logger import configurar_log

    configurar_log()
    fonte = FonteAPI(anos=1)
    dados = fonte.ler()
    print(dados.head(10))
    print(f"Total de linhas: {len(dados)}")
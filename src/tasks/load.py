import logging
from pathlib import Path

import pandas as pd

from destinos import Destino
from exceptions import ErroValidacao
from task import Task

COLUNAS_FINAIS = [
    "data", "ano", "mes", "codigo", "descricao", "nivel", "grupo", "subgrupo", "item",
    "variacao_mensal", "variacao_acumulada_ano", "variacao_acumulada_12m",
    "peso_mensal", "contribuicao_mensal_pp",
]


class Carregar(Task):
    """Gera a tabela analítica a partir de data/stage.csv e grava nos destinos."""

    def __init__(self, destinos: list[Destino], origem: Path = Path("data/stage.csv")):
        super().__init__()
        self.destinos = destinos
        self.origem = origem

    def executar(self) -> None:
        if not self.origem.exists():
            raise ErroValidacao(f"Arquivo {self.origem} não encontrado. Rode a transformação antes.")

        tabela = pd.read_csv(self.origem, dtype={"codigo": str}, parse_dates=["data"])
        tabela = self._adicionar_colunas_analiticas(tabela)
        self._validar(tabela)

        for destino in self.destinos:
            destino.salvar(tabela)
            print(f"  Tabela salva em {destino.caminho}")

        logging.info(f"{self.nome}: {len(tabela)} linhas gravadas em {len(self.destinos)} destinos")

    def _adicionar_colunas_analiticas(self, tabela: pd.DataFrame) -> pd.DataFrame:
        tabela["codigo"] = tabela["codigo"].fillna("")
        tabela["ano"] = tabela["data"].dt.year
        tabela["mes"] = tabela["data"].dt.month
        # quantos pontos percentuais o produto contribuiu para o IPCA do mês
        tabela["contribuicao_mensal_pp"] = (
            tabela["peso_mensal"] * tabela["variacao_mensal"] / 100
        ).round(4)
        return tabela[COLUNAS_FINAIS]

    def _validar(self, tabela: pd.DataFrame) -> None:
        if tabela.empty:
            raise ErroValidacao("A tabela final ficou vazia.")
        if tabela.duplicated(["data", "codigo"]).any():
            raise ErroValidacao("Há mais de uma linha para o mesmo mês e produto.")
        if not (tabela["nivel"] == "Índice geral").any():
            raise ErroValidacao("O Índice geral não está na tabela final.")
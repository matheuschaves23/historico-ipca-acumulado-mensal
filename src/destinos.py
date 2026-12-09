import sqlite3
from abc import ABC, abstractmethod
from pathlib import Path

import pandas as pd


class Destino(ABC):
    """Estratégia de gravação da tabela final (padrão Strategy)."""

    def __init__(self, caminho: Path):
        self.caminho = caminho

    @abstractmethod
    def salvar(self, tabela: pd.DataFrame) -> None:
        """Grava a tabela no destino."""


class DestinoCSV(Destino):
    """CSV no padrão brasileiro: separador ';' e decimal ',' (abre direto no Excel)."""

    def __init__(self, caminho: Path = Path("data/output.csv")):
        super().__init__(caminho)

    def salvar(self, tabela: pd.DataFrame) -> None:
        tabela.to_csv(
            self.caminho,
            index=False,
            sep=";",
            decimal=",",
            encoding="utf-8-sig",
            date_format="%Y-%m-%d",
        )


class DestinoSQLite(Destino):
    """Banco SQLite, para consultar a tabela com SQL."""

    def __init__(self, caminho: Path = Path("data/ipca.db"), nome_tabela: str = "ipca"):
        super().__init__(caminho)
        self.nome_tabela = nome_tabela

    def salvar(self, tabela: pd.DataFrame) -> None:
        tabela = tabela.assign(data=tabela["data"].dt.strftime("%Y-%m-%d"))
        conexao = sqlite3.connect(self.caminho)
        try:
            tabela.to_sql(self.nome_tabela, conexao, if_exists="replace", index=False)
        finally:
            conexao.close()
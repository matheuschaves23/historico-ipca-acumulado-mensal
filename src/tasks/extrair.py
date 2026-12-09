import logging
from pathlib import Path

import pandas as pd

from exceptions import ErroValidacao
from fontes import Fonte
from task import Task

COLUNAS_ESPERADAS = ["mes", "variavel", "categoria", "valor"]
MINIMO_REGISTROS = 10_000


class Extrair(Task):
    """Obtém os dados brutos de uma fonte e salva em data/input.csv, sem alterações."""

    def __init__(self, fonte: Fonte, destino: Path = Path("data/input.csv")):
        super().__init__()
        self.fonte = fonte
        self.destino = destino

    def executar(self) -> None:
        dados = self.fonte.ler()
        self._validar(dados)

        self.destino.parent.mkdir(parents=True, exist_ok=True)
        dados.to_csv(self.destino, index=False, encoding="utf-8")

        print(f"  {len(dados)} linhas extraídas ({dados['mes'].nunique()} meses).")
        logging.info(f"{self.nome}: {len(dados)} linhas salvas em {self.destino}")

    def _validar(self, dados: pd.DataFrame) -> None:
        faltando = [coluna for coluna in COLUNAS_ESPERADAS if coluna not in dados.columns]
        if faltando:
            raise ErroValidacao(f"Colunas ausentes nos dados extraídos: {faltando}")

        if len(dados) < MINIMO_REGISTROS:
            raise ErroValidacao(
                f"Foram extraídas {len(dados)} linhas; o mínimo exigido é {MINIMO_REGISTROS}."
            )
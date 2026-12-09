import logging
from pathlib import Path

import pandas as pd

from exceptions import ErroValidacao
from task import Task

MESES = {
    "janeiro": 1, "fevereiro": 2, "março": 3, "abril": 4, "maio": 5, "junho": 6,
    "julho": 7, "agosto": 8, "setembro": 9, "outubro": 10, "novembro": 11, "dezembro": 12,
}

VARIAVEIS = {
    "IPCA - Variação mensal": "variacao_mensal",
    "IPCA - Variação acumulada no ano": "variacao_acumulada_ano",
    "IPCA - Variação acumulada em 12 meses": "variacao_acumulada_12m",
    "IPCA - Peso mensal": "peso_mensal",
}

# Tamanho do código IPCA -> nível na hierarquia
NIVEIS = {0: "Índice geral", 1: "Grupo", 2: "Subgrupo", 4: "Item", 7: "Subitem"}

# Símbolos que o SIDRA usa no lugar de números
SIMBOLOS_SEM_VALOR = ["-", "..", "...", "X"]


class Transformar(Task):
    """Limpa os dados brutos de data/input.csv e gera data/stage.csv."""

    def __init__(
        self,
        origem: Path = Path("data/input.csv"),
        destino: Path = Path("data/stage.csv"),
    ):
        super().__init__()
        self.origem = origem
        self.destino = destino

    def executar(self) -> None:
        if not self.origem.exists():
            raise ErroValidacao(f"Arquivo {self.origem} não encontrado. Rode a extração antes.")

        dados = pd.read_csv(self.origem, dtype=str, keep_default_na=False)

        dados = self._converter_mes(dados)
        dados = self._converter_valor(dados)
        dados = self._padronizar_variavel(dados)
        tabela = self._pivotar(dados)
        tabela = self._separar_categoria(tabela)
        tabela = self._montar_hierarquia(tabela)

        tabela.to_csv(self.destino, index=False, encoding="utf-8")
        print(f"  {len(tabela)} linhas no stage ({tabela['codigo'].nunique()} categorias).")
        logging.info(f"{self.nome}: {len(tabela)} linhas salvas em {self.destino}")

    def _converter_mes(self, dados: pd.DataFrame) -> pd.DataFrame:
        """'janeiro 2026' -> data 2026-01-01."""
        partes = dados["mes"].str.extract(r"^(\w+) (\d{4})$")
        numero_mes = partes[0].str.lower().map(MESES)

        if numero_mes.isna().any():
            invalidos = dados.loc[numero_mes.isna(), "mes"].unique()[:5]
            raise ErroValidacao(f"Meses em formato inesperado: {list(invalidos)}")

        dados["data"] = pd.to_datetime(
            {"year": partes[1].astype(int), "month": numero_mes, "day": 1}
        )
        return dados.drop(columns="mes")

    def _converter_valor(self, dados: pd.DataFrame) -> pd.DataFrame:
        """'0.33' -> 0.33 ; símbolos do SIDRA ('...', '-') -> vazio (NaN)."""
        valor = dados["valor"].str.strip()
        valor = valor.mask(valor.isin(SIMBOLOS_SEM_VALOR))
        try:
            dados["valor"] = pd.to_numeric(valor)
        except ValueError as erro:
            raise ErroValidacao(f"Valor que não é número nem símbolo do SIDRA: {erro}") from erro
        return dados

    def _padronizar_variavel(self, dados: pd.DataFrame) -> pd.DataFrame:
        """'IPCA - Variação mensal (%)' -> 'variacao_mensal'."""
        nome = dados["variavel"].str.replace(r"\s*\(%\)$", "", regex=True)
        dados["variavel"] = nome.map(VARIAVEIS)

        if dados["variavel"].isna().any():
            desconhecidas = nome[dados["variavel"].isna()].unique()
            raise ErroValidacao(f"Variáveis desconhecidas: {list(desconhecidas)}")
        return dados

    def _pivotar(self, dados: pd.DataFrame) -> pd.DataFrame:
        """Uma linha por (data, categoria) e uma coluna por variável."""
        chave = ["data", "categoria", "variavel"]
        if dados.duplicated(chave).any():
            raise ErroValidacao("Há registros duplicados para a mesma data, categoria e variável.")

        tabela = dados.pivot(index=["data", "categoria"], columns="variavel", values="valor")
        tabela = tabela.reset_index()
        tabela.columns.name = None
        return tabela

    def _separar_categoria(self, tabela: pd.DataFrame) -> pd.DataFrame:
        """'1101002.Arroz' -> codigo '1101002', descricao 'Arroz' e nivel 'Subitem'."""
        partes = tabela["categoria"].str.extract(r"^(?:(\d+)\.)?(.+)$")
        tabela["codigo"] = partes[0].fillna("")
        tabela["descricao"] = partes[1].str.strip()
        tabela["nivel"] = tabela["codigo"].str.len().map(NIVEIS)

        if tabela["nivel"].isna().any():
            estranhos = tabela.loc[tabela["nivel"].isna(), "categoria"].unique()[:5]
            raise ErroValidacao(f"Categorias com código fora do padrão: {list(estranhos)}")
        return tabela.drop(columns="categoria")

    def _montar_hierarquia(self, tabela: pd.DataFrame) -> pd.DataFrame:
        """Acrescenta grupo, subgrupo e item de cada linha (ex.: Arroz -> Alimentação e bebidas)."""
        nomes = (
            tabela.sort_values("data")
            .drop_duplicates("codigo", keep="last")
            .set_index("codigo")["descricao"]
        )

        for coluna, tamanho in [("grupo", 1), ("subgrupo", 2), ("item", 4)]:
            codigo_pai = tabela["codigo"].where(tabela["codigo"].str.len() >= tamanho)
            tabela[coluna] = codigo_pai.str[:tamanho].map(nomes)

        colunas = [
            "data", "codigo", "descricao", "nivel", "grupo", "subgrupo", "item",
            *VARIAVEIS.values(),
        ]
        return tabela[colunas].sort_values(["data", "codigo"]).reset_index(drop=True)
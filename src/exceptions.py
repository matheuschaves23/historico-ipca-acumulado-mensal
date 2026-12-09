class ErroPipeline(Exception):
    """Classe geral de erros do pipeline."""


class ErroExtracao(ErroPipeline):
    """Falha ao obter os dados da fonte (API ou arquivo)."""


class ErroTransformacao(ErroPipeline):
    """Falha ao limpar ou reestruturar os dados."""


class ErroCarga(ErroPipeline):
    """Falha ao gravar os dados finais."""


class ErroValidacao(ErroPipeline):
    """Os dados não passaram em uma regra de qualidade."""
from destinos import DestinoCSV, DestinoSQLite
from fontes import FonteAPI
from pipeline import Pipeline
from tasks.extrair import Extrair
from tasks.transformar import Transformar
from tasks.load import Carregar
from utils.logger import configurar_log


def main() -> int:
    configurar_log()

    pipeline = Pipeline()
    pipeline.adicionar(Extrair(FonteAPI()))
    pipeline.adicionar(Transformar())
    pipeline.adicionar(Carregar([DestinoCSV(),DestinoSQLite()]))

    sucesso = pipeline.executar()
    return 0 if sucesso else 1


if __name__ == "__main__":
    raise SystemExit(main())
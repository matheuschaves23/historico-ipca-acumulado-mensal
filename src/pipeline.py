import logging

from exceptions import ErroPipeline
from task import Task


class Pipeline:
    """Executa uma sequência de tarefas, na ordem em que foram adicionadas."""

    def __init__(self):
        self.tarefas: list[Task] = []

    def adicionar(self, tarefa: Task) -> "Pipeline":
        if not isinstance(tarefa, Task):
            raise TypeError(f"Esperado uma Task, recebido {type(tarefa).__name__}")
        self.tarefas.append(tarefa)
        return self

    def executar(self) -> bool:
        for posicao, tarefa in enumerate(self.tarefas):
            try:
                tarefa.run()
            except ErroPipeline:
                self._interromper(posicao)
                return False
            except Exception:
                logging.exception(f"{tarefa.nome}: erro inesperado (detalhes abaixo)")
                self._interromper(posicao)
                return False

        print("Pipeline finalizada com sucesso.")
        return True

    def _interromper(self, posicao: int) -> None:
        tarefa_com_falha = self.tarefas[posicao]
        for pendente in self.tarefas[posicao + 1 :]:
            logging.warning(f"{pendente.nome}: NAO EXECUTADA - falha em {tarefa_com_falha.nome}")
        print("Pipeline interrompida. As tarefas seguintes não foram executadas.")


if __name__ == "__main__":
    from exceptions import ErroExtracao
    from utils.logger import configurar_log

    configurar_log()

    class Primeira(Task):
        def executar(self):
            print("primeira ok")

    class Segunda(Task):
        def executar(self):
            raise ErroExtracao("API do IBGE fora do ar")

    class Terceira(Task):
        def executar(self):
            print("isso não deve aparecer")

    pipeline = Pipeline()
    pipeline.adicionar(Primeira()).adicionar(Segunda()).adicionar(Terceira())
    pipeline.executar()
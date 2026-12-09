from abc import ABC, abstractmethod

from utils.decorators import registrar_execucao


class Task(ABC):
    """Classe base de todas as tarefas do pipeline."""

    def __init__(self, nome: str | None = None):
        self.nome = nome or self.__class__.__name__

    @abstractmethod
    def executar(self) -> None:
        """Cada tarefa implementa aqui o seu trabalho."""
        pass

    @registrar_execucao
    def run(self) -> None:
        self.executar()


if __name__ == "__main__":
    from utils.logger import configurar_log

    configurar_log()

    class TarefaTeste(Task):
        def executar(self):
            print("olá")

    class TarefaComErro(Task):
        def executar(self):
            raise ValueError("algo deu errado")

    TarefaTeste().run()
    TarefaComErro().run()
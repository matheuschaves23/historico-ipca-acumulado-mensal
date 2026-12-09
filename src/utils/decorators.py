import logging
from functools import wraps
from time import perf_counter, sleep


def registrar_execucao(funcao):
    @wraps(funcao)
    def wrapper(self, *args, **kwargs):
        print(f"Executando tarefa: {self.nome}")
        inicio = perf_counter()
        try:
            resultado = funcao(self, *args, **kwargs)
        except Exception as erro:
            duracao = perf_counter() - inicio
            logging.error(f"{self.nome}: ERRO - {duracao:.3f}s - {erro}")
            print(f"Tarefa {self.nome} falhou: {erro}\n")
            raise
        duracao = perf_counter() - inicio
        logging.info(f"{self.nome}: OK - {duracao:.3f}s")
        print(f"Tarefa {self.nome} finalizada com sucesso.\n")
        return resultado

    return wrapper

def retry(tentativas=3, intervalo=5, excecoes=(Exception,)):
    if tentativas < 1:
        raise ValueError("Informe pelo menos uma tentativa.")

    def decorator(funcao):
        @wraps(funcao)
        def wrapper(*args, **kwargs):
            for tentativa in range(1, tentativas + 1):
                try:
                    return funcao(*args, **kwargs)
                except excecoes as erro:
                    logging.warning(
                        f"{funcao.__name__}: tentativa {tentativa}/{tentativas} falhou - {erro}"
                    )
                    if tentativa == tentativas:
                        raise
                    sleep(intervalo)

        return wrapper

    return decorator
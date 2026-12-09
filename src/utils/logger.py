import logging
from pathlib import Path


def configurar_log(pasta_logs: Path = Path("logs")) -> None:
    pasta_logs.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        filename=pasta_logs / "execucao.log",
        level=logging.INFO,
        format="[%(asctime)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        encoding="utf-8",
        force=True,
    )
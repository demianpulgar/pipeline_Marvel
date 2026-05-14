"""
Utilidades del pipeline
========================
  - setup_logging : configura handlers de consola y archivo.
  - timer         : context manager para medir duración de etapas.
"""

import logging
import sys
import time
from contextlib import contextmanager
from pathlib import Path

LOG_DIR = Path("/app/logs")


def setup_logging(level: int = logging.INFO) -> None:
    """
    Configura el sistema de logging con dos handlers:
      1. StreamHandler → stdout (visible en Docker logs).
      2. FileHandler   → /app/logs/pipeline.log (persistido en volumen).
    """
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    log_file = LOG_DIR / "pipeline.log"

    fmt = "%(asctime)s | %(levelname)-8s | %(name)-25s | %(message)s"
    datefmt = "%Y-%m-%d %H:%M:%S"

    handlers: list[logging.Handler] = [
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(log_file, encoding="utf-8"),
    ]

    logging.basicConfig(
        level=level,
        format=fmt,
        datefmt=datefmt,
        handlers=handlers,
        force=True,
    )

    # Silenciar loggers verbosos de librerías externas
    for noisy in ("urllib3", "botocore", "boto3", "chardet"):
        logging.getLogger(noisy).setLevel(logging.WARNING)


@contextmanager
def timer(stage_name: str):
    """
    Context manager que mide y registra la duración de una etapa.

    Uso:
        with timer("Ingesta"):
            do_something()
    """
    logger = logging.getLogger("timer")
    logger.info(f"▶ {stage_name} – inicio")
    t0 = time.perf_counter()
    try:
        yield
    finally:
        elapsed = time.perf_counter() - t0
        logger.info(f"✔ {stage_name} – completado en {elapsed:.3f}s")

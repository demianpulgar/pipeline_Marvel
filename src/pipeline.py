"""
Marvel Characters – Pipeline Híbrido
======================================
Etapas:
  1. Ingesta        → carga el CSV y valida el esquema
  2. Limpieza        → normaliza texto, imputa nulos, deduplica
  3. Transformación  → feature engineering (one-hot, TF-IDF de poderes)
  4. Análisis        → estadísticas, correlaciones, ranking de poderes
  5. Exportación     → Parquet (columnar), CSV limpio, JSON de reporte
"""

import logging
import time
from pathlib import Path

from ingestion  import DataIngestion
from cleaning   import DataCleaning
from transform  import DataTransformation
from analysis   import DataAnalysis
from export     import DataExport
from utils      import setup_logging, timer

logger = logging.getLogger(__name__)


def run_pipeline(
    input_path: str  = "/app/data/raw/marvel_characters_dataset.csv",
    output_dir: str  = "/app/data/output",
    processed_dir: str = "/app/data/processed",
) -> dict:
    """
    Ejecuta el pipeline completo de forma secuencial.

    Parameters
    ----------
    input_path    : Ruta al CSV de entrada.
    output_dir    : Directorio de artefactos finales.
    processed_dir : Directorio de datos intermedios.

    Returns
    -------
    dict con métricas y rutas de artefactos generados.
    """
    setup_logging()
    start = time.time()
    logger.info("=" * 60)
    logger.info("  MARVEL PIPELINE  –  inicio")
    logger.info("=" * 60)

    # ─── 1. INGESTA ──────────────────────────────────────────────
    with timer("Ingesta"):
        ingestion = DataIngestion(input_path)
        raw_df    = ingestion.load()
        ingestion.validate(raw_df)

    # ─── 2. LIMPIEZA ─────────────────────────────────────────────
    with timer("Limpieza"):
        cleaner  = DataCleaning()
        clean_df = cleaner.run(raw_df)

    # ─── 3. TRANSFORMACIÓN ───────────────────────────────────────
    with timer("Transformación"):
        transformer   = DataTransformation()
        transform_df  = transformer.run(clean_df)

    # ─── 4. ANÁLISIS ─────────────────────────────────────────────
    with timer("Análisis"):
        analyst = DataAnalysis()
        report  = analyst.run(transform_df, clean_df)

    # ─── 5. EXPORTACIÓN ──────────────────────────────────────────
    with timer("Exportación"):
        exporter   = DataExport(output_dir, processed_dir)
        artifacts  = exporter.save(clean_df, transform_df, report)

    elapsed = round(time.time() - start, 2)
    logger.info("=" * 60)
    logger.info(f"  Pipeline completado en {elapsed}s")
    logger.info("=" * 60)

    return {"elapsed_seconds": elapsed, "artifacts": artifacts, "report": report}


if __name__ == "__main__":
    results = run_pipeline()
    print("\n── Artefactos generados ──")
    for name, path in results["artifacts"].items():
        print(f"  {name:20s} → {path}")

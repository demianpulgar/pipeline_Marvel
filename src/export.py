"""
Módulo de Exportación
======================
Artefactos generados:
  1. clean_data.parquet   → datos limpios en formato columnar comprimido.
  2. clean_data.csv       → datos limpios en CSV (compatibilidad universal).
  3. features.parquet     → DataFrame con todos los features (sin listas).
  4. report.json          → reporte de análisis serializado en JSON.
  5. top_powers.csv       → tabla de los poderes más frecuentes.
"""

import json
import logging
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)


class DataExport:
    """Persiste los artefactos del pipeline en disco."""

    def __init__(self, output_dir: str, processed_dir: str):
        self.output_dir    = Path(output_dir)
        self.processed_dir = Path(processed_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.processed_dir.mkdir(parents=True, exist_ok=True)

    # ── helpers ──────────────────────────────────────────────────

    @staticmethod
    def _drop_list_columns(df: pd.DataFrame) -> pd.DataFrame:
        """
        Elimina columnas cuyo dtype es 'object' y contiene listas,
        ya que Parquet no serializa listas de Python directamente.
        """
        list_cols = [
            col for col in df.columns
            if df[col].dtype == object and df[col].apply(lambda x: isinstance(x, list)).any()
        ]
        if list_cols:
            logger.debug(f"Columnas de listas omitidas en Parquet: {list_cols}")
        return df.drop(columns=list_cols)

    # ── public API ───────────────────────────────────────────────

    def save(
        self,
        clean_df: pd.DataFrame,
        transform_df: pd.DataFrame,
        report: dict,
    ) -> dict[str, str]:
        """
        Guarda todos los artefactos y retorna un mapa nombre → ruta.

        Parameters
        ----------
        clean_df     : DataFrame limpio.
        transform_df : DataFrame con features.
        report       : Diccionario de análisis.

        Returns
        -------
        dict con las rutas absolutas de cada artefacto.
        """
        artifacts: dict[str, str] = {}

        # ── 1. Clean data – Parquet (con fallback a CSV si pyarrow no está) ──
        clean_parquet = self.processed_dir / "clean_data.parquet"
        clean_export = clean_df.copy()
        clean_export["Power Level"] = clean_export["Power Level"].astype(str)
        try:
            clean_export.to_parquet(clean_parquet, index=True, compression="snappy")
            logger.info(f"Parquet clean → {clean_parquet}")
            artifacts["clean_parquet"] = str(clean_parquet)
        except ImportError:
            fallback = self.processed_dir / "clean_data_processed.csv"
            clean_export.to_csv(fallback, index=True)
            logger.warning(f"pyarrow no disponible – fallback CSV → {fallback}")
            artifacts["clean_parquet"] = str(fallback)

        # ── 2. Clean data – CSV ───────────────────────────────
        clean_csv = self.output_dir / "clean_data.csv"
        clean_export.to_csv(clean_csv, index=True)
        logger.info(f"CSV clean → {clean_csv}")
        artifacts["clean_csv"] = str(clean_csv)

        # ── 3. Features – Parquet (con fallback a CSV) ───────
        features_parquet = self.processed_dir / "features.parquet"
        feat_export = self._drop_list_columns(transform_df.copy())
        feat_export["Power Level"] = feat_export["Power Level"].astype(str)
        try:
            feat_export.to_parquet(features_parquet, index=True, compression="snappy")
            logger.info(f"Parquet features → {features_parquet}")
            artifacts["features_parquet"] = str(features_parquet)
        except ImportError:
            fallback = self.processed_dir / "features.csv"
            feat_export.to_csv(fallback, index=True)
            logger.warning(f"pyarrow no disponible – fallback CSV → {fallback}")
            artifacts["features_parquet"] = str(fallback)

        # ── 4. Reporte – JSON ─────────────────────────────────
        report_json = self.output_dir / "report.json"
        with open(report_json, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2, ensure_ascii=False, default=str)
        logger.info(f"JSON report → {report_json}")
        artifacts["report_json"] = str(report_json)

        # ── 5. Top Powers – CSV ───────────────────────────────
        top_powers_csv = self.output_dir / "top_powers.csv"
        pd.DataFrame(report["top_10_powers"]).to_csv(top_powers_csv, index=False)
        logger.info(f"CSV top_powers → {top_powers_csv}")
        artifacts["top_powers_csv"] = str(top_powers_csv)

        logger.info(f"Exportación completa: {len(artifacts)} artefactos guardados.")
        return artifacts

"""
Módulo de Ingesta
=================
Responsabilidades:
  - Detectar el encoding del archivo automáticamente.
  - Cargar el CSV con pandas.
  - Validar que el esquema esperado esté presente.
  - Registrar métricas de ingesta (filas, columnas, peso).
"""

import logging
import os
from pathlib import Path

import chardet
import pandas as pd

logger = logging.getLogger(__name__)

# Columnas mínimas requeridas por el pipeline
REQUIRED_COLUMNS = {"Character", "Real Name", "Affiliation", "Powers", "Role", "Power Level"}


class DataIngestion:
    """Carga y valida el dataset de personajes Marvel."""

    def __init__(self, filepath: str):
        self.filepath = Path(filepath)
        if not self.filepath.exists():
            raise FileNotFoundError(f"Archivo no encontrado: {self.filepath}")

    # ── helpers ──────────────────────────────────────────────────

    def _detect_encoding(self) -> str:
        """Lee los primeros 64 KB para detectar el encoding del archivo."""
        with open(self.filepath, "rb") as fh:
            raw = fh.read(65536)
        result   = chardet.detect(raw)
        encoding = result.get("encoding") or "utf-8"
        confidence = result.get("confidence", 0)
        logger.info(f"Encoding detectado: {encoding} (confianza={confidence:.0%})")
        return encoding

    # ── public API ───────────────────────────────────────────────

    def load(self) -> pd.DataFrame:
        """
        Carga el CSV y devuelve un DataFrame crudo.

        Returns
        -------
        pd.DataFrame con los datos sin transformar.
        """
        encoding = self._detect_encoding()
        size_kb  = os.path.getsize(self.filepath) / 1024

        df = pd.read_csv(
            self.filepath,
            encoding=encoding,
            keep_default_na=True,
            dtype=str,          # leer todo como str; casting posterior en limpieza
        )

        logger.info(
            f"CSV cargado → {len(df)} filas × {len(df.columns)} columnas "
            f"({size_kb:.1f} KB) desde '{self.filepath.name}'"
        )
        logger.debug(f"Columnas detectadas: {df.columns.tolist()}")
        return df

    def validate(self, df: pd.DataFrame) -> None:
        """
        Valida que el DataFrame contenga las columnas requeridas.

        Raises
        ------
        ValueError si faltan columnas obligatorias.
        """
        present = set(df.columns)
        missing = REQUIRED_COLUMNS - present

        if missing:
            raise ValueError(
                f"Columnas obligatorias ausentes: {missing}\n"
                f"Columnas presentes: {present}"
            )

        # Advertir si hay columnas extra (no bloquea el pipeline)
        extra = present - REQUIRED_COLUMNS
        if extra:
            logger.warning(f"Columnas extra ignoradas por el esquema: {extra}")

        null_summary = df[list(REQUIRED_COLUMNS)].isnull().sum()
        logger.info(f"Nulos por columna (raw):\n{null_summary.to_string()}")
        logger.info("Validación de esquema: OK ✓")

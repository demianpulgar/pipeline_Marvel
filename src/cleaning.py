"""
Módulo de Limpieza
==================
Transformaciones aplicadas:
  1. Strip & lowercase de columnas de texto libre.
  2. Title-case para nombres propios (Character, Real Name).
  3. Normalización de 'Power Level' a categoría ordinal.
  4. Imputación de nulos con valores sentinel.
  5. Deduplicación por (Character, Real Name).
  6. Validación de cardinalidad de columnas categóricas.
"""

import logging
import re

import pandas as pd

logger = logging.getLogger(__name__)

# Mapa de normalización para 'Power Level'
POWER_LEVEL_MAP = {
    "low":    "Low",
    "medium": "Medium",
    "mid":    "Medium",
    "high":   "High",
    "cosmic": "Cosmic",
}

# Tipo categórico ordenado
POWER_LEVEL_DTYPE = pd.CategoricalDtype(
    categories=["Low", "Medium", "High", "Cosmic"],
    ordered=True,
)

ROLE_VALUES = {"Hero", "Villain", "Antihero"}


class DataCleaning:
    """Limpieza y normalización del dataset Marvel."""

    # ── helpers ──────────────────────────────────────────────────

    @staticmethod
    def _clean_text(series: pd.Series) -> pd.Series:
        """Strip de espacios y colapso de espacios múltiples."""
        return series.astype(str).str.strip().str.replace(r"\s+", " ", regex=True)

    @staticmethod
    def _normalize_power_level(series: pd.Series) -> pd.Series:
        """Normaliza variaciones de Power Level al vocabulario canónico."""
        lowered = series.str.lower().str.strip()
        mapped  = lowered.map(POWER_LEVEL_MAP)
        unknown = mapped.isna() & series.notna()
        if unknown.any():
            bad = series[unknown].unique()
            logger.warning(f"Power Level desconocido, imputado como 'Low': {bad}")
            mapped = mapped.fillna("Low")
        return mapped

    # ── public API ───────────────────────────────────────────────

    def run(self, raw_df: pd.DataFrame) -> pd.DataFrame:
        """
        Ejecuta todas las etapas de limpieza.

        Parameters
        ----------
        raw_df : DataFrame crudo de ingesta.

        Returns
        -------
        pd.DataFrame limpio y normalizado.
        """
        df = raw_df.copy()
        original_len = len(df)

        # ── 1. Normalizar texto libre ─────────────────────────
        for col in ["Character", "Real Name", "Affiliation", "Powers"]:
            df[col] = self._clean_text(df[col])

        # ── 2. Title-case en nombres propios ─────────────────
        df["Character"] = df["Character"].str.title()
        df["Real Name"]  = df["Real Name"].str.title()

        # ── 3. Role: strip + title-case + validación ─────────
        df["Role"] = self._clean_text(df["Role"]).str.title()
        bad_roles = ~df["Role"].isin(ROLE_VALUES)
        if bad_roles.any():
            logger.warning(
                f"Roles no reconocidos imputados como 'Hero': "
                f"{df.loc[bad_roles, 'Role'].unique()}"
            )
            df.loc[bad_roles, "Role"] = "Hero"

        # ── 4. Power Level → categórico ordenado ─────────────
        df["Power Level"] = self._normalize_power_level(df["Power Level"])
        df["Power Level"] = df["Power Level"].astype(POWER_LEVEL_DTYPE)

        # ── 5. Imputar nulos ──────────────────────────────────
        df["Real Name"]   = df["Real Name"].replace("Nan", "Unknown").fillna("Unknown")
        df["Affiliation"] = df["Affiliation"].fillna("Independent")
        df["Powers"]      = df["Powers"].fillna("Unknown")

        # ── 6. Deduplicar ─────────────────────────────────────
        before_dedup = len(df)
        df = df.drop_duplicates(subset=["Character", "Real Name"], keep="first")
        dupes_removed = before_dedup - len(df)
        if dupes_removed:
            logger.warning(f"Duplicados eliminados: {dupes_removed}")

        # ── 7. Agregar índice limpio ───────────────────────────
        df = df.reset_index(drop=True)
        df.index.name = "id"

        logger.info(
            f"Limpieza completada → {len(df)} filas "
            f"(original={original_len}, eliminados={original_len - len(df)})"
        )
        return df

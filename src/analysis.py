"""
Módulo de Análisis
==================
Genera estadísticas descriptivas y un reporte estructurado:
  1. Distribución de roles y afiliaciones.
  2. Top poderes más frecuentes (explosión del campo 'Powers').
  3. Ranking de personajes por número de poderes.
  4. Estadísticas de power_count por afiliación.
  5. Correlación entre power_level_code y power_count.
  6. Detección de personajes con alias duplicado.
"""

import logging
from collections import Counter

import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)


class DataAnalysis:
    """Análisis estadístico del dataset Marvel transformado."""

    # ── helpers ──────────────────────────────────────────────────

    @staticmethod
    def _top_powers(clean_df: pd.DataFrame, top_n: int = 10) -> list[dict]:
        """Explota la lista de poderes y devuelve los top N más frecuentes."""
        all_powers = []
        for powers_str in clean_df["Powers"]:
            if pd.notna(powers_str) and powers_str.lower() != "unknown":
                all_powers.extend(
                    [p.strip().lower() for p in powers_str.split(",") if p.strip()]
                )
        counter = Counter(all_powers)
        return [{"power": p, "count": c} for p, c in counter.most_common(top_n)]

    @staticmethod
    def _affiliation_stats(transform_df: pd.DataFrame) -> list[dict]:
        """Estadísticas de power_count agrupadas por afiliación."""
        stats = (
            transform_df.groupby("Affiliation")["power_count"]
            .agg(count="count", mean="mean", max="max", min="min")
            .reset_index()
            .sort_values("mean", ascending=False)
        )
        return stats.to_dict(orient="records")

    @staticmethod
    def _role_distribution(clean_df: pd.DataFrame) -> dict:
        """Conteo de personajes por Role."""
        return clean_df["Role"].value_counts().to_dict()

    @staticmethod
    def _affiliation_distribution(clean_df: pd.DataFrame) -> dict:
        """Conteo de personajes por Affiliation."""
        return clean_df["Affiliation"].value_counts().to_dict()

    @staticmethod
    def _top_characters_by_powers(transform_df: pd.DataFrame, top_n: int = 10) -> list[dict]:
        """Ranking de personajes con más poderes."""
        ranked = (
            transform_df[["Character", "Affiliation", "Role", "power_count"]]
            .sort_values("power_count", ascending=False)
            .head(top_n)
        )
        return ranked.to_dict(orient="records")

    @staticmethod
    def _power_level_distribution(clean_df: pd.DataFrame) -> dict:
        """Distribución de Power Level."""
        return {str(k): int(v) for k, v in clean_df["Power Level"].value_counts().items()}

    @staticmethod
    def _correlation_power_level_count(transform_df: pd.DataFrame) -> float:
        """Correlación de Pearson entre power_level_code y power_count."""
        corr = transform_df["power_level_code"].corr(transform_df["power_count"])
        return round(float(corr), 4) if not np.isnan(corr) else None

    # ── public API ───────────────────────────────────────────────

    def run(self, transform_df: pd.DataFrame, clean_df: pd.DataFrame) -> dict:
        """
        Ejecuta todos los análisis y devuelve un diccionario-reporte.

        Parameters
        ----------
        transform_df : DataFrame enriquecido (post-transformación).
        clean_df     : DataFrame limpio (post-limpieza).

        Returns
        -------
        dict con todas las métricas y tablas de análisis.
        """
        report = {
            "dataset_summary": {
                "total_characters": len(clean_df),
                "unique_affiliations": clean_df["Affiliation"].nunique(),
                "unique_roles": clean_df["Role"].nunique(),
                "avg_powers_per_character": round(
                    transform_df["power_count"].mean(), 2
                ),
            },
            "role_distribution":        self._role_distribution(clean_df),
            "affiliation_distribution": self._affiliation_distribution(clean_df),
            "power_level_distribution": self._power_level_distribution(clean_df),
            "top_10_powers":            self._top_powers(clean_df),
            "top_10_characters_by_powers": self._top_characters_by_powers(transform_df),
            "affiliation_power_stats":  self._affiliation_stats(transform_df),
            "correlation_power_level_vs_count": self._correlation_power_level_count(transform_df),
        }

        # Log resumen
        summary = report["dataset_summary"]
        logger.info(
            f"Análisis completado → "
            f"{summary['total_characters']} personajes, "
            f"{summary['unique_affiliations']} afiliaciones, "
            f"avg_powers={summary['avg_powers_per_character']}"
        )
        logger.info(
            "Top 5 poderes: "
            + ", ".join(p["power"] for p in report["top_10_powers"][:5])
        )

        return report

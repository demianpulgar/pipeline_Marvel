"""
Módulo de Transformación (Feature Engineering)
================================================
Features generados:
  1. One-hot encoding de 'Role' y 'Affiliation'.
  2. power_count   → número de poderes por personaje.
  3. power_list    → lista normalizada de poderes (split por coma).
  4. TF-IDF sparse de 'Powers' (top 20 términos).
  5. power_level_code → código ordinal numérico del nivel de poder.
  6. is_team_member    → flag booleano (afiliación ≠ Villain/Independent).
"""

import logging
import re

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import LabelEncoder

logger = logging.getLogger(__name__)

# Palabras vacias específicas del dominio (se suman a las de sklearn)
DOMAIN_STOP_WORDS = {
    "level", "power", "enhanced", "superhuman", "abilities",
    "ability", "gamma", "radiation", "unknown",
}

VILLAIN_AFFILIATIONS = {"Villain", "Hydra", "Sinister Six"}


class DataTransformation:
    """Feature engineering sobre el dataset Marvel limpio."""

    def __init__(self, tfidf_max_features: int = 20):
        self.tfidf_max_features = tfidf_max_features
        self._tfidf: TfidfVectorizer | None = None

    # ── helpers ──────────────────────────────────────────────────

    @staticmethod
    def _split_powers(powers_str: str) -> list[str]:
        """Divide la cadena de poderes por coma y limpia cada token."""
        if pd.isna(powers_str) or powers_str.lower() == "unknown":
            return []
        return [p.strip().lower() for p in powers_str.split(",") if p.strip()]

    # ── transformaciones ─────────────────────────────────────────

    def _add_power_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Agrega power_list y power_count."""
        df["power_list"]  = df["Powers"].apply(self._split_powers)
        df["power_count"] = df["power_list"].apply(len)
        logger.debug(
            f"power_count → media={df['power_count'].mean():.1f}, "
            f"max={df['power_count'].max()}"
        )
        return df

    def _add_tfidf(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Ajusta un TF-IDF sobre la columna 'Powers' y añade las columnas
        tfidf_<term> al DataFrame.
        """
        corpus = df["Powers"].fillna("unknown").tolist()

        stop_words = list(
            TfidfVectorizer(stop_words="english")
            .build_analyzer()("the")  # trick para obtener el set interno
        )
        # En la práctica usamos stop_words="english" + domain
        self._tfidf = TfidfVectorizer(
            max_features=self.tfidf_max_features,
            stop_words="english",
            token_pattern=r"[a-zA-Z]{2,}",  # ignora tokens de 1 char y números
            ngram_range=(1, 2),              # unigramas y bigramas
        )
        tfidf_matrix = self._tfidf.fit_transform(corpus)
        feature_names = [f"tfidf_{t}" for t in self._tfidf.get_feature_names_out()]

        tfidf_df = pd.DataFrame(
            tfidf_matrix.toarray(),
            columns=feature_names,
            index=df.index,
        )
        df = pd.concat([df, tfidf_df], axis=1)
        logger.info(f"TF-IDF → {len(feature_names)} features generados")
        return df

    def _add_ordinal_power_level(self, df: pd.DataFrame) -> pd.DataFrame:
        """Convierte Power Level a código numérico ordinal."""
        df["power_level_code"] = df["Power Level"].cat.codes  # Low=0, Medium=1 …
        return df

    def _add_one_hot(self, df: pd.DataFrame) -> pd.DataFrame:
        """One-hot encoding de Role y Affiliation."""
        role_dummies = pd.get_dummies(df["Role"], prefix="role", dtype=np.uint8)
        aff_dummies  = pd.get_dummies(df["Affiliation"], prefix="aff", dtype=np.uint8)
        df = pd.concat([df, role_dummies, aff_dummies], axis=1)
        logger.info(
            f"One-hot → {len(role_dummies.columns)} cols de Role, "
            f"{len(aff_dummies.columns)} cols de Affiliation"
        )
        return df

    def _add_team_flag(self, df: pd.DataFrame) -> pd.DataFrame:
        """Flag 1 si el personaje pertenece a un equipo de héroes conocido."""
        df["is_team_member"] = (
            ~df["Affiliation"].isin(VILLAIN_AFFILIATIONS | {"Independent"})
        ).astype(np.uint8)
        return df

    # ── public API ───────────────────────────────────────────────

    def run(self, clean_df: pd.DataFrame) -> pd.DataFrame:
        """
        Ejecuta todas las transformaciones y devuelve el DataFrame enriquecido.

        Parameters
        ----------
        clean_df : DataFrame limpio proveniente de DataCleaning.

        Returns
        -------
        pd.DataFrame con features adicionales.
        """
        df = clean_df.copy()

        df = self._add_power_features(df)
        df = self._add_ordinal_power_level(df)
        df = self._add_one_hot(df)
        df = self._add_team_flag(df)
        df = self._add_tfidf(df)

        logger.info(
            f"Transformación completada → "
            f"{df.shape[0]} filas × {df.shape[1]} columnas"
        )
        return df

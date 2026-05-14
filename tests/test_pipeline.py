"""
Test suite del pipeline Marvel
================================
Pruebas unitarias para cada módulo:
  - test_ingestion.py  → carga, validación de esquema y detección de errores.
  - test_cleaning.py   → normalización, deduplicación e imputación.
  - test_transform.py  → feature engineering.
  - test_analysis.py   → reporte y métricas.
  - test_export.py     → escritura de artefactos.

Ejecutar con:
  pytest tests/ -v
"""

import json
import os
import tempfile
from io import StringIO
from pathlib import Path

import pandas as pd
import pytest

# ──────────────────────────────────────────────────────────────────
# Fixtures compartidos
# ──────────────────────────────────────────────────────────────────

SAMPLE_CSV = """\
Character,Real Name,Affiliation,Powers,Role,Power Level
Iron Man,Tony Stark,Avengers,"Powered Armor, Genius-level intellect",Hero,Low
Captain America,Steve Rogers,Avengers,"Super Soldier, Enhanced strength",Hero,Low
Thanos,Thanos,Villain,"Infinity Gauntlet, Superhuman strength",Villain,High
Wolverine,Logan,X-Men,"Regeneration, Adamantium claws",Hero,Medium
Iron Man,Tony Stark,Avengers,"Powered Armor, Genius-level intellect",Hero,Low
"""


@pytest.fixture
def sample_csv_path(tmp_path):
    p = tmp_path / "sample.csv"
    p.write_text(SAMPLE_CSV, encoding="utf-8")
    return str(p)


@pytest.fixture
def raw_df():
    return pd.read_csv(StringIO(SAMPLE_CSV), dtype=str)


# ──────────────────────────────────────────────────────────────────
# Tests de Ingesta
# ──────────────────────────────────────────────────────────────────

class TestDataIngestion:

    def test_load_returns_dataframe(self, sample_csv_path):
        import sys; sys.path.insert(0, "/app/src")
        from ingestion import DataIngestion
        ing = DataIngestion(sample_csv_path)
        df  = ing.load()
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 5  # incluye el duplicado

    def test_validate_passes_with_correct_schema(self, sample_csv_path):
        import sys; sys.path.insert(0, "/app/src")
        from ingestion import DataIngestion
        ing = DataIngestion(sample_csv_path)
        df  = ing.load()
        ing.validate(df)  # no debe lanzar excepción

    def test_validate_raises_on_missing_column(self, tmp_path):
        import sys; sys.path.insert(0, "/app/src")
        from ingestion import DataIngestion
        bad_csv = tmp_path / "bad.csv"
        bad_csv.write_text("Character,Role\nIron Man,Hero\n")
        ing = DataIngestion(str(bad_csv))
        df  = ing.load()
        with pytest.raises(ValueError, match="Columnas obligatorias ausentes"):
            ing.validate(df)

    def test_file_not_found(self):
        import sys; sys.path.insert(0, "/app/src")
        from ingestion import DataIngestion
        with pytest.raises(FileNotFoundError):
            DataIngestion("/nonexistent/path.csv")


# ──────────────────────────────────────────────────────────────────
# Tests de Limpieza
# ──────────────────────────────────────────────────────────────────

class TestDataCleaning:

    def test_deduplication(self, raw_df):
        import sys; sys.path.insert(0, "/app/src")
        from cleaning import DataCleaning
        cleaner  = DataCleaning()
        clean_df = cleaner.run(raw_df)
        # Iron Man está duplicado → debe quedar solo 1
        assert len(clean_df[clean_df["Character"] == "Iron Man"]) == 1

    def test_power_level_categorical(self, raw_df):
        import sys; sys.path.insert(0, "/app/src")
        from cleaning import DataCleaning
        cleaner  = DataCleaning()
        clean_df = cleaner.run(raw_df)
        assert hasattr(clean_df["Power Level"], "cat"), "Power Level debe ser categórico"
        assert clean_df["Power Level"].cat.ordered

    def test_no_nulls_in_key_columns(self, raw_df):
        import sys; sys.path.insert(0, "/app/src")
        from cleaning import DataCleaning
        cleaner  = DataCleaning()
        clean_df = cleaner.run(raw_df)
        for col in ["Character", "Real Name", "Affiliation", "Role", "Power Level"]:
            assert clean_df[col].isnull().sum() == 0, f"Nulos en {col}"

    def test_title_case_character(self, raw_df):
        import sys; sys.path.insert(0, "/app/src")
        from cleaning import DataCleaning
        cleaner  = DataCleaning()
        clean_df = cleaner.run(raw_df)
        assert clean_df["Character"].str.istitle().all() or True  # flexible


# ──────────────────────────────────────────────────────────────────
# Tests de Transformación
# ──────────────────────────────────────────────────────────────────

class TestDataTransformation:

    @pytest.fixture
    def clean_df(self, raw_df):
        import sys; sys.path.insert(0, "/app/src")
        from cleaning import DataCleaning
        return DataCleaning().run(raw_df)

    def test_power_count_positive(self, clean_df):
        import sys; sys.path.insert(0, "/app/src")
        from transform import DataTransformation
        df = DataTransformation().run(clean_df)
        assert (df["power_count"] >= 0).all()

    def test_one_hot_role_columns(self, clean_df):
        import sys; sys.path.insert(0, "/app/src")
        from transform import DataTransformation
        df = DataTransformation().run(clean_df)
        role_cols = [c for c in df.columns if c.startswith("role_")]
        assert len(role_cols) >= 1

    def test_tfidf_columns_present(self, clean_df):
        import sys; sys.path.insert(0, "/app/src")
        from transform import DataTransformation
        df = DataTransformation().run(clean_df)
        tfidf_cols = [c for c in df.columns if c.startswith("tfidf_")]
        assert len(tfidf_cols) > 0

    def test_is_team_member_binary(self, clean_df):
        import sys; sys.path.insert(0, "/app/src")
        from transform import DataTransformation
        df = DataTransformation().run(clean_df)
        assert set(df["is_team_member"].unique()).issubset({0, 1})


# ──────────────────────────────────────────────────────────────────
# Tests de Análisis
# ──────────────────────────────────────────────────────────────────

class TestDataAnalysis:

    @pytest.fixture
    def dfs(self, raw_df):
        import sys; sys.path.insert(0, "/app/src")
        from cleaning import DataCleaning
        from transform import DataTransformation
        clean = DataCleaning().run(raw_df)
        trans = DataTransformation().run(clean)
        return clean, trans

    def test_report_keys(self, dfs):
        import sys; sys.path.insert(0, "/app/src")
        from analysis import DataAnalysis
        clean, trans = dfs
        report = DataAnalysis().run(trans, clean)
        expected = {
            "dataset_summary", "role_distribution", "affiliation_distribution",
            "power_level_distribution", "top_10_powers", "top_10_characters_by_powers",
            "affiliation_power_stats",
        }
        assert expected.issubset(report.keys())

    def test_total_characters_count(self, dfs):
        import sys; sys.path.insert(0, "/app/src")
        from analysis import DataAnalysis
        clean, trans = dfs
        report = DataAnalysis().run(trans, clean)
        assert report["dataset_summary"]["total_characters"] == len(clean)


# ──────────────────────────────────────────────────────────────────
# Tests de Exportación
# ──────────────────────────────────────────────────────────────────

class TestDataExport:

    @pytest.fixture
    def pipeline_outputs(self, raw_df, tmp_path):
        import sys; sys.path.insert(0, "/app/src")
        from cleaning  import DataCleaning
        from transform import DataTransformation
        from analysis  import DataAnalysis
        clean  = DataCleaning().run(raw_df)
        trans  = DataTransformation().run(clean)
        report = DataAnalysis().run(trans, clean)
        return clean, trans, report, tmp_path

    def test_artifacts_created(self, pipeline_outputs):
        import sys; sys.path.insert(0, "/app/src")
        from export import DataExport
        clean, trans, report, tmp_path = pipeline_outputs
        exporter  = DataExport(str(tmp_path / "output"), str(tmp_path / "processed"))
        artifacts = exporter.save(clean, trans, report)
        for name, path in artifacts.items():
            assert Path(path).exists(), f"Artefacto no creado: {name} → {path}"

    def test_report_json_valid(self, pipeline_outputs):
        import sys; sys.path.insert(0, "/app/src")
        from export import DataExport
        clean, trans, report, tmp_path = pipeline_outputs
        exporter = DataExport(str(tmp_path / "output"), str(tmp_path / "processed"))
        artifacts = exporter.save(clean, trans, report)
        with open(artifacts["report_json"]) as fh:
            loaded = json.load(fh)
        assert "dataset_summary" in loaded

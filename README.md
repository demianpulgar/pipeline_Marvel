# Marvel Characters – Pipeline Híbrido de Datos

Pipeline completo de **ingesta → limpieza → transformación → análisis → exportación** para el dataset de personajes Marvel, totalmente dockerizado y portable.

---

## Estructura del proyecto

```
marvel-pipeline/
├── src/
│   ├── pipeline.py      # Orquestador principal
│   ├── ingestion.py     # Etapa 1: carga y validación de esquema
│   ├── cleaning.py      # Etapa 2: limpieza y normalización
│   ├── transform.py     # Etapa 3: feature engineering
│   ├── analysis.py      # Etapa 4: estadísticas y reporte
│   ├── export.py        # Etapa 5: persistencia de artefactos
│   └── utils.py         # Logging y utilidades transversales
├── tests/
│   └── test_pipeline.py # Test suite completa (pytest)
├── data/
│   ├── raw/             # CSV de entrada (montado como volumen read-only)
│   ├── processed/       # Parquet intermedios
│   └── output/          # Artefactos finales (CSV, JSON)
├── logs/                # Logs del pipeline y coverage HTML
├── Dockerfile           # Build multi-stage (builder + runtime)
├── docker-compose.yml   # Orquestación de servicios
└── requirements.txt     # Dependencias Python fijadas
```

---

## Ejecución rápida

### Prerrequisitos
- Docker Desktop ≥ 24 (o Docker Engine + Compose plugin)
- Cualquier SO: macOS, Windows, Linux

### 1 · Clonar / situar el proyecto

```bash
# Si descargaste el ZIP, descomprímelo y entra:
cd marvel-pipeline
```

### 2 · Construir la imagen

```bash
docker compose build
```

### 3 · Ejecutar el pipeline

```bash
docker compose up pipeline
```

Los artefactos aparecerán en:

| Archivo                          | Contenido                                    |
|----------------------------------|----------------------------------------------|
| `data/output/clean_data.csv`     | Dataset limpio y normalizado                 |
| `data/output/report.json`        | Reporte de análisis (stats, rankings, etc.)  |
| `data/output/top_powers.csv`     | Top 10 poderes más frecuentes                |
| `data/processed/clean_data.parquet` | Datos limpios en formato columnar Parquet |
| `data/processed/features.parquet`  | Dataset con todos los features               |
| `logs/pipeline.log`              | Log completo del pipeline                    |

### 4 · Correr los tests

```bash
docker compose --profile test up test
```

El reporte de cobertura HTML queda en `logs/coverage_html/index.html`.

---

## Usar tu propio CSV

Reemplaza el archivo en `data/raw/` manteniendo el mismo nombre y esquema:

```
Character, Real Name, Affiliation, Powers, Role, Power Level
```

Luego vuelve a ejecutar `docker compose up pipeline`.

---

## Etapas del pipeline

```
CSV (raw)
   │
   ▼
[1] Ingesta
    ├── Detección automática de encoding (chardet)
    ├── Carga con pandas (todo como str para evitar coerciones)
    └── Validación de esquema (columnas requeridas)
   │
   ▼
[2] Limpieza
    ├── Strip y colapso de espacios
    ├── Title-case en nombres propios
    ├── Power Level → CategoricalDtype ordenado (Low < Medium < High < Cosmic)
    ├── Imputación de nulos (sentinel "Unknown" / "Independent")
    └── Deduplicación por (Character, Real Name)
   │
   ▼
[3] Transformación (Feature Engineering)
    ├── power_list    : lista normalizada de poderes por personaje
    ├── power_count   : número de poderes
    ├── power_level_code : ordinal numérico de Power Level
    ├── One-hot de Role y Affiliation
    ├── is_team_member : flag booleano (equipo héroe conocido)
    └── TF-IDF (top 20 unigramas/bigramas de la columna Powers)
   │
   ▼
[4] Análisis
    ├── Distribución de roles y afiliaciones
    ├── Top 10 poderes más frecuentes
    ├── Ranking de personajes por número de poderes
    ├── Stats de power_count por afiliación (mean, min, max)
    ├── Distribución de Power Level
    └── Correlación Pearson: power_level_code vs power_count
   │
   ▼
[5] Exportación
    ├── clean_data.parquet  (Snappy, columnar)
    ├── clean_data.csv
    ├── features.parquet    (Snappy, columnar)
    ├── report.json
    └── top_powers.csv
```

---

## Variables de entorno

| Variable              | Default                                        | Descripción              |
|-----------------------|------------------------------------------------|--------------------------|
| `PIPELINE_INPUT`      | `/app/data/raw/marvel_characters_dataset.csv`  | Ruta al CSV de entrada   |
| `PIPELINE_OUTPUT`     | `/app/data/output`                             | Directorio de salida     |
| `PIPELINE_PROCESSED`  | `/app/data/processed`                          | Directorio de procesados |

Puedes sobreescribirlas en `docker-compose.yml` o con `-e` en `docker run`.

---

## Dependencias

| Librería        | Versión | Uso                            |
|-----------------|---------|--------------------------------|
| pandas          | 2.2.2   | Manipulación de DataFrames     |
| numpy           | 1.26.4  | Operaciones numéricas          |
| scikit-learn    | 1.5.0   | TF-IDF, LabelEncoder           |
| pyarrow         | 16.1.0  | Serialización Parquet          |
| chardet         | 5.2.0   | Detección de encoding          |
| pytest          | 8.2.2   | Tests unitarios                |
| pytest-cov      | 5.0.0   | Cobertura de código            |

---

## Ejecución local (sin Docker)

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cd src
python pipeline.py
```

---

## Notas de arquitectura

- **Build multi-stage**: la imagen final no contiene herramientas de build, minimizando su tamaño (~200 MB).
- **Usuario no-root**: el proceso corre como `pipeline` (UID 1001) por seguridad.
- **Volúmenes separados**: input (read-only), output y logs son volúmenes independientes para permitir pipelines incrementales.
- **Logging dual**: consola (visible con `docker logs`) y archivo (`logs/pipeline.log`).

# Web scraping y recuperación de información · Books to Scrape

Trabajo grupal de **Recuperación de la Información** (Escuela Politécnica Nacional).

A partir de hasta 1.000 fichas de [Books to Scrape](https://books.toscrape.com/) se compara un extractor determinista con uno basado en LLM, y se mide cómo afecta la extracción al ranking (BM25 y recuperación densa).

**Integrantes:** José Luis Andino (**A**, [@Andro2k](https://github.com/Andro2k)) · Dany Molina (**B**, [@DanyMolinaN](https://github.com/DanyMolinaN))

> **Estado:** el avance de cada módulo se sigue en [docs/estado.md](docs/estado.md).

## Reparto del trabajo

Cada uno desarrolla cuatro módulos y revisa los cuatro del otro.

| Iteración | Módulo | Archivo en `src/` | Desarrolla | Revisa | Salida principal |
|---|---|---|---|---|---|
| 1 | M1. Crawler | `crawler.py` | José Luis | Dany | `urls.csv` |
| 1 | M2. Downloader | `downloader.py` | Dany | José Luis | HTML y `crawl_log.csv` |
| 2 | M3. Extractor clásico | `classical_scraper.py` | José Luis | Dany | `books_classical.csv` |
| 2 | M4. Extractor LLM | `llm_scraper.py` | Dany | José Luis | `books_llm.csv`, `llm_evidence.jsonl`, `books_enriched.jsonl` |
| 3 | M5. Validación y robustez | `validation.py` | José Luis | Dany | Métricas de extracción y robustez |
| 3 | M6. Construcción del corpus | `corpus.py` | Dany | José Luis | Corpus A, B, C y A50, B50, C50 |
| 4 | M7. Motor de búsqueda | `retrieval.py` | José Luis | Dany | Rankings reproducibles |
| 4 | M8. Evaluación RI | `evaluation.py` | Dany | José Luis | P@5 y NDCG@10 por consulta y sistema |

Si la carga se desequilibra, se puede cambiar de común acuerdo y se anota aquí.

### Tareas compartidas

| Cuándo | Tarea | José Luis | Dany | Salida |
|---|---|---|---|---|
| Antes de M1 | Explorar el sitio: paginación, selectores, `robots.txt`, política de solicitudes | Sí | Sí | `docs/architecture.md`, `docs/data_dictionary.md` |
| Antes de cada módulo | Acordar la especificación y crear el Issue | Sí | Sí | `docs/specifications/` |
| Antes de ajustar M4 | Gold standard: anotar 25 fichas y verificar las 25 del otro | 25 + 25 | 25 + 25 | `sample_50.csv`, `gold_extraction.csv` |
| Antes de ver rankings | Definir al menos 5 consultas en inglés | Sí | Sí | `queries.csv` |
| Iteración 4 | Juzgar los 50 libros en cada consulta (grados 0, 1, 2) | Sí | Sí | `qrels_50.csv` |
| Al final | Notebook, conclusiones y registro de revisión | Sí | Sí | `notebooks/experiments.ipynb`, `docs/review_log.md` |

### Orden y dependencias

```mermaid
flowchart LR
  M1[M1 Crawler] --> M2[M2 Downloader]
  M2 --> M3[M3 Clásico]
  M2 --> M4[M4 LLM]
  M3 --> M5[M5 Validación]
  M4 --> M5
  M3 --> M6[M6 Corpus]
  M4 --> M6
  M6 --> M7[M7 Búsqueda]
  M7 --> M8[M8 Evaluación]
```

Para trabajar en paralelo, cada módulo se desarrolla con archivos pequeños de prueba en `tests/fixtures/`, sin esperar al anterior.

## Contratos entre módulos

Acordarlos antes de programar. El detalle va en `docs/specifications/`.

| De → a | Archivo | Columnas o contenido |
|---|---|---|
| M1 → M2 | `urls.csv` | `doc_id`, `source_url`, `catalogue_url`, `discovered_at` |
| M2 → M3, M4 | HTML en `data/raw/books/` y `crawl_log.csv` | `doc_id`, `source_url`, `final_url`, `status`, `http_status`, `fetched_at`, `elapsed_ms`, `bytes`, `html_path`, `sha256`, `error` |
| M3, M4 → M5, M6 | `books_classical.csv`, `books_llm.csv` (mismo esquema) | `doc_id`, `book_id`, `title`, `category`, `description`, `price`, `currency`, `rating`, `available_stock`, `number_of_reviews`, `image_url`, `source_url`, `scraped_at` |
| M6 → M7 | Archivos de corpus | `doc_id`, `text` (metadatos aparte) |
| M7 → M8 | Rankings | `query_id`, `doc_id`, `rank`, `score`, `corpus`, `model` |

En M4, Ollama extrae los campos factuales salvo `description`, que se obtiene del HTML local con
la misma estructura `#product_description + p` de M3 y conserva el `<p>` original como evidencia.
El método de extracción se registra en `llm_evidence.jsonl`.

## Flujo por módulo (GitHub Flow)

1. Escribir juntos la especificación y crear el Issue asignado a quien desarrolla.
2. Crear la rama desde `main` actualizado, con el formato `M<n>/<Nombre>-<iniciales>`, por ejemplo `M1/Crawler-JA` (Dany usa sus iniciales).
3. Implementar y probar con *fixtures* o *mocks* (sin red ni API de LLM).
4. Abrir el Pull Request hacia `main`, enlazar el Issue y adjuntar evidencias.
5. Quien revisa ejecuta las pruebas, **aporta casos propios** y responde `Approve` o `Request changes`.
6. Integrar solo con aprobación y pruebas en verde. Cerrar el Issue y borrar la rama.
7. Anotar el módulo en `docs/review_log.md`, incluido el uso de IA.

No se permiten autoaprobaciones ni integraciones sin revisión.

## Reglas del experimento

- Solicitudes secuenciales, con al menos 1 segundo entre ellas **sumando los dos equipos**. Conviene que una sola persona haga la descarga y comparta la copia.
- No descargar imágenes, solo guardar sus URLs.
- Los experimentos usan la copia local del HTML.
- Los valores ausentes quedan vacíos; no se completan con suposiciones.
- El gold standard se congela antes de medir. Los selectores y prompts se ajustan con fichas fuera de la muestra de 50.

## Base reutilizable

Del [Proyecto-1B-RI](https://github.com/Andro2k/Proyecto-1B-RI), adaptando y volviendo a probar:

| Módulo | Qué se puede reutilizar |
|---|---|
| M7 | `preprocessing.py`, `inverted_index.py`, `models/bm25.py`, `embedder.py`, `vector_store.py` |
| M8 | `evaluation.py` (ya calcula Precision@k y NDCG con ganancia 2^rel − 1) |

## Instalación y pruebas

Requiere [uv](https://docs.astral.sh/uv/getting-started/installation/), que instala Python 3.12 y las dependencias fijadas en `uv.lock`. El CI ejecuta estas mismas comprobaciones en cada Pull Request (Ubuntu y Windows).

```bash
git clone https://github.com/DanyMolinaN/books-scraping-ri.git
cd books-scraping-ri
uv sync
uv run ruff check .
uv run ruff format --check .
uv run pytest
```

## Ejecución

Configura Ollama en `.env` a partir de `.env.example`. `LLM_TIMEOUT` es opcional y vale 120
segundos por defecto; en CPU puede necesitar un valor mayor según el modelo.

```bash
uv run python -m src.crawler        # M1: data/processed/urls.csv y las páginas del catálogo
uv run python -m src.downloader     # M2: HTML en data/raw/ y crawl_log.csv
uv run python -m src.classical_scraper  # M3: books_classical.csv (requiere la salida de M2)
uv run --env-file .env python -m src.llm_scraper --limit 1  # M4: extractor local Ollama
uv run --env-file .env python -m src.llm_scraper  # corrida completa; reanuda (--retry-failed repite fallos)
uv run python -m src.validation --preparar    # M5: data/muestra/ y data/variantes/
uv run python -m src.validation --robustez    # M5: métricas y robustez (requiere el gold)
uv run python -m src.report --latencias data/latencia  # M5: latencia del LLM de la corrida aparte
uv run python -m src.report                   # M5: docs/reports/M5-resultados.md
uv run python -m src.corpus                   # M6: data/processed/corpus/ (requiere M2, M3 y M4 v3)
uv run python -m src.retrieval --plantilla    # M7: qrels_50.csv vacío (requiere queries.csv)
uv run python -m src.retrieval                # M7: rankings.csv (requiere los qrels completos)
uv run python -m src.evaluation --segunda-pasada  # M8: plantillas de juicios de DM y JA
uv run python -m src.evaluation --desacuerdos     # M8: compara los dos juicios
uv run python -m src.evaluation                   # M8: métricas y docs/reports/M8-resultados.md
# Análisis y conclusiones de M8: docs/reports/M8-analisis.md
```

## Estructura

```
src/                 módulos M1 a M8
tests/fixtures/      datos pequeños para pruebas
data/raw/            HTML original (ignorado por git)
data/processed/      CSV y corpus
data/gold_standard/  muestra y anotaciones
docs/                arquitectura, diccionario, especificaciones y revisión
notebooks/           experimentos y resultados
.github/             plantilla de PR y CI
```

## Pendiente de acordar

- HTML original: [Release entrega-v1](https://github.com/DanyMolinaN/books-scraping-ri/releases/tag/entrega-v1), con `crawl_log.csv` como manifiesto de hashes.

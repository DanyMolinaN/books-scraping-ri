# M7 · Motor de búsqueda

**Desarrolla:** José Luis · **Revisa:** Dany · **Estado:** acordada (José Luis informó la luz
verde el 2026-12-27); sin contrastar con el enunciado.

## Propósito

Producir rankings reproducibles para las mismas consultas sobre los corpus de M6, con un modelo
léxico (BM25) y uno denso, para que M8 mida cuánto cambia la recuperación según la extracción.

## Entradas

| Archivo | Columnas | Uso |
|---|---|---|
| `data/processed/corpus/A50.csv`, `B50.csv`, `C50.csv` | `doc_id`, `text` | Documentos |
| `data/gold_standard/queries.csv` | `query_id`, `query` | Consultas en inglés, al menos 5 |
| `data/gold_standard/qrels_50.csv` | `query_id`, `doc_id`, `grade` | Solo se comprueba que esté completo |

Las consultas y los juicios los escriben las dos personas, antes de ver cualquier ranking. Ningún
agente los rellena. M7 se detiene si `qrels_50.csv` no tiene un grado 0, 1 o 2 para cada par de
consulta y documento. Los grados no influyen en los rankings.

## Sistemas

Tres corpus (A50, B50, C50) por dos modelos (`bm25`, `dense`): seis sistemas.

### BM25

- Preprocesamiento igual para documentos y consultas: minúsculas, tokens `[a-z0-9]+`, sin
  *stopwords* en inglés y *stemming* Snowball, adaptado de `preprocessing.py` de Proyecto-1B-RI.
- `idf = ln(1 + (N - df + 0.5) / (df + 0.5))`, `k1 = 1.2`, `b = 0.75`. No se ajustan.
- Los términos repetidos de la consulta cuentan una vez.
- Cada corpus tiene su propio índice.
- Un documento con puntuación 0 no aparece en el ranking.

### Denso

- Modelo `BAAI/bge-small-en-v1.5` con `fastembed` (ONNX, CPU), máximo 512 *tokens*.
- `passage_embed` para documentos y `query_embed` para consultas; vectores normalizados y coseno.
- Búsqueda exacta con NumPy: 50 documentos no necesitan FAISS.
- Aparecen los 50 documentos.
- Se cuenta cuántos documentos se truncan en cada corpus.

## Salidas

| Archivo | Contenido |
|---|---|
| `data/processed/rankings.csv` | `query_id`, `doc_id`, `rank` (desde 1), `score`, `corpus`, `model` |
| `data/processed/rankings_meta.json` | Modelo, versiones, parámetros, truncados y SHA-256 de las entradas |

Orden: `score` descendente y, en empate, `doc_id` ascendente. `score` se escribe con 6 decimales.
CSV en UTF-8, escrito de forma atómica y ordenado por `corpus`, `model`, `query_id` y `rank`.

## Errores

Si falta un archivo o una columna, hay un identificador repetido, una consulta vacía, menos de 5
consultas, corpus con distintos `doc_id` o qrels incompletos, M7 se detiene sin escribir nada.

## Ejecución prevista

```bash
uv run python -m src.retrieval
```

La primera vez descarga el modelo. Las pruebas usan un *embedder* falso, sin red.

## Criterios de aceptación

- [ ] El BM25 coincide con un ejemplo pequeño calculado a mano.
- [ ] Los empates se ordenan por `doc_id`.
- [ ] Dos ejecuciones en el mismo equipo producen el mismo `rankings.csv`.
- [ ] Sin qrels completos no se escribe ningún ranking.
- [ ] Las pruebas pasan sin red ni descarga del modelo.

## Decisiones

1. **Modelo denso:** `bge-small-en-v1.5`, porque admite 512 *tokens*.
2. **Alcance:** solo se ordenan los 50 documentos juzgados; A y B completos quedan fuera.
3. **Puntuación 0 en BM25:** se omiten; M8 sigue dividiendo P@5 entre 5.
4. **Ubicación:** `queries.csv` y `qrels_50.csv` en `data/gold_standard/`.

BM25 usa el factor `(k1 + 1)`, como en Proyecto-1B-RI. Los empates se deciden con la puntuación
redondeada a 6 decimales. `uv run python -m src.retrieval --plantilla` crea `qrels_50.csv` con
los pares y el grado vacío, sin sobrescribir uno existente.

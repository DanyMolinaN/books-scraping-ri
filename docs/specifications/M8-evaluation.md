# M8 · Evaluación

**Desarrolla:** Dany · **Revisa:** José Luis · **Estado:** propuesta, sin acordar. Hay dos puntos
[por decidir](#por-decidir).

## Propósito

Medir con P@5 y NDCG@10 cuánto cambia la recuperación de M7 según la extracción del texto (A, B o C)
y el modelo (BM25 o denso).

## Entradas

| Archivo | Columnas | Uso |
|---|---|---|
| `data/gold_standard/queries.csv` | `query_id`, `query` | 6 necesidades de información, escritas antes de ver rankings |
| `data/gold_standard/qrels_50.csv` | `query_id`, `doc_id`, `relevance` | Juicios 0, 1 o 2 de la muestra. No se modifican |
| `data/gold_standard/qrels_pool.csv` | `query_id`, `doc_id`, `relevance` | Juicios adicionales para el catálogo completo |
| `data/processed/rankings.csv` | `query_id`, `doc_id`, `rank`, `score`, `corpus`, `model` | Salida de M7 |
| `data/processed/rankings_meta.json` | `dense.truncated` | Limitaciones del informe |
| `data/processed/corpus/metadata.csv` | `doc_id`, `title`, `source_url`, `in_sample` | Plantilla de juicios |

## Dos evaluaciones separadas

| Alcance | Sistemas | Juicios |
|---|---|---|
| `muestra` | A50, B50 y C50, con `bm25` y `dense` | `qrels_50.csv` |
| `catalogo` | A y B completos, con `bm25` | `qrels_50.csv` más `qrels_pool.csv` |

Los valores de un alcance no se comparan con los del otro: cambian los documentos y el IDCG.

## Pooling

Los juicios existentes cubren los 50 libros de la muestra. Para `catalogo` se juntan, por consulta,
los 10 primeros de A y de B, y se juzgan los que están fuera de la muestra. Con los rankings actuales
son 79 pares.

`uv run python -m src.evaluation --pool` crea `qrels_pool.csv` con `query_id`, `doc_id`, `relevance`
vacía, `title` y `source_url`, ordenado por `query_id` y `doc_id`, sin sistema, posición ni
puntuación. No sobrescribe un archivo existente.

Los juicios los escriben personas, con la misma escala y sin consultar qué sistema devolvió cada
libro. Ningún agente los rellena ni los sugiere.

## Métricas

Las convenciones son las de `evaluation.py` de Proyecto-1B-RI:

- Relevante: grado 1 o 2.
- `P@5`: relevantes entre los 5 primeros, dividido siempre entre 5.
- `NDCG@10`: DCG@10 / IDCG@10, con ganancia `2^grado - 1` y descuento `1/log2(posición + 1)`.
- El IDCG usa todos los juicios de la consulta en ese alcance, no solo lo recuperado.
- Una posición sin resultado aporta 0. Una consulta sin resultados puntúa 0.
- Promedio: media simple de las 6 consultas.

## Salidas

| Archivo | Contenido |
|---|---|
| `data/processed/metrics_per_query.csv` | `scope`, `corpus`, `model`, `query_id`, `p_at_5`, `ndcg_at_10` |
| `data/processed/metrics_summary.csv` | `scope`, `corpus`, `model`, `queries`, `p_at_5`, `ndcg_at_10` |
| `docs/reports/M8-resultados.md` | Tablas por alcance y limitaciones |

Métricas con 4 decimales, orden por `scope`, `corpus`, `model` y `query_id`, UTF-8 y escritura
atómica. `uv run python -m src.evaluation` genera las tres.

## Errores

M8 se detiene sin escribir nada si falta un archivo o una columna, hay pares repetidos, un grado no es
0, 1 o 2, un resultado de los 10 primeros no tiene juicio, una consulta no tiene ningún relevante, o
`qrels_pool.csv` repite un documento de la muestra. Tampoco acepta un sistema o una consulta que falte
en `rankings.csv`, salvo una lista BM25 vacía.

## Limitaciones que el informe debe declarar

- **Truncado de A50:** el modelo denso corta en 512 *tokens* 17 de los 50 documentos de A50 y ninguno
  de B50 ni de C50. La diferencia densa entre corpus mezcla el efecto de la extracción con el del
  texto que el modelo no leyó.
- **Pooling:** en `catalogo` el ideal se calcula solo sobre lo juzgado; puede haber relevantes sin
  juzgar y un sistema nuevo no sería comparable sin ampliar el *pool*.
- **Juicios del pool:** se hacen con los rankings ya publicados en el repositorio, así que la
  ceguera depende de no abrirlos.
- **Juicios repartidos:** José Luis juzgó q1 a q3 y Dany q4 a q6; no hay medida de acuerdo.
- **Pocas consultas:** con 6, las diferencias se describen, sin afirmar significancia.
- **Corpus:** C50 tiene valores en español y repetidos; `11/22/63` no tiene título en B.

## Casos de prueba previstos

- [ ] Consulta con juicios {2, 1, 1} y ranking con grados 2, 0, 1: `P@5 = 0.4000` y
  `NDCG@10 = 0.8473` (DCG 3.5, IDCG 4.1309).
- [ ] Un relevante juzgado que no se recuperó baja el NDCG.
- [ ] Menos de 5 resultados y ninguno.
- [ ] La plantilla solo contiene pares del *pool* fuera de la muestra y no sobrescribe.
- [ ] Un documento sin juicio, un grado vacío o una consulta sin relevantes detienen M8.

## Criterios de aceptación

- [ ] Los valores del ejemplo coinciden con el cálculo a mano.
- [ ] Dos ejecuciones producen los mismos archivos.
- [ ] Las pruebas pasan sin red.
- [ ] El informe separa los dos alcances y declara las limitaciones.

## Por decidir

1. **Juicios de la muestra.** El paso 8 dice que ambos juzgan los 50 libros y se repartieron las
   consultas. Opciones: que cada uno juzgue en una columna aparte las consultas que le faltan y se
   resuelvan los desacuerdos, o confirmar con el profesor que el reparto es válido.
2. **Pooling.** El enunciado no dice cómo evaluar A y B completos con juicios de 50 libros. La
   propuesta de este documento debe consultarse con el profesor.

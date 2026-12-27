# M8 · Resultados

Generado con `uv run python -m src.evaluation`.

## Alcance: catalogo

| Corpus | Modelo | P@5 | NDCG@10 |
| --- | --- | --- | --- |
| A | bm25 | 0.6333 | 0.5875 |
| B | bm25 | 0.7667 | 0.6866 |

### Por consulta

| Corpus | Modelo | Consulta | P@5 | NDCG@10 |
| --- | --- | --- | --- | --- |
| A | bm25 | q1 | 0.6000 | 0.5430 |
| A | bm25 | q2 | 1.0000 | 1.0000 |
| A | bm25 | q3 | 0.4000 | 0.3500 |
| A | bm25 | q4 | 0.6000 | 0.5550 |
| A | bm25 | q5 | 0.4000 | 0.4895 |
| A | bm25 | q6 | 0.8000 | 0.5876 |
| B | bm25 | q1 | 0.6000 | 0.4981 |
| B | bm25 | q2 | 1.0000 | 0.9576 |
| B | bm25 | q3 | 0.8000 | 0.7833 |
| B | bm25 | q4 | 0.6000 | 0.5992 |
| B | bm25 | q5 | 0.8000 | 0.6719 |
| B | bm25 | q6 | 0.8000 | 0.6097 |

## Alcance: muestra

| Corpus | Modelo | P@5 | NDCG@10 |
| --- | --- | --- | --- |
| A50 | bm25 | 0.5000 | 0.5022 |
| A50 | dense | 0.7000 | 0.8057 |
| B50 | bm25 | 0.4333 | 0.5097 |
| B50 | dense | 0.6667 | 0.8300 |
| C50 | bm25 | 0.5000 | 0.5162 |
| C50 | dense | 0.7333 | 0.8570 |

### Por consulta

| Corpus | Modelo | Consulta | P@5 | NDCG@10 |
| --- | --- | --- | --- | --- |
| A50 | bm25 | q1 | 0.6000 | 0.6133 |
| A50 | bm25 | q2 | 0.6000 | 0.6091 |
| A50 | bm25 | q3 | 0.4000 | 0.5947 |
| A50 | bm25 | q4 | 0.4000 | 0.3361 |
| A50 | bm25 | q5 | 0.6000 | 0.5641 |
| A50 | bm25 | q6 | 0.4000 | 0.2955 |
| A50 | dense | q1 | 0.4000 | 0.7269 |
| A50 | dense | q2 | 0.8000 | 0.7659 |
| A50 | dense | q3 | 0.8000 | 0.8868 |
| A50 | dense | q4 | 1.0000 | 0.7557 |
| A50 | dense | q5 | 0.8000 | 0.8282 |
| A50 | dense | q6 | 0.4000 | 0.8705 |
| B50 | bm25 | q1 | 0.4000 | 0.7525 |
| B50 | bm25 | q2 | 0.4000 | 0.2154 |
| B50 | bm25 | q3 | 0.4000 | 0.5819 |
| B50 | bm25 | q4 | 0.8000 | 0.7731 |
| B50 | bm25 | q5 | 0.4000 | 0.6478 |
| B50 | bm25 | q6 | 0.2000 | 0.0875 |
| B50 | dense | q1 | 0.4000 | 0.7596 |
| B50 | dense | q2 | 0.6000 | 0.7962 |
| B50 | dense | q3 | 0.8000 | 0.8221 |
| B50 | dense | q4 | 1.0000 | 0.9053 |
| B50 | dense | q5 | 0.8000 | 0.8282 |
| B50 | dense | q6 | 0.4000 | 0.8685 |
| C50 | bm25 | q1 | 0.4000 | 0.7411 |
| C50 | bm25 | q2 | 0.6000 | 0.3751 |
| C50 | bm25 | q3 | 0.4000 | 0.5819 |
| C50 | bm25 | q4 | 1.0000 | 0.7931 |
| C50 | bm25 | q5 | 0.4000 | 0.5185 |
| C50 | bm25 | q6 | 0.2000 | 0.0875 |
| C50 | dense | q1 | 0.6000 | 0.8229 |
| C50 | dense | q2 | 0.8000 | 0.8232 |
| C50 | dense | q3 | 0.8000 | 0.8959 |
| C50 | dense | q4 | 1.0000 | 0.8634 |
| C50 | dense | q5 | 0.8000 | 0.8282 |
| C50 | dense | q6 | 0.4000 | 0.9084 |

Los valores de un alcance no se comparan con los del otro.

## Limitaciones

- Truncado a 512 *tokens* en el modelo denso (A50: 17, B50: 0, C50: 0, de 50 documentos). La diferencia
  densa entre corpus mezcla la extracción con el texto que el modelo no leyó.
- *Pooling*: 79 pares fuera de la muestra. El ideal de `catalogo` usa
  solo lo juzgado. Pendiente de confirmar con el profesor.
- Los juicios del *pool* y la segunda pasada se hicieron con los rankings ya publicados.
- Dos pasadas: 24 desacuerdos, resueltos antes de evaluar.
- Con 6 consultas las diferencias se describen, sin afirmar significancia.
- C50 tiene valores en español y repetidos; `11/22/63` no tiene título en B.

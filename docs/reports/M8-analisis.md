# M8 · Análisis y conclusiones

Lee las métricas de [M8-resultados.md](M8-resultados.md), que se genera solo. Este documento se
escribe a mano y M8 no lo sobrescribe. Las cifras son NDCG@10 salvo que se indique otra cosa.

## Extracción: A frente a B en el catálogo (BM25)

| Corpus | P@5 | NDCG@10 |
|---|---|---|
| A (texto de la página) | 0.6333 | 0.5875 |
| B (campos extraídos) | 0.7667 | 0.6866 |

B supera a A en 4 de 6 consultas y sube 0.099 en promedio. La mejora depende mucho de q3
(+0.433): sin ella, el promedio de las otras cinco sube solo 0.032.

### q3, *finding purpose and changing your life*

El aviso *«This is a demo website for web scraping purposes»* está en las 1000 páginas y el
*stemming* reduce *purposes* y *purpose* al mismo término. En A, ese término aparece en 1000
documentos y casi no discrimina; en B, en 22.

| Libro relevante | Puesto en A | Puesto en B |
|---|---|---|
| `b51ff5` *The Purpose Driven Life* | 333 | 2 |
| `1e11a3` *Unreasonable Hope* | 305 | 3 |
| `9484d5` *Man's Search for Meaning* | 93 | 4 |

El texto repetido de la plantilla anula una palabra central de la consulta. La longitud de los
documentos también cambia entre A y B, así que no se atribuye toda la diferencia a este efecto.

## Extracción: A50 frente a B50 en q2, *investigating a murder* (BM25)

Aquí B50 pierde 0.394. Recupera 5 documentos y A50 recupera 8. En `41a74c`, `c9f045` y `3e6d50`,
todos con grado 2, B no contiene *murder*. En A la palabra solo aparece en la lista de **otros
libros** al final de la página (*The Murder of Roger…*, *Murder at the 42nd…*).

A acierta en esos tres por texto que no describe el libro. Es una coincidencia favorable, no una
mejor representación. También muestra un límite de BM25: sin la palabra de la consulta, un libro
relevante puntúa 0.

## A50, B50 y C50

| Comparación (6 consultas) | Modelo | Gana | Pierde | Empata |
|---|---|---|---|---|
| B50 frente a A50 | BM25 | 3 | 3 | 0 |
| C50 frente a B50 | BM25 | 2 | 2 | 2 |
| B50 frente a A50 | denso | 3 | 2 | 1 |
| C50 frente a B50 | denso | 4 | 1 | 1 |

C50 con el modelo denso tiene el promedio más alto (0.8570), pero las diferencias con B50 (0.8300)
y A50 (0.8057) son pequeñas. Con 6 consultas no se puede afirmar que C sea mejor.

## Modelo: BM25 frente a denso

El modelo denso supera a BM25 en las 6 consultas con los tres corpus de la muestra. Es el patrón
más consistente del experimento. Una explicación probable, que no se comprobó, es que relaciona
expresiones distintas de una misma idea y BM25 exige coincidencia de términos.

## Conclusiones

1. Con BM25, extraer los campos ayudó en promedio en el catálogo, sobre todo al quitar texto de la
   plantilla. No ayudó en todas las consultas.
2. El texto ajeno al libro puede perjudicar (q3) o acertar por casualidad (q2).
3. En la muestra, cambiar de BM25 al modelo denso tuvo más efecto que cambiar de corpus.
4. Las inferencias del LLM (C50) no muestran una mejora clara con esta cantidad de consultas.

Se aplican las [limitaciones del informe](M8-resultados.md#limitaciones): truncado en A50,
*pooling*, juicios hechos con los rankings ya publicados y solo 6 consultas. La muestra y el
catálogo no se comparan entre sí.

**Juicios del *pool* no independientes:** Dany consultó las calificaciones de José Luis antes de
juzgar. La coincidencia entre ambos en esos 79 pares no mide un acuerdo independiente.

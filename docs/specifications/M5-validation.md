# M5 · Validación y robustez

**Desarrolla:** José Luis · **Revisa:** Dany · **Estado:** contrastada con el enunciado (§11).
Decisiones de José Luis; Dany integró el
resultado con el PR #31.

## Propósito

Medir cuánto aciertan el extractor clásico (M3) y el LLM (M4) frente al gold standard, y cómo
responden ante HTML alterado. M5 no modifica las salidas de M3 ni de M4.

## Entradas

| Archivo | Contenido |
|---|---|
| `data/gold_standard/sample_50.csv` | `doc_id` de las 50 fichas evaluadas |
| `data/gold_standard/gold_extraction.csv` | Anotación manual, con el esquema de `books_classical.csv` |
| `data/processed/books_classical.csv` | Salida de M3 |
| `data/processed/books_llm.csv` | Salida de M4 |

El gold standard lo anotan las dos personas a mano; ningún agente lo rellena ni lo corrige. Las fichas
usadas para ajustar selectores o prompts quedan fuera de la muestra.

## Comparación

Mismas 50 fichas y diez campos para M3 y M4 (500 comparaciones por método), alineados por `doc_id`:
`book_id`, `title`, `category`, `description`, `price`, `currency`, `rating`, `available_stock`,
`number_of_reviews` e `image_url`. Una ficha sin fila, o con los diez campos vacíos, no sale del
denominador y se cuenta como error de ejecución; sus campos se comparan como vacíos.

Reglas idénticas para ambos, fijadas antes de evaluar:

- Texto y URL: Unicode NFC y espacios colapsados; se distinguen mayúsculas.
- `currency`: sin distinguir mayúsculas.
- `price`: igualdad decimal. `rating`, `available_stock`, `number_of_reviews`: igualdad entera.
- Nulo es el campo vacío; cero no es nulo.

| Resultado | Gold | Salida |
|---|---|---|
| correcto | igual a la salida, o ambos vacíos | |
| omitido | con valor | vacía |
| erróneo | con valor | otro valor |
| inventado | vacío | con valor |

## Métricas

Por campo y globales:

- exactitud = correctos / campos evaluados;
- exactitud sobre presentes = correctos con valor en el gold / campos con valor en el gold;
- completitud = salidas no vacías con valor en el gold / campos con valor en el gold;
- número de omisiones, erróneos, inventados y errores de ejecución.

Además: tasa de valores sin evidencia, latencia media y mediana por documento (incluye preparación,
validación y reintentos; excluye la descarga) y costo de API si aplica.

## Robustez

10 fichas de la muestra y una copia local modificada de cada una: clases renombradas, elementos
reorganizados o ruido añadido, conservando todos los hechos (incluida la valoración). Se ejecutan M3
y M4 congelados sobre las 10 originales y las 10 variantes, y se informa
ΔAccuracy = Accuracy(modificado) − Accuracy(original). Los originales no se tocan.

Transformaciones: clases de título, precio, stock, valoración y tabla renombradas; filas de la tabla
invertidas; título envuelto en un `div`; un aviso sin datos al inicio del `body`.

Flujo: `--preparar` crea `data/muestra/` (50 originales, regenerable) y `data/variantes/` (10
modificadas, se versiona). M3 y M4 se ejecutan sobre ambas con `--data-dir`, sin cambiar su código.
Las métricas y `--robustez` leen las salidas originales de `data/processed`, que se versiona, así que
funcionan en un clon limpio; `--salidas` permite indicar otra carpeta. `--robustez` escribe
`data/processed/robustness.csv`.

## Salidas y entregables

- `data/processed/extraction_metrics.csv`: una fila por extractor y campo, más `global`.
- Tablas, gráfico de exactitud y latencia, y análisis de al menos cinco errores con evidencia del
  HTML (en el notebook).
- Copias modificadas y comparación de robustez.

`python -m src.report` genera `docs/reports/M5-resultados.md` (tablas, gráficos y errores). La latencia
del LLM sale de `data/processed/latencia_llm.csv`, que `python -m src.report --latencias data/latencia`
copia de la corrida aparte; incluye los reintentos y excluye el enriquecimiento. En M3 se mide al
generar el informe.

## Muestra y limitaciones

- La muestra se sorteó con la semilla 42 sobre `urls.csv` ordenado por `doc_id`, sin las 5 fichas de
  desarrollo y sin estratificar.
- Según la salida de M3, cubre 25 categorías y ninguna ficha tiene campos vacíos, así que los datos
  ausentes y los valores inventados casi no se ponen a prueba.
- El gold se anota después de haber ajustado M4 y de ejecutar M3 y M4 sobre la muestra, aunque el
  enunciado lo pide antes. Se anota sin mirar esas salidas y los extractores no se cambian después de
  ver las métricas.
- En M4, `description` sale del HTML sin usar el LLM: ese campo no compara los dos métodos.
- La latencia del LLM se midió en una corrida aparte, en el mismo equipo: no describe la ejecución que
  produjo los valores evaluados.

Las notas de anotación van en `data/gold_standard/annotation_notes.md`.

## Errores

Si falta un archivo, una columna, hay un `doc_id` repetido o una fila del gold no tiene `book_id` ni
`title`, M5 se detiene con un mensaje claro.

## Criterios de aceptación

- [ ] Métricas comprobadas con un ejemplo pequeño calculado a mano.
- [ ] Ambos extractores se evalúan con las mismas reglas y la misma muestra.
- [ ] Las pruebas usan *fixtures*, sin red ni Ollama.

## Decisiones

- Las reglas de comparación son las de esta especificación y no cambian después de ver métricas.
- La muestra es la sorteada con la semilla 42 y no se vuelve a sortear.
- La latencia del LLM se vuelve a medir sobre las 50 fichas en una copia aparte (`data/latencia/`,
  sin versionar). De esa corrida solo se usan las latencias; los valores evaluados no cambian.
- M3 no produce evidencias: la tasa de valores sin evidencia no aplica.

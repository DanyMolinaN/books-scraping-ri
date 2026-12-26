# M5 · Validación y robustez

**Desarrolla:** José Luis · **Revisa:** Dany · **Estado:** propuesta, pendiente de acuerdo y de
contrastar con el enunciado.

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

## Comparación (propuesta)

- Se unen las filas por `doc_id`. Una ficha de la muestra sin fila en un extractor cuenta como fallo.
- Campos evaluados: `book_id`, `title`, `category`, `description`, `price`, `currency`, `rating`,
  `available_stock`, `number_of_reviews` e `image_url`.
- Texto: se compara tras normalizar Unicode (NFC) y colapsar espacios; se distinguen mayúsculas.
- `price`: igualdad decimal. `rating`, `available_stock`, `number_of_reviews`: igualdad entera.
- Cada par se clasifica como correcto, incorrecto, omitido (hay valor en el gold y no en la salida),
  inventado (hay valor en la salida y no en el gold) o ausente en ambos.

## Métricas (propuesta)

Por extractor y campo, con `correctos`, `incorrectos`, `omitidos` e `inventados`:

- precisión = correctos / (correctos + incorrectos + inventados)
- recall = correctos / (correctos + incorrectos + omitidos)
- F1 = media armónica de las dos; si un denominador es cero, la métrica queda vacía.

Además, la proporción de fichas con todos los campos correctos.

## Robustez (propuesta)

Sobre copias en memoria del HTML local se aplican alteraciones deterministas, una por vez:

1. Cambiar el nombre de las clases CSS de precio y disponibilidad.
2. Envolver el bloque principal en un `div` adicional.
3. Cambiar el orden de las filas de la tabla de información.
4. Quitar el bloque de descripción.

Se mide cuántos campos siguen correctos respecto al gold. Los originales no se modifican.

## Salidas (propuesta)

`data/processed/extraction_metrics.csv` (`extractor`, `field`, conteos, `precision`, `recall`, `f1`) y
`data/processed/robustness.csv` (las mismas columnas más `perturbation`).

## Errores

Si falta un archivo, una columna o hay un `doc_id` repetido, M5 se detiene con un mensaje claro.

## Criterios de aceptación

- [ ] Métricas reproducibles y comprobadas con un caso calculado a mano.
- [ ] Ambos extractores se evalúan con las mismas reglas y la misma muestra.
- [ ] Las pruebas usan *fixtures*, sin red ni Ollama.

## Por acordar

- Qué métricas y qué pruebas de robustez exige el enunciado.
- Cómo se eligen las 50 fichas (propuesta: sorteo con semilla fija sobre `urls.csv`).
- Si la robustez incluye M4, que requiere ejecutar Ollama sobre cada ficha alterada.

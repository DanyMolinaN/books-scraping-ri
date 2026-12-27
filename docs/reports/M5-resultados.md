# M5 · Resultados

## Resumen

| Métrica | Clásico | LLM |
| --- | --- | --- |
| Exactitud global | 100.0% | 79.4% |
| Exactitud sobre campos presentes | 100.0% | 79.4% |
| Completitud sobre campos presentes | 100.0% | 80.6% |
| Campos omitidos | 0 | 97 |
| Valores erróneos | 0 | 6 |
| Valores inventados | 0 | 0 |
| Errores de ejecución | 0 | 1 |
| Latencia media (s/doc) | 0.011 (50 fichas) | 160.634 (50 fichas) |
| Latencia mediana (s/doc) | 0.008 (50 fichas) | 140.117 (50 fichas) |
| Costo de API por documento | 0 (ejecución local) | 0 (ejecución local) |

Las latencias no son comparables ficha a ficha: la del LLM cubre 50 de 50 fichas (incluye reintentos; excluye descarga y enriquecimiento) y la del clásico, 50.

Valores del LLM sin evidencia verificada (descartados): 87 de 392 (22.2%). En el clásico no aplica: no produce evidencias.

## Gráficos

```mermaid
xychart-beta
  title "Exactitud global"
  x-axis ["Clásico", "LLM"]
  y-axis "exactitud" 0 --> 1.000
  bar [1.000, 0.794]
```

```mermaid
xychart-beta
  title "Latencia mediana"
  x-axis ["Clásico", "LLM"]
  y-axis "segundos por ficha" 0 --> 154.129
  bar [0.008, 140.117]
```

## Por campo

| Extractor | Campo | Exactitud | Completitud | Omitidos | Erróneos | Inventados |
| --- | --- | --- | --- | --- | --- | --- |
| Clásico | book_id | 100.0% | 100.0% | 0 | 0 | 0 |
| Clásico | title | 100.0% | 100.0% | 0 | 0 | 0 |
| Clásico | category | 100.0% | 100.0% | 0 | 0 | 0 |
| Clásico | description | 100.0% | 100.0% | 0 | 0 | 0 |
| Clásico | price | 100.0% | 100.0% | 0 | 0 | 0 |
| Clásico | currency | 100.0% | 100.0% | 0 | 0 | 0 |
| Clásico | rating | 100.0% | 100.0% | 0 | 0 | 0 |
| Clásico | available_stock | 100.0% | 100.0% | 0 | 0 | 0 |
| Clásico | number_of_reviews | 100.0% | 100.0% | 0 | 0 | 0 |
| Clásico | image_url | 100.0% | 100.0% | 0 | 0 | 0 |
| Clásico | global | 100.0% | 100.0% | 0 | 0 | 0 |
| LLM | book_id | 98.0% | 98.0% | 1 | 0 | 0 |
| LLM | title | 94.0% | 94.0% | 3 | 0 | 0 |
| LLM | category | 86.0% | 98.0% | 1 | 6 | 0 |
| LLM | description | 98.0% | 98.0% | 1 | 0 | 0 |
| LLM | price | 98.0% | 98.0% | 1 | 0 | 0 |
| LLM | currency | 98.0% | 98.0% | 1 | 0 | 0 |
| LLM | rating | 96.0% | 96.0% | 2 | 0 | 0 |
| LLM | available_stock | 14.0% | 14.0% | 43 | 0 | 0 |
| LLM | number_of_reviews | 98.0% | 98.0% | 1 | 0 | 0 |
| LLM | image_url | 14.0% | 14.0% | 43 | 0 | 0 |
| LLM | global | 79.4% | 80.6% | 97 | 6 | 0 |

## Robustez

| Extractor | Campo | Original | Modificado | Δ exactitud |
| --- | --- | --- | --- | --- |
| Clásico | book_id | 100.0% | 0.0% | -1.000 |
| Clásico | title | 100.0% | 0.0% | -1.000 |
| Clásico | category | 100.0% | 100.0% | +0.000 |
| Clásico | description | 100.0% | 100.0% | +0.000 |
| Clásico | price | 100.0% | 0.0% | -1.000 |
| Clásico | currency | 100.0% | 0.0% | -1.000 |
| Clásico | rating | 100.0% | 0.0% | -1.000 |
| Clásico | available_stock | 100.0% | 0.0% | -1.000 |
| Clásico | number_of_reviews | 100.0% | 0.0% | -1.000 |
| Clásico | image_url | 100.0% | 100.0% | +0.000 |
| Clásico | global | 100.0% | 30.0% | -0.700 |
| LLM | book_id | 100.0% | 100.0% | +0.000 |
| LLM | title | 100.0% | 100.0% | +0.000 |
| LLM | category | 90.0% | 70.0% | -0.200 |
| LLM | description | 100.0% | 100.0% | +0.000 |
| LLM | price | 100.0% | 90.0% | -0.100 |
| LLM | currency | 100.0% | 90.0% | -0.100 |
| LLM | rating | 100.0% | 90.0% | -0.100 |
| LLM | available_stock | 30.0% | 100.0% | +0.700 |
| LLM | number_of_reviews | 100.0% | 90.0% | -0.100 |
| LLM | image_url | 20.0% | 40.0% | +0.200 |
| LLM | global | 84.0% | 87.0% | +0.030 |

## Errores para analizar

| Extractor | doc_id | Campo | Tipo | Gold | Salida | Evidencia en HTML |
| --- | --- | --- | --- | --- | --- | --- |
| LLM | 020cedda5d517ae3 | available_stock | omitted | 15 |  | `<p class="instock availability"> <i class="icon-ok"></i> In stock (15 available) </p>` |
| LLM | 020cedda5d517ae3 | image_url | omitted | https://books.toscrape.com/media/cache/26/a6/26a6c3227af6934 |  | `<img alt="Batman: The Long Halloween (Batman)" src="../../media/cache/26/a6/26a6c3227af69348c542bc4e094279a4.jpg"/>` |
| LLM | 24da5a9e197665af | category | wrong | Add a comment | Books | `<a href="../category/books/add-a-comment_18/index.html">Add a comment</a>` |
| LLM | 2a5a019f5559ce4d | book_id | omitted | 7e9579921e5407cb |  | `<tr> <th>UPC</th><td>7e9579921e5407cb</td> </tr>` |
| LLM | 2a5a019f5559ce4d | title | omitted | Cinder (The Lunar Chronicles #1) |  | `<h1>Cinder (The Lunar Chronicles #1)</h1>` |
| LLM | 2a5a019f5559ce4d | description | omitted | Humans and androids crowd the raucous streets of New Beijing |  | `<p>Humans and androids crowd the raucous streets of New Beijing. A deadly plague ravages the population. From space, a ruthless lunar people watch, waiting to make their move. No one knows that Earth’` |
| LLM | 2a5a019f5559ce4d | price | omitted | 26.09 |  | `<p class="price_color">£26.09</p>` |
| LLM | 2a5a019f5559ce4d | currency | omitted | GBP |  | `<p class="price_color">£26.09</p>` |
| LLM | 2a5a019f5559ce4d | rating | omitted | 1 |  | `<p class="star-rating One"> <i class="icon-star"></i> <i class="icon-star"></i> <i class="icon-star"></i> <i class="icon-star"></i> <i class="icon-star"></i> <!-- <small><a href="/catalogue/cinder-the` |
| LLM | 2a5a019f5559ce4d | number_of_reviews | omitted | 0 |  | `<tr> <th>Number of reviews</th> <td>0</td> </tr>` |

## Análisis

| # | Extractor | doc_id | Campo | Evidencia en el HTML | Causa |
|---|---|---|---|---|---|
| 1 | LLM | `020cedda5d517ae3` | `available_stock` | `<p class="instock availability">` con «In stock (15 available)» | El valor propuesto era correcto, pero la cita añadía etiquetas `<strong>` que no existen. Se descartó. |
| 2 | LLM | `020cedda5d517ae3` | `image_url` | `<img alt="…" src="../../media/cache/26/a6/…jpg"/>` | La cita cambiaba el orden de los atributos (`src` antes de `alt`) y el valor era solo el final de la ruta. |
| 3 | LLM | `24da5a9e197665af` | `category` | `<a href="../category/books/add-a-comment_18/index.html">Add a comment</a>` | El modelo tomó «Books», que también está en la página. La cita era literal y el error pasó la verificación. |
| 4 | LLM | `2a5a019f5559ce4d` | `title` y los demás | `<h1>Cinder (The Lunar Chronicles #1)</h1>` | La respuesta JSON quedó cortada en los intentos y la ficha se perdió entera, incluida `description`, que no usa el modelo. |
| 5 | LLM | `3b08eb6f24e9eb65` | `title` | `<h1>…</h1>` | La cita envolvía el `<h1>` en un `<p>` que no existe en la página. |

### Lectura de los errores

- El LLM acierta 397 de 500 campos. De sus 103 fallos, 86 están en `available_stock` e `image_url`; en
  los otros ocho campos acierta 383 de 400 (95,8 %).
- En esos dos campos el fallo principal es la cita, no la lectura: el modelo reescribe el HTML. En
  `available_stock` la alternativa del verificador tampoco sirve, porque el texto está solo en su
  línea y repetir el valor no cuenta como evidencia.
- Una cita literal no garantiza un valor correcto: los 6 valores erróneos son `category` = «Books».

## Conclusiones

- En estas 50 fichas el extractor clásico acierta más (100 % frente a 79,4 %) y es mucho más rápido
  (mediana de 0,008 s frente a 140 s). El LLM no inventó valores en campos vacíos, pero la muestra
  casi no tiene campos vacíos y eso apenas se puso a prueba.
- Con HTML alterado el clásico cae de 100 % a 30 %: depende de las clases que se renombraron. Conserva
  `category`, `description` e `image_url`.
- El cambio global del LLM (+0,03) oculta movimientos opuestos: `category` baja 0,2 y cuatro campos
  bajan 0,1, mientras `available_stock` sube 0,7 e `image_url` 0,2. La subida no demuestra mayor
  robustez: las variantes se reescribieron con BeautifulSoup, y es posible que ese formato le resulte
  más fácil de citar. No se comprobó.
- Para este sitio, de estructura uniforme, conviene el clásico. Su debilidad es el mantenimiento si
  cambian las clases.

### Limitaciones

- La robustez usa 10 fichas (cada una pesa 10 puntos) y una sola combinación de transformaciones,
  que toca justo las clases que usa el clásico.
- La latencia del LLM se midió en una corrida aparte, en el mismo equipo. A 160,6 s de media, 1.000
  fichas tomarían unas 45 horas en ese equipo.
- `description` no compara los dos métodos: ambos la extraen sin LLM.
- Los resultados valen para `qwen2.5:3b` con el prompt `m4-v16`.

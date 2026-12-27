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

_Escribir la causa de al menos cinco de los errores anteriores._

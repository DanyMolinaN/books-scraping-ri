# Registro de revisión y uso de IA

| Módulo | Issue | PR | Revisión | Pruebas | Commit | Responsable |
|---|---|---|---|---|---|---|
| M1. Crawler | #2 | #3, #4 | Aprobado por Dany (integró el #4) | `tests/test_crawler.py` | `1a03500` | José Luis |
| M2. Downloader | | #9 | Integrado sin *review* de José Luis registrada | `tests/test_downloader.py`: 10 pruebas | | Dany Molina |
| M3. Extractor clásico | #6 | #7 | Integrado por Dany, sin *review* registrada | `tests/test_classical_scraper.py` | `3f16e49` | José Luis |

## Uso de IA fuera de los módulos

| Qué | Herramienta | Verificación | Revisión humana |
|---|---|---|---|
| README, CI, plantillas y `AGENTS.md` | Claude | `ruff` y `pytest` en un entorno limpio | Pendiente |

### M1. Crawler: uso de IA
- **Pedido:** especificación, pruebas e implementación del crawler.
- **Herramienta:** Claude.
- **Verificado:** pruebas con un sitio simulado (fallaban antes de implementar) y `ruff`.
- **Ejecución real (José Luis, 2026-12-25, Windows):** 50 páginas, 1.000 URLs, 0 duplicados y 0 errores.
- **Comprobado sobre el sitio:** `robots.txt` responde 404, paginación relativa y última página sin «next».
- **Resultado de la revisión:** Dany aprobó M1 e integró el PR #4 el 2026-12-25. No pidió cambios ni añadió
  casos de prueba propios, y la aprobación no quedó registrada como *review* en GitHub.

### M1. Crawler: incidencia de revisión
El [PR #3](https://github.com/DanyMolinaN/books-scraping-ri/pull/3) (Issue #2) lo integró José Luis
el 2026-12-25 sin ninguna revisión. La revisión de Dany se hizo en el
[PR #4](https://github.com/DanyMolinaN/books-scraping-ri/pull/4) sobre M1 completo, ya integrado.

## M2 Downloader

| Aspecto | Registro |
|---|---|
| Solicitud a la IA | Ejecutar las pruebas preparadas, completar la especificación M2 y marcar el estado de Dany Molina. |
| Cambios aceptados | Especificación del módulo, estado En curso, utilidades compartidas y integración del archivo de pruebas con pytest. |
| Errores detectados | Python 3.10 en lugar de 3.12, `bs4` ausente en el entorno temporal y nombre de archivo incompatible con el descubrimiento de pytest. |
| Verificación | Python 3.12, `tests/test_downloader.py` 10/10 y suite completa con mocks sin red. |
| Pendiente | Revisión humana de José Luis y ejecución real fuera de la suite de mocks. |

### M2. Downloader: casos de revisión
- **Pedido:** revisar M2 y proponer casos propios para José Luis.
- **Herramienta:** Claude.
- **Verificado:** `tests/test_downloader_revision.py` con mocks, sin red: 2 casos pasan y 4 quedan como
  `xfail`. No se ejecutó la descarga real.
- **Decisión:** pendiente de José Luis.

### M3. Extractor clásico: uso de IA
- **Pedido:** especificación, pruebas e implementación del extractor.
- **Herramienta:** Claude.
- **Verificado:** 8 pruebas sin red (fallaban antes de implementar), `ruff` y extracción de 5 fichas
  reales con SHA-256 coincidente: 5 extraídas, 0 fallos.
- **Aceptado o rechazado:** pendiente de la revisión de José Luis y Dany.

### M3. Extractor clásico: casos de revisión de Dany
- **Pedido:** añadir casos de revisión propios basados en la especificación y las pruebas existentes.
- **Casos añadidos:** resolución de imagen contra `final_url` sin alterar `source_url`, reutilización
  de una copia local aunque `html_path` apunte a una ubicación anterior y reseñas no numéricas vacías.
- **Verificación:** `uv run pytest tests/test_classical_scraper.py -q`: 11 aprobadas;
  `uv run pytest`: 28 aprobadas; `uv run ruff check .` y `uv run ruff format --check .`: aprobados.
- **Resultado:** Dany integró el PR #7 el 2026-12-25. No dejó comentarios, casos de prueba propios ni una
  aprobación registrada en GitHub.

### M4. Extractor LLM: especificación
- **Pedido:** abrir M4 con una especificación acordada antes de programar.
- **Fuente:** parche `docs(llm): proponer la especificación de M4` compartido por Dany; adaptado en la
  rama M4 para reflejar el estado actual de M2 y el Issue #12.
- **Requisitos:** Ollama local, JSON validado con Pydantic, `temperature=0`, semilla fija, `num_ctx`
  explícito, máximo de 3 intentos ante respuesta inválida, evidencia por campo verificada tras
  decodificar entidades HTML y enriquecimiento separado como inferencia.
- **Verificación:** contrastada con README, M2/M3 y los requisitos compartidos por Dany. No se ejecutó
  el modelo ni se implementó código.
- **Acuerdo de Dany y José Luis:** usar `qwen2.5:3b` local; timeout de 120 s; máximo 3 intentos con
  esperas de 1 y 2 s; evidencia inválida deja el campo vacío; inferencias separadas para M6.
- **Implementación:** `pydantic==2.14.4` añadido y baseline verificado; modelo aún no ejecutado.

### M4. Extractor LLM: ejecución, reintentos y reanudación
- **Pedido a la IA:** implementar `--limit`, extracción desde el HTML local, reintentos limitados y
  reanudación por hash, modelo y versión de prompt.
- **Herramienta:** Copilot SDK en VS Code.
- **Implementado:** CLI M4, CSV factual con el contrato de M3, evidencia JSONL con metadatos de
  ejecución, validación contra el HTML original y persistencia atómica. Los campos con evidencia
  válida se conservan; los que fallan quedan vacíos. Ollama se simula en las pruebas.
- **Verificado:** 25 pruebas M4 focalizadas; suite completa `uv run pytest`: 65 aprobadas y 4
  `xfail`; `uv run ruff check .` y `uv run ruff format --check .`: aprobados.
- **No ejecutado:** inferencia real con Ollama; las pruebas no usan red ni descargan modelos.
- **Revisión humana:** pendiente.

### M4. Extractor LLM: enriquecimiento separado
- **Pedido a la IA:** completar `books_enriched.jsonl` sin mezclar inferencias con los hechos y
  reanudar por hash, modelo y versión de prompt.
- **Herramienta:** Copilot SDK en VS Code.
- **Implementado:** enriquecimiento Pydantic independiente, derivado solo de campos factuales
  verificados; escritura JSONL aparte, reintentos ante JSON/esquema inválido y caché independiente
  que también invalida cuando cambia el prompt factual.
- **Verificado:** `uv run pytest`: 68 aprobadas y 4 `xfail`; `uv run ruff check .` y
  `uv run ruff format --check .`: aprobados.
- **No ejecutado:** inferencia real con Ollama; se usaron respuestas simuladas, sin red.
- **Revisión humana:** pendiente.

### M4. Extractor LLM: ejecución real y ajustes
- **Pedido a la IA:** ejecutar M4 con Ollama real y actualizar los archivos vinculados a partir del
  resultado, sin tratar pruebas simuladas como evidencia de funcionamiento real.
- **Ejecución real:** se adquirió una ficha con M2 (`doc_id` `8496bf8dba16cd78`) y se validó su
  SHA-256. `gemma3:latest` agotó dos solicitudes con el timeout normal de 120 s; una tercera
  ejecución real con timeout temporal de 300 s terminó con una fila parcial y fallos de evidencia.
- **Resultado observado:** quedaron verificados título, precio e imagen; moneda derivada `GBP`.
  UPC, categoría, descripción, calificación, stock y reseñas quedaron vacíos. El enriquecimiento
  produjo listas vacías. M3, sobre el mismo HTML local, coincidió en título, precio, moneda e imagen.
- **Incidencias detectadas:** los reintentos repetían el prompt sin explicar qué falló; el JSONL
  descartaba el candidato de evidencia inválida; el timeout de CLI no se podía configurar.
- **Ajustes realizados:** versión de prompt M4 `m4-v2`, feedback con nombres de campos fallidos,
  conservación de `source_value`/`evidence` para auditoría, y variable `LLM_TIMEOUT` (120 s por
  defecto). Los valores no verificados siguen vacíos en el CSV factual.
- **Verificación del ajuste v2:** la reejecución real se documenta a continuación; la nueva versión
  v3 del prompt todavía no se ha ejecutado con Ollama.
- **Revisión humana:** pendiente.

### M4. Diagnóstico de evidencia con Gemma real
- **Ejecución real:** se volvió a ejecutar M4 con `gemma3:latest`, el HTML local y `LLM_TIMEOUT=300`.
  El proceso escribió una fila parcial y completó la etapa de enriquecimiento.
- **Diagnóstico de los 8 campos rechazados:** las citas de `book_id`, `category`, `description`,
  `price`, `rating`, `available_stock`, `number_of_reviews` e `image_url` no eran subcadenas
  literales del HTML. En `category` el valor no aparecía en la cita; en `rating` devolvió `5`
  en vez de la palabra de origen `Three`. El precio omitió `£` en `source_value` y la imagen no
  incluyó toda la ruta `src`.
- **Cambio guiado por el resultado:** versión de extracción `m4-v3`; el prompt ahora exige citas
  contiguas con comillas y entidades exactas y describe el dato de origen esperado para cada campo.
  Los reintentos reciben los campos y motivos concretos de rechazo; el JSONL conserva candidatos
  fallidos y su diagnóstico, sin permitir que pasen al CSV.
- **Timeout:** `.env.example` documenta `LLM_TIMEOUT=120` por defecto y la CLI permite aumentarlo
  para modelos lentos; la ejecución real con Gemma usó 300 s.
- **Verificación tras `m4-v3`:** `uv run pytest tests/test_llm_scraper.py -q`: 30 aprobadas;
  `uv run pytest`: 70 aprobadas y 4 `xfail`; `uv run ruff check .` y
  `uv run ruff format --check .`: aprobados.

### M4. Ajuste de prompt tras la segunda ejecución real
- **Resultado real de `m4-v3`:** 3 de 9 campos de modelo quedaron verificados (título, descripción
  y precio); moneda se derivó del precio. El enriquecimiento produjo listas no vacías. Los seis
  fallos restantes incluían citas reescritas con espacios o estructura alterada; para imagen, el
  modelo devolvió una URL absoluta que no aparecía en la cita `src` relativa.
- **Ajuste:** prompt `m4-v4` pide la cita literal contigua más corta (el valor exacto si está en el
  HTML) y refuerza que `image_url` debe ser el `src` relativo. No se relaja la verificación.
- **Ejecución real de `m4-v4` (2026-12-25):** `uv run python -m src.llm_scraper --limit 1`,
  con `gemma3:latest`, `LLM_BASE_URL=http://127.0.0.1:11434` y `LLM_TIMEOUT=300`. Se procesó
  únicamente `doc_id` `8496bf8dba16cd78`; el HTML local conservó el SHA-256 esperado
  `a6e572bec156bf80ff3149b89b6d218cdcf8866ccc26ccf69a5431db8e142c6a`.
- **Resultado real:** quedaron verificados 5 de 9 campos factuales del modelo: título, descripción,
  precio, calificación e imagen. Moneda `GBP` se derivó del precio. `book_id`, categoría,
  disponibilidad y número de reseñas quedaron vacíos porque la evidencia no pasó la verificación
  literal o no contenía el valor. La evidencia conserva los candidatos y el motivo de rechazo.
  Frente a los 3 de 9 campos verificados con `m4-v3`, mejoraron dos campos en esta ficha.
- **Enriquecimiento real:** `books_enriched.jsonl` terminó con estado `ok` en un intento y listas
  no vacías para `topics`, `keywords` y `audience`. M3, sobre el mismo HTML local, tenía los nueve
  campos factuales completos.
- **Resultado del comando:** código de salida 1, esperado por los campos sin evidencia válida;
  no fue una indisponibilidad de Ollama. Solo se evaluó una ficha, por lo que esto no permite
  generalizar la tasa de extracción.
- **Verificación automatizada del código:** `uv run pytest tests/test_llm_scraper.py -q`:
  30 aprobadas; `uv run pytest`: 70 aprobadas y 4 `xfail`; `uv run ruff check .`,
  `uv run ruff format --check .` y `git diff --check`: aprobados.
- **Conclusión:** `m4-v4` mejora el resultado de esta ficha, pero M4 aún no logra extracción factual
  completa con el modelo real. No se relajó la validación ni se aceptaron los cuatro campos fallidos.

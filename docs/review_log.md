# Registro de revisión y uso de IA

| Módulo | Issue | PR | Revisión | Pruebas | Commit | Responsable |
|---|---|---|---|---|---|---|
| M1. Crawler | #2 | #3, #4 | Aprobado por Dany (integró el #4) | `tests/test_crawler.py` | `1a03500` | José Luis |
| M2. Downloader | #10, #13 | #9 | Revisado por José Luis tras integrarse: cambios solicitados (#10), corregidos y verificados por José Luis | `tests/test_downloader.py`, `test_downloader_revision.py` | `820a346` | Dany |
| M3. Extractor clásico | #6 | #7 | Aprobado por Dany | `tests/test_classical_scraper.py` | `3f16e49` | José Luis |
| M4. Extractor LLM | #12 | #16, #26, #27 | Revisado por José Luis: hallazgos en #16, corregidos; aprobó #27 | `tests/test_llm_scraper.py`, `test_llm_revision.py` | `0b7d8d9` | Dany |
| M5. Validación | #18 | #19, #22, #31 | Revisado por Dany en #19; aprobó #31 e integró #22 y #31 | `tests/test_validation.py`, `test_validation_revision.py` | `c97cc4a` | José Luis |
| M6. Corpus | #23 | #29 | Aprobado por José Luis | `tests/test_corpus.py` | `6db8c76` | Dany |
| M7. Búsqueda | #33 | #32 | Aprobado por Dany, con casos propios | `tests/test_retrieval.py` | `e5d6afb` | José Luis |
| M8. Evaluación | #37 | #38 | Aprobado por José Luis | `tests/test_evaluation.py` | `e620e00` | Dany |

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
- **Decisión (José Luis, 2026-12-25):** solicitar cambios; los cuatro `xfail` se corrigen en el Issue #10.
  La revisión es posterior a la integración del PR #9.
- **Correcciones (Issue #10):** propuestas por Claude; los cuatro casos pasan sin `xfail`, con mocks.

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

### M4. Validación de evidencia y protección de reanudación
- **Ejecución real de `m4-v5`:** sobre el mismo HTML y `gemma3:latest`, el programa terminó sin
  errores y marcó los diez registros de evidencia (nueve campos del modelo y moneda derivada) como
  verificados. Al comparar con M3 se detectó que `category` era la ruta `../category/books_1/index.html`,
  no la etiqueta visible `Poetry`. La coincidencia literal por sí sola no bastaba para aceptar ese
  campo.
- **Ajustes de `m4-v6`:** el prompt aclara que `category` es la etiqueta visible del enlace de
  categoría más profundo; el código rechaza valores con forma de ruta/URL. Si una cita propuesta no
  es literal, solo se usa `source_value` como evidencia alternativa si ese valor aparece literalmente
  en el HTML; se conserva además la cita original en `candidate_evidence`. No se infiere ni se
  completa ningún valor por reglas.
- **Reanudación y fallos:** `CLEANING_VERSION` ahora forma parte de la clave de caché y los JSONL
  registran la versión. Se eliminó el parámetro `status` sin uso de `_evidence_rows`. Los dos
  intentos reales de Gemma agotaron los timeouts de 300 y 600 s. El primero expuso que la
  persistencia podía reemplazar salidas previas por archivos vacíos; `persist_partial` ahora las
  conserva si aún no hay resultados nuevos, cubierto por una prueba.
- **Ejecución real de `m4-v6`:** con el modelo acordado `qwen2.5:3b`, `LLM_TIMEOUT=600` y una sola
  ficha local, el comando terminó con código 0 en dos intentos. Los diez registros de evidencia
  (nueve campos y moneda derivada) pasaron la comprobación literal; categoría fue `Poetry`. El hash
  de entrada coincide y el enriquecimiento terminó en un intento con listas no vacías.
- **Problema restante detectado por comparación con M3:** la descripción de M4 tenía 390 caracteres
  frente a los 1.017 del párrafo completo de M3. Aunque era un fragmento literal, estaba truncada.
  `m4-v7` añade una comprobación de que la descripción coincida con el contenido completo de un
  párrafo del HTML y feedback explícito para no resumir ni cortar.
- **Ejecución real de `m4-v7`:** Qwen volvió a entregar una descripción parcial; el verificador
  rechazó el párrafo y el comando terminó con código 1, sin aceptar el prefijo como descripción
  completa.
- **Ajuste `m4-v8`:** los reintentos ahora usan un modelo Pydantic parcial y piden corregir solo
  los campos que fallaron, conservando los campos previos válidos. Se añadió una prueba que confirma
  que la respuesta parcial se fusiona con los otros campos.
- **Ejecución real de `m4-v8`:** Qwen siguió devolviendo 390 caracteres en la descripción aun con
  el esquema parcial; el campo se rechazó y el comando terminó con código 1. Una solicitud
  diagnóstica con `num_predict=2048` informó `done_reason=stop`, `eval_count=190` y la misma longitud,
  por lo que no se atribuyó el recorte a un límite de salida.
- **Ajuste `m4-v9`:** se aclaró que la descripción es el párrafo después del encabezado
  `Product Description`, preservando texto repetido y el sufijo `...more`.
- **Ejecución real de `m4-v9`:** Qwen devolvió 641 de 1.017 caracteres, comenzando en el offset 376
  (omitió la primera aparición repetida); el verificador rechazó el valor. El comando terminó con
  código 1.
- **Ajuste `m4-v10`:** el error ahora informa longitud y posición del fragmento y el prompt de
  reparación pide volver al primer carácter, incluyendo el texto previo a la repetición.
- **Ejecución real de `m4-v10`:** Qwen repitió 641 de 1.017 caracteres desde la posición 376; el
  error específico quedó registrado y el campo siguió rechazado.
- **Ajuste `m4-v11`:** el prompt ahora exige que la evidencia de descripción cite el elemento
  `<p>` completo, además de pedir el texto íntegro con repeticiones.
- **Ejecución real de `m4-v11`:** con `qwen2.5:3b`, timeout de 600 s y una ficha local, terminó con
  código 1 tras tres intentos. Qwen devolvió las etiquetas `<p>` dentro de `description.value`;
  por eso no coincidió con el texto interior íntegro del párrafo. Los demás campos sí se
  verificaron y la descripción quedó vacía, sin aceptar el HTML como valor.
- **Ajuste `m4-v12`:** el prompt distingue explícitamente `description.value` (texto interior sin
  etiquetas) de `description.evidence` (elemento `<p>` literal completo). La verificación ahora
  también rechaza evidencia de descripción que no sea el párrafo completo. Se añadió una prueba
  focalizada para esta condición.
- **Ejecución real de `m4-v12`:** Qwen separó el HTML de la cita, pero volvió a truncar la
  descripción a 390 de 1.017 caracteres desde la posición 376. Tras tres intentos, el campo se
  rechazó y el comando terminó con código 1; los otros campos quedaron verificados.
  Se ejecutó en PowerShell con `LLM_TIMEOUT=600`, `LLM_MODEL=qwen2.5:3b` y
  `LLM_BASE_URL=http://127.0.0.1:11434`, mediante `uv run python -m src.llm_scraper --limit 1`.
- **Verificado en código tras `m4-v12`:** `uv run pytest tests/test_llm_scraper.py -q` (36 passed);
  `uv run pytest` (76 passed, 4 xfailed); `uv run ruff check .` y
  `uv run ruff format --check .` aprobados; Pylance sin diagnósticos.
- **Decisión de Dany:** autoriza el enfoque híbrido solo para `description`, manteniendo Ollama para
  los demás campos. El cambio de contrato queda pendiente de revisión cruzada de José Luis.
- **Ajuste `m4-v13`:** el modelo ya no recibe ni genera `description`. El código toma el párrafo
  siguiente a `div#product_description`, conserva el `<p>` original como evidencia y registra
  `extraction_method: html-structure` y cero intentos; la descripción ausente no se completa ni
  provoca reintentos del modelo. La especificación, el diccionario y el README documentan la
  excepción y la trazabilidad.
- **Ejecución real de `m4-v13`:** en PowerShell se fijaron `LLM_TIMEOUT=600`,
  `LLM_MODEL=qwen2.5:3b` y `LLM_BASE_URL=http://127.0.0.1:11434`, y se ejecutó
  `uv run python -m src.llm_scraper --limit 1`. Resultado: 1 ficha, 0 fallos; una llamada LLM
  para los campos restantes y enriquecimiento `ok`. Los 10 registros de evidencia quedaron
  verificados. `description` tiene 1.017 caracteres, coincide con M3, y su evidencia es el `<p>`
  completo literal del HTML; `extraction_method=html-structure`, `attempts=0`.
- **Verificación automatizada de `m4-v13`:** `uv run pytest tests/test_llm_scraper.py -q`
  (39 passed); `uv run pytest` (79 passed, 4 xfailed); `uv run ruff check .`,
  `uv run ruff format --check .` y Pylance sin diagnósticos.
- **Ajuste `m4-v14`:** los metadatos identifican explícitamente que `description` no proviene de
  Ollama: método `html-structure`, modelo vacío, parámetros nulos y cero intentos. Se invalida la
  caché anterior para regenerar las evidencias con el contrato actualizado.
- **Estado:** `m4-v13` pasó en una ficha local de M2, no en el catálogo completo. La validación
  focalizada y real de `m4-v14` queda pendiente; el cambio de contrato híbrido también requiere
  revisión cruzada de José Luis antes de integrar.

### M4. Corrección de la verificación de evidencias (`m4-v15`)
- **Pedido:** revisar y corregir M4.
- **Herramienta:** Claude.
- **Problema:** una cita inventada se sustituía por el propio valor y quedaba verificada.
- **Verificado:** pruebas simuladas y `ruff`. `m4-v15` no se ha ejecutado con un modelo real.

### M4. Reanudación y descripción ausente
- **Pedido:** verificar y completar M4.
- **Herramienta:** Claude.
- **Problemas reproducidos:** las fichas con un campo fallido se reenviaban en cada reanudación y un
  libro sin descripción contaba como error.
- **Verificado:** pruebas simuladas y `ruff`. No se ejecutó un modelo real.

### M4. Prueba real de 5 fichas (`m4-v15`, 2026-12-26)
- **Ejecutó:** Dany, con `qwen2.5:3b` y `--limit 5`: 5 extraídas y 0 fallos.
- **Revisado en las salidas subidas (Claude):** 50 líneas de evidencia en `ok` (45 del modelo y 5
  descripciones sin LLM) y 5 enriquecimientos en `ok`.
- **Observado:** el enriquecimiento mezcla español e inglés y algunos públicos son poco útiles.
- **Pendiente:** comparar las 5 fichas con M3, revisión de José Luis y corrida completa.

### M4. Valor truncado aceptado como verificado (`m4-v16`)
- **Comparación con M3 (5 fichas):** 4 coinciden. En `098db6c284fd1cae` M4 aceptó solo el nombre del
  archivo de la imagen y generó una URL errónea.
- **Corrección (Claude):** el valor debe ser el dato entero. Probado sin red; falta repetir con Ollama.

### M4. Reanudación y timeout en la prueba real (`m4-v16`)
- **Observado por Dany:** dos fichas en 40 y 41 s; la tercera superó 600 s en el segundo intento, con
  el modelo en GPU.
- **Corregido (Claude):** al reanudar se perdía la evidencia de `description`; se limita la respuesta
  con `num_predict`. La causa del timeout (generación sin fin) es una hipótesis por confirmar.

### M4. Resultado final de la prueba de 5 fichas (`m4-v16`)
- **Ejecutó:** Dany, con `qwen2.5:3b`: 5 extraídas y 1 fallo.
- **Revisado en las salidas subidas (Claude):** 4 fichas coinciden con M3 en todos los campos. En
  `098db6c284fd1cae`, `image_url` queda vacío tras 3 intentos (49 evidencias `ok`, 1 `error`).
  Enriquecimiento: 5 `ok`. Pasan 94 pruebas y `ruff`.
- **Timeout:** con `num_predict` la corrida terminó; la causa sigue sin confirmarse.
- **Pendiente:** revisión de José Luis (PR #16), acuerdos sobre `description` e idioma del
  enriquecimiento, gold standard y corrida completa. Las 5 fichas quedan fuera de la muestra de 50.

### M5. Validación: especificación
- **Pedido:** continuar con M5 e indicar pendientes.
- **Herramienta:** Claude.
- **Resultado:** propuesta de especificación a partir del README y de las especificaciones de M3 y M4;
  contrastada después con el §11 del enunciado; la primera versión proponía precisión, recall y F1, que no eran lo pedido.
- **Aceptado o rechazado:** pendiente de la revisión de José Luis y Dany.

### M5. Validación: métricas de extracción
- **Pedido:** continuar M5 según el enunciado.
- **Herramienta:** Claude.
- **Implementado:** comparación y métricas por campo y globales. Faltan evidencias, latencia, costo,
  robustez y gráficos.
- **Verificado:** `tests/test_validation.py` con un ejemplo calculado a mano, sin red. No se ejecutó con
  un gold standard real.
- **Aceptado o rechazado:** pendiente de la revisión de José Luis y Dany.

### M5. Validación: sorteo de la muestra
- **Pedido:** script para sortear las 50 fichas.
- **Herramienta:** Claude.
- **Verificado:** prueba de reproducibilidad y exclusión, sin red. La muestra no se ha guardado en el repo.
- **Aceptado o rechazado:** pendiente de la revisión de José Luis y Dany.

### M5. Validación: robustez
- **Pedido:** preparar las copias modificadas y la comparación de robustez.
- **Herramienta:** Claude.
- **Verificado:** pruebas con el *fixture*, sin red: se conserva el texto visible y M3 procesa ambas
  carpetas. No se ejecutó con fichas reales ni con Ollama.
- **Aceptado o rechazado:** pendiente de la revisión de José Luis y Dany.

### M4. LLM: búsqueda de evidencias que no terminaba
- **Pedido:** la ejecución sobre la muestra se quedaba detenida.
- **Herramienta:** Claude.
- **Resultado:** `_locate_literal` encadenaba varios `\s*` y el retroceso de la regex crecía sin control.
  Se unen en uno; el patrón acepta los mismos textos, así que no cambia los resultados.
- **Aceptado o rechazado:** pendiente de la revisión de Dany.

### M5. Validación: informe
- **Pedido:** informe con tablas, gráficos y errores.
- **Herramienta:** Claude.
- **Verificado:** prueba con datos sintéticos. No se ejecutó con el gold standard real. Las latencias
  del LLM son una transcripción parcial (20 de 50) de la terminal.
- **Aceptado o rechazado:** pendiente de la revisión de José Luis y Dany.

### M5. Revisión de Dany (PR #19)
- **Herramienta:** Claude.
- **Verificado:** 116 pruebas y `ruff` pasan. Casos propios en `tests/test_validation_revision.py`.
- **Hallazgos:** `--robustez` necesita `data/muestra/processed`, que Git ignora; se acepta un gold sin
  llenar; la evidencia HTML de los errores puede ser una línea ajena; las latencias del LLM son 20 de
  50. No existe aún `gold_extraction.csv`.
- **Decisión:** pendiente de Dany.

### M5. Correcciones de la revisión de Dany
- **Pedido:** corregir los dos `xfail` y las tres observaciones del comentario en el PR #19.
- **Herramienta:** Claude.
- **Corregido:** `--robustez` lee los originales de `data/processed`; se rechazan las filas del gold sin
  `book_id` ni `title`; la evidencia HTML se toma del elemento de cada campo; el informe declara la
  cobertura de las latencias. No se volvió a medir el LLM.
- **Cambio en un caso de revisión:** `_html_line` ahora recibe el campo y no el valor, así que se adaptó
  la prueba de evidencia de Dany.
- **Verificado:** pruebas y `ruff`, sin red ni Ollama. No se ejecutó con un gold standard real.
- **Pendiente:** número de Issue de M5 y `gold_extraction.csv`; M5 sigue en curso.
- **Aceptado o rechazado:** pendiente de la revisión de Dany.

### M4. Revisión de José Luis (PR #16, posterior a la integración)
- **Herramienta:** Claude.
- **Verificado:** casos propios en `tests/test_llm_revision.py`, sin red ni Ollama.
- **Hallazgos:** una ficha sin respuesta válida no deja fila en `books_llm.csv` (49 de 50); un timeout
  detiene toda la corrida; el enriquecimiento no guarda evidencias ni separa temática principal y
  secundarias; no se registran latencia ni tokens por documento.
- **Por acordar:** `description` sale del HTML sin el LLM, aunque el enunciado pide los diez atributos
  en el esquema; idioma del enriquecimiento.
- **Decisión:** pendiente de José Luis.
### M5. Entregables: notebook y notas de anotación
- **Pedido:** completar lo que falta de M5 según el enunciado.
- **Herramienta:** Claude.
- **Implementado:** notebook que invoca `src/`, plantilla de notas de anotación y limitaciones de la
  muestra en la especificación.
- **Verificado:** el notebook se ejecutó sin gold y con un gold ficticio temporal, solo para comprobar
  que corre; no se guardó ningún resultado. No se probó con las fichas originales.
- **Pendiente:** gold standard, acordar las reglas de comparación, análisis de errores y conclusiones.
- **Aceptado o rechazado:** pendiente de la revisión de Dany.

### M4. Correcciones de la revisión de José Luis
- **Pedido:** corregir los cuatro `xfail` y el comentario del PR #16, sin cambiar la extracción.
- **Herramienta:** Claude.
- **Corregido:** las fichas fallidas conservan su fila y no se enriquecen; el timeout de una ficha no
  detiene la corrida; se registran latencia y tokens; el enriquecimiento (`m4-enrichment-v2`) guarda
  evidencias y separa la temática principal de las secundarias.
- **Cambios de contrato, por acordar:** `books_enriched.jsonl` sustituye `topics` por `main_topic` y
  `secondary_topics`, añade `evidence` y ya no usa `category` como base.
- **Pruebas:** se quitaron los cuatro `xfail` sin modificar los casos de revisión. En
  `tests/test_llm_scraper.py` se adaptaron las pruebas del enriquecimiento al esquema nuevo.
- **Verificado:** pruebas y `ruff`, sin red ni Ollama. El prompt y el esquema de extracción son iguales
  a los de `main` en las 10 variantes. Las 49 fichas con respuesta se reconstruyen desde su evidencia
  con los mismos valores. Una corrida simulada sobre las 10 variantes no pidió ninguna extracción.
- **No ejecutado:** ninguna corrida con Ollama; `data/processed` no se ha regenerado. La latencia y los
  tokens de la extracción ya hecha no se midieron.
- **Por acordar:** idioma del enriquecimiento y `description` sin LLM.
- **Aceptado o rechazado:** pendiente de la revisión de José Luis.

### M4. Reintento de fichas fallidas solo a petición
- **Pedido:** que una ficha ya fallida se reintente solo con `--retry-failed`
  (`2a5a019f5559ce4d` en la muestra).
- **Herramienta:** Claude.
- **Error detectado:** una ficha sin ningún valor de origen se volvía a extraer en cada corrida, así
  que regenerar solo el enriquecimiento habría consultado de nuevo al modelo por su extracción.
- **Corregido:** si la evidencia compatible tiene los diez campos, se conserva. El enriquecimiento con
  error se sigue reintentando solo.
- **Cambio en dos pruebas:** `test_una_ficha_fallida_no_se_enriquece_y_se_puede_reintentar` y
  `test_un_timeout_no_detiene_las_demas_fichas` ahora pasan `retry_failed=True`.
- **Verificado:** dos casos nuevos (sin JSON válido y timeout) fallaban antes del cambio; 155 pruebas y
  `ruff` pasan, sin red ni Ollama.
- **Aceptado o rechazado:** pendiente de la revisión de José Luis.

### M4. Acuerdos con José Luis e idioma del enriquecimiento
- **Acordado:** el enriquecimiento sale en inglés; `description` se sigue extrayendo sin LLM;
  `books_enriched.jsonl` usa `main_topic` y `secondary_topics`. Cierra los «por acordar» anteriores.
- **Herramienta:** Claude.
- **Corregido:** el prompt de enriquecimiento pide los valores en inglés y la cita sin traducir. Sigue
  siendo `m4-enrichment-v2` porque el repositorio no tiene resultados generados con v2. El prompt de
  extracción y `PROMPT_VERSION` no cambian.
- **No ejecutado:** ninguna corrida con Ollama; el idioma real de la salida está por comprobar.
- **Aceptado o rechazado:** pendiente de la revisión de José Luis.

### M4. Ensayo de la regeneración del enriquecimiento
- **Herramienta:** Claude.
- **Verificado:** en una copia desechable, con HTML sustituto para las 50 fichas (SHA-256 ajustados) y
  un Ollama simulado, se hicieron 49 peticiones y ninguna de extracción; `llm_evidence.jsonl` quedó
  igual y `books_llm.csv` solo sumó la fila vacía de `2a5a019f5559ce4d`.
- **No ejecutado:** la corrida real con `qwen2.5:3b` y la descarga del HTML.

### M4. Temática principal vacía en la corrida con v2
- **Ejecución real (Dany, Windows, `qwen2.5:3b`):** 49 fichas enriquecidas sin errores, 672
  inferencias propuestas y 406 con cita verificada. `main_topic` fue nulo en las 49: el modelo no
  propuso ninguna. Esos resultados no se publican.
- **Herramienta:** Claude.
- **Error detectado:** el esquema admitía `null`. El script de verificación no lo trataba como fallo.
- **Corregido:** el esquema y el prompt exigen `main_topic`; sube a `m4-enrichment-v3`.
- **No ejecutado al hacer el cambio:** la corrida con v3; se registra en la entrada siguiente.
- **Aceptado o rechazado:** pendiente de la revisión de José Luis.

### M4. Corrida real con v3
- **Resultados:** subidos por Dany en `ae2a5a8` (PR #27), con `qwen2.5:3b`.
- **Herramienta:** Claude, para contrastar los archivos con los de `main`.
- **Extracción sin cambios:** `llm_evidence.jsonl` es idéntico y `books_llm.csv` solo suma la fila
  vacía de `2a5a019f5559ce4d`.
- **Enriquecimiento:** 49 fichas `ok` en un intento, todas `m4-enrichment-v3`, con latencia y tokens.
  Latencia por ficha: mínimo 7,9 s, mediana 14,1 s, máximo 22,5 s; 687 s en total.
- **Evidencias:** 711 inferencias propuestas y 240 descartadas por falta de cita verificable
  (13 `main_topic`, 68 `secondary_topics`, 78 `keywords`, 81 `audience`). Al repetir la comprobación
  no hubo discrepancias ni valores publicados sin evidencia.
- **Limitación, temática principal:** 13 de 49 fichas quedan con `main_topic` nulo.
- **Limitación, idioma:** no todo está en inglés. Hay 32 valores en español en 4 fichas
  (`4b4fcfc823d931c2`, `5b51ab4e9e07e231`, `a892d734be3ad937`, `d578e3b74d50fb61`), 4 de ellos
  `main_topic`. El título del commit `ae2a5a8` no lo refleja.
- **No revisado:** que cada cita sustente su inferencia.
- **Aceptado o rechazado:** pendiente de la revisión de José Luis.

### M5. Decisiones de evaluación
- **Pedido:** cerrar los puntos por acordar de M5.
- **Herramienta:** Claude propuso las decisiones y José Luis pidió aplicarlas.
- **Corregido:** una fila vacía cuenta como error de ejecución; formato de anotación del gold.
- **Verificado:** pruebas y `ruff`, sin red ni Ollama. La nueva medición de latencia no se ha ejecutado.
- **Aceptado o rechazado:** pendiente de la confirmación de Dany.

### M6. Corpus: especificación
- **Pedido:** especificar M6 antes de programar (Issue #23).
- **Herramienta:** Claude.
- **Resultado:** `docs/specifications/M6-corpus.md`. Las cifras sobre descripciones y categorías
  salen de `books_classical.csv`; el contenido visible de una ficha se revisó en una de
  `data/variantes`, que es HTML alterado.
- **No ejecutado:** no hay código ni pruebas de M6. No se contrastó con el enunciado, que no estaba
  disponible.
- **Aceptado o rechazado:** pendiente de la revisión de José Luis y Dany.

### M6. Identificación de documentos con texto vacío
- **Pedido:** que la especificación diga cuáles son los documentos con `text` vacío, no solo cuántos.
- **Herramienta:** Claude.
- **Propuesto:** `empty_text.csv` con `corpus` y `doc_id`. Solo especificación; no hay código.
- **No verificado:** no se contrastó con el enunciado, que no estaba disponible.
- **Aceptado o rechazado:** pendiente de la revisión de José Luis.

### M6. Corpus: implementación
- **Pedido:** fijar las decisiones de José Luis en la especificación e implementar `src/corpus.py`.
- **Herramienta:** Claude.
- **Implementado:** corpus, metadatos, informe y documentos vacíos; exige `m4-enrichment-v3`.
- **Errores detectados al probar con datos reales:** caracteres invisibles y adelantos pegados al texto
  impedían quitar la repetición. Se corrigieron; queda una ficha (`d340d9cfb1e321c3`).
- **Verificado:** pruebas sin red ni Ollama y `ruff`. B, B50 y C50 construidos con las salidas de M3 y
  el enriquecimiento del PR #27, usando HTML sustituto. La extracción de A se miró en las 10 fichas
  alteradas de `data/variantes`.
- **No ejecutado:** A sobre el HTML original, el contraste a mano de cinco fichas reales y la
  comparación con el enunciado.
- **Aceptado o rechazado:** pendiente de la revisión de José Luis.

### M6. Corpus: corrida con el HTML original
- **Ejecutó:** Dany, en Windows: `src.downloader` (1000/1000) y `src.corpus`.
- **Resultado según `report.csv`:** A y B con 1.000 filas; A50, B50 y C50 con 50. Ningún `text` vacío
  ni repetido; 48 fichas de C50 con inferencias.
- **Contraste (Claude):** B, B50 y C50 ocupan los mismos bytes que en la prueba con HTML sustituto.
- **No revisado:** el contenido de A y el contraste a mano de cinco fichas reales.
- **Aceptado o rechazado:** pendiente de la revisión de José Luis.

### M6. Corpus: contraste y finales de línea
- **Herramienta:** Claude.
- **Verificado sobre el corpus subido:** los conjuntos de `doc_id` coinciden; A, B y C50 sin URLs,
  importes ni números de 13 dígitos, y A sin el UPC de su ficha. La descripción de B aparece en A en
  las 50 de la muestra. Se miraron cinco fichas en A50, B50 y C50.
- **Error detectado:** Git convirtió los finales de línea y los CSV quedaron con menos bytes que los de
  `report.csv`. `.gitattributes` excluye el corpus de la conversión.
- **No ejecutado:** el contraste de esas cinco fichas contra la página, que hace Dany.
- **Aceptado o rechazado:** pendiente de la revisión de José Luis.

### M5. Latencia del LLM sobre las 50 fichas
- **Ejecutó:** José Luis, en Windows 11, sobre `data/latencia/`: 50 fichas con latencia.
- **Observado en la terminal:** 47 fichas con algún campo sin verificar, el mismo número que en
  `data/processed`, aunque no son exactamente las mismas. Mediana 140 s y media 161 s.
- **Herramienta:** Claude, para añadir `--latencias` a `src.report`.
- **Verificado:** pruebas sin red ni Ollama y `ruff`.
- **Aceptado o rechazado:** pendiente de la revisión de Dany.

### M4 y M6. Aprobaciones de José Luis registradas en GitHub
- **M4:** aprobó el [PR #27](https://github.com/DanyMolinaN/books-scraping-ri/pull/27), con el
  enriquecimiento `m4-enrichment-v3`. Cierra los «pendiente de la revisión de José Luis» de M4 sobre
  ese enriquecimiento.
- **M6:** aprobó el [PR #29](https://github.com/DanyMolinaN/books-scraping-ri/pull/29).
- **Herramienta:** Claude, que consultó las revisiones en GitHub y no evaluó los cambios.

### M7. Búsqueda: especificación
- **Pedido:** preparar M7.
- **Herramienta:** Claude.
- **Resultado:** propuesta en `docs/specifications/M7-retrieval.md`. No hay código.
- **No verificado:** no se contrastó con el enunciado, que no está en el repositorio.
- **Aceptado o rechazado:** pendiente de la revisión de José Luis y Dany.
### M5. Gold standard: unión de las filas de José Luis y Dany
- **Pedido:** dejar las 50 filas en `gold_extraction.csv`.
- **Herramienta:** Claude.
- **Hecho:** las filas 26 a 50, anotadas por Dany, se añadieron tras las 1 a 25 en el orden de
  `sample_50.csv`. El agente no escribió ni corrigió ningún valor.
- **Verificado:** las 50 filas coinciden con los dos archivos de origen y pasan la comprobación de
  formato y de carga. No se compararon con las fichas ni con las salidas de M3 o M4.
- **Verificación:** Dany informa que revisó las filas 1 a 25 en cada página, sin desacuerdos.
- **Pendiente:** que José Luis verifique las filas 26 a 50; M5 no se ha ejecutado.

### M5. Resultados, análisis y conclusiones
- **Gold:** 50 fichas; José Luis anotó 1 a 25 y Dany 26 a 50, con verificación cruzada.
- **Ejecutó:** José Luis: métricas, robustez e informe.
- **Herramienta:** Claude redactó el análisis y las conclusiones a partir del informe y de
  `llm_evidence.jsonl`.
- **No verificado:** el HTML original no estaba disponible para Claude.
- **Aceptado o rechazado:** pendiente de la revisión de José Luis y Dany.
### M5. Notas y propuesta de entrega del HTML
- **Herramienta:** Claude: actualizar el estado de la especificación de M5 y proponer cómo entregar el
  HTML original.
- **No verificado:** el comando no se ejecutó sobre la descarga original.
- **Aceptado o rechazado:** pendiente de la revisión de José Luis y Dany.

### M6. Corpus: cierre
- **Ejecutó:** Dany.
- **Contraste a mano:** fichas `020cedda5d517ae3`, `0632d1e07710538a`, `06cfe5a8ad094770`, `07248e69e77192fa`, `07af396b68794f30`; resultado: coincide (títulos, categorías y descripciones consistentes entre A50, B50 y C50; en `0632d1e07710538a` se omite la categoría `Default` en B50/C50).
- **Estado:** M6 cerrado (PR #29).

### M7. Búsqueda: implementación
- **Pedido:** implementar M7 tras la luz verde.
- **Herramienta:** Claude.
- **Resultado:** `src/retrieval.py` con BM25, recuperación densa y plantilla de qrels;
  preprocesamiento y `stopwords_en.txt` tomados de Proyecto-1B-RI.
- **Dependencias:** `fastembed==0.9.1` (embeddings en CPU), `numpy==2.5.4` (coseno) y
  `py-rust-stemmers==0.1.8` (Snowball).
- **Verificado:** `pytest` con un *embedder* falso, BM25 contra un ejemplo calculado, `ruff`.
- **No verificado:** el modelo real no se descargó ni se ejecutó; no hay `queries.csv` ni qrels, así
  que no hay rankings.
- **Aceptado o rechazado:** pendiente de la revisión de José Luis y Dany.

### M7. Ajuste al enunciado y consultas
- **Pedido:** contrastar M7 con el enunciado y proponer consultas.
- **Herramienta:** Claude.
- **Errores detectados:** la columna era `grade` y no `relevance`, se guardaban todos los resultados
  y no 10, y faltaba BM25 sobre A y B completos.
- **Consultas:** Claude propuso seis borradores a partir de categorías y descripciones de la
  muestra, sin ver rankings. La selección es de José Luis y Dany.
- **Verificado:** pruebas sin red con un *embedder* falso y `ruff`.
- **Aceptado o rechazado:** pendiente de la revisión de Dany.

### M7. Primera ejecución con el modelo real
- **Juicios:** 300 pares a mano; José Luis q1 a q3 y Dany q4 a q6.
- **Ejecutó:** José Luis, `uv run python -m src.retrieval`: 468 filas, ocho sistemas.
- **Truncados a 512 *tokens*:** 17 de 50 documentos en A50 y ninguno en B50 ni C50.
- **Verificado:** los SHA-256 de `rankings_meta.json` corresponden a las entradas versionadas (las de
  `gold_standard/`, con finales de línea CRLF).
- **Herramienta:** Claude revisó el formato y los metadatos; no escribió juicios.
- **Aceptado o rechazado:** pendiente de la revisión de Dany.

### M7. Revisión de Dany (PR #32)
- **Herramienta:** Claude. La aprobación anterior de Dany (`f48ffa6`) cubría solo la especificación.
- **Verificado sobre `8b6bca2`:** `ruff` y 222 pruebas pasan. Una implementación aparte de la fórmula,
  con el mismo preprocesamiento, reproduce las 30 listas BM25. Los commits de los juicios son
  anteriores al de los rankings.
- **Casos propios** en `tests/test_retrieval.py`: penalización del documento largo, empate a seis
  decimales y qrels guardados desde Excel (BOM y columna extra; con `;` se rechaza).
- **No ejecutado:** el modelo denso, así que sus rankings y los truncados no se reprodujeron aquí.
- **Observación, no bloquea:** los SHA-256 de `queries.csv` y `qrels_50.csv` en `rankings_meta.json`
  son de las copias con CRLF y no coinciden con los archivos de un clon sin esa conversión.
- **Para M8:** A50 tiene 17 de 50 documentos truncados en el modelo denso. Cada persona juzgó tres
  consultas; el enunciado pide que ambos juzguen los 50 libros.

### M8. Evaluación: especificación
- **Pedido:** especificar M8 antes de implementar.
- **Herramienta:** Claude.
- **Resultado:** propuesta en `docs/specifications/M8-evaluation.md`. No hay código ni juicios nuevos.
- **Verificado:** el tamaño del *pool* (79 pares) sobre `rankings.csv` y el ejemplo de NDCG a mano.
- **No verificado:** solo se contrastó con el texto del paso 8, no con el enunciado completo.
- **Aceptado o rechazado:** pendiente de la revisión de José Luis y Dany.

### M8. Revisión de la especificación
- **Revisó:** José Luis, con ayuda de Claude.
- **Cambios:** doble juicio de la muestra y del *pool*, promedio sin redondear y un caso de prueba.
- **Corrección:** repartir las consultas fue una propuesta de Claude que no cumplía que ambos
  juzguen los 50 libros.
- **Aceptado o rechazado:** José Luis informó que Dany está de acuerdo.

### M8. Evaluación: implementación
- **Pedido:** implementar M8 según la especificación acordada.
- **Herramienta:** Claude.
- **Resultado:** `src/evaluation.py` con métricas, plantillas y comparación de juicios. Se añadieron a
  la especificación `--segunda-pasada`, `--desacuerdos` y la exigencia de `desacuerdos.csv`.
- **Verificado:** pruebas sin red con los ejemplos calculados a mano y `ruff`; plantillas y ejecución
  completa sobre los rankings reales en una copia, con grados de relleno descartados.
- **No hecho:** ningún juicio; todavía no hay métricas reales.
- **Aceptado o rechazado:** pendiente de la revisión de José Luis.

### M8. Juicios, métricas y análisis
- **Juicios:** segunda pasada y *pool* a mano, por Dany y José Luis. Ningún grado lo escribió un
  agente.
- **Desacuerdos:** 24 (14 de la muestra y 10 del *pool*). En los 14 de la muestra se mantuvo el
  grado de la primera pasada. Dany y José Luis discutieron cada caso y acordaron
  conservar el grado de la primera pasada.
- **Independencia:** el `qrels_pool_DM.csv` completo se subió cuando el de José Luis ya estaba en
  la rama. Dany confirma que consultó las calificaciones de José Luis antes de
  juzgar el pool.
- **Herramienta:** Claude verificó las métricas y redactó `M8-analisis.md`, las secciones M6 a M8
  del notebook y una prueba.
- **Verificado:** `build` reproduce los CSV y el informe versionados; los rankings regenerados
  conservan documentos y orden. Los casos q2 y q3 se contrastaron con los textos de A y B.
- **No verificado:** la explicación de la ventaja del modelo denso.
- **Aceptado o rechazado:** pendiente de la revisión de José Luis.

### Entrega: prueba de integración, registro y conclusiones
- **Herramienta:** Claude: `tests/test_integracion.py`, la tabla por módulo y
  `docs/reports/conclusiones.md`.
- **Verificado:** pruebas y `ruff`, sin red.
- **Aceptado o rechazado:** pendiente de la revisión de José Luis y Dany.

### Entrega: exploración, equipos y criterios
- **Datos:** José Luis aportó el DOM de cinco fichas, el hardware de ambos equipos y que él ejecutó
  la extracción y el enriquecimiento oficiales; Dany subió el enriquecimiento (PR #27).
- **Criterios por consulta:** borrador de Claude, aceptado por José Luis y Dany después de juzgar.
- **Corrección:** Claude había anotado macOS y «otro equipo» para la latencia; fue en el mismo equipo
  con Windows 11.
- **Aceptado o rechazado:** pendiente de la revisión de Dany.

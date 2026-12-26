# M2. Downloader

**Desarrolla:** Dany Molina · **Revisa:** José Luis · **Estado:** revisado por José Luis el 2026-12-25, con correcciones pendientes ([#10](https://github.com/DanyMolinaN/books-scraping-ri/issues/10))

## Propósito

Descargar las fichas individuales listadas en `data/processed/urls.csv`, guardar su HTML original
sin modificarlo y registrar el resultado de cada solicitud.

## Entradas

- `data/processed/urls.csv`, generado por M1.
- URL inicial: `https://books.toscrape.com/`.
- Pausa mínima y valor por defecto: 1 s.
- Timeout de 15 s y hasta 3 intentos.
- Opción de limitar la cantidad de fichas y de volver a descargar.

## Salidas

| Archivo | Contenido |
|---|---|
| `data/raw/books/<doc_id>.html` | Bytes originales de cada ficha HTML válida |
| `data/processed/crawl_log.csv` | Resultado de descarga y metadatos |

El registro contiene `doc_id`, `source_url`, `final_url`, `status`, `http_status`,
`fetched_at`, `elapsed_ms`, `bytes`, `html_path`, `sha256` y `error`.

## Comportamiento

- Lee el manifiesto M1 y consulta `robots.txt` antes de empezar.
- Solo descarga URLs del mismo esquema y host que la URL inicial.
- Reutiliza una descarga anterior si el archivo existe y su SHA-256 coincide con el registro.
- Fuerza la descarga nuevamente con `--force`.
- Aplica reintentos con espera creciente ante errores de red, 429 y 5xx.
- No guarda respuestas 404, respuestas que no sean HTML ni HTML vacío o incompleto.
- Usa escritura temporal y reemplazo para evitar archivos parciales.
- Detiene la adquisición ante respuestas persistentes 403 o 429.
- Conserva los campos ausentes como cadenas vacías.

## Selectores

M2 no extrae campos ni usa selectores. Valida que la respuesta sea HTML y contenga `</html>`.

## Interfaz con M3 y M4

M3 y M4 leen `data/raw/books/` y `data/processed/crawl_log.csv` usando `doc_id`,
`source_url`, `final_url` y `html_path`.

## Criterios de aceptación

- [x] Se guardan los bytes originales de cada HTML válido.
- [x] El registro incluye SHA-256, tamaño y ruta del archivo.
- [x] Las descargas completas pueden reanudarse sin repetir solicitudes válidas.
- [x] Un archivo alterado se vuelve a descargar.
- [x] Las respuestas inválidas no dejan HTML en `data/raw/books/`.
- [x] Las restricciones de `robots.txt` impiden la descarga.

## Revisión

**Decisión:** solicitar cambios. Los criterios anteriores se cumplen con pruebas simuladas, pero hay
cuatro casos que fallan, marcados `xfail` en `tests/test_downloader_revision.py`:

1. Un `doc_id` con `../` escribe fuera de `data/raw/books`.
2. Un `--limit` negativo recorta el manifiesto y reporta 100 %.
3. Sin `urls.csv` termina como 0/0 sin explicar la causa.
4. Si `--force` falla, el log marca error sobre una copia que sigue siendo válida.

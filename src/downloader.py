"""M2: descarga las fichas listadas en urls.csv, sin extraer datos."""

import argparse
import errno
import hashlib
import re
import time
from collections.abc import Callable
from datetime import UTC, datetime
from http.client import HTTPException
from pathlib import Path

from src.common import atomic_write, csv_bytes, read_csv
from src.crawler import (
    MIN_DELAY,
    START_URL,
    USER_AGENT,
    Fetch,
    _Client,
    _in_scope,
    _load_robots,
    http_fetch,
)

LOG_FIELDS = [
    "doc_id",
    "source_url",
    "final_url",
    "status",
    "http_status",
    "fetched_at",
    "elapsed_ms",
    "bytes",
    "html_path",
    "sha256",
    "error",
]


def is_valid(row: dict) -> bool:
    """Sirve solo si el archivo existe y su sha256 coincide con el log."""
    path = Path(row.get("html_path") or "")
    return (
        row.get("status") == "ok"
        and path.is_file()
        and hashlib.sha256(path.read_bytes()).hexdigest() == row.get("sha256")
    )


def _download_one(client: _Client, item: dict, books_dir: Path) -> dict:
    row = dict.fromkeys(LOG_FIELDS, "")
    row.update(doc_id=item["doc_id"], source_url=item["source_url"], status="error")
    start = time.monotonic()
    try:
        response = client.get(item["source_url"])
    except (OSError, HTTPException) as error:
        row["error"] = f"error de red: {type(error).__name__}: {error}"
        return row
    finally:
        row["fetched_at"] = datetime.now(UTC).isoformat(timespec="seconds")
        # incluye las pausas y los reintentos de esta ficha
        row["elapsed_ms"] = round((time.monotonic() - start) * 1000)

    row.update(
        final_url=response.url, http_status=str(response.status), bytes=len(response.content)
    )
    if response.status != 200:
        row["error"] = f"HTTP {response.status}"
    elif "text/html" not in response.content_type.lower():
        row["error"] = f"no es HTML: {response.content_type}"
    elif not _in_scope(response.url, START_URL):
        row["error"] = "redirige fuera del sitio"
    elif b"</html>" not in response.content.lower():
        row["error"] = "HTML vacío o incompleto"
    else:
        path = books_dir / f"{item['doc_id']}.html"
        try:
            atomic_write(path, response.content)
        except OSError as error:
            row["error"] = f"escritura: {error}"
            return row
        row.update(
            status="ok",
            html_path=path.as_posix(),
            sha256=hashlib.sha256(response.content).hexdigest(),
        )
    return row


def download(
    data_dir: Path = Path("data"),
    fetch: Fetch = http_fetch,
    delay: float = MIN_DELAY,
    sleep: Callable[[float], None] = time.sleep,
    limit: int | None = None,
    force: bool = False,
) -> tuple[int, int]:
    """Descarga las fichas pendientes y devuelve (válidas, objetivo)."""
    if delay < MIN_DELAY:
        raise ValueError(f"La pausa mínima es de {MIN_DELAY} s")
    if limit is not None and limit < 1:
        raise ValueError("El límite debe ser un entero positivo")
    processed = data_dir / "processed"
    manifest = processed / "urls.csv"
    if not manifest.is_file():
        raise FileNotFoundError(errno.ENOENT, "Falta urls.csv; ejecuta antes M1", str(manifest))
    log_path = processed / "crawl_log.csv"
    targets = read_csv(manifest)[:limit]
    log = {r["doc_id"]: r for r in read_csv(log_path)} if log_path.exists() else {}
    client = _Client(fetch, delay, sleep)
    robots = _load_robots(client, START_URL)

    for number, item in enumerate(targets, 1):
        doc_id, url = item["doc_id"], item["source_url"]
        if not force and is_valid(log.get(doc_id, {})):
            continue
        # El doc_id se usa como nombre de archivo: no puede contener rutas.
        safe = re.fullmatch(r"[A-Za-z0-9_-]+", doc_id)
        if safe and _in_scope(url, START_URL) and robots.can_fetch(USER_AGENT, url):
            row = _download_one(client, item, data_dir / "raw" / "books")
        else:
            row = dict.fromkeys(LOG_FIELDS, "")
            row.update(
                doc_id=doc_id,
                source_url=url,
                status="error",
                error="doc_id no válido, URL fuera del alcance o prohibida por robots.txt",
            )
        previous = log.get(doc_id, {})
        # Un --force fallido no debe invalidar en el registro una copia que sigue bien.
        if row["status"] == "ok" or not is_valid(previous):
            log[doc_id] = row
        atomic_write(log_path, csv_bytes(list(log.values()), LOG_FIELDS))
        print(f"[{number}/{len(targets)}] {doc_id} {row['status']} {row['error']}")
        if row["http_status"] in ("403", "429"):
            print("Señales de limitación: se detiene la adquisición.")
            break

    valid = sum(is_valid(log.get(t["doc_id"], {})) for t in targets)
    return valid, len(targets)


def main() -> int:
    parser = argparse.ArgumentParser(description="M2: descarga las fichas")
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--delay", type=float, default=MIN_DELAY)
    parser.add_argument("--limit", type=int, help="solo las primeras N fichas")
    parser.add_argument("--force", action="store_true", help="volver a descargar")
    args = parser.parse_args()
    try:
        valid, total = download(args.data_dir, delay=args.delay, limit=args.limit, force=args.force)
    except (ValueError, FileNotFoundError) as error:
        print(f"Error: {error}")
        return 1
    print(f"Cobertura: {valid}/{total} = {valid / total if total else 0:.2%}")
    return 0 if total and valid == total else 1


if __name__ == "__main__":
    raise SystemExit(main())

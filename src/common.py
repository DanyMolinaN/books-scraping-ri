"""Utilidades compartidas para lectura, escritura y persistencia de CSV."""

import csv
import os
from pathlib import Path


def atomic_write(path: Path, data: bytes) -> None:
    """Escribe bytes sin dejar un archivo parcial ante un fallo."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.tmp")
    with open(temporary, "wb") as file:
        file.write(data)
        file.flush()
        os.fsync(file.fileno())
    temporary.replace(path)


def csv_bytes(rows: list[dict], fields: list[str]) -> bytes:
    """Convierte filas de CSV a bytes UTF-8 con encabezado."""
    import io

    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8")


def read_csv(path: Path) -> list[dict[str, str]]:
    """Lee un CSV UTF-8 y devuelve sus filas."""
    if not path.is_file():
        return []
    with open(path, encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))

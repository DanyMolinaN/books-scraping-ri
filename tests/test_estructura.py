from pathlib import Path


def test_carpetas_principales():
    raiz = Path(__file__).resolve().parents[1]
    for carpeta in ("src", "docs", "tests"):
        assert (raiz / carpeta).is_dir()

import csv
import hashlib
import io
import json

import pytest

from src import corpus

UPC = "0012e45600000000"
BOOK = {
    "doc_id": "d1",
    "book_id": UPC,
    "title": "Test Book",
    "category": "Default",
    "description": "A fine boo A fine book about 1984. ...more",
    "source_url": "https://example.invalid/d1",
    "scraped_at": "2026-12-26T00:00:00+00:00",
}
PAGE = (
    "<html><head><title>fuera</title></head><body><h1>Test Book</h1><script>x()</script>"
    "<style>p{}</style><noscript>sin js</noscript><!-- comentario -->"
    f"<td>£12.50</td><td>{UPC}</td><h2>Products you recently viewed</h2>"
    "<p>Resumen Resumen del libro ...more</p></body></html>"
)
ENRICHED = {
    "doc_id": "d1",
    "status": "ok",
    "prompt_version": corpus.ENRICHMENT_VERSION,
    "main_topic": "Friendship",
    "secondary_topics": [],
    "keywords": ["book"],
    "audience": [],
}


def _data(tmp_path, books=None, pages=None, enriched=None, sample=("d1",)):
    books = books or [BOOK]
    processed = tmp_path / "processed"
    raw = tmp_path / "raw" / "books"
    gold = tmp_path / "gold_standard"
    for folder in (processed, raw, gold):
        folder.mkdir(parents=True, exist_ok=True)
    log = []
    for book in books:
        content = (pages or {}).get(book["doc_id"], PAGE)
        content = content if isinstance(content, bytes) else content.encode()
        (raw / f"{book['doc_id']}.html").write_bytes(content)
        log.append(
            {
                "doc_id": book["doc_id"],
                "status": "ok",
                "html_path": f"data/raw/books/{book['doc_id']}.html",
                "sha256": hashlib.sha256(content).hexdigest(),
            }
        )
    _csv(processed / "crawl_log.csv", log)
    _csv(processed / "books_classical.csv", books)
    _csv(gold / "sample_50.csv", [{"doc_id": d} for d in sample])
    records = [ENRICHED] if enriched is None else enriched
    (processed / "books_enriched.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in records), encoding="utf-8"
    )
    return tmp_path


def _csv(path, rows):
    with open(path, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _rows(files, name):
    return list(csv.DictReader(io.StringIO(files[name].decode("utf-8"), newline="")))


def _texts(files, name):
    return {r["doc_id"]: r["text"] for r in _rows(files, name)}


def test_ejemplo_de_la_especificacion(tmp_path):
    files = corpus.build(_data(tmp_path), sample_size=1)
    assert _texts(files, "B50.csv") == {"d1": "Test Book\nA fine book about 1984."}
    assert _texts(files, "C50.csv") == {
        "d1": "Test Book\nA fine book about 1984.\nFriendship\nbook"
    }
    assert _rows(files, "metadata.csv")[0]["category"] == "Default"


def test_a_conserva_el_ruido_y_no_limpia_la_descripcion(tmp_path):
    files = corpus.build(_data(tmp_path), sample_size=1)
    assert _texts(files, "A.csv")["d1"] == (
        "Test Book\nProducts you recently viewed\nResumen Resumen del libro ...more"
    )


@pytest.mark.parametrize(
    "removed",
    [
        "9781682302262",
        "http://example.com/a",
        "www.example.com",
        "example.com/path",
        "$500 million",
        "£12.50",
        "US$10",
        "March 18, 1990",
        "18th of March 1990",
        "Sept. 11, 2001",
        "1990-03-18",
        "11/22/63",
        UPC.upper(),
    ],
)
def test_clean_elimina(removed):
    assert corpus.clean(f"antes {removed} después", UPC) == "antes después"


@pytest.mark.parametrize("kept", ["1984", "March 1990", "March 18", "NPR.org", "24/7", "N/A"])
def test_clean_conserva(kept):
    assert corpus.clean(f"Tuesday Nights in {kept}") == f"Tuesday Nights in {kept}"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("TheLove cook TheLove cook is here.", "TheLove cook TheLove cook is here."),
        ("TheLove cook The Love cookbook. ...more", "The Love cookbook."),
        ("Un párrafo sin adelanto. ...more", "Un párrafo sin adelanto."),
        ("Run, run away. Run, run away.", "Run, run away. Run, run away."),
        ("A fine booA fine book. ...more", "A fine book."),
        ("A fine boo A fi\u00adne book. ...more", "A fine book."),
        ("", ""),
    ],
)
def test_limpieza_de_la_descripcion(raw, expected):
    assert corpus.clean_description(raw) == expected


def test_vacios_enriquecimiento_ausente_e_informe(tmp_path):
    empty = dict(BOOK, doc_id="d2", title="", category="Add a comment", description="")
    data = _data(tmp_path, books=[BOOK, empty], sample=("d2", "d1"))
    files = corpus.build(data, sample_size=2)
    assert _texts(files, "C50.csv")["d2"] == _texts(files, "B50.csv")["d2"] == ""
    assert _texts(files, "A.csv")["d2"]
    assert _rows(files, "empty_text.csv") == [
        {"corpus": name, "doc_id": "d2"} for name in ("B", "B50", "C50")
    ]
    report = {r["corpus"]: r for r in _rows(files, "report.csv")}
    b = report["B"]
    size = len("Test Book\nA fine book about 1984.")
    assert (b["documents"], b["empty_text"], b["coverage"]) == ("2", "1", "0.5000")
    assert (b["null_title"], b["null_category"], b["null_description"]) == ("1", "2", "1")
    assert (b["chars_min"], b["chars_median"], b["chars_max"]) == ("0", "16.50", str(size))
    assert (b["words_mean"], b["words_max"], b["duplicate_text"]) == ("3.50", "7", "0")
    assert int(b["bytes"]) == len(files["B.csv"])
    assert report["C50"]["with_enrichment"] == "1"
    assert report["B"]["with_enrichment"] == ""
    assert [r["has_enrichment"] for r in _rows(files, "metadata.csv")] == ["1", "0"]


def test_un_enriquecimiento_con_error_deja_la_fila_de_b50(tmp_path):
    data = _data(tmp_path, enriched=[dict(ENRICHED, status="error")])
    files = corpus.build(data, sample_size=1)
    assert _texts(files, "C50.csv") == _texts(files, "B50.csv")


def test_los_conjuntos_de_doc_id_coinciden_y_es_reproducible(tmp_path):
    other = dict(BOOK, doc_id="d0")
    data = _data(tmp_path, books=[BOOK, other], sample=("d1",))
    target = corpus.run(data, sample_size=1)
    first = {p.name: p.read_bytes() for p in target.iterdir()}
    corpus.run(data, sample_size=1)
    assert first == {p.name: p.read_bytes() for p in target.iterdir()}
    assert list(_texts(first, "A.csv")) == list(_texts(first, "B.csv")) == ["d0", "d1"]
    for name in ("A50.csv", "B50.csv", "C50.csv"):
        assert list(_texts(first, name)) == ["d1"]


def _alter_html(data):
    (data / "raw" / "books" / "d1.html").write_bytes(b"otro")


def _drop_html(data):
    (data / "raw" / "books" / "d1.html").unlink()


def _old_version(data):
    record = dict(ENRICHED, prompt_version="m4-enrichment-v2")
    (data / "processed" / "books_enriched.jsonl").write_text(json.dumps(record), encoding="utf-8")


def _repeated(data):
    _csv(data / "processed" / "books_classical.csv", [BOOK, BOOK])


def _mismatch(data):
    _csv(data / "processed" / "books_classical.csv", [dict(BOOK, doc_id="otro")])


def _missing_column(data):
    _csv(data / "processed" / "books_classical.csv", [{"doc_id": "d1"}])


def _missing_file(data):
    (data / "processed" / "books_enriched.jsonl").unlink()


@pytest.mark.parametrize(
    ("damage", "message"),
    [
        (_alter_html, "SHA-256"),
        (_drop_html, "falta el HTML"),
        (_old_version, "regenera M4"),
        (_repeated, "repetidos"),
        (_mismatch, "no coinciden"),
        (_missing_column, "faltan las columnas"),
        (_missing_file, "falta"),
    ],
)
def test_una_entrada_mala_no_escribe_nada(tmp_path, damage, message):
    data = _data(tmp_path)
    damage(data)
    with pytest.raises(corpus.CorpusError, match=message):
        corpus.run(data, sample_size=1)
    assert not (data / "processed" / "corpus").exists()


def test_html_que_no_es_utf8(tmp_path):
    data = _data(tmp_path, pages={"d1": b"<body>\xff</body>"})
    with pytest.raises(corpus.CorpusError, match="UTF-8"):
        corpus.build(data, sample_size=1)


def test_la_muestra_de_49_se_rechaza(tmp_path):
    books = [dict(BOOK, doc_id=f"d{n:02}") for n in range(49)]
    data = _data(tmp_path, books=books, sample=[b["doc_id"] for b in books])
    with pytest.raises(corpus.CorpusError, match="50 doc_id"):
        corpus.build(data)

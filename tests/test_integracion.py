"""Del manifiesto al ranking con una colección local pequeña (M1, M2, M3, M6 y M7)."""

import json
from pathlib import Path

import numpy as np

from src import classical_scraper, corpus, crawler, downloader, retrieval
from src.common import atomic_write, csv_bytes, read_csv

FICHA = Path(__file__).parent / "fixtures" / "ficha.html"
BASE = crawler.START_URL
CATALOGO = "".join(
    f'<article class="product_pod"><h3><a href="catalogue/{n}_1/index.html">x</a></h3></article>'
    for n in ("poema", "crimen")
)


def _fetch(url):
    if url.endswith("robots.txt"):
        return crawler.Response(404, url, "text/plain", b"", {})
    content = FICHA.read_bytes()
    if url == BASE:
        content = f"<html><body>{CATALOGO}</body></html>".encode()
    elif "crimen" in url:
        content = content.replace("Canción de prueba".encode(), b"Murder case")
    return crawler.Response(200, url, "text/html", content, {})


class Falso:
    name = "falso"

    def passage_embed(self, texts):
        return [np.array([text.lower().count("murder"), 1.0]) for text in texts]

    query_embed = passage_embed

    def count_truncated(self, texts):
        return 0


def test_del_manifiesto_al_ranking(tmp_path):
    data = tmp_path / "data"
    crawler.save(crawler.crawl(fetch=_fetch, sleep=lambda _: None), data)
    assert downloader.download(data, fetch=_fetch, sleep=lambda _: None) == (2, 2)
    assert classical_scraper.run(data) == (2, [])

    ids = [row["doc_id"] for row in read_csv(data / "processed" / "urls.csv")]
    gold = data / "gold_standard"
    atomic_write(gold / "sample_50.csv", csv_bytes([{"doc_id": d} for d in ids], ["doc_id"]))
    enriched = [
        {
            "doc_id": d,
            "status": "ok",
            "prompt_version": corpus.ENRICHMENT_VERSION,
            "main_topic": "Poetry",
            "secondary_topics": [],
            "keywords": [],
            "audience": [],
        }
        for d in ids
    ]
    atomic_write(
        data / "processed" / "books_enriched.jsonl",
        "".join(json.dumps(row) + "\n" for row in enriched).encode(),
    )
    corpus.run(data, sample_size=2)

    queries = [{"query_id": f"q{n}", "query": "murder"} for n in range(1, 6)]
    atomic_write(gold / "queries.csv", csv_bytes(queries, ["query_id", "query"]))
    qrels = [{"query_id": q["query_id"], "doc_id": d, "relevance": 0} for q in queries for d in ids]
    atomic_write(gold / "qrels_50.csv", csv_bytes(qrels, ["query_id", "doc_id", "relevance"]))

    retrieval.run(data, Falso)

    rows = read_csv(data / "processed" / "rankings.csv")
    crimen = crawler.doc_id(crawler.normalize_url(BASE + "catalogue/crimen_1/index.html"))
    primeros = [r for r in rows if r["query_id"] == "q1" and r["rank"] == "1"]
    assert len(primeros) == 8
    assert {r["doc_id"] for r in primeros if r["corpus"] != "A"} == {crimen}

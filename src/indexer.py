"""Inverted index: term -> {doc_id: tf}, plus panjang dokumen & metadata."""
import json
import pickle
import time
from collections import Counter

import config
from .content_filter import is_non_article
from .preprocess import detect_language, preprocess


class InvertedIndex:
    def __init__(self):
        self.postings = {}   # term -> {doc_id: tf}
        self.doc_len = {}    # doc_id -> jumlah token
        self.docs = {}       # doc_id -> metadata + teks asli (untuk snippet)

    @property
    def N(self):
        return len(self.docs)

    @property
    def avgdl(self):
        return sum(self.doc_len.values()) / max(self.N, 1)

    def add_document(self, doc):
        language = detect_language(f"{doc['title']} {doc['text']}")
        tokens = (
            preprocess(doc["title"], language) * config.TITLE_BOOST
            + preprocess(doc["text"], language)
        )
        did = doc["doc_id"]
        for term, tf in Counter(tokens).items():
            self.postings.setdefault(term, {})[did] = tf
        self.doc_len[did] = len(tokens)
        self.docs[did] = {k: doc[k] for k in ("title", "url", "source", "text")}
        self.docs[did]["language"] = language
        if doc.get("crawled_at"):
            self.docs[did]["crawled_at"] = doc["crawled_at"]

    def save(self, path=config.INDEX_FILE):
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "wb") as f:
            pickle.dump(self, f)

    @staticmethod
    def load(path=config.INDEX_FILE):
        with open(path, "rb") as f:
            return pickle.load(f)


def build_index(raw=config.RAW_FILE, out=config.INDEX_FILE):
    if not raw.exists():
        raise SystemExit(f"Korpus belum ada: {raw}. Jalankan dulu: python run.py crawl")
    t0 = time.time()
    idx = InvertedIndex()
    skipped = 0
    with open(raw, encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            doc = json.loads(line)
            if is_non_article(doc["title"], doc["url"]):
                skipped += 1
            else:
                idx.add_document(doc)
            if i % 50 == 0:
                print(f"  {i} dokumen diindeks...")
    idx.save(out)
    print_stats(idx)
    if skipped:
        print(f"Halaman non-artikel dilewati: {skipped}")
    print(f"Waktu indexing: {time.time() - t0:.1f} detik -> {out}")
    return idx


def print_stats(idx):
    """Angka-angka ini bisa langsung masuk laporan (bab korpus & indexing)."""
    per_src = Counter(d["source"] for d in idx.docs.values())
    print("=== Statistik Korpus & Indeks ===")
    print(f"Jumlah dokumen      : {idx.N}")
    for s, c in per_src.items():
        print(f"  - {s:<16}: {c}")
    print(f"Ukuran vocabulary   : {len(idx.postings)} term")
    print(f"Total token         : {sum(idx.doc_len.values())}")
    print(f"Rata-rata panjang   : {idx.avgdl:.1f} token/dokumen")
    print(f"Total posting       : {sum(len(p) for p in idx.postings.values())}")

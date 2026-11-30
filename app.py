"""TumbuhCari - web UI (Flask).  python app.py  ->  http://127.0.0.1:5050"""
import re
import threading
import time
import webbrowser

import pandas as pd
from flask import Flask, jsonify, request, send_from_directory

import config
from src.indexer import InvertedIndex
from src.preprocess import stem, stopwords_for, tokenize
from src.retrieval import BM25, TFIDF

app = Flask(__name__, static_folder="web", static_url_path="")
idx = InvertedIndex.load()
ENG = {"bm25": BM25(idx), "tfidf": TFIDF(idx)}
OTHER = {"bm25": "tfidf", "tfidf": "bm25"}
NAMES = {"popmama": "Popmama", "klikdokter": "KlikDokter", "haibunda": "HaiBunda",
         "theasianparent": "theAsianParent", "hellosehat": "HelloSehat",
         "unicef": "UNICEF", "parenting": "Parenting Indonesia"}


def snippet(text, query, language="id", width=280):
    """Potongan teks + penanda kata yang cocok (dicocokkan lewat stem, sama seperti mesin)."""
    stopwords = stopwords_for(language)
    qs = {stem(t, language) for t in tokenize(query) if t not in stopwords}
    flat = re.sub(r"\s+", " ", text)
    hit = lambda w: stem(w.lower(), language) in qs
    first = next((m.start() for m in re.finditer(r"[A-Za-z0-9]+", flat) if hit(m.group())), 0)
    start = max(0, first - 80)
    if start:
        start = flat.find(" ", start) + 1
    piece, segs, pos = flat[start:start + width], [], 0
    for m in re.finditer(r"[A-Za-z0-9]+", piece):
        if hit(m.group()):
            if m.start() > pos:
                segs.append([piece[pos:m.start()], 0])
            segs.append([m.group(), 1])
            pos = m.end()
    segs.append([piece[pos:], 0])
    return {"pre": start > 0, "post": start + width < len(flat), "segs": segs}


@app.get("/")
def home():
    return send_from_directory("web", "index.html")


@app.get("/api/info")
def info():
    srcs = {}
    for d in idx.docs.values():
        n = NAMES.get(d["source"], d["source"])
        srcs[n] = srcs.get(n, 0) + 1
    return jsonify({
        "docs": idx.N,
        "terms": len(idx.postings),
        "tokens": sum(idx.doc_len.values()),
        "avg_tokens": round(idx.avgdl, 1),
        "postings": sum(len(posting) for posting in idx.postings.values()),
        "sources": srcs,
    })


@app.get("/api/search")
def search():
    q = request.args.get("q", "").strip()[:200]
    k_param = request.args.get("k", "10").strip().lower()
    if k_param == "all":
        k = idx.N
    else:
        try:
            k = min(max(int(k_param), 3), idx.N)
        except (TypeError, ValueError):
            k = 10
    raw, ranks = {}, {}
    for key, eng in ENG.items():
        t0 = time.perf_counter()
        res = eng.search(q, k) if q else []
        raw[key] = (res, round((time.perf_counter() - t0) * 1000, 1))
        ranks[key] = {d: i for i, (d, _) in enumerate(res, 1)}
    body = {
        "query": q,
        "k": k,
        "unlimited": k_param == "all",
        "overlap": len(set(ranks["bm25"]) & set(ranks["tfidf"])),
        "results": {},
    }
    for key, (res, ms) in raw.items():
        items = []
        for i, (d, s) in enumerate(res, 1):
            doc = idx.docs[d]
            items.append({"rank": i, "title": doc["title"], "url": doc["url"],
                          "source": NAMES.get(doc["source"], doc["source"]), "score": round(s, 3),
                          "other_rank": ranks[OTHER[key]].get(d),
                          "crawled_at": doc.get("crawled_at"),
                          "snippet": snippet(
                              doc["text"], q, doc.get("language", "id")
                          )})
        body["results"][key] = {"ms": ms, "items": items}
    return jsonify(body)


@app.get("/api/evaluasi")
def evaluasi():
    if not (config.RESULTS_SUMMARY.exists() and config.RESULTS_PER_QUERY.exists()):
        return jsonify({})
    return jsonify({
        "summary": pd.read_csv(config.RESULTS_SUMMARY).to_dict("records"),
        "per_query": pd.read_csv(config.RESULTS_PER_QUERY).to_dict("records"),
        "limitation": (
            "Recall dihitung hanya terhadap dokumen relevan yang ditemukan "
            "oleh proses pooling top-20 kedua algoritma."
        ),
    })


if __name__ == "__main__":
    url = "http://127.0.0.1:5050"
    print(f"TumbuhCari berjalan di {url}  (Ctrl+C untuk berhenti)")
    threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    app.run(host="127.0.0.1", port=5050, debug=False)

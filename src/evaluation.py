"""Metrik evaluasi + pooling untuk membuat data relevansi (ground truth)."""
import math

import pandas as pd

import config


def precision_at_k(ranked, rel, k):
    return sum(d in rel for d in ranked[:k]) / k


def recall_at_k(ranked, rel, k):
    return sum(d in rel for d in ranked[:k]) / len(rel) if rel else 0.0


def f1_at_k(ranked, rel, k):
    p, r = precision_at_k(ranked, rel, k), recall_at_k(ranked, rel, k)
    return 2 * p * r / (p + r) if p + r else 0.0


def average_precision(ranked, rel):
    hits, total = 0, 0.0
    for i, d in enumerate(ranked, 1):
        if d in rel:
            hits += 1
            total += hits / i
    return total / len(rel) if rel else 0.0


def ndcg_at_k(ranked, rel, k):
    dcg = sum(1 / math.log2(i + 1) for i, d in enumerate(ranked[:k], 1) if d in rel)
    ideal = sum(1 / math.log2(i + 1) for i in range(1, min(len(rel), k) + 1))
    return dcg / ideal if ideal else 0.0


def load_queries(path=config.QUERIES_FILE):
    with open(path, encoding="utf-8") as f:
        return [l.strip() for l in f if l.strip() and not l.startswith("#")]


def make_pool(engines, queries, index, depth=20, out=config.JUDGMENTS_TEMPLATE):
    """Gabungkan top-`depth` dari semua algoritma per kueri -> CSV untuk dilabeli manual."""
    rows = []
    for q in queries:
        pooled = []
        for eng in engines.values():
            for d, _ in eng.search(q, depth):
                if d not in pooled:
                    pooled.append(d)
        for d in pooled:
            doc = index.docs[d]
            rows.append({"query": q, "doc_id": d, "title": doc["title"], "url": doc["url"],
                         "snippet": doc["text"][:250].replace("\n", " "), "relevant": ""})
    pd.DataFrame(rows).to_csv(out, index=False, encoding="utf-8-sig")
    return len(rows)


def load_judgments(path=config.JUDGMENTS_FILE):
    df = pd.read_csv(path)
    blank = df["relevant"].isna().sum()
    if blank:
        print(f"PERINGATAN: {blank} baris belum dilabeli, dianggap tidak relevan (0).")
    df["relevant"] = pd.to_numeric(df["relevant"], errors="coerce").fillna(0).astype(int)
    rel = {}
    for q, grp in df.groupby("query", sort=False):
        rel[q] = set(grp.loc[grp["relevant"] == 1, "doc_id"].astype(int))
    return rel


def evaluate(engines, judgments, k=10, depth=100):
    rows = []
    for q, rel in judgments.items():
        if not rel:
            print(f"PERINGATAN: kueri '{q}' tidak punya dokumen relevan, dilewati.")
            continue
        for name, eng in engines.items():
            ranked = [d for d, _ in eng.search(q, depth)]
            rows.append({
                "kueri": q, "algoritma": name, "jumlah_relevan": len(rel),
                f"P@{k}": precision_at_k(ranked, rel, k),
                f"R@{k}": recall_at_k(ranked, rel, k),
                f"F1@{k}": f1_at_k(ranked, rel, k),
                f"nDCG@{k}": ndcg_at_k(ranked, rel, k),
                "AP": average_precision(ranked, rel),
            })
    per_query = pd.DataFrame(rows)
    summary = per_query.drop(columns=["kueri", "jumlah_relevan"]).groupby("algoritma").mean()
    summary = summary.rename(columns={"AP": "MAP"})
    return per_query, summary

"""Entry point.  python run.py <crawl|stats|index|pool|eval>  (lihat README.md)"""
import argparse

import config


def engines_from_index():
    from src.indexer import InvertedIndex
    from src.retrieval import BM25, TFIDF
    idx = InvertedIndex.load()
    tfidf, bm25 = TFIDF(idx), BM25(idx)
    return idx, {tfidf.name: tfidf, bm25.name: bm25}


def main():
    p = argparse.ArgumentParser(description="Mesin pencari parenting - Kelompok 12")
    sub = p.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("crawl", help="kumpulkan korpus dari situs sumber")
    c.add_argument("--sources", nargs="*", help="nama sumber saja, mis. popmama parenting")
    c.add_argument("--per-source", type=int, help="target dokumen per sumber")

    sub.add_parser("index", help="bangun inverted index dari korpus")
    sub.add_parser("stats", help="statistik indeks (untuk laporan)")

    pl = sub.add_parser("pool", help="buat CSV pooling untuk pelabelan relevansi")
    pl.add_argument("--depth", type=int, default=20)

    e = sub.add_parser("eval", help="hitung metrik evaluasi dari judgments.csv")
    e.add_argument("--k", type=int, default=10)

    a = p.parse_args()

    if a.cmd == "crawl":
        from src.crawler import run_crawl
        run_crawl(a.sources, a.per_source)
    elif a.cmd == "index":
        from src.indexer import build_index
        build_index()
    elif a.cmd == "stats":
        from src.indexer import InvertedIndex, print_stats
        print_stats(InvertedIndex.load())
    elif a.cmd == "pool":
        from src.evaluation import load_queries, make_pool
        idx, engines = engines_from_index()
        n = make_pool(engines, load_queries(), idx, a.depth)
        print(f"{n} baris ditulis ke {config.JUDGMENTS_TEMPLATE}")
        print("Isi kolom 'relevant' dengan 1/0, lalu simpan sebagai evaluation/judgments.csv")
    elif a.cmd == "eval":
        from src.evaluation import evaluate, load_judgments
        if not config.JUDGMENTS_FILE.exists():
            raise SystemExit("evaluation/judgments.csv belum ada. Jalankan: python run.py pool")
        _, engines = engines_from_index()
        per_query, summary = evaluate(engines, load_judgments(), k=a.k)
        per_query.to_csv(config.RESULTS_PER_QUERY, index=False)
        summary.to_csv(config.RESULTS_SUMMARY)
        print(summary.round(4).to_string())
        print(f"\nTersimpan: {config.RESULTS_SUMMARY.name}, {config.RESULTS_PER_QUERY.name}")


if __name__ == "__main__":
    main()

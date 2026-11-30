"""Dua algoritma retrieval di atas inverted index yang sama (implementasi manual)."""
import math
import re
from collections import Counter, defaultdict

import config
from .preprocess import preprocess, query_languages


def _minimum_query_matches(term_count):
    return 1 if term_count <= 2 else math.ceil(term_count * 0.6)


def _merge_language_results(results_by_language, k):
    if len(results_by_language) == 1:
        return next(iter(results_by_language.values()))[:k]

    merged = {}
    for ranked in results_by_language.values():
        if not ranked or ranked[0][1] <= 0:
            continue
        top_score = ranked[0][1]
        for doc_id, score in ranked:
            merged[doc_id] = score / top_score
    return sorted(merged.items(), key=lambda item: (-item[1], item[0]))[:k]


class TFIDF:
    """Vector Space Model: bobot (1+log tf) * idf, kemiripan cosine."""
    name = "TF-IDF (VSM + Cosine)"

    def __init__(self, index):
        self.index = index
        n = index.N
        self.idf = {t: math.log((n + 1) / (len(p) + 1)) + 1 for t, p in index.postings.items()}
        norm = defaultdict(float)
        for t, plist in index.postings.items():
            for d, tf in plist.items():
                norm[d] += ((1 + math.log(tf)) * self.idf[t]) ** 2
        self.norm = {d: math.sqrt(v) for d, v in norm.items()}

    def search(self, query, k=10):
        results_by_language = {}
        for language in query_languages(query):
            qtf = Counter(preprocess(query, language))
            scores, matches, qnorm = defaultdict(float), defaultdict(int), 0.0
            for t, c in qtf.items():
                if t not in self.idf:
                    continue
                wq = (1 + math.log(c)) * self.idf[t]
                qnorm += wq * wq
                for d, tf in self.index.postings[t].items():
                    if self.index.docs[d].get("language", "id") != language:
                        continue
                    scores[d] += wq * (1 + math.log(tf)) * self.idf[t]
                    matches[d] += 1
            if not scores:
                continue
            qnorm = math.sqrt(qnorm)
            required_matches = _minimum_query_matches(len(qtf))
            ranked = [
                (d, s / (qnorm * self.norm[d]))
                for d, s in scores.items()
                if matches[d] >= required_matches
            ]
            ranked.sort(key=lambda x: (-x[1], x[0]))
            results_by_language[language] = ranked
        return _merge_language_results(results_by_language, k)


class BM25:
    """Okapi BM25 dengan normalisasi panjang dokumen."""
    name = "Okapi BM25"

    def __init__(self, index, k1=config.BM25_K1, b=config.BM25_B):
        self.index, self.k1, self.b = index, k1, b
        n = index.N
        self.idf = {t: math.log(1 + (n - len(p) + 0.5) / (len(p) + 0.5))
                    for t, p in index.postings.items()}
        self.avgdl = index.avgdl

    def search(self, query, k=10):
        results_by_language = {}
        for language in query_languages(query):
            scores, matches = defaultdict(float), defaultdict(int)
            terms = set(preprocess(query, language))
            for t in terms:
                if t not in self.idf:
                    continue
                for d, tf in self.index.postings[t].items():
                    if self.index.docs[d].get("language", "id") != language:
                        continue
                    dl = self.index.doc_len[d]
                    denom = tf + self.k1 * (1 - self.b + self.b * dl / self.avgdl)
                    scores[d] += self.idf[t] * tf * (self.k1 + 1) / denom
                    matches[d] += 1
            required_matches = _minimum_query_matches(len(terms))
            ranked = sorted(
                ((d, score) for d, score in scores.items()
                 if matches[d] >= required_matches),
                key=lambda x: (-x[1], x[0]),
            )
            if ranked:
                results_by_language[language] = ranked
        return _merge_language_results(results_by_language, k)


def snippet(text, query, width=300):
    """Potongan teks di sekitar kata kueri pertama yang ketemu, kata kueri ditebalkan."""
    flat = re.sub(r"\s+", " ", text)
    words = [w for w in re.findall(r"[a-z0-9]+", query.lower()) if len(w) > 2]
    pos = -1
    for w in words:
        m = re.search(re.escape(w), flat, re.I)
        if m:
            pos = m.start()
            break
    start = max(0, pos - width // 3) if pos >= 0 else 0
    piece = flat[start:start + width]
    prefix = "… " if start > 0 else ""
    suffix = " …" if start + width < len(flat) else ""
    piece = piece.replace("$", "\\$")
    for w in words:
        piece = re.sub(f"({re.escape(w)})", r"**\1**", piece, flags=re.I)
    return prefix + piece + suffix

import json
import tempfile
import unittest
from pathlib import Path

from src.content_filter import is_non_article
from src.crawler import extract
from src.indexer import build_index


class ContentFilterTests(unittest.TestCase):
    def test_excludes_obvious_non_article_urls_and_titles(self):
        self.assertTrue(is_non_article("", "https://example.test/privacy-policy"))
        self.assertTrue(is_non_article("Tentang Kami", "https://example.test/about"))
        self.assertTrue(is_non_article("Kebijakan Pengembalian Dana", "https://example.test/page"))

    def test_extract_rejects_policy_page_even_when_marked_as_article(self):
        paragraphs = "".join(f"<p>{'kebijakan privasi data pengguna ' * 35}</p>" for _ in range(5))
        page = (
            '<meta property="og:title" content="Kebijakan Privasi">'
            '<meta property="og:type" content="article">'
            f"<article>{paragraphs}</article>"
        )

        self.assertIsNone(extract(page, "https://example.test/privacy-policy", "example"))

    def test_keeps_editorial_pages_and_filters_legacy_corpus_during_indexing(self):
        article = {
            "doc_id": 1,
            "source": "example",
            "url": "https://example.test/parenting/tips",
            "title": "Tips Merawat Anak",
            "text": "parenting kesehatan anak " * 60,
            "crawled_at": "2026-11-28T10:00:00",
        }
        policy = {
            "doc_id": 2,
            "source": "example",
            "url": "https://example.test/privacy-policy",
            "title": "Kebijakan Privasi",
            "text": "kebijakan privasi data " * 60,
            "crawled_at": "2026-11-28T10:00:00",
        }

        with tempfile.TemporaryDirectory() as temp_dir:
            raw_path = Path(temp_dir) / "corpus.jsonl"
            index_path = Path(temp_dir) / "index.pkl"
            raw_path.write_text(
                "\n".join(json.dumps(doc) for doc in (article, policy)) + "\n",
                encoding="utf-8",
            )

            index = build_index(raw_path, index_path)

        self.assertEqual(index.N, 1)
        self.assertEqual(index.docs[1]["title"], "Tips Merawat Anak")
        self.assertEqual(index.docs[1]["crawled_at"], article["crawled_at"])


if __name__ == "__main__":
    unittest.main()

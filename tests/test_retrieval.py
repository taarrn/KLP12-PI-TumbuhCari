import unittest

from src.indexer import InvertedIndex
from src.preprocess import preprocess
from src.retrieval import BM25, TFIDF


class RetrievalMatchTests(unittest.TestCase):
    def test_long_query_does_not_return_documents_matching_only_one_term(self):
        query = "perawatan bayi qxzblarp"
        terms = list(dict.fromkeys(preprocess(query)))
        self.assertGreaterEqual(len(terms), 3)

        index = InvertedIndex()
        index.docs = {1: {}, 2: {}}
        index.doc_len = {1: 100, 2: 100}
        index.postings = {
            terms[0]: {1: 1, 2: 1},
            terms[1]: {2: 1},
        }

        for engine in (BM25(index), TFIDF(index)):
            self.assertEqual([doc_id for doc_id, _ in engine.search(query)], [2])

    def test_english_query_matches_english_document_with_english_stemming(self):
        index = InvertedIndex()
        index.add_document({
            "doc_id": 1,
            "source": "example",
            "url": "https://example.test/english",
            "title": "Child Development",
            "text": "Children are running and learning about healthy development. " * 20,
        })
        index.add_document({
            "doc_id": 2,
            "source": "example",
            "url": "https://example.test/indonesian",
            "title": "Perkembangan Anak",
            "text": "Anak berkembang sehat dan belajar setiap hari. " * 20,
        })
        index.add_document({
            "doc_id": 3,
            "source": "example",
            "url": "https://example.test/data-protection",
            "title": "Data Protection Statement",
            "text": (
                "Protecting personal data is important. Our privacy statement "
                "explains how information is collected and protected. "
            ) * 15,
        })

        self.assertEqual(index.docs[1]["language"], "en")
        self.assertEqual(index.docs[2]["language"], "id")
        for engine in (BM25(index), TFIDF(index)):
            self.assertEqual(
                [doc_id for doc_id, _ in engine.search("children developing")],
                [1],
            )
            self.assertIn(
                3,
                [doc_id for doc_id, _ in engine.search("data protection statement")],
            )


if __name__ == "__main__":
    unittest.main()

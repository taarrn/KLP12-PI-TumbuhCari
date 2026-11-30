import io
import unittest

from src.crawler import crawl_source


class CrawlerResumeTests(unittest.TestCase):
    def test_revisits_saved_seed_to_discover_new_links(self):
        seed = "https://example.test/seed"
        article = "https://example.test/article"

        class FakeFetcher:
            def __init__(self):
                self.requested = []

            def delay_for(self, url):
                return 0, False

            def get(self, url):
                self.requested.append(url)
                if url == seed:
                    return '<a href="/article">Article</a>'
                return "<html><title>Article</title></html>"

        fetcher = FakeFetcher()
        crawl_source(
            fetcher,
            {"name": "example", "domain": "example.test", "seeds": [seed]},
            need=1,
            seen_urls={seed},
            seen_titles=set(),
            out_file=io.StringIO(),
            next_id=0,
        )

        self.assertEqual(fetcher.requested, [seed, article])


if __name__ == "__main__":
    unittest.main()

"""Konfigurasi utama. Edit bagian SOURCES sesuai hasil cek manual di browser."""
from pathlib import Path

BASE = Path(__file__).parent
RAW_FILE = BASE / "data" / "raw" / "corpus.jsonl"
INDEX_FILE = BASE / "data" / "index" / "index.pkl"
EVAL_DIR = BASE / "evaluation"
QUERIES_FILE = EVAL_DIR / "queries.txt"
JUDGMENTS_TEMPLATE = EVAL_DIR / "judgments_template.csv"
JUDGMENTS_FILE = EVAL_DIR / "judgments.csv"
RESULTS_SUMMARY = EVAL_DIR / "hasil_evaluasi.csv"
RESULTS_PER_QUERY = EVAL_DIR / "hasil_evaluasi_per_query.csv"

# ---- Crawler ----
USER_AGENT = "Mozilla/5.0 (compatible; Kelompok12-IR-Crawler/1.0; tugas kuliah Penelusuran Informasi)"
DELAY = 1.0          # detik antar request (sopan ke server)
TIMEOUT = 8
MIN_WORDS = 150      # halaman dengan teks lebih pendek dianggap bukan artikel
TARGET_DOCS = 600   # target total (min tugas 300, sisanya cadangan)

SOURCES = [
    {
        "name": "popmama",
        "domain": "www.popmama.com",
        "seeds": [
            "https://www.popmama.com/",
            "https://www.popmama.com/pregnancy",
            "https://www.popmama.com/baby",
            "https://www.popmama.com/kid",
            "https://www.popmama.com/kid/1-3-years-old",
            "https://www.popmama.com/kid/4-5-years-old",
            "https://www.popmama.com/big-kid",
            "https://www.popmama.com/life",
            "https://www.popmama.com/tag/tips-parenting",
            "https://www.popmama.com/tag/toddler",
            "https://www.popmama.com/tag/mpasi",
            "https://www.popmama.com/tag/penyakit-anak",
            "https://www.popmama.com/tag/kesehatan-anak",
        ],
        "sitemaps": ["https://www.popmama.com/sitemap.xml"],
        "skip": [r"/amp$"],
    },
    {
        "name": "klikdokter",
        "domain": "www.klikdokter.com",
        "seeds": [
            "https://www.klikdokter.com/ibu-anak",
            "https://www.klikdokter.com/ibu-anak/kehamilan",
            "https://www.klikdokter.com/ibu-anak/kesehatan-bayi",
            "https://www.klikdokter.com/ibu-anak/kesehatan-anak",
            "https://www.klikdokter.com/info-sehat",
        ],
        "sitemaps": ["https://www.klikdokter.com/sitemap.xml"],
        "skip": [r"/amp$", r"/tanya-dokter/", r"/obat/"],
    },
    {
        # Pagination memakai ?page=N, jadi parameter "page" dipertahankan (keep_query).
        "name": "hellosehat",
        "domain": "hellosehat.com",
        "seeds": [
            "https://hellosehat.com/parenting/anak-1-sampai-5-tahun/perkembangan-balita/",
            "https://hellosehat.com/parenting/anak-1-sampai-5-tahun/tumbuh-kembang-balita/",
            "https://hellosehat.com/parenting/anak-6-sampai-9-tahun/tumbuh-kembang-anak/",
            "https://hellosehat.com/parenting/tips-parenting/",
        ] + [f"https://hellosehat.com/parenting/anak-1-sampai-5-tahun/perkembangan-balita/?page={i}"
             for i in range(2, 14)],
        "sitemaps": [],
        "allow": [r"/parenting/"],
        "keep_query": ["page"],
        "skip": [r"/amp$"],
    },
    {
        "name": "orami",
        "domain": "www.orami.co.id",
        "seeds": [
            "https://www.orami.co.id/magazine/categories/balita-dan-anak",
            "https://www.orami.co.id/magazine/categories/2-3-tahun",
            "https://www.orami.co.id/magazine/tags/balita-dan-anak",
            "https://www.orami.co.id/magazine/tags/perkembangan-balita",
        ],
        "sitemaps": [],
        "allow": [r"/magazine/"],
        "skip": [r"/amp$"],
    },
    {
        "name": "theasianparent",
        "domain": "id.theasianparent.com",
        "seeds": [
            "https://id.theasianparent.com/",
            "https://id.theasianparent.com/gangguan-tumbuh-kembang",
            "https://id.theasianparent.com/tips-tumbuh-kembang-anak-periode-golden-age",
        ],
        "sitemaps": [],
        "skip": [r"/amp$"],
    },
    {
        # Situs UNICEF luas, jadi dibatasi ke bagian Kampung Pengasuhan (allow).
        "name": "unicef",
        "domain": "www.unicef.org",
        "seeds": [
            "https://www.unicef.org/indonesia/id/kampung-pengasuhan",
            "https://www.unicef.org/indonesia/id/kampung-pengasuhan/perkembangan-bayi-pada-usia-1-tahun",
        ],
        "sitemaps": [],
        "allow": [r"/indonesia/id/kampung-pengasuhan"],
    },
]

# ---- Preprocessing ----
DOMAIN_STOPWORDS = {"mama", "bunda", "moms", "mom", "popmama", "parents", "baca", "juga"}

# ---- Parameter algoritma ----
BM25_K1 = 1.5
BM25_B = 0.75
TITLE_BOOST = 2      # judul dihitung 2x saat indexing
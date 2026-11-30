# Mesin Pencari Parenting & Tumbuh Kembang Anak (Kelompok 12)

Vertical search engine untuk korpus teks Bahasa Indonesia. Dua algoritma dibandingkan:
**TF-IDF (VSM + cosine)** vs **Okapi BM25**, keduanya diimplementasikan manual di atas satu inverted index.

## Setup
```bash
python -m venv venv
```

Aktifkan environment sesuai sistem:

**Windows (PowerShell)**
```powershell
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

**Windows (Command Prompt)**
```bat
venv\Scripts\activate.bat
python -m pip install -r requirements.txt
```

**Linux/macOS**
```bash
source venv/bin/activate
python -m pip install -r requirements.txt
```

Disarankan menggunakan Python 3.10 atau lebih baru.

## Alur kerja
| Langkah | Perintah | Hasil |
|---|---|---|
| 1. Crawling | `python run.py crawl` | `data/raw/corpus.jsonl` (1 baris = 1 artikel) |
| 2. Indexing | `python run.py index` | `data/index/index.pkl` + statistik korpus untuk laporan |
| Cek korpus | `python run.py stats` | jumlah dokumen, vocabulary, dan panjang rata-rata dokumen |
| 3. Pooling | `python run.py pool` | `evaluation/judgments_template.csv` |
| 4. Labeli | isi kolom `relevant` (1/0), simpan sebagai `evaluation/judgments.csv` | ground truth |
| 5. Evaluasi | `python run.py eval` | `hasil_evaluasi.csv` (MAP, P/R/F1/nDCG@10) + per kueri |
| 6. UI utama | `python app.py` | tampilan perbandingan dua algoritma pada Flask |

## Sebelum crawling (penting)
- Edit `config.py` -> `SOURCES`. Seeds dan sitemap di sana **tebakan awal**; buka tiap situs di browser,
  cek menu kategori dan `/sitemap.xml`, lalu sesuaikan. URL yang gagal otomatis dilewati.
- Crawler patuh `robots.txt`, jeda 1 detik antar request, dan bisa dilanjutkan kalau terhenti.
- Halaman minimal 150 kata dan ditandai `og:type=article` atau memiliki tag `<article>` dengan banyak
  paragraf. Halaman legal, kebijakan, dan profil umum dikecualikan saat crawling dan indexing.
- Untuk kueri dengan tiga term atau lebih, dokumen harus cocok dengan setidaknya 60% term kueri
  agar satu kata umum saja tidak menghasilkan banyak artikel yang meleset.
- Target default 600 dokumen (min. tugas 300). Lihat jumlah hasil terindeks dengan `python run.py stats`.

## Status korpus
Korpus mentah tersimpan di `data/raw/corpus.jsonl`. Indexing melewati halaman yang jelas bukan artikel
tanpa mengubah korpus mentah. Preprocessing mendeteksi bahasa Indonesia atau Inggris, menggunakan
Sastrawi untuk Indonesia dan Snowball untuk Inggris, serta stopword sesuai bahasa. Setelah mengubah
filter, preprocessing, atau korpus, jalankan `python run.py index`, lalu `python run.py stats` untuk
melihat jumlah dokumen yang benar-benar dicari UI.

## Evaluasi
- Edit `evaluation/queries.txt` (min. 10 kueri, sesuaikan dengan isi korpus).
- Pooling: top-20 dari kedua algoritma digabung per kueri lalu dilabeli manual. Karena hanya dokumen
  hasil pooling yang dilabeli, recall dihitung terhadap dokumen relevan di pool (tulis ini di laporan sebagai batasan).
- Gunakan aturan relevansi yang konsisten: `1` jika artikel dapat menjawab kueri secara langsung atau relevan bagi kebutuhan parenting, dan `0` jika hanya menyebut kata yang sama atau tidak menjawab kebutuhan kueri.
- Idealnya pelabelan dilakukan dua orang secara terpisah, lalu selisih penilaian didiskusikan dan dibakukan.
- Setelah `judgments.csv` selesai, jalankan `python run.py eval`.

Hasil evaluasi yang tersimpan perlu dihitung ulang setelah korpus atau indeks berubah. Jika dokumen pada
pooling lama sudah dikecualikan, buat pool baru dan periksa kembali label sebelum membandingkan metrik.

## Troubleshooting
| Masalah | Penyelesaian |
|---|---|
| `judgments.csv belum ada` | Jalankan `python run.py pool`, isi kolom `relevant`, lalu simpan sebagai `evaluation/judgments.csv` |
| `InvertedIndex.load()` gagal atau indeks tidak ditemukan | Jalankan `python run.py crawl`, lanjutkan dengan `python run.py index` |
| Crawler tidak mendapat dokumen | Periksa URL sumber dan `robots.txt`, buka situs untuk mencari sitemap atau kategori artikel, lalu ubah `config.py` |
| Situs memuat konten melalui JavaScript | Tambahkan sumber HTML lain dengan `python run.py crawl --sources nama_sumber` atau gunakan sumber yang menyediakan artikel HTML |
| Port UI sudah digunakan | Hentikan proses lama atau ubah port pada konfigurasi Flask |

## Struktur
```
config.py        pengaturan (sumber, parameter BM25, stopword domain)
run.py           CLI: crawl | index | stats | pool | eval
app.py           UI Flask
src/crawler.py   fetch, robots.txt, sitemap, ekstraksi artikel
src/preprocess.py  case folding, tokenisasi, stopword dan stemming Indonesia/Inggris
src/indexer.py   inverted index (term -> {doc_id: tf}) + doc length
src/retrieval.py TF-IDF cosine & BM25
src/evaluation.py  P@k, R@k, F1@k, AP/MAP, nDCG@k, pooling
```

## Kerangka laporan (Kelompok_12.pdf)
1. Pendahuluan (topik, tujuan) · 2. Pengumpulan korpus (sumber, jumlah, kendala) ·
3. Preprocessing & indexing (deteksi bahasa, Sastrawi/Snowball, inverted index) ·
4. Algoritma retrieval (rumus TF-IDF dan BM25, alasan pemilihan, parameter k1/b) ·
5. Evaluasi (kueri, pooling, tabel metrik, analisis kenapa satu algoritma lebih baik) ·
6. Antarmuka (screenshot) · 7. Kesimpulan · Referensi · **Halaman terakhir: kontribusi tiap anggota**

## Tampilan web (TumbuhCari)
UI utama sekarang berbasis Flask: `python app.py` lalu buka http://127.0.0.1:5050 (browser terbuka otomatis).
File tampilan ada di `web/` (index.html, style.css, app.js). Font dimuat dari Google Fonts, jadi butuh internet
saat demo; tanpa internet tampilan memakai font sistem. Versi Streamlit lama tetap ada di `app_streamlit.py`
(`pip install streamlit` lalu `streamlit run app_streamlit.py`).

## Anggota Kelompok 12
| Nama | NPM |
|---|---|
| Hazairin | 2408107010001 |
| Raisa Salsa Nabila | 2408107010007 |
| Thary Nabila Jannatul Rizki | 2408107010009 |

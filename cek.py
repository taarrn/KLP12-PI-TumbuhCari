"""Diagnosis satu URL: kenapa lolos / ditolak sebagai artikel.   python cek.py <url>
Skrip mandiri: cukup taruh di folder project (sejajar run.py), tidak perlu file lain diganti."""
import re
import sys

import requests
from bs4 import BeautifulSoup

MIN_WORDS = 150
UA = "Mozilla/5.0 (compatible; Kelompok12-IR-Crawler/1.0; tugas kuliah Penelusuran Informasi)"

if len(sys.argv) < 2:
    raise SystemExit("Pemakaian: python cek.py <url>")
url = sys.argv[1]

try:
    r = requests.get(url, headers={"User-Agent": UA, "Accept-Language": "id-ID,id;q=0.9"}, timeout=15)
except requests.RequestException as e:
    raise SystemExit(f"Gagal mengunduh: {e}")

print(f"Status          : {r.status_code} ({r.headers.get('Content-Type', '?')})")
if r.url != url:
    print(f"Dialihkan ke    : {r.url}")
if "charset" not in r.headers.get("Content-Type", "").lower():
    r.encoding = "utf-8"
html = r.text
soup = BeautifulSoup(html, "html.parser")


def meta(prop):
    t = soup.find("meta", attrs={"property": prop})
    return t.get("content", "").strip() if t else ""


title = meta("og:title") or (soup.h1.get_text(" ", strip=True) if soup.h1 else "") or \
    (soup.title.get_text(strip=True) if soup.title else "")
og_type = meta("og:type").lower()
has_article = soup.find("article") is not None
n_links = len(soup.find_all("a", href=True))
framework = [n for n, k in (("Next.js", "__NEXT_DATA__"), ("Nuxt", "__NUXT__"), ("React root", 'id="root"'),
                            ("Cloudflare", "cf-browser-verification"), ("Captcha", "captcha")) if k in html]

for t in soup(["script", "style", "nav", "header", "footer", "aside", "form", "noscript", "iframe", "figure", "svg"]):
    t.decompose()
box = soup.find("article") or soup.find("main") or soup.body
parts, seen = [], set()
for el in (box.find_all(["p", "h2", "h3", "li"]) if box else []):
    txt = re.sub(r"\s+", " ", el.get_text(" ", strip=True))
    if (el.name in ("p", "li") and len(txt) < 40) or len(txt) < 3 or txt in seen:
        continue
    seen.add(txt)
    parts.append(txt)
text = "\n".join(parts)
words = len(text.split())
n_par = len(box.find_all("p")) if box else 0

print(f"Ukuran HTML     : {len(html)} karakter, {n_links} link")
print(f"Judul           : {title[:90] or '(kosong)'}")
print(f"og:type         : {og_type or '(tidak ada)'}")
print(f"Tag <article>   : {has_article}")
print(f"Paragraf / kata : {n_par} / {words}")
if framework:
    print(f"Terdeteksi      : {', '.join(framework)}")

marked = og_type == "article" or (has_article and n_par >= 5)
if not title:
    verdict, hint = "DITOLAK", "tidak ada judul"
elif words < MIN_WORDS:
    verdict, hint = "DITOLAK", f"teks terlalu pendek ({words} kata, minimal {MIN_WORDS})"
elif marked:
    verdict, hint = "LOLOS", "ok"
else:
    verdict, hint = "DITOLAK", f"tidak ditandai artikel (og:type='{og_type}', <article>={has_article}, paragraf={n_par})"
print(f"Verdict         : {verdict} ({hint})")

if verdict == "DITOLAK":
    if words < MIN_WORDS:
        print("Kesimpulan      : teks hampir kosong -> konten kemungkinan dimuat via JavaScript / diblokir. Lewati sumber ini.")
    elif n_par >= 8:
        print('Kesimpulan      : teks banyak tapi tanpa penanda artikel -> pakai "loose": True di config.py (perlu crawler.py terbaru).')
print("Cuplikan teks   :", text[:220].replace("\n", " ") or "(kosong)")

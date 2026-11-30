"""Crawler sederhana untuk membangun korpus artikel parenting.

Alur per sumber: sitemap + seed -> antrian BFS -> unduh halaman -> ekstrak artikel
-> simpan ke JSONL (1 baris = 1 dokumen). Bisa dilanjutkan (resume) kalau dihentikan.
"""
import html
import json
import math
import re
import time
from collections import Counter, deque
from datetime import datetime
from urllib import robotparser
from urllib.parse import parse_qsl, urlencode, urldefrag, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

import config
from .content_filter import is_non_article

SKIP_EXT = (".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".pdf", ".zip",
            ".mp4", ".mp3", ".css", ".js", ".xml", ".ico", ".gz")


def normalize(url: str, keep=()) -> str:
    """Buang fragment & query string, kecuali parameter di `keep` (mis. 'page' untuk paginasi)."""
    url, _ = urldefrag(url)
    p = urlparse(url)
    query = urlencode([(k, v) for k, v in parse_qsl(p.query) if k in keep])
    return p._replace(query=query).geturl().rstrip("/")


class Fetcher:
    """Request sopan: patuh robots.txt, ada jeda antar request."""

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": config.USER_AGENT,
            "Accept-Language": "id-ID,id;q=0.9,en;q=0.5",
        })
        self._robots = {}
        self._last = 0.0

    def _rules(self, url):
        p = urlparse(url)
        host = f"{p.scheme}://{p.netloc}"
        if host not in self._robots:
            rp = robotparser.RobotFileParser()
            try:
                r = self.session.get(f"{host}/robots.txt", timeout=config.TIMEOUT)
                if r.status_code == 200:
                    rp.parse(r.text.splitlines())
                elif r.status_code in (401, 403):
                    rp.disallow_all = True
                else:
                    rp.allow_all = True
            except requests.RequestException:
                rp.allow_all = True
            rp.modified()
            self._robots[host] = rp
        return self._robots[host]

    def delay_for(self, url):
        """Jeda efektif per request (hasil gabungan config & Crawl-delay robots.txt) + status blokir."""
        rules = self._rules(url)
        return max(config.DELAY, float(rules.crawl_delay(config.USER_AGENT) or 0)), rules.disallow_all

    def get(self, url):
        rules = self._rules(url)
        if not rules.can_fetch(config.USER_AGENT, url):
            return None
        delay = max(config.DELAY, float(rules.crawl_delay(config.USER_AGENT) or 0))
        wait = delay - (time.time() - self._last)
        if wait > 0:
            time.sleep(wait)
        try:
            r = self.session.get(url, timeout=config.TIMEOUT)
        except requests.RequestException:
            return None
        finally:
            self._last = time.time()
        if r.status_code != 200:
            return None
        ctype = r.headers.get("Content-Type", "").lower()
        if "html" not in ctype and "xml" not in ctype:
            return None
        if "charset" not in ctype:
            r.encoding = "utf-8"
        return r.text


def extract(html_text: str, url: str, source: str):
    """Ambil judul + isi artikel. Return None kalau halaman bukan artikel."""
    soup = BeautifulSoup(html_text, "html.parser")

    def meta(prop):
        tag = soup.find("meta", attrs={"property": prop})
        return tag.get("content", "").strip() if tag else ""

    title = (meta("og:title")
             or (soup.h1.get_text(" ", strip=True) if soup.h1 else "")
             or (soup.title.get_text(strip=True) if soup.title else ""))
    title = re.sub(r"\s+", " ", title).strip()
    if not title or is_non_article(title, url):
        return None
    og_type = meta("og:type").lower()
    has_article = soup.find("article") is not None

    for tag in soup(["script", "style", "nav", "header", "footer", "aside",
                     "form", "noscript", "iframe", "figure", "svg"]):
        tag.decompose()

    container = soup.find("article") or soup.find("main") or soup.body
    if container is None:
        return None

    parts, seen = [], set()
    for el in container.find_all(["p", "h2", "h3", "li"]):
        txt = re.sub(r"\s+", " ", el.get_text(" ", strip=True))
        if el.name in ("p", "li") and len(txt) < 40:
            continue
        if len(txt) < 3 or txt in seen:
            continue
        seen.add(txt)
        parts.append(txt)

    text = "\n".join(parts)
    if len(text.split()) < config.MIN_WORDS:
        return None
    # lolos kalau ditandai artikel oleh situs (og:type / tag <article> + banyak paragraf)
    if not (og_type == "article" or (has_article and len(container.find_all("p")) >= 5)):
        return None

    return {
        "source": source,
        "url": url,
        "title": title,
        "text": text,
        "crawled_at": datetime.now().isoformat(timespec="seconds"),
    }


def extract_links(html_text: str, base_url: str):
    soup = BeautifulSoup(html_text, "html.parser")
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if href.startswith(("mailto:", "tel:", "javascript:", "#")):
            continue
        yield urljoin(base_url, href)


def sitemap_urls(fetcher: Fetcher, sm_url: str, limit: int, depth: int = 0):
    xml = fetcher.get(sm_url)
    if not xml:
        return []
    out = []
    for loc in re.findall(r"<loc>\s*(.*?)\s*</loc>", xml, re.S):
        loc = html.unescape(loc)
        if loc.lower().endswith(".xml") and depth < 2:
            out += sitemap_urls(fetcher, loc, limit - len(out), depth + 1)
        else:
            out.append(loc)
        if len(out) >= limit:
            break
    return out


def crawl_source(fetcher, src, need, seen_urls, seen_titles, out_file, next_id):
    domain = src["domain"]
    queue, queued = deque(), set()

    def push(u, revisit=False):
        u = normalize(u, src.get("keep_query", ()))
        allow = src.get("allow")
        if (urlparse(u).netloc != domain or u.lower().endswith(SKIP_EXT)
                or u in queued or (u in seen_urls and not revisit)
                or is_non_article("", u)
                or (allow and not any(re.search(pat, u) for pat in allow))
                or any(re.search(pat, u) for pat in src.get("skip", []))):
            return
        queued.add(u)
        queue.append(u)

    for s in src["seeds"]:
        push(s, revisit=True)
    for sm in src.get("sitemaps", []):
        for u in sitemap_urls(fetcher, sm, limit=need * 4):
            push(u)

    print(f"[{src['name']}] antrian awal: {len(queue)} URL, target {need} dokumen")
    delay, blocked = fetcher.delay_for(src["seeds"][0])
    print(f"[{src['name']}] jeda {delay:.1f} dtk/request" + ("  | robots.txt MELARANG crawling" if blocked else ""))
    got = fetched = 0
    max_fetch = src.get("max_fetch", need * 8)   # batas halaman diunduh; bisa diatur per sumber di config
    while queue and got < need and fetched < max_fetch:
        url = queue.popleft()
        fetched += 1
        if fetched % 25 == 0:
            print(f"  ... {fetched}/{max_fetch} halaman diunduh, {got} artikel, antrian {len(queue)}")
        page = fetcher.get(url)
        if not page:
            continue
        doc = extract(page, url, src["name"])
        if doc:
            key = (src["name"], doc["title"].lower())
            if key not in seen_titles:
                seen_titles.add(key)
                seen_urls.add(url)
                doc["doc_id"] = next_id
                next_id += 1
                got += 1
                out_file.write(json.dumps(doc, ensure_ascii=False) + "\n")
                out_file.flush()
                print(f"  [{got}/{need}] {doc['title'][:70]}")
        for link in extract_links(page, url):
            push(link)
    print(f"[{src['name']}] selesai: {got} dokumen baru dari {fetched} halaman diunduh")
    return got, next_id


def run_crawl(names=None, per_source=None):
    config.RAW_FILE.parent.mkdir(parents=True, exist_ok=True)
    seen_urls, seen_titles, per_src_count, next_id = set(), set(), Counter(), 0
    if config.RAW_FILE.exists():
        with open(config.RAW_FILE, encoding="utf-8") as f:
            for line in f:
                d = json.loads(line)
                seen_urls.add(d["url"])
                seen_titles.add((d["source"], d["title"].lower()))
                per_src_count[d["source"]] += 1
                next_id = max(next_id, d["doc_id"] + 1)
        print(f"Melanjutkan: sudah ada {sum(per_src_count.values())} dokumen")

    sources = [s for s in config.SOURCES if not names or s["name"] in names]
    if not sources:
        raise SystemExit("Nama sumber tidak ditemukan di config.SOURCES")
    per = per_source or math.ceil(config.TARGET_DOCS / len(sources))

    fetcher = Fetcher()
    with open(config.RAW_FILE, "a", encoding="utf-8") as out:
        for src in sources:
            need = per - per_src_count[src["name"]]
            if need <= 0:
                print(f"[{src['name']}] sudah memenuhi target {per}, dilewati")
                continue
            _, next_id = crawl_source(fetcher, src, need, seen_urls, seen_titles, out, next_id)
    print(f"Total dokumen di korpus: {next_id}")
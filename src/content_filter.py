"""Helpers for excluding obvious non-editorial pages from the search corpus."""
import re
from urllib.parse import unquote, urlparse


_NON_ARTICLE_PATH = re.compile(
    r"/(?:about(?:-us)?|privacy(?:-policy)?|terms(?:-and-conditions)?|"
    r"return-and-cancellation-policy|refund-policy|disclaimer|"
    r"pedoman-media-siber|kebijakan-(?:privasi|pengembalian(?:-dana)?))/?$",
    re.IGNORECASE,
)
_NON_ARTICLE_TITLE = re.compile(
    r"\b(?:tentang kami|about us|kebijakan privasi|privacy policy|"
    r"syarat dan ketentuan|terms (?:and|&) conditions|"
    r"kebijakan pengembalian(?: dana)?|return(?: and cancellation)? policy|"
    r"refund policy|disclaimer|pedoman media siber)\b",
    re.IGNORECASE,
)


def is_non_article(title: str, url: str) -> bool:
    """Return whether a page is clearly a policy, about, or legal page."""
    path = unquote(urlparse(url).path)
    return bool(_NON_ARTICLE_PATH.search(path) or _NON_ARTICLE_TITLE.search(title))

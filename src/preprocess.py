"""Pipeline teks bilingual untuk bahasa Indonesia dan Inggris."""
import re
from functools import lru_cache
from typing import Optional

import snowballstemmer
from langdetect import DetectorFactory, LangDetectException, detect, detect_langs
from Sastrawi.Stemmer.StemmerFactory import StemmerFactory
from Sastrawi.StopWordRemover.StopWordRemoverFactory import StopWordRemoverFactory

import config

DetectorFactory.seed = 0

ENGLISH_STOPWORDS = {
    "a", "about", "above", "after", "again", "against", "all", "am", "an",
    "and", "any", "are", "as", "at", "be", "because", "been", "before",
    "being", "below", "between", "both", "but", "by", "can", "could",
    "did", "do", "does", "doing", "down", "during", "each", "few", "for",
    "from", "further", "had", "has", "have", "having", "he", "her", "here",
    "hers", "herself", "him", "himself", "his", "how", "i", "if", "in",
    "into", "is", "it", "its", "itself", "just", "me", "more", "most",
    "my", "myself", "no", "nor", "not", "of", "off", "on", "once", "only",
    "or", "other", "our", "ours", "ourselves", "out", "over", "own", "same",
    "she", "should", "so", "some", "such", "than", "that", "the", "their",
    "theirs", "them", "themselves", "then", "there", "these", "they",
    "this", "those", "through", "to", "too", "under", "until", "up", "very",
    "was", "we", "were", "what", "when", "where", "which", "while", "who",
    "whom", "why", "with", "would", "you", "your", "yours", "yourself",
    "yourselves",
}

STOPWORDS_BY_LANGUAGE = {
    "id": set(StopWordRemoverFactory().get_stop_words()) | config.DOMAIN_STOPWORDS,
    "en": ENGLISH_STOPWORDS | config.DOMAIN_STOPWORDS,
}
STOPWORDS = STOPWORDS_BY_LANGUAGE["id"]
_id_stemmer = StemmerFactory().create_stemmer()
_en_stemmer = snowballstemmer.stemmer("english")
_URL = re.compile(r"https?://\S+|www\.\S+")


def tokenize(text: str):
    """Huruf kecil, buang URL & tanda baca, sisakan token huruf/angka."""
    return re.findall(r"[a-z]+|\d+", _URL.sub(" ", text.lower()))


@lru_cache(maxsize=None)
def stem(word: str, language: str = "id") -> str:
    if language == "en":
        return _en_stemmer.stemWord(word)
    if language == "id":
        return _id_stemmer.stem(word)
    raise ValueError(f"Bahasa tidak didukung: {language}")


def detect_language(text: str) -> str:
    sample = " ".join(tokenize(text))[:10000]
    if not sample:
        return "id"
    try:
        language = detect(sample)
    except LangDetectException:
        return "id"
    return language if language in STOPWORDS_BY_LANGUAGE else "id"


def query_languages(text: str):
    sample = " ".join(tokenize(text))[:10000]
    if not sample:
        return ("id", "en")
    try:
        predictions = detect_langs(sample)
    except LangDetectException:
        return ("id", "en")

    supported = [prediction for prediction in predictions
                 if prediction.lang in STOPWORDS_BY_LANGUAGE]
    if supported:
        best = max(supported, key=lambda prediction: prediction.prob)
        if best.prob >= 0.85:
            return (best.lang,)
    return ("id", "en")


def stopwords_for(language: str):
    try:
        return STOPWORDS_BY_LANGUAGE[language]
    except KeyError as error:
        raise ValueError(f"Bahasa tidak didukung: {language}") from error


def preprocess(text: str, language: Optional[str] = None):
    language = language or detect_language(text)
    stopwords = stopwords_for(language)
    tokens = []
    for tok in tokenize(text):
        if tok in stopwords:
            continue
        s = tok if tok.isdigit() else stem(tok, language)
        if s in stopwords or (len(s) < 2 and not s.isdigit()):
            continue
        tokens.append(s)
    return tokens

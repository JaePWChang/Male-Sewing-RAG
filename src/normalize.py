import re
import nltk
from nltk.stem import PorterStemmer

from .thesaurus import ABBREVIATIONS, SYNONYMS

nltk.download("punkt", quiet=True)
nltk.download("punkt_tab", quiet=True)

_stemmer = PorterStemmer()


def expand_abbreviations(text: str) -> str:
    for abbr, full in ABBREVIATIONS.items():
        pattern = re.compile(r"\b" + re.escape(abbr) + r"\b", re.IGNORECASE)
        text = pattern.sub(full, text)
    return text


def expand_synonyms(text: str) -> str:
    for canonical, aliases in SYNONYMS.items():
        for alias in aliases:
            pattern = re.compile(r"\b" + re.escape(alias) + r"\b", re.IGNORECASE)
            text = pattern.sub(canonical, text)
    return text


def tokenize(text: str) -> list:
    text = text.lower()
    text = expand_abbreviations(text)
    text = expand_synonyms(text)
    tokens = re.findall(r"\b\w+\b", text)
    tokens = [_stemmer.stem(t) for t in tokens if len(t) >= 3]
    return tokens


def normalize_text(text: str) -> str:
    return " ".join(tokenize(text))

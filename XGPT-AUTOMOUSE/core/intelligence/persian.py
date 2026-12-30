"""XGPT AUTOMOUSE · Persian language normalization.

Persian users type with Arabic keyboard layouts, missing ZWNJ, colloquial
forms and mixed Persian/English. Normalization unifies these for matching
WITHOUT changing the stored original request.
"""
from __future__ import annotations

import re
import unicodedata

# Arabic -> Persian character unification
_CHAR_MAP = {
    "ي": "ی",  # Arabic Yeh -> Persian Yeh
    "ك": "ک",  # Arabic Kaf -> Persian Kaf
    "ة": "ه",  # Arabic Teh Marbuta -> Heh
    "ؤ": "و",
    "ئ": "ی",
    "أ": "ا",
    "إ": "ا",
    "آ": "آ",
    "‌": "‌",  # ZWNJ kept
    "‍": "",   # ZWJ removed
    "ـ": "",   # tatweel removed
}

# Colloquial -> formal-ish equivalents used ONLY for intent matching.
_COLLOQUIAL = {
    "میخوام": "می‌خواهم",
    "می‌خوام": "می‌خواهم",
    "میخام": "می‌خواهم",
    "نمیخوام": "نمی‌خواهم",
    "چیکار": "چه کار",
    "چطوری": "چگونه",
    "چجوری": "چگونه",
    "چرا": "چرا",
    "کجاست": "کجاست",
    "ببین": "ببین",
    "یعنی": "یعنی",
    "خودتو": "خودت را",
    "درستش کن": "درست کن",
    "درست کن": "درست کن",
    "چیز": "چیز",
    "خیلی": "خیلی",
    "داره": "دارد",
    "نداره": "ندارد",
    "هست": "هست",
    "نیست": "نیست",
    "چیه": "چیست",
    "چیه؟": "چیست؟",
    "چی": "چه",
    "چون": "چون",
    "اگه": "اگر",
    "ولی": "ولی",
    "همین": "همین",
    "الان": "الان",
    "فوری": "فوری",
    "لطفا": "لطفا",
    "ممنون": "ممنون",
    "مرسی": "ممنون",
    "سلام": "سلام",
    "درود": "سلام",
    "خوش اومدی": "سلام",
}


def normalize(text: str) -> str:
    """Normalize Persian text for matching. Original is always preserved."""
    if not text:
        return ""
    t = unicodedata.normalize("NFC", text)
    t = "".join(_CHAR_MAP.get(ch, ch) for ch in t)
    # Strip Arabic diacritics (harakat)
    t = re.sub(r"[\u064B-\u0652\u0670]", "", t)
    # Unify whitespace (including NBSP, tabs)
    t = re.sub(r"\s+", " ", t).strip()
    # Unify digits: Persian/Arabic digits -> Latin for numeric matching
    t = _digits(t)
    return t


def _digits(t: str) -> str:
    fa = "۰۱۲۳۴۵۶۷۸۹"
    ar = "٠١٢٣٤٥٦٧٨٩"
    out = []
    for ch in t:
        if ch in fa:
            out.append(str(fa.index(ch)))
        elif ch in ar:
            out.append(str(ar.index(ch)))
        else:
            out.append(ch)
    return "".join(out)


def expand_colloquial(text: str) -> str:
    """Return a matching-oriented variant with colloquial forms expanded."""
    t = normalize(text)
    for k, v in _COLLOQUIAL.items():
        if k != v:
            t = t.replace(k, v)
    return t


def contains(text: str, *phrases: str) -> bool:
    t = normalize(text)
    return any(normalize(p) in t for p in phrases)


def is_persian(text: str) -> bool:
    """Heuristic: does the text contain Persian/Arabic script?"""
    if not text:
        return False
    fa = sum(1 for ch in text if "\u0600" <= ch <= "\u06FF")
    latin = sum(1 for ch in text if ch.isascii() and ch.isalpha())
    return fa >= 2 and fa >= latin

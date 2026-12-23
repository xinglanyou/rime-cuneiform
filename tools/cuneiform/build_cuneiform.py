#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build cuneiform.dict.yaml for the RIME cuneiform schema.

Data sources
------------
* Unicode Character Database (UnicodeData.txt) - character names and code points.
* Enmerkar (https://github.com/eggrobin/Enmerkar) - sign_list.csv and the
  Akkadian syllabary pages generated from CDLI/Oracc transliterations.
* ORACC Sign List (OSL) / ePSD2 conventions - ASCII transliteration aliases,
  sign names and compound-sign notation.
* Hittite signs (https://cuneiform.hittites.org/data/signs.json) and words,
  derived from TLHdig (Zenodo record 20328284, CC BY 4.0).
* ORACC ePSD2 (full lexicon: headwords, forms, transliterations, CC BY-SA 3.0).
* A small curated Elamite layer (Elamite values and Elamite numeric signs).

eBL (https://www.ebl.lmu.de) is *not* used by default: the eBL dictionary
states that its contents may not be reproduced without the publisher's
permission.  Pass --with-ebl to build a private dictionary with the eBL
Akkadian layer; do not redistribute the result.

The generated dictionary is intentionally data-driven: run this script again
after updating the sources instead of editing cuneiform.dict.yaml by hand.

Usage
-----
    py tools/cuneiform/build_cuneiform.py
    py tools/cuneiform/build_cuneiform.py --cache D:\\rime-sources
    py tools/cuneiform/build_cuneiform.py --with-ebl   # private use only

The cache directory may contain UnicodeData.txt, Enmerkar/, hittite_signs.json,
hittite_words.json, epsd2.zip, ebl_words_details.json and
ebl_signs_details.json.  Missing files are downloaded/cloned automatically.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import csv
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unicodedata
import urllib.parse
import urllib.request
import zipfile
from collections import defaultdict
from pathlib import Path

XGET = "https://xget.maremagnum.dpdns.org/gh"
ENMERKAR_URL = f"{XGET}/eggrobin/Enmerkar"
UNICODE_DATA_URL = "https://www.unicode.org/Public/UCD/latest/ucd/UnicodeData.txt"
HITTITE_URL = "https://cuneiform.hittites.org/data/signs.json"
HITTITE_WORDS_URL = "https://cuneiform.hittites.org/data/words.json"
EPSD2_URL = "https://oracc.museum.upenn.edu/json/epsd2.zip"
EBL_WORDS_ALL_URL = "https://www.ebl.lmu.de/api/words/all"
EBL_WORDS_URL = "https://www.ebl.lmu.de/api/words?lemmas="
EBL_SIGNS_ALL_URL = "https://www.ebl.lmu.de/api/signs/all"
EBL_SIGN_URL = "https://www.ebl.lmu.de/api/signs/"
EBL_BATCH = 40
ARIO_URL = "https://oracc.museum.upenn.edu/json/ario.zip"

# Elamite logograms are named after the Elamite reading (EŠŠANA = "king");
# the sign list stores them under the Sumerian name (LUGAL), so map them.
ELAMITE_LOGOGAMS = {
    "EŠŠANA": "LUGAL",
    "ESSANA": "LUGAL",
    "ESHANA": "LUGAL",
}

CUNEIFORM_START = 0x12000
CUNEIFORM_END = 0x1254F

SUBSCRIPT = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")
ASCII_DIGITS = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")

# Tokens that occur in Enmerkar's source comments but are not readings.
STOPWORDS = {
    "MesZL", "MeZL", "MeLZ", "MesLZ", "Labat", "ABZ", "ePSD", "Akkadian",
    "Dictionary", "Deimel", "Borger", "Oracc", "CDLI", "MSL", "Sumerian",
    "sign", "signs", "list", "index", "missing", "perhaps", "erroneously",
    "differently", "vague", "also", "see", "old", "form", "read", "in",
    "to", "be", "erased", "and", "or", "of", "the", "no", "nos", "var",
    "variant", "both", "syllabary", "over", "co", "copied", "same",
}

READING_RE = re.compile(
    r"^[A-Za-zŠŚṢṬḪŊĀĒĪŪšṣṭḫśŋĝáàâäÁÀÂÄéèêëÉÈÊËíìîïÍÌÎÏóòôöÓÒÔÖúùûüÚÙÛÜʾ'’]+[0-9]*[xX]?$"
)
TOKEN_RE = re.compile(r"\s*([^\s,;()]+)")

# ASCII aliases required by the OSL/Assyriological convention.
ASCII_MAP = {
    "š": "sz", "Š": "SZ", "ṣ": "s,", "Ṣ": "S,", "ṭ": "t,", "Ṭ": "T,",
    "ḫ": "h", "Ḫ": "H", "ŋ": "j", "Ŋ": "J", "ś": "ss", "Ś": "SS",
    "ʾ": "'", "×": "*", "ĝ": "j", "Ĝ": "J",
    "ā": "a", "Ā": "A", "ē": "e", "Ē": "E", "ī": "i", "Ī": "I",
    "ū": "u", "Ū": "U",
    "₀": "0", "₁": "1", "₂": "2", "₃": "3", "₄": "4",
    "₅": "5", "₆": "6", "₇": "7", "₈": "8", "₉": "9",
}

EXPLICIT_ASCII = {
    "á": "a2", "Á": "A2", "à": "a3", "À": "A3",
    "â": "a4", "Â": "A4", "ä": "a5", "Ä": "A5",
    "é": "e2", "É": "E2", "è": "e3", "È": "E3",
    "ê": "e4", "Ê": "E4", "ë": "e5", "Ë": "E5",
    "í": "i2", "Í": "I2", "ì": "i3", "Ì": "I3",
    "î": "i4", "Î": "I4", "ï": "i5", "Ï": "I5",
    "ó": "o2", "Ó": "O2", "ò": "o3", "Ò": "O3",
    "ô": "o4", "Ô": "O4", "ö": "o5", "Ö": "O5",
    "ú": "u2", "Ú": "U2", "ù": "u3", "Ù": "U3",
    "û": "u4", "Û": "U4", "ü": "u5", "Ü": "U5",
}
ASCII_MAP.update(EXPLICIT_ASCII)

ALT_ASCII = {
    "š": ("sh", "c"), "Š": ("SH", "C"),
    "ṣ": ("s,", "f"), "Ṣ": ("S,", "F"),
    "ṭ": ("t,", "v"), "Ṭ": ("T,", "V"),
    "ḫ": ("h", "kh"), "Ḫ": ("H", "KH"),
    "ŋ": ("j", "ng"), "Ŋ": ("J", "NG"),
    "ś": ("ss", "sh"), "Ś": ("SS", "SH"),
    "×": ("*", "x"), "ĝ": ("j", "ŋ", "g"), "Ĝ": ("J", "Ŋ", "G"),
}

# Hand-curated readings that are important in Assyriology but are sparse or
# absent in the machine-readable sign lists (notably ŋ and emphatic ṭ).
CURATED_READINGS = [
    ("ŋa", "𒂷", 900),
    ("ŋe", "𒃶", 820),
    ("ŋi", "𒄄", 820),
    ("ṭa", "𒋫", 860),
    ("ṭi", "𒋾", 860),
    ("ṭu", "𒌅", 860),
]

# Elamite layer.  The syllabary is shared with Sumero-Akkadian; these entries
# add the most characteristic Elamite values/logograms and the Elamite
# numeric signs defined by Unicode.
ELAMITE = [
    ("elam", "𒉏", 1200),
    ("elamti", "𒉏𒆠", 1150),
    ("sunki", "𒈗", 1200),
    ("nap", "𒀭", 1220),
    ("naphu", "𒀭", 1200),
    ("puhu", "𒌉", 1100),
    ("kura", "𒆳", 900),
    ("hal", "𒄩", 820),
    ("elam40", "𒑧", 900),
    ("elam50", "𒑨", 900),
    ("elam1/3", "𒑥", 850),
    ("elam2/3", "𒑦", 850),
    ("40elam", "𒑧", 800),
    ("50elam", "𒑨", 800),
]

DETERMINATIVES = [
    ("{d}", "𒀭", 950),
    ("{dingir}", "𒀭", 900),
    ("{diĝir}", "𒀭", 880),
    ("{ki}", "𒆠", 950),
    ("{m}", "𒁹", 950),
    ("{f}", "𒊩", 950),
    ("{giš}", "𒄑", 920),
    ("{mušen}", "𒄷", 920),
    ("{kur}", "𒆳", 900),
    ("{uru}", "𒌷", 900),
    ("{lu2}", "𒇽", 900),
    ("{lú}", "𒇽", 880),
    ("d", "𒀭", 900),
]

# Direct number signs.  Arbitrary numbers are handled by Lua (#123).
NUMBERS = [
    ("n1", "𒁹", 950), ("dish", "𒁹", 900), ("diš", "𒁹", 900),
    ("n2", "𒐀", 950), ("2ash", "𒐀", 900), ("twoash", "𒐀", 880),
    ("n3", "𒐁", 950), ("3ash", "𒐁", 900), ("threeash", "𒐁", 880),
    ("n4", "𒐂", 950), ("4ash", "𒐂", 900), ("fourash", "𒐂", 880),
    ("n5", "𒐃", 950), ("5ash", "𒐃", 900), ("fiveash", "𒐃", 880),
    ("n6", "𒐄", 950), ("6ash", "𒐄", 900), ("sixash", "𒐄", 880),
    ("n7", "𒐅", 950), ("7ash", "𒐅", 900), ("sevenash", "𒐅", 880),
    ("n8", "𒐆", 950), ("8ash", "𒐆", 900), ("eightash", "𒐆", 880),
    ("n9", "𒐇", 950), ("9ash", "𒐇", 900), ("nineash", "𒐇", 880),
    ("n10", "𒌋", 950), ("10u", "𒌋", 900),
    ("n20", "𒌋𒌋", 900), ("20u", "𒌋𒌋", 880),
    ("n30", "𒌋𒌋𒌋", 900), ("30u", "𒌋𒌋𒌋", 880),
    ("n40", "𒐏", 920), ("40u", "𒐏", 880),
    ("n50", "𒐐", 920), ("50u", "𒐐", 880),
    ("n60", "𒐕", 950), ("gesh2", "𒐕", 920), ("geš2", "𒐕", 920),
    ("n600", "𒐞", 900), ("geshu", "𒐞", 880), ("gešu", "𒐞", 880),
    ("n3600", "𒊹", 920), ("shar2", "𒊹", 900), ("šar2", "𒊹", 900),
    ("n216000", "𒐲", 900), ("sharu", "𒐲", 880), ("šaru", "𒐲", 880),
]

# Common lexical entries (ePSD2 / eBL headwords).  The cuneiform text uses the
# conventional Sumerian logogram for each Akkadian word.
LEXEMES = [
    # Sumerian (ePSD2)
    ("lugal", "𒈗", 1000),
    ("e2", "𒂍", 950),
    ("dumu", "𒌉", 950),
    ("sag", "𒊕", 900),
    ("kur", "𒆳", 900),
    ("udu", "𒇻", 900),
    ("gu4", "𒄞", 900),
    ("an", "𒀭", 950),
    ("ki", "𒆠", 950),
    ("utu", "𒌓", 900),
    ("a", "𒀀", 900),
    ("e2-gal", "𒂍𒃲", 900),
    ("an-ki", "𒀭𒆠", 850),
    # Akkadian (eBL / ePSD2)
    ("šarrum", "𒈗", 950),
    ("bītum", "𒂍", 900),
    ("ilum", "𒀭", 920),
    ("mārum", "𒌉", 880),
    ("šamû", "𒀭", 820),
    ("erṣetum", "𒆠", 820),
    ("mû", "𒀀", 850),
    ("awīlum", "𒇽", 850),
    ("ṭuppum", "𒁾", 850),
    ("bēlum", "𒂗", 850),
    ("qātum", "𒋗", 820),
    ("a-na", "𒀀𒈾", 820),
    # Hittite (TLHdig sign values)
    ("šum", "𒋳", 900),
]

PUNCTUATION = [
    ("/v", "𒑰", 900),
    ("worddivider", "𒑰", 850),
    ("oldassyrianworddivider", "𒑰", 800),
    ("n0", "𒑱", 850),
    ("verticalcolon", "𒑱", 850),
    ("zero", "𒑱", 800),
    ("diagonalcolon", "𒑲", 800),
    ("diagonaltricolon", "𒑳", 800),
    ("diagonalquadcolon", "𒑴", 800),
    # TIMES / compound-sign operator.  x and * are the ASCII spellings of ×;
    # they remain usable inside names such as axbad / a*bad.
    ("x", "×", 1300),
    ("*", "×", 1250),
    ("×", "×", 1200),
]


def is_cuneiform(ch: str) -> bool:
    return CUNEIFORM_START <= ord(ch) <= CUNEIFORM_END


def is_cuneiform_text(text: str) -> bool:
    """True only for a non-empty string made purely of cuneiform signs.

    Source tables occasionally describe symbols that have no cuneiform code
    point (Enmerkar's "N"/"X" pages, eBL signs mapped to Linear B or private
    use area code points).  Such glyphs must never end up in the dictionary.
    """
    return bool(text) and all(is_cuneiform(ch) for ch in text)


ALLOWED_CODE_CHARS = set(
    "'*+,-./0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz{|}#"
    "ÀÁÈÉÌÍÙÚÛ×àáèéìíùúûĀāĒēĝĪīŊŋŚśŠšʾḪḫṢṣṬṭ₀₁₂₃₄₅₆₇₈₉"
)

# ORACC/eBL sign names use acute/grave as homophone indices (É = E2, Ù = U3).
SIGN_ACCENTS = {
    "Á": "A2", "É": "E2", "Í": "I2", "Ó": "O2", "Ú": "U2",
    "À": "A3", "È": "E3", "Ì": "I3", "Ò": "O3", "Ù": "U3",
}

# Determinative names used in ePSD2/eBL transliterations.
DET_GLYPHS = {
    "d": "𒀭", "diĝir": "𒀭", "dingir": "𒀭",
    "ki": "𒆠", "m": "𒁹", "f": "𒊩", "mi": "𒊩",
    "giš": "𒄑", "ĝeš": "𒄑", "mušen": "𒄷", "ḫur": "𒄷",
    "kur": "𒆳", "uru": "𒌷", "lu₂": "𒇽", "lú": "𒇽",
    "diš": "𒁹", "dis": "𒁹",
}


def normalize_digits(text: str) -> str:
    return text.translate(SUBSCRIPT)


def normalize_apostrophe(text: str) -> str:
    return text.replace("’", "ʾ").replace("‘", "ʾ")


def is_reading(token: str) -> bool:
    token = normalize_apostrophe(token.strip())
    if not token or token in STOPWORDS:
        return False
    if len(token) > 18:
        return False
    if re.fullmatch(r"[0-9.]+", token):
        return False
    return bool(READING_RE.fullmatch(token))


def outer_parenthetical(text: str) -> str:
    start = text.find("(")
    if start < 0:
        return ""
    depth = 0
    for i in range(start, len(text)):
        ch = text[i]
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return text[start + 1:i]
    return text[start + 1:]


def split_top_level(text: str) -> list[str]:
    parts: list[str] = []
    depth = 0
    current: list[str] = []
    for ch in text:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(0, depth - 1)
        if ch == "," and depth == 0:
            parts.append("".join(current))
            current = []
        else:
            current.append(ch)
    parts.append("".join(current))
    return parts


def first_token(text: str) -> str:
    m = TOKEN_RE.match(text)
    return m.group(1).strip() if m else ""


def ascii_aliases(code: str) -> set[str]:
    """Return ASCII/OSL spellings for a transliteration code."""
    out = {code}
    mapped = code
    for src, dst in ASCII_MAP.items():
        mapped = mapped.replace(src, dst)
    out.add(mapped)
    for src, alts in ALT_ASCII.items():
        for alt in alts:
            out.add(code.replace(src, alt))
    # Lower/upper case variants are useful for both syllabic and logographic
    # readings (LUGAL / lugal).
    out |= {v.lower() for v in list(out)}
    out |= {v.upper() for v in list(out)}
    # Accent spellings used in editions that replace index 2/3 by acute/grave.
    for src, dst in EXPLICIT_ASCII.items():
        out.add(code.replace(dst, src))
    # a2 / a3 are also written with acute and grave accents in editions.
    accent_map = {
        "a₂": "á", "a₃": "à", "e₂": "é", "e₃": "è",
        "i₂": "í", "i₃": "ì", "u₂": "ú", "u₃": "ù",
        "A₂": "Á", "A₃": "À", "E₂": "É", "E₃": "È",
        "I₂": "Í", "I₃": "Ì", "U₂": "Ú", "U₃": "Ù",
    }
    for indexed, accented in accent_map.items():
        if code.endswith(indexed):
            out.add(code[:-len(indexed)] + accented)
    return {v for v in out if v and not any(c in v for c in " \t\r\n()[]{}")}


def name_codes(name: str) -> set[str]:
    """Turn a Unicode character name into input codes."""
    tail = name
    for prefix in (
        "CUNEIFORM SIGN ",
        "CUNEIFORM NUMERIC SIGN ",
        "CUNEIFORM PUNCTUATION SIGN ",
    ):
        if name.startswith(prefix):
            tail = name[len(prefix):]
            break

    # Drop editorial parentheses/uncertainty marks from compound names.
    tail = re.sub(r"\([^)]*\)", "", tail)
    tail = tail.replace("?", "").replace(";", "")

    variants: set[str] = set()
    for times in ("×", "*", "x"):
        text = re.sub(r"\bTIMES\b", times, tail)
        text = re.sub(r"\bPLUS\b", "+", text)
        text = re.sub(r"\bOVER\b", "over", text)
        text = re.sub(r"\bTENU\b", "tenu", text)
        text = re.sub(r"\bGUNU\b", "gunu", text)
        text = re.sub(r"\bSHESHIG\b", "sheshig", text)
        text = re.sub(r"\bCROSSING\b", "crossing", text)
        text = re.sub(r"\bOPPOSING\b", "opposing", text)
        text = re.sub(r"\bSQUARED\b", "squared", text)
        text = text.replace("ROTATED 90 CLOCKWISE", "rotated90")
        text = text.replace("ROTATED 90 COUNTERCLOCKWISE", "rotated90ccw")
        for sep in ("", "."):
            compact = sep.join(text.split())
            if compact:
                variants.add(compact)
                variants.add(compact.lower())
        # ORACC-style pipe notation for compounds.
        if any(t in tail for t in ("TIMES", "PLUS")):
            variants.add("|" + text.replace(" ", "") + "|")

    return {v for v in variants if v and not any(c in v for c in " \t\r\n")}


def add_entry(table: dict[str, dict[str, int]], text: str, code: str, weight: int) -> None:
    if not text or not code:
        return
    if any(c in text for c in "\t\r\n"):
        return
    if any(c in code for c in "\t\r\n "):
        return
    if any(c in code for c in "();?_"):
        return
    if any(c not in ALLOWED_CODE_CHARS for c in code):
        return
    if len(code) > 80 or len(text) > 60:
        return
    old = table.setdefault(text, {}).get(code)
    if old is None or weight > old:
        table[text][code] = weight


def index_aliases(code: str) -> set[str]:
    """kán -> kan2, pé -> pe2, áš -> aš2 (index at syllable end)."""
    out: set[str] = set()
    for accented, plain in EXPLICIT_ASCII.items():
        if accented in code and len(plain) == 2 and plain[1].isdigit():
            out.add(code.replace(accented, plain[0]) + plain[1])
    return out


def index_base(code: str) -> tuple[str, int] | None:
    """Split a homophone index off a syllabic reading (lu2 -> ('lu', 2)).

    Only lowercase syllabic codes are considered: symbol names such as E2
    are handled by the Unicode-name layer and must not become base codes.
    """
    if not code or not code.islower():
        return None
    m = re.fullmatch(r"(.+?)([2-9])", code)
    if not m:
        return None
    base, index = m.group(1), int(m.group(2))
    if not base or base[-1].isdigit():
        return None
    if not any(ch in "aeiou" for ch in base):
        return None
    return base, index


def add_index_base(table, text: str, code: str, weight: int) -> None:
    """Also offer an indexed reading under its base code.

    Typing ``lu`` then lists ``lu`` (weight 1000), ``lu2`` (slightly lower)
    and ``lu3`` in order, instead of requiring the user to type the digit.
    Only single-glyph signs are expanded to keep the base code readable.
    """
    if len(text) != 1 or not is_cuneiform(text):
        return
    info = index_base(code)
    if not info or weight < 560:
        return
    base, index = info
    base_weight = max(520, weight - 7 * (index - 1))
    for alias in ascii_aliases(base):
        add_entry(table, text, alias, base_weight)


def add_reading(table, text, reading, weight, aliases=True) -> None:
    reading = normalize_apostrophe(reading.strip())
    if not is_reading(reading):
        return
    reading = normalize_digits(reading)
    if not aliases:
        add_entry(table, text, reading, weight)
        add_index_base(table, text, reading, weight)
        return
    seen = ascii_aliases(reading)
    for alias in index_aliases(reading):
        seen |= ascii_aliases(alias)
    for code in seen:
        add_entry(table, text, code, weight)
        add_index_base(table, text, code, weight)


# ---------------------------------------------------------------------------
# Full lexical import: ePSD2, eBL and TLHdig
# ---------------------------------------------------------------------------


def strip_sign_name(name: str) -> str:
    """Reduce a sign name to a comparable key (SH/Š, E2/É, ×/TIMES)."""
    name = normalize_apostrophe(name).upper()
    name = name.replace("Š", "SH").replace("Ś", "SH")
    name = name.replace("Ṣ", "S").replace("Ṭ", "T")
    name = name.replace("Ḫ", "H").replace("Ŋ", "N").replace("Ĝ", "G")
    name = normalize_digits(name)
    name = "".join(
        c for c in unicodedata.normalize("NFD", name)
        if unicodedata.category(c) != "Mn"
    )
    name = name.replace("×", "TIMES").replace("+", "PLUS")
    name = re.sub(r"[|.,()\[\]?_;\s\-'ʾ]", "", name)
    return name


def sign_name_variants(name: str) -> list[str]:
    raw = normalize_apostrophe(name).upper()
    variants: list[str] = []
    if any(c in raw for c in SIGN_ACCENTS):
        converted = "".join(SIGN_ACCENTS.get(c, c) for c in raw)
        variants.append(strip_sign_name(converted))
    variants.append(strip_sign_name(raw))
    return list(dict.fromkeys(v for v in variants if v))


def glyph_from_codepoints(values) -> str:
    glyphs = []
    for item in values or []:
        try:
            glyphs.append(chr(int(item)))
        except (TypeError, ValueError):
            if isinstance(item, str) and item:
                glyphs.append(item)
    glyph = "".join(glyphs)
    # eBL maps a few signs to Linear B / private use code points; they cannot
    # be typed with this schema, so the whole record is discarded.
    return glyph if is_cuneiform_text(glyph) else ""


def build_sign_name_map(chars, repo: Path, ebl_signs) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for cp, name in chars.items():
        if not name.startswith("CUNEIFORM SIGN "):
            continue
        for key in sign_name_variants(name[len("CUNEIFORM SIGN "):]):
            mapping.setdefault(key, chr(cp))

    csv_path = repo / "sign_list.csv"
    if csv_path.exists():
        with open(csv_path, encoding="utf-8") as f:
            for row in csv.reader(f):
                if len(row) < 3:
                    continue
                glyph = row[0].strip()
                if not glyph or "\n" in glyph or not is_cuneiform_text(glyph):
                    continue
                name = row[2].split("\n")[0].strip()
                for key in sign_name_variants(name):
                    mapping.setdefault(key, glyph)

    for sign in ebl_signs:
        name = sign.get("__name", "")
        glyph = glyph_from_codepoints(sign.get("unicode"))
        if name and glyph:
            for key in sign_name_variants(name):
                mapping.setdefault(key, glyph)
    return mapping


def build_value_map(html_values, hittite_path: Path, ebl_signs,
                    sign_names: dict[str, str] | None = None) -> dict[str, str]:
    values: dict[str, str] = {}
    scores: dict[str, int] = {}

    def put(value: str, glyph: str, score: int) -> None:
        value = normalize_apostrophe(value)
        if not value or not is_cuneiform_text(glyph):
            return
        # "x" and "n" are placeholder markers in the sign lists (|BAD.X|),
        # not readings; registering them would type a literal letter.
        if value.strip().lower() in {"x", "n"}:
            return
        if score > scores.get(value, -1):
            scores[value] = score
            values[value] = glyph
        # Editions write index 2/3 as an acute/grave accent (pé = pe₂).
        # Register the ASCII-index spelling as well so pe2/kán resolve.
        for alias in index_aliases(value):
            if alias != value and score - 5 > scores.get(alias, -1):
                scores[alias] = score - 5
                values[alias] = glyph

    for glyph, readings in html_values.items():
        for rank, reading in enumerate(readings):
            put(reading, glyph, max(350, 1000 - rank * 30))

    if hittite_path.exists():
        data = json.loads(hittite_path.read_text(encoding="utf-8"))
        for sign in data:
            glyph = normalize_apostrophe(sign.get("glyph", "").strip())
            if not glyph:
                continue
            for item in sign.get("values", []):
                value = normalize_apostrophe(str(item.get("v", "")).strip())
                ratio = float(item.get("r", 0) or 0)
                put(value, glyph, 350 + int(max(0.0, min(1.0, ratio)) * 600))

    for sign in ebl_signs:
        glyph = glyph_from_codepoints(sign.get("unicode"))
        if not glyph:
            continue
        for item in sign.get("values") or []:
            value = normalize_apostrophe(str(item.get("value", "")).strip())
            if not value:
                continue
            sub_index = item.get("subIndex")
            if str(sub_index).isdigit() and int(sub_index) > 1:
                value += normalize_digits(str(sub_index))
            put(value, glyph, 500)

    # Sign names also work as readings for index-bearing signs (LU2, PE2),
    # which the syllabary pages do not always list with digits.
    if sign_names:
        for name, glyph in sign_names.items():
            put(name, glyph, 320)

    ordered = sorted(values.items(), key=lambda item: -scores[item[0]])
    return dict(ordered)


def normalize_value(value: str) -> str:
    value = normalize_apostrophe(value).lower()
    # Keep homophone indices: lu₂ and lu2 must both normalize to "lu2".
    value = value.translate(ASCII_DIGITS)
    value = value.replace("š", "s").replace("ṣ", "s").replace("ṭ", "t")
    value = value.replace("ḫ", "h").replace("ŋ", "n").replace("ś", "s")
    value = value.replace("ĝ", "g")
    value = "".join(
        c for c in unicodedata.normalize("NFD", value)
        if unicodedata.category(c) != "Mn"
    )
    return re.sub(r"[^a-z0-9]", "", value)


def build_normalized_values(values: dict[str, str]) -> dict[str, str]:
    index: dict[str, str] = {}
    for value, glyph in values.items():
        key = normalize_value(value)
        if key:
            index.setdefault(key, glyph)
    return index


def syllabify_value(text: str, normalized: dict[str, str]) -> list[str] | None:
    """Split an Akkadian word from right to left (closed syllables first)."""
    text = normalize_value(text)
    if not text:
        return None
    glyphs: list[str] = []
    end = len(text)
    while end > 0:
        for size in range(min(5, end), 0, -1):
            chunk = text[end - size:end]
            if chunk in normalized:
                glyphs.insert(0, normalized[chunk])
                end -= size
                break
        else:
            return None
    return glyphs


def ascii_to_unicode(text: str) -> str:
    """Map OSL ASCII digraphs back to Unicode transliteration letters."""
    text = text.replace("s,", "ṣ").replace("t,", "ṭ")
    text = text.replace("sz", "š").replace("ss", "ś")
    return text


def render_part(
    part: str,
    values: dict[str, str],
    normalized: dict[str, str],
    sign_names: dict[str, str],
) -> str | None:
    part = part.strip(" .")
    if not part:
        return None
    # In sign names the multiplication marker is spelled X (A.X.X = A×X×X).
    if part in {"X", "x", "*", "×"}:
        return "×"
    if part in values:
        return values[part]
    # Readings take precedence over sign-name identity (pe2 is PI, not PE2).
    key = normalize_value(part)
    if key in normalized:
        return normalized[key]
    # ASCII/OSL spellings: szum -> šum, s,a -> ṣa, t,a -> ṭa.
    ascii_key = normalize_value(ascii_to_unicode(part))
    if ascii_key in normalized:
        return normalized[ascii_key]
    # Sign names are keyed with subscript digits (LU₂); accept LU2 as well.
    for name in (part, part.translate(SUBSCRIPT), part.upper(),
                 part.translate(SUBSCRIPT).upper()):
        if name in sign_names:
            return sign_names[name]
    for variant in sign_name_variants(part):
        if variant in sign_names:
            return sign_names[variant]
    syllables = syllabify_value(part, normalized)
    if syllables:
        return "".join(syllables)
    # Last resort: ignore an index digit the syllabary does not know.
    stripped = re.sub(r"[0-9₀-₉]", "", part)
    if stripped and stripped != part:
        syllables = syllabify_value(stripped, normalized)
        if syllables:
            return "".join(syllables)
    return None


def render_segment(
    segment: str,
    values: dict[str, str],
    normalized: dict[str, str],
    sign_names: dict[str, str],
) -> list[str] | None:
    segment = segment.split("\\")[0].split("/")[0]
    segment = re.sub(r"\([^)]*\)", "", segment).strip()
    if not segment:
        return []
    glyphs: list[str] = []
    for part in (p for p in re.split(r"[-+]", segment) if p):
        glyph = render_part(part, values, normalized, sign_names)
        if not glyph:
            return None
        glyphs.append(glyph)
    return glyphs


def render_translit(
    text: str,
    values: dict[str, str],
    normalized: dict[str, str],
    sign_names: dict[str, str],
) -> str | None:
    """Render an ORACC/ePSD2/eBL transliteration or logogram as cuneiform."""
    text = normalize_apostrophe(text).strip()
    if not text:
        return None
    glyphs: list[str] = []
    pos = 0
    for m in re.finditer(r"\{([^}]*)\}", text):
        rendered = render_segment(text[pos:m.start()], values, normalized, sign_names)
        if rendered is None:
            return None
        glyphs.extend(rendered)
        det = re.sub(r"[^A-Za-zÀ-ž₂₃₄₅₆₇₈₉]", "", m.group(1)).lstrip("+")
        det_glyph = DET_GLYPHS.get(normalize_value(det))
        if det_glyph:
            glyphs.append(det_glyph)
        pos = m.end()
    rendered = render_segment(text[pos:], values, normalized, sign_names)
    if rendered is None:
        return None
    glyphs.extend(rendered)
    return "".join(glyphs) or None


def render_logogram(
    token: str,
    values: dict[str, str],
    normalized: dict[str, str],
    sign_names: dict[str, str],
) -> str | None:
    token = token.split("/")[0]
    token = re.sub(r"\([^)]*\)", "", token)
    token = token.replace(".", "-").strip()
    if not token or token.upper() in {"X", "X-X"}:
        return None
    return render_translit(token, values, normalized, sign_names)


def minimal_codes(code: str) -> set[str]:
    """A small, deterministic alias set for dictionary-size-sensitive data."""
    code = normalize_apostrophe(code).strip().strip("-")
    if not code:
        return set()
    out = {code}
    mapped = code
    for src, dst in ASCII_MAP.items():
        mapped = mapped.replace(src, dst)
    out.add(mapped)
    out.add(code.replace("-", ""))
    out.add(mapped.replace("-", ""))
    return {
        c for c in out
        if c
        and len(c) <= 80
        and not any(ch not in ALLOWED_CODE_CHARS for ch in c)
        and not any(ch in c for ch in "();?_")
    }


def add_lexeme(table, text: str, code: str, weight: int, full: bool = False) -> None:
    # Rime codes cannot contain spaces; multiword headwords use hyphens.
    code = normalize_apostrophe(code).strip().replace(" ", "-")
    code = re.sub(r"-{2,}", "-", code)
    codes = ascii_aliases(code) if full else minimal_codes(code)
    for alias in list(codes):
        codes |= index_aliases(alias)
    for alias in codes:
        add_entry(table, text, alias, weight)


def iter_json_entries(path: Path, key: str = "entries"):
    """Stream objects from a very large JSON array without loading the file."""
    decoder = json.JSONDecoder()
    chunk_size = 1 << 20
    with open(path, encoding="utf-8") as f:
        buffer = f.read(chunk_size)
        marker = '"' + key + '"'
        index = buffer.find(marker)
        while index < 0:
            more = f.read(chunk_size)
            if not more:
                return
            buffer += more
            index = buffer.find(marker)
        buffer = buffer[index + len(marker):]
        pos = 0
        while pos < len(buffer) and buffer[pos] in " \t\r\n:[":
            pos += 1
        buffer = buffer[pos:]
        while True:
            buffer = buffer.lstrip()
            if not buffer:
                more = f.read(chunk_size)
                if not more:
                    return
                buffer = more
                continue
            if buffer[0] == "]":
                return
            if buffer[0] == ",":
                buffer = buffer[1:]
                continue
            try:
                obj, end = decoder.raw_decode(buffer)
            except json.JSONDecodeError:
                more = f.read(chunk_size)
                if not more:
                    return
                buffer += more
                continue
            yield obj
            buffer = buffer[end:]


def parse_epsd2(table, path: Path, values, normalized, sign_names) -> None:
    if not path.exists():
        return
    imported = 0
    rendered_forms = 0
    for entry in iter_json_entries(path):
        headword = normalize_apostrophe(str(entry.get("headword", ""))).strip()
        base = re.sub(r"\s*\[.*$", "", headword)
        base = re.sub(r"\s*\(.*$", "", base).strip()
        forms = []
        for form in entry.get("forms") or []:
            n = normalize_apostrophe(str(form.get("n", ""))).strip()
            if not n:
                continue
            text = render_translit(n, values, normalized, sign_names)
            if not text:
                continue
            try:
                frequency = float(form.get("ipct") or 0)
            except (TypeError, ValueError):
                frequency = 0
            weight = 600 + min(300, int(frequency * 3))
            forms.append((n, text, weight))
        if not forms:
            continue
        forms.sort(key=lambda item: -item[2])
        head_text = (
            render_translit(base, values, normalized, sign_names) if base else None
        )
        if head_text and base:
            add_lexeme(table, head_text, base, 900, full=True)
        for n, text, weight in forms:
            add_lexeme(table, text, n, weight)
            rendered_forms += 1
        imported += 1
        if imported % 2000 == 0:
            print(f"  ePSD2 entries {imported}, forms {rendered_forms}", flush=True)
    print(f"ePSD2: {imported} headwords, {rendered_forms} rendered forms")


def parse_hittite_words(table, path: Path, sign_path: Path) -> None:
    if not path.exists() or not sign_path.exists():
        return
    signs = json.loads(sign_path.read_text(encoding="utf-8"))
    glyphs = {
        int(sign["hzl"]): normalize_apostrophe(sign.get("glyph", "").strip())
        for sign in signs
        if sign.get("hzl") is not None and sign.get("glyph")
    }
    words = json.loads(path.read_text(encoding="utf-8"))
    imported = 0
    for word in words:
        hzl = word.get("h") or []
        parts = [glyphs.get(int(h)) for h in hzl]
        if not parts or not all(parts):
            continue
        text = "".join(parts)
        try:
            frequency = int(word.get("n") or 0)
        except (TypeError, ValueError):
            frequency = 0
        weight = 700 + min(250, frequency // 40)
        codes = set()
        for field in ("t", "l"):
            value = normalize_apostrophe(str(word.get(field, ""))).strip()
            if value:
                codes.add(value)
                codes.add(value.replace("-", ""))
                codes.add(value.rstrip("-"))
        for code in codes:
            add_lexeme(table, text, code, weight)
        imported += 1
    print(f"TLHdig: {imported} words")


def ensure_elamite_corpus(cache: Path) -> Path | None:
    """ARIo is the only ORACC project with Elamite text (CC0 JSON export)."""
    path = cache / "ario.zip"
    try:
        ensure_download(ARIO_URL, path)
    except Exception as error:
        print(f"ARIo corpus unavailable ({error}); skipping the Elamite layer")
        return None
    return path if path.exists() and path.stat().st_size > 100_000 else None


def iter_elamite_forms(node):
    if isinstance(node, dict):
        form = node.get("f")
        if isinstance(form, dict) and form.get("lang") == "elx":
            text = normalize_apostrophe(str(form.get("form", ""))).strip()
            if text:
                yield text
        for value in node.values():
            yield from iter_elamite_forms(value)
    elif isinstance(node, list):
        for value in node:
            yield from iter_elamite_forms(value)


def prepare_elamite_form(form: str) -> str:
    text = form.replace(".", "-")
    for elamite, sumerian in ELAMITE_LOGOGAMS.items():
        text = text.replace(elamite, sumerian)
    return text


def parse_elamite_corpus(table, path, values, normalized, sign_names) -> None:
    if not path or not path.exists():
        return
    counts: dict[str, int] = defaultdict(int)
    with zipfile.ZipFile(path) as archive:
        for name in archive.namelist():
            if "/corpusjson/" not in name or not name.endswith(".json"):
                continue
            try:
                data = json.loads(archive.read(name).decode("utf-8"))
            except Exception:
                continue
            for form in iter_elamite_forms(data):
                counts[form] += 1
    imported = 0
    for form, frequency in counts.items():
        text = render_translit(
            prepare_elamite_form(form), values, normalized, sign_names
        )
        if not text:
            continue
        code = re.sub(r"\{[^}]*\}", "", form).strip()
        if not code:
            continue
        add_lexeme(table, text, code, 620 + min(180, frequency * 20))
        imported += 1
    print(f"ARIo Elamite: {imported} of {len(counts)} forms")


def parse_ebl_words(table, path: Path, values, normalized, sign_names) -> None:
    if not path.exists():
        return
    words = json.loads(path.read_text(encoding="utf-8"))
    imported = 0
    imported_forms = 0
    for word in words:
        headword = normalize_apostrophe(str(word.get("_id", ""))).strip()
        base = re.sub(r"\s+[IVX]+$", "", headword).strip()
        text = None
        for logogram in word.get("logograms") or []:
            for token in logogram.get("logogram") or []:
                text = render_logogram(token, values, normalized, sign_names)
                if text:
                    break
            if text:
                break
        if not text and base:
            text = render_translit(base, values, normalized, sign_names)
        if not text:
            continue

        n_logograms = sum(
            len(logogram.get("logogram") or [])
            for logogram in word.get("logograms") or []
        )
        n_attested = sum(
            1
            for form in word.get("forms") or []
            if isinstance(form, dict) and form.get("attested")
        )
        weight = 750 + min(120, n_logograms * 15) + min(80, n_attested * 10)

        if base:
            add_lexeme(table, text, base, weight, full=True)
        if " " in base:
            # Multiword headwords: the phrase itself is the entry; do not
            # attach its inflected single-word forms to the shorter code.
            continue
        for form in word.get("forms") or []:
            if isinstance(form, str):
                lemma = normalize_apostrophe(form).strip()
                if lemma and lemma != base and " " not in lemma:
                    add_lexeme(table, text, lemma, weight - 20)
                    imported_forms += 1
                continue
            for lemma in form.get("lemma") or []:
                lemma = normalize_apostrophe(str(lemma)).strip()
                if lemma and lemma != base and " " not in lemma:
                    add_lexeme(table, text, lemma, weight - 20)
                    imported_forms += 1
        imported += 1
    print(f"eBL: {imported} headwords, {imported_forms} form codes")



def ensure_download(url: str, path: Path) -> None:
    if path.exists() and path.stat().st_size > 0:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    print(f"download {url}")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "rime-cuneiform/2.0"})
        with urllib.request.urlopen(req, timeout=180) as response:
            with open(path, "wb") as f:
                shutil.copyfileobj(response, f)
    except Exception as error:
        # Windows' schannel may reject the revocation check; curl.exe is
        # available in the Weasel distribution and retries cleanly.
        print(f"urllib failed ({error}); falling back to curl.exe")
        subprocess.run(
            ["curl.exe", "--ssl-no-revoke", "-fL", "--retry", "3",
             url, "-o", str(path)],
            check=True,
        )


def ensure_enmerkar(repo: Path) -> None:
    # Recent Enmerkar revisions ship the syllabary pages without sign_list.csv.
    if (repo / "syllabary" / "akk").is_dir() or (repo / "sign_list.csv").exists():
        return
    repo.parent.mkdir(parents=True, exist_ok=True)
    print(f"clone {ENMERKAR_URL}")
    subprocess.run(
        ["git", "clone", "--depth", "1", ENMERKAR_URL, str(repo)],
        check=True,
    )


def fetch_json(url: str, timeout: int = 120):
    for attempt in range(4):
        try:
            req = urllib.request.Request(
                url, headers={"User-Agent": "rime-cuneiform/2.0"}
            )
            with urllib.request.urlopen(req, timeout=timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except Exception as error:
            if attempt == 3:
                print(f"fetch failed: {url} ({error})", file=sys.stderr)
                return None
            time.sleep(2 + attempt * 3)
    return None


def ensure_epsd2(cache: Path) -> Path | None:
    extract_dir = cache / "epsd2"
    gloss = extract_dir / "epsd2" / "gloss-sux.json"
    if gloss.exists() and gloss.stat().st_size > 0:
        return gloss
    archive = cache / "epsd2.zip"
    ensure_download(EPSD2_URL, archive)
    print("extract ePSD2")
    with zipfile.ZipFile(archive) as z:
        for member in z.namelist():
            if member.endswith(("gloss-sux.json", "epsd2-sl.json")):
                z.extract(member, extract_dir)
    return gloss if gloss.exists() else None


def ensure_ebl_words(cache: Path) -> Path | None:
    details = cache / "ebl_words_details.json"
    if details.exists() and details.stat().st_size > 1_000_000:
        return details
    ids_path = cache / "ebl_words_all.json"
    ensure_download(EBL_WORDS_ALL_URL, ids_path)
    try:
        ids = json.loads(ids_path.read_text(encoding="utf-8"))
    except Exception:
        return None
    if not isinstance(ids, list) or not ids:
        return None

    def fetch_batch(batch):
        url = EBL_WORDS_URL + urllib.parse.quote(",".join(batch))
        data = fetch_json(url, timeout=120)
        return data if isinstance(data, list) else []

    batches = [ids[i:i + EBL_BATCH] for i in range(0, len(ids), EBL_BATCH)]
    print(f"eBL: {len(ids)} lemmas in {len(batches)} batches")
    records = []
    done = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        for chunk in pool.map(fetch_batch, batches):
            records.extend(chunk)
            done += 1
            if done % 40 == 0:
                print(f"  eBL batch {done}/{len(batches)}", flush=True)
    details.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
    print(f"eBL: {len(records)} word records")
    return details


def ensure_ebl_signs(cache: Path) -> list:
    details = cache / "ebl_signs_details.json"
    if details.exists() and details.stat().st_size > 100_000:
        try:
            return json.loads(details.read_text(encoding="utf-8"))
        except Exception:
            pass
    names_path = cache / "ebl_signs_all.json"
    ensure_download(EBL_SIGNS_ALL_URL, names_path)
    try:
        names = json.loads(names_path.read_text(encoding="utf-8"))
    except Exception:
        return []
    if not isinstance(names, list):
        return []
    print(f"eBL signs: {len(names)} names")

    def fetch_one(name):
        data = fetch_json(EBL_SIGN_URL + urllib.parse.quote(name, safe=""), timeout=90)
        if isinstance(data, dict):
            data["__name"] = name
            return data
        return None

    records = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
        for index, item in enumerate(pool.map(fetch_one, names), 1):
            if item:
                records.append(item)
            if index % 400 == 0:
                print(f"  eBL sign {index}/{len(names)}", flush=True)
    details.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
    print(f"eBL signs: {len(records)} records")
    return records



def parse_unicode_data(path: Path) -> dict[int, str]:
    chars: dict[int, str] = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            fields = line.split(";")
            if len(fields) < 2:
                continue
            cp = int(fields[0], 16)
            if CUNEIFORM_START <= cp <= CUNEIFORM_END:
                chars[cp] = fields[1]
    return chars


def parse_enmerkar_html(repo: Path) -> dict[str, list[str]]:
    values: dict[str, list[str]] = defaultdict(list)
    html_dir = repo / "syllabary" / "akk"
    if not html_dir.exists():
        return values
    h1_re = re.compile(r"<h1>[^<]*of\s+([^<]+)</h1>")
    val_re = re.compile(r'<th rowspan="2"><a href="homophones/[^"]+">([^<]+)</a></th>')
    for path in sorted(html_dir.glob("*.html")):
        text = path.read_text(encoding="utf-8", errors="ignore")
        m = h1_re.search(text)
        if not m:
            continue
        glyph = normalize_apostrophe(m.group(1).strip())
        if not is_cuneiform_text(glyph):
            continue
        for raw in val_re.findall(text):
            value = normalize_apostrophe(raw.strip())
            if value and value not in values[glyph] and is_reading(value):
                values[glyph].append(value)
    return values


def parse_enmerkar_csv(table, repo: Path) -> None:
    csv_path = repo / "sign_list.csv"
    if not csv_path.exists():
        return
    with open(csv_path, encoding="utf-8") as f:
        rows = list(csv.reader(f))

    for row in rows:
        if len(row) < 3:
            continue
        glyph = row[0].strip()
        if not glyph or "\n" in glyph:
            continue
        name = row[2].split("\n")[0].strip()
        if not name:
            continue

        single = len(glyph) == 1 and is_cuneiform(glyph)
        name_has_compound = any(x in name for x in (".", "×", " x ", "|"))

        if single and not name_has_compound:
            primary = name.split()[0]
            if is_reading(primary):
                add_reading(table, glyph, primary, 900)
            inner = outer_parenthetical(name)
            if inner:
                for rank, part in enumerate(split_top_level(inner)):
                    token = first_token(part)
                    if is_reading(token):
                        add_reading(table, glyph, token, max(300, 850 - rank * 8))
        else:
            # Compound sign or a sign whose CSV name is a compound name.
            clean_name = re.sub(r"\([^)]*\)", "", name).replace("?", "").strip()
            clean_name = re.sub(r";.*$", "", clean_name).strip()
            codes = name_codes("CUNEIFORM SIGN " + clean_name) | name_codes(clean_name)
            for code in codes:
                add_entry(table, glyph, code, 420)

        # Keep the plain sign name as an input code as well.
        if not name_has_compound and len(name.split()) == 1 and is_reading(name):
            add_reading(table, glyph, name, 900)


def parse_hittite(table, path: Path) -> None:
    if not path.exists():
        return
    data = json.loads(path.read_text(encoding="utf-8"))
    for sign in data:
        glyph = normalize_apostrophe(sign.get("glyph", "").strip())
        if not glyph:
            continue
        for item in sign.get("values", []):
            value = normalize_apostrophe(str(item.get("v", "")).strip())
            if not value:
                continue
            # Skip purely numeric or catalogue-like values such as "209B".
            if re.fullmatch(r"[0-9.]+", value) or re.fullmatch(r"[0-9]+[A-Za-z]", value):
                continue
            if len(value) > 24:
                continue
            ratio = float(item.get("r", 0) or 0)
            weight = 300 + int(max(0.0, min(1.0, ratio)) * 650)
            variants = {value}
            if "x" in value:
                variants.add(value.replace("x", "×"))
                variants.add(value.replace("x", "*"))
            for variant in variants:
                add_reading(table, glyph, variant, weight)


def add_unicode_names(table, chars: dict[int, str]) -> None:
    for cp, name in chars.items():
        text = chr(cp)
        if name.startswith("CUNEIFORM NUMERIC SIGN "):
            tail = name[len("CUNEIFORM NUMERIC SIGN "):]
            for code in name_codes(name):
                add_entry(table, text, code, 240)
            compact = tail.replace(" ", "").lower()
            add_entry(table, text, compact, 260)
            m = re.match(r"(ONE|TWO|THREE|FOUR|FIVE|SIX|SEVEN|EIGHT|NINE)\s+", tail)
            if m:
                add_entry(table, text, "n" + compact, 260)
            digits = {
                "ONE": "1", "TWO": "2", "THREE": "3", "FOUR": "4",
                "FIVE": "5", "SIX": "6", "SEVEN": "7", "EIGHT": "8",
                "NINE": "9",
            }
            m = re.match(r"(ONE|TWO|THREE|FOUR|FIVE|SIX|SEVEN|EIGHT|NINE)\s+ASH$", tail)
            if m:
                add_entry(table, text, digits[m.group(1)] + "ash", 300)
                add_entry(table, text, "n" + digits[m.group(1)] + "ash", 280)
            m = re.match(
                r"(ONE|TWO|THREE|FOUR|FIVE|SIX|SEVEN|EIGHT|NINE)\s+"
                r"(BAN2|ESHE3|BURU|GESH2|GESHU|SHAR2|SHARU|DISH|U)",
                tail,
            )
            if m:
                base = m.group(2).lower()
                add_entry(table, text, digits[m.group(1)] + base, 280)
                add_entry(table, text, "n" + digits[m.group(1)] + base, 260)
            if "ELAMITE" in tail:
                words = tail.lower().replace("elamite ", "").replace(" ", "")
                add_entry(table, text, "elam" + words, 320)
        elif name.startswith("CUNEIFORM PUNCTUATION SIGN "):
            for code in name_codes(name):
                add_entry(table, text, code, 300)
        else:
            # Compound names (A TIMES BAD) are entered with x or *; give them
            # a higher weight so they surface early during incremental input.
            weight = 700 if (" TIMES " in name or " PLUS " in name) else 220
            for code in name_codes(name):
                add_entry(table, text, code, weight)
            if len(text) == 1:
                add_entry(table, text, f"u{cp:05x}", 200)
                add_entry(table, text, f"U+{cp:05X}", 200)
                add_entry(table, text, f"uni{cp:05x}", 180)


def add_curated(table) -> None:
    for reading, text, weight in CURATED_READINGS:
        add_reading(table, text, reading, weight)
    for word, text, weight in LEXEMES:
        for code in ascii_aliases(word):
            add_entry(table, text, code, weight)
    for code, text, weight in ELAMITE:
        for variant in (code, code.lower(), code.upper()):
            add_entry(table, text, variant, weight)
    for code, text, weight in DETERMINATIVES:
        add_entry(table, text, code, weight)
    for code, text, weight in NUMBERS:
        add_entry(table, text, code, weight)
    for code, text, weight in PUNCTUATION:
        add_entry(table, text, code, weight)


def build(cache: Path, output: Path, with_ebl: bool = False) -> None:
    unicode_path = cache / "UnicodeData.txt"
    enmerkar_repo = cache / "Enmerkar"
    hittite_path = cache / "hittite_signs.json"
    hittite_words_path = cache / "hittite_words.json"

    ensure_download(UNICODE_DATA_URL, unicode_path)
    ensure_enmerkar(enmerkar_repo)
    ensure_download(HITTITE_URL, hittite_path)
    ensure_download(HITTITE_WORDS_URL, hittite_words_path)

    chars = parse_unicode_data(unicode_path)
    table: dict[str, dict[str, int]] = {}

    # Unicode names first (lowest priority).
    add_unicode_names(table, chars)

    # Enmerkar / OSL readings.
    html_values = parse_enmerkar_html(enmerkar_repo)
    for glyph, values in html_values.items():
        for rank, value in enumerate(values):
            add_reading(table, glyph, value, max(350, 1000 - rank * 30))

    parse_enmerkar_csv(table, enmerkar_repo)
    parse_hittite(table, hittite_path)

    # Lexical layers: ePSD2 (Sumerian) and TLHdig (Hittite).  The eBL layer
    # is opt-in only: its dictionary may not be redistributed.
    ebl_signs = ensure_ebl_signs(cache) if with_ebl else []
    sign_names = build_sign_name_map(chars, enmerkar_repo, ebl_signs)
    value_map = build_value_map(html_values, hittite_path, ebl_signs, sign_names)
    normalized_values = build_normalized_values(value_map)

    epsd2_path = ensure_epsd2(cache)
    if epsd2_path:
        parse_epsd2(table, epsd2_path, value_map, normalized_values, sign_names)
    parse_hittite_words(table, hittite_words_path, hittite_path)
    parse_elamite_corpus(
        table,
        ensure_elamite_corpus(cache),
        value_map,
        normalized_values,
        sign_names,
    )
    if with_ebl:
        ebl_words_path = ensure_ebl_words(cache)
        if ebl_words_path:
            parse_ebl_words(
                table, ebl_words_path, value_map, normalized_values, sign_names
            )

    add_curated(table)

    source_lines = [
        "# Sources: Unicode UCD, Enmerkar (MIT), ORACC ePSD2/OSL (CC BY-SA),",
        "#          ORACC ARIo Elamite corpus (CC0 export; CC BY-SA 3.0 editions),",
        "#          TLHdig / cuneiform.hittites.org (CC BY 4.0), curated Elamite.",
    ]
    if with_ebl:
        source_lines.append(
            "#          eBL (https://www.ebl.lmu.de) - private build, do not redistribute."
        )
    lines = [
        "# Rime dictionary: Cuneiform",
        "# encoding: utf-8",
        "#",
        "# Generated by tools/cuneiform/build_cuneiform.py.  Do not edit by hand.",
        *source_lines,
        "# License: CC BY-SA 4.0 (see README.md and LICENSE).",
        "#",
        "# Columns: text<TAB>code<TAB>weight",
        "---",
        "name: cuneiform",
        'version: "2.0"',
        "sort: by_weight",
        "use_preset_vocabulary: false",
        "...",
        "",
    ]

    rows = []
    for text, codes in table.items():
        for code, weight in codes.items():
            rows.append((code, -weight, text, weight))
    rows.sort()

    for code, _neg_weight, text, weight in rows:
        lines.append(f"{text}\t{code}\t{weight}")

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(lines) + "\n", encoding="utf-8")

    alphabet = sorted({ch for code, *_ in rows for ch in code})
    print(f"wrote {output}")
    print(f"entries: {len(rows)}")
    print(f"unique texts: {len(table)}")
    print("alphabet characters:")
    print("".join(alphabet))


def main() -> int:
    rime_dir = Path(__file__).resolve().parents[2]
    default_cache = Path(tempfile.gettempdir()) / "rime-cuneiform-sources"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=default_cache,
                        help="directory containing UnicodeData.txt, Enmerkar/, hittite_signs.json")
    parser.add_argument("--out", type=Path, default=rime_dir / "cuneiform.dict.yaml",
                        help="output dictionary path")
    parser.add_argument("--with-ebl", action="store_true",
                        help="include the eBL Akkadian layer (private use only; "
                             "the eBL dictionary may not be redistributed)")
    args = parser.parse_args()
    build(args.cache, args.out, with_ebl=args.with_ebl)
    return 0


if __name__ == "__main__":
    sys.exit(main())

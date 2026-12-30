"""Rules shared by the parsers. A parser fails on what it does not know: it never guesses and never skips silently."""

import csv
import re
from functools import lru_cache

from pypdf import PdfReader

from .. import config

NUMBER_FORMATS = {
    "": r"\d+",
    "comma": r"\d{1,3}(?:,\d{3})+|\d+",
    "space": r"\d{1,3}(?: \d{3})+|\d+",
}


class LayoutError(ValueError):
    """The source does not look like anything the parsers know: a new layout needs a rule, not a guess."""


def int_number(text: str) -> int:
    return int(re.sub(r"[ ,\u00a0]", "", text))


def numbers(quote: str, number_format: str = "") -> list[int]:
    return [int_number(match) for match in re.findall(NUMBER_FORMATS[number_format], quote)]


@lru_cache(maxsize=4)
def reader(path) -> PdfReader:
    return PdfReader(path)


@lru_cache(maxsize=256)
def pdf_text(path, page: int) -> str:
    pages = reader(path).pages
    if not 1 <= page <= len(pages):
        raise LayoutError(f"{path.name} has {len(pages)} pages, not {page}")
    return pages[page - 1].extract_text()


def without_spaces(text: str) -> str:
    return re.sub(r"\s+", "", text)


def name_key(text: str) -> str:
    """A name for comparison: letters and digits in lower case. Sources break the names with spaces and write both "եւ" and "և"."""
    return re.sub(r"[^0-9a-zа-яա-և]", "", text.lower().replace("եւ", "և").replace("եվ", "և"))


def read_reference(name: str) -> list[dict]:
    """Tables kept by hand in data/reference; an empty field is None."""
    with (config.REFERENCE_DIR / name).open(encoding="utf-8", newline="") as stream:
        return [{key: value or None for key, value in row.items()} for row in csv.DictReader(stream)]

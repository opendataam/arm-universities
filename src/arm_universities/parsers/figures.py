"""Figures found by reading reports. data/reference/report_figures.csv gives the page, the quote and the position of the number in it."""

from .common import LayoutError, numbers, pdf_text, without_spaces

DIMENSIONS = ("university_id", "indicator_id", "scope", "education_level", "study_form", "sex", "citizenship", "period_type", "period_start",
              "period_end", "note")


def read_figure(path, row: dict) -> int:
    """The number at the given position of the quote, when the quote is really on the page."""
    page, quote = int(row["page"]), row["quote"]
    if without_spaces(quote) not in without_spaces(pdf_text(path, page)):
        raise LayoutError(f"{row['document']}, page {page}: the quote is not there: {quote!r}")
    found = numbers(quote, row["number_format"] or "")
    position = int(row["position"])
    if not 1 <= position <= len(found):
        raise LayoutError(f"{row['document']}, page {page}: {len(found)} numbers in {quote!r}, not {position}")
    return found[position - 1]


def parse(path, rows: list[dict]) -> list[dict]:
    return [{**{key: row[key] for key in DIMENSIONS}, "page": int(row["page"]), "quote": row["quote"], "locator": f"{index:03d}",
             "is_approximate": row["is_approximate"] == "true", "value": read_figure(path, row)} for index, row in enumerate(rows, 1)]

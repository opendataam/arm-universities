"""State accreditation register of ANQA, collected as JSON by collectors.collect_register."""

from datetime import datetime

from .common import LayoutError

DECISIONS = {"Positive": "positive", "Positive with some conditions": "conditional", "4 years with conditions": "conditional",
             "Negative": "negative"}
TYPES = {"Institutional": "institutional", "Programme": "programme", "Programm": "programme", "Program": "programme"}


def parse_date(text: str | None) -> str | None:
    """'30 October 2026' as an ISO date. The register prints 1 January of the year 1 for a missing date."""
    if text is None or text.endswith(" 0001"):
        return None
    try:
        return datetime.strptime(text, "%d %B %Y").date().isoformat()
    except ValueError as error:
        raise LayoutError(f"Not a date: {text!r}") from error


def parse(rows: list[dict], aliases: dict[str, str]) -> list[dict]:
    result = []
    for row in rows:
        source, card = row["en"], row["card"]
        if source["decision"] not in DECISIONS:
            raise LayoutError(f"Unknown decision {source['decision']!r}")
        if card.get("accreditation_type") not in TYPES:
            raise LayoutError(f"Unknown type of accreditation {card.get('accreditation_type')!r}")
        if source["name"] not in aliases:
            raise LayoutError(f"{source['name']!r} is not in data/reference/aliases.csv: which university is it?")
        result.append({
            "accreditation_id": row["id"], "accreditation_type": TYPES[card["accreditation_type"]], "university_id": aliases[source["name"]],
            "name_source_en": source["name"], "name_source_hy": row["hy"]["name"], "programme_source": source["programme"],
            "decision_code": DECISIONS[source["decision"]], "decision_source_en": source["decision"], "decision_source_hy": row["hy"]["decision"],
            **{field: parse_date(source[field]) for field in ("valid_from", "valid_to", "next_accreditation")},
            "registration_date": parse_date(card.get("registration_date")), "decision_date": parse_date(card.get("decision_date")),
            "order_date": parse_date(card.get("order_date")),
            **{field: card.get(field) for field in ("agency", "report_no", "decision_no", "order_no", "revocation_no")},
            "url": f"https://register.anqa.am/Accreditations/Details?Id={row['id']}"})
    return result

"""Places paid by the state: annexes of the yearly decrees of the Government of Armenia on admission.

Three decrees a year: bachelor's with continuous and integrated programmes, master's, postgraduate. The parser returns the institutions
of every annex with the printed number of places and, below them, the specialities and programmes with their own numbers. The two are
compared by the checks of the build, not here.
"""

import re

from lxml import html

from ..utils import clean_text
from .common import LayoutError, name_key, pdf_text, reader

LEVELS = (("ԲԱԿԱԼԱՎՐԻ", "bachelor"), ("ՄԱԳԻՍՏՐՈՍԻ", "master"), ("ԱՍՊԻՐԱՆՏՈՒՐԱ", "postgraduate"))
CODE = re.compile(r"(\d{5,6}\.(\d\d)\.\d{1,2})\s*(.*)", re.DOTALL)
SCIENCE_CODE = re.compile(r"[Ա-Ֆ]{1,2}\. ?\d\d\. ?\d\d\.?")
NOTE = re.compile(r"\d+ տեղից \d+-[ըն] ")  # "5 of the 25 places are for ..."
LIST_NUMBER = re.compile(r"\d+\.\s*(?=\D)")
TOTAL = re.compile(r"ընդամենը|ընդհանուր՝", re.IGNORECASE)
# Words of the first cell of a header; any other header is the name of the institution itself.
GENERIC_HEADER = re.compile(r"^$|դասիչ|մասնագիտություն|ուսումնական հաստատության անվանումը|^բուհը", re.IGNORECASE)
PLACES_HEADER = re.compile(r"պետության կողմից|տեղեր", re.IGNORECASE)
TARGETED_HEADER = re.compile(r"նպատա-? ?կային$", re.IGNORECASE)
SUMMARY_HEADER = re.compile(r"^$|^NN ը/կ$|^ՀՀ ԲԱՐՁՐԱԳՈՒՅՆ ՈՒՍՈՒՄՆԱԿԱՆ ՀԱՍՏԱՏՈՒԹՅՈՒՆՆԵՐԸ?$")
MSU = re.compile(r"Մոսկվայի Մ\. Վ\. Լոմոնոսովի անվան պետական համալսարանի Երևանի մասնաճյուղ")
ACADEMY = re.compile("(ՀՀ )?գիտությունների ազգային ակադեմիա", re.IGNORECASE)
BRANCHES = {"Գյումրու": "branch_gyumri", "Վանաձորի": "branch_vanadzor", "Կապանի": "branch_kapan", "Իջևանի": "branch_ijevan",
            "Դիլիջանի": "branch_dilijan", "Եղեգնաձորի": "branch_yeghegnadzor"}
BRANCH = re.compile(rf"(?:յի|-ի|ի)\s+({'|'.join(BRANCHES)})\s+մասնաճյուղ$", re.IGNORECASE)
# Lines of the annexes that no university gets: schools abroad and a programme for all of them together.
UNDIVIDED = re.compile("այլ ռազմաուսումնական|ՀԱՊԿ անդամ երկրների|ՊԱՏԻՎ ՈՒՆԵՄ")
CALLED_UNIVERSITY = re.compile("համալսարան|կոնսերվատորիա|կրթահամալիր|մասնաճյուղ|պետական ինստիտուտ|ակադեմիա$", re.IGNORECASE)


def clean(node) -> str:
    """Text of a cell. Some codes are typed with U+2024 instead of the full stop."""
    return (clean_text(node.text_content()) or "").replace("\u2024", ".")


def number(text: str | None) -> int | None:
    if not text:
        return None
    if not re.fullmatch(r"\d+", text):
        raise LayoutError(f"Not a number of places: {text!r}")
    return int(text)


def expand(table) -> list[list[str]]:
    """Rows of equal length. A merged cell keeps its text in the first place and is empty in the others."""
    rows, pending = [], {}
    for row in table.xpath("./thead/tr|./tbody/tr|./tr"):
        result, cells = [], iter(row.xpath("./td|./th"))
        while True:
            column = len(result)
            if pending.get(column):
                pending[column] -= 1
                result.append("")
                continue
            cell = next(cells, None)
            if cell is None:
                if any(left for place, left in pending.items() if place > column):
                    result.append("")
                    continue
                break
            for shift in range(int(cell.get("colspan") or 1)):
                result.append("" if shift else clean(cell))
                pending[column + shift] = int(cell.get("rowspan") or 1) - 1
        rows.append(result)
    width = max(map(len, rows), default=0)
    return [row + [""] * (width - len(row)) for row in rows]


def decree_info(title: str) -> dict:
    """Level of education and academic year from the title of the decree or of its annex."""
    level = next((code for word, code in LEVELS if word in title), None)
    years = re.search(r"(20\d\d)\s*[-–/]\s*(20\d\d)", title)
    if not level or not years or int(years[2]) != int(years[1]) + 1:
        raise LayoutError(f"Not a decree on places: {title[:200]!r}")
    return {"education_level": level, "period_start": f"{years[1]}-09-01", "period_end": f"{years[2]}-08-31"}


# --- bachelor's and master's programmes


class Annex:
    """Institutions of one table, filled row by row."""

    def __init__(self, table_no: int, heading: str, header: list[str]):
        self.table_no, self.heading, self.units, self.total = table_no, heading, [], None
        self.speciality, self.left = None, 0
        self.owner = None if GENERIC_HEADER.search(header[0]) else header[0]

    def error(self, message: str) -> LayoutError:
        return LayoutError(f"Table {self.table_no}: {message}")

    def institution(self, name: str, places: int | None, targeted: int | None = None) -> None:
        self.speciality = None
        self.units.append({"table_no": self.table_no, "study_form": "full_time", "name_source": LIST_NUMBER.sub("", name, count=1),
                           "places": places, "places_targeted": targeted, "programmes": [], "heading": self.heading})

    def need_unit(self) -> dict:
        """The institution of a programme. Without a row of its own it is named by the header or by the text above the table."""
        if not self.units:
            above = MSU.search(self.heading)
            if not self.owner and not above:
                raise self.error("programmes without an institution")
            self.institution(self.owner or above[0], self.total[0] if self.total else None)
        return self.units[-1]

    def add_speciality(self, code: str, title: str, places: int | None, targeted: int | None) -> None:
        unit = self.need_unit()
        self.speciality, self.left = {"speciality_code": code, "speciality_source": title, "places": places}, places or 0
        if places is not None:
            # Stays when no programme follows: some annexes give the places only by speciality.
            unit["programmes"].append({**self.speciality, "programme_code": None, "programme_source": None,
                                       "places_targeted": targeted, "parts": []})

    def add_programme(self, code: str, title: str, places: int | None, targeted: int | None) -> None:
        if not self.speciality:
            raise self.error(f"the programme {code} has no speciality")
        rows = self.units[-1]["programmes"]
        if rows and rows[-1]["programme_source"] is None and rows[-1]["speciality_code"] == self.speciality["speciality_code"]:
            rows.pop()
        self.left -= places or 0
        rows.append({**self.speciality, "programme_code": code, "programme_source": title, "places": places, "places_targeted": targeted, "parts": []})

    def add_part(self, name: str, places: int | None, targeted: int | None) -> None:
        """A language, an instrument or a sport of the programme above."""
        rows = self.units[-1]["programmes"]
        if rows and rows[-1]["programme_source"] is None and places is not None and places == rows[-1]["places"]:
            rows[-1]["programme_source"] = name  # the only programme of the speciality, printed without its code
        elif not rows or rows[-1]["programme_code"] is None:
            raise self.error(f"{name!r} has no programme")
        elif places is not None:
            rows[-1]["parts"].append((name, places, targeted))

    def row(self, first: str, name: str, places: int | None, targeted: int | None) -> None:
        own, inner = CODE.fullmatch(first), CODE.fullmatch(name)
        if TOTAL.match(first or name):
            self.total = (places, targeted)
        elif own:
            title = inner[3] if inner else name or own[3]
            # A code of a speciality ends with 00 and is sometimes misprinted. Then its place tells: the programmes above are complete.
            complete = self.speciality is None or self.speciality["places"] and self.left <= 0
            if own[2] == "00" or complete:
                self.add_speciality(own[1], title, places, targeted)
            else:
                self.add_programme(own[1], title, places, targeted)
        elif inner:
            self.add_programme(inner[1], inner[3], places, targeted)
        elif not first and name and self.speciality:
            self.add_part(name, places, targeted)
        elif self.owner and places is not None:
            self.institution(self.owner, places)
        elif NOTE.match(first) and places is None:
            pass  # a note in words under the rows of an institution
        elif (first or name) and len(first or name) < 150:
            self.institution(first or name, places, targeted)
        else:
            raise self.error(f"unknown row {[first, name, places, targeted]}")


def degree_table(rows: list[list[str]], table_no: int, heading: str) -> Annex:
    header = rows[0]
    if header[-1].isdigit():  # a table of one institution without a header
        header = ["", *[""] * (len(header) - 2), "Տեղերը"]
        rows = [header, *rows]
    places = [index for index, text in enumerate(header) if index and PLACES_HEADER.search(text) and not TARGETED_HEADER.search(text)]
    targeted = [index for index, text in enumerate(header) if TARGETED_HEADER.search(text)]
    if len(places) != 1 or len(targeted) > 1:
        raise LayoutError(f"Table {table_no}: unknown header {header}")
    annex = Annex(table_no, heading, header)
    for cells in rows[1:]:
        if not any(cells) or [text for text in cells if text] == [str(index) for index in range(1, len(cells) + 1)]:
            continue
        annex.row(cells[0], cells[1] if places[0] > 1 else "", number(cells[places[0]]), number(cells[targeted[0]]) if targeted else None)
    return annex


def finish(unit: dict) -> dict:
    """The number of a programme is the printed one or, when only its parts have numbers, their sum."""
    for row in unit["programmes"]:
        parts = row.pop("parts")
        row["parts_source"] = ", ".join(f"{name}: {places}" for name, places, _ in parts) or None
        row["parts_sum"] = sum(places for _, places, _ in parts) if parts else None
        row["is_sum_of_parts"] = row["places"] is None and bool(parts)
        if row["is_sum_of_parts"]:
            row["places"] = row["parts_sum"]
        if row["places_targeted"] is None and any(targeted for *_, targeted in parts):
            row["places_targeted"] = sum(targeted or 0 for *_, targeted in parts)
    unit["programmes"] = [row for row in unit["programmes"] if row["places"] is not None]
    return unit


# --- postgraduate places


def science_table(rows: list[list[str]], table_no: int) -> tuple[list[dict], tuple | None]:
    """An institution takes the rows up to the line with its total; its name may stand in any of them.

    The institutes of the National Academy of Sciences have one total together: each of them starts with its own name.
    """
    units, block, total, academy = [], None, None, False
    for cells in rows[1:]:
        if not any(cells) or cells[0].startswith("*"):
            continue
        *head, department, code, title, full, part = cells
        names = [text for text in head if text and not re.fullmatch(r"\d+\.", text)]
        figures = (number(full), number(part))
        if any(TOTAL.match(text) for text in cells) or not any(cells[:-2]):
            if block is None:
                total = figures
                continue
            block["name"] += [text for text in names if not TOTAL.match(text)]
            if not academy:
                units.append({"table_no": table_no, "name_source": " ".join(block["name"]), "figures": figures, "rows": block["rows"]})
            block, academy = None, False
            continue
        if not SCIENCE_CODE.sub("", code).strip() == "" or not code:
            raise LayoutError(f"Table {table_no}: unknown row {cells}")
        academy = academy or any(map(ACADEMY.fullmatch, [*names, department]))
        names = [text for text in names if not ACADEMY.fullmatch(text)]
        block = block or {"name": [], "rows": []}
        record = {"code": code, "title": title, "figures": figures}
        if not academy:
            block["name"] += names
            block["rows"].append(record)
            continue
        if names:
            units.append({"table_no": table_no, "name_source": names[0], "figures": None, "rows": []})
        units[-1]["rows"].append(record)
    if block:
        raise LayoutError(f"Table {table_no}: the last institution has no total: {block['name']}")
    return units, total


def science_list(rows: list[list[str]], table_no: int) -> tuple[list[dict], tuple | None]:
    """The layout with the number of places in the line of the institution. The institutes of the Academy have one number together."""
    units, total = [], None
    for code, title, full, part in rows[1:]:
        figures = (number(full), number(part)) if re.fullmatch(r"\d*", full) else None
        if SCIENCE_CODE.fullmatch(code):
            if not units:
                raise LayoutError(f"Table {table_no}: the speciality {code} has no institution")
            units[-1]["rows"].append({"code": code, "title": title, "figures": figures})
        elif TOTAL.match(code or title) or figures and not code and not title:
            total = total or figures
        elif figures and not ACADEMY.fullmatch(code or title):
            units.append({"table_no": table_no, "name_source": code or title, "figures": figures if any(figures) else None, "rows": []})
    return units, total


def by_form(unit: dict) -> list[dict]:
    """A postgraduate institution as two records: full-time and part-time."""
    result = []
    for index, form in enumerate(("full_time", "part_time")):
        printed = unit["figures"][index] if unit["figures"] else None
        rows = [{"speciality_code": ", ".join(re.sub(r" |\.$", "", code) for code in SCIENCE_CODE.findall(row["code"])),
                 "speciality_source": row["title"], "places": row["figures"][index], "is_sum_of_parts": False}
                for row in unit["rows"] if row["figures"][index]]
        if printed or rows:
            result.append({"table_no": unit["table_no"], "study_form": form, "name_source": unit["name_source"], "places": printed,
                           "programmes": rows, "heading": ""})
    return result


# --- files


def pdf_tables(path) -> tuple[str, list[list[list[str]]]]:
    """The annexes of 2022 are PDF files: lines of text are put together into the rows of the same tables."""
    text = "\n".join(re.sub(r"\A\s*\d+\s*\n", "", pdf_text(path, page)) for page in range(1, len(reader(path).pages) + 1))
    end = re.search(r"^\s*ՀԱՅԱՍՏԱՆԻ\s+ՀԱՆՐԱՊԵՏՈՒԹՅԱՆ\s*\n\s*ՎԱՐՉԱՊԵՏԻ", text, re.MULTILINE)
    if not end:
        raise LayoutError("The annex has no signature")
    tables, buffer, heading = [], [], None
    for raw in text[:end.start()].splitlines():
        line = clean_text(raw)
        if not line:
            if buffer and tables and CODE.match(buffer[0]):  # empty cells of numbers below a long name
                tables[-1].append(pdf_row(" ".join(buffer), len(tables[-1][0])))
                buffer = []
            continue
        if re.search(r"(Տեղերը|^նպատակային|\(անվճար\))$", line):
            title = " ".join([*buffer, line])
            heading = heading or title
            name = re.sub(r"\s*Տեղերը$", "", title) if tables else "Դասիչը"
            columns = ["Տեղերը", "նպատակային"] if line == "նպատակային" else ["Տեղերը"]
            tables.append([[name, "", *columns]])
            buffer = []
            continue
        if buffer and tables and re.match(r"\d{6}\.\d\d\.\d|\d{1,2}\.\s*\D|Ընդամենը", line):
            tables[-1].append(pdf_row(" ".join(buffer), len(tables[-1][0])))
            buffer = []
        buffer.append(line)
        if tables and line.isdigit() and not buffer[:-1] and tables[-1][-1][-1] == "" and len(tables[-1][0]) == 4:
            tables[-1][-1][-1] = buffer.pop()  # the number of targeted places goes to a line of its own
            continue
        # A name goes on in the next line until its number comes. Empty cells of numbers leave spaces at the end of the line.
        if tables and (re.search(r"(^|\s)\d+$", line) or (CODE.match(buffer[0]) or len(tables[-1][0]) == 4) and re.search(r"\S {3,}$", raw)):
            tables[-1].append(pdf_row(" ".join(buffer), len(tables[-1][0])))
            buffer = []
    if buffer and not NOTE.match(buffer[0]):
        raise LayoutError(f"Text after the last row: {buffer}")
    return heading or "", tables


def pdf_row(line: str, width: int) -> list[str]:
    name, *figures = re.fullmatch(r"(.*?)(?:(?:^|\s)(\d+))?(?:\s+(\d+))?", line).groups()
    code = CODE.fullmatch(name)
    if code and code[2] == "00":
        result = [code[1], code[3]]
    elif code:
        result = ["", name]
    elif width == 4 and not LIST_NUMBER.match(name) and not TOTAL.match(name):
        result = ["", name]  # a language or an instrument of the programme above
    else:
        result = [name, ""]
    return (result + [figure or "" for figure in figures])[:width]


def read_tables(path) -> tuple[str, list[tuple[int, str, list[list[str]]]]]:
    """Title of the decree and its tables with the text above each of them."""
    if path.suffix == ".pdf":
        title, tables = pdf_tables(path)
        return title, [(index, title, rows) for index, rows in enumerate(tables, 1)]
    tree = html.fromstring(path.read_text(encoding="utf-8"))
    result = []
    for index, table in enumerate(tree.xpath("//table"), 1):
        above, node = [], table.getprevious()
        while node is not None and node.tag != "table":
            above.insert(0, clean(node) if isinstance(node.tag, str) else "")
            node = node.getprevious()
        result.append((index, clean_text(" ".join(above)) or "", expand(table)))
    return clean_text(" ".join(tree.xpath("//title/text()"))) or "", result


def place_type(unit: dict) -> str:
    """What the places of the annex are for."""
    if UNDIVIDED.search(unit["name_source"]):
        return "undivided"
    if "Արարատյան բակալավրիատ" in unit["heading"]:
        return "ararat"
    if re.search("Արցախի Հանրապետությանը|Լեռնային Ղարաբաղին", unit["name_source"]):
        return "artsakh"
    if any(row["speciality_code"] == "091202.00.7" for row in unit["programmes"]):
        return "military"
    return "regular"


def identify(name: str, universities: dict) -> tuple[str | None, str | None]:
    """University and branch of a printed name. Research institutes have none; an unknown university is an error."""
    if UNDIVIDED.search(name):
        return None, None
    base = re.split(r"`| \((?:հայկական|անընդհատ)", name)[0]
    branch = BRANCH.search(base)
    university_id = universities.get(name_key(base[:branch.start()] if branch else base))
    if not university_id and CALLED_UNIVERSITY.search(base):
        raise LayoutError(f"Add {base!r} to data/reference/aliases.csv")
    return university_id, BRANCHES[branch[1].capitalize()] if branch else None


def parse(path, universities: dict) -> tuple[list[dict], list[dict]]:
    """Institutions with their programmes, and the printed totals of the tables. `universities` holds the keys of the names of aliases.csv."""
    title, tables = read_tables(path)
    info = decree_info(title)
    units, totals = [], []
    for table_no, heading, rows in tables:
        # Tables of one row hold the signature, the stamp and the number of the annex.
        if len(rows) < 2 and not (rows and rows[0][-1].isdigit()) or "վարչապետ" in rows[0][0].lower():
            continue
        if info["education_level"] != "postgraduate" and SUMMARY_HEADER.search(rows[0][0]) and not any(map(CODE.match, (row[0] for row in rows))):
            continue
        if info["education_level"] == "postgraduate":
            header = " ".join(rows[0])
            found, total = (science_list if "Հատկացվող տեղերը" in header else science_table)(rows, table_no)
            found = [record for unit in found for record in by_form(unit)]
        else:
            annex = degree_table(rows, table_no, heading)
            found, total = [finish(unit) for unit in annex.units], annex.total
        for unit in found:
            unit["is_sum_of_programmes"] = unit["places"] is None
            if unit["is_sum_of_programmes"]:
                if not unit["programmes"]:
                    raise LayoutError(f"Table {table_no}: no places of {unit['name_source']!r}")
                unit["places"] = sum(row["places"] for row in unit["programmes"])
            university_id, branch = identify(unit["name_source"], universities)
            units.append({**info, **unit, "place_no": len(units) + 1, "university_id": university_id, "branch": branch, "place_type": place_type(unit)})
        if total:
            totals.append({"table_no": table_no, "places": total[0], "places_part_time": total[1] if info["education_level"] == "postgraduate" else None,
                           "places_targeted": total[1] if info["education_level"] != "postgraduate" else None})
    if not units:
        raise LayoutError("No table with places")
    with_branches = {(unit["table_no"], unit["university_id"]) for unit in units if unit["branch"]}
    for unit in units:
        unit["scope"] = unit["branch"] or ("main" if (unit["table_no"], unit["university_id"]) in with_branches else "whole")
        for position, row in enumerate(unit["programmes"], 1):
            row["programme_no"] = position
    return units, totals

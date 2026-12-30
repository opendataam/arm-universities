"""Step 3: build the database from the local sources only.

The database is assembled in a temporary file and replaces the previous one only when no check reports an error.
"""

import json
import logging
from itertools import islice

import duckdb

from . import config
from .collectors import university_names
from .parsers import accreditation, contracts, factsheet, figures, places, science
from .parsers.common import LayoutError, name_key, read_reference
from .translations import translated, translation_map
from .utils import read_json, sha256_file

log = logging.getLogger(__name__)
UNITS = (
    # unit_code, hy, en, ru
    ("PERSON", "մարդ", "persons", "человек"),
    ("ITEM", "հատ", "items", "единиц"),
)
DEFAULTS = {"scope": "whole", "education_level": "all", "study_form": "all", "sex": "all", "citizenship": "all", "is_approximate": False}


def insert(connection, table: str, records, batch_size: int = 2000) -> None:
    """Insert dictionaries by column name; columns missing from a record become NULL, unknown keys are ignored."""
    columns = [row[0] for row in connection.execute(f"DESCRIBE {table}").fetchall()]
    iterator = iter(records)
    while batch := list(islice(iterator, batch_size)):
        row = "(" + ", ".join("?" for _ in columns) + ")"
        connection.execute(f"INSERT INTO {table} VALUES {', '.join(row for _ in batch)}",
                           [record.get(column) for record in batch for column in columns])


def trilingual(records: dict, text, prefix: str) -> dict:
    return {f"{prefix}_{lang}": translated(records, text, lang) for lang in ("hy", "en", "ru")}


def load_catalog(connection, translations) -> list[dict]:
    pages = read_json(config.CATALOG_DIR / "pages.json", [])
    documents = read_json(config.CATALOG_DIR / "documents.json", [])
    files = read_json(config.CATALOG_DIR / "files.json", [])
    if not (pages and documents and files):
        raise RuntimeError("The catalogue is empty; run `make catalog` and `make fetch` first")
    insert(connection, "meta_language", [{"lang": "hy", "name_en": "Armenian", "name_native": "Հայերեն"},
                                         {"lang": "en", "name_en": "English", "name_native": "English"},
                                         {"lang": "ru", "name_en": "Russian", "name_native": "Русский"}])
    insert(connection, "meta_page", [{**page, **trilingual(translations, page["title"], "title")} for page in pages])
    insert(connection, "meta_document", [{**document, "title_source": document["title"],
                                          **trilingual(translations, document["title"], "title")} for document in documents])
    insert(connection, "meta_file", files)
    insert(connection, "meta_document_file", [
        {"document_id": document["document_id"], "file_id": file_id, "edition_no": number,
         "is_latest": number == len(document["file_ids"])}
        for document in documents for number, file_id in enumerate(document["file_ids"], 1)])
    return files


def current_files(connection) -> list[dict]:
    """The latest edition of every document, after a check of its checksum. Earlier editions stay in the archive."""
    rows = connection.execute("""SELECT kind, original_filename, file_id, sha256, local_path FROM v_sources WHERE is_latest
        ORDER BY original_filename""").fetchall()
    result = [dict(zip(("kind", "original_filename", "file_id", "sha256", "local_path"), row)) for row in rows]
    for file in result:
        file["path"] = config.ROOT / file["local_path"]
        if sha256_file(file["path"]) != file["sha256"]:
            raise ValueError(f"{file['local_path']} differs from the checksum in the catalogue")
    return result


def load_reference(connection) -> dict:
    """Tables kept by hand: universities, their names in the sources, indicators and codes."""
    connection.executemany("INSERT INTO dim_unit VALUES (?, ?, ?, ?)", UNITS)
    universities = read_reference("universities.csv")
    aliases = read_reference("aliases.csv")
    insert(connection, "dim_territory", read_reference("territories.csv"))
    insert(connection, "dim_university", universities)
    insert(connection, "dim_university_alias", aliases)
    insert(connection, "dim_indicator", read_reference("indicators.csv"))
    insert(connection, "dim_category", read_reference("categories.csv"))
    return {
        "openalex": {row["openalex_id"]: row["university_id"] for row in universities if row["openalex_id"]},
        "tax": {row["tax_id"]: row["university_id"] for row in universities if row["tax_id"]},
        "anqa": {row["name_source"]: row["university_id"] for row in aliases if row["source"] == "anqa"},
        "cordis": {row["name_source"]: row["university_id"] for row in aliases if row["source"] == "cordis"},
        "decree": university_names("decree"), "egov": university_names("egov"),
        "erasmus": {name_key(row[f"name_{lang}"]): row["university_id"] for row in universities for lang in ("hy", "en", "ru")} | university_names("erasmus")}


def load_file(connection, file: dict, reference: dict, figure_rows: dict, translations) -> int:
    path, kind, key = file["path"], file["kind"], {"file_id": file["file_id"]}
    data = json.loads(path.read_text(encoding="utf-8")) if path.suffix == ".json" else None
    if kind == "register":
        records = accreditation.parse(data, reference["anqa"])
        insert(connection, "accreditation", ({**key, **record, **trilingual(translations, record["programme_source"], "programme")} for record in records))
        return len(records)
    if kind == "cordis":
        projects, participants = science.cordis_records(data, reference["tax"], reference["cordis"])
        insert(connection, "eu_project", ({**key, **record, **trilingual(translations, record["title_source"], "title")} for record in projects))
        insert(connection, "eu_participation", ({**key, **record} for record in participants))
        return len(participants)
    if kind == "erasmus":
        projects, participants = science.erasmus_records(data, reference["erasmus"])
        insert(connection, "eu_erasmus_project", ({**key, **record, **trilingual(translations, record["title_source"], "title")} for record in projects))
        insert(connection, "eu_erasmus_participation", ({**key, **record} for record in participants))
        return len(participants)
    if kind == "decree":
        units, totals = places.parse(path, reference["decree"])
        insert(connection, "state_place", ({**key, **unit} for unit in units))
        insert(connection, "state_place_programme", (
            {**key, "place_no": unit["place_no"], "is_sum_of_parts": False, **row, **trilingual(translations, row["speciality_source"], "speciality"),
             **trilingual(translations, row.get("programme_source"), "programme")} for unit in units for row in unit["programmes"]))
        insert(connection, "state_place_total", ({**key, **total} for total in totals))
        return len(units)
    if kind == "egov":
        records = contracts.parse(data, reference["egov"])
        insert(connection, "state_contract", ({**key, **record} for record in records))
        return len(records)
    if kind == "ror":
        details = science.ror_details(data)
        connection.executemany("UPDATE dim_university SET founded_year = ?, website = ? WHERE ror_id = ?",
                               [(value["founded_year"], value["website"], ror_id) for ror_id, value in details.items()])
        return 0
    if kind == "openalex":
        observations = science.openalex_observations(data, reference["openalex"])
    elif kind == "factsheet":
        observations = factsheet.parse(path, file)
    elif kind == "report":
        observations = figures.parse(path, figure_rows.pop(file["original_filename"], []))
    else:
        raise LayoutError(f"Unknown kind of document: {kind}")
    insert(connection, "observation", ({**DEFAULTS, **key, **record} for record in observations))
    return len(observations)


def run_sql(connection, name: str) -> None:
    connection.execute((config.SQL_DIR / name).read_text(encoding="utf-8"))


def build() -> None:
    temporary = config.DATA_DIR / f"{config.NAME}.building.duckdb"
    temporary.unlink(missing_ok=True)
    translations = translation_map()
    connection = duckdb.connect(str(temporary))
    try:
        run_sql(connection, "schema.sql")
        load_catalog(connection, translations)
        run_sql(connection, "views.sql")
        reference = load_reference(connection)
        figure_rows = {}
        for row in read_reference("report_figures.csv"):
            figure_rows.setdefault(row["document"], []).append(row)
        files = current_files(connection)
        for index, file in enumerate(files, 1):
            try:
                count = load_file(connection, file, reference, figure_rows, translations)
            except LayoutError as error:
                raise LayoutError(f"{file['original_filename']} ({file['local_path']}): {error}") from error
            log.info("[%d/%d] %s: %d records", index, len(files), file["original_filename"], count)
        if figure_rows:
            raise LayoutError(f"data/reference/report_figures.csv names documents that are not in the catalogue: {sorted(figure_rows)}")
        insert(connection, "translation", [
            {**record, "reviewed": record.get("reviewed") == "true"} for _, record in sorted(translations.items())])
        run_sql(connection, "qc.sql")
        errors = connection.execute("SELECT check_name, details FROM qc_summary WHERE status = 'ERROR' ORDER BY 1").fetchall()
        n_observations = connection.execute("SELECT count(*) FROM observation").fetchone()[0]
    except Exception:
        connection.close()
        temporary.unlink(missing_ok=True)
        raise
    connection.close()
    if errors:
        # The temporary file stays for the investigation; the previous database is untouched.
        raise RuntimeError(f"Quality checks failed, see {temporary}: " + "; ".join(f"{name}: {details}" for name, details in errors))
    temporary.replace(config.DUCKDB_PATH)
    log.info("Built %s: %d files, %d observations", config.DUCKDB_PATH, len(files), n_observations)


def open_database() -> duckdb.DuckDBPyConnection:
    if not config.DUCKDB_PATH.exists():
        raise FileNotFoundError(f"{config.DUCKDB_PATH} does not exist; run `make build` or `make download`")
    return duckdb.connect(str(config.DUCKDB_PATH), read_only=True)


def print_qc() -> None:
    connection = open_database()
    rows = connection.execute("""SELECT status, check_name, details FROM qc_summary
        ORDER BY CASE status WHEN 'ERROR' THEN 0 WHEN 'WARN' THEN 1 ELSE 2 END, check_name""").fetchall()
    connection.close()
    for status, name, details in rows:
        print(f"{status:5} {name:26} {details}")

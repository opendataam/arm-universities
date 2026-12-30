"""Generated documentation: inventories, the data dictionary and the figures in the README files."""

import logging
import re

from . import config
from .build import open_database
from .utils import write_text

log = logging.getLogger(__name__)
STATS = re.compile(r"(<!-- stats:start -->\n).*?(<!-- stats:end -->)", re.DOTALL)
TEXT = {
    "en": {
        "title": "Source inventory", "generated": "Generated from the database by `make docs`; do not edit.",
        "columns": ("document", "publisher", "file", "format", "size, KiB", "records", "edition", "on the site"),
        "yes": "yes", "no": "no",
        "stats": ("Figure", "Value"), "collected": "Collected on", "files": "Source files", "universities": "Universities and other institutions",
        "observations": "Figures", "accreditations": "Decisions on accreditation", "participations": "Participations in EU projects",
        "places": "Institutions in the decrees on free places, all years", "contracts": "State contracts", "periods": "Periods", "checks": "Quality checks"},
    "hy": {
        "title": "Աղբյուրների ցանկ", "generated": "Ստեղծված է բազայից `make docs` հրամանով․ ձեռքով մի խմբագրեք։",
        "columns": ("փաստաթուղթ", "հրապարակող", "ֆայլ", "ձևաչափ", "չափ, ԿԲ", "գրառումներ", "խմբագրություն", "կայքում"),
        "yes": "այո", "no": "ոչ",
        "stats": ("Ցուցանիշ", "Արժեք"), "collected": "Հավաքման ամսաթիվ", "files": "Սկզբնական ֆայլեր", "universities": "Համալսարաններ և այլ հաստատություններ",
        "observations": "Թվային տվյալներ", "accreditations": "Հավատարմագրման որոշումներ", "participations": "Մասնակցություն ԵՄ նախագծերին",
        "places": "Հաստատություններ անվճար տեղերի որոշումներում, բոլոր տարիները", "contracts": "Պետական պայմանագրեր", "periods": "Ժամանակաշրջաններ", "checks": "Որակի ստուգումներ"},
    "ru": {
        "title": "Перечень источников", "generated": "Создано из базы командой `make docs`; не редактировать вручную.",
        "columns": ("документ", "издатель", "файл", "формат", "размер, КиБ", "записей", "редакция", "на сайте"),
        "yes": "да", "no": "нет",
        "stats": ("Показатель", "Значение"), "collected": "Дата сбора", "files": "Исходных файлов", "universities": "Вузов и других учреждений",
        "observations": "Цифр", "accreditations": "Решений об аккредитации", "participations": "Участий в проектах ЕС",
        "places": "Учреждений в решениях о бесплатных местах, все годы", "contracts": "Государственных контрактов", "periods": "Периоды", "checks": "Проверки качества"},
}
SECTIONS = (("meta_", "Metadata and provenance"), ("dim_", "Dimensions"), ("observation", "Data"), ("accreditation", "Data"),
            ("eu_", "Data"), ("state_", "Data"), ("translation", "Translations"), ("qc_", "Data quality"), ("v_", "Views"))


def markdown_row(values) -> str:
    return "| " + " | ".join("" if value is None else str(value).replace("|", "\\|").replace("\n", " ") for value in values) + " |"


def markdown_table(header, rows) -> str:
    return "\n".join([markdown_row(header), "|" + "---|" * len(header), *(markdown_row(row) for row in rows)])


def counts(connection) -> dict:
    """Figures quoted in the README files and in the release notes."""
    row = connection.execute("""
        SELECT (SELECT max(downloaded_at)::DATE FROM meta_file), (SELECT count(*) FROM meta_file), (SELECT count(*) FROM dim_university),
               (SELECT count(*) FROM accreditation), (SELECT count(*) FROM eu_participation),
               (SELECT count(*) FROM state_place), (SELECT count(*) FROM state_contract), count(*), min(period_start), max(period_end)
        FROM observation""").fetchone()
    result = dict(zip(("collected", "files", "universities", "accreditations", "participations", "places", "contracts", "observations",
                       "first", "last"), row))
    result["first_admission"], result["last_admission"] = connection.execute(
        "SELECT min(year(period_start)), max(year(period_start)) FROM state_place").fetchone()
    result["contracts_matched"], result["contractors"], result["first_contracts"], result["last_contracts"] = connection.execute(
        "SELECT count(university_id), count(DISTINCT university_id), min(contract_year), max(contract_year) FROM v_state_contract").fetchone()
    result["checks"] = dict(connection.execute("SELECT status, count(*) FROM qc_summary GROUP BY status ORDER BY status").fetchall())
    return result


def write_inventory(connection) -> None:
    for lang in config.LANGS:
        text = TEXT[lang]
        rows = connection.execute(f"""
            SELECT '[' || coalesce(title_{lang}, title_source, original_filename) || '](' || replace(url, ' ', '%20') || ')', publisher, file_id, ext,
                   round(size_bytes / 1024.0)::BIGINT, n_records, edition_no, if(is_listed, ?, ?)
            FROM v_sources ORDER BY original_filename, document_id, edition_no""", [text["yes"], text["no"]]).fetchall()
        write_text(config.DOCS_DIR / lang / "inventory.md",
                   f"# {text['title']}\n\n{text['generated']}\n\n{markdown_table(text['columns'], rows)}\n")


def write_dictionary(connection) -> None:
    objects = connection.execute("""
        SELECT table_name, 'table', comment FROM duckdb_tables() WHERE schema_name = 'main'
        UNION ALL SELECT view_name, 'view', comment FROM duckdb_views() WHERE schema_name = 'main' AND NOT internal
        ORDER BY 1""").fetchall()
    columns = {}
    for table, *column in connection.execute("""SELECT table_name, column_name, data_type, comment FROM duckdb_columns()
            WHERE schema_name = 'main' ORDER BY table_name, column_index""").fetchall():
        columns.setdefault(table, []).append(column)
    lines, written = ["# Data dictionary", "", TEXT["en"]["generated"]], set()
    for section in dict.fromkeys(title for _, title in SECTIONS):
        prefixes = tuple(prefix for prefix, title in SECTIONS if title == section)
        selected = [record for record in objects if record[0].startswith(prefixes)]
        lines += ["", f"## {section}"] if selected else []
        for name, kind, comment in selected:
            written.add(name)
            n_rows = connection.execute(f'SELECT count(*) FROM "{name}"').fetchone()[0]
            lines += ["", f"### `{name}`", "", f"{kind.capitalize()}, {n_rows:,} rows. {comment or ''}".rstrip(), "",
                      markdown_table(("column", "type", "description"), [(f"`{column}`", *rest) for column, *rest in columns[name]])]
    missing = {record[0] for record in objects} - written
    if missing:
        raise ValueError(f"Add the prefixes of {sorted(missing)} to docs.SECTIONS")
    write_text(config.DOCS_DIR / "data_dictionary.md", "\n".join(lines) + "\n")


def write_readme_figures(connection) -> None:
    figures = counts(connection)
    for lang, name in (("en", "README.md"), ("hy", "README.hy.md"), ("ru", "README.ru.md")):
        text, path = TEXT[lang], config.DOCS_DIR.parent / name
        number = (lambda value: f"{value:,}") if lang == "en" else (lambda value: f"{value:,}".replace(",", "\u00a0"))
        table = markdown_table(text["stats"], [
            (text["collected"], figures["collected"]), (text["files"], number(figures["files"])),
            (text["universities"], number(figures["universities"])), (text["observations"], number(figures["observations"])),
            (text["accreditations"], number(figures["accreditations"])), (text["participations"], number(figures["participations"])),
            (text["places"], number(figures["places"])), (text["contracts"], number(figures["contracts"])),
            (text["periods"], f"{figures['first']} – {figures['last']}"),
            (text["checks"], ", ".join(f"{count} {status}" for status, count in figures["checks"].items()))])
        parts = STATS.split(path.read_text(encoding="utf-8"))
        if len(parts) != 4:
            raise ValueError(f"{name} must contain one <!-- stats:start --> … <!-- stats:end --> block")
        before, start, end, after = parts
        write_text(path, f"{before}{start}{table}\n{end}{after}")


def generate() -> None:
    connection = open_database()
    try:
        write_inventory(connection)
        write_dictionary(connection)
        write_readme_figures(connection)
    finally:
        connection.close()
    log.info("Generated the inventories, the data dictionary and the README figures")

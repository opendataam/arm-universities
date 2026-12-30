import pytest
import requests
from conftest import DECREE_ROWS, ENTRY, FILE_URL, decree, erasmus_list, figure, register_card, write_figures

from arm_universities import build, catalog, config, docs, fetch, release, snapshot, translations
from arm_universities.parsers.common import LayoutError
from arm_universities.utils import read_json


class Asset:
    """Answer of GitHub for a release file."""

    def __init__(self, content):
        self.content, self.text = content, content.decode("utf-8", errors="replace")

    def raise_for_status(self):
        pass

    def iter_content(self, size):
        yield self.content


def collect(site):
    catalog.crawl(site)
    fetch.download_all(site)


def rows(sql):
    connection = build.open_database()
    try:
        return connection.execute(sql).fetchall()
    finally:
        connection.close()


def test_from_the_sites_to_the_release(project, site, monkeypatch):
    collect(site)
    build.build()
    assert rows("SELECT year(period_start), students, method FROM v_students ORDER BY 1") == [(2023, 800, "published"), (2024, 830, "published")]
    assert rows("""SELECT is_accredited, accreditation_valid_to::VARCHAR, students, works, founded_year, website, n_eu_projects, eu_net_contribution_eur
        FROM v_university WHERE university_id = 'ysu'""") == [(True, "2030-09-30", 830, 10, 1919, "https://www.ysu.am", 1, 90.5)]
    assert rows("SELECT name_source, university_id FROM eu_participation ORDER BY 1") == [("INSTITUTE", None), ("YSU", "ysu")]
    assert rows("SELECT state_places_year, state_places, state_contracts_year, state_contracts_paid_amd FROM v_university WHERE university_id = 'ysu'") == [
        (2026, 16, 2024, 50.5)]
    assert rows("SELECT page, quote FROM observation WHERE quote IS NOT NULL AND value = 830") == [(1, "Ընդամենը 800 830")]
    assert rows("SELECT status FROM qc_summary WHERE check_name = 'translation_coverage'") == [("WARN",)]

    answers = {"en": "Label", "ru": "Название", "hy": "Անվանում"}
    assert translations.translate(offline=True) > 0
    assert translations.translate(ask=lambda text, source, target: answers[target]) == 0
    build.build()
    assert rows("SELECT title_en, title_ru FROM meta_document WHERE kind = 'report'") == [("Label", "Название")]
    assert rows("SELECT count(*) FROM translation WHERE reviewed") == [(0,)]
    assert rows("SELECT status FROM qc_summary WHERE check_name = 'translation_coverage'") == [("OK",)]

    docs.generate()
    for name in ("README.md", "docs/hy/inventory.md", "docs/data_dictionary.md"):
        assert len((project / name).read_text(encoding="utf-8")) > 200, name
    assert "հաշվետվություն%202024.pdf)" in (project / "docs/en/inventory.md").read_text(encoding="utf-8")

    manifest = snapshot.create_snapshot()
    monkeypatch.setattr(release, "git", lambda *arguments: "" if arguments[0] == "status" else "0" * 40)
    staged = {path.name for path in release.release().iterdir()}
    assert staged == {*release.CONTENTS, "SHA256SUMS", "RELEASE_NOTES.md"}
    text = (config.RELEASE_DIR / "RELEASE_NOTES.md").read_text(encoding="utf-8")
    assert "admissions of 2026–2026, by university" in text
    assert "3 state contracts of 2023–2024, 2 of them matched to 1 universities" in text

    with pytest.raises(FileExistsError):
        snapshot.decompress_database()
    snapshot.clean()
    snapshot.decompress_database()
    assert build.sha256_file(config.DUCKDB_PATH) == manifest["database"]["sha256"]

    snapshot.clean()
    release.download(get=lambda url, **kwargs: Asset((config.RELEASE_DIR / url.rsplit("/", 1)[1]).read_bytes()))
    assert build.sha256_file(config.DUCKDB_PATH) == manifest["database"]["sha256"]


def test_places_and_contracts(project, site):
    collect(site)
    build.build()
    assert rows("SELECT university_id, scope, admission_year, places, places_targeted FROM v_state_place ORDER BY place_no") == [
        ("ysu", "main", 2026, 12, 2), ("ysu", "branch_ijevan", 2026, 4, None)]
    assert rows("SELECT speciality_code, programme_code, places, places_targeted, parts_source FROM v_state_place_programme ORDER BY place_no, programme_no") == [
        ("061101.00.6", "061101.01.6", 7, None, None), ("023101.00.6", "023101.01.6", 5, 2, "անգլերեն: 3, չինարեն: 2"), ("011301.00.6", None, 4, None, None)]
    assert rows("SELECT places, places_bachelor, places_master, places_in_branches FROM v_state_place_year") == [(16, 16, 0, 4)]
    assert rows("SELECT university_id, contract_year, contract_amd, paid_amd, budget_group_en, purpose_ru FROM v_state_contract ORDER BY 2, contract_number") == [
        ("ysu", 2023, 100.5, 50.5, None, None), ("ysu", 2024, 100.5, 50.5, "Education", "Общее образование"), (None, 2024, 100.5, 50.5, "Education", "Общее образование")]
    assert rows("SELECT check_name, status FROM qc_summary WHERE check_name LIKE 'places%' OR check_name LIKE 'contracts%' ORDER BY 1") == [
        ("contracts_coverage", "WARN"), ("contracts_dates", "OK"), ("contracts_names", "WARN"), ("contracts_purpose", "WARN"), ("contracts_values", "OK"),
        ("places_coverage", "WARN"), ("places_programmes", "OK"), ("places_totals", "OK")]


def test_erasmus(project, site):
    collect(site)
    build.build()
    assert rows("SELECT project_id, university_id, name_source, role, call_year, project_grant_eur, n_countries FROM v_erasmus_participation ORDER BY 1, role") == [
        ("A-1", None, "YEREVANI PETAKAN HAMALSARAN", "partner", 2023, 800000.5, 2), ("B-1", "ysu", "YEREVAN STATE UNIVERSITY", "coordinator", 2023, 800000.5, 2),
        ("B-1", None, "Youth Centre", "partner", 2023, 800000.5, 2)]
    assert rows("SELECT n_erasmus_projects, n_eu_projects FROM v_university WHERE university_id = 'ysu'") == [(1, 1)]
    assert rows("SELECT source_list FROM eu_erasmus_project ORDER BY project_id") == [
        ("ErasmusPlus_KA1_2023_Mobility",), ("ErasmusPlus_KA2_2021-2027_Partnerships",)]
    assert rows("SELECT n_records FROM v_sources WHERE kind = 'erasmus'") == [(3,)]
    assert not [path for path in config.FILES_DIR.iterdir() if b"Secret street" in path.read_bytes()]


@pytest.mark.parametrize("name, status", [("NEW ARMENIAN UNIVERSITY", "WARN"), ("«ՆՈՐ ՀԱՄԱԼՍԱՐԱՆ» ՀԻՄՆԱԴՐԱՄ", "WARN"), ("Youth Centre", "OK"),
                                          ("Երևանի պետական համալսարան", "OK")])
def test_unknown_name_of_a_university_in_erasmus_is_reported(project, site, name, status):
    site.erasmus = {"ErasmusPlus_KA2": erasmus_list(("B-1", (("Universität", "DE"), (name, "AM"))))}
    collect(site)
    build.build()
    assert rows("SELECT status FROM qc_summary WHERE check_name = 'erasmus_names'") == [(status,)]


def test_new_day_of_the_erasmus_lists_is_not_a_new_edition(project, site):
    collect(site)
    before = read_json(config.CATALOG_DIR / "files.json")
    site.erasmus_day = "2027-01-05"
    collect(site)
    assert read_json(config.CATALOG_DIR / "files.json") == before


def test_closed_erasmus_service_does_not_stop_the_others(project, site):
    """The site answers with a page about the maintenance and HTTP 200."""
    site.erasmus["ErasmusPlus_KA1_2023_Mobility"] = b"<!DOCTYPE html><title>Service Maintenance</title>"
    catalog.crawl(site)
    with pytest.raises(RuntimeError, match="1 documents were not downloaded.*not a list of Erasmus"):
        fetch.download_all(site)
    assert sorted(path.suffix for path in config.FILES_DIR.iterdir()) == [".html", *[".json"] * 5, ".pdf"]


def test_decree_that_does_not_add_up_stops_the_build(project, site):
    site.decree = decree([*DECREE_ROWS[:-1], ("Ընդամենը", "", "26", "2")])
    collect(site)
    with pytest.raises(RuntimeError, match="places_totals"):
        build.build()


def test_decree_without_its_text_is_not_stored(project, site):
    site.decree = "<html><title>Որոշում</title></html>".encode()
    catalog.crawl(site)
    with pytest.raises(RuntimeError, match="1 documents were not downloaded"):
        fetch.download_all(site)


def test_unchanged_sources_give_no_new_files(project, site):
    collect(site)
    before = read_json(config.CATALOG_DIR / "files.json")
    collect(site)  # the interfaces answer with another request time, which is not stored
    assert read_json(config.CATALOG_DIR / "files.json") == before


def test_personal_data_of_the_register_is_not_stored(project, site):
    collect(site)
    assert not [path for path in config.FILES_DIR.iterdir() if b"Anna Example" in path.read_bytes()]


def test_changed_register_becomes_a_new_edition(project, site):
    collect(site)
    site.card = register_card("Ա-15")
    collect(site)
    build.build()
    assert rows("SELECT edition_no, is_latest FROM v_sources WHERE kind = 'register' ORDER BY 1") == [(1, False), (2, True)]
    assert rows("SELECT revocation_no, is_valid FROM v_accreditation") == [("Ա-15", False)]


def test_removed_document_stays_in_the_database(project, site):
    site.files[FILE_URL.replace("2024", "2023")] = b"%PDF two"
    collect(site)
    del site.files[FILE_URL]
    collect(site)
    build.build()
    assert rows("SELECT count(*) FROM v_students") == [(2,)]
    assert rows("SELECT status FROM qc_summary WHERE check_name = 'documents_removed'") == [("WARN",)]


def test_failed_document_does_not_stop_the_others(project, site):
    site.files[FILE_URL] = b"<html>404</html>"
    catalog.crawl(site)
    with pytest.raises(RuntimeError, match="1 documents were not downloaded"):
        fetch.download_all(site)
    assert sorted(path.suffix for path in config.FILES_DIR.iterdir()) == [".html", *[".json"] * 6]


def test_empty_page_does_not_erase_the_catalogue(project, site):
    collect(site)
    site.files.clear()
    with pytest.raises(RuntimeError, match="previous catalogue is kept"):
        catalog.crawl(site)
    assert len(read_json(config.CATALOG_DIR / "documents.json")) == 8


@pytest.mark.parametrize("change, message", [
    ({"quote": "Ընդամենը 801 830"}, "the quote is not there"), ({"position": 3}, "2 numbers"), ({"document": "missing.pdf"}, "not in the catalogue")])
def test_wrong_figure_stops_the_build_and_keeps_the_database(project, site, change, message):
    collect(site)
    build.build()
    before = config.DUCKDB_PATH.read_bytes()
    write_figures([figure(1, 2023), {**figure(2, 2024), **change}])
    with pytest.raises(LayoutError, match=message):
        build.build()
    assert config.DUCKDB_PATH.read_bytes() == before


def test_unknown_university_in_the_table_of_figures_stops_the_build(project, site):
    collect(site)
    write_figures([figure(1, 2023, university_id="nowhere")])
    with pytest.raises(RuntimeError, match="references"):
        build.build()


def test_new_name_in_the_register_stops_the_build(project, site):
    site.entries = [ENTRY, ("a2", "New University", "Նոր համալսարան", *ENTRY[3:])]
    collect(site)
    with pytest.raises(LayoutError, match="aliases.csv"):
        build.build()


def test_interrupted_translation_keeps_the_finished_part(project, site, monkeypatch):
    collect(site)
    build.build()
    monkeypatch.setattr(config, "LM_STUDIO_WORKERS", 1)
    answers = iter([{"hy": "Անվանում", "en": "Label", "ru": "Название"}] * 2)

    def ask(text, source, target):
        try:
            return next(answers)[target]
        except StopIteration:
            raise requests.ConnectionError from None

    with pytest.raises(RuntimeError, match="LM Studio does not answer"):
        translations.translate(ask=ask)
    finished = [record for record in translations.read_csv("labels.csv").values() if record["method"]]
    assert finished

import pytest
import requests
from conftest import ENTRY, FILE_URL, figure, register_card, write_figures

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

    with pytest.raises(FileExistsError):
        snapshot.decompress_database()
    snapshot.clean()
    snapshot.decompress_database()
    assert build.sha256_file(config.DUCKDB_PATH) == manifest["database"]["sha256"]

    snapshot.clean()
    release.download(get=lambda url, **kwargs: Asset((config.RELEASE_DIR / url.rsplit("/", 1)[1]).read_bytes()))
    assert build.sha256_file(config.DUCKDB_PATH) == manifest["database"]["sha256"]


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
    assert {path.suffix for path in config.FILES_DIR.iterdir()} == {".json"}
    assert len(list(config.FILES_DIR.iterdir())) == 4


def test_empty_page_does_not_erase_the_catalogue(project, site):
    collect(site)
    site.files.clear()
    with pytest.raises(RuntimeError, match="previous catalogue is kept"):
        catalog.crawl(site)
    assert len(read_json(config.CATALOG_DIR / "documents.json")) == 5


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

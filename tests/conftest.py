"""Synthetic sources: the whole pipeline runs in a temporary directory without the network."""

import csv
import io
import json
import zipfile
from pathlib import Path

import duckdb
import pytest

from arm_universities import config
from arm_universities.collectors import CORDIS_ORGANISATION, CORDIS_PROJECT
from arm_universities.parsers import factsheet, figures

PAGE_URL = "https://example.test/reports/"
FILE_URL = "https://example.test/files/հաշվետվություն 2024.pdf"
REGISTER_URL = "https://register.anqa.am/Accreditations?type=Institutional&institutionType=0"
ROR_URL, OPENALEX_URL, CORDIS_URL = "https://ror.test/?q=AM", "https://openalex.test/", "https://cordis.test/projects.zip"
PAGE_TEXT = "Ուսանողների թիվը 2023-2024 2024-2025 Երևան 700 1 720 Ընդամենը 800 830"
ENTRY = ("a1", "Yerevan State University", "Երևանի պետական համալսարան", "Positive", "01 October 2024", "30 September 2030")


def table_row(*values) -> str:
    return "<tr>" + "".join(f"<td>{value}</td>" for value in values) + "</tr>"


def register_page(entries, lang: str) -> bytes:
    rows = [table_row(f"<a href='/Accreditations/Details?Id={key}'></a>", hy if lang == "hy" else en, "", "Հավատարմագրված" if lang == "hy" else decision,
                      start, end, "01 January 0001") for key, en, hy, decision, start, end in entries]
    return f"<table>{''.join(rows)}</table>".encode()


def register_card(revocation: str = "", expert: str = "Anna Example") -> bytes:
    rows = [("Accreditation type", "Institutional"), ("Registration date", "01 October 2024"), ("Accreditation report number", "№ 7"),
            ("Revocation number of the accreditation certificate", revocation), ("Expert group", expert)]
    return f"<table>{''.join(table_row(*row) for row in rows)}</table>".encode()


def cordis_archive() -> bytes:
    organisations = [
        {"projectID": "1", "organisationID": "9", "vatNumber": "AM01506928", "name": "YSU", "country": "AM", "role": "participant",
         "ecContribution": "100,5", "netEcContribution": "90,5", "endOfParticipation": "false"},
        {"projectID": "1", "organisationID": "8", "vatNumber": "AM11111111", "name": "INSTITUTE", "country": "AM", "role": "participant",
         "ecContribution": "", "netEcContribution": "", "endOfParticipation": "true"},
        {"projectID": "1", "organisationID": "7", "vatNumber": "FR1", "name": "OTHER", "country": "FR", "role": "coordinator",
         "ecContribution": "5", "netEcContribution": "5", "endOfParticipation": "false"}]
    projects = [{"id": "1", "title": "Data of universities", "frameworkProgramme": "HORIZON", "startDate": "2024-01-01", "endDate": "2026-12-31",
                 "ecMaxContribution": "1000"}, {"id": "2", "title": "Elsewhere", "frameworkProgramme": "HORIZON"}]
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as package:
        for name, fields, rows in (("organization.csv", CORDIS_ORGANISATION, organisations), ("project.csv", CORDIS_PROJECT, projects)):
            text = io.StringIO()
            writer = csv.DictWriter(text, fields, delimiter=";", restval="")
            writer.writeheader()
            writer.writerows(rows)
            package.writestr(name, "\ufeff" + text.getvalue())
    return stream.getvalue()


class Response:
    def __init__(self, content=b"", status_code=200, headers=None):
        self.content, self.status_code, self.headers = content, status_code, headers or {}

    def json(self):
        return json.loads(self.content)


class FakeSite:
    """Stands in for http.Client; answers 304 when the ETag is current."""

    def __init__(self):
        self.files = {FILE_URL: b"%PDF one"}
        self.entries, self.card = [ENTRY], register_card()
        self.works, self.requests, self.request_time = 10, [], 0

    def get(self, url, etag=None, last_modified=None, headers=None, **kwargs):
        self.requests.append(url)
        self.request_time += 1
        if url == PAGE_URL:
            links = "".join(f'<li><a href="{address}">Տարեկան հաշվետվություն</a></li>' for address in self.files)
            return Response(f'<html><title>Հաշվետվություններ</title><a href="/other.pdf">Այլ</a>{links}</html>'.encode())
        if url.startswith(REGISTER_URL):
            return Response(register_page(self.entries, "hy" if headers else "en"))  # every page number answers with the last page
        if "Details?Id=" in url:
            return Response(self.card)
        if url.startswith(ROR_URL):
            return Response(json.dumps({"number_of_results": 1, "time_taken": self.request_time, "items": [
                {"id": "https://ror.org/00s8vne50", "established": 1919, "links": [{"type": "website", "value": "https://www.ysu.am"}]}]}).encode())
        if url == OPENALEX_URL:
            return Response(json.dumps({"meta": {"count": 1, "db_response_time_ms": self.request_time}, "results": [
                {"id": "https://openalex.org/I196551433", "counts_by_year": [
                    {"year": 2023, "works_count": self.works, "oa_works_count": 4, "cited_by_count": 7}]}]}).encode())
        if url == CORDIS_URL:
            return Response(cordis_archive())
        content = self.files[url]
        current = f'"{hash(content)}"'
        return Response(status_code=304) if etag == current else Response(content, headers={"ETag": current})


@pytest.fixture
def site():
    return FakeSite()


FIGURE_FIELDS = ("document", "page", "quote", "position", "number_format", "university_id", "indicator_id", "scope", "education_level", "study_form",
                 "sex", "citizenship", "period_type", "period_start", "period_end", "is_approximate", "note")


def write_figures(rows) -> None:
    with (config.REFERENCE_DIR / "report_figures.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, FIGURE_FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def figure(position: int, year: int, **changes) -> dict:
    return {"document": "հաշվետվություն 2024.pdf", "page": 1, "quote": "Ընդամենը 800 830", "position": position, "university_id": "ysu",
            "indicator_id": "students", "scope": "whole", "education_level": "all", "study_form": "all", "sex": "all", "citizenship": "all",
            "period_type": "academic_year", "period_start": f"{year}-09-01", "period_end": f"{year + 1}-08-31", "is_approximate": "false", **changes}


@pytest.fixture
def project(tmp_path, monkeypatch):
    """The paths of config moved to a temporary directory; code, SQL and the reference tables stay those of the repository."""
    root = config.ROOT
    reference = {path.name: path.read_bytes() for path in config.REFERENCE_DIR.glob("*.csv")}
    for name, value in list(vars(config).items()):
        if isinstance(value, Path) and name != "SQL_DIR":
            monkeypatch.setattr(config, name, tmp_path / value.relative_to(root))
    monkeypatch.setattr(config, "PAGES", ({"page_id": "reports", "lang": "hy", "url": PAGE_URL, "kind": "report", "publisher": "University",
                                           "pattern": "տարեկան հաշվետվություն"},))
    common = {"ext": "json", "lang": "en", "publisher": "Publisher"}
    monkeypatch.setattr(config, "DOCUMENTS", tuple(
        {**common, "url": url, "kind": kind, "original_filename": f"{kind}.json", "title": f"Source {kind}"}
        for url, kind in ((REGISTER_URL, "register"), (ROR_URL, "ror"), (OPENALEX_URL, "openalex"), (CORDIS_URL, "cordis"))))
    for module in (figures, factsheet):
        monkeypatch.setattr(module, "pdf_text", lambda path, page: PAGE_TEXT)
    config.REFERENCE_DIR.mkdir(parents=True)
    for name, content in reference.items():
        (config.REFERENCE_DIR / name).write_bytes(content)
    write_figures([figure(1, 2023), figure(2, 2024)])
    for readme in ("README.md", "README.hy.md", "README.ru.md"):
        (tmp_path / readme).write_text("<!-- stats:start -->\n<!-- stats:end -->\n", encoding="utf-8")
    return tmp_path


@pytest.fixture(scope="session")
def database():
    """The real database of the repository, when it is built."""
    if not config.DUCKDB_PATH.exists():
        pytest.skip(f"{config.DUCKDB_PATH.name} is not built")
    connection = duckdb.connect(str(config.DUCKDB_PATH), read_only=True)
    yield connection
    connection.close()

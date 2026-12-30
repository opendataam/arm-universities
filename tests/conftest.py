"""Synthetic sources: the whole pipeline runs in a temporary directory without the network."""

import csv
import io
import json
import zipfile
from pathlib import Path

import duckdb
import pytest

from arm_universities import config
from arm_universities.collectors import CORDIS_ORGANISATION, CORDIS_PROJECT, ERASMUS_COORDINATOR, ERASMUS_GRANT, ERASMUS_PROJECT
from arm_universities.parsers import factsheet, figures
from arm_universities.parsers.contracts import CONTRACT, PURPOSE

PAGE_URL = "https://example.test/reports/"
FILE_URL = "https://example.test/files/հաշվետվություն 2024.pdf"
REGISTER_URL = "https://register.anqa.am/Accreditations?type=Institutional&institutionType=0"
ROR_URL, OPENALEX_URL, CORDIS_URL = "https://ror.test/?q=AM", "https://openalex.test/", "https://cordis.test/projects.zip"
ERASMUS_URL = "https://erasmus.test/projects-lists"
DECREE_URL, EGOV_URL = "https://decrees.test/1", "https://budget.test/parquet.zip"
DECREE_TITLE = "ԲԱԿԱԼԱՎՐԻ ԿՐԹԱԿԱՆ ԾՐԱԳՐԵՐՈՎ 2026-2027 ՈՒՍՈՒՄՆԱԿԱՆ ՏԱՐՎԱ ԸՆԴՈՒՆԵԼՈՒԹՅԱՆ ՏԵՂԵՐԸ"
DECREE_ROWS = (("Դասիչը", "Մասնագիտությունը", "Պետության կողմից ֆինանսավորվող տեղերը", "այդ թվում՝ նպատակային"),
               ("1. Երևանի պետական համալսարան", "", "12", "2"), ("061101.00.6", "Ինֆորմատիկա", "7", ""), ("", "061101.01.6 Ինֆորմատիկա", "7", ""),
               ("023101.00.6", "Թարգմանչական գործ", "5", "2"), ("", "023101.01.6 Թարգմանչական գործ (ըստ լեզուների)", "", ""),
               ("", "անգլերեն", "3", "2"), ("", "չինարեն", "2", ""), ("2. Երևանի պետական համալսարանի Իջևանի մասնաճյուղ", "", "4", ""), ("011301.00.6", "Մանկավարժություն", "4", ""),
               ("Ընդամենը", "", "16", "2"))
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


def erasmus_list(*projects, partners: int = 2) -> bytes:
    """A list of Erasmus+ projects as published: one line for a project, six columns for every organisation. Organisations: name, country."""
    header = ["Programme", *ERASMUS_PROJECT, f"{ERASMUS_GRANT} (This amount is indicative.)", *ERASMUS_COORDINATOR.values(), "Coordinator's address",
              *(f"Partner {number} {field}" for number in range(1, partners + 1)
                for field in ("name", "organisation type", "address", "region", "country", "website"))]
    text = io.StringIO()
    writer = csv.DictWriter(text, header, restval="")
    writer.writeheader()
    for number, (coordinator, *others) in projects:
        row = {"Programme": "Erasmus+", "Project Identifier": number, "Key Action": "Cooperation", "Action Type": "Capacity Building in higher education",
               "Call year": "2023", "Project Title": "Partnership of universities", "Project Status": "ongoing", header[len(ERASMUS_PROJECT) + 1]: "800000.50",
               "Participating countries": ",".join(dict.fromkeys(country for _, country in (coordinator, *others))),
               "Coordinating organisation name": coordinator[0], "Coordinator's country": coordinator[1], "Coordinator's address": "Secret street 1"}
        for index, (name, country) in enumerate(others, 1):
            row |= {f"Partner {index} name": name, f"Partner {index} country": country, f"Partner {index} address": "Secret street 2"}
        writer.writerow(row)
    return text.getvalue().encode("utf-8")


ERASMUS_LISTS = {
    "ErasmusPlus_KA1_2023_Mobility": erasmus_list(("A-1", (("Lycée", "FR"), ("YEREVANI PETAKAN HAMALSARAN", "AM")))),
    "ErasmusPlus_KA2_2021-2027_Partnerships": erasmus_list(
        ("B-1", (("YEREVAN STATE UNIVERSITY", "AM"), ("Universität", "DE"), ("Youth Centre", "AM"))), ("B-2", (("Elsewhere", "PL"),)))}


def decree(rows=DECREE_ROWS, title: str = DECREE_TITLE) -> bytes:
    return f"<html><title>{title}</title><p>Հավելված</p><table>{''.join(table_row(*row) for row in rows)}</table></html>".encode()


def egov_archive(folder: Path) -> bytes:
    """Two contracts with universities and one with somebody else, as in the release of arm-egov-budget."""
    common = {"budget_year": 2024, "contract_group_id": "5", "paid_value": 50.5, "start_date": "2024-01-01", "end_date": "2024-12-25",
              "snapshot_date": "2024-12-20"}
    contracts = [{**common, "contract_number": str(number), "contract_value": 100.5, "beneficiary_name_hy": name, "row_num": number}
                 for number, name in enumerate(("«Երևանի պետական համալս արան»  հիմնադրամ", "Նոր համալսարան ՍՊԸ", "Խանութ ՍՊԸ"), 1)]
    contracts.append({**contracts[0], "budget_year": 2023, "snapshot_date": "2023-03-29"})  # the budget of 2023 is of another day
    common = {"contract_group_id": "5", "snapshot_date": "2024-12-20"}
    purposes = [{**common, "budget_year": year, "group_code": "9", "subgroup_code": "2", "group_name_hy": "Հանրակրթություն",
                 "group_name_en": "General education", "group_name_ru": "Общее образование"} for year in (2023, 2024)]
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as package, duckdb.connect() as connection:
        for name, fields, rows in (("v_procurement_contract", (*CONTRACT, "row_num"), contracts), ("v_budget_allocation", (*PURPOSE, *common, "budget_year"), purposes)):
            types = {"budget_year": "INTEGER", "row_num": "INTEGER", **{field: "DOUBLE" for field in fields if field.endswith("_value")},
                     **{field: "DATE" for field in fields if field.endswith("_date")}}
            columns = ", ".join(f"{field} {types.get(field, 'VARCHAR')}" for field in fields)
            connection.execute(f"CREATE TABLE {name} ({columns})")
            connection.executemany(f"INSERT INTO {name} VALUES ({', '.join('?' * len(fields))})", [[row.get(field) for field in fields] for row in rows])
            path = folder / f"{name}.parquet"
            connection.execute(f"COPY {name} TO '{path.as_posix()}' (FORMAT parquet)")
            package.write(path, f"data/parquet/{name}.parquet")
    return stream.getvalue()


class Response:
    def __init__(self, content=b"", status_code=200, headers=None):
        self.content, self.status_code, self.headers = content, status_code, headers or {}

    def json(self):
        return json.loads(self.content)


class FakeSite:
    """Stands in for http.Client; answers 304 when the ETag is current."""

    def __init__(self, folder: Path):
        self.decree, self.egov = decree(), egov_archive(folder)
        self.files = {FILE_URL: b"%PDF one"}
        self.entries, self.card = [ENTRY], register_card()
        self.works, self.requests, self.request_time = 10, [], 0
        self.erasmus, self.erasmus_day = dict(ERASMUS_LISTS), "2026-12-23"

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
        if url == ERASMUS_URL:
            return Response("".join(f'<a href="https://erasmus.test/{number}/{name}_Projects_Overview_{self.erasmus_day}.{ext}">list</a>'
                                    for number, name in enumerate(self.erasmus) for ext in ("xls", "csv")).encode())
        if url.startswith("https://erasmus.test/"):
            return Response(self.erasmus[url.rsplit("/", 1)[1].split("_Projects_Overview_")[0]])
        if url in (DECREE_URL, EGOV_URL):
            return Response(self.decree if url == DECREE_URL else self.egov)
        content = self.files[url]
        current = f'"{hash(content)}"'
        return Response(status_code=304) if etag == current else Response(content, headers={"ETag": current})


@pytest.fixture
def site(tmp_path_factory):
    return FakeSite(tmp_path_factory.mktemp("egov"))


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
        {**common, "url": url, "kind": kind, "original_filename": f"{kind}.json", "title": f"Source {kind}", "ext": "html" if kind == "decree" else "json"}
        for url, kind in ((REGISTER_URL, "register"), (ROR_URL, "ror"), (OPENALEX_URL, "openalex"), (CORDIS_URL, "cordis"), (ERASMUS_URL, "erasmus"),
                          (DECREE_URL, "decree"), (EGOV_URL, "egov"))))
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

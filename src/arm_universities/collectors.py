"""Sources that are not one file: registers, interfaces for programs, large archives.

Each collector returns the bytes of one JSON file with the published values as they are. What changes with every answer
(time of the request, advice of the service) is left out, so an unchanged source gives an identical file.
"""

import csv
import io
import json
import re
import tempfile
import zipfile
from datetime import date

import duckdb
from lxml import html

from .parsers import contracts
from .parsers.common import name_key, read_reference
from .utils import clean_text

HY_COOKIE = {"Cookie": ".AspNetCore.Culture=c%3Dhy-AM%7Cuic%3Dhy-AM"}
REGISTER_COLUMNS = ("name", "programme", "decision", "valid_from", "valid_to", "next_accreditation")
# Fields of a register card. The members of the expert panel and the contacts on the same page are not stored.
CARD_FIELDS = {
    "Name of the accreditation agency country": "agency", "Accreditation type": "accreditation_type",
    "Accreditation report number": "report_no", "Registration date": "registration_date", "Decision document number": "decision_no",
    "Decision document date": "decision_date", "ESCS Minister order number": "order_no", "ESCS Minister order date": "order_date",
    "Revocation number of the accreditation certificate": "revocation_no",
}
CORDIS_PROJECT = ("id", "acronym", "status", "title", "startDate", "endDate", "totalCost", "ecMaxContribution", "legalBasis", "topics",
                  "ecSignatureDate", "frameworkProgramme", "fundingScheme", "contentUpdateDate")
CORDIS_ORGANISATION = ("projectID", "projectAcronym", "organisationID", "vatNumber", "name", "shortName", "activityType", "city", "country",
                       "role", "ecContribution", "netEcContribution", "totalCost", "endOfParticipation")
ERASMUS_LIST = r"https?://[^\s\"'<>&]+/([^/\s\"'<>&]+)_Projects_Overview_\d{4}-\d\d-\d\d\.csv"
ERASMUS_PROJECT = {
    "Project Identifier": "id", "Key Action": "key_action", "Action Type": "action_type", "Call year": "call_year", "Project Title": "title",
    "Topics": "topics", "Project Status": "status", "Participating countries": "countries", "Results Platform Project Card": "url",
}
ERASMUS_GRANT = "EU Grant award in euros"  # the title of the column goes on with a remark
# Columns of an organisation; its address and site are contact details and are not stored.
ERASMUS_ORGANISATION = {"name": "{} name", "type": "{} organisation type", "region": "{} region", "country": "{} country"}
ERASMUS_COORDINATOR = {"name": "Coordinating organisation name", "type": "Coordinating organisation type", "region": "Coordinator's region",
                       "country": "Coordinator's country"}


def to_json(value) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=1) + "\n").encode("utf-8")


def cells(row) -> list[str | None]:
    return [clean_text(cell.text_content()) for cell in row.xpath("./td")]


def register_rows(raw: bytes) -> dict[str, dict]:
    tree = html.fromstring(raw.decode("utf-8", errors="replace"))
    result = {}
    for row in tree.xpath("//tr[td]"):
        address = row.xpath(".//a[contains(@href, 'Details?Id=')]/@href")
        if not address:
            continue
        values = cells(row)[1:]
        if len(values) != len(REGISTER_COLUMNS):
            raise ValueError(f"The register has {len(values)} columns instead of {len(REGISTER_COLUMNS)}")
        result[address[0].split("Id=")[1]] = dict(zip(REGISTER_COLUMNS, values))
    return result


def register_card(raw: bytes) -> dict:
    tree = html.fromstring(raw.decode("utf-8", errors="replace"))
    result = {}
    for row in tree.xpath("//tr[count(td)=2]"):
        label, value = cells(row)
        if label in CARD_FIELDS:
            result[CARD_FIELDS[label]] = value
    if not {"accreditation_type", "revocation_no"} <= set(result):
        raise ValueError(f"Unknown layout of a register card: {sorted(result)}")
    return result


def collect_register(client, document: dict) -> bytes:
    """All pages of the list in English and Armenian, and the card of every entry."""
    lists = {}
    for lang, headers in (("en", None), ("hy", HY_COOKIE)):
        found, page = {}, 1
        while True:
            rows = register_rows(client.get(f"{document['url']}&page={page}", headers=headers).content)
            # The register answers a page after the last one with the last page again.
            if not set(rows) - set(found):
                break
            found |= rows
            page += 1
        lists[lang] = found
    if not lists["en"] or set(lists["en"]) != set(lists["hy"]):
        raise ValueError("The English and the Armenian lists of the register differ")
    return to_json([
        {"id": key, "en": lists["en"][key], "hy": lists["hy"][key],
         "card": register_card(client.get(f"https://register.anqa.am/Accreditations/Details?Id={key}").content)}
        for key in sorted(lists["en"])])


def collect_ror(client, document: dict) -> bytes:
    """The pages of the answer have no fixed order: an entry may come twice and another one not at all."""
    items, page, seen = {}, 1, 0
    while True:
        answer = client.get(f"{document['url']}&page={page}").json()
        items |= {item["id"]: item for item in answer["items"]}
        seen += len(answer["items"])
        if not answer["items"] or seen >= answer["number_of_results"]:
            break
        page += 1
    for row in read_reference("universities.csv"):
        address = f"https://ror.org/{row['ror_id']}"
        if row["ror_id"] and address not in items and len(items) < answer["number_of_results"]:
            items[address] = client.get(f"https://api.ror.org/v2/organizations/{row['ror_id']}").json()
    if len(items) != answer["number_of_results"]:
        raise ValueError(f"ROR announces {answer['number_of_results']} organisations and gives {len(items)}")
    return to_json([items[key] for key in sorted(items)])


def collect_openalex(client, document: dict) -> bytes:
    answer = client.get(document["url"]).json()
    if answer["meta"]["count"] > len(answer["results"]):
        raise ValueError("OpenAlex has more institutions than one page of the answer")
    fields = ("id", "ror", "display_name", "type", "works_count", "cited_by_count", "summary_stats", "counts_by_year")
    return to_json(sorted(({field: item.get(field) for field in fields} for item in answer["results"]), key=lambda item: item["id"]))


def cordis_extract(archive: bytes, country: str = "AM") -> dict:
    """Participants from one country and their projects. The archive with all countries is not kept."""
    def table(name):
        return csv.DictReader(io.TextIOWrapper(package.open(name), encoding="utf-8-sig", newline=""), delimiter=";")

    with zipfile.ZipFile(io.BytesIO(archive)) as package:
        organisations = [{field: row[field] for field in CORDIS_ORGANISATION} for row in table("organization.csv") if row["country"] == country]
        wanted = {row["projectID"] for row in organisations}
        projects = [{field: row.get(field) for field in CORDIS_PROJECT} for row in table("project.csv") if row["id"] in wanted]
    if not organisations or {row["id"] for row in projects} != wanted:
        raise ValueError("CORDIS: participants without a project")
    return {"projects": sorted(projects, key=lambda row: row["id"]),
            "organisations": sorted(organisations, key=lambda row: (row["projectID"], row["organisationID"], row["role"]))}


def collect_cordis(client, document: dict) -> bytes:
    return to_json(cordis_extract(client.get(document["url"]).content))


def erasmus_extract(raw: bytes, name: str, country: str = "AM") -> list[dict]:
    """Projects of one list with the participants from one country. A project takes one line, every participant takes six columns of it."""
    csv.field_size_limit(10_000_000)  # the summaries of the projects are long
    reader = csv.reader(io.TextIOWrapper(io.BytesIO(raw), encoding="utf-8-sig", newline=""))
    header = next(reader, [])
    number = {title: index for index, title in enumerate(header)}
    grant = [index for title, index in number.items() if title.startswith(ERASMUS_GRANT)]
    partners = [title.removesuffix(" name") for title in header if re.fullmatch(r"Partner \d+ name", title)]
    organisations = [("coordinator", ERASMUS_COORDINATOR)] + [
        ("partner", {field: title.format(partner) for field, title in ERASMUS_ORGANISATION.items()}) for partner in partners]
    needed = {*ERASMUS_PROJECT, *(title for _, titles in organisations for title in titles.values())}
    if not partners or len(grant) != 1 or not needed <= set(number):
        # The site answers with a page and HTTP 200 while the service is closed.
        raise ValueError(f"{name} is not a list of Erasmus+ projects: it begins with {raw[:40]!r}")
    result = []
    for row in reader:
        if len(row) != len(header):
            raise ValueError(f"{name}, line {reader.line_num}: {len(row)} columns instead of {len(header)}")
        found = []
        for role, titles in organisations:
            record = {field: clean_text(row[number[title]]) for field, title in titles.items()}
            if record["country"] and not re.fullmatch("[A-Z]{2}", record["country"]):
                raise ValueError(f"{name}, line {reader.line_num}: not a code of a country: {record['country']!r}")
            if record.pop("country") == country:
                found.append({"role": role, **record})
        project = {field: clean_text(row[number[title]]) for title, field in ERASMUS_PROJECT.items()}
        # A list has no more than a hundred partners of a project: the country may be named without its participant.
        if found or country in (project["countries"] or "").split(","):
            result.append({"list": name, **project, "grant": clean_text(row[grant[0]]), "organisations": found})
    return result


def collect_erasmus(client, document: dict) -> bytes:
    """All lists of the page: by key action, for mobility also by year. A list of a new year is found without a change of the code."""
    page = client.get(document["url"]).content.decode("utf-8", errors="replace")
    lists = {match[1]: match[0] for match in re.finditer(ERASMUS_LIST, page)}
    if not lists:
        raise ValueError("The page has no lists of Erasmus+ projects")
    projects = {}
    for name in sorted(lists):
        for project in erasmus_extract(client.get(lists[name]).content, name):
            if project["id"] in projects:
                raise ValueError(f"Erasmus+: the project {project['id']} is in {projects[project['id']]['list']} and in {name}")
            projects[project["id"]] = project
    if not projects:
        raise ValueError("The lists of Erasmus+ have no projects with participants from Armenia")
    return to_json([projects[key] for key in sorted(projects)])


def university_names(source: str) -> dict[str, str]:
    return {name_key(row["name_source"]): row["university_id"] for row in read_reference("aliases.csv") if row["source"] == source}


def egov_extract(archive: bytes) -> list[dict]:
    """Contracts with universities and the lines of the budget that pay for them, from the release of arm-egov-budget.

    The numbers of the lines hold only within one day: in 2020 the contracts and the budget were published as of different days
    and the same numbers mean other lines, so those contracts stay without a line.
    """
    names = ("v_procurement_contract", "v_budget_allocation")
    universities = university_names("egov")
    with zipfile.ZipFile(io.BytesIO(archive)) as package, tempfile.TemporaryDirectory() as folder, duckdb.connect() as connection:
        tables = [package.extract(member, folder) for name in names for member in package.namelist() if member.endswith(f"/{name}.parquet")]
        fields = [f"c.{field}" for field in contracts.CONTRACT] + [f"b.{field}" for field in contracts.PURPOSE]
        rows = connection.execute(f"""SELECT {", ".join(fields)} FROM read_parquet(?) c
            LEFT JOIN read_parquet(?) b USING (budget_year, contract_group_id, snapshot_date) ORDER BY c.budget_year, c.contract_number, c.row_num""", tables).fetchall()
    result = [dict(zip(contracts.CONTRACT + contracts.PURPOSE, row)) for row in rows]
    result = [record for record in result if contracts.wanted(record["beneficiary_name_hy"], universities)]
    if not result:
        raise ValueError("The archive has no contracts with universities")
    return [{field: value.isoformat() if isinstance(value, date) else value for field, value in record.items()} for record in result]


def collect_egov(client, document: dict) -> bytes:
    return to_json(egov_extract(client.get(document["url"]).content))


COLLECTORS = {"egov": collect_egov, "register": collect_register, "ror": collect_ror, "openalex": collect_openalex, "cordis": collect_cordis,
              "erasmus": collect_erasmus}


def link_matches(pattern: str, url: str, title: str | None) -> bool:
    return bool(re.search(pattern, url, re.IGNORECASE) or re.search(pattern, title or "", re.IGNORECASE))

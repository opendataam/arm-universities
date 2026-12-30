"""Publications (OpenAlex), identifiers (ROR) and European projects (CORDIS, Erasmus+)."""

from .common import LayoutError, name_key

WORKS = {"works_count": "works", "oa_works_count": "works_open_access", "cited_by_count": "citations"}


def openalex_observations(items: list[dict], universities: dict[str, str]) -> list[dict]:
    result = []
    for item in items:
        key = item["id"].rsplit("/", 1)[-1]
        if key not in universities:
            continue
        for year in item["counts_by_year"]:
            for field, indicator in WORKS.items():
                result.append({"university_id": universities[key], "indicator_id": indicator, "scope": "whole", "education_level": "all",
                               "period_type": "year", "period_start": f"{year['year']}-01-01", "period_end": f"{year['year']}-12-31",
                               "value": year[field], "locator": f"{key}/{year['year']}/{field}"})
    return result


def ror_details(items: list[dict]) -> dict[str, dict]:
    result = {}
    for item in items:
        website = next((link["value"] for link in item["links"] if link["type"] == "website"), None)
        result[item["id"].rsplit("/", 1)[-1]] = {"founded_year": item.get("established"), "website": website}
    return result


def amount(text: str | None) -> float | None:
    """CORDIS writes decimals with a point in one archive and with a comma in the other."""
    if not text:
        return None
    try:
        return float(text.replace(",", "."))
    except ValueError as error:
        raise LayoutError(f"Not an amount: {text!r}") from error


def cordis_records(data: dict, by_tax_id: dict[str, str], aliases: dict[str, str]) -> tuple[list[dict], list[dict]]:
    projects = [{
        "project_id": row["id"], "programme": row["frameworkProgramme"], "acronym": row["acronym"], "title_source": row["title"],
        "status": row["status"], "start_date": row["startDate"] or None, "end_date": row["endDate"] or None,
        "total_cost_eur": amount(row["totalCost"]), "ec_contribution_eur": amount(row["ecMaxContribution"]), "funding_scheme": row["fundingScheme"],
        "topic": row["topics"]} for row in data["projects"]]
    participants = [{
        "project_id": row["projectID"], "organisation_id": row["organisationID"], "row_no": number, "name_source": row["name"],
        "university_id": by_tax_id.get(row["vatNumber"].removeprefix("AM")) or aliases.get(row["name"]),
        "tax_id": row["vatNumber"].removeprefix("AM") or None, "activity_type": row["activityType"], "city_source": row["city"] or None,
        "role": row["role"], "ec_contribution_eur": amount(row["ecContribution"]), "net_ec_contribution_eur": amount(row["netEcContribution"]),
        "total_cost_eur": amount(row["totalCost"]),
        "has_left": row["endOfParticipation"].casefold() == "true"} for number, row in enumerate(data["organisations"], 1)]
    return projects, participants


def erasmus_records(data: list[dict], universities: dict[str, str]) -> tuple[list[dict], list[dict]]:
    """The lists have no identifiers of organisations: a university is recognised only by its whole name (see aliases.csv)."""
    projects, participants = [], []
    for row in data:
        if not (row["call_year"] or "").isdigit():
            raise LayoutError(f"Erasmus+, project {row['id']}: not a year: {row['call_year']!r}")
        projects.append({
            "project_id": row["id"], "key_action": row["key_action"], "action_type": row["action_type"], "call_year": int(row["call_year"]),
            "title_source": row["title"], "status": row["status"], "grant_eur": amount(row["grant"]), "countries_source": row["countries"],
            "topics": row["topics"], "url": row["url"], "source_list": row["list"]})
        for organisation in row["organisations"]:
            if not organisation["name"]:
                raise LayoutError(f"Erasmus+, project {row['id']}: a participant without a name")
            participants.append({
                "project_id": row["id"], "row_no": len(participants) + 1, "name_source": organisation["name"],
                "university_id": universities.get(name_key(organisation["name"])), "organisation_type": organisation["type"],
                "region_source": organisation["region"], "role": organisation["role"]})
    return projects, participants

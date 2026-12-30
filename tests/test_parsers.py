import json

import pytest
from conftest import DECREE_ROWS, decree, erasmus_list

from arm_universities.catalog import document_title
from arm_universities.collectors import collect_ror, erasmus_extract, link_matches, register_card, register_rows
from arm_universities.parsers import accreditation, factsheet, places, science
from arm_universities.parsers.common import LayoutError, name_key, numbers

GROUP = "Male-{0}; Female-{1} RoA citizens-{2} (5)1; Non-RoA citizens –{3} "


def factsheet_text(students=(100, 40, 60, 90, 10)) -> str:
    def block(name, values):
        return f"{name}-{values[0]} " + GROUP.format(*values[1:])
    small = (10, 4, 6, 9, 1)
    admissions = "".join(f"{level} " + "".join(block(name, small) for name in ("Applicants", "Admits", "Enrollees")) for level in ("Undergraduate", "Graduate"))
    return ("American University of Armenia 2024-2025 Factsheet 2024 Fall Enrollment " + block("Undergraduate", students) + block("Graduate", small)
            + block("Certificate", small) + "Student-faculty ratio -14.9:1 2024-2025 Admissions " + admissions
            + "Students receiving some form of tuition support–5 Number of graduate degrees (and certificates) granted Between July 1, 2024 and June 30, "
              "2025-74 (45) Total number of degrees granted-48632(484) Number of undergraduate degrees granted Between July 1, 2024 and June 30, 2025-385 "
            + block("AUA faculty", small) + block("AUA staff", small))


def test_factsheet():
    records = factsheet.parse_text(factsheet_text())
    find = {(r["indicator_id"], r["education_level"], r.get("sex"), r.get("citizenship")): r["value"] for r in records}
    assert find["students", "bachelor", None, None] == 100
    assert find["students", "bachelor", "female", None] == 60
    assert find["students", "bachelor", None, "foreign"] == 10
    assert (find["graduates", "master", None, None], find["graduates", "certificate", None, None], find["graduates", "bachelor", None, None]) == (74, 45, 385)
    assert {r["period_start"] for r in records if r["indicator_id"] == "graduates"} == {"2024-07-01"}
    assert len({r["locator"] for r in records}) == len(records)


@pytest.mark.parametrize("old, new", [("Fall Enrollment", "Fall"), ("Enrollees", "Accepted"), ("AUA staff", "Employees"), ("2024-2025", "2023-2024")])
def test_changed_factsheet_is_an_error(old, new):
    with pytest.raises(LayoutError):
        factsheet.parse_text(factsheet_text().replace(old, new))


def test_numbers_of_a_quote():
    assert numbers("Ընդամենը 834 864 955") == [834, 864, 955]
    assert numbers("Ընդամենը 20 113 11 154 78 897", "space") == [20113, 11154, 78897]
    assert numbers("from 1,100 in 2019", "comma") == [1100, 2019]


def test_register_dates():
    assert accreditation.parse_date("30 October 2026") == "2026-10-30"
    assert accreditation.parse_date("01 January 0001") is None
    with pytest.raises(LayoutError):
        accreditation.parse_date("soon")


@pytest.mark.parametrize("change", [{"name": "New University"}, {"decision": "Maybe"}])
def test_unknown_university_or_decision_is_an_error(change):
    row = {"id": "1", "en": {"name": "Known", "programme": None, "decision": "Positive", "valid_from": None, "valid_to": None, "next_accreditation": None,
                             **change}, "hy": {"name": "Հայտնի", "decision": "Հավատարմագրված"}, "card": {"accreditation_type": "Institutional"}}
    with pytest.raises(LayoutError):
        accreditation.parse([row], {"Known": "known"})


def test_register_card_leaves_out_the_experts():
    card = "<table><tr><td>Accreditation type</td><td>Institutional</td></tr><tr><td>Expert group</td><td>Anna Example</td></tr>" \
           "<tr><td>Revocation number of the accreditation certificate</td><td></td></tr></table>"
    assert register_card(card.encode()) == {"accreditation_type": "Institutional", "revocation_no": None}
    with pytest.raises(ValueError, match="Unknown layout"):
        register_card(b"<table><tr><td>Something</td><td>else</td></tr></table>")


def test_new_column_of_the_register_is_an_error():
    with pytest.raises(ValueError, match="columns"):
        register_rows(b"<table><tr><td><a href='/Accreditations/Details?Id=1'></a></td><td>Name</td></tr></table>")


def test_amounts_of_both_archives():
    assert (science.amount("1000,5"), science.amount("1000.5"), science.amount("")) == (1000.5, 1000.5, None)


def test_links_are_chosen_by_name_or_text():
    assert link_matches(r"factsheet[^/]*eng", "2024-Factsheet.ENG_.pdf", "ENG")
    assert not link_matches(r"factsheet[^/]*eng", "2024-Factsheet.ARM_.pdf", "ՀԱՅ")


class RorPages:
    """Two pages that repeat one entry and lose another."""

    def __init__(self, total, lost):
        self.total, self.lost = total, lost

    def get(self, url):
        pages = {"1": ["a", "b"], "2": ["a"]}
        answer = {"id": self.lost} if "organizations/" in url else {
            "number_of_results": self.total, "items": [{"id": key} for key in pages[url[-1]]]}
        return type("Response", (), {"json": lambda self: answer})()


def test_entry_lost_between_pages_is_requested_by_its_identifier(monkeypatch):
    monkeypatch.setattr("arm_universities.collectors.read_reference", lambda name: [{"ror_id": None}, {"ror_id": "00s8vne50"}])
    found = json.loads(collect_ror(RorPages(3, "https://ror.org/00s8vne50"), {"url": "https://ror.test/?q=AM"}))
    assert [item["id"] for item in found] == ["a", "b", "https://ror.org/00s8vne50"]


def test_incomplete_list_of_organisations_is_an_error(monkeypatch):
    monkeypatch.setattr("arm_universities.collectors.read_reference", lambda name: [])
    with pytest.raises(ValueError, match="announces 3"):
        collect_ror(RorPages(3, ""), {"url": "https://ror.test/?q=AM"})


def test_title_of_a_link_without_words():
    assert document_title("ENG", "2017_2018-FactsheetENG.pdf", "Factsheet, {}–{}") == "Factsheet, 2017–2018"
    assert document_title("ENG", "factsheet.pdf", "Factsheet, {}–{}") == "factsheet"
    assert document_title("Տարեկան հաշվետվություն (2016)", "a.pdf", None) == "Տարեկան հաշվետվություն (2016)"


UNIVERSITIES = {name_key("Երևանի պետական համալսարան"): "ysu", name_key("ԵՊՀ"): "ysu"}
SCIENCE_TITLE = "ԱՍՊԻՐԱՆՏՈՒՐԱ 2025-2026 ՈՒՍՈՒՄՆԱԿԱՆ ՏԱՐԻ"


def parse_decree(folder, *arguments):
    path = folder / "decree.html"
    path.write_bytes(decree(*arguments))
    return places.parse(path, UNIVERSITIES)


def test_decree(tmp_path):
    (main, branch), totals = parse_decree(tmp_path)
    assert (main["name_source"], main["places"], main["places_targeted"], main["scope"], main["period_start"]) == (
        "Երևանի պետական համալսարան", 12, 2, "main", "2026-09-01")
    assert (branch["university_id"], branch["scope"], branch["place_type"]) == ("ysu", "branch_ijevan", "regular")
    assert [row["is_sum_of_parts"] for row in main["programmes"]] == [False, True]
    assert totals == [{"table_no": 1, "places": 16, "places_part_time": None, "places_targeted": 2}]


def test_postgraduate_decree(tmp_path):
    rows = [("Հ/Հ", "Հաստատությունը", "Ամբիոնը", "Դասիչը", "Մասնագիտությունը", "առկա", "հեռակա"),
            ("1.", "Երևանի պետական համալսարան", "", "Ա. 01. 01", "Մաթեմատիկական անալիզ", "2", "1"), ("", "", "", "Ա.01.02", "Հանրահաշիվ", "1", ""),
            ("", "Ընդամենը", "", "", "", "3", "1"), ("", "Ընդամենը", "", "", "", "3", "1")]
    units, totals = parse_decree(tmp_path, rows, SCIENCE_TITLE)
    assert [(unit["study_form"], unit["places"], [row["speciality_code"] for row in unit["programmes"]]) for unit in units] == [
        ("full_time", 3, ["Ա.01.01", "Ա.01.02"]), ("part_time", 1, ["Ա.01.01"])]
    assert (totals[0]["places"], totals[0]["places_part_time"]) == (3, 1)


@pytest.mark.parametrize("row, message", [
    (("3. Նոր համալսարան", "", "5", ""), "aliases.csv"), (("", "061101.02.6 Ծրագիր", "մեկ", ""), "Not a number"), (("3. Ինստիտուտ", "", "", ""), "no places"), (("3 այլ", "", "", ""), "no places")])
def test_unknown_row_of_a_decree_is_an_error(tmp_path, row, message):
    with pytest.raises(LayoutError, match=message):
        parse_decree(tmp_path, [*DECREE_ROWS[:-1], row, DECREE_ROWS[-1]])


def test_other_decree_is_an_error(tmp_path):
    with pytest.raises(LayoutError, match="Not a decree"):
        parse_decree(tmp_path, DECREE_ROWS, "ՄԱԳԻՍՏՐՈՍԻ ԾՐԱԳԻՐ 2026")


def test_names_are_compared_by_letters():
    assert name_key("«ԵՐԵՎԱՆԻ ՊԵՏԱԿԱՆ ՀԱՄԱԼՍԱ ՐԱՆ»") == name_key("Երեւանի պետական համալսարան")


def test_erasmus_keeps_a_project_that_names_the_country_without_a_participant():
    raw = erasmus_list(("B-1", (("Universität", "DE"), ("Partner", "FR")))).replace(b'"DE,FR"', b'"DE,FR,AM"')
    assert [(project["id"], project["organisations"]) for project in erasmus_extract(raw, "KA2")] == [("B-1", [])]


@pytest.mark.parametrize("old, new, message", [
    ("Participating countries", "Countries", "not a list"), ("Partner 2 country", "Partner 2 state", "not a list"), ("EU Grant award", "Grant", "not a list"),
    (",AM,", ",Armenia,", "not a code of a country"), ("ongoing", "ongoing,extra", "columns instead of")])
def test_changed_erasmus_list_is_an_error(old, new, message):
    raw = erasmus_list(("B-1", (("Universität", "DE"), ("YEREVAN STATE UNIVERSITY", "AM")))).decode()
    assert old in raw
    with pytest.raises(ValueError, match=message):
        erasmus_extract(raw.replace(old, new).encode(), "KA2")


@pytest.mark.parametrize("change", [{"call_year": "soon"}, {"grant": "much"}, {"organisations": [{"role": "partner", "name": None, "type": None, "region": None}]}])
def test_unknown_values_of_an_erasmus_project_are_an_error(change):
    project = erasmus_extract(erasmus_list(("B-1", (("YEREVAN STATE UNIVERSITY", "AM"),))), "KA2")[0]
    assert science.erasmus_records([project], {})[0][0]["grant_eur"] == 800000.5
    with pytest.raises(LayoutError):
        science.erasmus_records([{**project, **change}], {})

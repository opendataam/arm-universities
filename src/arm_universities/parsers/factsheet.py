"""One-page factsheets of the American University of Armenia, 2012–2013 onwards."""

import re

from .common import LayoutError, int_number, pdf_text

NUMBER = r"(\d{1,3}(?:,\d{3})+|\d+)"
SEX = rf"Male ?- ?{NUMBER};? ?Female ?- ?{NUMBER}"
# "(171)" and a footnote digit may follow the citizens: dual citizens, already counted among the citizens of Armenia.
CITIZENSHIP = rf"RoA citizens ?- ?{NUMBER} ?(?:\(\d+\))?[*\d]?;? ?Non[- ]RoA citizens ?- ?{NUMBER}"
LEVELS = {"Undergraduate": "bachelor", "Graduate": "master", "Certificate": "certificate", "Certificate and non-degree": "certificate",
          "Degree seeking students": "degree", "Non-degree seeking students": "certificate"}
ENROLLMENT = re.compile(rf"({'|'.join(sorted(LEVELS, key=len, reverse=True))}) ?- ?{NUMBER} {SEX} {CITIZENSHIP}")
ADMISSION = re.compile(rf"(?:(Undergraduate|Graduate) )?(Applicants|Admits|Enrollees)(?: \(U-wide\))? ?- ?{NUMBER} {SEX} {CITIZENSHIP}")
INDICATORS = {"Applicants": "applicants", "Admits": "admission_offers", "Enrollees": "admitted"}
STAFF = {"faculty": "teachers", "staff": "staff"}
BETWEEN = r"Between July 1, (\d{4}) and June 30, (\d{4})"
DEGREES = re.compile(rf"Number of (graduate )?degrees \(and certificates\) granted {BETWEEN} ?- ?{NUMBER} ?\((\d+)\)")
BACHELORS = re.compile(rf"Number of undergraduate degrees granted ?(?:{BETWEEN})? ?- ?{NUMBER}")


def section(text: str, start: str, end: str) -> str:
    match = re.search(f"{start}(.*?){end}", text)
    if not match:
        raise LayoutError(f"No section from {start!r} to {end!r}")
    return match.group(1)


def group(match, first: int, base: dict) -> list[dict]:
    """The total and its two breakdowns: total, male, female, citizens of Armenia, other citizens."""
    numbers = [int_number(match.group(first + shift)) for shift in range(5)]
    parts = ({}, {"sex": "male"}, {"sex": "female"}, {"citizenship": "armenia"}, {"citizenship": "foreign"})
    return [{**base, **part, "value": number, "quote": match.group(0)} for number, part in zip(numbers, parts)]


def parse_text(text: str) -> list[dict]:
    text = re.sub(r"[–—−]", "-", re.sub(r"\s+", " ", text))
    header = re.search(r"(\d{4}) Fall Enrollment", text)
    if not header:
        raise LayoutError("No 'Fall Enrollment'")
    year = int(header.group(1))
    if f"{year}-{year + 1}" not in text:
        raise LayoutError(f"The factsheet of autumn {year} does not name the academic year {year}-{year + 1}")
    academic = {"period_type": "academic_year", "period_start": f"{year}-09-01", "period_end": f"{year + 1}-08-31"}
    semester = {"period_type": "semester", "period_start": f"{year}-09-01", "period_end": f"{year}-12-31"}
    result = []
    enrollment = list(ENROLLMENT.finditer(section(text, "Fall Enrollment", "Student-faculty ratio")))
    for match in enrollment:
        result += group(match, 2, {"indicator_id": "students", "education_level": LEVELS[match.group(1)], **semester})
    level, admissions = "degree", list(ADMISSION.finditer(section(text, "Admissions", "Students receiving")))
    for match in admissions:
        level = LEVELS[match.group(1)] if match.group(1) else level
        result += group(match, 3, {"indicator_id": INDICATORS[match.group(2)], "education_level": level, **academic})
    # 2012–2013 has one level, later years have undergraduate, graduate and certificate programmes.
    if (len(enrollment), len(admissions)) not in ((2, 3), (3, 6)):
        raise LayoutError(f"{len(enrollment)} groups of students and {len(admissions)} groups of admissions")
    for word, indicator in STAFF.items():
        match = re.search(rf"AUA {word} ?- ?{NUMBER} {SEX} {CITIZENSHIP}", text)
        if not match:
            raise LayoutError(f"No number of {word}")
        result += group(match, 1, {"indicator_id": indicator, "education_level": "all", **academic})
    match = DEGREES.search(text)
    if not match or int(match.group(2)) != year or int(match.group(3)) != year + 1:
        raise LayoutError("No number of degrees of the year")
    degrees = {"indicator_id": "graduates", "period_type": "academic_year", "period_start": f"{year}-07-01", "period_end": f"{year + 1}-06-30"}
    result += [{**degrees, "education_level": "master" if match.group(1) else "degree", "value": int_number(match.group(4)), "quote": match.group(0)},
               {**degrees, "education_level": "certificate", "value": int_number(match.group(5)), "quote": match.group(0)}]
    bachelors = BACHELORS.search(text)
    if match.group(1) and not bachelors:
        raise LayoutError("No number of bachelor's degrees")
    if bachelors:
        result.append({**degrees, "education_level": "bachelor", "value": int_number(bachelors.group(3)), "quote": bachelors.group(0)})
    return [{"university_id": "aua", "scope": "whole", "page": 1, "locator": f"{index:03d}", **record} for index, record in enumerate(result, 1)]


def parse(path, document: dict) -> list[dict]:
    return parse_text(pdf_text(path, 1))

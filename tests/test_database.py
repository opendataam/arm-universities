"""Checks of the built database; skipped until `make build`."""

import pytest

# Read by eye from the source files: first and last years, every kind of report, a total and its parts.
KNOWN = [
    ("aua", "students", "bachelor", "whole", "all", "2025-09-01", 2268), ("aua", "students", "bachelor", "whole", "female", "2024-09-01", 1289),
    ("aua", "students", "degree", "whole", "all", "2012-09-01", 400), ("aua", "graduates", "bachelor", "whole", "all", "2024-07-01", 385),
    ("asue", "students", "all", "unspecified", "all", "2025-12-01", 10371), ("asue", "admitted", "all", "unspecified", "all", "2024-01-01", 3074),
    ("asue", "graduates", "all", "without_college", "all", "2025-01-01", 1757), ("finearts", "students", "all", "whole", "all", "2024-12-01", 935),
    ("finearts", "students", "all", "branch_gyumri", "all", "2013-09-01", 146), ("finearts", "graduates", "all", "whole", "all", "2015-09-01", 245),
    ("finearts", "students", "bachelor", "main", "all", "2013-09-01", 611), ("finearts", "admitted", "master", "branch_gyumri", "all", "2014-09-01", 5),
    ("goris", "students", "all", "whole", "all", "2025-09-01", 712), ("ufar", "students", "all", "whole", "all", "2022-01-01", 1790),
    ("vanadzor", "students", "all", "whole", "all", "2025-01-01", 1668), ("ami", "students", "all", "whole", "all", "2023-09-01", 782),
    (None, "students", "bachelor", "whole", "all", "2025-09-01", 78897), (None, "graduates", "master", "whole", "all", "2025-01-01", 3932)]


@pytest.mark.parametrize("university, indicator, level, scope, sex, start, value", KNOWN)
def test_known_values(database, university, indicator, level, scope, sex, start, value):
    assert database.execute("""SELECT value FROM v_observation_latest WHERE university_id IS NOT DISTINCT FROM ? AND indicator_id = ?
        AND education_level = ? AND scope = ? AND sex = ? AND citizenship = 'all' AND study_form = 'all' AND period_start = ?""",
                            [university, indicator, level, scope, sex, start]).fetchall() == [(value,)]


def test_known_accreditations(database):
    rows = dict(database.execute("SELECT university_id, accreditation_valid_to::VARCHAR FROM v_university WHERE is_accredited").fetchall())
    assert (rows["rau"], rows["anau"], rows["goris"]) == ("2032-10-15", "2030-10-29", "2030-10-15")


# Read by eye from the decrees on arlis.am: university, year, level, branch, purpose, form, places.
PLACES = [
    ("ysu", 2026, "bachelor", "main", "regular", "full_time", 465), ("ysu", 2026, "bachelor", "branch_ijevan", "regular", "full_time", 45),
    ("ysu", 2026, "bachelor", "whole", "ararat", "full_time", 4), ("npua", 2026, "bachelor", "main", "regular", "full_time", 452),
    ("npua", 2026, "bachelor", "branch_gyumri", "regular", "full_time", 50), ("ysu", 2026, "master", "whole", "regular", "full_time", 294),
    ("shirak", 2026, "master", "whole", "regular", "full_time", 32), ("anau", 2024, "bachelor", "whole", "regular", "full_time", 114),
    ("sport", 2024, "bachelor", "whole", "regular", "full_time", 56), ("ysu", 2021, "master", "whole", "regular", "full_time", 314)]


@pytest.mark.parametrize("university, year, level, scope, place_type, form, value", PLACES)
def test_known_places(database, university, year, level, scope, place_type, form, value):
    assert database.execute("""SELECT places FROM v_state_place WHERE university_id = ? AND admission_year = ? AND education_level = ? AND scope = ?
        AND place_type = ? AND study_form = ?""", [university, year, level, scope, place_type, form]).fetchall() == [(value,)]


def test_views_of_places_and_contracts_keep_every_record(database):
    for table, column in (("state_place", "places"), ("state_place_programme", "places"), ("state_contract", "paid_amd")):
        sums = [database.execute(f"SELECT count(*), round(sum({column})) FROM {name}").fetchone() for name in (table, f"v_{table}")]
        assert sums[0] == sums[1], table


def test_contracts_have_the_budget_line_of_their_own_day(database):
    """In 2020 the contracts are of 29 March and the budget of 17 August: the numbers of the lines do not match."""
    assert database.execute("SELECT DISTINCT contract_year FROM v_state_contract WHERE group_code IS NULL").fetchall() == [(2020,)]
    assert database.execute("""SELECT count(*) FROM v_state_contract_year
        WHERE abs(paid_amd - paid_health_amd - paid_education_amd - paid_other_amd - paid_unknown_amd) > 1""").fetchone() == (0,)


def test_no_failed_checks(database):
    assert database.execute("SELECT check_name, details FROM qc_summary WHERE status = 'ERROR'").fetchall() == []


def test_everything_is_documented(database):
    assert database.execute("SELECT table_name FROM duckdb_tables() WHERE comment IS NULL").fetchall() == []
    assert database.execute("SELECT view_name FROM duckdb_views() WHERE NOT internal AND comment IS NULL").fetchall() == []
    assert database.execute("""SELECT table_name, column_name FROM duckdb_columns() JOIN duckdb_tables() USING (table_name)
        WHERE duckdb_columns.comment IS NULL""").fetchall() == []


def test_names_exist_in_three_languages(database):
    assert database.execute("SELECT status FROM qc_summary WHERE check_name = 'translation_coverage'").fetchall() == [("OK",)]


def test_views_do_not_multiply_rows(database):
    assert database.execute("SELECT count(*), count(DISTINCT university_id), (SELECT count(*) FROM dim_university) FROM v_university").fetchone()[0::2] == \
        database.execute("SELECT count(*), count(*) FROM dim_university").fetchone()
    assert database.execute("""SELECT count(*) FROM (SELECT 1 FROM v_observation_latest GROUP BY university_id, indicator_id, scope, education_level,
        study_form, sex, citizenship, period_type, period_start, period_end HAVING count(*) > 1)""").fetchone() == (0,)


def test_national_total_is_larger_than_any_university(database):
    national = database.execute("""SELECT sum(value) FROM v_observation_latest WHERE university_id IS NULL AND indicator_id = 'students'
        AND sex = 'all'""").fetchone()[0]
    assert database.execute("SELECT max(students) FROM v_students").fetchone()[0] < national


def test_levels_of_the_academy_add_up_to_its_campuses(database):
    """The levels are in the reports of 2013 and 2014, the totals of the campuses in the report of 2015."""
    rows = database.execute("""SELECT sum(value) FILTER (WHERE education_level IN ('bachelor', 'master')), max(value) FILTER (WHERE education_level = 'all')
        FROM v_observation_latest WHERE university_id = 'finearts' AND indicator_id = 'students' AND scope <> 'whole' AND year(period_start) IN (2013, 2014)
        GROUP BY scope, period_start""").fetchall()
    assert len(rows) == 6 and all(levels == total for levels, total in rows)

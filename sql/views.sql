-- Views. Names start with v_, every view has a comment.

CREATE VIEW v_sources AS
SELECT l.document_id, l.file_id, l.edition_no, l.is_latest, d.is_listed, d.kind, d.publisher, d.lang, d.url, d.original_filename,
       d.title_source, d.title_hy, d.title_en, d.title_ru, f.ext, f.size_bytes, f.sha256, f.downloaded_at, f.local_path,
       (SELECT count(*) FROM observation o WHERE o.file_id = l.file_id)
       + (SELECT count(*) FROM accreditation a WHERE a.file_id = l.file_id)
       + (SELECT count(*) FROM eu_participation p WHERE p.file_id = l.file_id)
       + (SELECT count(*) FROM eu_erasmus_participation e WHERE e.file_id = l.file_id)
       + (SELECT count(*) FROM state_place s WHERE s.file_id = l.file_id)
       + (SELECT count(*) FROM state_contract c WHERE c.file_id = l.file_id) AS n_records
FROM meta_document_file l JOIN meta_document d USING (document_id) JOIN meta_file f USING (file_id);
COMMENT ON VIEW v_sources IS 'Inventory of the sources: every edition of every document with its publisher, address, size and checksum.';

CREATE VIEW v_observation AS
WITH source AS (
    SELECT file_id, arg_min(url, document_id) AS source_url, arg_min(publisher, document_id) AS publisher, bool_or(is_latest) AS is_latest_edition,
           max(downloaded_at) AS downloaded_at
    FROM v_sources GROUP BY file_id
), publication AS (
    -- The latest period of a file stands for the date of the publication.
    SELECT file_id, max(period_end) AS file_period_end FROM observation GROUP BY file_id
)
SELECT o.university_id, n.name_hy AS university_hy, n.name_en AS university_en, n.name_ru AS university_ru,
       o.indicator_id, i.name_hy AS indicator_hy, i.name_en AS indicator_en, i.name_ru AS indicator_ru,
       o.scope, o.education_level, o.study_form, o.sex, o.citizenship,
       o.period_type, o.period_start, o.period_end, year(o.period_start) AS period_year,
       o.period_end <= r.downloaded_at::DATE AS is_period_complete,
       o.value, o.is_approximate, i.unit_code, u.name_hy AS unit_hy, u.name_en AS unit_en, u.name_ru AS unit_ru,
       o.note, r.is_latest_edition, r.downloaded_at, b.file_period_end, r.publisher, r.source_url, o.file_id, o.locator, o.page, o.quote
FROM observation o
JOIN dim_indicator i USING (indicator_id)
JOIN dim_unit u USING (unit_code)
JOIN source r USING (file_id)
JOIN publication b USING (file_id)
LEFT JOIN dim_university n USING (university_id);
COMMENT ON VIEW v_observation IS 'All published figures with names in three languages, the source, the page and the quote. Repeated publications are included: use v_observation_latest for time series.';

CREATE VIEW v_observation_latest AS
SELECT * FROM v_observation
WHERE is_latest_edition
QUALIFY row_number() OVER (
    PARTITION BY university_id, indicator_id, scope, education_level, study_form, sex, citizenship, period_type, period_start, period_end
    ORDER BY file_period_end DESC, downloaded_at DESC, file_id, locator DESC) = 1;
COMMENT ON VIEW v_observation_latest IS 'One current value per university, indicator, breakdown and period, from the most recent publication: the starting point for analysis.';

CREATE VIEW v_students AS
WITH base AS (
    SELECT * FROM v_observation_latest
    WHERE indicator_id = 'students' AND university_id IS NOT NULL AND scope IN ('whole', 'unspecified')
      AND study_form = 'all' AND sex = 'all' AND citizenship = 'all'
)
SELECT university_id, any_value(university_hy) AS university_hy, any_value(university_en) AS university_en, any_value(university_ru) AS university_ru,
       period_type, period_start, period_end, scope,
       coalesce(max(value) FILTER (WHERE education_level = 'all'), sum(value) FILTER (WHERE education_level <> 'all')) AS students,
       if(count(*) FILTER (WHERE education_level = 'all') > 0, 'published', 'sum_of_levels') AS method,
       bool_or(is_approximate) AS is_approximate, any_value(source_url) AS source_url
FROM base
GROUP BY university_id, period_type, period_start, period_end, scope;
COMMENT ON VIEW v_students IS 'Number of students of a university by period: the published total, or the sum of the levels when the source prints no total. Look at period_type, scope and is_approximate before comparing universities.';

CREATE VIEW v_accreditation AS
WITH collected AS (SELECT file_id, max(downloaded_at)::DATE AS collected_on FROM meta_file GROUP BY file_id)
SELECT a.accreditation_id, a.accreditation_type, a.university_id, n.name_hy AS university_hy, n.name_en AS university_en, n.name_ru AS university_ru,
       a.programme_hy, a.programme_en, a.programme_ru, a.decision_code, d.name_hy AS decision_hy, d.name_en AS decision_en, d.name_ru AS decision_ru,
       a.valid_from, a.valid_to, a.next_accreditation, a.revocation_no,
       a.decision_code <> 'negative' AND a.revocation_no IS NULL AND c.collected_on BETWEEN a.valid_from AND a.valid_to AS is_valid,
       c.collected_on, a.order_no, a.order_date, a.url
FROM accreditation a
JOIN dim_university n USING (university_id)
JOIN dim_category d ON d.dimension = 'decision' AND d.code = a.decision_code
JOIN collected c USING (file_id);
COMMENT ON VIEW v_accreditation IS 'Decisions on accreditation. is_valid refers to the day of the collection (collected_on): the decision is not negative, not revoked and within its term.';

CREATE VIEW v_eu_participation AS
SELECT p.university_id, n.name_hy AS university_hy, n.name_en AS university_en, n.name_ru AS university_ru, p.name_source, p.activity_type,
       p.project_id, j.programme, j.acronym, j.title_hy, j.title_en, j.title_ru, j.start_date, j.end_date, j.status, p.role,
       p.ec_contribution_eur, p.net_ec_contribution_eur, p.has_left, 'https://cordis.europa.eu/project/id/' || p.project_id AS url
FROM eu_participation p
JOIN eu_project j USING (project_id)
LEFT JOIN dim_university n USING (university_id);
COMMENT ON VIEW v_eu_participation IS 'Participation of Armenia in Horizon 2020 and Horizon Europe. university_id is NULL for research institutes, companies and public bodies.';

CREATE VIEW v_erasmus_participation AS
SELECT p.university_id, n.name_hy AS university_hy, n.name_en AS university_en, n.name_ru AS university_ru, p.name_source, p.organisation_type,
       j.project_id, j.key_action, j.action_type, j.call_year, j.title_hy, j.title_en, j.title_ru, j.status, p.role, j.grant_eur AS project_grant_eur,
       len(string_split(j.countries_source, ',')) AS n_countries, j.topics, j.url
FROM eu_erasmus_participation p
JOIN eu_erasmus_project j USING (project_id)
LEFT JOIN dim_university n USING (university_id);
COMMENT ON VIEW v_erasmus_participation IS 'Participation of Armenia in Erasmus+. project_grant_eur is the grant of the whole project: do not add it up over participants. university_id is NULL for schools, companies and public bodies.';

CREATE VIEW v_state_place AS
WITH source AS (
    SELECT file_id, arg_min(url, document_id) AS source_url FROM v_sources WHERE is_latest GROUP BY file_id
)
SELECT p.university_id, n.name_hy AS university_hy, n.name_en AS university_en, n.name_ru AS university_ru, p.name_source,
       p.scope, s.name_hy AS scope_hy, s.name_en AS scope_en, s.name_ru AS scope_ru,
       p.place_type, t.name_hy AS place_type_hy, t.name_en AS place_type_en, t.name_ru AS place_type_ru,
       p.education_level, p.study_form, year(p.period_start) AS admission_year, p.period_start, p.period_end,
       p.places, p.places_targeted, p.is_sum_of_programmes, r.source_url, p.file_id, p.place_no
FROM state_place p
JOIN source r USING (file_id)
JOIN dim_category s ON s.dimension = 'scope' AND s.code = p.scope
JOIN dim_category t ON t.dimension = 'place_type' AND t.code = p.place_type
LEFT JOIN dim_university n USING (university_id);
COMMENT ON VIEW v_state_place IS 'Free places by institution, branch, level, form and purpose, with names in three languages and the address of the decree.';

CREATE VIEW v_state_place_programme AS
SELECT p.university_id, p.university_hy, p.university_en, p.university_ru, p.name_source, p.scope, p.place_type, p.education_level, p.study_form,
       p.admission_year, r.speciality_code, r.speciality_hy, r.speciality_en, r.speciality_ru, r.programme_code, r.programme_hy, r.programme_en,
       r.programme_ru, r.places, r.places_targeted, r.parts_source, p.source_url, p.file_id, p.place_no, r.programme_no
FROM state_place_programme r
JOIN v_state_place p USING (file_id, place_no);
COMMENT ON VIEW v_state_place_programme IS 'Free places by speciality and programme, with names in three languages and the address of the decree.';

CREATE VIEW v_state_place_year AS
SELECT university_id, any_value(university_hy) AS university_hy, any_value(university_en) AS university_en, any_value(university_ru) AS university_ru,
       admission_year, sum(places)::INTEGER AS places,
       coalesce(sum(places) FILTER (WHERE education_level = 'bachelor'), 0)::INTEGER AS places_bachelor,
       coalesce(sum(places) FILTER (WHERE education_level = 'master'), 0)::INTEGER AS places_master,
       coalesce(sum(places) FILTER (WHERE education_level = 'postgraduate'), 0)::INTEGER AS places_postgraduate,
       coalesce(sum(places) FILTER (WHERE scope LIKE 'branch%'), 0)::INTEGER AS places_in_branches,
       sum(places_targeted)::INTEGER AS places_targeted
FROM v_state_place
WHERE university_id IS NOT NULL
GROUP BY university_id, admission_year;
COMMENT ON VIEW v_state_place_year IS 'Free places of a university in the admission of one year, all branches and purposes together. Zero: the decrees of the year give the university no places of the level.';

CREATE VIEW v_state_contract AS
SELECT c.university_id, n.name_hy AS university_hy, n.name_en AS university_en, n.name_ru AS university_ru, c.name_source,
       year(c.snapshot_date) AS contract_year, c.snapshot_date, month(c.snapshot_date) = 12 AS is_year_complete, c.contract_number,
       c.contract_amd, c.paid_amd, c.start_date, c.end_date,
       c.group_code, g.name_hy AS budget_group_hy, g.name_en AS budget_group_en, g.name_ru AS budget_group_ru, c.subgroup_code,
       c.group_name_hy AS purpose_hy, c.group_name_en AS purpose_en, c.group_name_ru AS purpose_ru,
       c.ministry_name_hy AS ministry_hy, c.ministry_name_en AS ministry_en, c.ministry_name_ru AS ministry_ru,
       c.item_name_hy AS item_hy, c.item_name_en AS item_en, c.item_name_ru AS item_ru,
       'https://www.e-gov.am/interactive-budget/' AS source_url, c.page_year, c.file_id
FROM state_contract c
JOIN (SELECT DISTINCT file_id FROM v_sources WHERE is_latest) USING (file_id)
LEFT JOIN dim_category g ON g.dimension = 'budget_group' AND g.code = c.group_code
LEFT JOIN dim_university n USING (university_id);
COMMENT ON VIEW v_state_contract IS 'State contracts with universities and their purpose. Most of the money pays for medical services and for schools at the universities, not for the teaching of students: look at budget_group and purpose.';

CREATE VIEW v_state_contract_year AS
SELECT university_id, any_value(university_hy) AS university_hy, any_value(university_en) AS university_en, any_value(university_ru) AS university_ru,
       contract_year, bool_and(is_year_complete) AS is_year_complete, max(snapshot_date) AS snapshot_date, count(*) AS n_contracts,
       sum(contract_amd) AS contract_amd, sum(paid_amd) AS paid_amd,
       coalesce(sum(paid_amd) FILTER (WHERE group_code = '7'), 0) AS paid_health_amd,
       coalesce(sum(paid_amd) FILTER (WHERE group_code = '9'), 0) AS paid_education_amd,
       coalesce(sum(paid_amd) FILTER (WHERE group_code NOT IN ('7', '9')), 0) AS paid_other_amd,
       coalesce(sum(paid_amd) FILTER (WHERE group_code IS NULL), 0) AS paid_unknown_amd
FROM v_state_contract
WHERE university_id IS NOT NULL
GROUP BY university_id, contract_year;
COMMENT ON VIEW v_state_contract_year IS 'State contracts of a university in one year: number, value and payments by division of the budget, unknown where the source does not tell the line of the budget (2020). A year without a row: no contracts found, or no data of the year (2018).';

CREATE VIEW v_university AS
WITH institutional AS (
    SELECT * FROM v_accreditation WHERE accreditation_type = 'institutional'
    QUALIFY row_number() OVER (PARTITION BY university_id ORDER BY valid_from DESC NULLS LAST, valid_to DESC, accreditation_id) = 1
), programme AS (
    SELECT university_id, count(*) FILTER (WHERE is_valid) AS n_programmes FROM v_accreditation WHERE accreditation_type = 'programme' GROUP BY ALL
), student AS (
    SELECT * FROM v_students QUALIFY row_number() OVER (PARTITION BY university_id ORDER BY period_end DESC, period_start DESC) = 1
), work AS (
    SELECT * FROM v_observation_latest WHERE indicator_id = 'works' AND is_period_complete
    QUALIFY row_number() OVER (PARTITION BY university_id ORDER BY period_end DESC) = 1
), place AS (
    SELECT * FROM v_state_place_year WHERE admission_year = (SELECT max(admission_year) FROM v_state_place_year)
), contract AS (
    SELECT * FROM v_state_contract_year WHERE contract_year = (SELECT max(contract_year) FROM v_state_contract_year WHERE is_year_complete)
), project AS (
    SELECT university_id, count(DISTINCT project_id) AS n_projects, sum(net_ec_contribution_eur) AS net_eur FROM eu_participation GROUP BY ALL
), erasmus AS (
    SELECT university_id, count(DISTINCT project_id) AS n_projects FROM eu_erasmus_participation GROUP BY ALL
)
SELECT u.university_id, u.name_hy, u.name_en, u.name_ru, u.territory_code, t.name_hy AS city_hy, t.name_en AS city_en, t.name_ru AS city_ru, t.marz_code,
       u.tax_id, u.founded_year, u.website, 'https://ror.org/' || u.ror_id AS ror_url, 'https://openalex.org/' || u.openalex_id AS openalex_url,
       i.decision_code AS accreditation_decision, i.valid_to AS accreditation_valid_to, coalesce(i.is_valid, false) AS is_accredited,
       coalesce(p.n_programmes, 0) AS n_accredited_programmes,
       s.students, s.period_type AS students_period_type, s.period_start AS students_period_start, s.period_end AS students_period_end,
       s.is_approximate AS students_is_approximate, w.value AS works, w.period_year AS works_year,
       coalesce(e.n_projects, 0) AS n_eu_projects, e.net_eur AS eu_net_contribution_eur,
       coalesce(r.n_projects, 0) AS n_erasmus_projects,
       (SELECT max(admission_year) FROM v_state_place_year) AS state_places_year, coalesce(l.places, 0) AS state_places,
       (SELECT max(contract_year) FROM v_state_contract_year WHERE is_year_complete) AS state_contracts_year,
       coalesce(c.n_contracts, 0) AS n_state_contracts, coalesce(c.paid_amd, 0) AS state_contracts_paid_amd
FROM dim_university u
LEFT JOIN dim_territory t USING (territory_code)
LEFT JOIN institutional i USING (university_id)
LEFT JOIN programme p USING (university_id)
LEFT JOIN student s USING (university_id)
LEFT JOIN work w USING (university_id)
LEFT JOIN project e USING (university_id)
LEFT JOIN erasmus r USING (university_id)
LEFT JOIN place l USING (university_id)
LEFT JOIN contract c USING (university_id);
COMMENT ON VIEW v_university IS 'Profile of every university in one row: identifiers, last institutional accreditation, last known number of students, publications of the last complete year, European projects, free places of the last admission, state contracts of the last complete year.';

CREATE VIEW v_translation_required AS
SELECT title_source AS source_text FROM meta_document WHERE title_source IS NOT NULL
UNION SELECT programme_source FROM accreditation WHERE programme_source IS NOT NULL
UNION SELECT title_source FROM eu_project
UNION SELECT title_source FROM eu_erasmus_project
UNION SELECT speciality_source FROM state_place_programme
UNION SELECT programme_source FROM state_place_programme WHERE programme_source IS NOT NULL
UNION SELECT coalesce(title_hy, title_en, title_ru) FROM meta_page WHERE coalesce(title_hy, title_en, title_ru) IS NOT NULL;
COMMENT ON VIEW v_translation_required IS 'Published texts that must exist in three languages.';

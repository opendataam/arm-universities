-- Views. Names start with v_, every view has a comment.

CREATE VIEW v_sources AS
SELECT l.document_id, l.file_id, l.edition_no, l.is_latest, d.is_listed, d.kind, d.publisher, d.lang, d.url, d.original_filename,
       d.title_source, d.title_hy, d.title_en, d.title_ru, f.ext, f.size_bytes, f.sha256, f.downloaded_at, f.local_path,
       (SELECT count(*) FROM observation o WHERE o.file_id = l.file_id)
       + (SELECT count(*) FROM accreditation a WHERE a.file_id = l.file_id)
       + (SELECT count(*) FROM eu_participation p WHERE p.file_id = l.file_id) AS n_records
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
), project AS (
    SELECT university_id, count(DISTINCT project_id) AS n_projects, sum(net_ec_contribution_eur) AS net_eur FROM eu_participation GROUP BY ALL
)
SELECT u.university_id, u.name_hy, u.name_en, u.name_ru, u.territory_code, t.name_hy AS city_hy, t.name_en AS city_en, t.name_ru AS city_ru, t.marz_code,
       u.tax_id, u.founded_year, u.website, 'https://ror.org/' || u.ror_id AS ror_url, 'https://openalex.org/' || u.openalex_id AS openalex_url,
       i.decision_code AS accreditation_decision, i.valid_to AS accreditation_valid_to, coalesce(i.is_valid, false) AS is_accredited,
       coalesce(p.n_programmes, 0) AS n_accredited_programmes,
       s.students, s.period_type AS students_period_type, s.period_start AS students_period_start, s.period_end AS students_period_end,
       s.is_approximate AS students_is_approximate, w.value AS works, w.period_year AS works_year,
       coalesce(e.n_projects, 0) AS n_eu_projects, e.net_eur AS eu_net_contribution_eur
FROM dim_university u
LEFT JOIN dim_territory t USING (territory_code)
LEFT JOIN institutional i USING (university_id)
LEFT JOIN programme p USING (university_id)
LEFT JOIN student s USING (university_id)
LEFT JOIN work w USING (university_id)
LEFT JOIN project e USING (university_id);
COMMENT ON VIEW v_university IS 'Profile of every university in one row: identifiers, last institutional accreditation, last known number of students, publications of the last complete year, European projects.';

CREATE VIEW v_translation_required AS
SELECT title_source AS source_text FROM meta_document WHERE title_source IS NOT NULL
UNION SELECT programme_source FROM accreditation WHERE programme_source IS NOT NULL
UNION SELECT title_source FROM eu_project
UNION SELECT coalesce(title_hy, title_en, title_ru) FROM meta_page WHERE coalesce(title_hy, title_en, title_ru) IS NOT NULL;
COMMENT ON VIEW v_translation_required IS 'Published texts that must exist in three languages.';

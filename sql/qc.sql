-- Quality checks. ERROR: the build is wrong and must not be published. WARN: a property of the source to be described
-- in docs/*/data_quality.md. Never turn an ERROR into a WARN to make the build pass.

INSERT INTO qc_summary
SELECT 'source_files', if(count(*) > 0, 'OK', 'ERROR'), count(*) || ' files, ' || coalesce(sum(size_bytes), 0) || ' bytes' FROM meta_file;

INSERT INTO qc_summary
SELECT 'documents_downloaded', if(count(*) = 0, 'OK', 'ERROR'), count(*) || ' documents without a downloaded file'
FROM meta_document d ANTI JOIN meta_document_file l USING (document_id);

INSERT INTO qc_summary
SELECT 'documents_removed', if(count(*) = 0, 'OK', 'WARN'), count(*) || ' documents no longer on the site, kept from the archive'
FROM meta_document WHERE NOT is_listed;

INSERT INTO qc_summary
SELECT 'observations', if(count(*) > 0, 'OK', 'ERROR'), count(*) || ' observations of ' || count(DISTINCT university_id) || ' universities' FROM observation;

INSERT INTO qc_summary
SELECT 'registers', if(least((SELECT count(*) FROM accreditation), (SELECT count(*) FROM eu_participation)) > 0, 'OK', 'ERROR'),
       (SELECT count(*) FROM accreditation) || ' decisions on accreditation, ' || (SELECT count(*) FROM eu_participation) || ' participations in European projects';

INSERT INTO qc_summary
SELECT 'quotes', if(count(*) = 0, 'OK', 'ERROR'), count(*) || ' figures of reports without a page and a quote'
FROM observation o JOIN v_sources s USING (file_id) WHERE s.kind IN ('report', 'factsheet') AND (o.page IS NULL OR o.quote IS NULL);

INSERT INTO qc_summary
SELECT 'references', if(count(*) = 0, 'OK', 'ERROR'), count(*) || ' records with an unknown university, indicator, territory or code'
FROM (
    SELECT 1 FROM observation o LEFT JOIN dim_university u USING (university_id) LEFT JOIN dim_indicator i USING (indicator_id)
    WHERE i.indicator_id IS NULL OR (o.university_id IS NOT NULL AND u.university_id IS NULL)
    UNION ALL SELECT 1 FROM accreditation ANTI JOIN dim_university USING (university_id)
    UNION ALL SELECT 1 FROM eu_participation WHERE university_id IS NOT NULL AND university_id NOT IN (SELECT university_id FROM dim_university)
    UNION ALL SELECT 1 FROM eu_erasmus_participation WHERE university_id IS NOT NULL AND university_id NOT IN (SELECT university_id FROM dim_university)
    UNION ALL SELECT 1 FROM eu_erasmus_participation ANTI JOIN eu_erasmus_project USING (project_id)
    UNION ALL SELECT 1 FROM dim_university WHERE territory_code IS NOT NULL AND territory_code NOT IN (SELECT territory_code FROM dim_territory)
    UNION ALL SELECT 1 FROM (UNPIVOT (SELECT scope, education_level, study_form, sex, citizenship, period_type FROM observation)
        ON COLUMNS(*) INTO NAME dimension VALUE code) ANTI JOIN dim_category USING (dimension, code)
    UNION ALL SELECT 1 FROM (UNPIVOT (SELECT scope, place_type, education_level, study_form FROM state_place)
        ON COLUMNS(*) INTO NAME dimension VALUE code) ANTI JOIN dim_category USING (dimension, code)
    UNION ALL SELECT 1 FROM state_contract WHERE group_code NOT IN (SELECT code FROM dim_category WHERE dimension = 'budget_group')
    UNION ALL SELECT 1 FROM (SELECT university_id FROM state_place UNION ALL SELECT university_id FROM state_contract)
        WHERE university_id IS NOT NULL AND university_id NOT IN (SELECT university_id FROM dim_university)
);

-- Erasmus+. The source has no identifiers of organisations: a new spelling of a university needs a line in aliases.csv.
INSERT INTO qc_summary
SELECT 'erasmus_names', if(count(*) = 0, 'OK', 'WARN'),
       count(*) || ' participations of ' || count(DISTINCT name_source) || ' organisations called university, academy, institute or conservatory that are not in dim_university'
FROM eu_erasmus_participation
WHERE university_id IS NULL AND regexp_matches(name_source, 'universi|academy|institute|conservatory|համալսարան|ակադեմիա|ինստիտուտ|կոնսերվատորիա|университет|академия|институт|консерватория', 'i');

INSERT INTO qc_summary
SELECT 'erasmus_participants', if(count(*) = 0, 'OK', 'WARN'),
       count(*) || ' of ' || (SELECT count(*) FROM eu_erasmus_project) || ' projects that name Armenia but no participant from it'
FROM eu_erasmus_project ANTI JOIN eu_erasmus_participation USING (project_id);

-- Free places. The annexes have misprints of a few places, a larger difference means that the table was read wrongly.
INSERT INTO qc_summary
SELECT 'places_totals', CASE WHEN count(*) = 0 THEN 'ERROR' WHEN max(difference) > 5 THEN 'ERROR' WHEN max(difference) > 0 THEN 'WARN' ELSE 'OK' END,
       count(*) FILTER (WHERE difference > 0) || ' of ' || count(*) || ' printed totals differ from the sum of the institutions'
FROM (
    SELECT greatest(abs(t.places - sum(p.places) FILTER (WHERE study_form = 'full_time' AND (place_type <> 'undivided' OR alone))),
                    abs(coalesce(t.places_part_time, 0) - coalesce(sum(p.places) FILTER (WHERE study_form = 'part_time'), 0)),
                    abs(coalesce(t.places_targeted, 0) - coalesce(sum(p.places_targeted), 0))) AS difference
    FROM state_place_total t
    JOIN (SELECT *, bool_and(place_type = 'undivided') OVER (PARTITION BY file_id, table_no) AS alone FROM state_place) p USING (file_id, table_no)
    GROUP BY t.file_id, t.table_no, t.places, t.places_part_time, t.places_targeted
);

INSERT INTO qc_summary
SELECT 'places_programmes', CASE WHEN count(*) = 0 THEN 'ERROR' WHEN max(difference) > 5 THEN 'ERROR' WHEN max(difference) > 0 THEN 'WARN' ELSE 'OK' END,
       count(*) FILTER (WHERE difference > 0) || ' of ' || count(*) || ' institutions with a number of places that differs from the sum of their programmes'
FROM (SELECT abs(any_value(p.places) - sum(r.places)) AS difference
      FROM state_place p JOIN state_place_programme r USING (file_id, place_no) GROUP BY file_id, place_no);

INSERT INTO qc_summary
SELECT 'places_coverage', if(count(*) = 0, 'OK', 'WARN'), count(*) || ' missing decrees: a level without places in one of the years of the others'
FROM (SELECT min(year(period_start)) AS first_year, max(year(period_start)) AS last_year FROM state_place)
CROSS JOIN (VALUES ('bachelor'), ('master'), ('postgraduate')) l(education_level)
CROSS JOIN LATERAL (SELECT unnest(range(first_year, last_year + 1)) AS admission_year)
WHERE (education_level, admission_year) NOT IN (SELECT (education_level, year(period_start)) FROM state_place);

-- State contracts.
INSERT INTO qc_summary
SELECT 'contracts_values', CASE WHEN count(*) = 0 THEN 'ERROR' WHEN count(*) FILTER (WHERE wrong) > 0 THEN 'WARN' ELSE 'OK' END,
       count(*) || ' contracts, ' || count(*) FILTER (WHERE wrong) || ' without a value or paid above it'
FROM (SELECT contract_amd <= 0 OR paid_amd < 0 OR paid_amd > contract_amd AS wrong FROM state_contract);

INSERT INTO qc_summary
SELECT 'contracts_dates', CASE WHEN count(*) FILTER (WHERE start_date < DATE '2000-01-01' OR end_date > DATE '2050-01-01') > 0 THEN 'ERROR' WHEN count(*) > 0 THEN 'WARN' ELSE 'OK' END,
       count(*) || ' contracts that end before they begin or with an impossible year'
FROM state_contract WHERE start_date > end_date OR start_date < DATE '2000-01-01' OR end_date > DATE '2050-01-01';

INSERT INTO qc_summary
SELECT 'contracts_names', if(count(*) = 0, 'OK', 'WARN'), count(*) || ' contracts of ' || count(DISTINCT name_source) || ' contractors called university that are not in dim_university'
FROM state_contract WHERE university_id IS NULL;

INSERT INTO qc_summary
SELECT 'contracts_purpose', if(count(*) = 0, 'OK', 'WARN'), count(*) || ' contracts without a line of the budget: ' || coalesce(string_agg(DISTINCT page_year::VARCHAR, ', '), 'none')
FROM state_contract WHERE group_code IS NULL;

INSERT INTO qc_summary
SELECT 'contracts_coverage', if(count(*) = 0, 'OK', 'WARN'),
       coalesce('without contracts or not to the end of the year: ' || string_agg(y::VARCHAR, ', ' ORDER BY y), 'every year is complete')
FROM (SELECT unnest(range(min(contract_year), max(contract_year) + 1)) AS y FROM v_state_contract)
WHERE y NOT IN (SELECT contract_year FROM v_state_contract WHERE is_year_complete);

INSERT INTO qc_summary
SELECT 'periods', if(count(*) = 0, 'OK', 'ERROR'), count(*) || ' records with an impossible period'
FROM (SELECT 1 FROM observation WHERE period_start > period_end OR period_start > current_date OR period_start < DATE '1990-01-01'
      UNION ALL SELECT 1 FROM accreditation WHERE valid_from > valid_to
      UNION ALL SELECT 1 FROM state_place WHERE period_start > period_end OR period_start < DATE '2012-09-01' OR period_start > current_date + 366
      UNION ALL SELECT 1 FROM eu_project WHERE start_date > end_date);

INSERT INTO qc_summary
SELECT 'values', if(count(*) = 0, 'OK', 'ERROR'), count(*) || ' negative or fractional numbers'
FROM observation WHERE value < 0 OR value <> floor(value);

INSERT INTO qc_summary
SELECT 'sex_adds_up', if(count(*) = 0, 'OK', 'WARN'), count(*) || ' totals that differ from men and women together'
FROM (SELECT 1 FROM observation WHERE citizenship = 'all'
      GROUP BY file_id, university_id, indicator_id, scope, education_level, study_form, period_start, period_end
      HAVING count(DISTINCT sex) = 3 AND sum(value) FILTER (WHERE sex <> 'all') <> max(value) FILTER (WHERE sex = 'all'));

INSERT INTO qc_summary
SELECT 'citizenship_adds_up', if(count(*) = 0, 'OK', 'WARN'), count(*) || ' totals that differ from citizens of Armenia and other citizens together'
FROM (SELECT 1 FROM observation WHERE sex = 'all'
      GROUP BY file_id, university_id, indicator_id, scope, education_level, study_form, period_start, period_end
      HAVING count(DISTINCT citizenship) = 3 AND sum(value) FILTER (WHERE citizenship <> 'all') <> max(value) FILTER (WHERE citizenship = 'all'));

INSERT INTO qc_summary
SELECT 'branches_add_up', if(count(*) = 0, 'OK', 'WARN'), count(*) || ' totals of the Academy of Fine Arts that differ from its three campuses'
-- the total and the campuses may come from two reports, periods with only one of them are not compared
FROM (SELECT 1 FROM v_observation_latest WHERE university_id = 'finearts'
      GROUP BY indicator_id, education_level, period_start, period_end
      HAVING count(DISTINCT scope) > 1 AND bool_or(scope = 'whole')
         AND (count(DISTINCT scope) <> 4 OR sum(value) FILTER (WHERE scope <> 'whole') <> max(value) FILTER (WHERE scope = 'whole')));

INSERT INTO qc_summary
SELECT 'revised_values', if(count(*) = 0, 'OK', 'WARN'), count(*) || ' figures published with different values'
FROM (SELECT 1 FROM v_observation WHERE is_latest_edition
      GROUP BY university_id, indicator_id, scope, education_level, study_form, sex, citizenship, period_type, period_start, period_end
      HAVING count(DISTINCT value) > 1);

INSERT INTO qc_summary
SELECT 'incomplete_periods', if(count(*) = 0, 'OK', 'WARN'), count(*) || ' figures of periods that had not ended on the day of the collection'
FROM v_observation_latest WHERE NOT is_period_complete;

INSERT INTO qc_summary
SELECT 'coverage_students', if(count(*) = 0, 'OK', 'WARN'),
       count(*) || ' of ' || (SELECT count(*) FROM v_university WHERE is_accredited) || ' accredited universities without a number of students'
FROM v_university WHERE is_accredited AND students IS NULL;

INSERT INTO qc_summary
SELECT 'identifiers', if(count(*) = 0, 'OK', 'WARN'), count(*) || ' of ' || (SELECT count(*) FROM dim_university) || ' universities without a taxpayer number'
FROM dim_university WHERE tax_id IS NULL;

INSERT INTO qc_summary
SELECT 'translation_coverage', if(count(*) = 0, 'OK', 'WARN'), count(*) || ' names without all three languages'
FROM (SELECT title_hy AS hy, title_en AS en, title_ru AS ru FROM meta_document WHERE title_source IS NOT NULL
      UNION ALL SELECT title_hy, title_en, title_ru FROM meta_page
      UNION ALL SELECT programme_hy, programme_en, programme_ru FROM accreditation WHERE programme_source IS NOT NULL
      UNION ALL SELECT title_hy, title_en, title_ru FROM eu_project
      UNION ALL SELECT title_hy, title_en, title_ru FROM eu_erasmus_project
      UNION ALL SELECT speciality_hy, speciality_en, speciality_ru FROM state_place_programme
      UNION ALL SELECT programme_hy, programme_en, programme_ru FROM state_place_programme WHERE programme_source IS NOT NULL
      UNION ALL SELECT group_name_hy, group_name_en, group_name_ru FROM state_contract WHERE group_name_hy IS NOT NULL)
WHERE hy IS NULL OR en IS NULL OR ru IS NULL;

INSERT INTO qc_summary
SELECT 'personal_data', if(count(*) = 0, 'OK', 'ERROR'), count(*) || ' texts with an e-mail address'
FROM (SELECT quote AS text FROM observation UNION ALL SELECT note FROM observation UNION ALL SELECT programme_source FROM accreditation
      UNION ALL SELECT name_source FROM eu_participation UNION ALL SELECT name_source FROM eu_erasmus_participation
      UNION ALL SELECT name_source FROM state_place UNION ALL SELECT name_source FROM state_contract)
WHERE regexp_matches(text, '[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}');

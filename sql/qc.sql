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
    UNION ALL SELECT 1 FROM dim_university WHERE territory_code IS NOT NULL AND territory_code NOT IN (SELECT territory_code FROM dim_territory)
    UNION ALL SELECT 1 FROM (UNPIVOT (SELECT scope, education_level, study_form, sex, citizenship, period_type FROM observation)
        ON COLUMNS(*) INTO NAME dimension VALUE code) ANTI JOIN dim_category USING (dimension, code)
);

INSERT INTO qc_summary
SELECT 'periods', if(count(*) = 0, 'OK', 'ERROR'), count(*) || ' records with an impossible period'
FROM (SELECT 1 FROM observation WHERE period_start > period_end OR period_start > current_date OR period_start < DATE '1990-01-01'
      UNION ALL SELECT 1 FROM accreditation WHERE valid_from > valid_to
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
      UNION ALL SELECT title_hy, title_en, title_ru FROM eu_project)
WHERE hy IS NULL OR en IS NULL OR ru IS NULL;

INSERT INTO qc_summary
SELECT 'personal_data', if(count(*) = 0, 'OK', 'ERROR'), count(*) || ' texts with an e-mail address'
FROM (SELECT quote AS text FROM observation UNION ALL SELECT note FROM observation UNION ALL SELECT programme_source FROM accreditation
      UNION ALL SELECT name_source FROM eu_participation)
WHERE regexp_matches(text, '[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}');

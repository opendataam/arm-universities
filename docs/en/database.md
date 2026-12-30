# Database

**English** | [Հայերեն](../hy/database.md) | [Русский](../ru/database.md)

## Layers

| Layer | Tables | Contents |
|---|---|---|
| Sources | `meta_page`, `meta_document`, `meta_file`, `meta_document_file` | pages, documents, files, editions |
| Dimensions | `dim_university`, `dim_university_alias`, `dim_territory`, `dim_indicator`, `dim_category`, `dim_unit` | names in three languages, identifiers, codes |
| Data | `observation`, `accreditation`, `eu_project`, `eu_participation`, `eu_erasmus_project`, `eu_erasmus_participation`, `state_place`, `state_place_programme`, `state_place_total`, `state_contract` | published figures, decisions, European projects |
| Service | `translation`, `qc_summary`, `meta_language` | translation memory, quality checks, languages |
| Views | `v_university`, `v_students`, `v_observation_latest`, `v_observation`, `v_accreditation`, `v_eu_participation`, `v_erasmus_participation`, `v_state_place_year`, `v_state_place`, `v_state_place_programme`, `v_state_contract_year`, `v_state_contract`, `v_sources`, `v_translation_required` | what to query |

Every column is described in the [data dictionary](../data_dictionary.md).

## Universities and identifiers

`university_id` (`ysu`, `aua`, `asue`) is given by this project and does not change with the name. `dim_university` also has the identifiers of other sources: `tax_id` (HVHH), `ror_id`, `openalex_id`. Branches are not separate universities: their figures have `scope` such as `branch_gyumri`, and `dim_category` gives the city of the branch. A row without `university_id` in `observation` is a figure for the whole country.

## Grain

One row of `observation` is one number of one source, with the page and the quote. The same number printed in two reports has two rows in `v_observation` and one, from the later report, in `v_observation_latest`. The breakdowns are `scope`, `education_level`, `study_form`, `sex` and `citizenship`; `all` means that the number is not split. Filter every one of them: the table has totals next to their parts.

`v_students` does this for the number of students: it takes the printed total, or adds the levels when the source prints no total (`method = 'sum_of_levels'`).

One row of `state_place` is one institution or branch in one table of a decree, and its specialities and programmes are in `state_place_programme`. A university can have several rows in a year: its branches, the Ararat bachelor's programme, full-time and part-time postgraduate places. `v_state_place_year` adds them up. One row of `state_contract` is one contract; `v_state_contract_year` adds up its payments by division of the budget. In both, a university without rows had no places in the decrees or no contracts found by its name.

## Languages

`*_source` keeps the published text; `*_hy`, `*_en` and `*_ru` are the names in the three languages. A missing translation is `NULL`. `translation.method` tells where a translation comes from, and `reviewed` is true only after a check by a person. `observation.note` is in English only.

## Examples

Profiles of the accredited universities, one row each:

```sql
SELECT name_en, city_en, accreditation_valid_to, students, students_period_end, works, works_year, n_eu_projects
FROM v_university
WHERE is_accredited
ORDER BY works DESC NULLS LAST;
```

Students of one university by year. The totals of the American University are sums of its levels:

```sql
SELECT period_start, students, method
FROM v_students
WHERE university_id = 'aua'
ORDER BY period_start;
```

Women among the students of the bachelor's programmes:

```sql
SELECT period_year, round(100 * max(value) FILTER (WHERE sex = 'female') / max(value) FILTER (WHERE sex = 'all'), 1) AS women_percent
FROM v_observation_latest
WHERE university_id = 'aua' AND indicator_id = 'students' AND education_level = 'bachelor' AND citizenship = 'all'
GROUP BY period_year
ORDER BY period_year;
```

Accreditations that end within a year of the collection:

```sql
SELECT university_en, accreditation_type, programme_en, valid_to
FROM v_accreditation
WHERE is_valid AND valid_to < collected_on + INTERVAL 1 YEAR
ORDER BY valid_to;
```

European projects of the universities, with the money that stays with each of them:

```sql
SELECT university_en, programme, count(DISTINCT project_id) AS projects, sum(net_ec_contribution_eur) AS net_eur
FROM v_eu_participation
WHERE university_id IS NOT NULL
GROUP BY ALL
ORDER BY net_eur DESC;
```

Free places of the admission of 2026:

```sql
SELECT university_en, admission_year, places_bachelor, places_master, places_postgraduate, places_in_branches
FROM v_state_place_year
WHERE admission_year = 2026
ORDER BY places DESC;
```

State contracts of one university by year and division of the budget:

```sql
SELECT university_en, contract_year, is_year_complete, budget_group_en, count(*) AS contracts, sum(paid_amd) AS paid_amd
FROM v_state_contract
WHERE university_id = 'npua'
GROUP BY ALL
ORDER BY contract_year;
```

Taxes from [arm-tax-major](https://github.com/opendataam/arm-tax-major) join by the taxpayer number: `dim_university.tax_id`.

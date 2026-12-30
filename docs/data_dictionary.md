# Data dictionary

Generated from the database by `make docs`; do not edit.

## Metadata and provenance

### `meta_document`

Table, 34 rows. Source documents. One row is one address.

| column | type | description |
|---|---|---|
| `document_id` | VARCHAR | Stable identifier derived from the address. |
| `page_id` | VARCHAR | Page that links to the document, NULL for a known address (config.DOCUMENTS). |
| `kind` | VARCHAR | How the document is read: register, openalex, ror, cordis, factsheet or report. |
| `publisher` | VARCHAR | Who publishes the document. |
| `lang` | VARCHAR | Main language of the document. |
| `url` | VARCHAR | Address of the document. |
| `original_filename` | VARCHAR | File name in the address, or a name given by this project to an answer of a register or an interface. |
| `title_source` | VARCHAR | Link text as published, or a title given by this project. |
| `title_hy` | VARCHAR | Title in Armenian. |
| `title_en` | VARCHAR | Title in English. |
| `title_ru` | VARCHAR | Title in Russian. |
| `is_listed` | BOOLEAN | FALSE when the document has disappeared from the site and only the archived copy remains. |
| `first_seen_at` | TIMESTAMP WITH TIME ZONE | First collection that found the document. |
| `last_seen_at` | TIMESTAMP WITH TIME ZONE | Last collection that found the document. |

### `meta_document_file`

Table, 34 rows. Editions: the files found under the address of a document over time.

| column | type | description |
|---|---|---|
| `document_id` | VARCHAR | Document. |
| `file_id` | VARCHAR | File. |
| `edition_no` | INTEGER | Number of the edition, 1 for the first collected one. |
| `is_latest` | BOOLEAN | TRUE for the edition currently published. |

### `meta_file`

Table, 34 rows. Distinct downloaded files. One row is one content.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR | First 16 characters of the SHA-256. |
| `sha256` | VARCHAR | SHA-256 of the file, checked before every build. |
| `ext` | VARCHAR | File format. |
| `size_bytes` | BIGINT | Size in bytes. |
| `downloaded_at` | TIMESTAMP WITH TIME ZONE | Time of the first download of this content. |
| `local_path` | VARCHAR | Archived copy, relative to the repository root. |

### `meta_language`

Table, 3 rows. Languages of the database.

| column | type | description |
|---|---|---|
| `lang` | VARCHAR | ISO 639-1 code: hy, en or ru. |
| `name_en` | VARCHAR | English name of the language. |
| `name_native` | VARCHAR | Name of the language in the language itself. |

### `meta_page`

Table, 2 rows. Pages of the source site from which the documents were collected.

| column | type | description |
|---|---|---|
| `page_id` | VARCHAR | Identifier given by this project (config.PAGES). |
| `lang` | VARCHAR | Language version of the site. |
| `url` | VARCHAR | Address of the page. |
| `title_hy` | VARCHAR | Title in Armenian. |
| `title_en` | VARCHAR | Title in English. |
| `title_ru` | VARCHAR | Title in Russian. |
| `fetched_at` | TIMESTAMP WITH TIME ZONE | Time of the last download. |
| `sha256` | VARCHAR | SHA-256 of the archived HTML. |
| `local_path` | VARCHAR | Archived copy, relative to the repository root. |

## Dimensions

### `dim_category`

Table, 34 rows. Codes of the breakdowns of observations and of the decisions on accreditation.

| column | type | description |
|---|---|---|
| `dimension` | VARCHAR | scope, education_level, study_form, sex, citizenship, period_type, accreditation_type or decision. |
| `code` | VARCHAR | Code used in the data. |
| `name_hy` | VARCHAR | Name in Armenian. |
| `name_en` | VARCHAR | Name in English. |
| `name_ru` | VARCHAR | Name in Russian. |
| `territory_code` | VARCHAR | City of a branch, for the dimension scope. |

### `dim_indicator`

Table, 11 rows. Indicators of the universities.

| column | type | description |
|---|---|---|
| `indicator_id` | VARCHAR | Identifier, for example students or works. |
| `name_hy` | VARCHAR | Name in Armenian. |
| `name_en` | VARCHAR | Name in English. |
| `name_ru` | VARCHAR | Name in Russian. |
| `unit_code` | VARCHAR | Unit. |
| `definition_hy` | VARCHAR | What the figure means, in Armenian. |
| `definition_en` | VARCHAR | What the figure means, in English. |
| `definition_ru` | VARCHAR | What the figure means, in Russian. |

### `dim_territory`

Table, 7 rows. Cities of the universities and their branches, with the codes of arm-territories.

| column | type | description |
|---|---|---|
| `territory_code` | VARCHAR | Code of arm-territories, for example AM-SH.city.gyumri. |
| `name_hy` | VARCHAR | Name in Armenian. |
| `name_en` | VARCHAR | Name in English. |
| `name_ru` | VARCHAR | Name in Russian. |
| `marz_code` | VARCHAR | Code of the marz, AM-ER for Yerevan. |

### `dim_unit`

Table, 2 rows. Units of measure.

| column | type | description |
|---|---|---|
| `unit_code` | VARCHAR | Code of the unit. |
| `name_hy` | VARCHAR | Name in Armenian. |
| `name_en` | VARCHAR | Name in English. |
| `name_ru` | VARCHAR | Name in Russian. |

### `dim_university`

Table, 46 rows. Universities and other institutions of higher education, closed and renamed ones included.

| column | type | description |
|---|---|---|
| `university_id` | VARCHAR | Permanent identifier given by this project. It does not change with the name. |
| `name_hy` | VARCHAR | Name in Armenian. |
| `name_en` | VARCHAR | Name in English. |
| `name_ru` | VARCHAR | Name in Russian. |
| `territory_code` | VARCHAR | City of the main campus, NULL when it is not in arm-territories or not established. |
| `tax_id` | VARCHAR | Taxpayer number (HVHH): the key to arm-tax-major and to company registers. NULL when not established. |
| `ror_id` | VARCHAR | Identifier of the Research Organization Registry, after https://ror.org/. |
| `openalex_id` | VARCHAR | Identifier of OpenAlex, after https://openalex.org/. |
| `founded_year` | INTEGER | Year of foundation according to ROR. |
| `website` | VARCHAR | Site according to ROR. |

### `dim_university_alias`

Table, 45 rows. Names of the universities in the sources that have no common identifier.

| column | type | description |
|---|---|---|
| `source` | VARCHAR | Source of the name: anqa or cordis. |
| `name_source` | VARCHAR | Name as published, misprints included. |
| `university_id` | VARCHAR | University. |

## Data

### `accreditation`

Table, 111 rows. State accreditation register: every decision on a university or on one of its programmes.

| column | type | description |
|---|---|---|
| `accreditation_id` | VARCHAR | Identifier of the register. |
| `accreditation_type` | VARCHAR | institutional or programme. |
| `university_id` | VARCHAR | University. |
| `name_source_en` | VARCHAR | Name in the English version of the register, as published. |
| `name_source_hy` | VARCHAR | Name in the Armenian version of the register, as published. |
| `programme_source` | VARCHAR | Programme as published, usually in Armenian and English together. |
| `programme_hy` | VARCHAR | Programme in Armenian. |
| `programme_en` | VARCHAR | Programme in English. |
| `programme_ru` | VARCHAR | Programme in Russian. |
| `decision_code` | VARCHAR | positive, conditional or negative. |
| `decision_source_en` | VARCHAR | Decision as published in English. |
| `decision_source_hy` | VARCHAR | Decision as published in Armenian. |
| `valid_from` | DATE | First day of validity. |
| `valid_to` | DATE | Last day of validity. |
| `next_accreditation` | DATE | Date of the next accreditation, NULL when the register has none. |
| `registration_date` | DATE | Date of the entry in the register. |
| `agency` | VARCHAR | Agency that made the assessment, as published. |
| `report_no` | VARCHAR | Number of the report. |
| `decision_no` | VARCHAR | Number of the decision. |
| `decision_date` | DATE | Date of the decision. |
| `order_no` | VARCHAR | Number of the order of the minister of education. |
| `order_date` | DATE | Date of that order. |
| `revocation_no` | VARCHAR | Number of the document that revokes the certificate, NULL when there is none. |
| `url` | VARCHAR | Card of the register. |
| `file_id` | VARCHAR | File. |

### `eu_participation`

Table, 89 rows. Participants from Armenia in the projects of eu_project, universities and all others.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR | File. |
| `row_no` | INTEGER | Number of the row in the file, from 1. |
| `project_id` | VARCHAR | Project. |
| `organisation_id` | VARCHAR | Identifier of the organisation in CORDIS (PIC). |
| `university_id` | VARCHAR | University, NULL for research institutes, companies and public bodies. |
| `name_source` | VARCHAR | Name as published. |
| `tax_id` | VARCHAR | Taxpayer number from the VAT number of CORDIS. |
| `activity_type` | VARCHAR | HES higher education, REC research, PRC company, PUB public body, OTH other. Declared by the participant. |
| `city_source` | VARCHAR | City as published. |
| `role` | VARCHAR | coordinator, participant, thirdParty, associatedPartner and others, as published. |
| `ec_contribution_eur` | DOUBLE | Contribution of the European Union to this participant and its third parties in euro. |
| `net_ec_contribution_eur` | DOUBLE | Contribution that stays with this participant in euro. |
| `total_cost_eur` | DOUBLE | Cost of the participant in euro. |
| `has_left` | BOOLEAN | TRUE when the participation has ended before the project. |

### `eu_project`

Table, 70 rows. Projects of Horizon 2020 and Horizon Europe with at least one participant from Armenia.

| column | type | description |
|---|---|---|
| `project_id` | VARCHAR | Number of the grant agreement. |
| `programme` | VARCHAR | Framework programme: H2020 or HORIZON. |
| `acronym` | VARCHAR | Acronym. |
| `title_source` | VARCHAR | Title as published. |
| `title_hy` | VARCHAR | Title in Armenian. |
| `title_en` | VARCHAR | Title in English. |
| `title_ru` | VARCHAR | Title in Russian. |
| `status` | VARCHAR | Status as published: SIGNED, CLOSED or TERMINATED. |
| `start_date` | DATE | First day. |
| `end_date` | DATE | Last day. |
| `total_cost_eur` | DOUBLE | Cost of the whole project in euro, all countries together. |
| `ec_contribution_eur` | DOUBLE | Contribution of the European Union to the whole project in euro, all countries together. |
| `funding_scheme` | VARCHAR | Type of action. |
| `topic` | VARCHAR | Code of the topic. |
| `file_id` | VARCHAR | File. |

### `observation`

Table, 1,917 rows. Published figures in long format. One row is one number of one source, repeated publications included.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR | File. |
| `locator` | VARCHAR | Place in the file: number of the figure in a report, or institution, year and field of an OpenAlex answer. |
| `page` | INTEGER | Page of a PDF file, from 1 (not the printed number). |
| `quote` | VARCHAR | Text around the number. The build checks that it is on the page. |
| `university_id` | VARCHAR | University, NULL when the value is for the whole country. |
| `indicator_id` | VARCHAR | Indicator. |
| `scope` | VARCHAR | Which parts of the university are counted: with or without branches and the college (dim_category). |
| `education_level` | VARCHAR | Level of education, all when the source does not split it. |
| `study_form` | VARCHAR | all, full_time or part_time. |
| `sex` | VARCHAR | all, male or female. |
| `citizenship` | VARCHAR | all, armenia or foreign. |
| `period_type` | VARCHAR | date, month or semester (state in that time), academic_year or year. |
| `period_start` | DATE | First day of the period. |
| `period_end` | DATE | Last day of the period. |
| `value` | DOUBLE | Value as published. |
| `is_approximate` | BOOLEAN | TRUE when the source gives a rounded number. |
| `note` | VARCHAR | What to know about this number, in English. |

## Translations

### `translation`

Table, 133 rows. Translation memory used by the dimensions and titles.

| column | type | description |
|---|---|---|
| `source_text` | VARCHAR | Text as published. |
| `source_lang` | VARCHAR | Language of the published text. |
| `hy` | VARCHAR | Armenian text. |
| `en` | VARCHAR | English text. |
| `ru` | VARCHAR | Russian text. |
| `method` | VARCHAR | Where the translation comes from: official, a model name, assistant or manual. |
| `reviewed` | BOOLEAN | TRUE only when a person has checked the translation. |

## Data quality

### `qc_summary`

Table, 18 rows. Results of the quality checks of the build.

| column | type | description |
|---|---|---|
| `check_name` | VARCHAR | Name of the check. |
| `status` | VARCHAR | OK, WARN (a property of the source) or ERROR (stops the build). |
| `details` | VARCHAR | Number of cases and an explanation. |

## Views

### `v_accreditation`

View, 111 rows. Decisions on accreditation. is_valid refers to the day of the collection (collected_on): the decision is not negative, not revoked and within its term.

| column | type | description |
|---|---|---|
| `accreditation_id` | VARCHAR |  |
| `accreditation_type` | VARCHAR |  |
| `university_id` | VARCHAR |  |
| `university_hy` | VARCHAR |  |
| `university_en` | VARCHAR |  |
| `university_ru` | VARCHAR |  |
| `programme_hy` | VARCHAR |  |
| `programme_en` | VARCHAR |  |
| `programme_ru` | VARCHAR |  |
| `decision_code` | VARCHAR |  |
| `decision_hy` | VARCHAR |  |
| `decision_en` | VARCHAR |  |
| `decision_ru` | VARCHAR |  |
| `valid_from` | DATE |  |
| `valid_to` | DATE |  |
| `next_accreditation` | DATE |  |
| `revocation_no` | VARCHAR |  |
| `is_valid` | BOOLEAN |  |
| `collected_on` | DATE |  |
| `order_no` | VARCHAR |  |
| `order_date` | DATE |  |
| `url` | VARCHAR |  |

### `v_eu_participation`

View, 89 rows. Participation of Armenia in Horizon 2020 and Horizon Europe. university_id is NULL for research institutes, companies and public bodies.

| column | type | description |
|---|---|---|
| `university_id` | VARCHAR |  |
| `university_hy` | VARCHAR |  |
| `university_en` | VARCHAR |  |
| `university_ru` | VARCHAR |  |
| `name_source` | VARCHAR |  |
| `activity_type` | VARCHAR |  |
| `project_id` | VARCHAR |  |
| `programme` | VARCHAR |  |
| `acronym` | VARCHAR |  |
| `title_hy` | VARCHAR |  |
| `title_en` | VARCHAR |  |
| `title_ru` | VARCHAR |  |
| `start_date` | DATE |  |
| `end_date` | DATE |  |
| `status` | VARCHAR |  |
| `role` | VARCHAR |  |
| `ec_contribution_eur` | DOUBLE |  |
| `net_ec_contribution_eur` | DOUBLE |  |
| `has_left` | BOOLEAN |  |
| `url` | VARCHAR |  |

### `v_observation`

View, 1,917 rows. All published figures with names in three languages, the source, the page and the quote. Repeated publications are included: use v_observation_latest for time series.

| column | type | description |
|---|---|---|
| `university_id` | VARCHAR |  |
| `university_hy` | VARCHAR |  |
| `university_en` | VARCHAR |  |
| `university_ru` | VARCHAR |  |
| `indicator_id` | VARCHAR |  |
| `indicator_hy` | VARCHAR |  |
| `indicator_en` | VARCHAR |  |
| `indicator_ru` | VARCHAR |  |
| `scope` | VARCHAR |  |
| `education_level` | VARCHAR |  |
| `study_form` | VARCHAR |  |
| `sex` | VARCHAR |  |
| `citizenship` | VARCHAR |  |
| `period_type` | VARCHAR |  |
| `period_start` | DATE |  |
| `period_end` | DATE |  |
| `period_year` | BIGINT |  |
| `is_period_complete` | BOOLEAN |  |
| `value` | DOUBLE |  |
| `is_approximate` | BOOLEAN |  |
| `unit_code` | VARCHAR |  |
| `unit_hy` | VARCHAR |  |
| `unit_en` | VARCHAR |  |
| `unit_ru` | VARCHAR |  |
| `note` | VARCHAR |  |
| `is_latest_edition` | BOOLEAN |  |
| `downloaded_at` | TIMESTAMP WITH TIME ZONE |  |
| `file_period_end` | DATE |  |
| `publisher` | VARCHAR |  |
| `source_url` | VARCHAR |  |
| `file_id` | VARCHAR |  |
| `locator` | VARCHAR |  |
| `page` | INTEGER |  |
| `quote` | VARCHAR |  |

### `v_observation_latest`

View, 1,887 rows. One current value per university, indicator, breakdown and period, from the most recent publication: the starting point for analysis.

| column | type | description |
|---|---|---|
| `university_id` | VARCHAR |  |
| `university_hy` | VARCHAR |  |
| `university_en` | VARCHAR |  |
| `university_ru` | VARCHAR |  |
| `indicator_id` | VARCHAR |  |
| `indicator_hy` | VARCHAR |  |
| `indicator_en` | VARCHAR |  |
| `indicator_ru` | VARCHAR |  |
| `scope` | VARCHAR |  |
| `education_level` | VARCHAR |  |
| `study_form` | VARCHAR |  |
| `sex` | VARCHAR |  |
| `citizenship` | VARCHAR |  |
| `period_type` | VARCHAR |  |
| `period_start` | DATE |  |
| `period_end` | DATE |  |
| `period_year` | BIGINT |  |
| `is_period_complete` | BOOLEAN |  |
| `value` | DOUBLE |  |
| `is_approximate` | BOOLEAN |  |
| `unit_code` | VARCHAR |  |
| `unit_hy` | VARCHAR |  |
| `unit_en` | VARCHAR |  |
| `unit_ru` | VARCHAR |  |
| `note` | VARCHAR |  |
| `is_latest_edition` | BOOLEAN |  |
| `downloaded_at` | TIMESTAMP WITH TIME ZONE |  |
| `file_period_end` | DATE |  |
| `publisher` | VARCHAR |  |
| `source_url` | VARCHAR |  |
| `file_id` | VARCHAR |  |
| `locator` | VARCHAR |  |
| `page` | INTEGER |  |
| `quote` | VARCHAR |  |

### `v_sources`

View, 34 rows. Inventory of the sources: every edition of every document with its publisher, address, size and checksum.

| column | type | description |
|---|---|---|
| `document_id` | VARCHAR |  |
| `file_id` | VARCHAR |  |
| `edition_no` | INTEGER |  |
| `is_latest` | BOOLEAN |  |
| `is_listed` | BOOLEAN |  |
| `kind` | VARCHAR |  |
| `publisher` | VARCHAR |  |
| `lang` | VARCHAR |  |
| `url` | VARCHAR |  |
| `original_filename` | VARCHAR |  |
| `title_source` | VARCHAR |  |
| `title_hy` | VARCHAR |  |
| `title_en` | VARCHAR |  |
| `title_ru` | VARCHAR |  |
| `ext` | VARCHAR |  |
| `size_bytes` | BIGINT |  |
| `sha256` | VARCHAR |  |
| `downloaded_at` | TIMESTAMP WITH TIME ZONE |  |
| `local_path` | VARCHAR |  |
| `n_records` | BIGINT |  |

### `v_students`

View, 35 rows. Number of students of a university by period: the published total, or the sum of the levels when the source prints no total. Look at period_type, scope and is_approximate before comparing universities.

| column | type | description |
|---|---|---|
| `university_id` | VARCHAR |  |
| `university_hy` | VARCHAR |  |
| `university_en` | VARCHAR |  |
| `university_ru` | VARCHAR |  |
| `period_type` | VARCHAR |  |
| `period_start` | DATE |  |
| `period_end` | DATE |  |
| `scope` | VARCHAR |  |
| `students` | DOUBLE |  |
| `method` | VARCHAR |  |
| `is_approximate` | BOOLEAN |  |
| `source_url` | VARCHAR |  |

### `v_translation_required`

View, 133 rows. Published texts that must exist in three languages.

| column | type | description |
|---|---|---|
| `source_text` | VARCHAR |  |

### `v_university`

View, 46 rows. Profile of every university in one row: identifiers, last institutional accreditation, last known number of students, publications of the last complete year, European projects.

| column | type | description |
|---|---|---|
| `university_id` | VARCHAR |  |
| `name_hy` | VARCHAR |  |
| `name_en` | VARCHAR |  |
| `name_ru` | VARCHAR |  |
| `territory_code` | VARCHAR |  |
| `city_hy` | VARCHAR |  |
| `city_en` | VARCHAR |  |
| `city_ru` | VARCHAR |  |
| `marz_code` | VARCHAR |  |
| `tax_id` | VARCHAR |  |
| `founded_year` | INTEGER |  |
| `website` | VARCHAR |  |
| `ror_url` | VARCHAR |  |
| `openalex_url` | VARCHAR |  |
| `accreditation_decision` | VARCHAR |  |
| `accreditation_valid_to` | DATE |  |
| `is_accredited` | BOOLEAN |  |
| `n_accredited_programmes` | BIGINT |  |
| `students` | DOUBLE |  |
| `students_period_type` | VARCHAR |  |
| `students_period_start` | DATE |  |
| `students_period_end` | DATE |  |
| `students_is_approximate` | BOOLEAN |  |
| `works` | DOUBLE |  |
| `works_year` | BIGINT |  |
| `n_eu_projects` | BIGINT |  |
| `eu_net_contribution_eur` | DOUBLE |  |

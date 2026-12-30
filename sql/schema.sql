-- Tables. Every table and every column has a comment: docs/data_dictionary.md is generated from them.
-- No semicolons inside SQL comments or COMMENT texts of this file: it is executed as one script.

CREATE TABLE meta_language (
    lang VARCHAR PRIMARY KEY,
    name_en VARCHAR NOT NULL,
    name_native VARCHAR NOT NULL
);
COMMENT ON TABLE meta_language IS 'Languages of the database.';
COMMENT ON COLUMN meta_language.lang IS 'ISO 639-1 code: hy, en or ru.';
COMMENT ON COLUMN meta_language.name_en IS 'English name of the language.';
COMMENT ON COLUMN meta_language.name_native IS 'Name of the language in the language itself.';

CREATE TABLE meta_page (
    page_id VARCHAR PRIMARY KEY,
    lang VARCHAR NOT NULL,
    url VARCHAR NOT NULL,
    title_hy VARCHAR,
    title_en VARCHAR,
    title_ru VARCHAR,
    fetched_at TIMESTAMPTZ NOT NULL,
    sha256 VARCHAR NOT NULL,
    local_path VARCHAR NOT NULL
);
COMMENT ON TABLE meta_page IS 'Pages of the source site from which the documents were collected.';
COMMENT ON COLUMN meta_page.page_id IS 'Identifier given by this project (config.PAGES).';
COMMENT ON COLUMN meta_page.lang IS 'Language version of the site.';
COMMENT ON COLUMN meta_page.url IS 'Address of the page.';
COMMENT ON COLUMN meta_page.title_hy IS 'Title in Armenian.';
COMMENT ON COLUMN meta_page.title_en IS 'Title in English.';
COMMENT ON COLUMN meta_page.title_ru IS 'Title in Russian.';
COMMENT ON COLUMN meta_page.fetched_at IS 'Time of the last download.';
COMMENT ON COLUMN meta_page.sha256 IS 'SHA-256 of the archived HTML.';
COMMENT ON COLUMN meta_page.local_path IS 'Archived copy, relative to the repository root.';

CREATE TABLE meta_document (
    document_id VARCHAR PRIMARY KEY,
    page_id VARCHAR,
    kind VARCHAR NOT NULL,
    publisher VARCHAR NOT NULL,
    lang VARCHAR NOT NULL,
    url VARCHAR NOT NULL,
    original_filename VARCHAR NOT NULL,
    title_source VARCHAR,
    title_hy VARCHAR,
    title_en VARCHAR,
    title_ru VARCHAR,
    is_listed BOOLEAN NOT NULL,
    first_seen_at TIMESTAMPTZ NOT NULL,
    last_seen_at TIMESTAMPTZ NOT NULL
);
COMMENT ON TABLE meta_document IS 'Source documents. One row is one address.';
COMMENT ON COLUMN meta_document.document_id IS 'Stable identifier derived from the address.';
COMMENT ON COLUMN meta_document.page_id IS 'Page that links to the document, NULL for a known address (config.DOCUMENTS).';
COMMENT ON COLUMN meta_document.kind IS 'How the document is read: register, openalex, ror, cordis, erasmus, factsheet, report, decree or egov.';
COMMENT ON COLUMN meta_document.publisher IS 'Who publishes the document.';
COMMENT ON COLUMN meta_document.lang IS 'Main language of the document.';
COMMENT ON COLUMN meta_document.url IS 'Address of the document.';
COMMENT ON COLUMN meta_document.original_filename IS 'File name in the address, or a name given by this project to an answer of a register or an interface.';
COMMENT ON COLUMN meta_document.title_source IS 'Link text as published, or a title given by this project.';
COMMENT ON COLUMN meta_document.title_hy IS 'Title in Armenian.';
COMMENT ON COLUMN meta_document.title_en IS 'Title in English.';
COMMENT ON COLUMN meta_document.title_ru IS 'Title in Russian.';
COMMENT ON COLUMN meta_document.is_listed IS 'FALSE when the document has disappeared from the site and only the archived copy remains.';
COMMENT ON COLUMN meta_document.first_seen_at IS 'First collection that found the document.';
COMMENT ON COLUMN meta_document.last_seen_at IS 'Last collection that found the document.';

CREATE TABLE meta_file (
    file_id VARCHAR PRIMARY KEY,
    sha256 VARCHAR NOT NULL UNIQUE,
    ext VARCHAR NOT NULL,
    size_bytes BIGINT NOT NULL,
    downloaded_at TIMESTAMPTZ NOT NULL,
    local_path VARCHAR NOT NULL
);
COMMENT ON TABLE meta_file IS 'Distinct downloaded files. One row is one content.';
COMMENT ON COLUMN meta_file.file_id IS 'First 16 characters of the SHA-256.';
COMMENT ON COLUMN meta_file.sha256 IS 'SHA-256 of the file, checked before every build.';
COMMENT ON COLUMN meta_file.ext IS 'File format.';
COMMENT ON COLUMN meta_file.size_bytes IS 'Size in bytes.';
COMMENT ON COLUMN meta_file.downloaded_at IS 'Time of the first download of this content.';
COMMENT ON COLUMN meta_file.local_path IS 'Archived copy, relative to the repository root.';

CREATE TABLE meta_document_file (
    document_id VARCHAR NOT NULL,
    file_id VARCHAR NOT NULL,
    edition_no INTEGER NOT NULL,
    is_latest BOOLEAN NOT NULL,
    PRIMARY KEY (document_id, file_id)
);
COMMENT ON TABLE meta_document_file IS 'Editions: the files found under the address of a document over time.';
COMMENT ON COLUMN meta_document_file.document_id IS 'Document.';
COMMENT ON COLUMN meta_document_file.file_id IS 'File.';
COMMENT ON COLUMN meta_document_file.edition_no IS 'Number of the edition, 1 for the first collected one.';
COMMENT ON COLUMN meta_document_file.is_latest IS 'TRUE for the edition currently published.';

CREATE TABLE dim_unit (
    unit_code VARCHAR PRIMARY KEY,
    name_hy VARCHAR NOT NULL,
    name_en VARCHAR NOT NULL,
    name_ru VARCHAR NOT NULL
);
COMMENT ON TABLE dim_unit IS 'Units of measure.';
COMMENT ON COLUMN dim_unit.unit_code IS 'Code of the unit.';
COMMENT ON COLUMN dim_unit.name_hy IS 'Name in Armenian.';
COMMENT ON COLUMN dim_unit.name_en IS 'Name in English.';
COMMENT ON COLUMN dim_unit.name_ru IS 'Name in Russian.';

CREATE TABLE dim_territory (
    territory_code VARCHAR PRIMARY KEY,
    name_hy VARCHAR NOT NULL,
    name_en VARCHAR NOT NULL,
    name_ru VARCHAR NOT NULL,
    marz_code VARCHAR NOT NULL
);
COMMENT ON TABLE dim_territory IS 'Cities of the universities and their branches, with the codes of arm-territories.';
COMMENT ON COLUMN dim_territory.territory_code IS 'Code of arm-territories, for example AM-SH.city.gyumri.';
COMMENT ON COLUMN dim_territory.name_hy IS 'Name in Armenian.';
COMMENT ON COLUMN dim_territory.name_en IS 'Name in English.';
COMMENT ON COLUMN dim_territory.name_ru IS 'Name in Russian.';
COMMENT ON COLUMN dim_territory.marz_code IS 'Code of the marz, AM-ER for Yerevan.';

CREATE TABLE dim_university (
    university_id VARCHAR PRIMARY KEY,
    name_hy VARCHAR NOT NULL,
    name_en VARCHAR NOT NULL,
    name_ru VARCHAR NOT NULL,
    territory_code VARCHAR,
    tax_id VARCHAR UNIQUE,
    ror_id VARCHAR UNIQUE,
    openalex_id VARCHAR UNIQUE,
    founded_year INTEGER,
    website VARCHAR
);
COMMENT ON TABLE dim_university IS 'Universities and other institutions of higher education, closed and renamed ones included.';
COMMENT ON COLUMN dim_university.university_id IS 'Permanent identifier given by this project. It does not change with the name.';
COMMENT ON COLUMN dim_university.name_hy IS 'Name in Armenian.';
COMMENT ON COLUMN dim_university.name_en IS 'Name in English.';
COMMENT ON COLUMN dim_university.name_ru IS 'Name in Russian.';
COMMENT ON COLUMN dim_university.territory_code IS 'City of the main campus, NULL when it is not in arm-territories or not established.';
COMMENT ON COLUMN dim_university.tax_id IS 'Taxpayer number (HVHH): the key to arm-tax-major and to company registers. NULL when not established.';
COMMENT ON COLUMN dim_university.ror_id IS 'Identifier of the Research Organization Registry, after https://ror.org/.';
COMMENT ON COLUMN dim_university.openalex_id IS 'Identifier of OpenAlex, after https://openalex.org/.';
COMMENT ON COLUMN dim_university.founded_year IS 'Year of foundation according to ROR.';
COMMENT ON COLUMN dim_university.website IS 'Site according to ROR.';

CREATE TABLE dim_university_alias (
    source VARCHAR NOT NULL,
    name_source VARCHAR NOT NULL,
    university_id VARCHAR NOT NULL,
    PRIMARY KEY (source, name_source)
);
COMMENT ON TABLE dim_university_alias IS 'Names of the universities in the sources that have no common identifier.';
COMMENT ON COLUMN dim_university_alias.source IS 'Source of the name: anqa, cordis, erasmus, decree (annexes on free places) or egov (interactive budget). Names of erasmus, decree and egov are compared by their letters and digits only.';
COMMENT ON COLUMN dim_university_alias.name_source IS 'Name as published, misprints included.';
COMMENT ON COLUMN dim_university_alias.university_id IS 'University.';

CREATE TABLE dim_indicator (
    indicator_id VARCHAR PRIMARY KEY,
    name_hy VARCHAR NOT NULL,
    name_en VARCHAR NOT NULL,
    name_ru VARCHAR NOT NULL,
    unit_code VARCHAR NOT NULL,
    definition_hy VARCHAR NOT NULL,
    definition_en VARCHAR NOT NULL,
    definition_ru VARCHAR NOT NULL
);
COMMENT ON TABLE dim_indicator IS 'Indicators of the universities.';
COMMENT ON COLUMN dim_indicator.indicator_id IS 'Identifier, for example students or works.';
COMMENT ON COLUMN dim_indicator.name_hy IS 'Name in Armenian.';
COMMENT ON COLUMN dim_indicator.name_en IS 'Name in English.';
COMMENT ON COLUMN dim_indicator.name_ru IS 'Name in Russian.';
COMMENT ON COLUMN dim_indicator.unit_code IS 'Unit.';
COMMENT ON COLUMN dim_indicator.definition_hy IS 'What the figure means, in Armenian.';
COMMENT ON COLUMN dim_indicator.definition_en IS 'What the figure means, in English.';
COMMENT ON COLUMN dim_indicator.definition_ru IS 'What the figure means, in Russian.';

CREATE TABLE dim_category (
    dimension VARCHAR NOT NULL,
    code VARCHAR NOT NULL,
    name_hy VARCHAR NOT NULL,
    name_en VARCHAR NOT NULL,
    name_ru VARCHAR NOT NULL,
    territory_code VARCHAR,
    PRIMARY KEY (dimension, code)
);
COMMENT ON TABLE dim_category IS 'Codes of the breakdowns of observations, free places and contracts and of the decisions on accreditation.';
COMMENT ON COLUMN dim_category.dimension IS 'scope, education_level, study_form, sex, citizenship, period_type, accreditation_type, decision, place_type or budget_group.';
COMMENT ON COLUMN dim_category.code IS 'Code used in the data.';
COMMENT ON COLUMN dim_category.name_hy IS 'Name in Armenian.';
COMMENT ON COLUMN dim_category.name_en IS 'Name in English.';
COMMENT ON COLUMN dim_category.name_ru IS 'Name in Russian.';
COMMENT ON COLUMN dim_category.territory_code IS 'City of a branch, for the dimension scope.';

CREATE TABLE observation (
    file_id VARCHAR NOT NULL,
    locator VARCHAR NOT NULL,
    page INTEGER,
    quote VARCHAR,
    university_id VARCHAR,
    indicator_id VARCHAR NOT NULL,
    scope VARCHAR NOT NULL,
    education_level VARCHAR NOT NULL,
    study_form VARCHAR NOT NULL,
    sex VARCHAR NOT NULL,
    citizenship VARCHAR NOT NULL,
    period_type VARCHAR NOT NULL,
    period_start DATE NOT NULL,
    period_end DATE NOT NULL,
    value DOUBLE NOT NULL,
    is_approximate BOOLEAN NOT NULL,
    note VARCHAR,
    PRIMARY KEY (file_id, locator)
);
COMMENT ON TABLE observation IS 'Published figures in long format. One row is one number of one source, repeated publications included.';
COMMENT ON COLUMN observation.file_id IS 'File.';
COMMENT ON COLUMN observation.locator IS 'Place in the file: number of the figure in a report, or institution, year and field of an OpenAlex answer.';
COMMENT ON COLUMN observation.page IS 'Page of a PDF file, from 1 (not the printed number).';
COMMENT ON COLUMN observation.quote IS 'Text around the number. The build checks that it is on the page.';
COMMENT ON COLUMN observation.university_id IS 'University, NULL when the value is for the whole country.';
COMMENT ON COLUMN observation.indicator_id IS 'Indicator.';
COMMENT ON COLUMN observation.scope IS 'Which parts of the university are counted: with or without branches and the college (dim_category).';
COMMENT ON COLUMN observation.education_level IS 'Level of education, all when the source does not split it.';
COMMENT ON COLUMN observation.study_form IS 'all, full_time or part_time.';
COMMENT ON COLUMN observation.sex IS 'all, male or female.';
COMMENT ON COLUMN observation.citizenship IS 'all, armenia or foreign.';
COMMENT ON COLUMN observation.period_type IS 'date, month or semester (state in that time), academic_year or year.';
COMMENT ON COLUMN observation.period_start IS 'First day of the period.';
COMMENT ON COLUMN observation.period_end IS 'Last day of the period.';
COMMENT ON COLUMN observation.value IS 'Value as published.';
COMMENT ON COLUMN observation.is_approximate IS 'TRUE when the source gives a rounded number.';
COMMENT ON COLUMN observation.note IS 'What to know about this number, in English.';

CREATE TABLE accreditation (
    accreditation_id VARCHAR PRIMARY KEY,
    accreditation_type VARCHAR NOT NULL,
    university_id VARCHAR NOT NULL,
    name_source_en VARCHAR NOT NULL,
    name_source_hy VARCHAR NOT NULL,
    programme_source VARCHAR,
    programme_hy VARCHAR,
    programme_en VARCHAR,
    programme_ru VARCHAR,
    decision_code VARCHAR NOT NULL,
    decision_source_en VARCHAR NOT NULL,
    decision_source_hy VARCHAR NOT NULL,
    valid_from DATE,
    valid_to DATE,
    next_accreditation DATE,
    registration_date DATE,
    agency VARCHAR,
    report_no VARCHAR,
    decision_no VARCHAR,
    decision_date DATE,
    order_no VARCHAR,
    order_date DATE,
    revocation_no VARCHAR,
    url VARCHAR NOT NULL,
    file_id VARCHAR NOT NULL
);
COMMENT ON TABLE accreditation IS 'State accreditation register: every decision on a university or on one of its programmes.';
COMMENT ON COLUMN accreditation.accreditation_id IS 'Identifier of the register.';
COMMENT ON COLUMN accreditation.accreditation_type IS 'institutional or programme.';
COMMENT ON COLUMN accreditation.university_id IS 'University.';
COMMENT ON COLUMN accreditation.name_source_en IS 'Name in the English version of the register, as published.';
COMMENT ON COLUMN accreditation.name_source_hy IS 'Name in the Armenian version of the register, as published.';
COMMENT ON COLUMN accreditation.programme_source IS 'Programme as published, usually in Armenian and English together.';
COMMENT ON COLUMN accreditation.programme_hy IS 'Programme in Armenian.';
COMMENT ON COLUMN accreditation.programme_en IS 'Programme in English.';
COMMENT ON COLUMN accreditation.programme_ru IS 'Programme in Russian.';
COMMENT ON COLUMN accreditation.decision_code IS 'positive, conditional or negative.';
COMMENT ON COLUMN accreditation.decision_source_en IS 'Decision as published in English.';
COMMENT ON COLUMN accreditation.decision_source_hy IS 'Decision as published in Armenian.';
COMMENT ON COLUMN accreditation.valid_from IS 'First day of validity.';
COMMENT ON COLUMN accreditation.valid_to IS 'Last day of validity.';
COMMENT ON COLUMN accreditation.next_accreditation IS 'Date of the next accreditation, NULL when the register has none.';
COMMENT ON COLUMN accreditation.registration_date IS 'Date of the entry in the register.';
COMMENT ON COLUMN accreditation.agency IS 'Agency that made the assessment, as published.';
COMMENT ON COLUMN accreditation.report_no IS 'Number of the report.';
COMMENT ON COLUMN accreditation.decision_no IS 'Number of the decision.';
COMMENT ON COLUMN accreditation.decision_date IS 'Date of the decision.';
COMMENT ON COLUMN accreditation.order_no IS 'Number of the order of the minister of education.';
COMMENT ON COLUMN accreditation.order_date IS 'Date of that order.';
COMMENT ON COLUMN accreditation.revocation_no IS 'Number of the document that revokes the certificate, NULL when there is none.';
COMMENT ON COLUMN accreditation.url IS 'Card of the register.';
COMMENT ON COLUMN accreditation.file_id IS 'File.';

CREATE TABLE eu_project (
    project_id VARCHAR PRIMARY KEY,
    programme VARCHAR NOT NULL,
    acronym VARCHAR,
    title_source VARCHAR NOT NULL,
    title_hy VARCHAR,
    title_en VARCHAR,
    title_ru VARCHAR,
    status VARCHAR,
    start_date DATE,
    end_date DATE,
    total_cost_eur DOUBLE,
    ec_contribution_eur DOUBLE,
    funding_scheme VARCHAR,
    topic VARCHAR,
    file_id VARCHAR NOT NULL
);
COMMENT ON TABLE eu_project IS 'Projects of Horizon 2020 and Horizon Europe with at least one participant from Armenia.';
COMMENT ON COLUMN eu_project.project_id IS 'Number of the grant agreement.';
COMMENT ON COLUMN eu_project.programme IS 'Framework programme: H2020 or HORIZON.';
COMMENT ON COLUMN eu_project.acronym IS 'Acronym.';
COMMENT ON COLUMN eu_project.title_source IS 'Title as published.';
COMMENT ON COLUMN eu_project.title_hy IS 'Title in Armenian.';
COMMENT ON COLUMN eu_project.title_en IS 'Title in English.';
COMMENT ON COLUMN eu_project.title_ru IS 'Title in Russian.';
COMMENT ON COLUMN eu_project.status IS 'Status as published: SIGNED, CLOSED or TERMINATED.';
COMMENT ON COLUMN eu_project.start_date IS 'First day.';
COMMENT ON COLUMN eu_project.end_date IS 'Last day.';
COMMENT ON COLUMN eu_project.total_cost_eur IS 'Cost of the whole project in euro, all countries together.';
COMMENT ON COLUMN eu_project.ec_contribution_eur IS 'Contribution of the European Union to the whole project in euro, all countries together.';
COMMENT ON COLUMN eu_project.funding_scheme IS 'Type of action.';
COMMENT ON COLUMN eu_project.topic IS 'Code of the topic.';
COMMENT ON COLUMN eu_project.file_id IS 'File.';

CREATE TABLE eu_participation (
    file_id VARCHAR NOT NULL,
    row_no INTEGER NOT NULL,
    project_id VARCHAR NOT NULL,
    organisation_id VARCHAR NOT NULL,
    university_id VARCHAR,
    name_source VARCHAR NOT NULL,
    tax_id VARCHAR,
    activity_type VARCHAR,
    city_source VARCHAR,
    role VARCHAR NOT NULL,
    ec_contribution_eur DOUBLE,
    net_ec_contribution_eur DOUBLE,
    total_cost_eur DOUBLE,
    has_left BOOLEAN NOT NULL,
    PRIMARY KEY (file_id, row_no)
);
COMMENT ON TABLE eu_participation IS 'Participants from Armenia in the projects of eu_project, universities and all others.';
COMMENT ON COLUMN eu_participation.file_id IS 'File.';
COMMENT ON COLUMN eu_participation.row_no IS 'Number of the row in the file, from 1.';
COMMENT ON COLUMN eu_participation.project_id IS 'Project.';
COMMENT ON COLUMN eu_participation.organisation_id IS 'Identifier of the organisation in CORDIS (PIC).';
COMMENT ON COLUMN eu_participation.university_id IS 'University, NULL for research institutes, companies and public bodies.';
COMMENT ON COLUMN eu_participation.name_source IS 'Name as published.';
COMMENT ON COLUMN eu_participation.tax_id IS 'Taxpayer number from the VAT number of CORDIS.';
COMMENT ON COLUMN eu_participation.activity_type IS 'HES higher education, REC research, PRC company, PUB public body, OTH other. Declared by the participant.';
COMMENT ON COLUMN eu_participation.city_source IS 'City as published.';
COMMENT ON COLUMN eu_participation.role IS 'coordinator, participant, thirdParty, associatedPartner and others, as published.';
COMMENT ON COLUMN eu_participation.ec_contribution_eur IS 'Contribution of the European Union to this participant and its third parties in euro.';
COMMENT ON COLUMN eu_participation.net_ec_contribution_eur IS 'Contribution that stays with this participant in euro.';
COMMENT ON COLUMN eu_participation.total_cost_eur IS 'Cost of the participant in euro.';
COMMENT ON COLUMN eu_participation.has_left IS 'TRUE when the participation has ended before the project.';

CREATE TABLE eu_erasmus_project (
    project_id VARCHAR PRIMARY KEY,
    key_action VARCHAR NOT NULL,
    action_type VARCHAR NOT NULL,
    call_year INTEGER NOT NULL,
    title_source VARCHAR NOT NULL,
    title_hy VARCHAR,
    title_en VARCHAR,
    title_ru VARCHAR,
    status VARCHAR,
    grant_eur DOUBLE,
    countries_source VARCHAR,
    topics VARCHAR,
    url VARCHAR,
    source_list VARCHAR NOT NULL,
    file_id VARCHAR NOT NULL
);
COMMENT ON TABLE eu_erasmus_project IS 'Projects of Erasmus+ since 2014 in which Armenia takes part.';
COMMENT ON COLUMN eu_erasmus_project.project_id IS 'Identifier of the project.';
COMMENT ON COLUMN eu_erasmus_project.key_action IS 'Key action as published: mobility, cooperation, support for policy and others.';
COMMENT ON COLUMN eu_erasmus_project.action_type IS 'Type of action as published, for example capacity building in higher education.';
COMMENT ON COLUMN eu_erasmus_project.call_year IS 'Year of the call for proposals. The lists have no dates of the project.';
COMMENT ON COLUMN eu_erasmus_project.title_source IS 'Title as published.';
COMMENT ON COLUMN eu_erasmus_project.title_hy IS 'Title in Armenian.';
COMMENT ON COLUMN eu_erasmus_project.title_en IS 'Title in English.';
COMMENT ON COLUMN eu_erasmus_project.title_ru IS 'Title in Russian.';
COMMENT ON COLUMN eu_erasmus_project.status IS 'Status as published: ongoing, finalized or terminated.';
COMMENT ON COLUMN eu_erasmus_project.grant_eur IS 'Grant for the whole project in euro after the selection, all countries together. Later changes are not in the source.';
COMMENT ON COLUMN eu_erasmus_project.countries_source IS 'Codes of the participating countries as published, separated by commas.';
COMMENT ON COLUMN eu_erasmus_project.topics IS 'Topics as published, separated by semicolons.';
COMMENT ON COLUMN eu_erasmus_project.url IS 'Card of the project.';
COMMENT ON COLUMN eu_erasmus_project.source_list IS 'List of the European Commission with the project, without the day of its publication.';
COMMENT ON COLUMN eu_erasmus_project.file_id IS 'File.';

CREATE TABLE eu_erasmus_participation (
    file_id VARCHAR NOT NULL,
    row_no INTEGER NOT NULL,
    project_id VARCHAR NOT NULL,
    university_id VARCHAR,
    name_source VARCHAR NOT NULL,
    organisation_type VARCHAR,
    region_source VARCHAR,
    role VARCHAR NOT NULL,
    PRIMARY KEY (file_id, row_no)
);
COMMENT ON TABLE eu_erasmus_participation IS 'Participants from Armenia in the projects of eu_erasmus_project, universities and all others.';
COMMENT ON COLUMN eu_erasmus_participation.file_id IS 'File.';
COMMENT ON COLUMN eu_erasmus_participation.row_no IS 'Number of the participant in the file, from 1.';
COMMENT ON COLUMN eu_erasmus_participation.project_id IS 'Project.';
COMMENT ON COLUMN eu_erasmus_participation.university_id IS 'University, recognised by its name because the source has no identifiers. NULL for schools, companies and public bodies.';
COMMENT ON COLUMN eu_erasmus_participation.name_source IS 'Name as published.';
COMMENT ON COLUMN eu_erasmus_participation.organisation_type IS 'Type of the organisation as published, often empty.';
COMMENT ON COLUMN eu_erasmus_participation.region_source IS 'Region as published.';
COMMENT ON COLUMN eu_erasmus_participation.role IS 'coordinator or partner.';

CREATE TABLE state_place (
    file_id VARCHAR NOT NULL,
    place_no INTEGER NOT NULL,
    table_no INTEGER NOT NULL,
    university_id VARCHAR,
    name_source VARCHAR NOT NULL,
    scope VARCHAR NOT NULL,
    place_type VARCHAR NOT NULL,
    education_level VARCHAR NOT NULL,
    study_form VARCHAR NOT NULL,
    period_start DATE NOT NULL,
    period_end DATE NOT NULL,
    places INTEGER NOT NULL,
    places_targeted INTEGER,
    is_sum_of_programmes BOOLEAN NOT NULL,
    PRIMARY KEY (file_id, place_no)
);
COMMENT ON TABLE state_place IS 'Places with tuition paid by the state (free places) for the admission of one academic year: every institution or branch in the annexes of the decrees of the Government.';
COMMENT ON COLUMN state_place.file_id IS 'Decree or annex, see meta_file.';
COMMENT ON COLUMN state_place.place_no IS 'Number of the institution in the file, in the order of the text.';
COMMENT ON COLUMN state_place.table_no IS 'Number of the table in the file.';
COMMENT ON COLUMN state_place.university_id IS 'University, NULL for research institutes and for places not divided between universities.';
COMMENT ON COLUMN state_place.name_source IS 'Name as printed in the decree.';
COMMENT ON COLUMN state_place.scope IS 'whole: the university has no line for a branch in the same table. main: its branches have their own lines. branch_*: a branch. See dim_category.';
COMMENT ON COLUMN state_place.place_type IS 'What the places are for, see dim_category: regular, ararat, artsakh, military, undivided.';
COMMENT ON COLUMN state_place.education_level IS 'bachelor: the decree on bachelor''s, continuous and integrated programmes, so the places for doctors are here too. master, postgraduate: see dim_category.';
COMMENT ON COLUMN state_place.study_form IS 'full_time or part_time. Only postgraduate places exist in part-time form.';
COMMENT ON COLUMN state_place.period_start IS 'First day of the academic year of the admission: 1 September.';
COMMENT ON COLUMN state_place.period_end IS 'Last day of the academic year of the admission: 31 August.';
COMMENT ON COLUMN state_place.places IS 'Number of places as printed in the line of the institution.';
COMMENT ON COLUMN state_place.places_targeted IS 'Of which targeted places. NULL: not printed.';
COMMENT ON COLUMN state_place.is_sum_of_programmes IS 'The decree prints no number for the institution and places is the sum of its programmes.';

CREATE TABLE state_place_programme (
    file_id VARCHAR NOT NULL,
    place_no INTEGER NOT NULL,
    programme_no INTEGER NOT NULL,
    speciality_code VARCHAR NOT NULL,
    speciality_source VARCHAR NOT NULL,
    speciality_hy VARCHAR,
    speciality_en VARCHAR,
    speciality_ru VARCHAR,
    programme_code VARCHAR,
    programme_source VARCHAR,
    programme_hy VARCHAR,
    programme_en VARCHAR,
    programme_ru VARCHAR,
    places INTEGER NOT NULL,
    places_targeted INTEGER,
    parts_source VARCHAR,
    is_sum_of_parts BOOLEAN NOT NULL,
    PRIMARY KEY (file_id, place_no, programme_no)
);
COMMENT ON TABLE state_place_programme IS 'Free places of the institutions of state_place by speciality and programme.';
COMMENT ON COLUMN state_place_programme.file_id IS 'Decree or annex, see meta_file.';
COMMENT ON COLUMN state_place_programme.place_no IS 'Institution, see state_place.';
COMMENT ON COLUMN state_place_programme.programme_no IS 'Number of the line of the institution.';
COMMENT ON COLUMN state_place_programme.speciality_code IS 'Code of the speciality as printed. The last digit is the level: 6 bachelor''s, 7 master''s or integrated. Postgraduate specialities have codes of the list of scientific specialities.';
COMMENT ON COLUMN state_place_programme.speciality_source IS 'Name of the speciality as printed.';
COMMENT ON COLUMN state_place_programme.speciality_hy IS 'Name of the speciality in Armenian.';
COMMENT ON COLUMN state_place_programme.speciality_en IS 'Name of the speciality in English.';
COMMENT ON COLUMN state_place_programme.speciality_ru IS 'Name of the speciality in Russian.';
COMMENT ON COLUMN state_place_programme.programme_code IS 'Code of the programme as printed. NULL: the decree gives the places by speciality only or prints no code.';
COMMENT ON COLUMN state_place_programme.programme_source IS 'Name of the programme as printed.';
COMMENT ON COLUMN state_place_programme.programme_hy IS 'Name of the programme in Armenian.';
COMMENT ON COLUMN state_place_programme.programme_en IS 'Name of the programme in English.';
COMMENT ON COLUMN state_place_programme.programme_ru IS 'Name of the programme in Russian.';
COMMENT ON COLUMN state_place_programme.places IS 'Number of places as printed.';
COMMENT ON COLUMN state_place_programme.places_targeted IS 'Of which targeted places. NULL: not printed.';
COMMENT ON COLUMN state_place_programme.parts_source IS 'Languages, instruments or sports of the programme with their numbers of places, in Armenian as printed.';
COMMENT ON COLUMN state_place_programme.is_sum_of_parts IS 'The decree prints numbers only for the parts of the programme and places is their sum.';

CREATE TABLE state_place_total (
    file_id VARCHAR NOT NULL,
    table_no INTEGER NOT NULL,
    places INTEGER NOT NULL,
    places_part_time INTEGER,
    places_targeted INTEGER,
    PRIMARY KEY (file_id, table_no)
);
COMMENT ON TABLE state_place_total IS 'Totals printed in the tables of the decrees, for the check of state_place.';
COMMENT ON COLUMN state_place_total.file_id IS 'Decree or annex, see meta_file.';
COMMENT ON COLUMN state_place_total.table_no IS 'Number of the table in the file.';
COMMENT ON COLUMN state_place_total.places IS 'Printed total of places. In the postgraduate decrees: full-time places.';
COMMENT ON COLUMN state_place_total.places_part_time IS 'Printed total of part-time places.';
COMMENT ON COLUMN state_place_total.places_targeted IS 'Printed total of targeted places.';

CREATE TABLE state_contract (
    file_id VARCHAR NOT NULL,
    page_year INTEGER NOT NULL,
    contract_number VARCHAR NOT NULL,
    contract_group_id VARCHAR NOT NULL,
    reference_number VARCHAR,
    university_id VARCHAR,
    name_source VARCHAR NOT NULL,
    contract_amd DOUBLE NOT NULL,
    paid_amd DOUBLE NOT NULL,
    advance_amd DOUBLE,
    paid_advance_amd DOUBLE,
    start_date DATE,
    end_date DATE,
    snapshot_date DATE NOT NULL,
    group_code VARCHAR,
    subgroup_code VARCHAR,
    class_code VARCHAR,
    program_code VARCHAR,
    group_name_hy VARCHAR,
    group_name_en VARCHAR,
    group_name_ru VARCHAR,
    ministry_name_hy VARCHAR,
    ministry_name_en VARCHAR,
    ministry_name_ru VARCHAR,
    item_code VARCHAR,
    item_name_hy VARCHAR,
    item_name_en VARCHAR,
    item_name_ru VARCHAR,
    PRIMARY KEY (file_id, page_year, contract_number)
);
COMMENT ON TABLE state_contract IS 'Contracts of state bodies with universities from the interactive budget of the Government, with the line of the state budget that pays for them.';
COMMENT ON COLUMN state_contract.file_id IS 'Source file, see meta_file.';
COMMENT ON COLUMN state_contract.page_year IS 'Year in the heading of the page of the interactive budget. The page of 2026 shows the contracts of 2025, use the year of snapshot_date.';
COMMENT ON COLUMN state_contract.contract_number IS 'Number of the contract in the treasury system.';
COMMENT ON COLUMN state_contract.contract_group_id IS 'Line of the budget to which the contract belongs, within page_year.';
COMMENT ON COLUMN state_contract.reference_number IS 'Number given to the contract by the state body.';
COMMENT ON COLUMN state_contract.university_id IS 'University, NULL for a contractor with the word university in its name that is not in dim_university.';
COMMENT ON COLUMN state_contract.name_source IS 'Name of the contractor as published, often cut after about 40 characters and broken by spaces.';
COMMENT ON COLUMN state_contract.contract_amd IS 'Value of the contract, drams.';
COMMENT ON COLUMN state_contract.paid_amd IS 'Paid by snapshot_date, drams.';
COMMENT ON COLUMN state_contract.advance_amd IS 'Advance under the contract, drams.';
COMMENT ON COLUMN state_contract.paid_advance_amd IS 'Advance paid by snapshot_date, drams.';
COMMENT ON COLUMN state_contract.start_date IS 'First day of the contract.';
COMMENT ON COLUMN state_contract.end_date IS 'Last day of the contract.';
COMMENT ON COLUMN state_contract.snapshot_date IS 'Day on which the state of the contracts is shown.';
COMMENT ON COLUMN state_contract.group_code IS 'Division of the functional classification of the budget, see dim_category (budget_group). NULL with all the columns below: the source shows the contracts and the budget of the year as of different days and the line is not known (2020).';
COMMENT ON COLUMN state_contract.subgroup_code IS 'Group of the functional classification.';
COMMENT ON COLUMN state_contract.class_code IS 'Class of the functional classification.';
COMMENT ON COLUMN state_contract.program_code IS 'Code of the budget programme within the class.';
COMMENT ON COLUMN state_contract.group_name_hy IS 'What the budget line pays for, in Armenian as published.';
COMMENT ON COLUMN state_contract.group_name_en IS 'What the budget line pays for, in English, translation of the project arm-egov-budget.';
COMMENT ON COLUMN state_contract.group_name_ru IS 'What the budget line pays for, in Russian, translation of the project arm-egov-budget.';
COMMENT ON COLUMN state_contract.ministry_name_hy IS 'State body that pays, in Armenian as published.';
COMMENT ON COLUMN state_contract.ministry_name_en IS 'State body that pays, in English.';
COMMENT ON COLUMN state_contract.ministry_name_ru IS 'State body that pays, in Russian.';
COMMENT ON COLUMN state_contract.item_code IS 'Code of the economic classification.';
COMMENT ON COLUMN state_contract.item_name_hy IS 'Kind of expenditure, in Armenian as published.';
COMMENT ON COLUMN state_contract.item_name_en IS 'Kind of expenditure, in English.';
COMMENT ON COLUMN state_contract.item_name_ru IS 'Kind of expenditure, in Russian.';

CREATE TABLE translation (
    source_text VARCHAR PRIMARY KEY,
    source_lang VARCHAR NOT NULL,
    hy VARCHAR,
    en VARCHAR,
    ru VARCHAR,
    method VARCHAR,
    reviewed BOOLEAN NOT NULL
);
COMMENT ON TABLE translation IS 'Translation memory used by the dimensions and titles.';
COMMENT ON COLUMN translation.source_text IS 'Text as published.';
COMMENT ON COLUMN translation.source_lang IS 'Language of the published text.';
COMMENT ON COLUMN translation.hy IS 'Armenian text.';
COMMENT ON COLUMN translation.en IS 'English text.';
COMMENT ON COLUMN translation.ru IS 'Russian text.';
COMMENT ON COLUMN translation.method IS 'Where the translation comes from: official, a model name, assistant or manual.';
COMMENT ON COLUMN translation.reviewed IS 'TRUE only when a person has checked the translation.';

CREATE TABLE qc_summary (
    check_name VARCHAR PRIMARY KEY,
    status VARCHAR NOT NULL,
    details VARCHAR NOT NULL
);
COMMENT ON TABLE qc_summary IS 'Results of the quality checks of the build.';
COMMENT ON COLUMN qc_summary.check_name IS 'Name of the check.';
COMMENT ON COLUMN qc_summary.status IS 'OK, WARN (a property of the source) or ERROR (stops the build).';
COMMENT ON COLUMN qc_summary.details IS 'Number of cases and an explanation.';

# Data quality

**English** | [Հայերեն](../hy/data_quality.md) | [Русский](../ru/data_quality.md)

Every build runs `sql/qc.sql` and stores the results in `qc_summary` (`make qc`). `ERROR` keeps the previous database in place; `WARN` is a property of the source and is explained below.

## Before comparing universities

- **Coverage.** Numbers of students exist only for the universities that publish them with a date. The largest ones, among them Yerevan State University, are missing. Do not rank universities by `students`, and do not read an empty field as zero.
- **What is counted.** `scope` says whether branches and the college are included. The University of Economics prints 10,371 students on 1 December 2025 and does not say whether the college is among them, hence `unspecified`.
- **When.** `period_type` separates a date, a month, a semester, an academic year and a calendar year. `students_avg` is an average over the year and is a separate indicator.
- **Admitted or offered.** `admitted` are people who started their studies. The American University also prints the number of applicants it agreed to take: `admission_offers`.
- **Graduates.** The American University counts degrees granted from 1 July to 30 June, and some years leave out the graduates of August. The University of Economics counts a calendar year and includes people who finished their courses in earlier years.

## Checks

| Check | What it verifies |
|---|---|
| `source_files`, `documents_downloaded` | the collection is not empty and every document has a file |
| `observations`, `registers` | figures, decisions on accreditation and European projects are loaded |
| `quotes` | every figure of a report has a page and a quote; the parser has found the quote on that page |
| `references`, `periods`, `values` | universities, indicators, territories and codes exist; periods and numbers are possible |
| `sex_adds_up`, `citizenship_adds_up`, `branches_add_up` | parts equal the printed total |
| `revised_values` | figures that differ between publications |
| `incomplete_periods` | periods that had not ended on the day of the collection |
| `coverage_students`, `identifiers` | accredited universities without a number of students, universities without a taxpayer number |
| `documents_removed` | documents gone from the site |
| `translation_coverage`, `personal_data` | every name exists in three languages; no e-mail addresses |

## Warnings of the current build

- `citizenship_adds_up`: in some factsheets of the American University the citizens of Armenia and other citizens do not give the printed total. In autumn 2024 the master's programmes have 418 students, but 389 citizens of Armenia and 60 others. For staff in 2020 the factsheet itself says that the citizenship of some people is not known. The totals agree with men and women; use the split by citizenship with care.
- `incomplete_periods`: the current year of OpenAlex and the current academic year. `is_period_complete` marks them, and `v_university` uses the last complete year of publications.
- `coverage_students`: accredited universities whose number of students is not published with a date or could not be collected; see [sources](sources.md).
- `identifiers`: taxpayer numbers that are not established. They are left empty rather than guessed.

## Known problems of the sources

- **Accreditation.** `is_valid` refers to the day of the collection. The register keeps entries of institutions that no longer work, for example the universities of Artsakh, so a valid term does not mean that the institution is open. Decisions of foreign agencies are in the register with their name in `agency`.
- **Renamed institutions.** The Educational Complex of the Police and that of the Ministry of Internal Affairs, and the Vazgen Sargsyan Military University and Military Academy, are each one institution here. This is our reading of the names, not a statement of the register.
- **Names.** The Armenian names of the Northwest International University and of the Anania Shirakatsi University are ours: the sources give only English ones.
- **OpenAlex.** Works are attributed by the affiliation written in the paper, so universities whose authors publish in Armenian journals without identifiers are underestimated. A work of two universities counts in both: do not add them up. The conservatory and several small institutions have no identifier there.
- **CORDIS.** `activity_type` is declared by the participant. `ec_contribution_eur` includes third parties; use `net_ec_contribution_eur` for the money of one participant. An amount of the whole project covers all countries.
- **Academy of Fine Arts.** The academic year 2018/19 is in none of the reports. The report of 2017 prints the heading 2015–2016 twice; the second column is 2016–2017, as in the report of 2016. Students by level and by campus exist only for 2013/14 and 2014/15, and master's admissions of later years are not loaded. The numbers of 2012 have no date and leave out Gyumri, so there is no total for that year. The split into state-funded and paid places is in the reports, but not in the database.
- **University of Economics.** The averages by level do not include students of programmes in English (84 in 2024 and 76 in 2025), so the parts are smaller than the total by that number. Admissions of 2021–2025 are read from the labels of a chart. The shares of graduates by form of study in the report add up to 106% and are not loaded.
- **French University.** The numbers come from an assessment report and the last one is given as "roughly 2,000" (`is_approximate`).
- **Vanadzor State University.** The report of 2025 gives the "current" number without a date.

## Checking a value by hand

Find the value in `v_observation`: it has `source_url`, `page` and `quote`. Open the file on that page (counted from the first page of the PDF, not by the printed number) and look for the quote.

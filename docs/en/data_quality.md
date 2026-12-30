# Data quality

**English** | [Հայերեն](../hy/data_quality.md) | [Русский](../ru/data_quality.md)

Every build runs `sql/qc.sql` and stores the results in `qc_summary` (`make qc`). `ERROR` keeps the previous database in place; `WARN` is a property of the source and is explained below.

## Before comparing universities

- **Coverage.** Numbers of students exist only for the universities that publish them with a date. The largest ones, among them Yerevan State University, are missing. Do not rank universities by `students`, and do not read an empty field as zero.
- **What is counted.** `scope` says whether branches and the college are included. The University of Economics prints 10,371 students on 1 December 2025 and does not say whether the college is among them, hence `unspecified`.
- **When.** `period_type` separates a date, a month, a semester, an academic year and a calendar year. `students_avg` is an average over the year and is a separate indicator.
- **Admitted or offered.** `admitted` are people who started their studies. The American University also prints the number of applicants it agreed to take: `admission_offers`.
- **Graduates.** The American University counts degrees granted from 1 July to 30 June, and some years leave out the graduates of August. The University of Economics counts a calendar year and includes people who finished their courses in earlier years.
- **Free places.** They are the places of one admission that the state pays for, not the number of students who study free of charge and not the number of people admitted. Targeted places are included in the total. The bachelor's decree also has the integrated programmes, among them general medicine (codes that end with 7).
- **State contracts.** They are not the budget of a university. About two thirds of the money goes to the Medical University for medical services, and most of the rest pays for school education ("General education", "Special education"), in our reading of the budget lines for the schools at the universities. Look at `budget_group` and `purpose`. Amounts are in drams of the year.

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
| `places_totals`, `places_programmes`, `places_coverage` | institutions give the printed total of a table, programmes give the printed number of an institution (a difference above 5 is an error), every year has the three decrees |
| `contracts_values`, `contracts_dates`, `contracts_names`, `contracts_purpose`, `contracts_coverage` | payments do not exceed the value, dates are possible, contractors are known, the line of the budget is known, years are complete |
| `erasmus_names`, `erasmus_participants` | organisations of Erasmus+ that look like a university but are not recognised; projects that name Armenia but no participant from it |
| `documents_removed` | documents gone from the site |
| `translation_coverage`, `personal_data` | every name exists in three languages; no e-mail addresses |

## Warnings of the current build

- `citizenship_adds_up`: in some factsheets of the American University the citizens of Armenia and other citizens do not give the printed total. In autumn 2024 the master's programmes have 418 students, but 389 citizens of Armenia and 60 others. For staff in 2020 the factsheet itself says that the citizenship of some people is not known. The totals agree with men and women; use the split by citizenship with care.
- `incomplete_periods`: the current year of OpenAlex and the current academic year. `is_period_complete` marks them, and `v_university` uses the last complete year of publications.
- `coverage_students`: accredited universities whose number of students is not published with a date or could not be collected; see [sources](sources.md).
- `identifiers`: taxpayer numbers that are not established. They are left empty rather than guessed.
- `places_totals`: the bachelor's decree for 2025/26 prints 2,118 places in the main table, but its institutions have 2,120. The numbers of the institutions are kept.
- `places_programmes`: six numbers of institutions differ from the sum of their programmes by 1 to 4 places: Yerevan State University (314 and 310) and the educational centre of the National Academy of Sciences (17 and 16) in the master's decree for 2021/22, the Agrarian University (72 and 73) in that for 2022/23, the Institute of Physical Culture (56 and 60) in the bachelor's decrees for 2024/25 and 2025/26, Brusov University (65 and 68) in that for 2026/27. `state_place.places` is the printed number.
- `contracts_coverage`: the interactive budget has no contracts of 2018 and shows those of 2020 as of 29 March and those of 2025 as of 12 September. `is_year_complete` marks this, and `v_university` uses the last complete year.
- `contracts_dates`: ten contracts of the Academy of Public Administration end on 25 December, one to three days before they begin. The dates are kept as published.
- `contracts_purpose`: the site shows the contracts of 2020 as of 29 March and the budget of that year as of 17 August, and the numbers that connect them mean other lines. With them the contracts of the Medical University would be business trips of the Ministry of Environment. The 20 contracts of 2020 therefore have no purpose, ministry or division; `v_state_contract_year` counts them in `paid_unknown_amd`.
- `contracts_names`: seven contracts whose contractor is called a university but is not one of `dim_university` or cannot be told, for example "State University of Armenia" without a city, a university in Kyiv, a school and a publishing house. They stay with an empty `university_id`.

## Known problems of the sources

- **Accreditation.** `is_valid` refers to the day of the collection. The register keeps entries of institutions that no longer work, for example the universities of Artsakh, so a valid term does not mean that the institution is open. Decisions of foreign agencies are in the register with their name in `agency`.
- **Renamed institutions.** The Educational Complex of the Police and that of the Ministry of Internal Affairs, and the Vazgen Sargsyan Military University and Military Academy, are each one institution here. This is our reading of the names, not a statement of the register.
- **Names.** The Armenian names of the Northwest International University and of the Anania Shirakatsi University are ours: the sources give only English ones.
- **OpenAlex.** Works are attributed by the affiliation written in the paper, so universities whose authors publish in Armenian journals without identifiers are underestimated. A work of two universities counts in both: do not add them up. The conservatory and several small institutions have no identifier there.
- **CORDIS.** `activity_type` is declared by the participant. `ec_contribution_eur` includes third parties; use `net_ec_contribution_eur` for the money of one participant. An amount of the whole project covers all countries.
- **Erasmus+.** The lists have no identifiers of organisations, so a university is recognised only by its whole name; other spellings are added to `aliases.csv`. There are no dates of the projects, only the year of the call. `grant_eur` is the grant of the whole project for all countries, as awarded after the selection: do not add it up over participants. A list has at most a hundred partners of a project.
- **Academy of Fine Arts.** The academic year 2018/19 is in none of the reports. The report of 2017 prints the heading 2015–2016 twice; the second column is 2016–2017, as in the report of 2016. Students by level and by campus exist only for 2013/14 and 2014/15, and master's admissions of later years are not loaded. The numbers of 2012 have no date and leave out Gyumri, so there is no total for that year. The split into state-funded and paid places is in the reports, but not in the database.
- **University of Economics.** The averages by level do not include students of programmes in English (84 in 2024 and 76 in 2025), so the parts are smaller than the total by that number. Admissions of 2021–2025 are read from the labels of a chart. The shares of graduates by form of study in the report add up to 106% and are not loaded.
- **French University.** The numbers come from an assessment report and the last one is given as "roughly 2,000" (`is_approximate`).
- **Vanadzor State University.** The report of 2025 gives the "current" number without a date.
- **Decrees on free places.** The database has the text of each decree as arlis.am showed it on the day of the collection. The master's decree of 2021 includes the changes of 10 June 2021. The places of the Ministry of Defence differ much from year to year, and the lines `place_type = 'undivided'` (schools abroad, the programme "I have the honour") belong to no university. In the postgraduate decree for 2024/25 the institutes of the National Academy of Sciences share one cell and one number, so its educational centre has no number of its own that year. The names of languages, instruments and sports in `parts_source` are in Armenian only.
- **Interactive budget.** From 2024 most contracts of the health sector are missing: 115.8 billion drams were paid under them to all contractors in 2023 and 28.6 billion in 2024. The Medical University therefore falls from 3.4 billion drams of health payments to nothing. This is a change of the source, not a proven loss of money, so do not compare totals before and after 2024. A page is called by the year of its heading in `page_year`; the page of 2026 shows contracts of 2025, so `contract_year` is the year of `snapshot_date`. Names of contractors are cut and broken by spaces, and a contract with a badly cut name can be missing.

## Checking a value by hand

Find the value in `v_observation`: it has `source_url`, `page` and `quote`. Open the file on that page (counted from the first page of the PDF, not by the printed number) and look for the quote.

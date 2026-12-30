# Changelog

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Versions describe the code and
the schema; data snapshots are published separately under the tags `data-YYYY-MM-DD`.

## [Unreleased]

### Added

- State accreditation register of ANQA: institutions and programmes, in English and Armenian.
- Students, admissions, graduates and staff: factsheets of the American University of Armenia since 2012, reports of the State Academy
  of Fine Arts and of the State University of Economics, assessment reports of ANQA, national totals of Armstat. Every figure has its
  page and quote.
- Publications and citations by year (OpenAlex), identifiers (ROR), projects of Horizon 2020 and Horizon Europe (CORDIS).
- Free places paid by the state for 2021/22–2026/27: 17 decrees of the Government with the places of every university, branch, speciality
  and programme, compared with the printed totals (`v_state_place_year`, `v_state_place`, `v_state_place_programme`).
- State contracts with universities since 2016 from the interactive budget, through arm-egov-budget, with the line of the budget that
  pays for them (`v_state_contract_year`, `v_state_contract`).
- `v_university`: one row per university with its latest figures.
- Collector and tables for the projects of Erasmus+ since 2014 (`v_erasmus_participation`, `n_erasmus_projects` in `v_university`). They are empty until the
  next collection: the European Commission has closed the files until 4 January 2027.

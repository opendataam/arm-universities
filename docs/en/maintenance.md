# Maintenance

**English** | [Հայերեն](../hy/maintenance.md) | [Русский](../ru/maintenance.md)

## Updating the data

```bash
make catalog fetch       # new and changed files
make build               # fails on an unknown layout and leaves the previous database in place
make translate           # only missing texts, with LM Studio
make build qc            # final database and its checks
make docs notebook test
make snapshot
```

`make all` runs the whole sequence without the tests. Most sources change once a year: annual reports are due by 1 May, the Armstat file for 2025 is dated 1 October 2026 and the factsheet of the American University for 2025–2026 is dated 19 November 2026. ANQA adds decisions during the whole year, OpenAlex changes every day. A collection in May and another one in December catch the yearly figures.

## Translations

`make translate` sends missing texts to the local LM Studio server (`lms server start`, model `translategemma-12b-it`) and stores the answers in `data/translations/labels.csv`. Answers in the wrong script, questions and repeated prompts are rejected and the field stays empty. `make translate OFFLINE=1` only adds the missing texts to the file. Corrections go to `data/translations/overrides.csv`; the rules are in [GLOSSARY.md](../../data/translations/GLOSSARY.md).

## New figures and layouts

A figure of a new report is a new line of `data/reference/report_figures.csv`: the file name, the page counted from the first page of the PDF, the quote exactly as the text of the page gives it, and the position of the number in the quote. A new university gets a line in `universities.csv`, and its name in the register or in CORDIS a line in `aliases.csv`; an unknown name stops the build. A new report with a fixed address is added to `DOCUMENTS` in `config.py`.

An organisation of Erasmus+ that `erasmus_names` reports and that is a university gets a line with the source `erasmus` in `aliases.csv`; an unknown name does not stop the build, because most participants are not universities.

Decrees on free places come out between March and June, three a year: bachelor's, master's, postgraduate. Find them on [arlis.am](https://www.arlis.am/) by the words of the title and add the number of the act, the level, the year, the number and the date of the decree to `DECREES` in `config.py`. If the page has no tables, the annexes are PDF files: add them to `DECREE_ANNEXES`. A new name of a university gets a line with the source `decree` in `aliases.csv`; contractors of the interactive budget have the source `egov` and are looked for again only by `make fetch`. `v_state_contract` with an empty `university_id` shows the names to look at.

`LayoutError` names the file and the page. Look at them, add the narrowest rule or a new module in `src/arm_universities/parsers/` and a test with a small synthetic text in `tests/test_parsers.py`. Then rebuild the whole database and compare several values with the source.

A document that a site refuses to give to the collector is not downloaded in another way: list it in [sources](sources.md).

## Schema

Tables are in `sql/schema.sql`, views in `sql/views.sql`, checks in `sql/qc.sql`. Migrations are not needed: the database is always rebuilt. Other projects read the `v_` views, so a removed or renamed column belongs in `CHANGELOG.md`.

## Releases

```bash
make snapshot            # Parquet files and the compressed database, both verified
make release             # files, checksums and notes in data/release/
```

`make release` needs a committed tree and prints the `gh release create` command. The tag is `data-YYYY-MM-DD`, the date of the collection.

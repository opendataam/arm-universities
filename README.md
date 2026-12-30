# Universities of Armenia

**English** | [Հայերեն](README.hy.md) | [Русский](README.ru.md)

A reproducible collector, source archive and trilingual [DuckDB](https://duckdb.org/) database of figures on the universities of Armenia, joined from the state accreditation register, the reports of the universities, Armstat, the decrees and the budget of the Government and international databases.

The database covers accreditation (institutions and programmes), students, admissions and graduates, staff, publications by year, European research projects, free places paid by the state and state contracts. Every figure keeps its date, what it counts, the page and a quote. Numbers of students are available only for the universities that publish them with a date: see [what is not collected](docs/en/sources.md#what-is-not-collected).

<!-- stats:start -->
| Figure | Value |
|---|---|
| Collected on | 2026-12-30 |
| Source files | 58 |
| Universities and other institutions | 47 |
| Figures | 1,917 |
| Decisions on accreditation | 111 |
| Participations in EU projects | 89 |
| Institutions in the decrees on free places, all years | 772 |
| State contracts | 809 |
| Periods | 2010-01-01 – 2026-12-31 |
| Quality checks | 16 OK, 10 WARN |
<!-- stats:end -->

## Get the data

The database, the Parquet files and the source archive are attached to every [release](https://github.com/opendataam/arm-universities/releases) with `SHA256SUMS`.

```bash
git clone https://github.com/opendataam/arm-universities.git
cd arm-universities
make install     # Python 3.12 environment, needs uv
make download    # data/arm_universities.duckdb of the latest release
```

## Query

```sql
SELECT name_en, accreditation_valid_to, students, students_period_end, works, works_year, n_eu_projects
FROM v_university
WHERE is_accredited
ORDER BY works DESC NULLS LAST;
```

`v_university` has one row per university with its latest figures; `v_observation_latest` has every figure by year and breakdown, and `v_observation` all publications of it. Keep `scope`, `education_level`, `sex` and `citizenship` in every query: totals stand next to their parts. Read [data quality](docs/en/data_quality.md) before comparing universities.

## Build

```bash
make all         # catalog, fetch, build, translate, build, docs, notebook, snapshot
make build qc    # rebuild from the local sources and show the quality checks
```

Missing translations are filled by a local model in [LM Studio](https://lmstudio.ai/); see [maintenance](docs/en/maintenance.md).

## Documentation

- [Sources](docs/en/sources.md): what is published and how it is collected
- [Database](docs/en/database.md): tables, views, identifiers, examples
- [Data quality](docs/en/data_quality.md): checks, known problems, how to read the figures
- [Maintenance](docs/en/maintenance.md): updating, translations, new layouts, releases
- [Data dictionary](docs/data_dictionary.md) and [source inventory](docs/en/inventory.md), both generated
- [Notebook with examples](docs/en/examples.ipynb)

## Repository layout

- `src/arm_universities/`: collector, parsers, build, translation, documentation, snapshots and releases
- `sql/`: schema, views and quality checks
- `data/catalog/`: pages, documents and files with addresses and SHA-256
- `data/raw/`: the source files as downloaded
- `data/translations/`: translation memory, corrections and glossary
- `docs/`: documentation and notebooks in three languages

## License

- Code (`src/`, `scripts/`, `sql/`, `tests/`, `Makefile` and the code cells of the notebooks): [MIT](LICENSE).
- Data and documentation (the database and its snapshots, `data/catalog/`, `data/translations/`, `docs/`): [CC BY 4.0](LICENSE-DATA). Credit: Universities of Armenia, Open Data Armenia, <https://github.com/opendataam/arm-universities>.
- The source files in `data/raw/` are published by ANQA, the universities, Armstat, the Government of Armenia, OpenAlex, ROR and the European Commission and are not covered by these licenses. This project does not replace the official publications.

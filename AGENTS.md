# AGENTS.md - arm-universities

Rules for AI coding agents (Claude Code, Codex, Kimi, MiniMax, ZCode and others) working in this repository.
It was created from [arm-repo-template](https://github.com/opendataam/arm-repo-template) and is developed on Windows, Linux and WSL.

## Environment
- Python 3.12 managed by **uv**. Create or update the environment only with `make install`. Do not create other environments and do not install into a global interpreter.
- `.venv/` is never committed or copied between Windows and WSL.
- Run tasks with `make` from the repository root (`make help` lists them). Without make: `PYTHONPATH=src <venv python> -m arm_universities <command>`, with `PYTHONUTF8=1` on Windows.
- Translation uses only the local LM Studio server at `http://127.0.0.1:1234` (model `translategemma-12b-it`). Never send texts to external translation or LLM services.

## Pipeline
`catalog` (pages and links) → `fetch` (files) → `build` (database) → `translate` → `build` → `docs` → `notebook` → `snapshot` → `release`

- Every step reads only the results of the previous ones. `build` and everything after it work without the network, except `translate`, which needs LM Studio.
- The database is always rebuilt from `data/raw/`; never change the `.duckdb` file by hand.

## Data
- `data/raw/`, `data/catalog/` and `data/translations/` are expensive to recreate. Do not delete or rewrite them unless the task is about them.
- Values are stored as published: no scaling, no rounding, no corrections, no filling of gaps. A missing-value mark is a `status`, never a zero.
- A parser fails on what it does not know (`LayoutError`). Do not catch the error and do not weaken a check to make the build pass: look at the cell, add the narrowest rule and a test for it.
- Never turn an `ERROR` of `sql/qc.sql` into a `WARN`. Describe every `WARN` in `docs/*/data_quality.md`.
- Corrections of translations go to `data/translations/overrides.csv`. `reviewed = true` is written only by a person. Follow `data/translations/GLOSSARY.md`.
- Personal data of private persons and contact details are not loaded into the database.
- A figure of a report is a line of `data/reference/report_figures.csv` with its page and quote. Figures without a date (counters on sites of universities) are not loaded.
- A site that refuses the collector (`robots.txt`, HTTP 403 or 406) is not collected in another way and the User-Agent stays honest. List it in `docs/*/sources.md`.

## Code and documentation
- Tables, views and columns need a comment in SQL; `docs/data_dictionary.md` is generated from them. No semicolons inside SQL comments.
- Documentation exists in English, Armenian and Russian. A change of one version changes all three.
- Do not edit generated files: `docs/data_dictionary.md`, `docs/*/inventory.md`, `docs/*/examples.ipynb` and the figures between `<!-- stats:start -->` and `<!-- stats:end -->` in the README files.
- Keep the Makefile working in PowerShell, cmd, Git Bash and Linux: no `VAR=value command`, no `rm`, no `test`.
- Logs and scratch files go to `data/logs/` or the system temporary directory, never to the repository root. Line endings are LF.

## Before finishing
- `make lint test`; after a change of parsers or SQL also `make build qc`, then `make test` again on the new database.
- After an update of the data: `make docs notebook snapshot`, an entry in `CHANGELOG.md`.
- Commit, push and publish releases only when the user asks. Small commits with clear messages; never rewrite history or force-push.

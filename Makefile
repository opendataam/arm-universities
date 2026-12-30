VENV ?= .venv
ifeq ($(OS),Windows_NT)
VENV_PY := $(VENV)/Scripts/python.exe
else
VENV_PY := $(VENV)/bin/python
endif
# The project environment when it exists, otherwise the Python on PATH (CI).
PY ?= $(if $(wildcard $(VENV_PY)),$(VENV_PY),python)
RUN = $(PY) -m arm_universities

# Exported instead of `VAR=value command`, which cmd.exe does not understand.
export PYTHONPATH := src
export PYTHONUTF8 := 1

.PHONY: help install all catalog fetch build translate docs notebooks-generate notebook lab snapshot decompress release download qc lint test clean

help:
	@echo "make install    create $(VENV) with uv and install the package"
	@echo "make all        catalog, fetch, build, translate, build, docs, notebook, snapshot"
	@echo "make catalog    collect the source pages and the document links"
	@echo "make fetch      download new and changed files"
	@echo "make build      rebuild data/arm_universities.duckdb from the local sources"
	@echo "make translate  fill missing hy/en/ru translations with local LM Studio (OFFLINE=1 only lists them)"
	@echo "make docs       generate inventories, the data dictionary and the README figures"
	@echo "make notebook   execute docs/{en,hy,ru}/examples.ipynb and save the outputs"
	@echo "make lab        open a notebook in JupyterLab (LANG=en, hy or ru)"
	@echo "make snapshot   export verified Parquet files and the compressed database"
	@echo "make decompress restore the database from the local snapshot"
	@echo "make release    stage release files in data/release/ (clean git tree, TAG=data-YYYY-MM-DD)"
	@echo "make download   get the database of the latest GitHub release"
	@echo "make qc         show the quality checks"
	@echo "make lint       run ruff"
	@echo "make test       run the tests"
	@echo "make clean      remove the working database and temporary files"

install:
	uv venv --allow-existing --python 3.12 $(VENV)
	uv pip install --python $(VENV_PY) -e ".[dev,notebook]"

# Recursive calls: make runs a prerequisite only once, so `all: build translate build` would skip the second
# build, the one that loads the new translations.
all:
	$(MAKE) catalog
	$(MAKE) fetch
	$(MAKE) build
	$(MAKE) translate
	$(MAKE) build
	$(MAKE) docs
	$(MAKE) notebook
	$(MAKE) snapshot

catalog fetch build docs snapshot decompress download qc clean:
	$(RUN) $@

translate:
	$(RUN) translate $(if $(filter 1 true yes,$(OFFLINE)),--offline)

release:
	$(RUN) release $(if $(TAG),--tag $(TAG))

notebooks-generate:
	$(PY) scripts/generate_notebooks.py

notebook:
	$(PY) scripts/run_notebook.py

NOTEBOOK_LANG := $(if $(filter en hy ru,$(LANG)),$(LANG),en)
lab:
	$(PY) -m jupyter lab --config scripts/jupyter_lab_config.py docs/$(NOTEBOOK_LANG)/examples.ipynb

lint:
	$(PY) -m ruff check src scripts tests

test:
	$(PY) -m pytest

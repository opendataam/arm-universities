"""The documentation exists in three languages, its links resolve and nothing of the template is left."""

import re

import pytest

from arm_universities import config

LANGS = ("en", "hy", "ru")
READMES = {"en": "README.md", "hy": "README.hy.md", "ru": "README.ru.md"}
GUIDES = ("sources.md", "database.md", "data_quality.md", "maintenance.md")
LETTERS = {"hy": "[ա-ֆ]", "ru": "[а-я]"}
IS_TEMPLATE = config.NAME == "arm_" + "dataset"


def documents():
    return [*(config.ROOT / name for name in READMES.values()), *(config.DOCS_DIR / lang / name for lang in LANGS for name in GUIDES)]


def test_every_guide_exists_and_is_translated():
    for path in documents():
        assert path.exists(), path
    for lang, letters in LETTERS.items():
        for path in (config.ROOT / READMES[lang], *(config.DOCS_DIR / lang / name for name in GUIDES)):
            assert len(re.findall(letters, path.read_text(encoding="utf-8"))) > 300, f"{path} is not translated"


def test_links_resolve():
    broken = []
    for path in documents():
        for target in re.findall(r"\]\(([^)\s]+)\)", path.read_text(encoding="utf-8")):
            generated = target.endswith((".ipynb", "inventory.md", "data_dictionary.md"))
            if re.match(r"[a-z]+:|#", target) or (IS_TEMPLATE and generated):
                continue
            if not (path.parent / target.split("#")[0]).exists():
                broken.append(f"{path.relative_to(config.ROOT)} -> {target}")
    assert broken == []


def test_guides_link_to_their_translations():
    for lang in LANGS:
        for name in GUIDES:
            text = (config.DOCS_DIR / lang / name).read_text(encoding="utf-8")
            assert all(f"../{other}/{name}" in text for other in LANGS if other != lang), f"{lang}/{name}"


@pytest.mark.skipif(IS_TEMPLATE, reason="the template itself")
def test_nothing_of_the_template_is_left():
    marks = re.compile(r"TODO\(" + r"template\)|\{\{[A-Z_]+\}\}")
    skipped = {".git", ".venv", "raw", "parquet", "release", "__pycache__", ".ruff_cache", ".pytest_cache"}
    left = []
    for path in config.ROOT.rglob("*"):
        if skipped & set(path.relative_to(config.ROOT).parts) or path.suffix not in (".py", ".sql", ".md", ".toml", ".yml", ".ipynb", ""):
            continue
        if path.is_file():
            left += [f"{path.relative_to(config.ROOT)}:{number}" for number, line in
                     enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1) if marks.search(line)]
    assert left == []

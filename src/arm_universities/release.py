"""Data releases on GitHub: tag data-YYYY-MM-DD (the collection date) and four files with stable names.

`release` only stages the files in data/release/ and prints the `gh` command: publishing is a decision of a person.
"""

import logging
import shutil
import subprocess
import zipfile
from pathlib import Path

import requests

from . import config
from .build import open_database
from .docs import counts
from .snapshot import new_directory, replace_directory, unpack
from .utils import read_json, sha256_file, write_text

log = logging.getLogger(__name__)
PARQUET_ZIP = f"{config.NAME}-parquet.zip"
RAW_ZIP = f"{config.NAME}-raw.zip"
SUMS = "SHA256SUMS"
TITLE = "Universities of Armenia"
CONTENTS = {config.ZSTD_PATH.name: "The DuckDB database compressed with ZStandard",
            PARQUET_ZIP: "Every table and view as Parquet, with `manifest.json`",
            RAW_ZIP: "The source pages and files as downloaded, with their catalogue"}
STORED = {".xlsx", ".docx", ".zip", ".parquet", ".rar", ".7z"}


def write_zip(destination: Path, members: list[tuple[Path, str]]) -> None:
    """Fixed timestamps and member order: equal inputs give byte-identical archives."""
    if not members:
        raise FileNotFoundError(f"Nothing to pack into {destination.name}")
    with zipfile.ZipFile(destination, "w") as archive:
        for path, name in sorted(members, key=lambda member: member[1]):
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.external_attr = 0o644 << 16
            info.compress_type = zipfile.ZIP_STORED if path.suffix.lower() in STORED else zipfile.ZIP_DEFLATED
            with path.open("rb") as source, archive.open(info, "w", force_zip64=True) as target:
                shutil.copyfileobj(source, target, 1024 * 1024)
    with zipfile.ZipFile(destination) as archive:
        if archive.testzip():
            raise ValueError(f"{destination.name} is corrupt")


def git(*arguments: str) -> str:
    return subprocess.run(["git", *arguments], cwd=config.ROOT, capture_output=True, text=True, check=True).stdout.strip()


def notes(tag: str, commit: str, figures: dict, files: list[Path]) -> str:
    url = f"https://github.com/{config.REPOSITORY}"
    rows = "\n".join(f"| `{path.name}` | {CONTENTS[path.name]} | {path.stat().st_size / 1024 ** 2:.1f} MiB |" for path in files)
    checks = ", ".join(f"{count} {status}" for status, count in figures["checks"].items())
    quality = f"{url}/blob/{tag}/docs/en/data_quality.md"
    return f"""# {TITLE}: {tag}

Snapshot of the sources collected on {figures['collected']}, built from commit `{commit[:12]}`.

- {figures['universities']:,} universities and other institutions, {figures['files']:,} source files;
- {figures['observations']:,} figures, {figures['first']} – {figures['last']};
- {figures['accreditations']:,} decisions on accreditation, {figures['participations']:,} participations in European projects;
- free places paid by the state for the admissions of {figures['first_admission']}–{figures['last_admission']}, by university, branch, speciality and programme;
- {figures['contracts']:,} state contracts of {figures['first_contracts']}–{figures['last_contracts']}, {figures['contracts_matched']:,} of them matched to {figures['contractors']} universities; some years are missing or not complete, read [data quality]({quality}) before comparing them;
- quality checks: {checks}; the warnings are explained in [data quality]({quality}).

| File | Contents | Size |
|---|---|---|
{rows}

Check the downloads with `sha256sum -c {SUMS}`. In a clone of the repository `make download` restores the database.
"""


def release(tag: str | None = None) -> Path:
    if git("status", "--porcelain"):
        raise RuntimeError("Commit the changes first: a release must be reproducible from its commit")
    commit = git("rev-parse", "HEAD")
    manifest = read_json(config.PARQUET_DIR / "manifest.json")
    if not manifest or manifest["database"]["sha256"] != sha256_file(config.DUCKDB_PATH):
        raise RuntimeError("The snapshot is not of the current database; run `make snapshot`")
    connection = open_database()
    try:
        figures = counts(connection)
    finally:
        connection.close()
    tag = tag or f"data-{figures['collected']}"
    building = new_directory(config.RELEASE_DIR.with_name("release.building"))
    shutil.copyfile(config.ZSTD_PATH, building / config.ZSTD_PATH.name)
    write_zip(building / PARQUET_ZIP, [(path, f"parquet/{path.name}") for path in config.PARQUET_DIR.iterdir()])
    write_zip(building / RAW_ZIP, [(path, "data/" + path.relative_to(config.DATA_DIR).as_posix())
                                   for base in (config.RAW_DIR, config.CATALOG_DIR) for path in base.rglob("*")
                                   if path.is_file() and path.name != ".gitkeep"])
    files = [building / name for name in CONTENTS]
    write_text(building / SUMS, "".join(f"{sha256_file(path)}  {path.name}\n" for path in files))
    write_text(building / "RELEASE_NOTES.md", notes(tag, commit, figures, files))
    replace_directory(building, config.RELEASE_DIR)
    assets = " ".join(f"data/release/{name}" for name in (*CONTENTS, SUMS))
    log.info("Staged %s. Publish after `git push`, with the approval of the owner:\n"
             "gh release create %s %s --target %s --title \"Data as of %s\" --notes-file data/release/RELEASE_NOTES.md",
             tag, tag, assets, commit, figures["collected"])
    return config.RELEASE_DIR


def download(tag: str | None = None, get=requests.get) -> None:
    """The database of a release, checked against SHA256SUMS."""
    base = f"https://github.com/{config.REPOSITORY}/releases/" + (f"download/{tag}" if tag else "latest/download")
    response = get(f"{base}/{SUMS}", timeout=60)
    response.raise_for_status()
    sums = {name: digest for digest, name in (line.split() for line in response.text.splitlines() if line.strip())}
    name = config.ZSTD_PATH.name
    response = get(f"{base}/{name}", timeout=600, stream=True)
    response.raise_for_status()
    temporary = config.DATA_DIR / f"{name}.part"
    with temporary.open("wb") as stream:
        stream.writelines(response.iter_content(1024 * 1024))
    if sha256_file(temporary) != sums[name]:
        temporary.unlink()
        raise ValueError(f"{name} does not match {SUMS}")
    temporary.replace(config.ZSTD_PATH)
    unpack(config.ZSTD_PATH, config.DUCKDB_PATH, None)

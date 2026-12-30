"""Portable snapshot: every table and view as Parquet, and the database compressed with ZStandard.

Every Parquet file is compared with its source in both directions, and the compressed database is unpacked and
compared by checksum, before the previous snapshot is replaced.
"""

import hashlib
import logging
import shutil
from pathlib import Path

import duckdb
import zstandard

from . import config
from .build import open_database
from .utils import read_json, sha256_file, utc_now, write_json

log = logging.getLogger(__name__)
ZSTD_LEVEL = 19


def replace_directory(building: Path, destination: Path) -> None:
    if destination.exists():
        shutil.rmtree(destination)
    building.replace(destination)


def new_directory(path: Path) -> Path:
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True)
    return path


def export_parquet(connection: duckdb.DuckDBPyConnection, directory: Path) -> list[dict]:
    names = [row[0] for row in connection.execute("""
        SELECT table_name FROM duckdb_tables() WHERE schema_name = 'main'
        UNION ALL SELECT view_name FROM duckdb_views() WHERE schema_name = 'main' AND NOT internal ORDER BY 1""").fetchall()]
    records = []
    for name in names:
        path = directory / f"{name}.parquet"
        target = "'" + str(path).replace("'", "''") + "'"
        connection.execute(f'COPY (SELECT * FROM "{name}") TO {target} (FORMAT parquet, COMPRESSION zstd)')
        for left, right in ((f'"{name}"', f"read_parquet({target})"), (f"read_parquet({target})", f'"{name}"')):
            differences = connection.execute(f"SELECT count(*) FROM (FROM {left} EXCEPT ALL FROM {right})").fetchone()[0]
            if differences:
                raise ValueError(f"{path.name} differs from {name} in {differences} rows")
        columns = [{"name": row[0], "type": row[1]} for row in connection.execute(f'DESCRIBE "{name}"').fetchall()]
        records.append({"name": name, "file": path.name, "rows": connection.execute(f'SELECT count(*) FROM "{name}"').fetchone()[0],
                        "columns": columns, "size_bytes": path.stat().st_size, "sha256": sha256_file(path)})
    return records


def compress(source: Path, destination: Path) -> None:
    temporary = destination.with_name(destination.name + ".tmp")
    with source.open("rb") as reader, temporary.open("wb") as writer:
        zstandard.ZstdCompressor(level=ZSTD_LEVEL, threads=-1).copy_stream(reader, writer)
    digest = hashlib.sha256()
    with temporary.open("rb") as stream, zstandard.ZstdDecompressor().stream_reader(stream) as reader:
        for block in iter(lambda: reader.read(1024 * 1024), b""):
            digest.update(block)
    if digest.hexdigest() != sha256_file(source):
        temporary.unlink()
        raise ValueError("The compressed database does not unpack to the original")
    temporary.replace(destination)


def unpack(source: Path, destination: Path, expected_sha256: str | None) -> None:
    if destination.exists():
        raise FileExistsError(f"{destination} exists and is not overwritten; run `make clean` first")
    temporary = destination.with_name(destination.name + ".tmp")
    with source.open("rb") as reader, temporary.open("wb") as writer:
        zstandard.ZstdDecompressor().copy_stream(reader, writer)
    if expected_sha256 and sha256_file(temporary) != expected_sha256:
        temporary.unlink()
        raise ValueError(f"The unpacked database does not match the checksum of {source.name}")
    temporary.replace(destination)
    log.info("Restored %s", destination)


def create_snapshot() -> dict:
    building = new_directory(config.PARQUET_DIR.with_name("parquet.building"))
    connection = open_database()
    try:
        records = export_parquet(connection, building)
    finally:
        connection.close()
    compress(config.DUCKDB_PATH, config.ZSTD_PATH)
    manifest = {"created_at": utc_now(),
                "database": {"file": config.DUCKDB_PATH.name, "size_bytes": config.DUCKDB_PATH.stat().st_size,
                             "sha256": sha256_file(config.DUCKDB_PATH)},
                "compressed": {"file": config.ZSTD_PATH.name, "size_bytes": config.ZSTD_PATH.stat().st_size,
                               "sha256": sha256_file(config.ZSTD_PATH)},
                "objects": records}
    write_json(building / "manifest.json", manifest)
    replace_directory(building, config.PARQUET_DIR)
    log.info("Snapshot: %d Parquet files; database %d -> %d bytes", len(records), manifest["database"]["size_bytes"],
             manifest["compressed"]["size_bytes"])
    return manifest


def decompress_database() -> None:
    if not config.ZSTD_PATH.exists():
        raise FileNotFoundError(f"{config.ZSTD_PATH} does not exist; run `make download` or `make snapshot`")
    unpack(config.ZSTD_PATH, config.DUCKDB_PATH, read_json(config.PARQUET_DIR / "manifest.json", {}).get("database", {}).get("sha256"))


def clean() -> None:
    """Remove only what a build recreates: the working database and unfinished files."""
    for pattern in ("*.duckdb", "*.duckdb.wal", "*.tmp"):
        for path in config.DATA_DIR.glob(pattern):
            path.unlink()
            log.info("Removed %s", path)

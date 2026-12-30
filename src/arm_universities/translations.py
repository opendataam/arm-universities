"""Translation memory: data/translations/labels.csv (machine) and overrides.csv (corrections, which win).

`method` says where a translation comes from; `reviewed` is true only when a person has checked it and wrote so in
overrides.csv. Nothing in the code sets it.
"""

import csv
import io
import logging
import re
from concurrent.futures import ThreadPoolExecutor

import requests

from . import config
from .utils import clean_text, write_text

log = logging.getLogger(__name__)
FIELDS = ("source_lang", "source_text", "hy", "en", "ru", "method", "reviewed")
LANGUAGE_NAMES = {"hy": "Armenian", "en": "English", "ru": "Russian"}
SCRIPTS = {"hy": r"[\u0531-\u0587]", "ru": r"[А-Яа-яЁё]", "en": r"[A-Za-z]"}


def source_language(text: str) -> str:
    return next((lang for lang in ("hy", "ru") if re.search(SCRIPTS[lang], text)), "en")


def translatable(text: str | None) -> bool:
    """Codes, numbers and marks are the same in every language."""
    return bool(text and re.search(r"[^\W\d_]{2}", text))


def read_csv(name: str) -> dict[str, dict]:
    path = config.TRANSLATIONS_DIR / name
    if not path.exists():
        return {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return {record["source_text"]: record for record in csv.DictReader(stream)}


def write_labels(records: dict[str, dict]) -> None:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=FIELDS, extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    writer.writerows(records[key] for key in sorted(records))
    write_text(config.TRANSLATIONS_DIR / "labels.csv", buffer.getvalue())


def translation_map() -> dict[str, dict]:
    records = read_csv("labels.csv")
    for text, override in read_csv("overrides.csv").items():
        # An empty field of an override keeps the machine translation of that language.
        filled = {key: value for key, value in override.items() if value and key in FIELDS}
        records[text] = {**records.get(text, {}), "source_lang": source_language(text), **filled,
                         "method": override.get("method") or "manual", "reviewed": override.get("reviewed") or "false"}
    return records


def translated(records: dict[str, dict], text: str | None, lang: str) -> str | None:
    """Text in the language, or None when the translation is missing: a gap must be visible, not filled with the source."""
    if text is None or not translatable(text):
        return text
    return (records.get(text) or {}).get(lang) or (text if lang == source_language(text) else None)


def check_translation(source: str, result: str | None, lang: str) -> str:
    """Reject the usual failures of small translation models."""
    result = clean_text(result)
    if not result:
        raise ValueError("empty answer")
    if not re.search(SCRIPTS[lang], result) or (lang != "hy" and re.search(SCRIPTS["hy"], result)):
        raise ValueError("wrong script")
    if "translat" in result.casefold() and "թարգման" not in source.casefold() and "translat" not in source.casefold():
        raise ValueError("the prompt is repeated")
    if result.endswith("?") and not re.search(r"[?՞]", source):
        raise ValueError("a label became a question")
    if len(result) > 60 + 4 * len(source):
        raise ValueError("the answer is far longer than the source")
    if sorted(re.findall(r"\d+", source)) != sorted(re.findall(r"\d+", result)):
        raise ValueError("the numbers differ")
    return result[:-1] if result.endswith(".") and not source.rstrip().endswith((".", "։", ":")) else result


def ask_lm_studio(text: str, source: str, target: str) -> str:
    source_name, target_name = LANGUAGE_NAMES[source], LANGUAGE_NAMES[target]
    prompt = (f"You are a professional {source_name} ({source}) to {target_name} ({target}) translator. The text is a label or "
              f"a title of official statistics of Armenia. Produce only the {target_name} translation, without explanations. "
              f"Please translate the following {source_name} text into {target_name}:\n\n\n{text}")
    response = requests.post(f"{config.LM_STUDIO_URL}/chat/completions", timeout=300, json={
        "model": config.LM_STUDIO_MODEL, "messages": [{"role": "user", "content": prompt}], "temperature": 0,
        "max_tokens": max(256, 2 * len(text))})
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"]


def translate(offline: bool = False, ask=ask_lm_studio) -> int:
    """Fill the empty fields of labels.csv for the strings the database needs; returns the number still missing."""
    from .build import open_database
    connection = open_database()
    required = [row[0] for row in connection.execute("SELECT DISTINCT source_text FROM v_translation_required ORDER BY 1").fetchall()]
    connection.close()
    labels, known = read_csv("labels.csv"), translation_map()
    pending = []
    for text in filter(translatable, required):
        source = source_language(text)
        record = labels.setdefault(text, {"source_lang": source, "source_text": text, source: text, "method": "", "reviewed": "false"})
        pending += [(record, source, lang) for lang in ("hy", "en", "ru") if not translated(known, text, lang)]
    write_labels(labels)
    if offline or not pending:
        log.info("%d strings, %d missing translations (empty fields of data/translations/labels.csv)", len(required), len(pending))
        return len(pending)

    def attempt(item):
        record, source, lang = item
        try:
            return check_translation(record["source_text"], ask(record["source_text"], source, lang), lang), None
        except ValueError as error:
            return None, error

    missing = 0
    log.info("%d missing translations to fill", len(pending))
    try:
        with ThreadPoolExecutor(config.LM_STUDIO_WORKERS) as pool:
            for index, ((record, _, lang), (result, error)) in enumerate(zip(pending, pool.map(attempt, pending)), 1):
                if error:
                    missing += 1
                    log.warning("Left empty (%s): %s -> %s", error, record["source_text"][:80], lang)
                    continue
                methods = {part for part in (record.get("method") or "").split("+") if part} | {f"{config.LM_STUDIO_MODEL}_{lang}"}
                record[lang], record["method"] = result, "+".join(sorted(methods))
                if index % 20 == 0:
                    write_labels(labels)
                    log.info("Translated %d of %d", index, len(pending))
    except requests.ConnectionError as error:
        raise RuntimeError("LM Studio does not answer: start it with `lms server start` and load the model, or run "
                           "`make translate OFFLINE=1` and fill the empty fields (method = assistant)") from error
    finally:
        write_labels(labels)  # an interrupted run keeps what it has translated
    log.info("Translated %d fields, %d left empty", len(pending) - missing, missing)
    return missing

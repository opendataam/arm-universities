"""Step 1: list the documents: the links of the source pages (config.PAGES) and the known addresses (config.DOCUMENTS)."""

import logging
import re
from urllib.parse import unquote, urljoin, urlsplit

from lxml import html

from . import config
from .collectors import link_matches
from .http import Client
from .utils import clean_text, read_json, sha256_bytes, stable_id, utc_now, write_json

log = logging.getLogger(__name__)


def file_extension(url: str) -> str | None:
    extension = unquote(urlsplit(url).path).rsplit(".", 1)[-1].lower()
    return extension if extension in config.FILE_EXTENSIONS else None


def document_title(link_text: str | None, name: str, template: str | None) -> str:
    """A link such as "ENG" says nothing about the document: the title is made of the years in its file name, or is that name."""
    years = re.search(r"(20\d\d)[-_](20\d\d)", name)
    if link_text and len(link_text) > 12:
        return link_text
    return template.format(*years.groups()) if template and years else name.rsplit(".", 1)[0]


def parse_page(raw: bytes, url: str, pattern: str, template: str | None = None) -> dict:
    """Title and the document links that match the pattern, in page order and without repeated addresses."""
    tree = html.fromstring(raw.decode("utf-8", errors="replace"))
    links = {}
    for node in tree.xpath("//a[@href]"):
        address = urljoin(url, node.get("href").strip())
        extension, title = file_extension(address), clean_text(node.text_content())
        name = unquote(urlsplit(address).path).rsplit("/", 1)[-1]
        if extension and address not in links and link_matches(pattern, name, title):
            links[address] = {"url": address, "title": document_title(title, name, template), "ext": extension, "original_filename": name}
    return {"title": clean_text(" ".join(tree.xpath("//title/text()"))), "links": list(links.values())}


def add(documents: dict, previous: dict, now: str, record: dict) -> None:
    document_id = stable_id("doc", record["url"])
    if document_id not in documents:
        old = previous.get(document_id, {})
        documents[document_id] = {"document_id": document_id, **record, "is_listed": True,
                                  "first_seen_at": old.get("first_seen_at", now), "last_seen_at": now,
                                  "file_ids": old.get("file_ids", []), "etag": old.get("etag"), "last_modified": old.get("last_modified")}


def crawl(client: Client | None = None) -> list[dict]:
    client = client or Client()
    now = utc_now()
    previous = {record["document_id"]: record for record in read_json(config.CATALOG_DIR / "documents.json", [])}
    pages, documents = [], {}
    for page in config.PAGES:
        raw = client.get(page["url"]).content
        path = config.PAGES_DIR / f"{page['page_id']}.html"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        info = parse_page(raw, page["url"], page["pattern"], page.get("title"))
        if not info["links"]:
            raise RuntimeError(f"No document links were found on {page['url']}: the site has changed; the previous catalogue is kept")
        pages.append({**{key: page[key] for key in ("page_id", "lang", "url")}, "title": info["title"], "fetched_at": now, "sha256": sha256_bytes(raw),
                      "local_path": path.relative_to(config.ROOT).as_posix(), "n_links": len(info["links"])})
        for link in info["links"]:
            add(documents, previous, now, {"page_id": page["page_id"], "lang": page["lang"], "kind": page["kind"],
                                           "publisher": page["publisher"], **link})
        log.info("%s: %d document links", page["page_id"], len(info["links"]))
    for document in config.DOCUMENTS:
        add(documents, previous, now, {"page_id": None, **document})
    # A document removed from the site stays in the catalogue: its archived files are still part of the data.
    for document_id, old in previous.items():
        if document_id not in documents:
            documents[document_id] = {**old, "is_listed": False}
            log.warning("No longer listed on the site: %s", old["url"])
    records = [documents[key] for key in sorted(documents)]
    write_json(config.CATALOG_DIR / "pages.json", pages)
    write_json(config.CATALOG_DIR / "documents.json", records)
    log.info("Catalogued %d pages and %d documents", len(pages), len(records))
    return records

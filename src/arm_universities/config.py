from pathlib import Path

NAME = "arm_universities"
REPOSITORY = "opendataam/arm-universities"

ROOT = Path(__file__).resolve().parents[2]
SQL_DIR = ROOT / "sql"
DOCS_DIR = ROOT / "docs"
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PAGES_DIR = RAW_DIR / "pages"
FILES_DIR = RAW_DIR / "files"
CATALOG_DIR = DATA_DIR / "catalog"
TRANSLATIONS_DIR = DATA_DIR / "translations"
PARQUET_DIR = DATA_DIR / "parquet"
RELEASE_DIR = DATA_DIR / "release"
CACHE_DIR = DATA_DIR / "cache"
DUCKDB_PATH = DATA_DIR / f"{NAME}.duckdb"
ZSTD_PATH = DATA_DIR / f"{NAME}.duckdb.zst"

LANGS = ("en", "hy", "ru")
SOURCE_URL = "https://register.anqa.am/Accreditations?type=Institutional&institutionType=0"
ANQA = "National Center for Professional Education Quality Assurance (ANQA)"
# Pages whose links are read again on every collection: a new year appears without a change of the code.
# `pattern` selects the links by their address or text; `kind` says how the file is read (see build.py); `title` names a
# document whose link says only "ENG", with the two years of its file name.
PAGES = (
    {"page_id": "aua_factbook", "lang": "en", "url": "https://oie.aua.am/factbook/", "kind": "factsheet",
     "publisher": "American University of Armenia", "pattern": r"factsheet[^/]*eng[^/]*\.pdf$",
     "title": "Factsheet of the American University of Armenia, {}–{}"},
    {"page_id": "finearts_reports", "lang": "hy", "url": "https://fineart.ac.am/հաշվետվություններ/", "kind": "report",
     "publisher": "State Academy of Fine Arts of Armenia", "pattern": r"տարեկան հաշվետվություն"},
)
# Documents with a known address: registers, interfaces for programs, single reports.
DOCUMENTS = (
    {"url": SOURCE_URL, "kind": "register", "ext": "json", "lang": "en", "publisher": ANQA,
     "original_filename": "anqa-institutional.json", "title": "State accreditation register: higher education institutions"},
    {"url": "https://register.anqa.am/Accreditations?type=Programm&institutionType=0", "kind": "register", "ext": "json", "lang": "en",
     "publisher": ANQA, "original_filename": "anqa-programme.json",
     "title": "State accreditation register: academic programmes of higher education institutions"},
    {"url": "https://api.ror.org/v2/organizations?filter=country.country_code:AM,types:education", "kind": "ror", "ext": "json", "lang": "en",
     "publisher": "Research Organization Registry (ROR)", "original_filename": "ror-armenia-education.json",
     "title": "Research Organization Registry: educational organisations of Armenia"},
    {"url": "https://api.openalex.org/institutions?filter=country_code:AM,type:education&per_page=100", "kind": "openalex", "ext": "json",
     "lang": "en", "publisher": "OpenAlex", "original_filename": "openalex-armenia-education.json",
     "title": "OpenAlex: publications of the educational institutions of Armenia by year"},
    {"url": "https://cordis.europa.eu/data/cordis-HORIZONprojects-csv.zip", "kind": "cordis", "ext": "json", "lang": "en",
     "publisher": "European Commission, CORDIS", "original_filename": "cordis-horizon-europe-armenia.json",
     "title": "CORDIS: Horizon Europe projects with participants from Armenia, 2021–2027"},
    {"url": "https://cordis.europa.eu/data/cordis-h2020projects-csv.zip", "kind": "cordis", "ext": "json", "lang": "en",
     "publisher": "European Commission, CORDIS", "original_filename": "cordis-h2020-armenia.json",
     "title": "CORDIS: Horizon 2020 projects with participants from Armenia, 2014–2020"},
    {"url": "https://asue.am/upload/files/reports/2025-report.pdf", "kind": "report", "ext": "pdf", "lang": "hy",
     "publisher": "Armenian State University of Economics", "original_filename": "asue-2025-report.pdf",
     "title": "Annual report of the Armenian State University of Economics, 2025"},
    {"url": "https://www.anqa.am/en/accreditation/expert-reports/expert-panel-report-on-institutional-accreditation-carried-out-at-goris-"
            "state-university-2026/", "kind": "report", "ext": "pdf", "lang": "en", "publisher": ANQA,
     "original_filename": "anqa-goris-2026.pdf", "title": "Expert panel report on the institutional accreditation of the Goris State University, 2026"},
    {"url": "https://backend.deqar.eu/reports/ANQA/352345_20250620_1232_VSU%20Expert%20panel%20final%20report_ARM_"
            "13cef6fe-6f40-4171-93dd-6337b14d3519.pdf", "kind": "report", "ext": "pdf", "lang": "hy", "publisher": ANQA,
     "original_filename": "anqa-vanadzor-2025.pdf", "title": "Expert panel report on the institutional accreditation of the Vanadzor State University, 2025"},
    {"url": "https://backend.deqar.eu/reports/ANQA/355796_20250825_0847_Expert%20panel%20report%20AMI_cda0bc05-e3eb-4330-8180-7fa6acc92dea.pdf",
     "kind": "report", "ext": "pdf", "lang": "en", "publisher": ANQA, "original_filename": "anqa-ami-2025.pdf",
     "title": "Expert panel report on the institutional accreditation of the Armenian Medical Institute, 2025"},
    {"url": "https://backend.deqar.eu/reports/ANQA/295121_20241226_1108_UFAR_evaluation_report_29.02.2024%20(1)_"
            "eacca36c-2b16-4a76-ab94-54d7ee6aaeec.pdf", "kind": "report", "ext": "pdf", "lang": "en", "publisher": ANQA,
     "original_filename": "anqa-ufar-2024.pdf", "title": "Evaluation report on the French University in Armenia, 2024"},
    {"url": "https://www.armstat.am/file/article/soc_sit_2025_03.pdf", "kind": "report", "ext": "pdf", "lang": "hy",
     "publisher": "Statistical Committee of the Republic of Armenia (Armstat)", "original_filename": "armstat-soc-sit-2025-education.pdf",
     "title": "Social situation of the Republic of Armenia in 2025: higher education"},
)
REFERENCE_DIR = DATA_DIR / "reference"
FILE_EXTENSIONS = ("xlsx", "xlsm", "xls", "csv", "zip", "pdf", "doc", "docx", "rar", "7z")

USER_AGENT = "arm-universities-collector/0.1 (open data research; python-requests)"
HTTP_TIMEOUT = 120
HTTP_RETRIES = 4
HTTP_DELAY = 0.5

LM_STUDIO_URL = "http://127.0.0.1:1234/v1"
LM_STUDIO_MODEL = "translategemma-12b-it"
LM_STUDIO_WORKERS = 4  # not more than the parallel slots of the loaded model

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
    # The page with the lists: the addresses of the lists contain the day of the publication, the collector finds them itself.
    {"url": "https://erasmus-plus.ec.europa.eu/projects/projects-lists", "kind": "erasmus", "ext": "json", "lang": "en",
     "publisher": "European Commission, Erasmus+", "original_filename": "erasmus-armenia.json",
     "title": "Erasmus+: projects with participants from Armenia, since 2014"},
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
    {"url": "https://github.com/opendataam/arm-egov-budget/releases/latest/download/arm_egov_budget-parquet.zip", "kind": "egov", "ext": "json",
     "lang": "hy", "publisher": "Government of the Republic of Armenia, interactive budget (e-gov.am)",
     "original_filename": "egov-contracts-universities.json", "title": "Interactive budget of Armenia: state contracts with universities"},
)
# Decrees of the Government on free places: number of the act on arlis.am, level, first year of the academic year, number and date.
# A new year needs a new line: the acts have no common list. The search of arlis.am finds them by the words of the titles.
DECREES = (
    (151363, "bachelor", 2021, "465", "1 April 2021"), (175530, "bachelor", 2023, "352", "16 March 2023"),
    (191727, "bachelor", 2024, "488", "12 April 2024"), (205805, "bachelor", 2025, "449", "17 April 2025"),
    (222591, "bachelor", 2026, "309", "19 March 2026"),
    (153450, "master", 2021, "543", "15 April 2021"), (161860, "master", 2022, "474", "7 April 2022"),
    (175507, "master", 2023, "350", "16 March 2023"), (192243, "master", 2024, "605", "25 April 2024"),
    (206659, "master", 2025, "544", "8 May 2025"), (226388, "master", 2026, "827", "11 June 2026"),
    (152843, "postgraduate", 2021, "799", "20 May 2021"), (161791, "postgraduate", 2022, "437", "7 April 2022"),
    (176208, "postgraduate", 2023, "468", "6 April 2023"), (192859, "postgraduate", 2024, "701", "16 May 2024"),
    (207568, "postgraduate", 2025, "674", "29 May 2025"), (226384, "postgraduate", 2026, "826", "11 June 2026"),
)
# The page of the decree N 477 of 2022 (act 161861) has no tables: its annexes are PDF files. Annex 1 is a summary of the others.
DECREE_ANNEXES = (
    (2, "261658/5605532179166becf2687694330872c142771c32689885f16ce9ccf0b17e24a2"),
    (3, "261659/10d4a5280ee3a471c76c03be0d18bfd967a3bee60aa469cb2039852fafda2548"),
    (4, "261660/9785d7041ce4182621a38643dd7a76bc111a80a0e3b684196d97009a97009034"),
    (5, "261667/e75cebd70f8e2e9d593988f1a1853d51cfe341d5ce6af18100d892f4101c07f2"),
    (6, "261668/d81e2e26f17f0f5c1db324fc0cdbd362439ea3327c81142b443c028c3fd190ca"),
    (7, "261675/e6e9e53ee1a5194788531a0e03dc1f9ec0cc2701d3c9d02c25659d97f45353b7"),
)
DECREE_LEVELS = {"bachelor": "bachelor's and integrated programmes", "master": "master's programmes", "postgraduate": "postgraduate programmes"}
DECREE = {"kind": "decree", "lang": "hy", "publisher": "Government of the Republic of Armenia (arlis.am)"}
DOCUMENTS += tuple(
    {**DECREE, "url": f"https://www.arlis.am/hy/acts/{act}", "ext": "html", "original_filename": f"decree-{year}-{level}.html",
     "title": f"Free places in {DECREE_LEVELS[level]}, {year}/{year + 1}: Government decree N {number} of {date}"}
    for act, level, year, number, date in DECREES)
DOCUMENTS += tuple(
    {**DECREE, "url": f"https://www.arlis.am/acts/files/{address}", "ext": "pdf", "original_filename": f"decree-2022-bachelor-annex-{number}.pdf",
     "title": f"Free places in bachelor's and integrated programmes, 2022/2023: Government decree N 477 of 7 April 2022, annex {number}"}
    for number, address in DECREE_ANNEXES)
REFERENCE_DIR = DATA_DIR / "reference"
FILE_EXTENSIONS = ("xlsx", "xlsm", "xls", "csv", "zip", "pdf", "doc", "docx", "rar", "7z")

USER_AGENT = "arm-universities-collector/0.1 (open data research; python-requests)"
HTTP_TIMEOUT = 120
HTTP_RETRIES = 4
HTTP_DELAY = 0.5

LM_STUDIO_URL = "http://127.0.0.1:1234/v1"
LM_STUDIO_MODEL = "translategemma-12b-it"
LM_STUDIO_WORKERS = 4  # not more than the parallel slots of the loaded model

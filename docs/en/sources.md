# Sources

**English** | [Հայերեն](../hy/sources.md) | [Русский](../ru/sources.md)

No single publisher has comparable data on every university of Armenia, so this repository joins several sources. The addresses are in `src/arm_universities/config.py`, the collected documents in the [inventory](inventory.md).

## What is collected

| Source | What it gives | Universities |
|---|---|---|
| [State accreditation register](https://register.anqa.am/) of the National Center for Professional Education Quality Assurance (ANQA) | institutional and programme accreditation: decision, term, order of the minister | all that have applied |
| [OpenAlex](https://openalex.org/) | publications, open access and citations by year | those with an OpenAlex identifier |
| [Research Organization Registry](https://ror.org/) (ROR) | identifiers, year of foundation, site | those with a ROR identifier |
| [CORDIS](https://cordis.europa.eu/) of the European Commission | projects of Horizon 2020 and Horizon Europe with participants from Armenia | all participants, institutes and companies included |
| [Factsheets](https://oie.aua.am/factbook/) of the American University of Armenia | students, admissions, degrees, staff, by sex and citizenship | one university, every year since 2012 |
| [Annual reports](https://fineart.ac.am/հաշվետվություններ/) of the State Academy of Fine Arts | students by campus, admissions, graduates | one university |
| Annual report of the Armenian State University of Economics | students by level and branch, admissions, graduates | one university |
| Expert panel reports of ANQA | number of students in the text | Goris, Vanadzor, Armenian Medical Institute, French University |
| [Social situation](https://www.armstat.am/) by the Statistical Committee (Armstat) | students, admissions and graduates of the whole country | national totals |

## How it is collected

`make catalog` reads the pages of the American University and of the Academy of Fine Arts, so a report of a new year is found without a change of the code; the other addresses are fixed. `make fetch` downloads the files. The collector names itself in the User-Agent, pauses between requests, repeats only transient errors and asks for a file again only if it has changed. When one site fails, the others are still collected and the command ends with an error that names the document.

Registers and interfaces for programs are stored as JSON with the published values: the pages of the ANQA register in English and Armenian with the card of every entry, the answers of OpenAlex and ROR without the time of the request, and the rows of the CORDIS archives that concern Armenia. Members of the expert panels and contacts on the cards of the register are not stored.

Figures from reports are listed in `data/reference/report_figures.csv` with the page and a quote. The build looks for the quote on that page and takes the number from it, so a wrong page, a wrong quote or a replaced file stops the build.

## What is not collected

- **Higher Education and Science Committee (hesc.am)**: the list of universities with their type, and the lists of research grants. Its `robots.txt` forbids programs such as `python` and `curl` and allows other robots one request a day. The type of a university (state, private, foreign) is therefore missing.
- **Yerevan Haybusak University**: the site refuses the collector (HTTP 406). Its annual report for 2025/26 is public and has the numbers of students, admissions and graduates.
- **National Agrarian University, National Polytechnic University, Shirak State University, Armenian Medical Institute**: the sites refuse programs (HTTP 403).
- **Yerevan State University**: the server with the annual reports did not answer. The site shows a number of students without a date.
- **Gavar State University and Armenian State Pedagogical University**: the reports are scans without text and need OCR.
- **Counters without a date** on the sites of universities: they cannot be compared.
- **Taxes, state contracts and state-funded places**: taxes are in [arm-tax-major](https://github.com/opendataam/arm-tax-major) and join by `tax_id`; the other two are not matched to universities yet.

The law on higher education and science adopted in September 2025 ([HO-285-N](https://www.arlis.am/hy/acts/214346), article 7) obliges every university to publish on its site by 1 May a report on the results of the previous year. The article does not say which figures the report must have.

## Provenance and integrity

Files are stored under the first 16 characters of their SHA-256; the original name and address are in the catalogue. A file is checked by content before it is accepted, and by checksum before every build. A file replaced under the same address becomes a new edition, and a document removed from the site stays in the archive with `is_listed = false`. OpenAlex changes every day, so each collection adds an edition; the database uses the latest one.

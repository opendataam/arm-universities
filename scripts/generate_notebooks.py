"""Create docs/{en,hy,ru}/examples.ipynb: shared code, texts in three languages. Run `make notebook` afterwards."""

from pathlib import Path

import nbformat

ROOT = Path(__file__).resolve().parents[1]
TEXT = {
    "en": {
        "title": "# Universities of Armenia: examples\n\nAll queries run against `data/arm_universities.duckdb` in read-only mode. See [database](database.md), "
                 "[data quality](data_quality.md) and the [data dictionary](../data_dictionary.md).",
        "sources": "## Sources\n\n`v_sources` lists every edition of every document with its address and checksum.",
        "profiles": "## Profiles\n\nOne row per university. An empty field means that the figure is not published with a date or could not be collected, not that it is zero.",
        "students": "## Students by year\n\nOnly two universities have long series. The totals of the American University are sums of its levels (`method`); "
                    "the Academy of Fine Arts has no figure for 2018.",
        "women": "## Women among the students\n\nThe breakdowns stand next to the totals in one table, so every one of them is filtered.",
        "national": "## The known part of the national total\n\nArmstat publishes the students of the whole country. The dates of the universities differ, "
                    "so the share is approximate: it shows how much is still missing.",
        "works": "## Publications\n\nOpenAlex gives the works of one affiliation by year; the current year is not complete and is left out. "
                 "A work of two universities counts in both.",
        "works_top": "The last complete year for the ten universities with the most works:",
        "terms": "## Terms of accreditation\n\nInstitutional accreditations that were valid on the day of the collection. "
                 "The register does not say whether an institution still works.",
        "projects": "## European research projects\n\nThe contribution that stays with the university itself, Horizon 2020 and Horizon Europe together.",
        "places": "## Free places\n\nPlaces of one admission that the state pays for, all levels and branches together: what the decrees offer, not how many students were admitted.",
        "contracts": "## State contracts\n\nPayments in million drams. Most of the health money goes to the Medical University for medical services, and most of the education money pays for school education. Contracts of 2020 have no purpose, and from 2024 the source shows few health contracts: see [data quality](data_quality.md).",
        "quality": "## Quality checks\n\n`WARN` marks a property of the source, explained in [data quality](data_quality.md).",
        "lineage": "## From a figure to the page of the source\n\nEvery figure of a report keeps the page and a quote.",
        "t_places": "Free places by year of admission",
        "t_students": "Students", "t_women": "Women among the bachelor's students of the American University of Armenia, %",
        "t_works": "Works in OpenAlex by year", "t_works_top": "Works in OpenAlex in {year}", "t_terms": "Institutional accreditation is valid until",
        "t_projects": "Net contribution of the EU, thousand euros",
    },
    "hy": {
        "title": "# Հայաստանի համալսարանները․ օրինակներ\n\nԲոլոր հարցումները կատարվում են `data/arm_universities.duckdb` բազայի նկատմամբ՝ միայն ընթերցման ռեժիմով։ "
                 "Տե՛ս [տվյալների բազա](database.md), [տվյալների որակ](data_quality.md) և [տվյալների բառարան](../data_dictionary.md)։",
        "sources": "## Աղբյուրներ\n\n`v_sources`-ը ներկայացնում է յուրաքանչյուր փաստաթղթի բոլոր խմբագրությունները՝ հասցեով և ստուգիչ գումարով։",
        "profiles": "## Պրոֆիլներ\n\nՅուրաքանչյուր համալսարան ունի մեկ տող։ Դատարկ դաշտը նշանակում է, որ թիվը հրապարակված չէ ամսաթվով կամ հնարավոր չի եղել այն հավաքել, "
                    "այլ ոչ թե որ այն զրո է։",
        "students": "## Ուսանողներն ըստ տարիների\n\nԵրկար շարքեր ունեն միայն երկու համալսարաններ։ Ամերիկյան համալսարանի հանրագումարները նրա մակարդակների "
                    "գումարներն են (`method`), իսկ Գեղարվեստի ակադեմիան 2018 թվականի թիվ չունի։",
        "women": "## Կանայք ուսանողների մեջ\n\nԲաժանումները նույն աղյուսակում դրված են հանրագումարների կողքին, ուստի զտվում է դրանցից յուրաքանչյուրը։",
        "national": "## Երկրի հանրագումարի հայտնի մասը\n\nԱրմստատը հրապարակում է ամբողջ երկրի ուսանողների թիվը։ Համալսարանների ամսաթվերը տարբեր են, "
                    "ուստի բաժինը մոտավոր է․ այն ցույց է տալիս, թե որքան է դեռ պակասում։",
        "works": "## Հրապարակումներ\n\nOpenAlex-ը տալիս է մեկ կազմակերպության աշխատանքներն ըստ տարիների․ ընթացիկ տարին ամբողջական չէ և բաց է թողնված։ "
                 "Երկու համալսարանի աշխատանքը հաշվվում է երկուսի մոտ էլ։",
        "works_top": "Վերջին ամբողջական տարին՝ ամենաշատ աշխատանք ունեցող տասը համալսարանների համար․",
        "terms": "## Հավատարմագրման ժամկետներ\n\nԻնստիտուցիոնալ հավատարմագրումներ, որոնք հավաքման օրը գործում էին։ "
                 "Գրանցամատյանը չի ասում՝ արդյոք հաստատությունը դեռ աշխատում է։",
        "projects": "## Եվրոպական գիտական նախագծեր\n\nՀենց համալսարանին մնացող գումարը՝ Horizon 2020 և Horizon Europe ծրագրերը միասին։",
        "places": "## Անվճար տեղեր\n\nՄեկ ընդունելության տեղերը, որոնց վարձը վճարում է պետությունը՝ բոլոր մակարդակներն ու մասնաճյուղերը միասին։ Սա որոշումներով առաջարկված թիվն է, ոչ թե ընդունվածներինը։",
        "contracts": "## Պետական պայմանագրեր\n\nՎճարումները՝ միլիոն դրամով։ Առողջապահության գումարի մեծ մասը ստանում է Բժշկական համալսարանը բժշկական ծառայությունների համար, իսկ կրթության գումարի մեծ մասով վճարվում է դպրոցական կրթությունը։ 2020 թվականի պայմանագրերը նպատակ չունեն, իսկ 2024 թվականից աղբյուրը քիչ առողջապահական պայմանագիր է ցույց տալիս, տե՛ս [տվյալների որակ](data_quality.md)։",
        "quality": "## Որակի ստուգումներ\n\n`WARN`-ը նշում է աղբյուրի առանձնահատկություն, որը բացատրված է [տվյալների որակ](data_quality.md) բաժնում։",
        "lineage": "## Թվից մինչև աղբյուրի էջը\n\nՀաշվետվության յուրաքանչյուր թիվ պահում է էջը և մեջբերումը։",
        "t_places": "Անվճար տեղերն ըստ ընդունելության տարիների",
        "t_students": "Ուսանողներ", "t_women": "Կանայք Հայաստանի ամերիկյան համալսարանի բակալավրիատի ուսանողների մեջ, %",
        "t_works": "Աշխատանքները OpenAlex-ում ըստ տարիների", "t_works_top": "Աշխատանքները OpenAlex-ում, {year}",
        "t_terms": "Ինստիտուցիոնալ հավատարմագրումը գործում է մինչև", "t_projects": "ԵՄ զուտ ներդրումը, հազար եվրո",
    },
    "ru": {
        "title": "# Университеты Армении: примеры\n\nВсе запросы выполняются к `data/arm_universities.duckdb` в режиме только чтения. См. [описание базы](database.md), "
                 "[качество данных](data_quality.md) и [словарь данных](../data_dictionary.md).",
        "sources": "## Источники\n\n`v_sources` перечисляет все редакции каждого документа с адресом и контрольной суммой.",
        "profiles": "## Профили\n\nОдна строка на вуз. Пустое поле значит, что цифра не опубликована с датой или её не удалось собрать, а не что она равна нулю.",
        "students": "## Студенты по годам\n\nДлинные ряды есть только у двух вузов. Итоги Американского университета – суммы его уровней (`method`); "
                    "у Академии художеств нет цифры за 2018 год.",
        "women": "## Женщины среди студентов\n\nРазбивки стоят в одной таблице рядом с итогами, поэтому отбирается значение каждой из них.",
        "national": "## Известная часть итога по стране\n\nАрмстат публикует число студентов всей страны. Даты у вузов разные, "
                    "поэтому доля приблизительна: она показывает, сколько ещё не хватает.",
        "works": "## Публикации\n\nOpenAlex даёт работы одной организации по годам; текущий год неполон и не показан. "
                 "Работа двух вузов учтена у обоих.",
        "works_top": "Последний полный год для десяти вузов с наибольшим числом работ:",
        "terms": "## Сроки аккредитации\n\nИнституциональные аккредитации, действовавшие в день сбора. "
                 "Реестр не говорит, работает ли учреждение до сих пор.",
        "projects": "## Европейские научные проекты\n\nДеньги, которые остаются у самого вуза, Horizon 2020 и Horizon Europe вместе.",
        "places": "## Бесплатные места\n\nМеста одного приёма, которые оплачивает государство, все уровни и филиалы вместе: сколько выделено решениями, а не сколько студентов принято.",
        "contracts": "## Государственные контракты\n\nВыплаты в миллионах драмов. Большую часть денег на здравоохранение получает Медицинский университет за медицинские услуги, а большая часть денег на образование оплачивает школьное обучение. У договоров 2020 года нет назначения, а с 2024 года источник показывает мало договоров здравоохранения: см. [качество данных](data_quality.md).",
        "quality": "## Проверки качества\n\n`WARN` отмечает особенность источника, она объяснена в разделе [качество данных](data_quality.md).",
        "lineage": "## От цифры к странице источника\n\nКаждая цифра из отчёта хранит страницу и цитату.",
        "t_places": "Бесплатные места по годам приёма",
        "t_students": "Студенты", "t_women": "Женщины среди студентов бакалавриата Американского университета Армении, %",
        "t_works": "Работы в OpenAlex по годам", "t_works_top": "Работы в OpenAlex, {year}", "t_terms": "Институциональная аккредитация действует до",
        "t_projects": "Чистый вклад ЕС, тыс. евро",
    },
}
SETUP = """\
from pathlib import Path

import duckdb
import matplotlib.pyplot as plt
from matplotlib.dates import AutoDateLocator
from matplotlib.ticker import MaxNLocator, StrMethodFormatter

DATABASE = next(path for path in (Path("data/arm_universities.duckdb"), Path("../../data/arm_universities.duckdb")) if path.exists())
con = duckdb.connect(str(DATABASE), read_only=True)
COLORS, INK, GRID = ("#257de0", "#f47230", "#00b894"), "#666666", "#e4e4e4"
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False, "axes.edgecolor": GRID, "axes.titlelocation": "left",
                     "axes.axisbelow": True, "xtick.color": INK, "ytick.color": INK, "ytick.left": False, "grid.color": GRID, "font.size": 10})


def query(sql, parameters=None):
    return con.execute(sql, parameters or []).df()


def lines(frame, x, y, name, title):
    fig, ax = plt.subplots(figsize=(9, 4))
    for color, (label, part) in zip(COLORS, frame.groupby(name, sort=False)):
        # a missing year stays a gap in the line
        part = part.set_index(x)[y].reindex(range(part[x].min(), part[x].max() + 1))
        ax.plot(part.index, part, color=color, linewidth=2, marker="o", markersize=6, markeredgecolor="white", label=label)
        ax.annotate(f"{part.iloc[-1]:,.0f}", (part.index[-1], part.iloc[-1]), xytext=(8, -3), textcoords="offset points", color=INK)
    ax.set_title(title)
    ax.set_ylim(0, 1.1 * frame[y].max())
    ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    ax.grid(axis="y")
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    if frame[name].nunique() > 1:
        ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(0, -0.08))
    fig.tight_layout()
    plt.show()


def bars(labels, values, title):
    fig, ax = plt.subplots(figsize=(9, 0.5 + 0.36 * len(values)))
    ax.barh(labels, values, height=0.6, color=COLORS[0])
    for position, value in enumerate(values):
        ax.annotate(f"{value:,.0f}", (value, position), xytext=(5, -3), textcoords="offset points", color=INK)
    ax.set_title(title)
    ax.invert_yaxis()
    ax.xaxis.set_visible(False)
    ax.spines["bottom"].set_visible(False)
    fig.tight_layout()
    plt.show()"""
SOURCES = "query('SELECT publisher, title_{lang}, ext, n_records, edition_no FROM v_sources WHERE is_latest ORDER BY 1, 2')"
PROFILES = """\
query('''
    SELECT name_{lang}, city_{lang}, founded_year, accreditation_valid_to, students, students_period_end, works, works_year, n_eu_projects
    FROM v_university
    WHERE is_accredited
    ORDER BY works DESC NULLS LAST, 1
''')"""
STUDENTS = """\
students = query('''
    SELECT university_{lang} AS university, year(period_start) AS year, students, method
    FROM v_students
    WHERE university_id IN ('aua', 'finearts')
    ORDER BY university_id, year
''')
lines(students, "year", "students", "university", "{t_students}")"""
WOMEN = """\
women = query('''
    SELECT university_{lang} AS university, period_year AS year,
           100 * max(value) FILTER (WHERE sex = 'female') / max(value) FILTER (WHERE sex = 'all') AS percent
    FROM v_observation_latest
    WHERE university_id = 'aua' AND indicator_id = 'students' AND education_level = 'bachelor' AND scope = 'whole' AND citizenship = 'all'
    GROUP BY ALL
    ORDER BY year
''')
lines(women, "year", "percent", "university", "{t_women}")"""
NATIONAL = """\
query('''
    WITH country AS (
        SELECT period_start, sum(value) AS total
        FROM v_observation_latest
        WHERE university_id IS NULL AND indicator_id = 'students' AND sex = 'all' AND citizenship = 'all'
        GROUP BY 1 ORDER BY 1 DESC LIMIT 1)
    SELECT period_start, total, sum(students) AS known, count(students) AS universities, round(100 * sum(students) / total, 1) AS percent
    FROM country, v_university
    GROUP BY period_start, total
''')"""
WORKS = """\
works = query('''
    SELECT university_{lang} AS university, period_year AS year, value
    FROM v_observation_latest
    WHERE indicator_id = 'works' AND is_period_complete AND university_id IN ('ysu', 'ysmu', 'rau')
    ORDER BY list_position(['ysu', 'ysmu', 'rau'], university_id), year
''')
lines(works, "year", "value", "university", "{t_works}")"""
WORKS_TOP = """\
top = query('SELECT name_{lang} AS name, works, works_year FROM v_university WHERE works IS NOT NULL ORDER BY works DESC LIMIT 10')
bars(top["name"], top["works"], "{t_works_top}".format(year=top["works_year"].max()))"""
TERMS = """\
terms = query('''
    SELECT name_{lang} AS name, accreditation_valid_to AS valid_to
    FROM v_university
    WHERE is_accredited
    ORDER BY valid_to, name
''')
fig, ax = plt.subplots(figsize=(11, 0.5 + 0.3 * len(terms)))
ax.plot(terms["valid_to"], terms["name"], linestyle="none", marker="o", markersize=8, color=COLORS[0])
ax.set_title("{t_terms}")
ax.invert_yaxis()
ax.grid(axis="x")
ax.xaxis.set_major_locator(AutoDateLocator(maxticks=5))
fig.tight_layout()
plt.show()"""
PROJECTS = """\
projects = query('''
    SELECT name_{lang} AS name, n_eu_projects, eu_net_contribution_eur / 1000 AS amount
    FROM v_university
    WHERE eu_net_contribution_eur > 0
    ORDER BY amount DESC
''')
bars(projects["name"], projects["amount"], "{t_projects}")
projects"""
PLACES = """\
places = query('''
    SELECT university_{lang} AS university, admission_year AS year, places
    FROM v_state_place_year
    WHERE university_id IN ('ysu', 'npua', 'anau')
    ORDER BY list_position(['ysu', 'npua', 'anau'], university_id), year
''')
lines(places, "year", "places", "university", "{t_places}")
query('''
    SELECT university_{lang}, places, places_bachelor, places_master, places_postgraduate, places_in_branches, places_targeted
    FROM v_state_place_year
    WHERE admission_year = (SELECT max(admission_year) FROM v_state_place_year)
    ORDER BY places DESC
''')"""
CONTRACTS = """\
query('''
    SELECT contract_year, bool_and(is_year_complete) AS is_year_complete, count(*) AS universities, sum(n_contracts)::INTEGER AS contracts,
           round(sum(paid_amd) / 1e6) AS paid, round(sum(paid_health_amd) / 1e6) AS health, round(sum(paid_education_amd) / 1e6) AS education,
           round(sum(paid_other_amd) / 1e6) AS other, round(sum(paid_unknown_amd) / 1e6) AS unknown
    FROM v_state_contract_year
    GROUP BY contract_year
    ORDER BY contract_year
''')"""
QUALITY = "query('SELECT check_name, status, details FROM qc_summary ORDER BY status DESC, check_name')"
LINEAGE = """\
query('''
    SELECT university_{lang}, indicator_{lang}, period_start, value, page, quote, source_url
    FROM v_observation_latest
    WHERE quote IS NOT NULL AND university_id IS NOT NULL
    ORDER BY period_start DESC, university_id, indicator_id LIMIT 5
''')"""
SECTIONS = (("sources", SOURCES), ("profiles", PROFILES), ("students", STUDENTS), ("women", WOMEN), ("national", NATIONAL), ("works", WORKS),
            ("works_top", WORKS_TOP), ("terms", TERMS), ("projects", PROJECTS), ("places", PLACES), ("contracts", CONTRACTS), ("quality", QUALITY), ("lineage", LINEAGE))


def localized(code: str, lang: str) -> str:
    for key, value in {"lang": lang, **{key: value for key, value in TEXT[lang].items() if key.startswith("t_")}}.items():
        code = code.replace(f"{{{key}}}", value)
    return code


def build_notebook(lang: str):
    text = TEXT[lang]
    cells = [nbformat.v4.new_markdown_cell(text["title"]), nbformat.v4.new_code_cell(SETUP)]
    for section, code in SECTIONS:
        cells += [nbformat.v4.new_markdown_cell(text[section]), nbformat.v4.new_code_cell(localized(code, lang))]
    cells.append(nbformat.v4.new_code_cell("con.close()"))
    for number, cell in enumerate(cells):
        cell["id"] = f"cell-{number:02d}"  # stable ids keep the git diff readable
    notebook = nbformat.v4.new_notebook(cells=cells)
    notebook.metadata["language_info"] = {"name": "python"}
    return notebook


if __name__ == "__main__":
    for language in TEXT:
        path = ROOT / "docs" / language / "examples.ipynb"
        nbformat.write(build_notebook(language), path)
        print(path)

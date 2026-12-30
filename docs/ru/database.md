# База данных

[English](../en/database.md) | [Հայերեն](../hy/database.md) | **Русский**

## Слои

| Слой | Таблицы | Содержание |
|---|---|---|
| Источники | `meta_page`, `meta_document`, `meta_file`, `meta_document_file` | страницы, документы, файлы, редакции |
| Измерения | `dim_university`, `dim_university_alias`, `dim_territory`, `dim_indicator`, `dim_category`, `dim_unit` | названия на трёх языках, идентификаторы, коды |
| Данные | `observation`, `accreditation`, `eu_project`, `eu_participation`, `eu_erasmus_project`, `eu_erasmus_participation`, `state_place`, `state_place_programme`, `state_place_total`, `state_contract` | опубликованные цифры, решения, европейские проекты |
| Служебные | `translation`, `qc_summary`, `meta_language` | память переводов, проверки качества, языки |
| Представления | `v_university`, `v_students`, `v_observation_latest`, `v_observation`, `v_accreditation`, `v_eu_participation`, `v_erasmus_participation`, `v_state_place_year`, `v_state_place`, `v_state_place_programme`, `v_state_contract_year`, `v_state_contract`, `v_sources`, `v_translation_required` | к чему обращаться с запросами |

Каждый столбец описан в [словаре данных](../data_dictionary.md).

## Вузы и идентификаторы

`university_id` (`ysu`, `aua`, `asue`) присвоен этим проектом и не меняется вместе с названием. В `dim_university` есть и коды других источников: `tax_id` (ՀՎՀՀ), `ror_id`, `openalex_id`. Филиалы не считаются отдельными вузами: у их цифр `scope` вида `branch_gyumri`, а город филиала указан в `dim_category`. Строка `observation` без `university_id` относится ко всей стране.

## Единица строки

Одна строка `observation` – одно число одного источника со страницей и цитатой. У числа, напечатанного в двух отчётах, две строки в `v_observation` и одна, из более позднего отчёта, в `v_observation_latest`. Разрезы – `scope`, `education_level`, `study_form`, `sex` и `citizenship`; `all` означает, что число не разбито. Отбирайте значение каждого из них: итоги стоят в таблице рядом со своими частями.

Для численности студентов это делает `v_students`: берёт напечатанный итог или складывает уровни, если итога в источнике нет (`method = 'sum_of_levels'`).

Одна строка `state_place` – одно учреждение или филиал в одной таблице решения, а его специальности и программы лежат в `state_place_programme`. У вуза может быть несколько строк за год: филиалы, «Араратский бакалавриат», очные и заочные места аспирантуры. Их складывает `v_state_place_year`. Одна строка `state_contract` – один договор; `v_state_contract_year` складывает выплаты по разделам бюджета. Если у вуза строк нет, значит, решения не дали ему мест или договоров с его названием не нашлось.

## Языки

В `*_source` хранится опубликованный текст, в `*_hy`, `*_en` и `*_ru` – названия на трёх языках. Отсутствующий перевод – `NULL`. `translation.method` говорит, откуда взят перевод, а `reviewed` истинно только после проверки человеком. `observation.note` есть только на английском.

## Примеры

Профили аккредитованных вузов, по строке на вуз:

```sql
SELECT name_ru, city_ru, accreditation_valid_to, students, students_period_end, works, works_year, n_eu_projects
FROM v_university
WHERE is_accredited
ORDER BY works DESC NULLS LAST;
```

Студенты одного вуза по годам. Итоги Американского университета – суммы его уровней:

```sql
SELECT period_start, students, method
FROM v_students
WHERE university_id = 'aua'
ORDER BY period_start;
```

Доля женщин среди студентов бакалавриата:

```sql
SELECT period_year, round(100 * max(value) FILTER (WHERE sex = 'female') / max(value) FILTER (WHERE sex = 'all'), 1) AS women_percent
FROM v_observation_latest
WHERE university_id = 'aua' AND indicator_id = 'students' AND education_level = 'bachelor' AND citizenship = 'all'
GROUP BY period_year
ORDER BY period_year;
```

Аккредитации, которые закончатся в течение года после сбора:

```sql
SELECT university_ru, accreditation_type, programme_ru, valid_to
FROM v_accreditation
WHERE is_valid AND valid_to < collected_on + INTERVAL 1 YEAR
ORDER BY valid_to;
```

Европейские проекты вузов и деньги, которые остаются у каждого из них:

```sql
SELECT university_ru, programme, count(DISTINCT project_id) AS projects, sum(net_ec_contribution_eur) AS net_eur
FROM v_eu_participation
WHERE university_id IS NOT NULL
GROUP BY ALL
ORDER BY net_eur DESC;
```

Бесплатные места приёма 2026 года:

```sql
SELECT university_ru, admission_year, places_bachelor, places_master, places_postgraduate, places_in_branches
FROM v_state_place_year
WHERE admission_year = 2026
ORDER BY places DESC;
```

Государственные контракты одного вуза по годам и разделам бюджета:

```sql
SELECT university_ru, contract_year, is_year_complete, budget_group_ru, count(*) AS contracts, sum(paid_amd) AS paid_amd
FROM v_state_contract
WHERE university_id = 'npua'
GROUP BY ALL
ORDER BY contract_year;
```

Налоги из [arm-tax-major](https://github.com/opendataam/arm-tax-major) соединяются по налоговому номеру `dim_university.tax_id`.

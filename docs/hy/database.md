# Տվյալների բազա

[English](../en/database.md) | **Հայերեն** | [Русский](../ru/database.md)

## Շերտեր

| Շերտ | Աղյուսակներ | Բովանդակություն |
|---|---|---|
| Աղբյուրներ | `meta_page`, `meta_document`, `meta_file`, `meta_document_file` | էջեր, փաստաթղթեր, ֆայլեր, խմբագրություններ |
| Չափումներ | `dim_university`, `dim_university_alias`, `dim_territory`, `dim_indicator`, `dim_category`, `dim_unit` | անվանումներ երեք լեզվով, նույնացուցիչներ, ծածկագրեր |
| Տվյալներ | `observation`, `accreditation`, `eu_project`, `eu_participation`, `eu_erasmus_project`, `eu_erasmus_participation`, `state_place`, `state_place_programme`, `state_place_total`, `state_contract` | հրապարակված թվեր, որոշումներ, եվրոպական նախագծեր |
| Ծառայողական | `translation`, `qc_summary`, `meta_language` | թարգմանությունների հիշողություն, որակի ստուգումներ, լեզուներ |
| Տեսքեր | `v_university`, `v_students`, `v_observation_latest`, `v_observation`, `v_accreditation`, `v_eu_participation`, `v_erasmus_participation`, `v_state_place_year`, `v_state_place`, `v_state_place_programme`, `v_state_contract_year`, `v_state_contract`, `v_sources`, `v_translation_required` | հարցումների համար |

Յուրաքանչյուր սյունակ նկարագրված է [տվյալների բառարանում](../data_dictionary.md)։

## Համալսարաններ և նույնացուցիչներ

`university_id`-ն (`ysu`, `aua`, `asue`) տալիս է այս նախագիծը, և այն չի փոխվում անվան հետ։ `dim_university`-ում կան նաև այլ աղբյուրների ծածկագրեր՝ `tax_id` (ՀՎՀՀ), `ror_id`, `openalex_id`։ Մասնաճյուղերն առանձին համալսարաններ չեն․ դրանց թվերն ունեն `branch_gyumri` տեսակի `scope`, իսկ մասնաճյուղի քաղաքը նշված է `dim_category`-ում։ `observation`-ի տողն առանց `university_id`-ի վերաբերում է ամբողջ երկրին։

## Տողի միավորը

`observation`-ի մեկ տողը մեկ աղբյուրի մեկ թիվ է՝ էջով և մեջբերումով։ Երկու հաշվետվությունում տպված թիվն ունի երկու տող `v_observation`-ում և մեկը՝ ավելի ուշ հաշվետվությունից, `v_observation_latest`-ում։ Բաժանումներն են `scope`, `education_level`, `study_form`, `sex` և `citizenship`. `all` նշանակում է, որ թիվը բաժանված չէ։ Զտեք դրանցից յուրաքանչյուրը, քանի որ աղյուսակում հանրագումարները դրված են իրենց մասերի կողքին։

Ուսանողների թվի համար դա անում է `v_students`-ը․ այն վերցնում է տպված հանրագումարը կամ գումարում մակարդակները, եթե աղբյուրը հանրագումար չի տալիս (`method = 'sum_of_levels'`)։

`state_place`-ի մեկ տողը մեկ հաստատություն կամ մասնաճյուղ է որոշման մեկ աղյուսակում, իսկ դրա մասնագիտություններն ու ծրագրերը `state_place_programme`-ում են։ Համալսարանը կարող է տարվա համար ունենալ մի քանի տող՝ մասնաճյուղեր, «Արարատյան բակալավրիատ», ասպիրանտուրայի առկա և հեռակա տեղեր։ Դրանք գումարում է `v_state_place_year`-ը։ `state_contract`-ի մեկ տողը մեկ պայմանագիր է, իսկ `v_state_contract_year`-ը գումարում է վճարումներն ըստ բյուջեի բաժինների։ Եթե համալսարանը տող չունի, ուրեմն որոշումները նրան տեղ չեն տվել կամ նրա անունով պայմանագիր չի գտնվել։

## Լեզուներ

`*_source`-ը պահում է հրապարակված տեքստը, իսկ `*_hy`, `*_en` և `*_ru` սյունակները՝ անվանումները երեք լեզվով։ Բացակայող թարգմանությունը `NULL` է։ `translation.method`-ը ցույց է տալիս թարգմանության ծագումը, իսկ `reviewed`-ը ճիշտ է միայն մարդու ստուգումից հետո։ `observation.note`-ը միայն անգլերեն է։

## Օրինակներ

Հավատարմագրված համալսարանների պրոֆիլները՝ մեկական տողով․

```sql
SELECT name_hy, city_hy, accreditation_valid_to, students, students_period_end, works, works_year, n_eu_projects
FROM v_university
WHERE is_accredited
ORDER BY works DESC NULLS LAST;
```

Մեկ համալսարանի ուսանողներն ըստ տարիների։ Ամերիկյան համալսարանի հանրագումարները նրա մակարդակների գումարներն են․

```sql
SELECT period_start, students, method
FROM v_students
WHERE university_id = 'aua'
ORDER BY period_start;
```

Կանանց մասնաբաժինը բակալավրիատի ուսանողների մեջ․

```sql
SELECT period_year, round(100 * max(value) FILTER (WHERE sex = 'female') / max(value) FILTER (WHERE sex = 'all'), 1) AS women_percent
FROM v_observation_latest
WHERE university_id = 'aua' AND indicator_id = 'students' AND education_level = 'bachelor' AND citizenship = 'all'
GROUP BY period_year
ORDER BY period_year;
```

Հավատարմագրումներ, որոնք ավարտվում են հավաքումից հետո մեկ տարվա ընթացքում․

```sql
SELECT university_hy, accreditation_type, programme_hy, valid_to
FROM v_accreditation
WHERE is_valid AND valid_to < collected_on + INTERVAL 1 YEAR
ORDER BY valid_to;
```

Համալսարանների եվրոպական նախագծերը և նրանցից յուրաքանչյուրին մնացող գումարը․

```sql
SELECT university_hy, programme, count(DISTINCT project_id) AS projects, sum(net_ec_contribution_eur) AS net_eur
FROM v_eu_participation
WHERE university_id IS NOT NULL
GROUP BY ALL
ORDER BY net_eur DESC;
```

2026 թվականի ընդունելության անվճար տեղերը․

```sql
SELECT university_hy, admission_year, places_bachelor, places_master, places_postgraduate, places_in_branches
FROM v_state_place_year
WHERE admission_year = 2026
ORDER BY places DESC;
```

Մեկ համալսարանի պետական պայմանագրերն ըստ տարիների և բյուջեի բաժինների․

```sql
SELECT university_hy, contract_year, is_year_complete, budget_group_hy, count(*) AS contracts, sum(paid_amd) AS paid_amd
FROM v_state_contract
WHERE university_id = 'npua'
GROUP BY ALL
ORDER BY contract_year;
```

[arm-tax-major](https://github.com/opendataam/arm-tax-major)-ի հարկային տվյալները միացվում են հարկ վճարողի համարով՝ `dim_university.tax_id`։

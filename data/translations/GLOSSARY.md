# Translation glossary and style

Shared by the Open Data Armenia repositories. Add the terms of this dataset at the end of the table.

## Files

- `labels.csv` is the translation memory: `source_lang,source_text,hy,en,ru,method,reviewed`. `source_text` is the published text and is never edited.
- `overrides.csv` holds corrections and wins over `labels.csv`: `source_text,hy,en,ru,method,reviewed,note`. An empty field keeps the machine translation.
- `method`: `official` (the publisher's own translation), the name of a model, `assistant` (written by an AI agent), `manual` (written by a person). `reviewed = true` only when a person has checked the row.

## Style

- Order of preference: the publisher's translation, a term of this glossary, the machine translation.
- Terms of official statistics: SNA 2008 / СНС 2008, NACE Rev. 2, COICOP, HS / ТН ВЭД, IMF GFS; Russian as in Armstat and CIS-Stat publications.
- Labels are noun phrases without a final full stop, in sentence case even when the source is in capitals.
- Numbers, years, codes, chemical formulas and footnote marks stay as they are.
- Names of people, companies and places are transliterated, not translated: Gyumri / Гюмри, Vayots Dzor / Вайоц Дзор. The names of territories come from `arm-territories`.
- An obvious misprint of the source is translated by its meaning; the source text stays unchanged.
- Quotation marks: "…" in English, «…» in Russian and Armenian. An Armenian sentence ends with ։ (U+0589), not with a colon.

## Terms

| hy | en | ru |
|---|---|---|
| ՀՀ (Հայաստանի Հանրապետություն) | RA (Republic of Armenia) | РА (Республика Армения) |
| ՀՀ կառավարություն | Government of the RA | Правительство РА |
| նախարարություն | Ministry | министерство |
| Պետական եկամուտների կոմիտե (ՊԵԿ) | State Revenue Committee (SRC) | Комитет государственных доходов (КГД) |
| Վիճակագրական կոմիտե (Արմստատ) | Statistical Committee (Armstat) | Статистический комитет (Армстат) |
| մարզ | marz | марз |
| համայնք | community | община |
| ընդամենը | total | всего |
| այդ թվում | of which | в том числе |
| դրամ (never "drachma" / «драхма») | AMD | драм |
| հազ. դրամ / մլն դրամ / մլրդ դրամ | thousand / million / billion AMD | тыс. / млн / млрд драмов |
| տոկոս | percent | процент |
| պետական բյուջե | state budget | государственный бюджет |
| եկամուտներ | revenue | доходы |
| ծախսեր | expenditure | расходы |
| պակասուրդ (դեֆիցիտ) | deficit | дефицит |
| ԱԱՀ (ավելացված արժեքի հարկ) | VAT | НДС |
| ՀՆԱ (համախառն ներքին արդյունք) | GDP | ВВП |
| ՊՈԱԿ | SNCO (state non-commercial organisation) | ГНКО (государственная некоммерческая организация) |
| ՓԲԸ / ԲԲԸ / ՍՊԸ | CJSC / OJSC / LLC | ЗАО / ОАО / ООО |
| Որակի ապահովման ազգային կենտրոն (ՈԱԱԿ) | ANQA | ANQA (Национальный центр обеспечения качества) |
| հավատարմագրում (ինստիտուցիոնալ, ծրագրային) | accreditation (institutional, programme) | аккредитация (институциональная, программная) |
| բուհ, համալսարան | university | вуз, университет |
| մասնաճյուղ | branch | филиал |
| բակալավրիատ / մագիստրատուրա | bachelor's / master's | бакалавриат / магистратура |
| առկա / հեռակա | full-time / part-time | очная / заочная форма |
| ընդունվածներ | admitted students | принятые студенты |
| շրջանավարտներ | graduates | выпускники |
| ուսումնական տարի | academic year | учебный год |
| ազգային կոնտակտային կետ | National Contact Point (NCP) | национальный контактный центр |

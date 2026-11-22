# content: генерация карточек NGSL

Пайплайн, который заполняет `data/words.json` карточками для знаменательных слов NGSL 1.2 и переводит их на языки пользователя в `data/words.i18n.json`. Сам контент пишут субагенты Claude Code. Скрипты нарезают для них работу, проверяют ответы правилами из `data/README.md` и собирают результат.

Веб-приложение этот проект не использует: оно читает только готовый `data/words.json`.

## Установка

Нужен [uv](https://docs.astral.sh/uv/); Python 3.11 он поставит сам.

```bash
cd content && uv sync
```

Все команды пайплайна запускаются из корня репозитория:

```bash
uv run --project content content <шаг> [аргументы]
```

Каталог данных по умолчанию — `data/` в корне репозитория. Другой каталог задаётся флагом `--data DIR` перед шагом.

## Пайплайн

```
NGSL_12_stats.csv
   │ 1 classify-batches        скрипт
   ▼
gen/classify/NNN.in.json  ──2──► субагенты Sonnet (prompts/classify.md) ──► NNN.out.json
   │ 3 merge-pos               скрипт → gen/pos.json, gen/dropped.md (просматривает человек)
   ▼
   │ 4 card-batches            скрипт: уровни, формы-леммы, пачки по 20
   ▼
gen/cards/NNN.in.json     ──5──► субагенты card-writer (prompts/card.md) ──► NNN.json
   │ 6 validate                скрипт → gen/report.json; невалидное снова уходит в шаг 4
   ▼
   │ 7 assemble                скрипт → data/words.json и data/words.i18n.json
```

Перевод на язык `L` (`hi`, `id`, `es`, `pt`, `vi`, `tr`) — ветка от готовых карточек, своя для каждого языка:

```
gen/cards/ (валидные последние версии, только английская часть)
   │ translate-batches --lang L      скрипт: пачки по 50
   ▼
gen/translate/L/NNN.in.json ──► card-translator (prompts/translate/translate.md) ──► NNN.json
                            ──► card-reviewer (prompts/translate/review.md)     ──► NNN.reviewed.json
   │ validate --lang L               скрипт → gen/translate/L/report.json; невалидное и устаревшее снова уходит в пачку
   ▼
   │ 7 assemble                      скрипт → data/words.i18n.json
```

| Шаг | Команда | Что делает |
|---|---|---|
| 1 | `classify-batches` | Режет CSV на пачки по 200 лемм. Отказывается работать, если пачки уже есть. |
| 2 | субагенты | Для каждой леммы определяют основную часть речи или `null` для отбрасываемых слов (сегменты перечислены в `prompts/classify.md`). Помечают сомнительные случаи. |
| 3 | `merge-pos [--force]` | Проверяет ответы: каждая лемма ровно один раз, поля корректны. Пишет `pos.json` и `dropped.md`. Без `--force` не перезаписывает `pos.json`, потому что в нём могут быть ручные правки. Леммам из первых 30 по частотности ставит `null`, что бы ни ответил субагент. |
| 4 | `card-batches [--pilot \| --ids a,b] [--limit N]` | Пишет следующие пачки карточек. Подробности ниже. |
| 5 | субагенты | Пишут карточки в черновик `NNN.draft.json`, проверяют его через `validate --file` и переименовывают в `NNN.json`. |
| 6 | `validate [--file F]` | Без `--file` проверяет последнюю версию каждой карточки и пишет `report.json`. С `--file` проверяет один ответ субагента. Код выхода 1, если есть ошибки. |
| 7 | `assemble` | Собирает валидные карточки в `data/words.json` (порядок `freqRank`, ключи как в `data/README.md`, отступ табами) и те же карточки с переводами в `data/words.i18n.json`. Печатает, скольких слов не хватает по каждому языку. Падает и оставляет старые файлы, если на какую-то часть речи приходится меньше 3 слов. |

Шаги перевода:

| Команда | Что делает |
|---|---|
| `translate-batches --lang L [--pilot --run R \| --ids a,b \| --limit N] [--size N]` | Пишет следующие пачки перевода на язык `L`. Подробности ниже. |
| субагенты `card-translator`, `card-reviewer` | Переводчик пишет черновик `NNN.draft.json`, проверяет его через `validate --file` и переименовывает в `NNN.json`. Вычитчик копирует `NNN.json` в `NNN.review.draft.json`, правит, проверяет и переименовывает в `NNN.reviewed.json`. |
| `validate --file F` | Тот же флаг, что у карточек: файл из `gen/translate/<lang>/` или пилотного прогона проверяется как перевод, по английской части из его `NNN.in.json`. |
| `validate --lang L [--run R]` | Проверяет последний вычитанный перевод каждого слова и пишет `report.json` в каталог языка. Печатает `N valid, N invalid, N stale, N not translated`. Код выхода 1, если есть невалидные или устаревшие. С `--run` проверяет пилотный прогон и считает только его слова. |
| `pilot-compare --lang L --runs a,b,…` | Пилот: кладёт версии прогонов рядом под перемешанными буквами для слепого судьи. |
| `pilot-summary --lang L [--file F]` | Пилот: сводка оценок судьи по прогонам. С `--file` только проверяет один ответ судьи. |

### Словарь и уровни

В словарь входят леммы, у которых в `pos.json` указана часть речи (`noun`, `verb`, `adjective`, `adverb`, `preposition`, `conjunction`, `pronoun`). Уровни не генерируются. Слова словаря в порядке частотности делятся на 6 равных групп A1…C2: `LEVELS[i * 6 // n]`.

### Пачки карточек (шаг 4)

- **Без аргументов** берёт слова без валидной последней версии карточки, по частотности.
  - Слова из ожидающих пачек пропускаются. Ожидающая пачка — та, у которой есть `NNN.in.json`, но нет `NNN.json`.
  - Невалидная карточка возвращается в новую пачку вместе со списком ошибок (`errors`) и прошлой версией (`previous`).
  - Слово, у которого 3 последние версии подряд невалидны, не берётся и попадает в `gen/stuck.md`.
- **`--pilot`** берёт 25 слов, равномерно разбросанных по частотному списку, даже если их карточки уже валидны.
- **`--ids a,b`** берёт указанные слова, тоже даже валидные.
- **`--limit N`** ограничивает число новых пачек. Работает только без `--pilot` и `--ids`.

Каждый элемент пачки:

```json
{ "word": "find", "pos": "verb", "level": "A1", "freqRank": 81, "lemmaForms": ["found"] }
```

`lemmaForms` — леммы словаря, похожие на формы этого слова. Их нельзя ставить в пропуск Cloze, потому что это другие слова словаря.

### Версии и попытки

Отдельного файла состояния нет, всё выводится из файлов в `data/gen/cards/`.

- Пачки нумеруются одной сквозной последовательностью, первичные и перегенерация вперемешку.
- Актуальная версия карточки берётся из ответа с наибольшим номером, в котором она есть.
- Учитываются только id, которые пачка запрашивала в своём `NNN.in.json`. Лишние ключи в ответе игнорируются, а `validate --file` о них сообщает.

### Пачки перевода

Элемент пачки — английская часть карточки, без русских текстов и без того, что переводчику не нужно (форм и вариантов Cloze):

```json
{ "word": "house", "pos": "noun", "level": "A1", "register": "neutral", "source": "c88d3063d4317b8a",
  "definition": "…", "examples": ["Our house has three bedrooms.", "…"], "collocations": ["buy a house", "…"],
  "similar": ["home", "apartment"], "cloze": ["Most {{houses}} in this village have red roofs.", "…"] }
```

Ответ переводчика — объект по id, в значении ровно четыре ключа. `examples`, `similar` и `cloze` — списки строк в порядке английских; английскую часть ответ не повторяет и изменить не может:

```json
{ "house": { "translations": [{ "text": "rumah", "share": 100 }], "examples": ["…"], "similar": ["…"], "cloze": ["…"] } }
```

- **Без аргументов** берёт слова с валидной карточкой, у которых нет валидного вычитанного перевода, по частотности.
  - Перевод считается готовым только после вычитки: версии читаются из `NNN.reviewed.json`.
  - Слова из пачек без `NNN.reviewed.json` пропускаются: такая пачка ждёт перевода или вычитки.
  - Невалидный перевод возвращается в новую пачку с `errors` и `previous`. После 3 невалидных версий подряд слово попадает в `gen/translate/L/stuck.md`.
  - **Устаревший перевод.** `source` — отпечаток английской части карточки и части речи (без русских полей и без `level`). Если карточку перегенерировали или слову поменяли часть речи в `pos.json`, отпечаток меняется, а перевод с прежним `source` считается устаревшим: `validate --lang` называет его в `stale`, в `words.i18n.json` он не попадает, а `translate-batches` берёт слово заново, без `previous`.
- **`--pilot --run R`** берёт 100 слов, равномерно разбросанных по частотному списку, и пишет пачки в `gen/translate-pilot/R/L/`. Все прогоны переводят одни и те же слова и не спорят за «последнюю версию».
- **`--ids a,b`** берёт указанные слова, даже с готовым переводом.
- **`--limit N`** ограничивает число новых пачек. **`--size N`** задаёт размер пачки.

Состояние языка, как и у карточек, выводится только из файлов в его каталоге.

## Файлы в `data/gen/`

Каталог в `.gitignore`. Это рабочее состояние пайплайна, по нему прогон продолжается в любой сессии.

| Файл | Кто пишет | Что это |
|---|---|---|
| `classify/NNN.in.json`, `NNN.out.json` | шаг 1 / субагенты | пачки классификации и ответы |
| `pos.json` | шаг 3, правки руками | `{lemma: pos \| null}` для всех лемм NGSL |
| `dropped.md` | шаг 3 | сначала сомнительные, потом отброшенные, с причинами |
| `cards/NNN.in.json`, `NNN.draft.json`, `NNN.json` | шаг 4 / субагенты | пачки карточек, черновики и ответы |
| `report.json` | шаг 6 | ошибки по id, только невалидные |
| `stuck.md` | шаг 4 | слова после 3 неудачных попыток подряд |
| `translate/<lang>/NNN.in.json` | `translate-batches` | пачки перевода: английская часть карточек |
| `translate/<lang>/NNN.draft.json`, `NNN.json` | `card-translator` | черновик и перевод |
| `translate/<lang>/NNN.review.draft.json`, `NNN.reviewed.json` | `card-reviewer` | черновик вычитки и вычитанный перевод; только он идёт в сборку |
| `translate/<lang>/report.json`, `stuck.md` | `validate --lang`, `translate-batches` | невалидные и устаревшие переводы; слова после 3 неудач подряд |
| `translate-pilot/<run>/<lang>/` | пилот | те же файлы для одного пилотного прогона |
| `translate-pilot/compare/<lang>/` | `pilot-compare`, `translation-judge`, `pilot-summary` | пачки сравнения `NNN.in.json`, ответы судьи `NNN.json`, `key.json` (какая буква — какой прогон), `summary.md` |

## Как провести прогон

Субагентов запускает основная сессия Claude Code.

### 1. Классификация

```bash
uv run --project content content classify-batches     # 15 пачек
```

На каждую пачку запустить субагента на Sonnet, по 4 параллельно:

```
Read content/prompts/classify.md and follow it.
Input: data/gen/classify/NNN.in.json
Output: data/gen/classify/NNN.out.json
```

```bash
uv run --project content content merge-pos
```

Если `merge-pos` сообщает об ошибках, перезапустить субагента на названной пачке. После этого просмотреть `data/gen/dropped.md` и внести правки прямо в `data/gen/pos.json`.

### 2. Пилот

```bash
uv run --project content content card-batches --pilot
```

Запустить субагента `card-writer` (`.claude/agents/card-writer.md`: Opus с effort low, только Read, Write и Bash, поэтому своих агентов он не запускает):

```
Input: data/gen/cards/NNN.in.json
Output: data/gen/cards/NNN.json
```

Прочитать `data/gen/cards/NNN.json`. Если карточки не устраивают, поправить `prompts/card.md` (и при необходимости `prompts/card-examples.json`) и повторить `card-batches --pilot`.

### 3. Полный прогон

Повторять, пока `card-batches` создаёт пачки:

```bash
uv run --project content content card-batches --limit 8
# 8 субагентов card-writer параллельно, по одному на пачку
uv run --project content content validate
```

Агент пишет и исправляет черновик `NNN.draft.json` и переименовывает его в `NNN.json`, только когда закончит. Пока черновик не переименован, пачка считается ожидающей, поэтому `card-batches` можно запускать в любой момент, в том числе при скользящем окне: агент закончил → `card-batches --limit 1` → новый агент.

Если прогон прервался (например, кончилась квота), пачки без `NNN.json` остаются ожидающими, а их черновики не учитываются. Их нужно доделать до новых `card-batches`: `card-batches --limit N` ожидающие пачки не доделывает, а создаёт новые.

`assemble` можно запускать в любой момент: в `words.json` попадают только валидные карточки.

```bash
uv run --project content content assemble
```

Прогон закончен, когда `card-batches` печатает `0 new batches` и не печатает строку `waiting for output`. После этого нужно разобрать `stuck.md` и ещё раз запустить `validate` и `assemble`.

## Как провести перевод

Субагентов запускает основная сессия Claude Code, не больше 8 одновременно. Агенты: `card-translator`, `card-reviewer` (`.claude/agents/`, только Read, Write и Bash), для пилота ещё `translation-judge` (Opus, effort high). Русский текст им не показывается: в пачках его нет.

Задание переводчику и вычитчику:

```
Language: es
Input: data/gen/translate/es/NNN.in.json
Output: data/gen/translate/es/NNN.json
```

```
Language: es
Input: data/gen/translate/es/NNN.in.json
Translation: data/gen/translate/es/NNN.json
Output: data/gen/translate/es/NNN.reviewed.json
```

### 1. Пилот: режим

Пилот выбирает модель, effort и размер пачки. Он идёт на двух языках, `es` и `hi`; выбранный режим применяется ко всем шести. Режим прогона задаётся параметрами `model` и `effort` при запуске агента и один на переводчика и вычитчика. Имя прогона — режим и размер пачки: `opus-low-20`.

```bash
for lang in es hi; do for mode in opus-low opus-medium sonnet-low sonnet-medium; do
  uv run --project content content translate-batches --lang $lang --pilot --run $mode-20; done; done
```

На каждую пачку запустить переводчика, потом вычитчика, оба в режиме прогона. Затем проверить каждый прогон:

```bash
uv run --project content content validate --lang es --run opus-low-20     # 100 valid, 0 invalid, 0 stale, 0 not translated
```

Невалидные слова в пилоте не перегенерируются через `translate-batches`: повторный `--pilot` создал бы новые пачки на те же слова. Нужно удалить `NNN.json` и `NNN.reviewed.json` этой пачки и перезапустить на ней переводчика и вычитчика. Сколько слов не прошло валидатор с первого раза — тоже сигнал о режиме.

Сравнение вслепую:

```bash
uv run --project content content pilot-compare --lang es --runs opus-low-20,opus-medium-20,sonnet-low-20,sonnet-medium-20
# на каждую пачку data/gen/translate-pilot/compare/es/NNN.in.json — агент translation-judge:
#   Language: es / Input: …/NNN.in.json / Output: …/NNN.json
uv run --project content content pilot-summary --lang es
```

`summary.md` — таблица прогонов (средние оценки по критериям, общее среднее, доля карточек, которые изменил вычитчик) и по три слабейших и сильнейших слова каждого прогона с комментарием судьи. Режим выбирает человек, прочитав сводки и несколько карточек. Если по итогам правится промпт, пилот повторяется на тех же словах: удалить `data/gen/translate-pilot/` и начать сначала.

### 2. Пилот: размер пачки

На выбранном режиме сделать ещё один прогон с другим размером и сравнить его с прежним:

```bash
uv run --project content content translate-batches --lang es --pilot --run opus-low-50 --size 50
# перевод, вычитка, validate --lang es --run opus-low-50
rm -r data/gen/translate-pilot/compare
uv run --project content content pilot-compare --lang es --runs opus-low-20,opus-low-50
# судья, потом pilot-summary --lang es
```

Выбранные режим и размер записываются в агентов (`model`, `effort`) и в `TRANSLATE_BATCH`, а выбранный прогон копируется в `data/gen/translate/<lang>/`.

Выбор по пилоту 2026-11-14: **Opus, effort medium, пачки по 50 слов**. По режиму слепой судья поставил Opus medium выше остальных на обоих языках (среднее `es` 4.91, `hi` 4.88; Opus low 4.72 и 4.72, Sonnet medium 4.72 и 4.62, Sonnet low 4.68 и 4.60). По размеру пачки 20 и 50 сравнялись (`es` 4.82 и 4.85, `hi` 4.80 и 4.79), а 50 вдвое с лишним сокращает число запусков агентов.

### 3. Полный прогон

Для каждого языка повторять, пока `translate-batches` создаёт пачки:

```bash
uv run --project content content translate-batches --lang es --limit 8
# 8 субагентов card-translator параллельно, по одному на пачку; на каждую готовую пачку — card-reviewer
uv run --project content content validate --lang es
```

Пачка занята, пока у неё нет `NNN.reviewed.json`, поэтому `translate-batches` можно запускать в любой момент, в том числе при скользящем окне. Если прогон прервался, сначала доделать ожидающие пачки: `translate-batches` печатает их номера в строках `waiting for translation` и `waiting for review`, а новые пачки на эти слова не создаёт.

Язык готов, когда `translate-batches --lang L` печатает `0 new batches` без строк `waiting for …`, а `validate --lang L` — `N valid, 0 invalid, 0 stale, 0 not translated`. Слова из `stuck.md` языка разбираются руками. `assemble` можно запускать в любой момент: он печатает, скольких слов не хватает по каждому языку, а когда готовы все — `all 7 languages`.

## Если что-то пошло не так

| Ситуация | Что делать |
|---|---|
| `card-batches` печатает `waiting for output (earlier batches): 005` | Субагент пачки 005 не дописал ответ. Запустить его на этой пачке ещё раз. Новые пачки с этими словами не создаются, пока старая ждёт ответа. |
| Ответ субагента — битый JSON | Все шаги останавливаются с ошибкой, в которой назван файл. Удалить этот `NNN.json`: пачка снова станет ожидающей, после чего перезапустить субагента. |
| Слово в `stuck.md` | Исправить карточку руками прямо в её последнем `NNN.json` и запустить `validate`. Другой вариант — перегенерировать через `card-batches --ids слово`. |
| Поменяли часть речи в `pos.json` после того, как карточка готова | Старая карточка останется валидной. Перегенерировать через `card-batches --ids слово`. Переводы слова на все языки при этом устаревают и переводятся заново. |
| Добавили или убрали слова в `pos.json` | Уровни остальных слов сдвинутся при следующем `assemble`. Сами карточки от уровня не зависят. |
| `error: …pos.json is missing; run merge-pos first` | Шаг запущен до классификации или с неверным `--data`. |
| `translate-batches` печатает `waiting for translation: 005` | У пачки нет `NNN.json`: переводчик не закончил. Запустить `card-translator` на ней ещё раз. |
| `translate-batches` печатает `waiting for review: 005` | Перевод есть, а `NNN.reviewed.json` нет. Запустить `card-reviewer` на этой пачке. Пока пачка не вычитана, её слова заняты и в сборку не попадают. |
| `validate --lang L` сообщает `N stale` | Карточки этих слов перегенерировали после перевода (список — в `report.json` языка). Запустить `translate-batches --lang L`: слова уйдут в новые пачки, переводятся заново. Так для каждого языка. |
| Слово в `translate/L/stuck.md` | Исправить перевод руками в его последнем `NNN.reviewed.json` и запустить `validate --lang L`, или перевести заново через `translate-batches --lang L --ids слово`. |

## Устройство кода

| Модуль | Ответственность |
|---|---|
| `files.py` | `ContentError`, чтение JSON с понятными ошибками, атомарная запись |
| `paths.py` | все пути пайплайна от каталога данных |
| `ngsl.py` | чтение `NGSL_12_stats.csv` |
| `dictionary.py` | `POS`, `LEVELS`, `DictWord`, уровни, загрузка словаря из `pos.json` |
| `forms.py` | `lemma_forms`: кандидаты в формы-леммы |
| `classify.py` | шаги 1 и 3 |
| `rules.py` | `validate_card`: правила `data/README.md`, единственный источник правил |
| `store.py` | `BatchDir`: файлы пачек в одном каталоге — номера, стадии, ожидающие, версии; карточки и переводы используют его одинаково |
| `validate.py` | шаг 6 |
| `batches.py` | шаг 4 |
| `assemble.py` | шаг 7: `words.json` и `words.i18n.json` |
| `cli.py` | аргументы, вывод, коды выхода |

Всё, что относится к переводу карточек на другие языки, лежит в подпакете `translate/`:

| Модуль | Ответственность |
|---|---|
| `translate/rules.py` | `LANGS`, вход переводчика `translation_item`, отпечаток `english_source`, `validate_translation`: единственный источник правил перевода |
| `translate/validate.py` | состояние переводов языка: готов, невалиден, устарел; `validate` для файла и для языка |
| `translate/batches.py` | шаг `translate-batches`, `stuck.md` языка |
| `translate/i18n.py` | запись `words.i18n.json` из записи `words.json` и переводов |
| `translate/pilot.py` | пилот: слепое сравнение прогонов, проверка ответа судьи, сводка |

Промпты лежат в `prompts/`: `classify.md`, `card.md` и `card-examples.json` с тремя образцовыми карточками (`house`, `find`, `between`); для перевода — каталог `prompts/translate/`: `translate.md`, `translate-examples.json` (переводы тех же трёх карточек на шесть языков), `review.md` и `judge.md`.

Правила карточки проверяются в двух местах: в `rules.py` и в `web/src/lib/content/words.test.ts`. Для генерации главный — `rules.py`. При изменении правила нужно поправить оба места и `data/README.md`.

## Тесты

```bash
cd content && uv run pytest
```

- `test_prompt_examples.py` проверяет, что образцовые карточки из промпта проходят валидатор на настоящем списке NGSL.
- `tests/translate/` держит тесты перевода; `test_translate_examples.py` из него проверяет, что образцовые переводы проходят валидатор перевода, а их вход совпадает с английской частью образцовых карточек.
- `test_ngsl.py::test_repository_csv_is_fixed` читает настоящий `data/wordlists/NGSL_12_stats.csv`, поэтому ему нужен локальный `data/`.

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

Эта ветка — старый пайплайн: один переводчик делает всю карточку. Рядом есть два новых, раздельных, на Sonnet: словарная часть и предложения; см. «Перевод двумя пайплайнами».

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
| `translate-dict/<lang>/`, `translate-sentences/<lang>/` | `split-batches`, `dict-translator`, `sentence-translator`, `split-validate` | пачки новых пайплайнов (`NNN.in.json`, `NNN.draft.json`, `NNN.json`), `halves.json` (половина частотности каждой пачки), `report.json`, `stuck.md`; см. «Перевод двумя пайплайнами» |
| `pilot-dict/<run>/<lang>/`, `pilot-sentences/<run>/<lang>/` | пилот новых пайплайнов, `split-baseline` | те же файлы для одного пилотного прогона; `opus-medium-50` — эталон, разрезанный на две части |
| `pilot-dict/compare/<round>/<lang>/`, `pilot-sentences/compare/<round>/<lang>/` | `split-compare`, `dict-judge`, `sentence-judge`, `split-summary` | пачки сравнения, ответы судьи, `key.json`, `summary.md` раунда |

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

Так работает старый пайплайн (`card-translator`, `card-reviewer`); он остаётся как есть. Новые пайплайны — в разделе «Перевод двумя пайплайнами» ниже.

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

## Перевод двумя пайплайнами

Второй способ перевести карточки: работа делится на два отдельных пайплайна, и оба идут на Sonnet без второго прогона вычитки. **Словарная часть** (`dict`) — `translations` слова и пояснения к похожим словам `similar`. **Предложения** (`sentences`) — переводы `examples` и `cloze`; они получают на вход готовые `translations` слова, чтобы слово в предложениях переводилось так же, как в карточке. Старый пайплайн остаётся как есть: его агенты, промпты, команды и данные не менялись.

```
gen/cards/ (валидные карточки, английская часть)
   │ split-batches --part dict --lang L           скрипт: пачки по 20
   ▼
gen/translate-dict/L/NNN.in.json ──► dict-translator (prompts/translate-dict/translate.md) ──► NNN.json
   │ split-validate --part dict --lang L
   ▼
   │ split-batches --part sentences --lang L      скрипт: только слова с валидной словарной частью
   ▼
gen/translate-sentences/L/NNN.in.json ──► sentence-translator (prompts/translate-sentences/translate.md) ──► NNN.json
   │ split-validate --part sentences --lang L
   ▼
   │ assemble                                     скрипт → data/words.i18n.json
```

Агенты (`.claude/agents/`): `dict-translator` и `sentence-translator` (Sonnet, effort medium, только Read, Write и Bash), для пилота `dict-judge` и `sentence-judge` (Opus, effort high). Русский текст им не показывается.

### Команды

| Команда | Что делает |
|---|---|
| `split-batches --part P --lang L [--pilot --run R \| --ids a,b \| --limit N] [--half high\|low]` | Пишет следующие пачки части `P` (`dict` или `sentences`) на язык `L`, по 20 слов. Каталог: `gen/translate-<P>/L/`, для пилота `gen/pilot-<P>/R/L/`. Пачка никогда не смешивает половины частотности (`high` — `freqRank ≤ 1435`, `low` — остальные), пачки `high` идут первыми; половина каждой новой пачки дописывается в `halves.json` и печатается строкой `halves: 001 high, …`. `--half` (только без `--pilot` и `--ids`) берёт слова одной половины; `stuck.md` при этом по-прежнему перечисляет застрявшие слова обеих. |
| `split-batches --part sentences --lang L --pilot --run R (--dict-run D \| --no-dict)` | Пилот предложений обязан сказать, откуда брать `translations`: из пилотного прогона `D` словарной части или не брать вовсе (`--no-dict`). Если у части пилотных слов в `D` нет валидной словарной части, команда падает со списком слов. |
| `split-validate --part P --lang L [--run R]` | Проверяет последний ответ каждого слова и пишет `report.json` в каталог языка. Печатает `N valid, N invalid, N stale, N not translated`, затем те же числа строками `high: …` и `low: …` (они же в `report.json`, ключ `halves`). Код выхода 1, если есть невалидные или устаревшие. |
| `validate --file F` | Тот же флаг, что у карточек и старого перевода: черновик из `gen/translate-<P>/L/` или `gen/pilot-<P>/R/L/` проверяется валидатором своей части. Агент-переводчик запускает его на черновике. |
| `split-baseline --lang L` | Пилот: режет вычитанный перевод старого прогона `opus-medium-50` на две части и пишет их как прогоны `opus-medium-50` обоих пайплайнов (те же 40 слов, что в пилоте). |
| `split-compare --part P --lang L --round N --runs a,b,…` | Пилот: кладёт версии прогонов рядом под перемешанными буквами для слепого судьи, в `gen/pilot-<P>/compare/N/L/`. Не больше 6 прогонов; пачки по 10 слов. У предложений судья видит и `translations`, с которыми писалась каждая версия. |
| `split-summary --part P --lang L --round N [--file F]` | Пилот: сводка оценок судьи по прогонам. С `--file` только проверяет один ответ судьи и печатает `judge file ok`. |

Ответ переводчика — объект по id с ровно двумя ключами: `translations` и `similar` у словарной части, `examples` и `cloze` у предложений. Лишнее поле (например, `translations` в ответе предложений) — ошибка `unexpected …`.

Элемент пачки словарной части — тот же, что у старого перевода. Элемент пачки предложений:

```json
{ "word": "house", "pos": "noun", "level": "A1", "register": "neutral", "source": "…", "definition": "…",
  "examples": ["Our house has three bedrooms.", "…"], "cloze": ["Most {{houses}} in this village have red roofs.", "…"],
  "translations": [{ "text": "casa", "share": 100 }] }
```

`translations` во входе предложений — валидная словарная часть этого слова; её нет только в пилоте с `--no-dict`. Похожих слов и коллокаций у предложений нет.

### Правила пачек и сборки

- **Старый перевод важнее.** `split-batches` без `--pilot` и `--ids` не берёт слова, у которых на языке уже есть валидный, не устаревший вычитанный перевод старого пайплайна. `assemble` берёт язык слова из старого перевода; только если его нет или он устарел, берёт новые, когда на этом языке валидны и не устарели обе части. Слово готово, если есть любой из двух источников.
- **Предложения ждут словарную часть.** Слово попадает в пачку предложений, когда его словарная часть валидна и не устарела.
- **Устаревание.** `source` словарной части — отпечаток английской части карточки, как у старого перевода. `source` предложений покрывает английскую часть и `translations`: перевели словарную часть заново — другие `translations`, предложения этого слова устарели, не идут в сборку и попадают в новую пачку без `previous`.
- Невалидный ответ возвращается в новую пачку с `errors` и `previous`; после 3 невалидных версий подряд слово попадает в `stuck.md` каталога языка своей части. Пачка ждёт, пока у неё нет `NNN.json` (`waiting for translation`).

### Как провести перевод

Субагентов запускает основная сессия Claude Code, не больше 8 одновременно. Задание переводчику называет язык, вход, выход и добавки к промпту (файлы `variants/…md`; список может быть пустым):

```
Language: es
Input: data/gen/translate-dict/es/NNN.in.json
Output: data/gen/translate-dict/es/NNN.json
Variants: none
```

Или с добавками (пути от корня репозитория, в порядке чтения):

```
Language: es
Input: data/gen/pilot-dict/sonnet-medium-d2d3/es/001.in.json
Output: data/gen/pilot-dict/sonnet-medium-d2d3/es/001.json
Variants: content/prompts/translate-dict/variants/d2-shares.md, content/prompts/translate-dict/variants/d3-contrast.md
```

Агент читает `translate.md` своей части, затем добавки по порядку, пишет черновик `NNN.draft.json`, проверяет его через `validate --file` и переименовывает в `NNN.json`. Добавки дополняют правила базового промпта. Временные файлы агент держит в своём каталоге scratchpad (`<part>-<lang>-<run|prod>-NNN/`), в ответ они не попадают.

```bash
uv run --project content content split-batches --part dict --lang es --limit 8
# до 8 субагентов dict-translator параллельно, по одному на пачку
uv run --project content content split-validate --part dict --lang es
uv run --project content content split-batches --part sentences --lang es --limit 8
# sentence-translator; split-validate --part sentences --lang es
uv run --project content content assemble
```

### Рабочий прогон

Как переводится весь словарь (спека `docs/superpowers/specs/2026-11-22-translation-rollout-design.md`).

- **Половины частотности.** Граница зашита в `split/halves.py`: `HIGH_MAX_RANK = 1435`, то есть первые 1367 из 2733 слов. Она не пересчитывается при запуске: слово не переходит в другую половину между попытками. Если словарь заметно изменится, границу пересчитывают вручную.
- **Словарная часть.** `translate.md` и в задании `Variants: content/prompts/translate-dict/variants/d8-contrast-rules.md` (D8 — D3 в виде правил, без notes.md; строка D8 в `prompts/translate-dict/variants/NOTES.md`). Effort medium. Пачка `high` идёт в `dict-translator` как есть (Sonnet), пачка `low` — в `dict-translator` с `model: "opus"` в вызове Agent. Половина пачки берётся из `halves.json`. D3 не берётся: на Opus его останавливали safeguards. D8 проверен пилотом только на Opus (`r6`, hi); на Sonnet он идёт без пилота, с `es` на обеих половинах. Исключение: в `hi` пачка `low` 005 (20 слов) сделана на D3, остальные 663 слова `low` — на D8; половину `high` дал старый конвейер.
- **Предложения.** Выбраны пилотом предложений (раунды `r1`, `r2`, таблица в `prompts/translate-sentences/variants/NOTES.md`): `translate.md` и в задании `Variants: content/prompts/translate-sentences/variants/s5-native-first.md`. Effort medium. Обе половины, `high` и `low`, идут в `sentence-translator` с `model: "opus"` в вызове Agent: Sonnet с той же добавкой отставал от эталона на обеих половинах. `--half` можно не передавать, пачки всё равно не смешивают половины.
- **Порядок.** Словарная часть `hi`, пилот предложений, предложения `hi`, затем `es`, затем `id`, `pt`, `vi`, `tr`. Остановки с отчётом и ожиданием решения человека: после словарной части `hi`, после каждого раунда пилота предложений, после предложений `hi`, после `es`.
- **Застрявшие слова** (`stuck.md`) не держат язык: язык закрывается, а слова добиваются в конце, способом, согласованным с человеком.

```bash
uv run --project content content split-batches --part dict --lang hi --half high --limit 8
# до 8 dict-translator параллельно, Variants: d8-contrast-rules.md
uv run --project content content split-batches --part dict --lang hi --half low --limit 8
# до 8 dict-translator с model: "opus", Variants: d8-contrast-rules.md
uv run --project content content split-validate --part dict --lang hi
uv run --project content content split-batches --part sentences --lang hi --limit 8
# до 8 sentence-translator с model: "opus", Variants: s5-native-first.md
uv run --project content content split-validate --part sentences --lang hi
```

### Как провести пилот

Пилот выбирает промпт и effort для каждого пайплайна и показывает, догоняет ли он эталон. Слова: 40, равномерно по частотному списку, из 100 слов старого пилота; языки `es` и `hi`. Эталон — вычитанные переводы старого прогона `opus-medium-50`, разрезанные на две части; он участвует в каждом сравнении как ещё одна версия. Каждый раунд — отдельное сравнение: эталон и 3–5 прогонов. После каждого раунда решение о следующем принимает человек.

1. Эталон: `split-baseline --lang es` и то же для `hi`. Он пишет прогон `opus-medium-50` обоих пайплайнов.
2. Прогоны раунда. Имя прогона говорит, что в нём менялось, например `sonnet-medium-d2`: Sonnet, effort medium, добавка D2. Effort задаётся параметром `effort` вызова Agent.

   ```bash
   for lang in es hi; do
     uv run --project content content split-batches --part dict --lang $lang --pilot --run sonnet-medium-d1
   done
   ```

   Задание переводчику: `Input`, `Output` — в каталоге прогона `data/gen/pilot-dict/sonnet-medium-d1/es/`, `Variants` — список добавок прогона. Затем `split-validate --part dict --lang es --run sonnet-medium-d1`. Невалидные слова в пилоте не перегенерируются через `split-batches`: нужно удалить `NNN.json` этой пачки и запустить переводчика на ней заново.
3. Сравнение вслепую: `split-compare --part dict --lang es --round 1 --runs opus-medium-50,sonnet-medium-d1,sonnet-medium-d2,sonnet-medium-d3`. На каждую пачку `gen/pilot-dict/compare/1/es/NNN.in.json` запускается `dict-judge`; задание называет язык, раунд, вход и выход. Потом `split-summary --part dict --lang es --round 1` пишет `summary.md` рядом: таблица прогонов (средние по критериям, общее среднее) и по три слабейших и сильнейших слова с комментарием судьи. Критерии словарной части: `meaning`, `similar`, `variant`; предложений: `meaning`, `natural`, `consistency`, `variant`. Судьи не видят, чей прогон какой.
4. Порядок раундов: словарная часть, раунд 1 (эталон, D1, D2, D3); раунд 2 (лучшее сочетание и оно же на effort low). Победитель словарной части даёт `translations` для пилота предложений: все прогоны предложений берут их так: `split-batches --part sentences --lang es --pilot --run sonnet-medium-s1 --dict-run <победитель>`. Предложения, раунд 1 (эталон, S0 — запуск с `--no-dict`, S1, S2, S3, S4); раунд 2 (сочетание того, что помогло, и оно же на effort low).

Варианты промпта лежат рядом с базовым: `prompts/translate-dict/variants/` (D2 `d2-shares.md`, D3 `d3-contrast.md`) и `prompts/translate-sentences/variants/` (S2 `s2-situation.md`, S3 `s3-errors.md`, S4 `s4-selfcheck.md`, S5 `s5-native-first.md`). D1 и S1 — это базовые `translate.md`; S0 — S1 без `translations` во входе. В каждом `variants/NOTES.md` — таблица `variant | rounds | scores | verdict | why`: по ней видно, в каких раундах вариант участвовал, как он оценён и почему не подошёл. Проигравшие варианты остаются в репозитории.

### Что лежит в каталогах

| Путь | Что |
|---|---|
| `prompts/translate-dict/`, `prompts/translate-sentences/` | `translate.md`, `judge.md`, `examples.json` (три образцовые карточки на шесть языков, срез старого `translate-examples.json`), `variants/` |
| `data/gen/translate-<P>/<lang>/` | пачки части `P`: `NNN.in.json`, `NNN.draft.json`, `NNN.json`, `report.json`, `stuck.md` |
| `data/gen/pilot-<P>/<run>/<lang>/` | те же файлы пилотного прогона |
| `data/gen/pilot-<P>/compare/<round>/<lang>/` | пачки сравнения, ответы судьи, `key.json`, `summary.md` |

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

Два новых пайплайна перевода (словарная часть и предложения) лежат в подпакете `split/`; он использует правила и состояние старого перевода и не меняет их:

| Модуль | Ответственность |
|---|---|
| `split/parts.py` | `PARTS`, `FIELDS`, вход переводчика `dict_item` и `sentences_item` (с `translations` и отпечатком `source`), `validate_part`: правила ответа части |
| `split/validate.py` | состояние каждой части: готова, невалидна, устарела; `validate --file` для черновиков частей и `split-validate`; `part_dir`, `legacy_done` |
| `split/batches.py` | `split-batches`: пачки, пилот, `stuck.md`; `SPLIT_BATCH`, `SPLIT_PILOT`, `BASELINE_RUN` |
| `split/baseline.py` | `split-baseline`: эталон из старого прогона `opus-medium-50`, разрезанный на две части |
| `split/pilot.py` | `split-compare`, проверка ответа судьи и `split-summary`; критерии `CRITERIA` каждой части |

Промпты лежат в `prompts/`: `classify.md`, `card.md` и `card-examples.json` с тремя образцовыми карточками (`house`, `find`, `between`); для перевода — каталог `prompts/translate/`: `translate.md`, `translate-examples.json` (переводы тех же трёх карточек на шесть языков), `review.md` и `judge.md`. Для новых пайплайнов — `prompts/translate-dict/` и `prompts/translate-sentences/` (`translate.md`, `judge.md`, `examples.json`, `variants/`).

Правила карточки проверяются в двух местах: в `rules.py` и в `web/src/lib/content/words.test.ts`. Для генерации главный — `rules.py`. При изменении правила нужно поправить оба места и `data/README.md`.

## Тесты

```bash
cd content && uv run pytest
```

- `test_prompt_examples.py` проверяет, что образцовые карточки из промпта проходят валидатор на настоящем списке NGSL.
- `tests/translate/` держит тесты перевода; `test_translate_examples.py` из него проверяет, что образцовые переводы проходят валидатор перевода, а их вход совпадает с английской частью образцовых карточек.
- `tests/split/` держит тесты новых пайплайнов; `test_split_examples.py` из него проверяет, что оба `examples.json` совпадают по входу с образцовыми карточками и равны срезам старого `translate-examples.json`, а их ответы проходят `validate_part`.
- `test_ngsl.py::test_repository_csv_is_fixed` читает настоящий `data/wordlists/NGSL_12_stats.csv`, поэтому ему нужен локальный `data/`.

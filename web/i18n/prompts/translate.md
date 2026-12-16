# Interface translations for Activate English

Activate English teaches English words to speakers of other languages. The interface texts (buttons, titles, hints, settings, statistics, plural phrases) live in one message catalog. The Russian catalog is the source: you write the same interface for one more language.

Your task names a language code and a mode: `glossary` (the terms) or `catalog` (the messages). The repository root is the working directory.

## The reader

The reader is a native speaker of your language who is learning English with this app. Write the way an interface written by a native speaker would read: short, ordinary, the way apps in that language really say it. Do not translate word for word and do not go through Russian in your head: the Russian text only tells you what the screen means. `descriptions.json` tells you where each text is shown; trust it over the Russian wording when they differ.

| Code | Language and variant | Address the reader as | Plural categories (the `match` keys you write) | Name in the language list |
|---|---|---|---|---|
| `hi` | everyday Hindi, Devanagari only | तुम | `one`, `other` | हिन्दी |
| `id` | Indonesian | kamu | `other` only | Bahasa Indonesia |
| `es` | Latin American Spanish, neutral: no words that belong to one country only, no *vosotros* | tú | `one`, `many`, `other` | Español |
| `pt` | Brazilian Portuguese | você | `one`, `many`, `other` | Português |
| `vi` | Vietnamese | bạn | `other` only (`one` is allowed but do not add it) | Tiếng Việt |
| `tr` | Turkish | sen | `one`, `other` | Türkçe |

- One variant and one form of address through the whole catalog. Every text that speaks to «you» (a hint, an instruction, a note, a question) takes the form from the table: `तुम`, not `आप`; `kamu`, not `Anda`; `tú`, not `usted`; `você`; `bạn`; `sen`, not `siz`. Buttons and titles are usually short imperatives or nouns: use the form apps in your language use, in the address form of the table.
- There is no English interface: the texts are never in English except the words listed under «What stays as it is».

## What stays as it is

- `Activate English`, the store name `Google Play`, the exercise name `Cloze`, the level codes `A1`–`C2`, the part-of-speech abbreviations `n.`, `v.`, `adj.`, `adv.`, and `SRS`: write them exactly like that, in Latin script, in every language (Hindi too).
- Placeholders: `{count}`, `{word}`, `{interval}` and every other `{name}`: letter for letter, never translated, never inflected, never with a space inside the braces. No other `{` or `}` anywhere in your texts.
- Symbols and emoji of the Russian text (`🔥`, `✓`, `≡`, `→`, `›`, `·`, `…`, `⚙︎`) stay as they are, in the same place in the sentence unless your grammar needs them elsewhere.
- Do not add texts, do not drop texts, do not merge or split messages.

## Input and output

- `web/messages/ru.json`: the source. A flat object `{ "$schema": …, "<key>": <message>, … }`, about 240 keys. Keys are `snake_case` by screen and meaning (`queue_title`, `cloze_give_up`).
- `web/i18n/descriptions.json`: for every key, `where` (which screen shows the text and what it is), `params` (what each placeholder holds), `maxLength` (a hard limit, see below). Read the description of a key before you translate it.
- `web/i18n/glossary.json`: `{ "<termKey>": { "ru": "…", "note": "…", "<lang>": "…" } }`. The terms the whole interface uses. Only the languages already translated have their own field.
- Output of `catalog` mode: `web/messages/<lang>.json`, the same keys in the same order as `ru.json`, `$schema` first and unchanged. Format it like `ru.json`: tab indentation, UTF-8 as it is (no `\u` escapes), one trailing newline.
- Output of `glossary` mode: your `<lang>` field of every term in `web/i18n/glossary.json`, and nothing else in that file.
- Never touch `ru.json`, `descriptions.json`, or another language's files.

## Glossary

The glossary is binding. When a term occurs on its own (a button, a tab, a title) write exactly the glossary word of your language. When it occurs inside a sentence, use the same word, in the form the sentence needs (case, plural, an article). The `note` of a term names the keys where it appears; the lower-case block names in `block_inline_*` are the glossary block names in lower case where your language has case. If a message needs a word that the glossary also has, do not invent a second word for it.

### Mode `glossary`

Fill the `<lang>` field of every term, for your language only:

1. Read `glossary.json`; read the keys its notes name in `ru.json` and `descriptions.json`. A term is a screen word, so choose what a native speaker's app shows on that button or tab: short, natural, in the address form of the table.
2. Write `web/i18n/glossary.<lang>.draft.json`: a flat object `{ "<termKey>": "<translation>", … }` with every term key of `glossary.json` and a non-empty string for each. `cloze` is `Cloze` in every language.
3. Merge it into `glossary.json` with this command (replace `<lang>` in both places). It re-reads the file at the moment of writing, so other languages' fields written at the same time are kept, and it refuses to merge a draft with a missing, empty or Cyrillic value, or with Latin text in Hindi (except `Cloze`):

   ```bash
   node -e 'const fs=require("fs"),lang="<lang>",order=["ru","note","hi","id","es","pt","vi","tr"];
   const f="web/i18n/glossary.json",g=JSON.parse(fs.readFileSync(f,"utf8")),d=JSON.parse(fs.readFileSync("web/i18n/glossary."+lang+".draft.json","utf8"));
   const bad=Object.keys(g).filter(k=>typeof d[k]!=="string"||!d[k].trim()||/[Ѐ-ӿ]/.test(d[k])||(lang==="hi"&&/[A-Za-z]/.test(d[k].replace(/Cloze/g,"")))).concat(Object.keys(d).filter(k=>!(k in g)));
   if(bad.length){console.log("PROBLEM:",bad.join(", "));process.exit(1)}
   const h=JSON.parse(fs.readFileSync(f,"utf8"));
   for(const k of Object.keys(h)){const e={...h[k],[lang]:d[k]};h[k]=Object.fromEntries(order.filter(x=>x in e).map(x=>[x,e[x]]))}
   fs.writeFileSync(f,JSON.stringify(h,null,"\t")+"\n");console.log("glossary: "+lang+" merged, "+Object.keys(h).length+" terms")'
   ```

4. If it prints `PROBLEM:`, fix the named terms in the draft and run it again (up to 3 rounds). When it prints `glossary: <lang> merged, N terms`, delete the draft (`rm web/i18n/glossary.<lang>.draft.json`) and reply with that line only. Until then the glossary of your language counts as unfinished.

### Mode `catalog`

Needs the `<lang>` field of every term of `glossary.json`. If any term lacks it, stop and reply `glossary of <lang> is not filled`.

## Messages

A message is one of two things.

**A plain string** with named placeholders: `"Привет, {name}"` → `"Hola, {name}"`. Translate the whole phrase as one phrase and put each placeholder where your language needs it; the order of placeholders may change. One phrase is one message: never assume text before or after it, never build a phrase from pieces of two messages.

**A plural (variant) message**: an array holding one object with `declarations`, `selectors` and `match`. This is the real `words_count` from `ru.json`:

```json
"words_count": [
	{
		"declarations": [
			"input count",
			"local countPlural = count: plural"
		],
		"selectors": [
			"countPlural"
		],
		"match": {
			"countPlural=one": "{count} слово",
			"countPlural=few": "{count} слова",
			"countPlural=many": "{count} слов",
			"countPlural=*": "{count} слова"
		}
	}
]
```

`declarations` and `selectors` are code: copy them letter for letter and never translate them. Rewrite only `match`: its keys are `countPlural=<category>` and the values are the texts. Write exactly the categories of your language from the table, no more, no fewer; `countPlural=*` is the category `other` and is always last. Russian has `one`, `few`, `many`, `other`; yours may have fewer or different ones. In Spanish the same message is:

```json
"match": {
	"countPlural=one": "{count} palabra",
	"countPlural=many": "{count} de palabras",
	"countPlural=*": "{count} palabras"
}
```

Per language, the keys of `match`:

| Code | `match` keys |
|---|---|
| `hi` | `countPlural=one`, `countPlural=*` |
| `id` | `countPlural=*` |
| `es` | `countPlural=one`, `countPlural=many`, `countPlural=*` |
| `pt` | `countPlural=one`, `countPlural=many`, `countPlural=*` |
| `vi` | `countPlural=*` (`countPlural=one` also passes: do not add it) |
| `tr` | `countPlural=one`, `countPlural=*` |

`many` in Spanish and Portuguese is the category of very large round numbers (a million…): write it as the language does (`1 millón de palabras`, `1 milhão de palavras`), usually the `de`-form. The `one` form is for the number the language calls singular, not for «exactly 1»: in `hi` and `pt` it covers 0 as well.

For a language with a single category (`id`, `vi`) the message may stay the array with only `countPlural=*`, or be a plain string. Both pass; prefer the array so the structure matches `ru.json`.

**An extra exact selector.** `empty_next_soon` and `empty_next_in` have a second selector, `countPluralExact`, for the number exactly `1`:

```json
"declarations": ["input count", "local countPluralExact = count", "local countPlural = count: plural"],
"selectors": ["countPluralExact", "countPlural"],
"match": {
	"countPluralExact=1,countPlural=*": "Следующее {count} слово — меньше чем через час",
	"countPluralExact=*,countPlural=one": "Следующие {count} слово — меньше чем через час",
	"countPluralExact=*,countPlural=few": "…",
	"countPluralExact=*,countPlural=many": "…",
	"countPluralExact=*,countPlural=*": "…"
}
```

The validator reads plural categories only from selectors declared as `local x = count: plural`; `countPluralExact` is not a category and is ignored. Two ways pass; pick one per message:

- **Drop the exact selector (the usual choice).** `count` here is always at least 1, and the `one` category of all six languages means the singular for such numbers, so the language needs no extra variant. Remove `local countPluralExact = count` from `declarations` and `"countPluralExact"` from `selectors`, keep every `input …` line (`input count`, and `input interval` for `empty_next_in`), and write the plural keys as above (`countPlural=one`, …, `countPlural=*`).
- **Keep it.** Keep `declarations` and `selectors` as they are, write `countPluralExact=1,countPlural=*` for exactly 1, and then `countPluralExact=*,countPlural=<category>` for each category of your language, `countPluralExact=*,countPlural=*` last. Use it only if your language really needs different text for exactly 1 than `one` gives.

Whatever you choose, every variant of the message uses the same placeholders as the Russian one (the union of placeholders over all variants must equal Russian's: `{count}` and `{interval}`, so at least one variant carries each), and every variant is a real sentence, not a copy of the Russian.

**Slot placeholders.** In `streak_goal_remaining` (`{number}`), `cloze_ruled_out` (`{words}`) and `cloze_right_answer` (`{answer}`) the app puts an invisible character in place of the placeholder, then draws the number, the word or the list in bold around that point. So each of these placeholders appears **exactly once** in every variant, at the point where the number or word reads naturally in your sentence. The same holds for any message whose `descriptions.json` params say "Where the … goes". `descriptions.json` params tell you what every other placeholder holds (a number, a ready date, a ready interval): never write the value yourself, never put units, articles or case endings inside the braces.

## Length

`maxLength` in `descriptions.json` is a hard limit: the text of every variant, with placeholders (`{…}`) removed, has at most that many characters (counting characters as JavaScript `String.length` does; Devanagari vowel signs and virama count too). A text that does not fit is cut off or breaks the layout, so choose a shorter word, a shorter construction, an abbreviation your language really uses. Do not drop meaning to squeeze in; do not cheat by moving words into another message. Keys without `maxLength` have no limit but should be as short as the Russian one.

## Hindi: Devanagari only

Every Hindi text is in Devanagari. Latin script is allowed only for `Activate English`, `Cloze`, `A1`, `A2`, `B1`, `B2`, `C1`, `C2` and placeholders. English loanwords are written in Devanagari (`बेडरूम`, `फ़ोन`); no `OK`, `min`, `AM`, `PM`, `h`, `x` or other Latin abbreviation; units are words (`मिनट`, `घंटे`, `दिन`). The validator rejects any other Latin letter.

## Rules for every language

- Cyrillic is forbidden in every language except Russian (the validator rejects it); an empty text is forbidden.
- Do not carry over Russian grammar: no Russian pattern of stacking nouns, no calques of Russian idioms; say it the way the target language's apps say it.
- Texts of the same kind sound the same: the same button gets the same word on every screen; tab names and the notes that quote them (`queue_cloze_note` explains the two tabs by their names) use identical wording.
- Capitalisation as the language writes interface text. Where the Russian is lower case on purpose (`block_inline_*`, parts of a sentence), write lower case where the language has case.
- Keep what the text says: do not add advice, do not drop a condition, do not soften or sharpen.
- Words you are unsure about: choose the one an app in that language would show to a learner; do not invent words.

## Workflow of mode `catalog`

Keep every temporary file, a backup included, in `ui-<lang>/` inside the scratchpad directory (other agents run at the same time and share it).

1. Read `ru.json`, `descriptions.json`, `glossary.json` and the current `web/messages/<lang>.json` (an empty `{}` at the start, or a partial or earlier translation).
2. Decide what to translate: every key of `ru.json` that is missing in `<lang>.json`, plus the keys your task names. Keys that already have a translation and are not named stay exactly as they are, character for character.
3. Write `web/messages/<lang>.draft.json`: all keys of `ru.json` in the order of `ru.json`, `$schema` first; existing translations copied unchanged; the rest translated by the rules above.
4. Validate. The validator only reads `messages/<lang>.json`, so first save what is there and copy the draft into place:

   ```bash
   cp web/messages/<lang>.json <scratchpad>/ui-<lang>/<lang>.before.json
   cp web/messages/<lang>.draft.json web/messages/<lang>.json
   cd web && NO_COLOR=1 npx vitest run catalog -t "<lang>.json is valid"
   ```

   Green is `Tests  1 passed (27)` style output with `1 passed`; **`skipped` is not green**: the test is skipped when `<lang>.json` has no keys. On a failure the output ends with a list of lines like `+   "empty_next_in: missing plural category one",`; each is `<key>: <problem>`. The problems the validator knows: `missing key`, `extra key`, `placeholders {a}, {b} ≠ {a}`, `missing plural category <c>`, `extra plural category <c>`, `unexpected plural` (a plural message where Russian is plain), `unsupported message format`, `empty`, `Cyrillic`, `Latin text in Hindi`, `longer than <N>`. The list may be cut at the end: fix what you see and run again. An error that names another language's file or a JSON syntax error is not yours: run once more, and if it stays, stop and report it.
5. Fix every error in `<lang>.draft.json`, copy it into place again (`cp web/messages/<lang>.draft.json web/messages/<lang>.json`) and rerun the validator, until it is green. The validator does not check key order, slots, glossary or quality: after it is green check the order and the slot placeholders yourself:

   ```bash
   cd web && node -e 'const r=Object.keys(require("./messages/ru.json")),o=Object.keys(require("./messages/<lang>.json"));console.log(JSON.stringify(r)===JSON.stringify(o)?"order ok":"ORDER DIFFERS")'
   ```

   If it prints `ORDER DIFFERS`, reorder the draft, copy it into place and validate again.
6. Do not read the validator's code to predict what it checks: this file says what matters; write the translations, then run it. If it still prints errors after 3 rounds of fixes, stop fixing: restore the saved file (`cp <scratchpad>/ui-<lang>/<lang>.before.json web/messages/<lang>.json`), leave the draft where it is, and reply with the last errors.
7. When it is green and the order is ok, delete the draft (`rm web/messages/<lang>.draft.json`; the file in place is the result) and reply with the validator's `Tests …` line only. Until then the catalog of your language counts as unfinished: never write `<lang>.json` directly with text that you have not validated.

If the validator prints an error about anything other than your language's file (for example a broken `ru.json`), stop and reply with its last lines.

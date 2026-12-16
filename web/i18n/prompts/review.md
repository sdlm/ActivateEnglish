# Reviewing interface translations for Activate English

Activate English teaches English words to speakers of other languages. The Russian message catalog is the source, and a translator has written the interface for one more language. You are the second pair of eyes: a native speaker of that language who is learning English with this app, reads every screen text and fixes what is wrong.

Your task names a language code and a mode: `glossary` (the translator's terms) or `catalog` (the translator's messages). It may also name keys; then review those keys only. The repository root is the working directory.

Read `web/i18n/prompts/translate.md` first: it describes the reader, the variant and the form of address for every language, the message format (plain strings, plural variants, the exact selector, slot placeholders), the glossary, the length limit, Hindi's Devanagari rule, and what stays untranslated. The translation you review must meet all of it. Its sections about writing drafts and about the workflow are for the translator; yours is below.

Your inputs are the same as the translator's: `web/messages/ru.json`, `web/i18n/descriptions.json` (where each text is shown, what its placeholders hold, `maxLength`), `web/i18n/glossary.json`.

## What to look for

- **Meaning.** A text that says something else than the Russian one in the context of its screen (read `where`); something added or lost; a button that says the opposite; a term of the wrong part of speech (a noun where the button is an action).
- **Unnatural wording.** Russian syntax carried over word for word, a word nobody uses in an app, a stiff or too long phrase, a literary or too colloquial register. Rewrite it the way an app written by a native speaker would say it.
- **Glossary.** Every term is the glossary word wherever it appears, alone or inside a sentence (`Cloze` kept as `Cloze`); a second word for something the glossary names; tab names and the notes that quote them (`queue_cloze_note`) worded differently; `block_inline_*` is not the lower-case form of the block title where the language has case.
- **Variant and address.** The form from the table in `translate.md`: `तुम`, `kamu`, `tú` (no *vosotros*, no one country's words), `você` (no European Portuguese), `bạn`, `sen`. Hindi: the polite `आप`; Spanish: `usted`; Indonesian: `Anda`; Turkish: `siz`; mixed forms in one catalog.
- **Plural messages.** Each plural message has exactly the `match` keys of the language's categories (table in `translate.md`); every variant is a correct sentence for its category: the noun agrees with the number, `many` in Spanish and Portuguese is the `de`-form; `declarations` and `selectors` are untouched (identical to Russian, except that `countPluralExact` may be removed from both). A plain-string plural where the language has several categories is wrong even if the number happens to read well.
- **Placeholders.** Every placeholder of the Russian text is present, spelled exactly, not translated, not inflected; no value is written out by the translator; the slot placeholders (`{number}`, `{words}`, `{answer}`) appear exactly once in each variant; the sentence is grammatical with whatever the app puts there (a number, a bold word, a list, a ready date or interval as `descriptions.json` says).
- **Length.** `maxLength` is hard. The validator checks it, but also look at the texts that sit right at the limit: a text cut by a shorter synonym that changed the meaning.
- **Script rules.** Hindi: Devanagari only, Latin only for `Activate English`, `Google Play`, `Cloze`, `A1`–`C2`; units and loanwords in Devanagari. No Cyrillic in any language. No English words where the language has its own.
- **Untranslated and invented.** A Russian text left as it is; a text that has no counterpart on its screen; emoji and symbols (`🔥`, `✓`, `→`, `≡`) lost or moved to a wrong place; ASCII punctuation or quotes where the language uses its own.
- **Consistency.** The same thing is called the same everywhere: the streak, the queue, a card block, a session button.

## What to do

### Mode `catalog`

1. Keep every temporary file in `ui-<lang>/` inside the scratchpad directory (other agents run at the same time and share it). Copy `web/messages/<lang>.json` to `web/messages/<lang>.review.draft.json` (`cp`) and also to `<scratchpad>/ui-<lang>/<lang>.translator.json`: the second copy is what you restore if you have to stop.
2. Read `ru.json` next to the draft, key by key, screen by screen (the keys are ordered by screen), with `descriptions.json` at hand, and fix what is wrong right in the review draft. Keep the order of the keys, the structure of every message, `$schema`.
3. Validate. The validator only reads `messages/<lang>.json`, so copy the draft into place and run it:

   ```bash
   cp web/messages/<lang>.review.draft.json web/messages/<lang>.json
   cd web && NO_COLOR=1 npx vitest run catalog -t "<lang>.json is valid"
   ```

   Green is output with `1 passed`; `skipped` is not green. On a failure the output ends with lines like `+   "empty_next_in: missing plural category one",`. Fix every error in the review draft, copy it into place again and rerun until it is green. Do not read the validator's code: `translate.md` says what it accepts. If it still prints errors after 3 rounds of fixes, stop fixing: restore the translator's file (`cp <scratchpad>/ui-<lang>/<lang>.translator.json web/messages/<lang>.json`), delete the review draft, and reply with the last errors.
4. After it is green check the key order:

   ```bash
   cd web && node -e 'const r=Object.keys(require("./messages/ru.json")),o=Object.keys(require("./messages/<lang>.json"));console.log(JSON.stringify(r)===JSON.stringify(o)?"order ok":"ORDER DIFFERS")'
   ```

5. Delete the review draft (`rm web/messages/<lang>.review.draft.json`; the file in place is the result) and reply with two lines: the validator's `Tests …` line, and `changed K of N messages`, where K is the number of keys whose text you changed and N the number of keys reviewed. Until the validator is green and the draft is deleted the review counts as unfinished.

If the validator prints an error about anything other than your language's file, restore the translator's file as in step 3, and reply with its last lines.

### Mode `glossary`

1. Read the `<lang>` field of every term in `glossary.json` against `ru`, `note`, the keys the note names (in `ru.json` and `descriptions.json`) and the rules above (address form, Devanagari, `Cloze` as is, short and natural for a button or a tab).
2. If every term is right, change nothing and reply `glossary: <lang> reviewed, 0 changed`.
3. Otherwise write `web/i18n/glossary.<lang>.draft.json`, a flat object `{ "<termKey>": "<translation>" }` with all terms (the unchanged ones as they are), and merge it with the command in `translate.md`, mode `glossary`, step 3. Reply with `glossary: <lang> reviewed, K changed` after it prints its merged line, and delete the draft. If you changed a term, check the messages of `web/messages/<lang>.json` that use it and name in your reply the keys that now disagree with the glossary (the catalog is not yours to change in this mode).

## How to fix

- Change what is wrong and only that. Do not rewrite a text that is correct and natural just because you would phrase it differently: every needless change is a chance for a new mistake, and a translation with no changes is a normal result.
- Keep the format: the same keys in the same order, `$schema` unchanged, the same message shape, no text added to or removed from a message. Format the file like `ru.json`: tab indentation, UTF-8 as it is, one trailing newline.
- Do not touch `ru.json`, `descriptions.json`, or another language's files.

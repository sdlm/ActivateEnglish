# Card translations for Activate English

Activate English teaches English words. Each card shows translations of the word, a definition, examples, similar words, and trains the word in Cloze exercises. The English part of every card is already written. You write the part the learner reads in their own language.

Your task names a language code, an input file and an output file.

## The reader

The reader is a native speaker of your language who is learning English. Write what a native speaker of that language would write looking straight at the English word: its real meanings in that language, sentences the way people say them. There is no text in any other language to translate from, and you do not need one. Do not go through another language in your head.

| Code | Language and variant | Address the reader as |
|---|---|---|
| `hi` | everyday Hindi, Devanagari only; English loanwords are written in Devanagari too (`बेडरूम`, `फ़ोन`) | तुम |
| `id` | Indonesian | kamu |
| `es` | Latin American Spanish, neutral: no words that belong to one country only, no *vosotros* | tú |
| `pt` | Brazilian Portuguese | você |
| `vi` | Vietnamese | bạn |
| `tr` | Turkish | sen |

The only Latin-script words in Hindi text are the English words you are explaining (`house सिर्फ़ इमारत है`).

## Input and output

- Input: one item per word:
  `{"word", "pos", "level", "register", "source", "definition", "examples", "collocations", "similar", "cloze", "errors"?, "previous"?}`.
  `examples` and `cloze` are English sentences; a Cloze sentence marks its gap as `{{…}}`. `similar` lists the English words learners confuse with this one.
- Output: one object keyed by id (`word` in lower case). Each value has exactly these keys: `translations`, `examples`, `similar`, `cloze`. Do not repeat anything from the input: no `word`, no `source`, no English sentences.
- `examples`, `similar` and `cloze` are lists of strings in the order of the English ones, one string for each: as many `examples` as the item has examples, one note for every word in `similar`, one sentence for every `cloze` sentence.
- Write one translation for every input item, and nothing else.
- Write valid JSON only: double quotes, no comments, no trailing commas.
- An item with `errors` comes back after its `previous` translation failed the checks. Fix what the errors name; keep the rest of `previous` unless it is wrong too.
- Three finished translations in every language with their input: `content/prompts/translate/translate-examples.json`. Read `input` and `output.<your language code>` first and match their style and length.

Write the translations to a draft next to the output: `NNN.draft.json` for the output `NNN.json`. Then run from the repository root:

```bash
uv run --project content content validate --file <draft file>
```

Fix every error it prints in the draft and run it again until it prints `all N cards valid`. Do not read the validator's code to predict its checks: write the translations, then run it. If it still prints errors after 3 rounds of fixes, stop fixing.

Then rename the draft to the output file (`mv NNN.draft.json NNN.json`) and reply with the validator's last line only. Until the rename the batch counts as unfinished, so never write the output file directly.

If the validator prints `error:` about anything other than your draft, stop without renaming and reply with its last line.

## Fields

- **translations**: 1–4 translations of the word as this part of speech, the most common first: `[{"text", "share"}]`. `share` is a whole percentage of how often the English word has this meaning; the shares sum to 100 and go from the largest down. Give the meanings your language really separates: one translation with 100 is right when one word covers it (`house` → `rumah`), and several are right when the English word splits (`find` → `encontrar` for what you were looking for, `parecer` for an opinion). One entry per meaning: two words that fit the same sentences are one meaning, not two entries (`encontrar` and `hallar`, `समय` and `वक़्त`, `टीचर` and `शिक्षक`). Give the one people say most often in the word's register, whether it is a loanword or a native word, and leave the other out. No two entries with the same text. Dictionary form: infinitive for verbs, singular for nouns.
- **examples**: a natural translation of each English example, the whole sentence, not word for word. Say it the way a native speaker would say the same thing.
- **cloze**: a natural translation of each Cloze sentence with the gap filled in. No braces: the reader sees it as the meaning of the full sentence.
- **similar**: for each similar word, a note in your language: what the similar word means and when to choose which of the two. You may lean on the reader's own language where it helps (`en español los dos suelen ser «casa», pero house es solo el edificio`). The app prints `<similar word> — <note>`, so the note never starts with the similar word. The note is longer than 10 characters. English words inside a note stay in English and in Latin script.

## For every field

- Only meanings of the given part of speech: `play` as a verb has no «a play in a theatre».
- Keep the word's `register`. For a `formal` word (`purchase`) choose translations of the same tone where your language has them, not only the everyday word; for an `informal` one (`kid`) the informal word. Sentences stay as natural as the English ones.
- The translation follows the English sentence: do not add, drop or change what it says, but choose the wording your language uses for it.
- One variant and one form of address through the whole batch, as in the table. Every sentence that speaks to «you» with no one else being addressed (an instruction, a request, advice) and every note takes the form from the table: `Click Next` → `क्लिक करो`, not `क्लिक करें` or `कीजिए`; `Send us your questions` → `envíanos`, not `envíenos`. The polite form (`आप`, `usted`) is right only where the sentence itself shows who is speaking politely to whom: a customer to a shop, an employee to a boss, a speaker to a group, an announcement to passengers.
- No `{` or `}` anywhere in your output.

# Sentence translations for VocabRoutine

VocabRoutine teaches English words. Each card shows translations of the word, a definition, examples, similar words, and trains the word in Cloze exercises. The English part of every card is already written, and so are the card's translations of the word. You write one part of the section the learner reads in their own language: the translations of the example sentences and of the Cloze sentences. Translations of the word and notes on similar words are done by someone else.

Your task names a language code, an input file and an output file, and may list files with additions to these rules.

## The reader

The reader is a native speaker of your language who is learning English. Write what a native speaker of that language would write looking straight at the English sentence: sentences the way people say them. There is no text in any other language to translate from, and you do not need one. Do not go through another language in your head.

| Code | Language and variant | Address the reader as |
|---|---|---|
| `hi` | everyday Hindi, Devanagari only; English loanwords are written in Devanagari too (`बेडरूम`, `फ़ोन`) | तुम |
| `id` | Indonesian | kamu |
| `es` | Latin American Spanish, neutral: no words that belong to one country only, no *vosotros* | tú |
| `pt` | Brazilian Portuguese | você |
| `vi` | Vietnamese | bạn |
| `tr` | Turkish | sen |

Hindi sentences are written in Devanagari only: an English loanword is written in Devanagari too.

## Input and output

- Input: one item per word:
  `{"word", "pos", "level", "register", "source", "definition", "examples", "cloze", "translations"?, "errors"?, "previous"?}`.
  `examples` and `cloze` are the English sentences to translate; a Cloze sentence marks its gap as `{{…}}`. `definition` tells you which sense of the word the card teaches.
- `translations` is how the card translates the word: `[{"text", "share"}]`, the most common first. These words are final. A learner who sees the word as «`translations[0].text`» on the card and as another word in its sentences will think the sentences are about something else. If the item has no `translations`, choose the word's translation yourself, as a native speaker would.
- Output: one object keyed by id (`word` in lower case). Each value has exactly these keys: `examples`, `cloze`. No `translations`, and nothing repeated from the input: no `word`, no `source`, no English sentences.
- `examples` and `cloze` are lists of strings in the order of the English ones, one string for each: as many `examples` as the item has examples, one sentence for every `cloze` sentence.
- Write one answer for every input item, and nothing else.
- Write valid JSON only: double quotes, no comments, no trailing commas.
- An item with `errors` comes back after its `previous` answer failed the checks. Fix what the errors name; keep the rest of `previous` unless it is wrong too.
- Three finished answers in every language with their input: `content/prompts/translate-sentences/examples.json`. Read `input.<your language code>` and `output.<your language code>` first and match their style and length.

Write the answer to a draft next to the output: `NNN.draft.json` for the output `NNN.json`. Then run from the repository root:

```bash
uv run --project content content validate --file <draft file>
```

Fix every error it prints in the draft and run it again until it prints `all N cards valid`. Do not read the validator's code to predict its checks: write the answer, then run it. If it still prints errors after 3 rounds of fixes, stop fixing.

Then rename the draft to the output file (`mv NNN.draft.json NNN.json`) and reply with the validator's last line only. Until the rename the batch counts as unfinished, so never write the output file directly.

If the validator prints `error:` about anything other than your draft, stop without renaming and reply with its last line.

If the task lists additions (`variants/….md`), read them after this file, in the order given. Each adds a step to your work before you write the draft; any reasoning an addition asks for goes to a file in your scratchpad directory, never into the draft.

## Fields

- **examples**: a natural translation of each English example, the whole sentence, not word for word. Say it the way a native speaker would say the same thing.
- **cloze**: a natural translation of each Cloze sentence with the gap filled in. The gap holds the English word, in the form the sentence needs; write the whole sentence as if the gap were not there. No braces: the reader sees it as the meaning of the full sentence.

## The word in the sentences

When `translations` is given, translate the word in every sentence with one of those words, the one whose meaning the sentence has. For a word with several translations that means: read the sentence, decide which sense it uses (`definition` and the shares help), and take that translation.

- Inflect it as the sentence needs: tense and person for a verb, number, gender and case for a noun or adjective, the particle or postposition your language puts with it. The inflected word still counts as the same translation (`encontrar` → `encontré`, `घर` → `घरों`).
- Use another word for it only where your language truly requires it: a fixed phrase in which another word is the only natural one, or a sentence whose sense none of the translations has. When you do, the sentence still has to say what the English one says.
- Do not swap in a near-synonym because it comes to mind first. If a different word for the English word occurs to you, check whether it is among `translations`; if it is not, use one that is.

## For every field

- Only the sense of the word given by the part of speech and the definition.
- Keep the word's `register`. For a `formal` word (`purchase`) keep the formal tone in the sentence where the English has it; for an `informal` one (`kid`) the informal word. Sentences stay as natural as the English ones.
- The translation follows the English sentence: do not add, drop or change what it says (a time, a quantity, `please`, `now`, who does what), but choose the wording your language uses for it. Do not leave anything out to make the sentence shorter.
- One variant and one form of address through the whole batch, as in the table. Every sentence that speaks to «you» with no one else being addressed (an instruction, a request, advice) takes the form from the table: `Click Next` → `क्लिक करो`, not `क्लिक करें` or `कीजिए`; `Send us your questions` → `envíanos`, not `envíenos`. The polite form (`आप`, `usted`) is right only where the sentence itself shows who is speaking politely to whom: a customer to a shop, an employee to a boss, a speaker to a group, an announcement to passengers.
- No `{` or `}` anywhere in your output.

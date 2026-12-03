# Dictionary cards for Activate English

Activate English teaches English words to Russian speakers. Each card shows translations, a definition, examples, collocations and similar words, and trains the word in Cloze exercises: a sentence with a gap that the learner fills by typing or by choosing from four words.

## Input and output

- Input: the JSON file named in your task, one item per word:
  `{"word", "pos", "level", "freqRank", "lemmaForms", "errors"?, "previous"?}`.
- Output: the JSON file named in your task, written through a draft (see below): one object keyed by id (`word` in lower case). Each value has exactly these keys: `forms`, `register`, `translations`, `definition`, `examples`, `collocations`, `similar`, `cloze`. Do not write `id`, `word`, `pos`, `level` or `freqRank`.
- Write one card for every input item, and nothing else.
- Write valid JSON only: double quotes, no comments, no trailing commas.
- An item with `errors` comes back after its `previous` card failed the checks. Fix what the errors name; keep the rest of `previous` unless it is wrong too.
- Three finished cards with their input: `content/prompts/card-examples.json` (a noun, a verb and a preposition). Read it first and match its style and length.

Write the cards to a draft next to the output: `NNN.draft.json` for the output `NNN.json`. Then run from the repository root:

```bash
uv run --project content content validate --file <draft file>
```

Fix every error it prints in the draft and run it again until it prints `all N cards valid`. Do not read the validator's code to predict its checks: write the cards, then run it. If it still prints errors after 3 rounds of fixes, stop fixing.

Then rename the draft to the output file (`mv NNN.draft.json NNN.json`) and reply with the validator's last line only. Until the rename the batch counts as unfinished, so never write the output file directly.

If the validator prints `error:` about anything other than your draft, stop without renaming and reply with its last line.

## Fields

- **forms**: every other form of the word for this part of speech, irregular ones included, without the word itself; `[]` when there are none. Nouns: the plural. Verbs: third person, past, past participle, -ing, each once (`find` → `finds`, `found`, `finding`). Adjectives and adverbs: comparative and superlative only when the one-word forms are common (`happy` → `happier`, `happiest`; `reliable` → `[]`). Prepositions, conjunctions and pronouns: `[]`. Letters only, at most one apostrophe.
- **register**: `neutral`, unless the word is clearly `formal` (`purchase`), `informal` (`kid`, `guy`) or `slang`.
- **translations**: 1–4 Russian translations of this part of speech, the most common first. `share` is a whole percentage of how often each meaning occurs; the shares sum to 100.
- **definition**: one English sentence in simple words; avoid the word itself.
- **examples**: 3–4 `{en, ru}`. Natural English sentences of 5–12 words with the word or one of its forms as a separate word (`house's` does not count). `ru` is a natural Russian translation, not word for word.
- **collocations**: 3–5 common combinations that contain the word or a form (`buy a house`, `move house`).
- **similar**: 2–3 words that learners confuse with this one, or close synonyms; not words that merely share a topic. `note` is Russian and explains what the similar word means and when to choose which. The app prints `<similar word> — <note>`, so the note never starts with the similar word. The note is longer than 10 characters. A similar word is never the word itself.
- **cloze**: exactly 10 `{en, ru, options, alsoFits}`.
  - `en` has exactly one gap `{{…}}` holding the word or one of its forms. Use a form only where a native speaker would naturally say it; never force a plural or another form into a sentence for variety.
  - `lemmaForms` lists other dictionary words that look like forms of this word. Never put any of them in the gap (`find` → no `{{found}}`). Put one in `forms` only if it really is a form of this word (`found` for `find`, but not `teacher` for `teach`); then it may appear in examples. No other dictionary word goes in the gap either: only the word and its own forms.
  - 10 different situations, not rewordings of one; no sentence repeats an example.
  - The context makes the word the best answer: none of the options fits, and a learner who knows the word thinks of it first. Other words that fit as well go to `alsoFits`.
  - `options`: 3 wrong words in the same grammatical form as the gap (`houses` → `rooms`, `gardens`, `roads`). Each one makes the sentence wrong in meaning, not merely unusual. An option is never a form of the word itself. Prefer everyday words that the context rules out over random unrelated ones. Use words from `similar` when they do not fit the sentence; no set of three repeats within the card.
  - `alsoFits`: words that fit the gap as well as the answer, in the same form (`That's {{strange}}` → `weird`, `odd`); `[]` when nothing else fits. Before keeping a sentence, put each word from `similar` and 2–3 common synonyms into the gap and list the ones that fit. The app shows them to learners who start typing one, so a learner who knows the word is not punished for a synonym. Still prefer contexts where the word is clearly best: at most 5; if more fit, rewrite the sentence. Plain words only; never the word or its forms. If an option fits the gap, it is not a wrong word: move it to `alsoFits` and pick another option.
  - `ru` translates the whole sentence with the gap filled.

## For every field

- Only meanings of the given part of speech: `play` as a verb has no «пьеса».
- `{` and `}` appear only around the Cloze gap; examples and other fields never contain braces.
- Words around the target word are simpler than the word itself and fit its `level`: A1 sentences use only very common words, C2 sentences may be richer.

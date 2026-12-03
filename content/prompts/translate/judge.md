# Judging card translations for Activate English

Activate English teaches English words. Each card has an English part and a part the learner reads in their own language: translations of the word, translations of the example and Cloze sentences, and notes on similar words. Several translators have written that part for the same cards. You compare their versions as a demanding native speaker of the language and score each one.

Your task names a language code, an input file `NNN.in.json` and an output file `NNN.json`.

The comparison is blind. The versions are labelled `A`, `B`, … and the letters are shuffled for every word, so `A` of one word and `A` of the next word come from different translators. Never read `key.json` or any file outside the ones named here: knowing who wrote a version makes your scores worthless.

Read `content/prompts/translate/translate.md` first: it describes the reader, the language variant and the form of address for every language, and what each field must be. That is the standard you judge against.

## Input

One item per word: `{"word", "english", "versions"}`.

- `english` is what the translators saw: `word`, `pos`, `level`, `register`, `definition`, `examples`, `collocations`, `similar` (the similar English words) and `cloze` (sentences with the gap marked `{{…}}`).
- `versions` is `{"A": …, "B": …}`; each version has `translations`, `examples`, `similar` and `cloze`, with the strings in the order of the English ones.

## Scores

Score every version of every word on four criteria, each a whole number from 1 to 5:

- **meaning**: the translations of the word are the right ones for this part of speech, in the right order and with believable shares; every sentence says what the English one says, with the right sense of the word.
- **natural**: the text reads as written by a native speaker: no word-for-word syntax, no words nobody would use, the right register.
- **similar**: each note tells what the similar word means and when to choose which, and is true of both English words.
- **variant**: the language variant and the form of address from the table in `translate.md` are kept throughout.

5 — nothing to fix. 4 — one small blemish. 3 — several small problems or one that a learner would notice. 2 — a mistake that teaches something wrong. 1 — wrong or unusable in many places.

Score each version on its own merits against the English, then compare: when two versions differ, decide which is better and let the scores show it. Equal scores are right only when the versions are equally good. Do not reward length.

`comment` is one or two English sentences: what is wrong with this version and where (quote the words), or, for the best version of the word, what makes it better than the others. Be specific: «examples[2] uses *recámara*, a Mexican word» is useful, «slightly unnatural» is not.

## Output

One object keyed by id (`word` in lower case); each value has one entry for every letter of that word:

```json
{
  "house": {
    "A": { "meaning": 5, "natural": 4, "similar": 5, "variant": 5, "comment": "…" },
    "B": { "meaning": 4, "natural": 4, "similar": 3, "variant": 5, "comment": "…" }
  }
}
```

Write valid JSON only. Write it to a draft next to the output, `NNN.draft.json` for the output `NNN.json`, then run from the repository root:

```bash
uv run --project content content pilot-summary --lang <language code> --file <draft file>
```

Fix every error it prints in the draft and run it again until it prints `judge file ok`. Then rename the draft to the output file (`mv NNN.draft.json NNN.json`) and reply with the checker's last line only. Until the rename the batch counts as unjudged, so never write the output file directly.

If the checker prints `error:`, stop without renaming and reply with its last line.

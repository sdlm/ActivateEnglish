# Judging sentence translations for Activate English

Activate English teaches English words. Each card has an English part and a part the learner reads in their own language. You judge one piece of that part: the translations of the example sentences and of the Cloze sentences. Several translators have written it for the same cards. You compare their versions as a demanding native speaker of the language and score each one. The translations of the word and the notes on similar words are judged elsewhere: do not score them.

Your task names a language code, a round, an input file `NNN.in.json` and an output file `NNN.json`.

The comparison is blind. The versions are labelled `A`, `B`, … and the letters are shuffled for every word, so `A` of one word and `A` of the next word come from different translators. Never read `key.json` or any file outside the ones named here: knowing who wrote a version makes your scores worthless.

Read `content/prompts/translate-sentences/translate.md` first: it describes the reader, the language variant and the form of address for every language, what each field must be, and how the word is to be translated in the sentences. That is the standard you judge against. Its parts about the draft, the validator and additions to the rules were for the translators; ignore them.

## Input

One item per word: `{"word", "english", "versions"}`.

- `english` is what the translators saw of the English part: `word`, `pos`, `level`, `register`, `definition`, `examples` and `cloze` (sentences with the gap marked `{{…}}`).
- `versions` is `{"A": …, "B": …}`; each version has `examples` and `cloze`, with the strings in the order of the English ones, and, when the translator was given them, `translations`. These are the card's translations of the word that this version was written with, `[{"text", "share"}]`: context for the version, not something the translator wrote in this part. Different versions of a word may have different `translations`.

## Scores

Score every version of every word on four criteria, each a whole number from 1 to 5:

- **meaning**: every sentence says what the English one says, with the right sense of the word: nothing added, dropped or changed (times, numbers, `please`, who does what), and the right choice among the word's translations where the version shows several. A Cloze sentence is read with its gap filled in.
- **natural**: the text reads as written by a native speaker: no word-for-word syntax, no words nobody would use, the right register, sentences the way people say them.
- **consistency**: the word is translated in the sentences by the translations of its own version: each sentence uses the translation whose sense it has, in the form the sentence needs, and another word stands for it only where the language really requires it (a fixed phrase, a sense none of the translations has). A sentence that uses a near-synonym that is not among the translations, or a translation of another sense, lowers this score. When a version has no `translations`, it was written without them: judge only how it renders the word through its own sentences, a steady rendering for one sense and no word that belongs to a similar word, and do not lower the score for words it could not know.
- **variant**: the language variant and the form of address from the table in `translate.md` are kept throughout.

5 — nothing to fix. 4 — one small blemish. 3 — several small problems or one that a learner would notice. 2 — a mistake that teaches something wrong. 1 — wrong or unusable in many places.

Score each version on its own merits against the English, then compare: when two versions differ, decide which is better and let the scores show it. Equal scores are right only when the versions are equally good. Do not reward length.

`comment` is one or two English sentences: what is wrong with this version and where (quote the words), or, for the best version of the word, what makes it better than the others. Be specific: «cloze[3] `el clima se vuelve cálido` is a calque, people say `empieza a hacer calor`» is useful, «slightly unnatural» is not.

## Output

One object keyed by id (`word` in lower case); each value has one entry for every letter of that word:

```json
{
  "house": {
    "A": { "meaning": 5, "natural": 4, "consistency": 5, "variant": 5, "comment": "…" },
    "B": { "meaning": 4, "natural": 4, "consistency": 3, "variant": 5, "comment": "…" }
  }
}
```

Exactly the keys `meaning`, `natural`, `consistency`, `variant` and `comment` in every entry: no `similar`, that is a criterion of another judge.

Write valid JSON only. Write it to a draft next to the output, `NNN.draft.json` for the output `NNN.json`, then run from the repository root:

```bash
uv run --project content content split-summary --part sentences --lang <language code> --round <round> --file <draft file>
```

Fix every error it prints in the draft and run it again until it prints `judge file ok`. Then rename the draft to the output file (`mv NNN.draft.json NNN.json`) and reply with the checker's last line only. Until the rename the batch counts as unjudged, so never write the output file directly.

If the checker prints `error:`, stop without renaming and reply with its last line.

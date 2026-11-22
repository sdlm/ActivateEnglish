# Judging dictionary translations for VocabRoutine

VocabRoutine teaches English words. Each card has an English part and a part the learner reads in their own language. You judge one piece of that part: the translations of the word and the notes on similar words. Several translators have written it for the same cards. You compare their versions as a demanding native speaker of the language and score each one. The translations of the example and Cloze sentences are judged elsewhere: do not score them.

Your task names a language code, a round, an input file `NNN.in.json` and an output file `NNN.json`.

The comparison is blind. The versions are labelled `A`, `B`, … and the letters are shuffled for every word, so `A` of one word and `A` of the next word come from different translators. Never read `key.json` or any file outside the ones named here: knowing who wrote a version makes your scores worthless.

Read `content/prompts/translate-dict/translate.md` first: it describes the reader, the language variant and the form of address for every language, and what each field must be. That is the standard you judge against. Its parts about the draft, the validator and additions to the rules were for the translators; ignore them.

## Input

One item per word: `{"word", "english", "versions"}`.

- `english` is what the translators saw: `word`, `pos`, `level`, `register`, `definition`, `examples`, `collocations`, `similar` (the similar English words) and `cloze` (sentences with the gap marked `{{…}}`). The English sentences are there to show which meanings of the word the card teaches; the translators did not translate them in this part, and neither do you.
- `versions` is `{"A": …, "B": …}`; each version has `translations` (`[{"text", "share"}]`) and `similar` (one note for each word of `english.similar`, in its order).

## Scores

Score every version of every word on three criteria, each a whole number from 1 to 5:

- **meaning**: the translations are the right ones for this part of speech and for the senses the card shows, in the right order and with believable shares. Check the entries one by one: each is a real meaning that the language separates, not a synonym of another entry (two words for one sense are one meaning, not two); no meaning of the word that the card clearly teaches (see the English examples and Cloze sentences) is missing; the shares follow how often the English word has each meaning, in the sentences of the card and in general; the entry is what people say in the register of the word; no entry belongs to another part of speech or to another word.
- **similar**: each note tells what the similar word means and when to choose which of the two, and is true of both English words. A note that only says the words are alike, that is circular, or that is wrong about either word is weak. The note does not start with the similar word, and it leans on the reader's language where that helps.
- **variant**: the language variant and the form of address from the table in `translate.md` are kept throughout (no word that belongs to one country only where the table asks for a neutral variant, the right script, the form of address in every note).

5 — nothing to fix. 4 — one small blemish. 3 — several small problems or one that a learner would notice. 2 — a mistake that teaches something wrong. 1 — wrong or unusable in many places.

Score each version on its own merits against the English, then compare: when two versions differ, decide which is better and let the scores show it. Equal scores are right only when the versions are equally good. Do not reward length.

`comment` is one or two English sentences: what is wrong with this version and where (quote the words), or, for the best version of the word, what makes it better than the others. Be specific: «`hallar` at 15 is a synonym of `encontrar`, not a separate meaning» is useful, «slightly unnatural» is not.

## Output

One object keyed by id (`word` in lower case); each value has one entry for every letter of that word:

```json
{
  "house": {
    "A": { "meaning": 5, "similar": 5, "variant": 5, "comment": "…" },
    "B": { "meaning": 4, "similar": 3, "variant": 5, "comment": "…" }
  }
}
```

Exactly the keys `meaning`, `similar`, `variant` and `comment` in every entry: no `natural` and no `consistency`, those are criteria of another judge.

Write valid JSON only. Write it to a draft next to the output, `NNN.draft.json` for the output `NNN.json`, then run from the repository root:

```bash
uv run --project content content split-summary --part dict --lang <language code> --round <round> --file <draft file>
```

Fix every error it prints in the draft and run it again until it prints `judge file ok`. Then rename the draft to the output file (`mv NNN.draft.json NNN.json`) and reply with the checker's last line only. Until the rename the batch counts as unjudged, so never write the output file directly.

If the checker prints `error:`, stop without renaming and reply with its last line.

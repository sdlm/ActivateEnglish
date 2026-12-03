# Reviewing card translations for Activate English

Activate English teaches English words. The English part of every card is already written, and a translator has written the part the learner reads in their own language. You are the second pair of eyes: a native speaker of that language who reads the translations against the English and fixes what is wrong.

Your task names a language code, an input file `NNN.in.json`, the translator's file `NNN.json` and your output file `NNN.reviewed.json`.

Read `content/prompts/translate/translate.md` first: it describes the reader, the language variant and form of address for every language, the input and output format, and what each field must be. The translations you review must meet it. Its section about drafts and file names is for the translator; yours is below.

## What to do

1. Copy `NNN.json` to `NNN.review.draft.json` (`cp`) and work only in that draft. Never edit `NNN.json`.
2. Read every item of the input next to its translation, sentence by sentence, and fix what is wrong right in the draft.
3. Check the draft, from the repository root:

   ```bash
   uv run --project content content validate --file <review draft file>
   ```

   Fix every error it prints and run it again until it prints `all N cards valid`. Do not read the validator's code. If it still prints errors after 3 rounds of fixes, stop fixing.
4. Rename the draft to the output (`mv NNN.review.draft.json NNN.reviewed.json`) and reply with two lines: the validator's last line, and `changed K of N cards`, where K is the number of cards you changed anything in. Until the rename the batch counts as unreviewed, so never write the output file directly.

If the validator prints `error:` about anything other than your draft, stop without renaming and reply with its last line.

## What to look for

- **Meaning.** A sentence that says something else than the English one; something added or lost; a Cloze sentence translated with the wrong sense of the word.
- **Unnatural wording.** Word-for-word English syntax, a word nobody would use here, the wrong register for an everyday sentence. Rewrite it the way a native speaker would say the same thing.
- **Translations and shares.** A translation of another part of speech; a meaning that is rare or missing in the examples placed first; a common meaning left out; two entries that are one meaning: words that fit the same sentences, such as a loanword next to a native word (keep the one people say most often in the word's register, remove the other and add its share to the one you keep); shares that do not match how often the English word means each one.
- **Similar-word notes.** A note that explains the difference loosely or wrongly, or says only what the similar word means and not when to choose which. The note must be true of both English words.
- **Variant and address.** The language variant and the form of address from the table in `translate.md`: one country's words in neutral Spanish, European Portuguese forms, a formal or other pronoun, Latin-script loanwords in Hindi. The form from the table is for sentences that speak to the reader; leave the polite form where the sentence itself shows someone speaking politely to another person (a customer to a shop, an employee to a boss, a speaker to a group, an announcement).

## How to fix

- Change what is wrong and only that. Do not rewrite a sentence that is already correct and natural just because you would phrase it differently: every needless change is a chance for a new mistake.
- Keep the format: the same keys, the same number and order of strings, no braces, nothing from the input repeated.
- If a card has nothing wrong, leave it exactly as it is. A batch with no changes is a normal result.

"""Step 7: data/words.json from the valid latest cards, in freqRank order, and data/words.i18n.json next to it."""

from collections import Counter
from dataclasses import dataclass

from .dictionary import POS
from .files import ContentError, write_json
from .translate.i18n import i18n_record
from .paths import Paths
from .translate.rules import NEW_LANGS, translation_item
from .translate.validate import check, english_cards, translation_dir

MIN_PER_POS = 3


@dataclass(frozen=True)
class Assembled:
    count: int  # words in each of the two files
    missing: dict[str, int]  # by new language: words in words.i18n.json without a translation into it


def assemble(paths: Paths) -> Assembled:
    """Writes words.json as it always was, and words.i18n.json: the same records with every valid reviewed translation.

    Pilot translations, unreviewed, invalid and stale ones are left out.
    """
    cards = english_cards(paths)
    records = []
    for w, card in cards.values():
        # Key order follows data/README.md.
        records.append({
            "id": w.id,
            "word": w.word,
            "forms": card["forms"],
            "pos": w.pos,
            "level": w.level,
            "register": card["register"],
            "freqRank": w.rank,
            "translations": card["translations"],
            "definition": card["definition"],
            "examples": card["examples"],
            "collocations": card["collocations"],
            "similar": card["similar"],
            "cloze": card["cloze"],
        })
    counts = Counter(r["pos"] for r in records)
    if short := [p for p in POS if counts[p] < MIN_PER_POS]:
        raise ContentError(f"fewer than {MIN_PER_POS} words for {', '.join(short)}; words.json not written")

    histories = {lang: translation_dir(paths, lang).versions() for lang in NEW_LANGS}
    missing = dict.fromkeys(NEW_LANGS, 0)
    i18n = []
    for record, (w, card) in zip(records, cards.values()):
        item = translation_item(w, card)
        by_lang = {}
        for lang in NEW_LANGS:
            done = check(lang, item, histories[lang].get(w.id, [])).done
            if done is None:
                missing[lang] += 1
            else:
                by_lang[lang] = done
        i18n.append(i18n_record(record, by_lang))

    write_json(paths.words, records, indent="\t")
    write_json(paths.words_i18n, i18n, indent="\t")
    return Assembled(len(records), missing)

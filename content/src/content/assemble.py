"""Step 7: data/words.json from the valid latest cards, in freqRank order, and data/words.i18n.json next to it."""

from collections import Counter
from dataclasses import dataclass

from .dictionary import POS
from .files import ContentError, write_json
from .translate.i18n import i18n_record
from .paths import Paths
from .split.validate import check_part, current_items, dict_done, legacy_done, part_dir
from .translate.rules import NEW_LANGS
from .translate.validate import english_cards

MIN_PER_POS = 3


@dataclass(frozen=True)
class Assembled:
    count: int  # words in each of the two files
    missing: dict[str, int]  # by new language: words in words.i18n.json without a translation into it


def _sentences_done(paths: Paths, lang: str, cards: dict, ready: dict[str, dict]) -> dict[str, dict]:
    """Valid sentences parts that match their current input (card and dictionary part `ready`), by id."""
    history = part_dir(paths, "sentences", lang).versions()
    done: dict[str, dict] = {}
    for id_, item in current_items(paths, "sentences", lang, cards=cards, ready=ready).items():
        if (tr := check_part("sentences", lang, item, history.get(id_, [])).done) is not None:
            done[id_] = tr
    return done


def assemble(paths: Paths) -> Assembled:
    """Writes words.json as it always was, and words.i18n.json: the same records with every valid translation.

    A language of a word comes from the old pipeline when it has a valid reviewed translation of the current card,
    even if the new parts are valid too; otherwise from the dictionary part and the sentences part together, when both
    are valid for the current card (sentences made for another dictionary part are stale). Pilot translations,
    unreviewed, invalid and stale ones are left out; a word with neither source for a language counts as missing.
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

    legacies = {lang: legacy_done(paths, lang, cards) for lang in NEW_LANGS}
    dicts = {lang: dict_done(paths, lang, cards=cards) for lang in NEW_LANGS}
    sentences = {lang: _sentences_done(paths, lang, cards, dicts[lang]) for lang in NEW_LANGS}
    missing = dict.fromkeys(NEW_LANGS, 0)
    i18n = []
    for record, w in zip(records, cards):
        by_lang = {}
        for lang in NEW_LANGS:
            if w in legacies[lang]:
                by_lang[lang] = legacies[lang][w]
            elif w in dicts[lang] and w in sentences[lang]:
                by_lang[lang] = {**dicts[lang][w], **sentences[lang][w]}
            else:
                missing[lang] += 1
        i18n.append(i18n_record(record, by_lang))

    write_json(paths.words, records, indent="\t")
    write_json(paths.words_i18n, i18n, indent="\t")
    return Assembled(len(records), missing)

"""The baseline of the split pilot: the reviewed translations of the old run BASELINE_RUN, cut into the two parts.

The judge compares new translations of a part with this run, so it is written as a run of its own, in the
same files a translator would leave: NNN.in.json (the part's input) and NNN.json (the answer).
"""

from pathlib import Path

from ..files import ContentError, write_json
from ..paths import Paths
from ..translate.rules import translation_item
from ..translate.validate import check, english_cards, translation_dir
from .batches import BASELINE_RUN, SPLIT_BATCH, pilot_ids
from .parts import FIELDS, PARTS, dict_item, sentences_item
from .validate import part_dir


def write_baseline(paths: Paths, lang: str) -> list[Path]:
    """Writes the BASELINE_RUN run of both parts for the pilot words of `lang`; returns the inputs, dict first.

    The answers are the old reviewed translations cut to FIELDS[part]. The sentences input carries the
    `translations` of that same old translation. Refuses when either run directory exists.
    """
    dirs = {part: part_dir(paths, part, lang, BASELINE_RUN) for part in PARTS}
    if taken := [d.dir for d in dirs.values() if d.dir.exists()]:
        raise ContentError(f"the baseline run already exists: {', '.join(str(d) for d in taken)}")
    chosen = pilot_ids(paths, lang)
    cards = english_cards(paths)
    history = translation_dir(paths, lang, BASELINE_RUN).versions()
    reviewed = {}
    for id_ in chosen:
        word, card = cards[id_]
        reviewed[id_] = check(lang, translation_item(word, card), history[id_]).done  # pilot_ids: valid

    created: list[Path] = []
    for part in PARTS:
        d = dirs[part]
        if part == "dict":
            items = {id_: dict_item(*cards[id_]) for id_ in chosen}
        else:
            items = {id_: sentences_item(*cards[id_], reviewed[id_]["translations"]) for id_ in chosen}
        for num, start in enumerate(range(0, len(chosen), SPLIT_BATCH), 1):
            ids = chosen[start : start + SPLIT_BATCH]
            write_json(d.in_path(num), [items[id_] for id_ in ids])
            write_json(d.out_path(num), {id_: {k: reviewed[id_][k] for k in FIELDS[part]} for id_ in ids})
            created.append(d.in_path(num))
    return created

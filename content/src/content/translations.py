"""The state of translations into one language, read from the batch files, and the validator over them.

Translation batches live in data/gen/translate/<lang>/ (pilot runs: data/gen/translate-pilot/<run>/<lang>/).
A translation counts once it is reviewed: versions are read from NNN.reviewed.json only.
"""

from dataclasses import dataclass
from pathlib import Path

from .batches import MAX_ATTEMPTS
from .dictionary import DictWord, load_dictionary
from .files import read_json, write_json
from .paths import Paths
from .rules import validate_card
from .store import REVIEW_STAGES, BatchDir, Version, in_path_for, read_output, versions
from .translation_rules import NEW_LANGS, translation_item, validate_translation


def english_cards(paths: Paths) -> dict[str, tuple[DictWord, dict]]:
    """Dictionary words whose latest card is valid, with that card, in freqRank order: what can be translated."""
    words = load_dictionary(paths)
    lemma_ids = {w.id for w in words}
    history = versions(paths)
    return {
        w.id: (w, tries[-1].card)
        for w in words
        if (tries := history.get(w.id)) and not validate_card(w, tries[-1].card, lemma_ids)
    }


def translation_dir(paths: Paths, lang: str, run: str | None = None) -> BatchDir:
    root = paths.pilot_root / run if run else paths.translate_root
    return BatchDir(root / lang, REVIEW_STAGES)


@dataclass(frozen=True)
class Check:
    """Where the translation of one word stands; at most one of done / errors / stale is set."""

    done: dict | None  # the valid reviewed translation of the current card
    errors: list[str]  # why the latest version failed
    previous: dict | None  # that failed version
    stale: bool  # the latest version was made from another English part
    failed_in_a_row: int  # trailing invalid versions of the current card, MAX_ATTEMPTS at most


def check(lang: str, item: dict, tries: list[Version]) -> Check:
    """`item` is the word's current translation_item; `tries` are its reviewed versions, oldest first."""
    if not tries:
        return Check(None, [], None, False, 0)
    last = tries[-1]
    if last.source != item["source"]:
        return Check(None, [], None, True, 0)  # the card changed: translate it again from scratch
    errors = validate_translation(lang, item, last.card)
    if not errors:
        return Check(last.card, [], None, False, 0)
    failed = 0
    for version in reversed(tries[-MAX_ATTEMPTS:]):
        if version.source != item["source"] or not validate_translation(lang, item, version.card):
            break
        failed += 1
    return Check(None, errors, last.card, False, failed)


def is_translation_file(paths: Paths, file: Path) -> bool:
    """True for files in translate/<lang>/ and translate-pilot/<run>/<lang>/."""
    lang_dir = file.resolve().parent
    if lang_dir.name not in NEW_LANGS:
        return False
    return lang_dir.parent == paths.translate_root.resolve() or lang_dir.parent.parent == paths.pilot_root.resolve()


def validate_translation_file(paths: Paths, file: Path) -> dict[str, list[str]]:
    """Errors by id for one translation output or draft, checked against the English part in its NNN.in.json."""
    lang = file.resolve().parent.name
    items = {item["word"].lower(): item for item in read_json(in_path_for(file))}
    translations = read_output(file)
    report: dict[str, list[str]] = {}
    for id_ in items:
        if id_ not in translations:
            report[id_] = ["translation: missing from the output"]
    for id_, tr in translations.items():
        if id_ in items:
            if errors := validate_translation(lang, items[id_], tr):
                report[id_] = errors
        elif id_.lower() in items:
            report[id_] = [f"translation: ids are lower case; expected {id_.lower()!r}"]
        else:
            report[id_] = ["translation: not in the input batch"]
    return report


@dataclass(frozen=True)
class TranslationReport:
    valid: int
    invalid: dict[str, list[str]]
    stale: list[str]
    missing: int  # words with a card and no reviewed translation at all


def validate_translations(paths: Paths, lang: str, run: str | None = None) -> TranslationReport:
    """Checks the latest reviewed translation of every word and writes report.json into the language directory.

    Every word with a valid card is expected; a pilot run expects only the words in its own batches.
    """
    d = translation_dir(paths, lang, run)
    history = d.versions()
    cards = english_cards(paths)
    if run:
        asked = {id_ for num in d.batch_numbers() for id_ in d.input_ids(num)}
        cards = {id_: card for id_, card in cards.items() if id_ in asked}
    valid, missing = 0, 0
    invalid: dict[str, list[str]] = {}
    stale: list[str] = []
    for id_, (word, card) in cards.items():
        tries = history.get(id_, [])
        state = check(lang, translation_item(word, card), tries)
        if state.done is not None:
            valid += 1
        elif state.stale:
            stale.append(id_)
        elif state.errors:
            invalid[id_] = state.errors
        else:
            missing += 1
    write_json(d.dir / "report.json", {"invalid": invalid, "stale": stale})
    return TranslationReport(valid, invalid, stale, missing)

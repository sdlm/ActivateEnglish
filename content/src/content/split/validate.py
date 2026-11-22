"""Where the translations of each part stand, and the validator over them.

A part's batches live in data/gen/translate-<part>/<lang>/ (pilot runs: data/gen/pilot-<part>/<run>/<lang>/).
They have one stage, NNN.json: a part is not reviewed. The old translations (data/gen/translate/<lang>) stay as is.
"""

from dataclasses import dataclass
from pathlib import Path

from ..batches import MAX_ATTEMPTS
from ..dictionary import DictWord
from ..files import ContentError, read_json, write_json
from ..paths import Paths
from ..store import BatchDir, Version, in_path_for, read_output
from ..translate.rules import NEW_LANGS, translation_item
from ..translate.validate import Check, TranslationReport, check, english_cards, translation_dir

# english_cards(paths) is expensive (it validates every card); the functions below take it as an optional `cards`
# so that one command computes it once and passes it down.
Cards = dict[str, tuple[DictWord, dict]]
from .halves import HALVES, half_of
from .parts import PARTS, dict_item, sentences_item, validate_part


@dataclass(frozen=True)
class PartReport(TranslationReport):
    halves: dict[str, dict[str, int]]  # per frequency half: valid, invalid, stale, missing


def part_dir(paths: Paths, part: str, lang: str, run: str | None = None) -> BatchDir:
    root = paths.split_pilot_root(part) / run if run else paths.split_root(part)
    return BatchDir(root / lang, (".json",))


def check_part(part: str, lang: str, item: dict, tries: list[Version]) -> Check:
    """Like the old `check`: `item` is the word's current input of `part`, `tries` its versions, oldest first."""
    if not tries:
        return Check(None, [], None, False, 0)
    last = tries[-1]
    if last.source != item["source"]:
        return Check(None, [], None, True, 0)  # the input changed: translate it again from scratch
    errors = validate_part(part, lang, item, last.card)
    if not errors:
        return Check(last.card, [], None, False, 0)
    failed = 0
    for version in reversed(tries[-MAX_ATTEMPTS:]):
        if version.source != item["source"] or not validate_part(part, lang, item, version.card):
            break
        failed += 1
    return Check(None, errors, last.card, False, failed)


def legacy_done(paths: Paths, lang: str, cards: Cards | None = None) -> dict[str, dict]:
    """Valid reviewed translations of the old pipeline that match the current card, by id."""
    history = translation_dir(paths, lang).versions()
    done: dict[str, dict] = {}
    for id_, (word, card) in (cards if cards is not None else english_cards(paths)).items():
        if (tr := check(lang, translation_item(word, card), history.get(id_, [])).done) is not None:
            done[id_] = tr
    return done


def _done(paths: Paths, part: str, lang: str, run: str | None, items: dict[str, dict]) -> dict[str, dict]:
    history = part_dir(paths, part, lang, run).versions()
    done: dict[str, dict] = {}
    for id_, item in items.items():
        if (tr := check_part(part, lang, item, history.get(id_, [])).done) is not None:
            done[id_] = tr
    return done


def dict_done(paths: Paths, lang: str, run: str | None = None, cards: Cards | None = None) -> dict[str, dict]:
    """Valid dictionary parts that match the current card, by id."""
    return _done(paths, "dict", lang, run, current_items(paths, "dict", lang, run, cards))


def part_items(
    paths: Paths,
    part: str,
    lang: str,
    *,
    dict_run: str | None = None,
    with_dict: bool = True,
    cards: Cards | None = None,
    ready: dict[str, dict] | None = None,
) -> dict[str, dict]:
    """Translator inputs of `part` by id, in freqRank order.

    Sentences with `with_dict` are for the words with a ready dictionary part only, and carry its `translations`.
    `ready` is dict_done(paths, lang, dict_run) when the caller has it already.
    """
    if cards is None:
        cards = english_cards(paths)
    if part == "dict":
        return {id_: dict_item(word, card) for id_, (word, card) in cards.items()}
    if not with_dict:
        return {id_: sentences_item(word, card, None) for id_, (word, card) in cards.items()}
    if ready is None:
        ready = dict_done(paths, lang, dict_run, cards)
    return {
        id_: sentences_item(word, card, ready[id_]["translations"])
        for id_, (word, card) in cards.items()
        if id_ in ready
    }


def part_of_file(paths: Paths, file: Path) -> tuple[str, str] | None:
    """(part, lang) for a file in translate-<part>/<lang>/ or pilot-<part>/<run>/<lang>/; compare files are not."""
    lang_dir = file.resolve().parent
    if lang_dir.name not in NEW_LANGS:
        return None
    for part in PARTS:
        if lang_dir.parent == paths.split_root(part).resolve():
            return part, lang_dir.name
        if lang_dir.parent.parent == paths.split_pilot_root(part).resolve() and lang_dir.parent.name != "compare":
            return part, lang_dir.name
    return None


def validate_part_file(paths: Paths, file: Path) -> dict[str, list[str]]:
    """Errors by id for one output or draft of a part, checked against the input in its NNN.in.json."""
    found = part_of_file(paths, file)
    if found is None:
        raise ContentError(f"{file}: not a file of a translation part")
    part, lang = found
    items = {item["word"].lower(): item for item in read_json(in_path_for(file))}
    answers = read_output(file)
    report: dict[str, list[str]] = {}
    for id_ in items:
        if id_ not in answers:
            report[id_] = ["translation: missing from the output"]
    for id_, tr in answers.items():
        if id_ in items:
            if errors := validate_part(part, lang, items[id_], tr):
                report[id_] = errors
        elif id_.lower() in items:
            report[id_] = [f"translation: ids are lower case; expected {id_.lower()!r}"]
        else:
            report[id_] = ["translation: not in the input batch"]
    return report


def current_items(
    paths: Paths,
    part: str,
    lang: str,
    run: str | None = None,
    cards: Cards | None = None,
    ready: dict[str, dict] | None = None,
) -> dict[str, dict]:
    """The inputs the latest versions of `part` are checked against.

    The real directory: part_items, so a new dictionary part makes the sentences of the word stale.
    A dictionary pilot: the current cards, for the words of the run's batches. A sentences pilot: the input of the
    latest batch of the run with the word, with or without `translations`, as the run was made.
    """
    if cards is None:
        cards = english_cards(paths)
    if not run:
        return part_items(paths, part, lang, cards=cards, ready=ready)
    d = part_dir(paths, part, lang, run)
    if part == "dict":
        asked = {id_ for num in d.batch_numbers() for id_ in d.input_ids(num)}
        return {id_: item for id_, item in part_items(paths, "dict", lang, cards=cards).items() if id_ in asked}
    latest: dict[str, dict] = {}
    for num in d.batch_numbers():
        for item in d.input_items(num):
            latest[item["word"].lower()] = item
    return {id_: latest[id_] for id_ in cards if id_ in latest}


def validate_part_lang(
    paths: Paths, part: str, lang: str, run: str | None = None, cards: Cards | None = None
) -> PartReport:
    """Checks the latest version of every word of `part` and writes report.json into the language directory.

    report.json and the result also count by frequency half (halves.py).

    In the real directory a word with a valid old translation (legacy_done) is not counted as missing:
    split-batches does not translate it.
    """
    if cards is None:
        cards = english_cards(paths)
    d = part_dir(paths, part, lang, run)
    history = d.versions()
    legacy = legacy_done(paths, lang, cards) if not run else {}
    valid, missing = 0, 0
    invalid: dict[str, list[str]] = {}
    stale: list[str] = []
    halves = {h: {"valid": 0, "invalid": 0, "stale": 0, "missing": 0} for h in HALVES}
    for id_, item in current_items(paths, part, lang, run, cards).items():
        state = check_part(part, lang, item, history.get(id_, []))
        counts = halves[half_of(cards[id_][0].rank)]
        if state.done is not None:
            valid += 1
            counts["valid"] += 1
        elif state.stale:
            stale.append(id_)
            counts["stale"] += 1
        elif state.errors:
            invalid[id_] = state.errors
            counts["invalid"] += 1
        elif id_ not in legacy:
            missing += 1
            counts["missing"] += 1
    write_json(d.dir / "report.json", {"invalid": invalid, "stale": stale, "halves": halves})
    return PartReport(valid, invalid, stale, missing, halves)

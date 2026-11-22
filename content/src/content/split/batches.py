"""Input batches of the translation parts: untranslated words, failed answers with their errors, the pilot, chosen ids.

The same as the old translate_batches, per part: batches go to data/gen/translate-<part>/<lang>/ (a pilot run:
data/gen/pilot-<part>/<run>/<lang>/). The sentences part is asked only for words with a ready dictionary part.
"""

from pathlib import Path

from ..batches import MAX_ATTEMPTS, pilot_words
from ..dictionary import load_dictionary
from ..files import ContentError, write_json
from ..paths import Paths
from ..store import BatchDir
from ..translate.batches import stuck_path
from ..translate.rules import NEW_LANGS, translation_item
from ..translate.validate import check, english_cards, translation_dir
from . import halves as halves_mod
from .halves import HALVES, record_halves
from .parts import PARTS
from .validate import check_part, legacy_done, part_dir, part_items

SPLIT_BATCH = 20
SPLIT_PILOT = 40
BASELINE_RUN = "opus-medium-50"


def pilot_ids(paths: Paths, lang: str, cards: dict | None = None) -> list[str]:
    """The SPLIT_PILOT pilot words: spread over the words with a valid reviewed translation in the old BASELINE_RUN."""
    history = translation_dir(paths, lang, BASELINE_RUN).versions()
    ready = [
        id_
        for id_, (word, card) in (cards if cards is not None else english_cards(paths)).items()
        if check(lang, translation_item(word, card), history.get(id_, [])).done is not None
    ]
    if len(ready) < SPLIT_PILOT:
        raise ContentError(
            f"{BASELINE_RUN} has {len(ready)} valid reviewed translations for {lang}, the pilot needs {SPLIT_PILOT}"
        )
    return pilot_words(ready, SPLIT_PILOT)


def split_batches(
    paths: Paths,
    part: str,
    lang: str,
    *,
    run: str | None = None,
    pilot: bool = False,
    ids: list[str] | None = None,
    limit: int | None = None,
    dict_run: str | None = None,
    with_dict: bool = True,
    half: str | None = None,
) -> list[Path]:
    """Writes new NNN.in.json files of `part` for `lang` and returns them.

    By default: words without a valid latest answer of the current input, in freqRank order, skipping words that
    have a valid old translation (legacy_done) and words in pending batches; a word whose last MAX_ATTEMPTS answers
    are all invalid goes to the part's stuck.md instead. pilot / ids pick words explicitly, legacy or not.
    The sentences part takes words with a ready dictionary part only; its pilot reads that part from the dictionary
    pilot run `dict_run`, or goes without `translations` (`with_dict=False`).
    """
    if part not in PARTS:
        raise ContentError(f"--part: {part!r} is not one of {', '.join(PARTS)}")
    if lang not in NEW_LANGS:
        raise ContentError(f"--lang: {lang!r} is not one of {', '.join(NEW_LANGS)}")
    if pilot and not run:
        raise ContentError("--pilot needs --run")
    if run and not pilot:
        raise ContentError("--run works only with --pilot")
    if run in (BASELINE_RUN, "compare"):
        raise ContentError(f"--run: {run} is reserved")
    if limit is not None and limit < 1:
        raise ContentError("--limit must be at least 1")
    if limit is not None and (pilot or ids is not None):
        raise ContentError("--limit works only without --pilot and --ids")
    if half is not None and half not in HALVES:
        raise ContentError(f"--half: {half!r} is not one of {', '.join(HALVES)}")
    if half is not None and (pilot or ids is not None):
        raise ContentError("--half works only without --pilot and --ids")
    sentences_pilot = part == "sentences" and pilot
    if dict_run and not sentences_pilot:
        raise ContentError("--dict-run works only with --part sentences --pilot")
    if not with_dict and not sentences_pilot:
        raise ContentError("--no-dict works only with --part sentences --pilot")
    if sentences_pilot and (dict_run is None) == with_dict:
        raise ContentError("--part sentences --pilot needs --dict-run or --no-dict")

    cards = english_cards(paths)  # once: every function below takes it

    def half_of(item: dict) -> str:
        return halves_mod.half_of(cards[item["word"].lower()][0].rank)

    d = part_dir(paths, part, lang, run)
    history = d.versions()
    busy = {id_ for num in d.pending() for id_ in d.input_ids(num)}

    def item_for(item: dict) -> tuple[dict, bool, int]:
        """Input with its errors and previous answer if the latest answer failed; whether it is done; failures in a row."""
        state = check_part(part, lang, item, history.get(item["word"].lower(), []))
        if state.errors:
            item = {**item, "errors": state.errors, "previous": state.previous}
        return item, state.done is not None, state.failed_in_a_row

    if pilot or ids is not None:
        if pilot:
            chosen = pilot_ids(paths, lang, cards)
            wanted = part_items(paths, part, lang, dict_run=dict_run, with_dict=with_dict, cards=cards)
            if absent := [id_ for id_ in chosen if id_ not in wanted]:
                if dict_run:
                    raise ContentError(f"no valid dict part in run {dict_run} for: {', '.join(absent)}")
                raise ContentError(f"no valid card to translate for: {', '.join(absent)}")
        else:
            wanted = part_items(paths, part, lang, cards=cards)
            missing = "no valid dict part to translate sentences from" if part == "sentences" else "no valid card to translate"
            chosen = [_lookup(paths, wanted, id_, missing) for id_ in ids]
        if taken := [id_ for id_ in chosen if id_ in busy]:
            raise ContentError(f"already in a pending batch: {', '.join(taken)}")
        items = [item_for(wanted[id_])[0] for id_ in chosen]
    else:
        legacy = legacy_done(paths, lang, cards)
        items, stuck = [], []
        for id_, wanted_item in part_items(paths, part, lang, cards=cards).items():
            if id_ in busy or id_ in legacy:
                continue
            item, done, failed = item_for(wanted_item)
            if done:
                continue
            if failed >= MAX_ATTEMPTS:
                stuck.append(item)
                continue
            if half is None or half_of(item) == half:
                items.append(item)
        _write_stuck(d, part, lang, stuck)

    chunks = [
        (h, group[i : i + SPLIT_BATCH])
        for h in HALVES
        if (group := [item for item in items if half_of(item) == h])
        for i in range(0, len(group), SPLIT_BATCH)
    ][:limit]
    created, written = [], {}
    for num, (h, chunk) in enumerate(chunks, d.next_number()):
        write_json(d.in_path(num), chunk)
        created.append(d.in_path(num))
        written[num] = h
    if written:
        record_halves(d, written)
    return created


def _lookup(paths: Paths, items: dict[str, dict], id_: str, missing: str) -> str:
    id_ = id_.lower()
    if id_ in items:
        return id_
    if id_ in {w.id for w in load_dictionary(paths)}:
        raise ContentError(f"{id_}: {missing}")
    raise ContentError(f"{id_}: not in the dictionary")


def _write_stuck(d: BatchDir, part: str, lang: str, stuck: list[dict]) -> None:
    path = stuck_path(d)
    if not stuck:
        path.unlink(missing_ok=True)
        return
    lines = [
        f"# Застрявшие слова: {part}, {lang}",
        "",
        f"Переводы не прошли валидатор за {MAX_ATTEMPTS} попытки. "
        "Исправить перевод прямо в его последнем `NNN.json` и проверить `split-validate`, "
        f"или перевести заново через `split-batches --part {part} --lang {lang} --ids`.",
        "",
    ]
    for item in stuck:
        lines += [f"## {item['word']} ({item['pos']})", "", *(f"- {e}" for e in item["errors"]), ""]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")

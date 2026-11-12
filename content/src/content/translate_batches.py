"""Translation input batches for one language: untranslated words, failed translations with their errors, the pilot, chosen ids."""

from pathlib import Path

from .batches import MAX_ATTEMPTS, pilot_words
from .dictionary import load_dictionary
from .files import ContentError, write_json
from .paths import Paths
from .store import BatchDir
from .translation_rules import NEW_LANGS, translation_item
from .translations import Check, check, english_cards, translation_dir

TRANSLATE_BATCH = 20
TRANSLATE_PILOT = 100


def translate_batches(
    paths: Paths,
    lang: str,
    *,
    run: str | None = None,
    pilot: bool = False,
    ids: list[str] | None = None,
    limit: int | None = None,
    size: int = TRANSLATE_BATCH,
) -> list[Path]:
    """Writes new NNN.in.json files for `lang` and returns them.

    By default: words with a valid card and without a valid reviewed translation of it, in freqRank order,
    skipping words in batches that are not reviewed yet; a word whose last MAX_ATTEMPTS translations of the
    current card are all invalid goes to the language's stuck.md instead. pilot / ids pick words explicitly;
    the pilot writes into its own run directory, so runs do not compete for the latest version.
    """
    if lang not in NEW_LANGS:
        raise ContentError(f"--lang: {lang!r} is not one of {', '.join(NEW_LANGS)}")
    if pilot and not run:
        raise ContentError("--pilot needs --run")
    if run and not pilot:
        raise ContentError("--run works only with --pilot")
    if limit is not None and limit < 1:
        raise ContentError("--limit must be at least 1")
    if limit is not None and (pilot or ids is not None):
        raise ContentError("--limit works only without --pilot and --ids")
    if size < 1:
        raise ContentError("--size must be at least 1")

    cards = english_cards(paths)
    d = translation_dir(paths, lang, run)
    history = d.versions()
    busy = {id_ for num in d.pending() for id_ in d.input_ids(num)}

    def item_for(id_: str) -> tuple[dict, Check]:
        """Input for one word and where its translation stands; a failed latest version adds errors and itself."""
        item = translation_item(*cards[id_])
        state = check(lang, item, history.get(id_, []))
        if state.errors:
            item = {**item, "errors": state.errors, "previous": state.previous}
        return item, state

    if pilot or ids is not None:
        if pilot:
            chosen = list(dict.fromkeys(pilot_words(list(cards), TRANSLATE_PILOT))) if cards else []
        else:
            chosen = [_lookup(paths, cards, id_) for id_ in ids]
        if taken := [id_ for id_ in chosen if id_ in busy]:
            raise ContentError(f"already in a pending batch: {', '.join(taken)}")
        items = [item_for(id_)[0] for id_ in chosen]
    else:
        items, stuck = [], []
        for id_ in cards:
            if id_ in busy:
                continue
            item, state = item_for(id_)
            if state.done is not None:
                continue  # the latest reviewed translation is valid
            if state.failed_in_a_row >= MAX_ATTEMPTS:
                stuck.append(item)
                continue
            items.append(item)
        _write_stuck(d, lang, stuck)

    chunks = [items[i : i + size] for i in range(0, len(items), size)][:limit]
    created = []
    for num, chunk in enumerate(chunks, d.next_number()):
        write_json(d.in_path(num), chunk)
        created.append(d.in_path(num))
    return created


def _lookup(paths: Paths, cards: dict, id_: str) -> str:
    id_ = id_.lower()
    if id_ in cards:
        return id_
    if id_ in {w.id for w in load_dictionary(paths)}:
        raise ContentError(f"{id_}: no valid card to translate")
    raise ContentError(f"{id_}: not in the dictionary")


def stuck_path(d: BatchDir) -> Path:
    return d.dir / "stuck.md"


def _write_stuck(d: BatchDir, lang: str, stuck: list[dict]) -> None:
    path = stuck_path(d)
    if not stuck:
        path.unlink(missing_ok=True)
        return
    lines = [
        f"# Застрявшие слова: {lang}",
        "",
        f"Переводы не прошли валидатор за {MAX_ATTEMPTS} попытки. "
        "Исправить перевод прямо в его последнем `NNN.reviewed.json` и проверить `validate --lang`, "
        f"или перевести заново через `translate-batches --lang {lang} --ids`.",
        "",
    ]
    for item in stuck:
        lines += [f"## {item['word']} ({item['pos']})", "", *(f"- {e}" for e in item["errors"]), ""]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")

"""The pilot of one translation part: a blind comparison of runs by a judge, and its summary.

Like translate/pilot.py, but for one part ("dict" or "sentences") and one round: the comparison lives in
data/gen/pilot-<part>/compare/<round>/<lang>/, so several rounds of one part do not mix.
"""

import random
from pathlib import Path

from ..files import ContentError, read_json, write_json
from ..paths import Paths
from ..store import BatchDir, in_path_for, read_output
from ..translate.pilot import SCORES, SHOWN
from ..dictionary import load_dictionary
from . import halves as halves_mod
from .halves import HALVES, half_of
from .parts import FIELDS
from .validate import check_part, current_items, part_dir

CRITERIA = {"dict": ("meaning", "similar", "variant"), "sentences": ("meaning", "natural", "consistency", "variant")}
MEANINGS = {
    "meaning": "значения, их порядок и доли (для предложений: предложение говорит то же, что английское, с правильным значением слова)",
    "similar": "пояснения к похожим словам",
    "natural": "естественность языка",
    "consistency": "слово переведено согласно `translations` карточки, кроме мест, где язык честно требует другого",
    "variant": "вариант языка и обращение",
}
# What the blind judge sees of the English card: a whitelist, so that errors, previous, source and the like never leak.
ENGLISH_KEYS = ("word", "pos", "level", "register", "definition", "examples", "collocations", "similar", "cloze")
COMPARE_BATCH = 10
MAX_VERSIONS = 6


def _key_path(paths: Paths, part: str, lang: str, round_: str) -> Path:
    return paths.split_compare_dir(part, round_, lang) / "key.json"


def _shown(part: str, item: dict, done: dict) -> dict:
    """What the judge sees of one run's version: the answer; for sentences, with the translations it was given."""
    if part == "dict":
        return done
    shown = {"translations": item["translations"]} if "translations" in item else {}
    return {**shown, **{k: done[k] for k in FIELDS[part]}}


def split_compare(paths: Paths, part: str, lang: str, round_: str, runs: list[str]) -> list[Path]:
    """Writes compare batches for the words every run translated, and key.json: {id: {letter: run}}."""
    runs = list(dict.fromkeys(runs))
    if len(runs) < 2:
        raise ContentError("--runs: need at least two different runs")
    if len(runs) > MAX_VERSIONS:
        raise ContentError(f"--runs: at most {MAX_VERSIONS} runs in one comparison, got {len(runs)}")
    compare = BatchDir(paths.split_compare_dir(part, round_, lang))
    if compare.dir.exists():
        raise ContentError(f"{compare.dir} already exists; delete it to compare again")
    inputs = {run: current_items(paths, part, lang, run) for run in runs}
    histories = {run: part_dir(paths, part, lang, run).versions() for run in runs}
    letters = [chr(ord("A") + i) for i in range(len(runs))]
    items, key = [], {}
    for id_, first in inputs[runs[0]].items():
        done = {}
        for run in runs:
            item = inputs[run].get(id_)
            tr = check_part(part, lang, item, histories[run].get(id_, [])).done if item else None
            if tr is None:
                break
            done[run] = _shown(part, item, tr)
        else:
            order = list(runs)
            random.Random(f"{part}:{round_}:{lang}:{id_}").shuffle(order)  # stable letters, different for every word
            key[id_] = dict(zip(letters, order))
            english = {k: v for k, v in first.items() if k in ENGLISH_KEYS}
            items.append({"word": first["word"], "english": english, "versions": {x: done[run] for x, run in key[id_].items()}})
    if not items:
        raise ContentError(f"no word has a valid {part} translation in every run: {', '.join(runs)}")
    created = []
    for num, start in enumerate(range(0, len(items), COMPARE_BATCH), 1):
        write_json(compare.in_path(num), items[start : start + COMPARE_BATCH])
        created.append(compare.in_path(num))
    write_json(_key_path(paths, part, lang, round_), key)
    return created


def check_split_judge_file(part: str, file: Path) -> list[str]:
    """Errors in a judge answer or its draft, checked against its NNN.in.json; empty when it is complete."""
    criteria = CRITERIA[part]
    expected = {item["word"].lower(): list(item["versions"]) for item in read_json(in_path_for(file))}
    answer = read_output(file)
    errors: list[str] = []
    for id_, letters in expected.items():
        if id_ not in answer:
            errors.append(f"{id_}: missing from the output")
            continue
        scores = answer[id_]
        if not isinstance(scores, dict):
            errors.append(f"{id_}: not an object")
            continue
        for letter in letters:
            if letter not in scores:
                errors.append(f"{id_}: missing {letter}")
                continue
            version = scores[letter] if isinstance(scores[letter], dict) else {}
            for criterion in criteria:
                if type(version.get(criterion)) is not int or version[criterion] not in SCORES:
                    errors.append(f"{id_}: {letter}.{criterion} must be an integer 1–5")
            errors += [
                f"{id_}: {letter}.{key} is not a criterion of {part}" for key in version if key not in (*criteria, "comment")
            ]
            comment = version.get("comment")
            if not isinstance(comment, str) or not comment.strip():
                errors.append(f"{id_}: {letter}.comment must be a non-empty string")
        errors += [f"{id_}: unexpected {letter}" for letter in scores if letter not in letters]
    errors += [f"{id_}: not in the input batch" for id_ in answer if id_ not in expected]
    return errors


def split_summary(paths: Paths, part: str, lang: str, round_: str) -> Path:
    """Writes summary.md for the judged comparison of `part` and returns its path."""
    criteria = CRITERIA[part]
    compare = BatchDir(paths.split_compare_dir(part, round_, lang))
    numbers = compare.batch_numbers()
    if not numbers:
        raise ContentError(f"no compare batches in {compare.dir}; run the comparison first")
    unjudged = [
        n for n in numbers if not compare.out_path(n).exists() or check_split_judge_file(part, compare.out_path(n))
    ]
    if unjudged:
        raise ContentError("no valid judge answer for batches: " + ", ".join(f"{n:03}" for n in unjudged))
    key = read_json(_key_path(paths, part, lang, round_))
    by_run: dict[str, list[tuple[str, dict]]] = {}
    for num in numbers:
        for id_, scores in read_output(compare.out_path(num)).items():
            for letter, run in key[id_].items():
                by_run.setdefault(run, []).append((id_, scores[letter]))

    def mean(run: str, cs: tuple[str, ...], pairs: list[tuple[str, dict]] | None = None) -> float:
        values = [score[c] for _, score in (by_run[run] if pairs is None else pairs) for c in cs]
        return sum(values) / len(values)

    # Sentences also get the mean without `consistency`: a --no-dict run has no translations to be consistent with.
    fair = tuple(c for c in criteria if c != "consistency") if part == "sentences" else ()
    intro = "Судья оценивал версии вслепую, по шкале 1–5: " + ", ".join(f"`{c}` — {MEANINGS[c]}" for c in criteria) + "."
    if fair:
        intro += (
            " `mean w/o consistency` — среднее по остальным критериям: так можно честно сравнить прогон без словарной"
            " части (`--no-dict`), где согласовывать предложения не с чем."
        )
    runs = sorted(by_run, key=lambda run: -mean(run, criteria))
    lines = [
        f"# Пилот перевода: {part}, {round_}, {lang}",
        "",
        intro,
        "",
        "| run | words | " + " | ".join(criteria) + " | mean |" + (" mean w/o consistency |" if fair else ""),
        "|---|---|" + "---|" * (len(criteria) + 1) + ("---|" if fair else ""),
    ]
    for run in runs:
        cells = [run, str(len(by_run[run])), *(f"{mean(run, (c,)):.2f}" for c in criteria), f"{mean(run, criteria):.2f}"]
        if fair:
            cells.append(f"{mean(run, fair):.2f}")
        lines.append("| " + " | ".join(cells) + " |")
    ranks = {w.id: w.rank for w in load_dictionary(paths)}  # every word: a compared card may be invalid by now
    lines += [
        "",
        "## По половинам частотности",
        "",
        f"`high` — частые слова (freqRank ≤ {halves_mod.HIGH_MAX_RANK}), `low` — остальные.",
        "",
        "| run | half | words | " + " | ".join(criteria) + " | mean |" + (" mean w/o consistency |" if fair else ""),
        "|---|---|---|" + "---|" * (len(criteria) + 1) + ("---|" if fair else ""),
    ]
    for run in runs:
        for half in HALVES:
            pairs = [p for p in by_run[run] if half_of(ranks[p[0]]) == half]
            if not pairs:
                continue
            cells = [run, half, str(len(pairs)), *(f"{mean(run, (c,), pairs):.2f}" for c in criteria)]
            cells.append(f"{mean(run, criteria, pairs):.2f}")
            if fair:
                cells.append(f"{mean(run, fair, pairs):.2f}")
            lines.append("| " + " | ".join(cells) + " |")
    for run in runs:
        ranked = sorted(by_run[run], key=lambda pair: sum(pair[1][c] for c in criteria))  # stable: ties keep rank order
        lines += ["", f"## {run}", "", "Слабейшие:", "", *(_word_line(part, p) for p in ranked[:SHOWN])]
        lines += ["", "Сильнейшие:", "", *(_word_line(part, p) for p in ranked[::-1][:SHOWN])]
    path = compare.dir / "summary.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def _word_line(part: str, pair: tuple[str, dict]) -> str:
    id_, score = pair
    criteria = CRITERIA[part]
    total = sum(score[c] for c in criteria)
    return f"- {id_} — {total}/{len(criteria) * max(SCORES)}: {' '.join(score['comment'].split())}"

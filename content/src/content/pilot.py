"""The translation pilot: a blind comparison of runs (model, effort, batch size) by a judge, and its summary.

pilot_compare puts the versions of every word side by side under shuffled letters; the judge scores each one
without knowing its run; pilot_summary turns the scores back into runs with key.json.
"""

import random
from pathlib import Path

from .files import ContentError, read_json, write_json
from .paths import Paths
from .store import BatchDir, in_path_for, read_output
from .translation_rules import translation_item
from .translations import check, english_cards, translation_dir

CRITERIA = ("meaning", "natural", "similar", "variant")
COMPARE_BATCH = 10
SCORES = range(1, 6)
SHOWN = 3  # weakest and strongest words listed for every run


def _key_path(paths: Paths, lang: str) -> Path:
    return paths.compare_dir(lang) / "key.json"


def pilot_compare(paths: Paths, lang: str, runs: list[str]) -> list[Path]:
    """Writes compare batches for the words every run translated, and key.json: {id: {letter: run}}."""
    runs = list(dict.fromkeys(runs))
    if len(runs) < 2:
        raise ContentError("--runs: need at least two different runs")
    compare = BatchDir(paths.compare_dir(lang))
    if compare.dir.exists():
        raise ContentError(f"{compare.dir} already exists; delete it to compare again")
    histories = {run: translation_dir(paths, lang, run).versions() for run in runs}
    letters = [chr(ord("A") + i) for i in range(len(runs))]
    items, key = [], {}
    for id_, (word, card) in english_cards(paths).items():
        item = translation_item(word, card)
        done = {run: check(lang, item, histories[run].get(id_, [])).done for run in runs}
        if any(tr is None for tr in done.values()):
            continue
        order = list(runs)
        random.Random(f"{lang}:{id_}").shuffle(order)  # the same letters every time, different for every word
        key[id_] = dict(zip(letters, order))
        english = {k: v for k, v in item.items() if k != "source"}
        items.append({"word": word.word, "english": english, "versions": {x: done[run] for x, run in key[id_].items()}})
    if not items:
        raise ContentError(f"no word has a valid reviewed translation in every run: {', '.join(runs)}")
    created = []
    for num, start in enumerate(range(0, len(items), COMPARE_BATCH), 1):
        write_json(compare.in_path(num), items[start : start + COMPARE_BATCH])
        created.append(compare.in_path(num))
    write_json(_key_path(paths, lang), key)
    return created


def check_judge_file(file: Path) -> list[str]:
    """Errors in a judge answer or its draft, checked against its NNN.in.json; empty when it is complete."""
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
            for criterion in CRITERIA:
                if type(version.get(criterion)) is not int or version[criterion] not in SCORES:
                    errors.append(f"{id_}: {letter}.{criterion} must be an integer 1–5")
            comment = version.get("comment")
            if not isinstance(comment, str) or not comment.strip():
                errors.append(f"{id_}: {letter}.comment must be a non-empty string")
        errors += [f"{id_}: unexpected {letter}" for letter in scores if letter not in letters]
    errors += [f"{id_}: not in the input batch" for id_ in answer if id_ not in expected]
    return errors


def pilot_summary(paths: Paths, lang: str) -> Path:
    """Writes summary.md for the judged comparison of `lang` and returns its path."""
    compare = BatchDir(paths.compare_dir(lang))
    numbers = compare.batch_numbers()
    if not numbers:
        raise ContentError(f"no compare batches in {compare.dir}; run pilot-compare first")
    unjudged = [n for n in numbers if not compare.out_path(n).exists() or check_judge_file(compare.out_path(n))]
    if unjudged:
        raise ContentError("no valid judge answer for batches: " + ", ".join(f"{n:03}" for n in unjudged))
    key = read_json(_key_path(paths, lang))
    by_run: dict[str, list[tuple[str, dict]]] = {}
    for num in numbers:
        for id_, scores in read_output(compare.out_path(num)).items():
            for letter, run in key[id_].items():
                by_run.setdefault(run, []).append((id_, scores[letter]))

    def mean(run: str, criteria: tuple[str, ...]) -> float:
        values = [score[c] for _, score in by_run[run] for c in criteria]
        return sum(values) / len(values)

    runs = sorted(by_run, key=lambda run: -mean(run, CRITERIA))
    lines = [
        f"# Пилот перевода: {lang}",
        "",
        "Судья оценивал версии вслепую, по шкале 1–5: `meaning` — значения и доли, `natural` — естественность языка, "
        "`similar` — пояснения к похожим словам, `variant` — вариант языка и обращение. "
        "`reviewer changed` — доля карточек прогона, в которых вычитчик что-то изменил.",
        "",
        "| run | words | " + " | ".join(CRITERIA) + " | mean | reviewer changed |",
        "|---|---|" + "---|" * (len(CRITERIA) + 2),
    ]
    for run in runs:
        cells = [run, str(len(by_run[run])), *(f"{mean(run, (c,)):.2f}" for c in CRITERIA), f"{mean(run, CRITERIA):.2f}"]
        lines.append("| " + " | ".join(cells) + f" | {_reviewer_changed(paths, lang, run)} |")
    for run in runs:
        ranked = sorted(by_run[run], key=lambda pair: sum(pair[1][c] for c in CRITERIA))  # stable: ties keep rank order
        lines += ["", f"## {run}", "", "Слабейшие:", "", *map(_word_line, ranked[:SHOWN])]
        lines += ["", "Сильнейшие:", "", *map(_word_line, ranked[::-1][:SHOWN])]
    path = compare.dir / "summary.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def _word_line(pair: tuple[str, dict]) -> str:
    id_, score = pair
    total = sum(score[c] for c in CRITERIA)
    return f"- {id_} — {total}/{len(CRITERIA) * max(SCORES)}: {' '.join(score['comment'].split())}"


def _reviewer_changed(paths: Paths, lang: str, run: str) -> str:
    """Share of the run's cards whose reviewed version differs from the translated one."""
    d = translation_dir(paths, lang, run)
    changed = total = 0
    for num in d.batch_numbers():
        translated, reviewed = d.out_path(num, ".json"), d.out_path(num)
        if translated.exists() and reviewed.exists():
            before = read_output(translated)
            for id_, tr in read_output(reviewed).items():
                total += 1
                changed += before.get(id_) != tr
    return f"{round(100 * changed / total)}%" if total else "—"

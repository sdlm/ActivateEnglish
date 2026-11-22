"""`uv run --project content content <step>`: the NGSL card pipeline (see the generation spec)."""

import argparse
import sys
from pathlib import Path

from .assemble import assemble
from .batches import card_batches
from .classify import classify_batches, merge_pos
from .files import ContentError
from .paths import DEFAULT_DATA, Paths
from .translate.pilot import check_judge_file, pilot_compare, pilot_summary
from .split.baseline import write_baseline
from .split.batches import SPLIT_BATCH, SPLIT_PILOT, split_batches
from .split.halves import HALVES, HIGH_MAX_RANK, read_halves
from .split.parts import PARTS
from .split.pilot import check_split_judge_file, split_compare, split_summary
from .split.validate import part_dir, part_of_file, validate_part_file, validate_part_lang
from .store import pending
from .translate.batches import TRANSLATE_BATCH, TRANSLATE_PILOT, stuck_path, translate_batches
from .translate.rules import LANGS, NEW_LANGS
from .translate.validate import is_translation_file, translation_dir, validate_translation_file, validate_translations
from .validate import file_card_count, validate_all, validate_file


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    if getattr(args, "run_name", None) and not getattr(args, "lang", None):
        parser.error("--run works only with --lang")
    try:
        return args.run(Paths(args.data), args)
    except (ContentError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="content", description="NGSL card generation pipeline")
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA, help="data directory (default: the repository's data/)")
    sub = parser.add_subparsers(required=True)

    sub.add_parser("classify-batches", help="step 1: NGSL in batches of 200").set_defaults(run=_classify_batches)

    p = sub.add_parser("merge-pos", help="step 3: pos.json and dropped.md")
    p.add_argument("--force", action="store_true", help="overwrite pos.json with its manual edits")
    p.set_defaults(run=_merge_pos)

    p = sub.add_parser("card-batches", help="step 4: card input batches of 25")
    choice = p.add_mutually_exclusive_group()
    choice.add_argument("--pilot", action="store_true", help="25 words spread over the frequency list")
    choice.add_argument("--ids", type=_id_list, help="comma-separated ids, even if their cards are valid")
    p.add_argument("--limit", type=int, help="at most this many batches")
    p.set_defaults(run=_card_batches)

    p = sub.add_parser("translate-batches", help=f"translation input batches of {TRANSLATE_BATCH} for one language")
    p.add_argument("--lang", required=True, help="one of " + ", ".join(NEW_LANGS))
    choice = p.add_mutually_exclusive_group()
    choice.add_argument("--pilot", action="store_true", help=f"{TRANSLATE_PILOT} words spread over the frequency list, into the pilot run --run")
    choice.add_argument("--ids", type=_id_list, help="comma-separated ids, even if their translations are valid")
    choice.add_argument("--limit", type=int, help="at most this many batches")
    p.add_argument("--run", dest="run_name", metavar="RUN", help="with --pilot: the name of the pilot run, e.g. opus-low-20")
    p.add_argument("--size", type=int, default=TRANSLATE_BATCH, help=f"words in a batch (default: {TRANSLATE_BATCH})")
    p.set_defaults(run=_translate_batches)

    p = sub.add_parser("pilot-compare", help="pilot: put the runs' translations side by side for the blind judge")
    p.add_argument("--lang", required=True, choices=NEW_LANGS)
    p.add_argument("--runs", required=True, type=_run_list, help="comma-separated pilot runs, e.g. opus-low-20,sonnet-low-20")
    p.set_defaults(run=_pilot_compare)

    p = sub.add_parser("pilot-summary", help="pilot: the judge's scores by run, or a check of one judge file")
    p.add_argument("--lang", required=True, choices=NEW_LANGS)
    p.add_argument("--file", type=Path, help="only check this judge answer or draft")
    p.set_defaults(run=_pilot_summary)

    p = sub.add_parser("split-batches", help=f"input batches of {SPLIT_BATCH} of one translation part for one language")
    _part_args(p)
    choice = p.add_mutually_exclusive_group()
    choice.add_argument("--pilot", action="store_true", help=f"{SPLIT_PILOT} words of the old baseline run, into the pilot run --run")
    choice.add_argument("--ids", type=_id_list, help="comma-separated ids, even if their translations are valid")
    choice.add_argument("--limit", type=int, help="at most this many batches")
    p.add_argument("--run", dest="run_name", metavar="RUN", help="with --pilot: the name of the pilot run, e.g. sonnet-medium-a")
    p.add_argument("--dict-run", metavar="RUN", help="sentences pilot: take the dictionary part from this dictionary pilot run")
    p.add_argument("--no-dict", action="store_true", help="sentences pilot: ask without the dictionary part")
    p.add_argument(
        "--half", choices=HALVES,
        help=f"only this frequency half: high (freqRank ≤ {HIGH_MAX_RANK}, Sonnet) or low (the rest, Opus)",
    )
    p.set_defaults(run=_split_batches)

    p = sub.add_parser("split-validate", help="check the latest translations of one part into one language")
    _part_args(p)
    p.add_argument("--run", dest="run_name", metavar="RUN", help="a pilot run instead of the real translations")
    p.set_defaults(run=_split_validate)

    p = sub.add_parser("split-baseline", help="pilot: the old baseline run cut into the dictionary and sentences parts")
    p.add_argument("--lang", required=True, choices=NEW_LANGS)
    p.set_defaults(run=_split_baseline)

    p = sub.add_parser("split-compare", help="pilot: put the runs of one part side by side for the blind judge")
    _part_args(p)
    p.add_argument("--round", required=True, metavar="NAME", help="the name of the comparison, e.g. 1")
    p.add_argument("--runs", required=True, type=_run_list, help="comma-separated pilot runs of the part")
    p.set_defaults(run=_split_compare)

    p = sub.add_parser("split-summary", help="pilot: the judge's scores of one part by run, or a check of one judge file")
    _part_args(p)
    p.add_argument("--round", required=True, metavar="NAME", help="the name of the comparison")
    p.add_argument("--file", type=Path, help="only check this judge answer or draft")
    p.set_defaults(run=_split_summary)

    p = sub.add_parser("validate", help="step 6: check cards, or the translations into one language")
    choice = p.add_mutually_exclusive_group()
    choice.add_argument("--file", type=Path, help="check one output file (cards or translations) instead of every latest card")
    choice.add_argument("--lang", choices=NEW_LANGS, help="check the latest reviewed translation of every word into this language")
    p.add_argument("--run", dest="run_name", metavar="RUN", help="with --lang: a pilot run instead of the real translations")
    p.set_defaults(run=_validate)

    sub.add_parser("assemble", help="step 7: data/words.json and data/words.i18n.json").set_defaults(run=_assemble)
    return parser


def _part_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--part", required=True, choices=PARTS)
    p.add_argument("--lang", required=True, choices=NEW_LANGS)


def _id_list(value: str) -> list[str]:
    ids = list(dict.fromkeys(x.strip().lower() for x in value.split(",") if x.strip()))
    if not ids:
        raise argparse.ArgumentTypeError("no ids given")
    return ids


def _run_list(value: str) -> list[str]:
    runs = list(dict.fromkeys(x.strip() for x in value.split(",") if x.strip()))  # run names are directory names: case stays
    if not runs:
        raise argparse.ArgumentTypeError("no runs given")
    return runs


def _classify_batches(paths: Paths, args) -> int:
    created = classify_batches(paths)
    print(f"{len(created)} batches in {paths.classify_dir}")
    return 0


def _merge_pos(paths: Paths, args) -> int:
    dropped = merge_pos(paths, force=args.force)
    print(f"dropped {dropped}; review {paths.dropped}")
    return 0


def _card_batches(paths: Paths, args) -> int:
    earlier = pending(paths)  # before this run adds new batches
    created = card_batches(paths, pilot=args.pilot, ids=args.ids, limit=args.limit)
    for path in created:
        print(path)
    print(f"{len(created)} new batches")
    if earlier:
        print("waiting for output (earlier batches): " + ", ".join(f"{n:03}" for n in earlier))
    if not (args.pilot or args.ids) and paths.stuck.exists():
        print(f"stuck words: {paths.stuck}")
    return 0


def _translate_batches(paths: Paths, args) -> int:
    d = translation_dir(paths, args.lang, args.run_name)
    waiting = {stage: d.missing(stage) for stage in d.stages}  # before this run adds new batches
    created = translate_batches(
        paths, args.lang, run=args.run_name, pilot=args.pilot, ids=args.ids, limit=args.limit, size=args.size
    )
    for path in created:
        print(path)
    print(f"{len(created)} new batches")
    for stage, label in zip(d.stages, ("translation", "review")):
        if waiting[stage]:
            print(f"waiting for {label}: " + ", ".join(f"{n:03}" for n in waiting[stage]))
    if not (args.pilot or args.ids) and stuck_path(d).exists():
        print(f"stuck words: {stuck_path(d)}")
    return 0


def _pilot_compare(paths: Paths, args) -> int:
    created = pilot_compare(paths, args.lang, args.runs)
    for path in created:
        print(path)
    print(f"{len(created)} batches to judge")
    return 0


def _pilot_summary(paths: Paths, args) -> int:
    if args.file:
        errors = check_judge_file(args.file)
        for error in errors:
            print(error)
        print(f"{len(errors)} errors in the judge file" if errors else "judge file ok")
        return 1 if errors else 0
    print(pilot_summary(paths, args.lang))
    return 0


def _split_batches(paths: Paths, args) -> int:
    d = part_dir(paths, args.part, args.lang, args.run_name)
    waiting = d.pending()  # before this run adds new batches
    created = split_batches(
        paths, args.part, args.lang, run=args.run_name, pilot=args.pilot, ids=args.ids, limit=args.limit,
        dict_run=args.dict_run, with_dict=not args.no_dict, half=args.half,
    )
    for path in created:
        print(path)
    print(f"{len(created)} new batches")
    if created:
        halves = read_halves(d)
        nums = sorted(int(p.name.split(".")[0]) for p in created)
        print("halves: " + ", ".join(f"{n:03} {halves[n]}" for n in nums))
    if waiting:
        print("waiting for translation: " + ", ".join(f"{n:03}" for n in waiting))
    if not (args.pilot or args.ids) and stuck_path(d).exists():
        print(f"stuck words: {stuck_path(d)}")
    return 0


def _split_validate(paths: Paths, args) -> int:
    result = validate_part_lang(paths, args.part, args.lang, args.run_name)
    report_path = part_dir(paths, args.part, args.lang, args.run_name).dir / "report.json"
    print(
        f"{result.valid} valid, {len(result.invalid)} invalid, {len(result.stale)} stale, "
        f"{result.missing} not translated; report: {report_path}"
    )
    for half, c in result.halves.items():
        print(f"{half}: {c['valid']} valid, {c['invalid']} invalid, {c['stale']} stale, {c['missing']} not translated")
    return 1 if result.invalid or result.stale else 0


def _split_baseline(paths: Paths, args) -> int:
    for path in write_baseline(paths, args.lang):
        print(path)
    return 0


def _split_compare(paths: Paths, args) -> int:
    created = split_compare(paths, args.part, args.lang, args.round, args.runs)
    for path in created:
        print(path)
    print(f"{len(created)} batches to judge")
    return 0


def _split_summary(paths: Paths, args) -> int:
    if args.file:
        errors = check_split_judge_file(args.part, args.file)
        for error in errors:
            print(error)
        print(f"{len(errors)} errors in the judge file" if errors else "judge file ok")
        return 1 if errors else 0
    print(split_summary(paths, args.part, args.lang, args.round))
    return 0


def _validate(paths: Paths, args) -> int:
    if args.lang:
        result = validate_translations(paths, args.lang, args.run_name)
        report_path = translation_dir(paths, args.lang, args.run_name).dir / "report.json"
        print(
            f"{result.valid} valid, {len(result.invalid)} invalid, {len(result.stale)} stale, "
            f"{result.missing} not translated; report: {report_path}"
        )
        return 1 if result.invalid or result.stale else 0
    if args.file:
        if part_of_file(paths, args.file):
            check_file = validate_part_file
        elif is_translation_file(paths, args.file):
            check_file = validate_translation_file
        else:
            check_file = validate_file
        report = check_file(paths, args.file)
        for id_, errors in report.items():
            print(f"{id_}:")
            for error in errors:
                print(f"  {error}")
        total = file_card_count(args.file)
        if total == 0:
            print("no cards in the file")
            return 1
        invalid = len({id_.lower() for id_ in report})  # a mis-cased key and its missing id are one card
        print(f"{invalid} of {total} cards invalid" if report else f"all {total} cards valid")
        return 1 if report else 0
    checked, report = validate_all(paths)
    print(f"{checked - len(report)} valid, {len(report)} invalid; report: {paths.report}")
    return 1 if report else 0


def _assemble(paths: Paths, args) -> int:
    result = assemble(paths)
    print(f"{result.count} words in {paths.words}")
    if any(result.missing.values()):
        print(f"{paths.words_i18n}: " + ", ".join(f"{lang} missing {n}" for lang, n in result.missing.items()))
    else:
        print(f"{paths.words_i18n}: all {len(LANGS)} languages")
    return 0

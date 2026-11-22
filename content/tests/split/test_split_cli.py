import pytest
from helpers import make_card, make_data, make_translation, names, write_batch, write_translation_batch
from split_helpers import part_answer, write_part_batch

from content.cli import main
from content.dictionary import DictWord
from content.files import read_json, write_json
from content.split.batches import BASELINE_RUN
from content.split.parts import dict_item, sentences_item
from content.split.pilot import CRITERIA
from content.split.validate import part_dir, part_items
from content.translate.rules import translation_item
from content.translate.validate import translation_dir


def run(tmp_path, *args):
    return main(["--data", str(tmp_path), *args])


def setup(tmp_path, n=3):
    words = names(n)
    paths = make_data(tmp_path, [(w, "noun") for w in words])
    write_batch(paths, 1, {w: make_card(w) for w in words})
    return paths, words


def setup_baseline(tmp_path, n=45):
    paths, words = setup(tmp_path, n)
    items = [translation_item(DictWord(w, "noun", "A1", i + 1), make_card(w)) for i, w in enumerate(words)]
    write_translation_batch(
        translation_dir(paths, "es", BASELINE_RUN), 1, items, None, {w: make_translation("es") for w in words}
    )
    return paths, words


def test_split_batches_prints_batches_and_waiting(tmp_path, capsys):
    paths, words = setup(tmp_path)
    assert run(tmp_path, "split-batches", "--part", "dict", "--lang", "es", "--limit", "1") == 0
    d = part_dir(paths, "dict", "es")
    out = capsys.readouterr().out
    assert f"{d.in_path(1)}\n1 new batches\n" in out
    assert "waiting" not in out
    assert read_json(d.in_path(1))[0]["word"] == words[0]


def test_split_batches_half_prints_halves(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr("content.split.halves.HIGH_MAX_RANK", 1)
    paths, words = setup(tmp_path)
    assert run(tmp_path, "split-batches", "--part", "dict", "--lang", "es", "--half", "low") == 0
    d = part_dir(paths, "dict", "es")
    assert f"{d.in_path(1)}\n1 new batches\nhalves: 001 low\n" in capsys.readouterr().out
    assert [item["word"] for item in read_json(d.in_path(1))] == words[1:]


def test_split_batches_half_must_be_known(tmp_path, capsys):
    setup(tmp_path)
    with pytest.raises(SystemExit) as e:
        run(tmp_path, "split-batches", "--part", "dict", "--lang", "es", "--half", "mid")
    assert e.value.code == 2


def test_split_batches_waits_for_earlier_batches(tmp_path, capsys):
    paths, words = setup(tmp_path)
    assert run(tmp_path, "split-batches", "--part", "dict", "--lang", "es") == 0
    capsys.readouterr()
    assert run(tmp_path, "split-batches", "--part", "dict", "--lang", "es") == 0
    out = capsys.readouterr().out
    assert "0 new batches" in out
    assert "waiting for translation: 001" in out


def test_split_batches_prints_stuck_path(tmp_path, capsys):
    paths, words = setup(tmp_path, 1)
    d = part_dir(paths, "dict", "es")
    bad = {"translations": []}
    for num in (1, 2, 3):
        write_part_batch(d, num, [part_items(paths, "dict", "es")[words[0]]], {words[0]: bad})
    assert run(tmp_path, "split-batches", "--part", "dict", "--lang", "es") == 0
    assert f"stuck words: {d.dir / 'stuck.md'}" in capsys.readouterr().out


def test_split_batches_errors_go_to_stderr(tmp_path, capsys):
    setup(tmp_path)
    code = run(tmp_path, "split-batches", "--part", "sentences", "--lang", "es", "--pilot", "--run", "r1")
    assert code == 1
    assert "--part sentences --pilot needs --dict-run or --no-dict" in capsys.readouterr().err
    assert run(tmp_path, "split-batches", "--part", "dict", "--lang", "es", "--no-dict") == 1
    assert "--no-dict works only with --part sentences --pilot" in capsys.readouterr().err


def test_split_batches_pilot_without_dict(tmp_path, capsys):
    paths, words = setup_baseline(tmp_path)
    args = ("split-batches", "--part", "sentences", "--lang", "es", "--pilot", "--run", "r1", "--no-dict")
    assert run(tmp_path, *args) == 0
    d = part_dir(paths, "sentences", "es", "r1")
    assert "2 new batches" in capsys.readouterr().out
    assert "translations" not in read_json(d.in_path(1))[0]


@pytest.mark.parametrize("args", [["--part", "other", "--lang", "es"], ["--part", "dict", "--lang", "en"], ["--lang", "es"]])
def test_split_commands_need_part_and_new_lang(tmp_path, capsys, args):
    with pytest.raises(SystemExit) as e:
        run(tmp_path, "split-batches", *args)
    assert e.value.code == 2


def test_split_validate_counts_and_fails(tmp_path, capsys):
    paths, words = setup(tmp_path)
    d = part_dir(paths, "dict", "es")
    items = part_items(paths, "dict", "es")
    write_part_batch(d, 1, [items[w] for w in words[:2]], {words[0]: part_answer("dict"), words[1]: {"translations": []}})
    code = run(tmp_path, "split-validate", "--part", "dict", "--lang", "es")
    assert code == 1
    assert f"1 valid, 1 invalid, 0 stale, 1 not translated; report: {d.dir / 'report.json'}" in capsys.readouterr().out
    assert set(read_json(d.dir / "report.json")["invalid"]) == {words[1]}


def test_split_validate_prints_halves(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr("content.split.halves.HIGH_MAX_RANK", 1)
    paths, words = setup(tmp_path)
    d = part_dir(paths, "dict", "es")
    items = part_items(paths, "dict", "es")
    write_part_batch(d, 1, [items[w] for w in words[:2]], {words[0]: part_answer("dict"), words[1]: {"translations": []}})
    run(tmp_path, "split-validate", "--part", "dict", "--lang", "es")
    out = capsys.readouterr().out
    assert "high: 1 valid, 0 invalid, 0 stale, 0 not translated\n" in out
    assert "low: 0 valid, 1 invalid, 0 stale, 1 not translated\n" in out


def test_split_validate_ok_and_run(tmp_path, capsys):
    paths, words = setup(tmp_path, 1)
    d = part_dir(paths, "dict", "es", "r1")
    write_part_batch(d, 1, [part_items(paths, "dict", "es")[words[0]]], {words[0]: part_answer("dict")})
    assert run(tmp_path, "split-validate", "--part", "dict", "--lang", "es", "--run", "r1") == 0
    assert f"1 valid, 0 invalid, 0 stale, 0 not translated; report: {d.dir / 'report.json'}" in capsys.readouterr().out


def test_split_validate_stale_fails(tmp_path, capsys):
    paths, words = setup(tmp_path, 1)
    d = part_dir(paths, "dict", "es")
    stale_item = {**part_items(paths, "dict", "es")[words[0]], "source": "old"}
    write_part_batch(d, 1, [stale_item], {words[0]: part_answer("dict")})
    assert run(tmp_path, "split-validate", "--part", "dict", "--lang", "es") == 1
    assert "0 valid, 0 invalid, 1 stale" in capsys.readouterr().out


def test_split_baseline_prints_batches(tmp_path, capsys):
    paths, words = setup_baseline(tmp_path)
    assert run(tmp_path, "split-baseline", "--lang", "es") == 0
    out = capsys.readouterr().out.splitlines()
    dict_d, sent_d = (part_dir(paths, p, "es", BASELINE_RUN) for p in ("dict", "sentences"))
    assert out[:4] == [str(p) for p in (dict_d.in_path(1), dict_d.in_path(2), sent_d.in_path(1), sent_d.in_path(2))]
    assert run(tmp_path, "split-baseline", "--lang", "es") == 1  # the run exists
    assert "already exists" in capsys.readouterr().err


def judged_setup(tmp_path):
    words = names(2)
    paths = make_data(tmp_path, [(w, "noun") for w in words])
    write_batch(paths, 1, {w: make_card(w) for w in words})
    ds = [DictWord(w, "noun", "A1", i + 1) for i, w in enumerate(words)]
    for name in ("r1", "r2"):
        answers = {w: part_answer("dict") for w in words}
        if name == "r2":
            for a in answers.values():
                a["translations"] = [{"text": "morada", "share": 100}]
        write_part_batch(part_dir(paths, "dict", "es", name), 1, [dict_item(d, make_card(d.word)) for d in ds], answers)
    return paths, words


def test_split_compare_prints_batches(tmp_path, capsys):
    paths, words = judged_setup(tmp_path)
    args = ("split-compare", "--part", "dict", "--lang", "es", "--round", "r", "--runs", "r1,r2,r1")
    assert run(tmp_path, *args) == 0
    out = capsys.readouterr().out
    assert f"{paths.split_compare_dir('dict', 'r', 'es') / '001.in.json'}\n1 batches to judge\n" in out
    assert run(tmp_path, *args) == 1
    assert "already exists" in capsys.readouterr().err


def test_split_summary_checks_judge_file_and_writes_summary(tmp_path, capsys):
    paths, words = judged_setup(tmp_path)
    run(tmp_path, "split-compare", "--part", "dict", "--lang", "es", "--round", "r", "--runs", "r1,r2")
    compare = paths.split_compare_dir("dict", "r", "es")
    key = read_json(compare / "key.json")
    answer = {
        id_: {l: {**dict.fromkeys(CRITERIA["dict"], 5 if r == "r1" else 3), "comment": "ok"} for l, r in letters.items()}
        for id_, letters in key.items()
    }
    draft = compare / "001.draft.json"
    write_json(draft, answer)
    capsys.readouterr()
    args = ("split-summary", "--part", "dict", "--lang", "es", "--round", "r")
    assert run(tmp_path, *args, "--file", str(draft)) == 0
    assert capsys.readouterr().out == "judge file ok\n"
    del answer[words[0]]
    write_json(draft, answer)
    assert run(tmp_path, *args, "--file", str(draft)) == 1
    out = capsys.readouterr().out
    assert f"{words[0]}: missing from the output\n1 errors in the judge file\n" in out
    assert run(tmp_path, *args) == 1  # not judged yet
    assert "no valid judge answer" in capsys.readouterr().err
    write_json(compare / "001.json", {**answer, words[0]: {l: {**dict.fromkeys(CRITERIA["dict"], 4), "comment": "ok"} for l in "AB"}})
    assert run(tmp_path, *args) == 0
    assert str(compare / "summary.md") in capsys.readouterr().out


def test_validate_file_routes_split_drafts(tmp_path, capsys):
    paths, words = setup(tmp_path, 2)
    d = part_dir(paths, "sentences", "es", "r1")
    items = [sentences_item(DictWord(w, "noun", "A1", i + 1), make_card(w), None) for i, w in enumerate(words)]
    good = part_answer("sentences")
    write_part_batch(d, 1, items, None)
    draft = d.dir / "001.draft.json"
    write_json(draft, {words[0]: good, words[1]: {**good, "translations": [{"text": "x", "share": 100}]}})
    assert run(tmp_path, "validate", "--file", str(draft)) == 1
    out = capsys.readouterr().out
    assert f"{words[1]}:\n" in out and "unexpected translations" in out
    assert "1 of 2 cards invalid" in out
    write_json(draft, {words[0]: good, words[1]: good})
    assert run(tmp_path, "validate", "--file", str(draft)) == 0
    assert "all 2 cards valid" in capsys.readouterr().out


def test_validate_file_keeps_old_route(tmp_path, capsys):
    paths, words = setup(tmp_path, 2)
    d = translation_dir(paths, "es", "r1")
    items = [translation_item(DictWord(w, "noun", "A1", i + 1), make_card(w)) for i, w in enumerate(words)]
    write_translation_batch(d, 1, items, None, None)
    draft = d.dir / "001.draft.json"
    write_json(draft, {w: make_translation("es") for w in words})
    assert run(tmp_path, "validate", "--file", str(draft)) == 0
    assert "all 2 cards valid" in capsys.readouterr().out
    # a sentences-only answer is not a whole old translation: the old validator rejects it
    write_json(draft, {words[0]: part_answer("sentences"), words[1]: make_translation("es")})
    assert run(tmp_path, "validate", "--file", str(draft)) == 1
    assert "1 of 2 cards invalid" in capsys.readouterr().out

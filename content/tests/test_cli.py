import pytest
from helpers import make_card, make_csv, make_data, make_translation, names, write_batch, write_translation_batch

from content.cli import main
from content.dictionary import POS, TOP_DROPPED, DictWord
from content.files import read_json, write_json
from content.translate.rules import translation_item
from content.translate.validate import translation_dir


def test_validate_file_prints_errors_and_fails(tmp_path, capsys):
    a, b = names(2)
    paths = make_data(tmp_path, [(a, "noun"), (b, "noun")])
    bad = make_card(a)
    bad["cloze"].pop()
    write_batch(paths, 1, {a: bad, b: make_card(b)})
    code = main(["--data", str(tmp_path), "validate", "--file", str(paths.cards_dir / "001.json")])
    out = capsys.readouterr().out
    assert code == 1
    assert f"{a}:\n  cloze: 9 sentences, need exactly 10\n" in out
    assert "1 of 2 cards invalid" in out


def test_validate_file_passes(tmp_path, capsys):
    a = names(1)[0]
    paths = make_data(tmp_path, [(a, "noun")])
    write_batch(paths, 1, {a: make_card(a)})
    assert main(["--data", str(tmp_path), "validate", "--file", str(paths.cards_dir / "001.json")]) == 0
    assert "all 1 cards valid" in capsys.readouterr().out


def test_content_errors_go_to_stderr(tmp_path, capsys):
    make_csv(tmp_path, ["house"])
    assert main(["--data", str(tmp_path), "card-batches"]) == 1
    assert "run merge-pos first" in capsys.readouterr().err


def test_pipeline_end_to_end(tmp_path, capsys):
    words = names(21)
    lemmas = ["the", *words]
    paths = make_csv(tmp_path, lemmas, first_rank=TOP_DROPPED + 1)
    pos = {"the": None, **{w: POS[i % len(POS)] for i, w in enumerate(words)}}

    def run(*args):
        return main(["--data", str(tmp_path), *args])

    assert run("classify-batches") == 0
    write_json(paths.classify_dir / "001.out.json", [
        {"lemma": x, "pos": pos[x], "doubt": False, "reason": "article" if pos[x] is None else ""} for x in lemmas
    ])
    assert run("merge-pos") == 0
    assert run("card-batches") == 0
    for in_file in sorted(paths.cards_dir.glob("*.in.json")):
        batch = read_json(in_file)
        write_json(in_file.with_name(in_file.name.replace(".in", "")), {item["word"]: make_card(item["word"]) for item in batch})
    assert run("validate", "--file", str(paths.cards_dir / "001.json")) == 0
    assert run("validate") == 0
    assert run("card-batches") == 0
    assert run("assemble") == 0
    assert [r["id"] for r in read_json(paths.words)] == words
    out = capsys.readouterr().out
    assert "21 valid, 0 invalid" in out
    assert "0 new batches" in out
    assert "21 words in" in out


@pytest.mark.parametrize("value", [",", ""])
def test_empty_ids_is_a_usage_error(tmp_path, capsys, value):
    make_data(tmp_path, [(names(1)[0], "noun")])
    with pytest.raises(SystemExit) as e:
        main(["--data", str(tmp_path), "card-batches", "--ids", value])
    assert e.value.code == 2
    assert "no ids given" in capsys.readouterr().err


def test_ids_are_deduplicated_in_order(tmp_path, capsys):
    a, b = names(2)
    paths = make_data(tmp_path, [(a, "noun"), (b, "noun")])
    assert main(["--data", str(tmp_path), "card-batches", "--ids", f"{b},{a},{b}"]) == 0
    assert [x["word"] for x in read_json(paths.cards_dir / "001.in.json")] == [b, a]


def test_waiting_line_lists_only_earlier_batches(tmp_path, capsys):
    a, b = names(2)
    paths = make_data(tmp_path, [(a, "noun"), (b, "noun")])
    write_batch(paths, 5, None, [a])
    assert main(["--data", str(tmp_path), "card-batches"]) == 0
    out = capsys.readouterr().out
    assert "1 new batches" in out
    assert "waiting for output (earlier batches): 005\n" in out
    assert "006" not in out.split("waiting for output")[1]


def test_no_waiting_line_when_only_new_batches(tmp_path, capsys):
    paths = make_data(tmp_path, [(names(1)[0], "noun")])
    assert main(["--data", str(tmp_path), "card-batches"]) == 0
    assert "waiting for output" not in capsys.readouterr().out


def test_stuck_line_only_in_default_mode(tmp_path, capsys):
    a, b = names(2)
    paths = make_data(tmp_path, [(a, "noun"), (b, "noun")])
    paths.stuck.parent.mkdir(parents=True, exist_ok=True)
    paths.stuck.write_text("old\n", encoding="utf-8")
    assert main(["--data", str(tmp_path), "card-batches", "--ids", a]) == 0
    assert "stuck words" not in capsys.readouterr().out


def test_os_errors_go_to_stderr(tmp_path, capsys):
    make_data(tmp_path, [(names(1)[0], "noun")])
    assert main(["--data", str(tmp_path), "validate", "--file", str(tmp_path)]) == 1
    assert capsys.readouterr().err.startswith("error: ")


def test_validate_file_with_no_cards_fails(tmp_path, capsys):
    a = names(1)[0]
    paths = make_data(tmp_path, [(a, "noun")])
    paths.cards_dir.mkdir(parents=True)
    (paths.cards_dir / "001.json").write_text("{}", encoding="utf-8")
    assert main(["--data", str(tmp_path), "validate", "--file", str(paths.cards_dir / "001.json")]) == 1
    assert "no cards in the file" in capsys.readouterr().out


def test_ids_are_deduplicated_after_lower_casing(tmp_path):
    a, b = names(2)
    paths = make_data(tmp_path, [(a, "noun"), (b, "noun")])
    assert main(["--data", str(tmp_path), "card-batches", "--ids", f"{a},{a.upper()}"]) == 0
    assert [x["word"] for x in read_json(paths.cards_dir / "001.in.json")] == [a]


def test_validate_file_counts_upper_case_key_as_one_card(tmp_path, capsys):
    a, b = names(2)
    paths = make_data(tmp_path, [(a, "noun"), (b, "noun")])
    write_batch(paths, 1, {a: make_card(a), b.upper(): make_card(b)}, words=[a, b])
    assert main(["--data", str(tmp_path), "validate", "--file", str(paths.cards_dir / "001.json")]) == 1
    assert "1 of 2 cards invalid" in capsys.readouterr().out


def test_validate_file_detects_translation(tmp_path, capsys):
    a = names(1)[0]
    paths = make_data(tmp_path, [(a, "noun")])
    write_batch(paths, 1, {a: make_card(a)})
    d = translation_dir(paths, "hi")
    write_translation_batch(d, 1, [translation_item(DictWord(a, "noun", "A1", 1), make_card(a))], None, None)
    write_json(d.dir / "001.draft.json", {a: make_translation("hi")})
    assert main(["--data", str(tmp_path), "validate", "--file", str(d.dir / "001.draft.json")]) == 0
    assert "all 1 cards valid" in capsys.readouterr().out


def test_validate_file_prints_translation_errors(tmp_path, capsys):
    a = names(1)[0]
    paths = make_data(tmp_path, [(a, "noun")])
    write_batch(paths, 1, {a: make_card(a)})
    d = translation_dir(paths, "hi")
    write_translation_batch(d, 1, [translation_item(DictWord(a, "noun", "A1", 1), make_card(a))], None, None)
    write_json(d.dir / "001.draft.json", {a: make_translation("es")})
    assert main(["--data", str(tmp_path), "validate", "--file", str(d.dir / "001.draft.json")]) == 1
    out = capsys.readouterr().out
    assert "  examples[0]: no Devanagari; write in hi\n" in out and "1 of 1 cards invalid" in out


def test_validate_lang_fails_on_stale(tmp_path, capsys):
    a = names(1)[0]
    paths = make_data(tmp_path, [(a, "noun")])
    write_batch(paths, 1, {a: make_card(a)})
    d = translation_dir(paths, "es")
    item = {**translation_item(DictWord(a, "noun", "A1", 1), make_card(a)), "source": "old"}
    write_translation_batch(d, 1, [item], None, {a: make_translation()})
    assert main(["--data", str(tmp_path), "validate", "--lang", "es"]) == 1
    out = capsys.readouterr().out
    assert f"0 valid, 0 invalid, 1 stale, 0 not translated; report: {d.dir / 'report.json'}" in out


def test_validate_lang_passes_when_all_translated(tmp_path, capsys):
    a = names(1)[0]
    paths = make_data(tmp_path, [(a, "noun")])
    write_batch(paths, 1, {a: make_card(a)})
    d = translation_dir(paths, "es")
    write_translation_batch(d, 1, [translation_item(DictWord(a, "noun", "A1", 1), make_card(a))], None, {a: make_translation()})
    assert main(["--data", str(tmp_path), "validate", "--lang", "es"]) == 0
    assert "1 valid, 0 invalid, 0 stale, 0 not translated" in capsys.readouterr().out


@pytest.mark.parametrize("argv", [
    ["validate", "--file", "x.json", "--lang", "es"],
    ["validate", "--run", "r1"],
    ["validate", "--lang", "ru"],
])
def test_validate_flag_conflicts_are_usage_errors(tmp_path, argv):
    with pytest.raises(SystemExit):
        main(["--data", str(tmp_path), *argv])


def test_translate_batches_prints_new_and_waiting(tmp_path, capsys):
    a, b = names(2)
    paths = make_data(tmp_path, [(a, "noun"), (b, "noun")])
    write_batch(paths, 1, {a: make_card(a), b: make_card(b)})
    d = translation_dir(paths, "es")
    assert main(["--data", str(tmp_path), "translate-batches", "--lang", "es", "--size", "1"]) == 0
    out = capsys.readouterr().out
    assert f"{d.in_path(1)}\n{d.in_path(2)}\n2 new batches\n" in out and "waiting" not in out
    write_json(d.out_path(2, ".json"), {b: make_translation()})
    assert main(["--data", str(tmp_path), "translate-batches", "--lang", "es"]) == 0
    out = capsys.readouterr().out
    assert "0 new batches\nwaiting for translation: 001\nwaiting for review: 002\n" in out


def test_translate_batches_pilot_run_and_stuck_line(tmp_path, capsys):
    a = names(1)[0]
    paths = make_data(tmp_path, [(a, "noun")])
    write_batch(paths, 1, {a: make_card(a)})
    assert main(["--data", str(tmp_path), "translate-batches", "--lang", "hi", "--pilot", "--run", "r1"]) == 0
    assert str(paths.pilot_root / "r1" / "hi" / "001.in.json") in capsys.readouterr().out
    d = translation_dir(paths, "es")
    item = translation_item(DictWord(a, "noun", "A1", 1), make_card(a))
    for n in (1, 2, 3):
        write_translation_batch(d, n, [item], None, {a: {}})
    assert main(["--data", str(tmp_path), "translate-batches", "--lang", "es"]) == 0
    assert f"stuck words: {d.dir / 'stuck.md'}" in capsys.readouterr().out


def test_translate_batches_unknown_language(tmp_path, capsys):
    a = names(1)[0]
    make_data(tmp_path, [(a, "noun")])
    assert main(["--data", str(tmp_path), "translate-batches", "--lang", "ru"]) == 1
    assert "'ru' is not one of hi, id, es, pt, vi, tr" in capsys.readouterr().err


def test_assemble_reports_languages(tmp_path, capsys):
    words = names(21)
    paths = make_data(tmp_path, [(w, POS[i % len(POS)]) for i, w in enumerate(words)])
    write_batch(paths, 1, {w: make_card(w) for w in words})
    assert main(["--data", str(tmp_path), "assemble"]) == 0
    out = capsys.readouterr().out
    assert f"21 words in {paths.words}\n" in out
    assert f"{paths.words_i18n}: hi missing 21, id missing 21, es missing 21, pt missing 21, vi missing 21, tr missing 21\n" in out
    for lang in ("hi", "id", "es", "pt", "vi", "tr"):
        items = [translation_item(DictWord(w, POS[i % len(POS)], "A1", i + 1), make_card(w)) for i, w in enumerate(words)]
        write_translation_batch(translation_dir(paths, lang), 1, items, None, {w: make_translation(lang) for w in words})
    assert main(["--data", str(tmp_path), "assemble"]) == 0
    assert f"{paths.words_i18n}: all 7 languages\n" in capsys.readouterr().out

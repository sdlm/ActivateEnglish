import pytest
from helpers import make_card, make_data, make_translation, names, write_batch, write_translation_batch

from content.cli import main
from content.dictionary import DictWord
from content.files import ContentError, read_json, write_json
from content.translate.pilot import CRITERIA, check_judge_file, pilot_compare, pilot_summary
from content.translate.rules import translation_item
from content.translate.validate import translation_dir


def version(run):
    tr = make_translation()
    if run == "r2":
        tr["translations"] = [{"text": "morada", "share": 100}]
    return tr


def setup(tmp_path, r2_words=2):
    """Two words with cards; reviewed es translations in runs r1 (both words) and r2 (the first r2_words)."""
    words = names(2)
    paths = make_data(tmp_path, [(w, "noun") for w in words])
    write_batch(paths, 1, {w: make_card(w) for w in words})
    items = [translation_item(DictWord(w, "noun", "A1", i + 1), make_card(w)) for i, w in enumerate(words)]
    for run, n in (("r1", 2), ("r2", r2_words)):
        d = translation_dir(paths, "es", run)
        translated = {w: make_translation() for w in words[:n]}
        write_translation_batch(d, 1, items[:n], translated, {w: version(run) for w in words[:n]})
    return paths, words


def judge(paths, scores: dict[str, int]) -> dict:
    """An answer for compare batch 001 giving every card of a run the same score on every criterion."""
    key = read_json(paths.compare_dir("es") / "key.json")
    return {
        id_: {letter: {**dict.fromkeys(CRITERIA, scores[run]), "comment": f"comment on {run}"} for letter, run in letters.items()}
        for id_, letters in key.items()
    }


def test_compare_hides_runs_behind_letters(tmp_path):
    paths, words = setup(tmp_path)
    [created] = pilot_compare(paths, "es", ["r1", "r2"])
    assert created == paths.compare_dir("es") / "001.in.json"
    key = read_json(paths.compare_dir("es") / "key.json")
    items = read_json(created)
    assert [i["word"] for i in items] == words
    for item in items:
        assert set(item) == {"word", "english", "versions"} and set(item["versions"]) == {"A", "B"}
        for letter, tr in item["versions"].items():
            assert tr == version(key[item["word"]][letter])
        assert "source" not in item["english"] and item["english"]["cloze"][0] == f"Sentence 0 with {{{{{item['word']}}}}}."
        assert "Пример" not in str(item) and "r1" not in str(item) and "r2" not in str(item)


def test_letters_are_shuffled_per_word_and_repeatable(tmp_path):
    words = names(40)
    paths = make_data(tmp_path, [(w, "noun") for w in words])
    write_batch(paths, 1, {w: make_card(w) for w in words})
    items = [translation_item(DictWord(w, "noun", "A1", i + 1), make_card(w)) for i, w in enumerate(words)]
    for run in ("r1", "r2"):
        write_translation_batch(translation_dir(paths, "es", run), 1, items, None, {w: version(run) for w in words})
    created = pilot_compare(paths, "es", ["r1", "r2"])
    assert [len(read_json(p)) for p in created] == [10, 10, 10, 10]
    key = read_json(paths.compare_dir("es") / "key.json")
    assert {k["A"] for k in key.values()} == {"r1", "r2"}
    import shutil

    shutil.rmtree(paths.compare_dir("es"))
    pilot_compare(paths, "es", ["r1", "r2"])
    assert read_json(paths.compare_dir("es") / "key.json") == key


def test_compare_skips_words_missing_in_a_run(tmp_path):
    paths, words = setup(tmp_path, r2_words=1)
    [created] = pilot_compare(paths, "es", ["r1", "r2"])
    assert [i["word"] for i in read_json(created)] == [words[0]]


def test_compare_refuses_existing_dir(tmp_path):
    paths, words = setup(tmp_path)
    pilot_compare(paths, "es", ["r1", "r2"])
    with pytest.raises(ContentError, match="already exists; delete it to compare again"):
        pilot_compare(paths, "es", ["r1", "r2"])


def test_compare_needs_two_runs_with_common_words(tmp_path):
    paths, words = setup(tmp_path)
    with pytest.raises(ContentError, match="--runs: need at least two different runs"):
        pilot_compare(paths, "es", ["r1", "r1"])
    with pytest.raises(ContentError, match="no word has a valid reviewed translation in every run"):
        pilot_compare(paths, "es", ["r1", "nosuch"])
    assert not paths.compare_dir("es").exists()


def test_judge_file_errors(tmp_path):
    paths, words = setup(tmp_path)
    pilot_compare(paths, "es", ["r1", "r2"])
    answer = judge(paths, {"r1": 4, "r2": 5})
    file = paths.compare_dir("es") / "001.draft.json"
    write_json(file, answer)
    assert check_judge_file(file) == []
    answer["wordaa"]["B"]["meaning"] = 6
    del answer["wordaa"]["A"]
    answer["wordab"]["A"]["comment"] = " "
    answer["wordab"]["C"] = answer["wordab"]["B"]
    answer["other"] = {}
    write_json(file, answer)
    assert check_judge_file(file) == [
        "wordaa: missing A",
        "wordaa: B.meaning must be an integer 1–5",
        "wordab: A.comment must be a non-empty string",
        "wordab: unexpected C",
        "other: not in the input batch",
    ]
    write_json(file, {"wordaa": answer["wordaa"]})
    assert "wordab: missing from the output" in check_judge_file(file)


def test_summary_ranks_runs(tmp_path):
    paths, words = setup(tmp_path)
    pilot_compare(paths, "es", ["r1", "r2"])
    with pytest.raises(ContentError, match="no valid judge answer for batches: 001"):
        pilot_summary(paths, "es")
    write_json(paths.compare_dir("es") / "001.json", judge(paths, {"r1": 3, "r2": 5}))
    summary = pilot_summary(paths, "es")
    assert summary == paths.compare_dir("es") / "summary.md"
    lines = summary.read_text(encoding="utf-8").splitlines()
    header = next(i for i, line in enumerate(lines) if line.startswith("| run "))
    assert lines[header] == "| run | words | meaning | natural | similar | variant | mean | reviewer changed |"
    assert lines[header + 2] == "| r2 | 2 | 5.00 | 5.00 | 5.00 | 5.00 | 5.00 | 100% |"
    assert lines[header + 3] == "| r1 | 2 | 3.00 | 3.00 | 3.00 | 3.00 | 3.00 | 0% |"
    assert "- wordaa — 12/20: comment on r1" in lines and "- wordab — 20/20: comment on r2" in lines


def test_cli_compare_check_and_summary(tmp_path, capsys):
    paths, words = setup(tmp_path)
    assert main(["--data", str(tmp_path), "pilot-compare", "--lang", "es", "--runs", "r1,r2"]) == 0
    assert f"{paths.compare_dir('es') / '001.in.json'}\n1 batches to judge\n" in capsys.readouterr().out
    draft = paths.compare_dir("es") / "001.draft.json"
    answer = judge(paths, {"r1": 3, "r2": 5})
    write_json(draft, {**answer, "wordaa": {}})
    assert main(["--data", str(tmp_path), "pilot-summary", "--lang", "es", "--file", str(draft)]) == 1
    assert "wordaa: missing A\nwordaa: missing B\n2 errors in the judge file\n" in capsys.readouterr().out
    write_json(draft, answer)
    assert main(["--data", str(tmp_path), "pilot-summary", "--lang", "es", "--file", str(draft)]) == 0
    assert "judge file ok" in capsys.readouterr().out
    draft.rename(paths.compare_dir("es") / "001.json")
    assert main(["--data", str(tmp_path), "pilot-summary", "--lang", "es"]) == 0
    assert str(paths.compare_dir("es") / "summary.md") in capsys.readouterr().out

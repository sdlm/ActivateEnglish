import shutil

import pytest
from helpers import make_card, make_data, make_translation, names, write_batch
from split_helpers import part_answer, write_part_batch

from content.dictionary import DictWord
from content.files import ContentError, read_json, write_json
from content.split.parts import dict_item, sentences_item
from content.split.pilot import (
    COMPARE_BATCH,
    CRITERIA,
    MAX_VERSIONS,
    check_split_judge_file,
    split_compare,
    split_summary,
)
from content.split.validate import part_dir


def dict_answer(run):
    tr = part_answer("dict")
    if run == "r2":
        tr["translations"] = [{"text": "morada", "share": 100}]
    return tr


def sentences_answer(run):
    tr = part_answer("sentences")
    if run == "r2":
        tr["examples"] = list(reversed(tr["examples"]))
    return tr


def setup(tmp_path, part="dict", n=2, r2_words=None, runs=("r1", "r2")):
    """Words with cards; valid `part` translations into es in every run (run r2 only for its first r2_words words)."""
    words = names(n)
    paths = make_data(tmp_path, [(w, "noun") for w in words])
    write_batch(paths, 1, {w: make_card(w) for w in words})
    for run in runs:
        k = r2_words if run == "r2" and r2_words is not None else n
        ws = words[:k]
        ds = [DictWord(w, "noun", "A1", i + 1) for i, w in enumerate(ws)]
        if part == "dict":
            items = [dict_item(d, make_card(d.word)) for d in ds]
            answers = {w: dict_answer(run) for w in ws}
        else:
            translations = None if run == "r2" else make_translation()["translations"]  # r2 is a --no-dict run
            items = [sentences_item(d, make_card(d.word), translations) for d in ds]
            answers = {w: sentences_answer(run) for w in ws}
        write_part_batch(part_dir(paths, part, "es", run), 1, items, answers)
    return paths, words


def judge(paths, part, scores, round_="r"):
    """An answer for compare batch 001 giving every version of a run the same score on every criterion."""
    key = read_json(paths.split_compare_dir(part, round_, "es") / "key.json")
    return {
        id_: {
            letter: {**dict.fromkeys(CRITERIA[part], scores[run]), "comment": f"comment on {run}"}
            for letter, run in letters.items()
        }
        for id_, letters in key.items()
    }


def test_compare_hides_runs(tmp_path):
    paths, words = setup(tmp_path)
    [created] = split_compare(paths, "dict", "es", "r", ["r1", "r2"])
    assert created == paths.split_compare_dir("dict", "r", "es") / "001.in.json"
    key = read_json(paths.split_compare_dir("dict", "r", "es") / "key.json")
    items = read_json(created)
    assert [i["word"] for i in items] == words
    for item in items:
        assert set(item) == {"word", "english", "versions"} and set(item["versions"]) == {"A", "B"}
        for letter, tr in item["versions"].items():
            assert tr == dict_answer(key[item["word"]][letter])
        assert "source" not in item["english"] and "translations" not in item["english"]
        assert item["english"]["cloze"][0] == f"Sentence 0 with {{{{{item['word']}}}}}."
        text = str(items)
        assert "r1" not in text and "r2" not in text and not any("а" <= ch.lower() <= "я" for ch in text)
    assert {k["A"] for k in key.values()} <= {"r1", "r2"}


def test_sentences_versions_show_their_translations(tmp_path):
    paths, words = setup(tmp_path, "sentences")
    [created] = split_compare(paths, "sentences", "es", "r", ["r1", "r2"])
    key = read_json(paths.split_compare_dir("sentences", "r", "es") / "key.json")
    for item in read_json(created):
        assert "translations" not in item["english"] and "source" not in item["english"]
        for letter, version in item["versions"].items():
            run = key[item["word"]][letter]
            expected = sentences_answer(run)
            if run == "r1":
                assert version == {"translations": make_translation()["translations"], **expected}
            else:
                assert version == expected  # no translations key in the --no-dict run


def test_judge_english_is_a_whitelist(tmp_path):
    """A redone run's input carries errors and previous; the blind judge must see neither."""
    paths, words = setup(tmp_path, "sentences")
    d = part_dir(paths, "sentences", "es", "r1")
    items = read_json(d.in_path(1))
    for item in items:
        item.update(errors=["examples: too short"], previous={"examples": ["x"]})
    write_json(d.in_path(1), items)
    [created] = split_compare(paths, "sentences", "es", "r", ["r1", "r2"])
    allowed = {"word", "pos", "level", "register", "definition", "examples", "collocations", "similar", "cloze"}
    for item in read_json(created):
        assert set(item["english"]) <= allowed
        assert "errors" not in item["english"] and "previous" not in item["english"]
        assert item["english"]["cloze"][0] == f"Sentence 0 with {{{{{item['word']}}}}}."


def test_judge_english_of_dict_keeps_collocations_and_similar(tmp_path):
    paths, words = setup(tmp_path)
    [created] = split_compare(paths, "dict", "es", "r", ["r1", "r2"])
    english = read_json(created)[0]["english"]
    assert set(english) == {"word", "pos", "level", "register", "definition", "examples", "collocations", "similar", "cloze"}


def test_compare_skips_words_missing_in_a_run(tmp_path):
    paths, words = setup(tmp_path, r2_words=1)
    [created] = split_compare(paths, "dict", "es", "r", ["r1", "r2"])
    assert [i["word"] for i in read_json(created)] == [words[0]]


def test_compare_batches_and_repeatable_letters(tmp_path):
    paths, words = setup(tmp_path, n=25)
    created = split_compare(paths, "dict", "es", "r", ["r1", "r2"])
    assert [len(read_json(p)) for p in created] == [COMPARE_BATCH, COMPARE_BATCH, 5]
    key_path = paths.split_compare_dir("dict", "r", "es") / "key.json"
    key = read_json(key_path)
    assert {k["A"] for k in key.values()} == {"r1", "r2"}
    shutil.rmtree(key_path.parent)
    split_compare(paths, "dict", "es", "r", ["r1", "r2"])
    assert read_json(key_path) == key


def test_compare_limits_versions(tmp_path):
    runs = [f"r{i}" for i in range(1, MAX_VERSIONS + 2)]
    paths, words = setup(tmp_path, runs=runs)
    with pytest.raises(ContentError, match=f"at most {MAX_VERSIONS} runs"):
        split_compare(paths, "dict", "es", "r", runs)
    [created] = split_compare(paths, "dict", "es", "r", runs[:MAX_VERSIONS])
    assert set(read_json(created)[0]["versions"]) == set("ABCDEF")


def test_compare_needs_two_runs_with_common_words(tmp_path):
    paths, words = setup(tmp_path)
    with pytest.raises(ContentError, match="--runs: need at least two different runs"):
        split_compare(paths, "dict", "es", "r", ["r1", "r1"])
    with pytest.raises(ContentError, match="no word has a valid dict translation in every run"):
        split_compare(paths, "dict", "es", "r", ["r1", "nosuch"])
    assert not paths.split_compare_dir("dict", "r", "es").exists()


def test_rounds_are_separate_dirs(tmp_path):
    paths, words = setup(tmp_path)
    split_compare(paths, "dict", "es", "one", ["r1", "r2"])
    split_compare(paths, "dict", "es", "two", ["r1", "r2"])
    with pytest.raises(ContentError, match="already exists; delete it to compare again"):
        split_compare(paths, "dict", "es", "one", ["r1", "r2"])
    one, two = (paths.split_compare_dir("dict", r, "es") for r in ("one", "two"))
    assert one != two and (one / "001.in.json").exists() and (two / "001.in.json").exists()
    assert one.parent.parent == two.parent.parent == paths.gen / "pilot-dict" / "compare"


def test_judge_file_checks_part_criteria(tmp_path):
    paths, words = setup(tmp_path)
    split_compare(paths, "dict", "es", "r", ["r1", "r2"])
    answer = judge(paths, "dict", {"r1": 4, "r2": 5})
    file = paths.split_compare_dir("dict", "r", "es") / "001.draft.json"
    write_json(file, answer)
    assert CRITERIA["dict"] == ("meaning", "similar", "variant")
    assert check_split_judge_file("dict", file) == []
    answer["wordaa"]["A"]["natural"] = 4
    del answer["wordaa"]["B"]["similar"]
    write_json(file, answer)
    assert check_split_judge_file("dict", file) == [
        "wordaa: A.natural is not a criterion of dict",
        "wordaa: B.similar must be an integer 1–5",
    ]
    answer["wordaa"]["A"].pop("natural")
    answer["wordaa"]["B"]["similar"] = 6
    del answer["wordab"]["A"]
    answer["wordab"]["B"]["comment"] = " "
    answer["other"] = {}
    write_json(file, answer)
    assert check_split_judge_file("dict", file) == [
        "wordaa: B.similar must be an integer 1–5",
        "wordab: missing A",
        "wordab: B.comment must be a non-empty string",
        "other: not in the input batch",
    ]
    write_json(file, {"wordaa": answer["wordaa"]})
    assert "wordab: missing from the output" in check_split_judge_file("dict", file)


def test_sentences_judge_needs_consistency(tmp_path):
    paths, words = setup(tmp_path, "sentences")
    split_compare(paths, "sentences", "es", "r", ["r1", "r2"])
    answer = judge(paths, "sentences", {"r1": 4, "r2": 5})
    file = paths.split_compare_dir("sentences", "r", "es") / "001.draft.json"
    write_json(file, answer)
    assert check_split_judge_file("sentences", file) == []
    del answer["wordaa"]["A"]["consistency"]
    write_json(file, answer)
    assert check_split_judge_file("sentences", file) == ["wordaa: A.consistency must be an integer 1–5"]


def test_summary_ranks_runs(tmp_path):
    paths, words = setup(tmp_path)
    split_compare(paths, "dict", "es", "r", ["r1", "r2"])
    with pytest.raises(ContentError, match="no valid judge answer for batches: 001"):
        split_summary(paths, "dict", "es", "r")
    d = paths.split_compare_dir("dict", "r", "es")
    write_json(d / "001.json", judge(paths, "dict", {"r1": 3, "r2": 5}))
    summary = split_summary(paths, "dict", "es", "r")
    assert summary == d / "summary.md"
    lines = summary.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "# Пилот перевода: dict, r, es"
    assert "`meaning`" in lines[2] and "`similar`" in lines[2] and "`variant`" in lines[2] and "natural" not in lines[2]
    header = next(i for i, line in enumerate(lines) if line.startswith("| run "))
    assert lines[header] == "| run | words | meaning | similar | variant | mean |"
    assert "mean w/o consistency" not in lines[header]
    assert lines[header + 2] == "| r2 | 2 | 5.00 | 5.00 | 5.00 | 5.00 |"
    assert lines[header + 3] == "| r1 | 2 | 3.00 | 3.00 | 3.00 | 3.00 |"
    assert "## r2" in lines and "Слабейшие:" in lines and "Сильнейшие:" in lines
    assert "- wordaa — 9/15: comment on r1" in lines and "- wordab — 15/15: comment on r2" in lines


def test_summary_of_sentences(tmp_path):
    paths, words = setup(tmp_path, "sentences")
    split_compare(paths, "sentences", "es", "r", ["r1", "r2"])
    write_json(paths.split_compare_dir("sentences", "r", "es") / "001.json", judge(paths, "sentences", {"r1": 4, "r2": 2}))
    lines = split_summary(paths, "sentences", "es", "r").read_text(encoding="utf-8").splitlines()
    assert lines[0] == "# Пилот перевода: sentences, r, es"
    assert "| run | words | meaning | natural | consistency | variant | mean | mean w/o consistency |" in lines
    assert "| r1 | 2 | 4.00 | 4.00 | 4.00 | 4.00 | 4.00 | 4.00 |" in lines
    assert "mean w/o consistency" in lines[2]
    assert "- wordaa — 8/20: comment on r2" in lines or "- wordab — 8/20: comment on r2" in lines


def test_sentences_summary_mean_without_consistency(tmp_path):
    paths, words = setup(tmp_path, "sentences")
    split_compare(paths, "sentences", "es", "r", ["r1", "r2"])
    key = read_json(paths.split_compare_dir("sentences", "r", "es") / "key.json")
    answer = judge(paths, "sentences", {"r1": 4, "r2": 4})
    for id_, letters in answer.items():
        for letter, scores in letters.items():
            scores["consistency"] = 1 if key[id_][letter] == "r1" else 5  # r2 would be --no-dict: scored low there
    write_json(paths.split_compare_dir("sentences", "r", "es") / "001.json", answer)
    lines = split_summary(paths, "sentences", "es", "r").read_text(encoding="utf-8").splitlines()
    assert "| r2 | 2 | 4.00 | 4.00 | 5.00 | 4.00 | 4.25 | 4.00 |" in lines
    assert "| r1 | 2 | 4.00 | 4.00 | 1.00 | 4.00 | 3.25 | 4.00 |" in lines


def test_summary_by_half(tmp_path, monkeypatch):
    monkeypatch.setattr("content.split.halves.HIGH_MAX_RANK", 1)
    paths, words = setup(tmp_path)
    split_compare(paths, "dict", "es", "r", ["r1", "r2"])
    write_json(paths.split_compare_dir("dict", "r", "es") / "001.json", judge(paths, "dict", {"r1": 3, "r2": 5}))
    lines = split_summary(paths, "dict", "es", "r").read_text(encoding="utf-8").splitlines()
    start = lines.index("## По половинам частотности")
    assert start < lines.index("## r2")
    header = lines.index("| run | half | words | meaning | similar | variant | mean |")
    assert lines[header + 2 : header + 6] == [
        "| r2 | high | 1 | 5.00 | 5.00 | 5.00 | 5.00 |",
        "| r2 | low | 1 | 5.00 | 5.00 | 5.00 | 5.00 |",
        "| r1 | high | 1 | 3.00 | 3.00 | 3.00 | 3.00 |",
        "| r1 | low | 1 | 3.00 | 3.00 | 3.00 | 3.00 |",
    ]


def test_summary_by_half_of_sentences_skips_empty_halves(tmp_path):
    paths, words = setup(tmp_path, "sentences")
    split_compare(paths, "sentences", "es", "r", ["r1", "r2"])
    write_json(paths.split_compare_dir("sentences", "r", "es") / "001.json", judge(paths, "sentences", {"r1": 4, "r2": 2}))
    lines = split_summary(paths, "sentences", "es", "r").read_text(encoding="utf-8").splitlines()
    assert "| run | half | words | meaning | natural | consistency | variant | mean | mean w/o consistency |" in lines
    assert "| r1 | high | 2 | 4.00 | 4.00 | 4.00 | 4.00 | 4.00 | 4.00 |" in lines
    assert not any(line.startswith("| r1 | low |") for line in lines)  # every word is high with the real boundary

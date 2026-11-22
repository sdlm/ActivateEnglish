from pathlib import Path

from helpers import make_card, make_data, make_translation, names, write_batch, write_translation_batch
from split_helpers import part_answer, write_part_batch

from content.dictionary import DictWord
from content.files import read_json, write_json
from content.split.parts import dict_item, sentences_item
from content.split.validate import (
    check_part,
    current_items,
    dict_done,
    legacy_done,
    part_dir,
    part_items,
    part_of_file,
    validate_part_file,
    validate_part_lang,
)
from content.store import Version
from content.translate.rules import translation_item
from content.translate.validate import TranslationReport, translation_dir

W = DictWord("wordaa", "noun", "A1", 1)


def setup(tmp_path, n=2):
    words = names(n)
    paths = make_data(tmp_path, [(w, "noun") for w in words])
    write_batch(paths, 1, {w: make_card(w) for w in words})
    return paths, words


def dict_items(words):
    return [dict_item(DictWord(w, "noun", "A1", i + 1), make_card(w)) for i, w in enumerate(words)]


def write_dict(paths, lang, words, num=1, run=None, answers=None):
    d = part_dir(paths, "dict", lang, run)
    write_part_batch(
        d, num, dict_items(words), answers if answers is not None else {w: part_answer("dict", lang) for w in words}
    )
    return d


def test_part_dir(tmp_path):
    paths = make_data(tmp_path, [("wordaa", "noun")])
    d = part_dir(paths, "dict", "es")
    assert d.dir == paths.gen / "translate-dict" / "es" and d.stages == (".json",)
    assert part_dir(paths, "sentences", "hi", "r1").dir == paths.gen / "pilot-sentences" / "r1" / "hi"


def test_dict_check_valid_and_stale(tmp_path):
    item = dict_item(W, make_card("wordaa"))
    tries = [Version(1, part_answer("dict"), item["source"])]
    assert check_part("dict", "es", item, tries).done == part_answer("dict")
    regenerated = make_card("wordaa")
    regenerated["definition"] = "Another definition."
    new_item = dict_item(W, regenerated)
    c = check_part("dict", "es", new_item, tries)
    assert c.stale and c.done is None and c.errors == []


def test_check_part_failures_count_in_a_row():
    item = dict_item(W, make_card("wordaa"))
    bad = {"translations": [], "similar": []}
    src = item["source"]
    assert check_part("dict", "es", item, []).done is None
    c = check_part("dict", "es", item, [Version(1, bad, "old"), Version(2, bad, src), Version(3, bad, src)])
    assert not c.stale and c.done is None and c.errors and c.previous == bad and c.failed_in_a_row == 2


def test_sentences_stale_when_dict_changes(tmp_path):
    paths, words = setup(tmp_path, 1)
    word = words[0]
    write_dict(paths, "es", words)
    sent_dir = part_dir(paths, "sentences", "es")
    items = part_items(paths, "sentences", "es")
    assert list(items) == [word]
    write_part_batch(sent_dir, 1, [items[word]], {word: part_answer("sentences")})
    tries = sent_dir.versions()[word]
    assert check_part("sentences", "es", items[word], tries).done == part_answer("sentences")
    new_dict = part_answer("dict")
    new_dict["translations"] = [{"text": "vivienda", "share": 100}]
    write_part_batch(part_dir(paths, "dict", "es"), 2, dict_items(words), {word: new_dict})
    items = part_items(paths, "sentences", "es")
    assert items[word]["translations"] == new_dict["translations"]
    assert check_part("sentences", "es", items[word], tries).stale is True


def test_sentences_items_need_a_valid_dict_part(tmp_path):
    paths, words = setup(tmp_path, 3)
    broken = part_answer("dict")
    broken["similar"].pop()
    write_part_batch(
        part_dir(paths, "dict", "es"), 1, dict_items(words[:2]), {words[0]: part_answer("dict"), words[1]: broken}
    )
    items = part_items(paths, "sentences", "es")
    assert list(items) == [words[0]]
    assert items[words[0]]["translations"] == part_answer("dict")["translations"]
    everything = part_items(paths, "sentences", "es", with_dict=False)
    assert list(everything) == words and all("translations" not in i for i in everything.values())
    assert list(part_items(paths, "dict", "es")) == words


def test_dict_run_is_separate(tmp_path):
    paths, words = setup(tmp_path, 2)
    write_dict(paths, "es", words[:1])
    write_dict(paths, "es", words[1:], run="r1")
    assert list(dict_done(paths, "es")) == [words[0]]
    assert list(dict_done(paths, "es", "r1")) == [words[1]]
    assert list(part_items(paths, "sentences", "es", dict_run="r1")) == [words[1]]


def test_legacy_done_reads_reviewed_only(tmp_path):
    paths, words = setup(tmp_path, 2)
    d = translation_dir(paths, "es")
    items = [translation_item(DictWord(w, "noun", "A1", i + 1), make_card(w)) for i, w in enumerate(words)]
    write_translation_batch(d, 1, items, {w: make_translation() for w in words}, None)
    assert legacy_done(paths, "es") == {}
    write_translation_batch(d, 1, items, {w: make_translation() for w in words}, {words[0]: make_translation()})
    assert legacy_done(paths, "es") == {words[0]: make_translation()}


def test_part_of_file(tmp_path):
    paths = make_data(tmp_path, [("wordaa", "noun")])
    g = paths.gen
    assert part_of_file(paths, g / "translate-dict/es/001.draft.json") == ("dict", "es")
    assert part_of_file(paths, g / "pilot-sentences/r1/hi/002.json") == ("sentences", "hi")
    assert part_of_file(paths, g / "translate-sentences/hi/002.json") == ("sentences", "hi")
    assert part_of_file(paths, g / "translate-pilot/r1/es/001.json") is None
    assert part_of_file(paths, g / "pilot-dict/compare/r1/es/001.json") is None
    assert part_of_file(paths, g / "translate-dict/xx/001.json") is None
    assert part_of_file(paths, Path("/elsewhere/translate-dict/es/001.json")) is None


def test_validate_part_file(tmp_path):
    paths, words = setup(tmp_path, 3)
    d = part_dir(paths, "dict", "es")
    write_part_batch(d, 1, dict_items(words), None)
    draft = d.dir / "001.draft.json"
    bad = part_answer("dict")
    bad["examples"] = []
    write_json(
        draft,
        {
            words[0]: part_answer("dict"),
            words[1]: bad,
            "other": part_answer("dict"),
            words[2].upper(): part_answer("dict"),
        },
    )
    report = validate_part_file(paths, draft)
    assert words[0] not in report
    assert report[words[1]] == ["translation: unexpected examples"]
    assert report["other"] == ["translation: not in the input batch"]
    assert report[words[2].upper()] == [f"translation: ids are lower case; expected {words[2]!r}"]
    assert report[words[2]] == ["translation: missing from the output"]


def test_validate_part_file_uses_the_sentences_check(tmp_path):
    paths, words = setup(tmp_path, 1)
    d = part_dir(paths, "sentences", "es", "r1")
    item = sentences_item(DictWord(words[0], "noun", "A1", 1), make_card(words[0]), None)
    write_part_batch(d, 1, [item], None)
    draft = d.dir / "001.draft.json"
    write_json(draft, {words[0]: part_answer("dict")})
    assert validate_part_file(paths, draft)[words[0]][0].startswith("translation: missing examples, cloze")


def test_current_items(tmp_path):
    paths, words = setup(tmp_path, 3)
    assert list(current_items(paths, "dict", "es")) == words
    write_dict(paths, "es", words[:1], run="r1")
    assert list(current_items(paths, "dict", "es", "r1")) == words[:1]
    assert current_items(paths, "dict", "es", "r1")[words[0]] == dict_items(words[:1])[0]
    # real sentences: only words with a ready dict part
    write_dict(paths, "es", words[:2])
    assert list(current_items(paths, "sentences", "es")) == words[:2]
    # pilot sentences: the input of the latest batch with the word, as the run was created
    d = part_dir(paths, "sentences", "es", "r1")
    cards = {w: DictWord(w, "noun", "A1", i + 1) for i, w in enumerate(words)}
    first = sentences_item(cards[words[0]], make_card(words[0]), None)
    second = sentences_item(cards[words[0]], make_card(words[0]), part_answer("dict")["translations"])
    write_part_batch(d, 1, [first], None)
    write_part_batch(d, 2, [second, sentences_item(cards[words[1]], make_card(words[1]), None)], None)
    got = current_items(paths, "sentences", "es", "r1")
    assert list(got) == [words[0], words[1]] and got[words[0]] == second


def test_validate_part_lang_report(tmp_path):
    paths, words = setup(tmp_path, 4)
    items = dict_items(words)
    stale_item = dict(items[2], source="old")
    bad = part_answer("dict")
    bad["similar"].pop()
    d = part_dir(paths, "dict", "es")
    write_part_batch(
        d,
        1,
        [items[0], items[1], stale_item],
        {words[0]: part_answer("dict"), words[1]: bad, words[2]: part_answer("dict")},
    )
    report = validate_part_lang(paths, "dict", "es")
    assert isinstance(report, TranslationReport)
    assert report.valid == 1 and report.missing == 1 and report.stale == [words[2]]
    assert list(report.invalid) == [words[1]]
    assert read_json(d.dir / "report.json") == {"invalid": report.invalid, "stale": [words[2]], "halves": report.halves}


def test_validate_part_lang_sentences_miss_only_words_with_dict(tmp_path):
    paths, words = setup(tmp_path, 3)
    write_dict(paths, "es", words[:2])
    report = validate_part_lang(paths, "sentences", "es")
    assert (report.valid, report.invalid, report.stale, report.missing) == (0, {}, [], 2)


def test_validate_part_lang_pilot_dict_expects_run_words_only(tmp_path):
    paths, words = setup(tmp_path, 3)
    write_dict(paths, "es", words[:2], run="r1")
    report = validate_part_lang(paths, "dict", "es", "r1")
    assert report.valid == 2 and report.missing == 0
    assert (paths.gen / "pilot-dict" / "r1" / "es" / "report.json").exists()


def test_validate_part_lang_skips_words_with_a_valid_old_translation(tmp_path):
    paths, words = setup(tmp_path, 3)
    d = translation_dir(paths, "es")
    items = [translation_item(DictWord(w, "noun", "A1", i + 1), make_card(w)) for i, w in enumerate(words)]
    write_translation_batch(d, 1, items, {w: make_translation() for w in words}, {words[0]: make_translation()})
    assert validate_part_lang(paths, "dict", "es").missing == 2  # words[0] is skipped by split-batches
    assert validate_part_lang(paths, "dict", "es", "r1").missing == 0  # no pilot words: nothing asked
    write_dict(paths, "es", words[1:2], run="r1")
    assert validate_part_lang(paths, "dict", "es", "r1").valid == 1


def test_validate_part_lang_computes_english_cards_once(tmp_path, monkeypatch):
    import content.split.validate as validate_module

    paths, words = setup(tmp_path, 3)
    write_dict(paths, "es", words[:2])
    calls = []

    def counting(p):
        calls.append(1)
        return real(p)

    real = validate_module.english_cards
    monkeypatch.setattr(validate_module, "english_cards", counting)
    assert validate_part_lang(paths, "sentences", "es").valid == 0
    assert len(calls) == 1


def test_validate_counts_by_half(tmp_path, monkeypatch):
    monkeypatch.setattr("content.split.halves.HIGH_MAX_RANK", 1)
    paths, words = setup(tmp_path, 4)
    legacy = translation_dir(paths, "es")
    old = [translation_item(DictWord(w, "noun", "A1", i + 1), make_card(w)) for i, w in enumerate(words)]
    write_translation_batch(legacy, 1, old[3:], {words[3]: make_translation()}, {words[3]: make_translation()})
    items = dict_items(words)
    bad = part_answer("dict")
    bad["similar"].pop()
    d = part_dir(paths, "dict", "es")
    write_part_batch(d, 1, items[:2], {words[0]: part_answer("dict"), words[1]: bad})
    report = validate_part_lang(paths, "dict", "es")
    assert report.halves == {
        "high": {"valid": 1, "invalid": 0, "stale": 0, "missing": 0},
        "low": {"valid": 0, "invalid": 1, "stale": 0, "missing": 1},  # words[2]; words[3] has an old translation
    }
    assert read_json(d.dir / "report.json")["halves"] == report.halves

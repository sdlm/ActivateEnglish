import pytest
from helpers import make_card, make_data, make_translation, names, write_batch, write_translation_batch

from content.dictionary import DictWord
from content.files import ContentError, read_json, write_json
from content.store import Version
from content.translate.rules import translation_item
from content.translate.validate import (
    check,
    english_cards,
    is_translation_file,
    translation_dir,
    validate_translation_file,
    validate_translations,
)

W = DictWord("wordaa", "noun", "A1", 1)
ITEM = translation_item(W, make_card("wordaa"))


def bad():
    tr = make_translation()
    tr["cloze"].pop()
    return tr


def test_check_states():
    assert check("es", ITEM, []).done is None
    assert check("es", ITEM, [Version(1, make_translation(), ITEM["source"])]).done == make_translation()
    c = check("es", ITEM, [Version(1, bad(), ITEM["source"])])
    assert c.errors == ["cloze: 9 sentences, need 10"] and c.previous == bad() and c.failed_in_a_row == 1


def test_stale_translation_starts_fresh():
    c = check("es", ITEM, [Version(1, bad(), "old"), Version(2, make_translation(), "old")])
    assert c.stale and c.done is None and c.errors == [] and c.previous is None and c.failed_in_a_row == 0


def test_failures_before_the_card_changed_do_not_count():
    src = ITEM["source"]
    c = check("es", ITEM, [Version(1, bad(), "old"), Version(2, bad(), src), Version(3, bad(), src)])
    assert not c.stale and c.failed_in_a_row == 2


def setup(tmp_path, n=2):
    words = names(n)
    paths = make_data(tmp_path, [(w, "noun") for w in words])
    write_batch(paths, 1, {w: make_card(w) for w in words})
    items = [translation_item(DictWord(w, "noun", "A1", i + 1), make_card(w)) for i, w in enumerate(words)]
    return paths, words, items


def test_english_cards_are_the_valid_latest_cards_in_rank_order(tmp_path):
    paths, words, items = setup(tmp_path, 3)
    broken = make_card(words[1])
    broken["cloze"].pop()
    write_batch(paths, 2, {words[1]: broken})
    cards = english_cards(paths)
    assert list(cards) == [words[0], words[2]]
    assert cards[words[2]][0].rank == 3 and cards[words[2]][1] == make_card(words[2])


def test_review_draft_is_checked_against_its_input(tmp_path):
    paths, words, items = setup(tmp_path, 1)
    d = translation_dir(paths, "es")
    write_translation_batch(d, 1, items, {words[0]: make_translation()}, None)
    draft = d.dir / "001.review.draft.json"
    draft.write_text('{"%s": %s}' % (words[0], '{"translations": []}'), encoding="utf-8")
    report = validate_translation_file(paths, draft)
    assert words[0] in report and report[words[0]][0].startswith("translation: missing")


def test_translation_file_is_checked_against_its_batch(tmp_path):
    paths, words, items = setup(tmp_path, 2)
    d = translation_dir(paths, "es")
    write_translation_batch(d, 1, items, {words[0].upper(): make_translation(), "other": make_translation()}, None)
    report = validate_translation_file(paths, d.out_path(1, ".json"))
    assert report == {
        words[0]: ["translation: missing from the output"],
        words[1]: ["translation: missing from the output"],
        words[0].upper(): [f"translation: ids are lower case; expected {words[0]!r}"],
        "other": ["translation: not in the input batch"],
    }


def test_translation_file_needs_its_input(tmp_path):
    paths, words, items = setup(tmp_path, 1)
    d = translation_dir(paths, "es")
    write_json(d.dir / "001.draft.json", {words[0]: make_translation()})
    with pytest.raises(ContentError, match="001.in.json"):
        validate_translation_file(paths, d.dir / "001.draft.json")


def test_translation_files_live_in_language_directories(tmp_path):
    paths, words, items = setup(tmp_path, 1)
    assert is_translation_file(paths, paths.translate_root / "hi" / "001.draft.json")
    assert is_translation_file(paths, paths.pilot_root / "opus-low-20" / "es" / "001.json")
    assert not is_translation_file(paths, paths.cards_dir / "001.json")
    assert not is_translation_file(paths, paths.translate_root / "ru" / "001.json")
    assert not is_translation_file(paths, paths.pilot_root / "es" / "001.json")


def test_validate_translations_counts_states(tmp_path):
    paths, words, items = setup(tmp_path, 3)
    d = translation_dir(paths, "es")
    stale_item = {**items[1], "source": "old"}
    write_translation_batch(d, 1, [items[0], stale_item], None, {words[0]: bad(), words[1]: make_translation()})
    r = validate_translations(paths, "es")
    assert (r.valid, list(r.invalid), r.stale, r.missing) == (0, [words[0]], [words[1]], 1)
    assert read_json(d.dir / "report.json") == {"invalid": {words[0]: ["cloze: 9 sentences, need 10"]}, "stale": [words[1]]}


def test_a_pilot_run_counts_only_its_own_words(tmp_path):
    paths, words, items = setup(tmp_path, 3)
    d = translation_dir(paths, "es", "r1")
    write_translation_batch(d, 1, items[:1], None, {words[0]: make_translation()})
    write_translation_batch(d, 2, items[1:2], None, None)
    r = validate_translations(paths, "es", "r1")
    assert (r.valid, r.invalid, r.stale, r.missing) == (1, {}, [], 1)

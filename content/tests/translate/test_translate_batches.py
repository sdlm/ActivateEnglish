import pytest
from helpers import make_card, make_data, make_translation, names, write_batch, write_translation_batch

from content.batches import pilot_words
from content.files import ContentError, read_json
from content.translate.batches import translate_batches
from content.translate.validate import translation_dir


def setup(tmp_path, n):
    words = names(n)
    paths = make_data(tmp_path, [(w, "noun") for w in words])
    write_batch(paths, 1, {w: make_card(w) for w in words})
    return paths, words


def test_items_carry_english_only(tmp_path):
    paths, words = setup(tmp_path, 3)
    [created] = translate_batches(paths, "es")
    assert created == translation_dir(paths, "es").in_path(1)
    first = read_json(created)[0]
    assert set(first) == {"word", "pos", "level", "register", "source", "definition", "examples", "collocations", "similar", "cloze"}


def test_size_and_limit(tmp_path):
    paths, words = setup(tmp_path, 12)
    created = translate_batches(paths, "es", size=5, limit=2)
    assert [len(read_json(p)) for p in created] == [5, 5]


def test_default_size_is_50(tmp_path):
    paths, words = setup(tmp_path, 55)
    assert [len(read_json(p)) for p in translate_batches(paths, "es")] == [50, 5]


def test_words_without_a_valid_card_are_not_translated(tmp_path):
    paths, words = setup(tmp_path, 3)
    broken = make_card(words[0])
    broken["cloze"].pop()
    write_batch(paths, 2, {words[0]: broken})
    [created] = translate_batches(paths, "es")
    assert [i["word"] for i in read_json(created)] == words[1:]
    with pytest.raises(ContentError, match=f"{words[0]}: no valid card to translate"):
        translate_batches(paths, "es", ids=[words[0]])


def test_translated_but_unreviewed_is_busy(tmp_path):
    paths, words = setup(tmp_path, 2)
    d = translation_dir(paths, "es")
    first = read_json(translate_batches(paths, "es", ids=[words[0]])[0])
    write_translation_batch(d, 1, first, {words[0]: make_translation()}, None)
    [created] = translate_batches(paths, "es")
    assert [i["word"] for i in read_json(created)] == [words[1]]
    with pytest.raises(ContentError, match=f"already in a pending batch: {words[0]}"):
        translate_batches(paths, "es", ids=[words[0]])


def test_reviewed_translations_are_skipped_and_ids_redo_them(tmp_path):
    paths, words = setup(tmp_path, 2)
    d = translation_dir(paths, "es")
    items = read_json(translate_batches(paths, "es")[0])
    write_translation_batch(d, 1, items, None, {w: make_translation() for w in words})
    assert translate_batches(paths, "es") == []
    [created] = translate_batches(paths, "es", ids=[words[1].upper()])
    assert read_json(created) == [items[1]]


def test_invalid_translation_comes_back_with_errors_and_previous(tmp_path):
    paths, words = setup(tmp_path, 1)
    d = translation_dir(paths, "es")
    item = read_json(translate_batches(paths, "es")[0])[0]
    tr = make_translation()
    tr["cloze"].pop()
    write_translation_batch(d, 1, [item], None, {words[0]: tr})
    [created] = translate_batches(paths, "es")
    assert read_json(created) == [{**item, "errors": ["cloze: 9 sentences, need 10"], "previous": tr}]


def test_stale_comes_back_without_previous(tmp_path):
    paths, words = setup(tmp_path, 1)
    d = translation_dir(paths, "es")
    item = read_json(translate_batches(paths, "es")[0])[0]
    write_translation_batch(d, 1, [{**item, "source": "old"}], None, {words[0]: make_translation()})
    [created] = translate_batches(paths, "es")
    assert "previous" not in read_json(created)[0]


def test_stuck_after_three_failures(tmp_path):
    paths, words = setup(tmp_path, 1)
    d = translation_dir(paths, "es")
    tr = make_translation()
    tr["cloze"].pop()
    for n in (1, 2, 3):
        item = read_json(translate_batches(paths, "es")[0])[0]
        write_translation_batch(d, n, [item], None, {words[0]: tr})
    assert translate_batches(paths, "es") == []
    stuck = (d.dir / "stuck.md").read_text(encoding="utf-8")
    assert "cloze: 9 sentences, need 10" in stuck and "translate-batches --lang es --ids" in stuck
    write_translation_batch(d, 3, [item], None, {words[0]: make_translation()})
    assert translate_batches(paths, "es") == [] and not (d.dir / "stuck.md").exists()


def test_languages_do_not_share_state(tmp_path):
    paths, words = setup(tmp_path, 1)
    translate_batches(paths, "es")
    [created] = translate_batches(paths, "hi")
    assert created == paths.translate_root / "hi" / "001.in.json"


def test_pilot_goes_to_its_run(tmp_path):
    paths, words = setup(tmp_path, 120)
    created = translate_batches(paths, "hi", pilot=True, run="opus-low-20")
    assert created[0].parent == paths.pilot_root / "opus-low-20" / "hi"
    assert sum(len(read_json(p)) for p in created) == 100
    assert not paths.translate_root.exists()
    with pytest.raises(ContentError, match="already in a pending batch: wordaa"):
        translate_batches(paths, "hi", pilot=True, run="opus-low-20")


def test_every_run_translates_the_same_pilot_words(tmp_path):
    paths, words = setup(tmp_path, 120)
    a = translate_batches(paths, "es", pilot=True, run="a")
    b = translate_batches(paths, "es", pilot=True, run="b", size=50)
    assert [len(read_json(p)) for p in b] == [50, 50]
    assert [i for p in a for i in read_json(p)] == [i for p in b for i in read_json(p)]


def test_pilot_words_take_a_count():
    assert pilot_words(list(range(10)), 5) == [1, 3, 5, 7, 9]


@pytest.mark.parametrize("kwargs, message", [
    ({"lang": "ru"}, "--lang: 'ru' is not one of hi, id, es, pt, vi, tr"),
    ({"lang": "es", "pilot": True}, "--pilot needs --run"),
    ({"lang": "es", "run": "x"}, "--run works only with --pilot"),
    ({"lang": "es", "ids": ["nosuch"]}, "nosuch: not in the dictionary"),
    ({"lang": "es", "limit": 0}, "--limit must be at least 1"),
    ({"lang": "es", "limit": 1, "ids": ["wordaa"]}, "--limit works only without --pilot and --ids"),
    ({"lang": "es", "size": 0}, "--size must be at least 1"),
])
def test_argument_errors(tmp_path, kwargs, message):
    paths, words = setup(tmp_path, 1)
    lang = kwargs.pop("lang")
    with pytest.raises(ContentError, match=message):
        translate_batches(paths, lang, **kwargs)

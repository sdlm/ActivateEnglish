import pytest
from helpers import make_card, make_data, make_translation, names, write_batch, write_translation_batch
from split_helpers import part_answer, write_part_batch

from content.batches import pilot_words
from content.dictionary import DictWord
from content.files import ContentError, read_json
from content.split.batches import BASELINE_RUN, SPLIT_BATCH, SPLIT_PILOT, pilot_ids, split_batches
from content.split.validate import part_dir, part_items
from content.translate.rules import translation_item
from content.translate.validate import translation_dir


def setup(tmp_path, n):
    words = names(n)
    paths = make_data(tmp_path, [(w, "noun") for w in words])
    write_batch(paths, 1, {w: make_card(w) for w in words})
    return paths, words


def ids_of(created):
    return [item["word"] for p in created for item in read_json(p)]


def write_legacy(paths, lang, words, run=None):
    """Old pipeline: reviewed valid translations of `words`."""
    cards = {w: make_card(w) for w in words}
    items = [translation_item(DictWord(w, "noun", "A1", i + 1), cards[w]) for i, w in enumerate(words)]
    write_translation_batch(
        translation_dir(paths, lang, run), 1, items, None, {w: make_translation(lang) for w in words}
    )


def write_dict_part(paths, lang, words, run=None, num=1, answers=None):
    d = part_dir(paths, "dict", lang, run)
    items = [part_items(paths, "dict", lang)[w] for w in words]
    write_part_batch(d, num, items, answers if answers is not None else {w: part_answer("dict", lang) for w in words})
    return d


def test_default_skips_legacy_words(tmp_path):
    paths, words = setup(tmp_path, 3)
    write_legacy(paths, "es", words[:1])
    assert ids_of(split_batches(paths, "dict", "es")) == words[1:]
    assert ids_of(split_batches(paths, "dict", "hi")) == words  # legacy is per language


def test_ids_take_legacy_words(tmp_path):
    paths, words = setup(tmp_path, 2)
    write_legacy(paths, "es", words)
    assert split_batches(paths, "dict", "es") == []
    assert ids_of(split_batches(paths, "dict", "es", ids=[words[0].upper()])) == [words[0]]


def test_batches_of_20(tmp_path):
    paths, words = setup(tmp_path, 45)
    assert SPLIT_BATCH == 20
    created = split_batches(paths, "dict", "es")
    assert [len(read_json(p)) for p in created] == [20, 20, 5]
    assert created[0] == part_dir(paths, "dict", "es").in_path(1)
    assert [len(read_json(p)) for p in split_batches(paths, "dict", "hi", limit=1)] == [20]


def test_items_of_dict_are_the_old_translation_items(tmp_path):
    paths, words = setup(tmp_path, 1)
    [item] = read_json(split_batches(paths, "dict", "es")[0])
    assert item == part_items(paths, "dict", "es")[words[0]]
    assert "translations" not in item


def test_pending_batch_words_are_skipped(tmp_path):
    paths, words = setup(tmp_path, 2)
    first = split_batches(paths, "dict", "es", ids=[words[0]])
    assert ids_of(first) == [words[0]]
    assert ids_of(split_batches(paths, "dict", "es")) == [words[1]]
    with pytest.raises(ContentError, match=f"already in a pending batch: {words[0]}"):
        split_batches(paths, "dict", "es", ids=[words[0]])


def test_parts_do_not_share_state(tmp_path):
    paths, words = setup(tmp_path, 1)
    split_batches(paths, "dict", "es")
    assert ids_of(split_batches(paths, "dict", "hi")) == words
    assert split_batches(paths, "sentences", "es") == []  # no dict part yet


def test_pilot_takes_40_baseline_words(tmp_path):
    paths, words = setup(tmp_path, 60)
    assert (SPLIT_PILOT, BASELINE_RUN) == (40, "opus-medium-50")
    write_legacy(paths, "es", words, BASELINE_RUN)
    expected = pilot_words(words, 40)
    assert pilot_ids(paths, "es") == expected
    created = split_batches(paths, "dict", "es", pilot=True, run="r1")
    assert created[0].parent == paths.gen / "pilot-dict" / "r1" / "es"
    assert ids_of(created) == expected and [len(read_json(p)) for p in created] == [20, 20]
    sent = split_batches(paths, "sentences", "es", pilot=True, run="r1", with_dict=False)
    assert sent[0].parent == paths.gen / "pilot-sentences" / "r1" / "es"
    assert ids_of(sent) == expected
    assert not paths.split_root("dict").exists()


def test_pilot_skips_nothing_and_ignores_legacy(tmp_path):
    paths, words = setup(tmp_path, 60)
    write_legacy(paths, "es", words, BASELINE_RUN)
    write_legacy(paths, "es", words)
    assert len(ids_of(split_batches(paths, "dict", "es", pilot=True, run="r1"))) == 40


def test_pilot_uses_only_valid_baseline_words(tmp_path):
    paths, words = setup(tmp_path, 60)
    write_legacy(paths, "es", words[:45], BASELINE_RUN)
    assert set(pilot_ids(paths, "es")) <= set(words[:45])
    write_legacy(paths, "hi", words[:45], BASELINE_RUN)
    bad = make_translation("hi")
    bad["cloze"].pop()
    d = translation_dir(paths, "hi", BASELINE_RUN)
    items = [translation_item(DictWord(w, "noun", "A1", i + 1), make_card(w)) for i, w in enumerate(words[:45])]
    write_translation_batch(d, 1, items, None, {**{w: make_translation("hi") for w in words[:45]}, words[0]: bad})
    assert words[0] not in pilot_ids(paths, "hi")


def test_pilot_needs_enough_baseline_words(tmp_path):
    paths, words = setup(tmp_path, 60)
    write_legacy(paths, "es", words[:39], BASELINE_RUN)
    with pytest.raises(ContentError, match="opus-medium-50"):
        pilot_ids(paths, "es")
    with pytest.raises(ContentError, match="opus-medium-50"):
        split_batches(paths, "dict", "es", pilot=True, run="r1")


def pilot_setup(tmp_path):
    paths, words = setup(tmp_path, 60)
    write_legacy(paths, "es", words, BASELINE_RUN)
    return paths, words, pilot_words(words, 40)


def test_sentences_pilot_needs_dict_run_or_no_dict(tmp_path):
    paths, words, pilot = pilot_setup(tmp_path)
    with pytest.raises(ContentError, match="--part sentences --pilot needs --dict-run or --no-dict"):
        split_batches(paths, "sentences", "es", pilot=True, run="r1")
    with pytest.raises(ContentError, match="--part sentences --pilot needs --dict-run or --no-dict"):
        split_batches(paths, "sentences", "es", pilot=True, run="r1", dict_run="d", with_dict=False)


@pytest.mark.parametrize("part, kwargs", [
    ("dict", {"pilot": True, "run": "r", "dict_run": "d"}),
    ("sentences", {"dict_run": "d"}),
    ("sentences", {"ids": ["wordaa"], "dict_run": "d"}),
    ("dict", {"pilot": True, "run": "r", "with_dict": False}),
    ("sentences", {"with_dict": False}),
])
def test_dict_run_and_no_dict_only_for_sentences_pilot(tmp_path, part, kwargs):
    paths, words = setup(tmp_path, 3)
    with pytest.raises(ContentError, match="works only with --part sentences --pilot"):
        split_batches(paths, part, "es", **kwargs)


def test_sentences_pilot_missing_dict_words(tmp_path):
    paths, words, pilot = pilot_setup(tmp_path)
    write_dict_part(paths, "es", pilot[2:], run="d1")
    with pytest.raises(ContentError, match=f"no valid dict part in run d1 for: {pilot[0]}, {pilot[1]}$"):
        split_batches(paths, "sentences", "es", pilot=True, run="r1", dict_run="d1")
    assert not part_dir(paths, "sentences", "es", "r1").dir.exists()


def test_sentences_pilot_with_dict_run_carries_translations(tmp_path):
    paths, words, pilot = pilot_setup(tmp_path)
    write_dict_part(paths, "es", pilot, run="d1")
    created = split_batches(paths, "sentences", "es", pilot=True, run="r1", dict_run="d1")
    assert ids_of(created) == pilot
    assert all(item["translations"] == part_answer("dict")["translations"] for p in created for item in read_json(p))
    assert not (paths.split_root("dict")).exists()


def test_sentences_pilot_no_dict_has_no_translations(tmp_path):
    paths, words, pilot = pilot_setup(tmp_path)
    created = split_batches(paths, "sentences", "es", pilot=True, run="r1", with_dict=False)
    assert ids_of(created) == pilot
    assert all("translations" not in item for p in created for item in read_json(p))


def test_sentences_default_only_words_with_dict(tmp_path):
    paths, words = setup(tmp_path, 3)
    assert split_batches(paths, "sentences", "es") == []
    write_dict_part(paths, "es", words[:2])
    created = split_batches(paths, "sentences", "es")
    assert ids_of(created) == words[:2]
    assert read_json(created[0])[0]["translations"] == part_answer("dict")["translations"]
    with pytest.raises(ContentError, match=f"{words[2]}: no valid dict part to translate sentences from"):
        split_batches(paths, "sentences", "es", ids=[words[2]])
    with pytest.raises(ContentError, match="nosuch: not in the dictionary"):
        split_batches(paths, "sentences", "es", ids=["nosuch"])


def test_sentences_ids_take_words_with_dict(tmp_path):
    paths, words = setup(tmp_path, 2)
    write_dict_part(paths, "es", words)
    [created] = split_batches(paths, "sentences", "es", ids=[words[1].upper()])
    assert ids_of([created]) == [words[1]]


def sentences_round(paths, lang, words, answers):
    [created] = split_batches(paths, "sentences", lang)
    items = read_json(created)
    write_part_batch(part_dir(paths, "sentences", lang), int(created.name[:3]), items, answers)
    return items


def test_stale_sentences_come_back_without_previous(tmp_path):
    paths, words = setup(tmp_path, 1)
    write_dict_part(paths, "es", words)
    sentences_round(paths, "es", words, {words[0]: part_answer("sentences")})
    assert split_batches(paths, "sentences", "es") == []
    other = part_answer("dict")
    other["translations"] = [{"text": "vivienda", "share": 100}]
    write_dict_part(paths, "es", words, num=2, answers={words[0]: other})
    [created] = split_batches(paths, "sentences", "es")
    [item] = read_json(created)
    assert item["translations"] == other["translations"]
    assert "previous" not in item and "errors" not in item


def test_pilot_redo_carries_errors_only_for_failed_words(tmp_path):
    paths, words, pilot = pilot_setup(tmp_path)
    d = part_dir(paths, "sentences", "es", "r1")
    items = [i for p in split_batches(paths, "sentences", "es", pilot=True, run="r1", with_dict=False) for i in read_json(p)]
    bad = part_answer("sentences")
    bad["cloze"].pop()
    stale, failed = items[0], items[1]
    write_part_batch(
        d, 1, [{**stale, "source": "old"}, failed], {stale["word"]: part_answer("sentences"), failed["word"]: bad}
    )
    write_part_batch(d, 2, items[2:], {i["word"]: part_answer("sentences") for i in items[2:]})
    redo = {i["word"]: i for p in split_batches(paths, "sentences", "es", pilot=True, run="r1", with_dict=False) for i in read_json(p)}
    assert list(redo) == pilot  # a pilot asks for all its words again
    assert "errors" not in redo[stale["word"]] and "previous" not in redo[stale["word"]]
    assert redo[failed["word"]]["previous"] == bad and redo[failed["word"]]["errors"]


def test_failed_comes_back_with_errors_and_stuck_after_3(tmp_path):
    paths, words = setup(tmp_path, 1)
    d = part_dir(paths, "dict", "es")
    bad = part_answer("dict")
    bad["similar"].pop()
    for n in (1, 2, 3):
        [created] = split_batches(paths, "dict", "es")
        [item] = read_json(created)
        if n == 1:
            assert "errors" not in item
        else:
            assert item["errors"] and item["previous"] == bad
        write_part_batch(d, n, [item], {words[0]: bad})
    assert split_batches(paths, "dict", "es") == []
    stuck = (d.dir / "stuck.md").read_text(encoding="utf-8")
    assert "similar:" in stuck and "split-batches --part dict --lang es --ids" in stuck
    write_part_batch(d, 3, [item], {words[0]: part_answer("dict")})
    assert split_batches(paths, "dict", "es") == [] and not (d.dir / "stuck.md").exists()


def test_failed_sentences_come_back_with_errors(tmp_path):
    paths, words = setup(tmp_path, 1)
    write_dict_part(paths, "es", words)
    bad = part_answer("sentences")
    bad["cloze"].pop()
    items = sentences_round(paths, "es", words, {words[0]: bad})
    [created] = split_batches(paths, "sentences", "es")
    assert read_json(created) == [{**items[0], "errors": ["cloze: 9 sentences, need 10"], "previous": bad}]


@pytest.mark.parametrize("part, kwargs, message", [
    ("dict", {"lang": "ru"}, "--lang: 'ru' is not one of hi, id, es, pt, vi, tr"),
    ("other", {"lang": "es"}, "--part: 'other' is not one of dict, sentences"),
    ("dict", {"lang": "es", "pilot": True}, "--pilot needs --run"),
    ("dict", {"lang": "es", "run": "x"}, "--run works only with --pilot"),
    ("dict", {"lang": "es", "ids": ["nosuch"]}, "nosuch: not in the dictionary"),
    ("dict", {"lang": "es", "limit": 0}, "--limit must be at least 1"),
    ("dict", {"lang": "es", "limit": 1, "ids": ["wordaa"]}, "--limit works only without --pilot and --ids"),
])
def test_argument_errors(tmp_path, part, kwargs, message):
    paths, words = setup(tmp_path, 3)
    with pytest.raises(ContentError, match=message):
        split_batches(paths, part, **kwargs)


def test_ids_of_word_without_a_card(tmp_path):
    paths, words = setup(tmp_path, 3)
    broken = make_card(words[0])
    broken["cloze"].pop()
    write_batch(paths, 2, {words[0]: broken})
    assert ids_of(split_batches(paths, "dict", "es")) == words[1:]
    with pytest.raises(ContentError, match=f"{words[0]}: no valid card to translate"):
        split_batches(paths, "dict", "es", ids=[words[0]])


@pytest.mark.parametrize("name", [BASELINE_RUN, "compare"])
@pytest.mark.parametrize("part", ["dict", "sentences"])
def test_pilot_run_name_is_reserved(tmp_path, part, name):
    paths, words = setup(tmp_path, 3)
    with pytest.raises(ContentError, match=f"--run: {name} is reserved"):
        split_batches(paths, part, "es", pilot=True, run=name, with_dict=False)


def test_split_batches_computes_english_cards_once(tmp_path, monkeypatch):
    import content.split.batches as batches_module
    import content.split.validate as validate_module

    paths, words = setup(tmp_path, 3)
    write_dict_part(paths, "es", words[:1])
    calls = []

    def counting(p):
        calls.append(1)
        return real(p)

    real = batches_module.english_cards
    monkeypatch.setattr(batches_module, "english_cards", counting)
    monkeypatch.setattr(validate_module, "english_cards", counting)
    split_batches(paths, "sentences", "es")
    assert len(calls) == 1

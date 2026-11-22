import pytest
from helpers import make_card, make_data, make_translation, names, write_batch, write_translation_batch

from content.assemble import assemble
from content.dictionary import POS, DictWord
from content.files import ContentError, read_json
from content.translate.rules import translation_item
from content.translate.validate import translation_dir

KEYS = ["id", "word", "forms", "pos", "level", "register", "freqRank",
        "translations", "definition", "examples", "collocations", "similar", "cloze"]


def mixed(n):
    return [(w, POS[i % len(POS)]) for i, w in enumerate(names(n))]


def test_assemble_writes_valid_cards_in_rank_order(tmp_path):
    lemmas = mixed(21)
    paths = make_data(tmp_path, lemmas)
    words = [w for w, _ in lemmas]
    write_batch(paths, 1, {w: make_card(w) for w in reversed(words)})
    assert assemble(paths).count == 21
    records = read_json(paths.words)
    assert [r["id"] for r in records] == words
    first = records[0]
    assert list(first) == KEYS
    assert (first["word"], first["pos"], first["level"], first["freqRank"]) == ("wordaa", "noun", "A1", 1)
    assert first["cloze"] == make_card("wordaa")["cloze"]
    assert paths.words.read_text(encoding="utf-8").startswith("[\n\t{")


def test_assemble_skips_invalid_and_missing_cards(tmp_path):
    lemmas = mixed(23)
    paths = make_data(tmp_path, lemmas)
    words = [w for w, _ in lemmas]
    bad = make_card(words[0])
    bad["cloze"].pop()
    write_batch(paths, 1, {words[0]: bad, **{w: make_card(w) for w in words[1:22]}})
    assert assemble(paths).count == 21
    ids = {r["id"] for r in read_json(paths.words)}
    assert words[0] not in ids and words[22] not in ids


def test_assemble_needs_three_words_per_pos(tmp_path):
    words = names(3)
    paths = make_data(tmp_path, [(w, "noun") for w in words])
    write_batch(paths, 1, {w: make_card(w) for w in words})
    paths.words.write_text("old", encoding="utf-8")
    with pytest.raises(ContentError, match="fewer than 3 words for verb, adjective, adverb, preposition, conjunction, pronoun"):
        assemble(paths)
    assert paths.words.read_text(encoding="utf-8") == "old"
    assert not paths.words_i18n.exists()


def cards_for_21(tmp_path):
    lemmas = mixed(21)
    paths = make_data(tmp_path, lemmas)
    write_batch(paths, 1, {w: make_card(w) for w, _ in lemmas})
    items = [translation_item(DictWord(w, pos, "A1", i + 1), make_card(w)) for i, (w, pos) in enumerate(lemmas)]
    return paths, [w for w, _ in lemmas], items


def test_words_json_bytes_do_not_change(tmp_path):
    paths, words, items = cards_for_21(tmp_path)
    assert assemble(paths).missing == dict.fromkeys(("hi", "id", "es", "pt", "vi", "tr"), 21)
    before = paths.words.read_bytes()
    d = translation_dir(paths, "es")
    write_translation_batch(d, 1, [items[0]], None, {words[0]: make_translation()})
    write_translation_batch(d, 2, [items[1]], {words[1]: make_translation()}, None)
    write_translation_batch(d, 3, [{**items[2], "source": "old"}], None, {words[2]: make_translation()})
    result = assemble(paths)
    assert paths.words.read_bytes() == before
    records = read_json(paths.words_i18n)
    assert [r["id"] for r in records] == words and list(records[0]) == KEYS
    assert [r["id"] for r in records if "es" in r["translations"]] == [words[0]]
    assert records[0]["examples"][0] == {"en": "Example 0 with wordaa.", "ru": "Пример.", "es": "Frase de ejemplo."}
    assert records[1]["translations"] == {"ru": make_card(words[1])["translations"]}
    assert result.count == 21
    assert result.missing == {"hi": 21, "id": 21, "es": 20, "pt": 21, "vi": 21, "tr": 21}
    assert paths.words_i18n.read_text(encoding="utf-8").startswith("[\n\t{")


def test_pilot_translations_are_not_assembled(tmp_path):
    paths, words, items = cards_for_21(tmp_path)
    d = translation_dir(paths, "es", "opus-low-20")
    write_translation_batch(d, 1, [items[0]], None, {words[0]: make_translation()})
    assert assemble(paths).missing["es"] == 21


def test_invalid_translation_is_not_assembled(tmp_path):
    paths, words, items = cards_for_21(tmp_path)
    tr = make_translation()
    tr["cloze"].pop()
    write_translation_batch(translation_dir(paths, "es"), 1, [items[0]], None, {words[0]: tr})
    assert assemble(paths).missing["es"] == 21

import pytest
from helpers import make_card, make_translation

from content.dictionary import DictWord
from content.translation_rules import NEW_LANGS, english_source, translation_item, validate_translation

W = DictWord("wordaa", "noun", "A1", 1)
ITEM = translation_item(W, make_card("wordaa"))


def test_item_has_english_only():
    assert list(ITEM) == ["word", "pos", "level", "register", "source", "definition", "examples", "collocations", "similar", "cloze"]
    assert ITEM["register"] == "neutral"
    assert ITEM["similar"] == ["alpha", "beta"] and len(ITEM["cloze"]) == 10
    assert "ru" not in str(ITEM) and "Пример" not in str(ITEM)


def test_source_ignores_russian_and_tracks_english():
    card = make_card("wordaa")
    ru_edit = make_card("wordaa")
    ru_edit["examples"][0]["ru"] = "Другое."
    en_edit = make_card("wordaa")
    en_edit["cloze"][0]["options"] = ["a", "b", "c"]
    assert english_source(W, ru_edit) == english_source(W, card) != english_source(W, en_edit)


def test_source_tracks_part_of_speech_and_ignores_level():
    card = make_card("wordaa")
    assert english_source(DictWord("wordaa", "noun", "C2", 9), card) == english_source(W, card)
    assert english_source(DictWord("wordaa", "verb", "A1", 1), card) != english_source(W, card)


@pytest.mark.parametrize("lang", NEW_LANGS)
def test_valid_translation_passes(lang):
    assert validate_translation(lang, ITEM, make_translation(lang)) == []


def test_sentence_counts_follow_english():
    tr = make_translation()
    tr["examples"].pop()
    tr["cloze"].append("texto extra largo")
    assert validate_translation("es", ITEM, tr) == ["examples: 2 sentences, need 3", "cloze: 11 sentences, need 10"]


def test_russian_leak_is_caught():
    tr = make_translation()
    tr["similar"][0] = "первое близкое слово"
    assert "similar[0]: Cyrillic letters; write in es" in validate_translation("es", ITEM, tr)


def test_hindi_needs_devanagari():
    assert "examples[0]: no Devanagari; write in hi" in validate_translation("hi", ITEM, make_translation("es"))


def test_translation_limits():
    tr = make_translation()
    tr["translations"] = [
        {"text": "casa", "share": 50},
        {"text": "casa", "share": 20},
        *({"text": f"t{i}", "share": 10} for i in range(3)),
    ]
    errors = validate_translation("es", ITEM, tr)
    assert "translations: 5 items, need 1–4" in errors and "translations: repeats 'casa'" in errors


def test_note_and_braces_rules():
    tr = make_translation()
    tr["similar"][1] = "beta es otra cosa distinta"
    tr["cloze"][0] = "texto {{casa}}"
    errors = validate_translation("es", ITEM, tr)
    assert "similar[1]: note starts with 'beta'" in errors
    assert "cloze[0]: no braces; translate the sentence with the gap filled" in errors


def test_shape_errors():
    assert validate_translation("es", ITEM, []) == ["translation: not an object"]
    tr = make_translation()
    del tr["cloze"]
    tr["source"] = "x"
    assert validate_translation("es", ITEM, tr) == ["translation: missing cloze", "translation: unexpected source"]


def test_note_may_start_with_a_longer_word_that_begins_like_the_similar_one():
    item = {**ITEM, "similar": ["in", "so"]}
    tr = make_translation()
    tr["similar"] = ["indica que algo está dentro", "So se usa de otra manera"]
    assert validate_translation("es", item, tr) == ["similar[1]: note starts with 'so'"]

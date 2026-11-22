from helpers import make_card, make_translation

from content.dictionary import DictWord
from content.paths import Paths
from content.split.parts import FIELDS, PARTS, dict_item, sentences_item, validate_part
from content.translate.rules import translation_item

W = DictWord("wordaa", "noun", "A1", 1)
CARD = make_card("wordaa")
TR = make_translation("es")
DICT_ANSWER = {"translations": TR["translations"], "similar": TR["similar"]}
SENTENCES_ANSWER = {"examples": TR["examples"], "cloze": TR["cloze"]}


def test_parts_and_fields():
    assert PARTS == ("dict", "sentences")
    assert FIELDS == {"dict": ("translations", "similar"), "sentences": ("examples", "cloze")}


def test_dict_item_is_the_old_item():
    assert dict_item(W, CARD) == translation_item(W, CARD)


def test_sentences_item_keys():
    keys = ["word", "pos", "level", "register", "source", "definition", "examples", "cloze"]
    assert list(sentences_item(W, CARD, TR["translations"])) == [*keys, "translations"]
    item = sentences_item(W, CARD, None)
    assert list(item) == keys
    assert "similar" not in item and "collocations" not in item
    assert item["examples"] == [x["en"] for x in CARD["examples"]] and len(item["cloze"]) == 10
    assert sentences_item(W, CARD, TR["translations"])["translations"] == TR["translations"]


def test_sentences_source_follows_translations():
    other = [{"text": "vivienda", "share": 100}]
    a = sentences_item(W, CARD, TR["translations"])["source"]
    assert a == sentences_item(W, CARD, [dict(t) for t in TR["translations"]])["source"]
    assert a != sentences_item(W, CARD, other)["source"]
    assert sentences_item(W, CARD, None)["source"] != a


def test_validate_dict_part():
    assert validate_part("dict", "es", dict_item(W, CARD), DICT_ANSWER) == []


def test_validate_sentences_part():
    assert validate_part("sentences", "es", sentences_item(W, CARD, None), SENTENCES_ANSWER) == []


def test_part_rejects_the_other_parts_fields():
    errors = validate_part("sentences", "es", sentences_item(W, CARD, None), {**SENTENCES_ANSWER, "translations": TR["translations"]})
    assert "translation: unexpected translations" in errors
    errors = validate_part("dict", "es", dict_item(W, CARD), {"translations": TR["translations"]})
    assert "translation: missing similar" in errors
    assert validate_part("dict", "es", dict_item(W, CARD), [1]) == ["translation: not an object"]


def test_part_keeps_old_field_rules():
    bad_cloze = {**SENTENCES_ANSWER, "cloze": ["Frase {{casa}}."] + TR["cloze"][1:]}
    assert "cloze[0]: no braces; translate the sentence with the gap filled" in validate_part(
        "sentences", "es", sentences_item(W, CARD, None), bad_cloze
    )
    bad_note = {**DICT_ANSWER, "similar": ["Первое слово рядом", TR["similar"][1]]}
    assert "similar[0]: Cyrillic letters; write in es" in validate_part("dict", "es", dict_item(W, CARD), bad_note)


def test_split_paths(tmp_path):
    paths = Paths(tmp_path)
    assert paths.split_root("dict") == tmp_path / "gen/translate-dict"
    assert paths.split_pilot_root("sentences") == tmp_path / "gen/pilot-sentences"
    assert paths.split_compare_dir("dict", "r1", "es") == tmp_path / "gen/pilot-dict/compare/r1/es"

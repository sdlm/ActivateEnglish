import json
from pathlib import Path

from content.dictionary import DictWord
from content.translate.rules import NEW_LANGS, translation_item, validate_translation

PROMPTS = Path(__file__).resolve().parents[2] / "prompts"


def test_translate_examples_pass_the_validator():
    cards = json.loads((PROMPTS / "card-examples.json").read_text(encoding="utf-8"))
    words = {i["word"].lower(): DictWord(i["word"], i["pos"], i["level"], i["freqRank"]) for i in cards["input"]}
    data = json.loads((PROMPTS / "translate" / "translate-examples.json").read_text(encoding="utf-8"))
    items = {id_: translation_item(words[id_], cards["output"][id_]) for id_ in words}
    assert data["input"] == list(items.values())
    assert list(data["output"]) == list(NEW_LANGS)
    for lang, by_id in data["output"].items():
        assert set(by_id) == set(items), lang
        for id_, tr in by_id.items():
            assert validate_translation(lang, items[id_], tr) == [], (lang, id_)

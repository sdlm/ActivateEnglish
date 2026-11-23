import json
from pathlib import Path

from content.dictionary import DictWord
from content.split.parts import FIELDS, dict_item, sentences_item, validate_part
from content.translate.rules import NEW_LANGS

PROMPTS = Path(__file__).resolve().parents[2] / "prompts"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _cards() -> tuple[dict[str, DictWord], dict]:
    cards = _load(PROMPTS / "card-examples.json")
    words = {i["word"].lower(): DictWord(i["word"], i["pos"], i["level"], i["freqRank"]) for i in cards["input"]}
    return words, cards["output"]


def test_split_examples_pass_the_validator():
    words, cards = _cards()
    old = _load(PROMPTS / "translate" / "translate-examples.json")
    dict_data = _load(PROMPTS / "translate-dict" / "examples.json")
    sentences_data = _load(PROMPTS / "translate-sentences" / "examples.json")

    dict_items = {id_: dict_item(words[id_], cards[id_]) for id_ in words}
    assert dict_data["input"] == list(dict_items.values())
    assert list(dict_data["output"]) == list(NEW_LANGS)
    assert list(sentences_data["input"]) == list(NEW_LANGS)
    assert list(sentences_data["output"]) == list(NEW_LANGS)

    for lang in NEW_LANGS:
        old_by_id = old["output"][lang]
        sentences_items = {
            id_: sentences_item(words[id_], cards[id_], old_by_id[id_]["translations"]) for id_ in words
        }
        assert sentences_data["input"][lang] == list(sentences_items.values()), lang
        for part, items, data in (
            ("dict", dict_items, dict_data),
            ("sentences", sentences_items, sentences_data),
        ):
            answers = data["output"][lang]
            assert set(answers) == set(items), (part, lang)
            for id_, tr in answers.items():
                assert list(tr) == list(FIELDS[part]), (part, lang, id_)
                assert tr == {k: old_by_id[id_][k] for k in FIELDS[part]}, (part, lang, id_)
                assert validate_part(part, lang, items[id_], tr) == [], (part, lang, id_)


def test_split_variants_are_one_section_each():
    expected = {
        "dict": [
            "d2-shares.md",
            "d3-contrast.md",
            "d4-form.md",
            "d5-similar-first.md",
            "d6-check.md",
            "d7-guard.md",
            "d8-contrast-rules.md",
        ],
        "sentences": ["s2-situation.md", "s3-errors.md", "s4-selfcheck.md", "s5-native-first.md"],
    }
    for part, names in expected.items():
        variants = PROMPTS / f"translate-{part}" / "variants"
        assert sorted(p.name for p in variants.glob("*.md") if p.name != "NOTES.md") == names
        assert (variants / "NOTES.md").exists()
        for path in (variants / n for n in names):
            lines = path.read_text(encoding="utf-8").splitlines()
            assert [x for x in lines if x.startswith("# ")] == [], path.name
            assert sum(x.startswith("## ") for x in lines) == 1, path.name
            assert lines[0].startswith("## "), path.name

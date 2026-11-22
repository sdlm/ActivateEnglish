"""The translation of a card into one language, split into two parts translated separately.

"dict" is `translations` + `similar`, "sentences" is `examples` + `cloze`. The sentences are translated after the
dictionary part and see its `translations`, so a sentence uses the word the way the card translates it.
Each part has its own translator input (dict_item, sentences_item) and its own answer check (validate_part).
"""

import hashlib
import json

from ..dictionary import DictWord
from ..translate.rules import _notes, _sentences, _word_translations, english_source, translation_item

PARTS = ("dict", "sentences")
FIELDS = {"dict": ("translations", "similar"), "sentences": ("examples", "cloze")}


def dict_item(word: DictWord, card: dict) -> dict:
    """Translator input for the dictionary part: the same as for the whole translation."""
    return translation_item(word, card)


def sentences_item(word: DictWord, card: dict, translations: list[dict] | None) -> dict:
    """Translator input for the sentences part: the sentences and, when known, the word's translations.

    `source` covers the English part and `translations`: a new dictionary part makes the sentences stale.
    """
    key = {"english": english_source(word, card), "translations": translations}
    source = hashlib.sha256(json.dumps(key, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:16]
    item = {
        "word": word.word,
        "pos": word.pos,
        "level": word.level,
        "register": card["register"],
        "source": source,
        "definition": card["definition"],
        "examples": [x["en"] for x in card["examples"]],
        "cloze": [c["en"] for c in card["cloze"]],
    }
    if translations is not None:
        item["translations"] = translations
    return item


def validate_part(part: str, lang: str, item: dict, tr: object) -> list[str]:
    """`item` is the input of `part` the answer is for; `tr` is the translator's answer, with FIELDS[part] only."""
    if not isinstance(tr, dict):
        return ["translation: not an object"]
    fields = FIELDS[part]
    errors: list[str] = []
    if missing := [k for k in fields if k not in tr]:
        errors.append(f"translation: missing {', '.join(missing)}")
    if extra := [k for k in tr if k not in fields]:
        errors.append(f"translation: unexpected {', '.join(extra)}")
    # Fields that are present are checked even when others are missing: one fix round fixes more.
    if "translations" in fields and "translations" in tr:
        _word_translations(lang, tr["translations"], errors)
    if "examples" in fields and "examples" in tr:
        _sentences(lang, "examples", tr["examples"], len(item["examples"]), errors)
    if "similar" in fields and "similar" in tr:
        _notes(lang, tr["similar"], item["similar"], errors)
    if "cloze" in fields and "cloze" in tr:
        _sentences(lang, "cloze", tr["cloze"], len(item["cloze"]), errors)
    return errors

"""Translations of a card into one language: what the translator sees, what it answers, and the rules for the answer.

The translator sees only the English part of a card (translation_item) and answers with TRANSLATION_FIELDS:
`translations` as in the card, `examples` / `similar` / `cloze` as lists of strings in the order of the English ones.
validate_translation returns readable errors, empty when the translation passes.
"""

import hashlib
import json
import re

from ..dictionary import DictWord
from ..rules import _filled, _translations

LANGS = ("ru", "hi", "id", "es", "pt", "vi", "tr")  # the order of language keys everywhere in words.i18n.json
NEW_LANGS = LANGS[1:]  # ru is already in the cards
TRANSLATION_FIELDS = ("translations", "examples", "similar", "cloze")
MAX_TRANSLATIONS = 4

CYRILLIC = re.compile(r"[Ѐ-ӿ]")
DEVANAGARI = re.compile(r"[ऀ-ॿ]")
LATIN = re.compile(r"[A-Za-zÀ-ɏḀ-ỿ]")


def english_source(word: DictWord, card: dict) -> str:
    """Fingerprint of the English part of a card; a translation made from another fingerprint is stale.

    The part of speech is in: translations are of that part of speech. Russian texts and `level` are left out:
    neither changes what a translator writes, and `level` moves with any edit of pos.json.
    """
    english = {
        "pos": word.pos,
        "forms": card["forms"],
        "register": card["register"],
        "definition": card["definition"],
        "examples": [x["en"] for x in card["examples"]],
        "collocations": card["collocations"],
        "similar": [s["word"] for s in card["similar"]],
        "cloze": [{"en": c["en"], "options": c["options"], "alsoFits": c["alsoFits"]} for c in card["cloze"]],
    }
    text = json.dumps(english, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def translation_item(word: DictWord, card: dict) -> dict:
    """Translator input for one word: English only, from a card that passes validate_card."""
    return {
        "word": word.word,
        "pos": word.pos,
        "level": word.level,
        "register": card["register"],
        "source": english_source(word, card),
        "definition": card["definition"],
        "examples": [x["en"] for x in card["examples"]],
        "collocations": card["collocations"],
        "similar": [s["word"] for s in card["similar"]],
        "cloze": [c["en"] for c in card["cloze"]],
    }


def validate_translation(lang: str, item: dict, tr: object) -> list[str]:
    """`item` is the translation_item the translation answers; `tr` is the translator's answer for it."""
    if not isinstance(tr, dict):
        return ["translation: not an object"]
    errors: list[str] = []
    if missing := [k for k in TRANSLATION_FIELDS if k not in tr]:
        errors.append(f"translation: missing {', '.join(missing)}")
    if extra := [k for k in tr if k not in TRANSLATION_FIELDS]:
        errors.append(f"translation: unexpected {', '.join(extra)}")
    # Fields that are present are checked even when others are missing: one fix round fixes more.
    if "translations" in tr:
        _word_translations(lang, tr["translations"], errors)
    if "examples" in tr:
        _sentences(lang, "examples", tr["examples"], len(item["examples"]), errors)
    if "similar" in tr:
        _notes(lang, tr["similar"], item["similar"], errors)
    if "cloze" in tr:
        _sentences(lang, "cloze", tr["cloze"], len(item["cloze"]), errors)
    return errors


def _script(lang: str, at: str, text: str, errors: list[str]) -> None:
    """The text is written in the language's script; Cyrillic means Russian leaked in."""
    if CYRILLIC.search(text):
        errors.append(f"{at}: Cyrillic letters; write in {lang}")
    elif lang == "hi":
        if not DEVANAGARI.search(text):
            errors.append(f"{at}: no Devanagari; write in hi")
    elif not LATIN.search(text):
        errors.append(f"{at}: no Latin letters; write in {lang}")


def _word_translations(lang: str, items: object, errors: list[str]) -> None:
    before = len(errors)
    _translations(items, errors)  # shape and shares, as for the Russian ones
    if len(errors) > before and not _is_translation_list(items):
        return
    if len(items) > MAX_TRANSLATIONS:
        errors.append(f"translations: {len(items)} items, need 1–{MAX_TRANSLATIONS}")
    seen: set[str] = set()
    for i, t in enumerate(items):
        text = t["text"].strip()
        if text.lower() in seen:
            errors.append(f"translations: repeats {text!r}")
        seen.add(text.lower())
        _script(lang, f"translations[{i}]", text, errors)


def _is_translation_list(items: object) -> bool:
    return isinstance(items, list) and all(isinstance(t, dict) and _filled(t.get("text")) for t in items)


def _sentences(lang: str, field: str, items: object, need: int, errors: list[str]) -> None:
    if not isinstance(items, list):
        errors.append(f"{field}: must be a list of strings, one per English sentence")
        return
    if len(items) != need:
        errors.append(f"{field}: {len(items)} sentences, need {need}")
        return
    for i, text in enumerate(items):
        at = f"{field}[{i}]"
        if not _filled(text):
            errors.append(f"{at}: must be a non-empty string")
            continue
        if "{" in text or "}" in text:
            if field == "cloze":
                errors.append(f"{at}: no braces; translate the sentence with the gap filled")
            else:
                errors.append(f"{at}: braces are only for Cloze gaps")
        _script(lang, at, text, errors)


def _notes(lang: str, items: object, words: list[str], errors: list[str]) -> None:
    if not isinstance(items, list):
        errors.append("similar: must be a list of strings, one note per similar word")
        return
    if len(items) != len(words):
        errors.append(f"similar: {len(items)} notes, need {len(words)}")
        return
    for i, (note, word) in enumerate(zip(items, words)):
        at = f"similar[{i}]"
        if not _filled(note):
            errors.append(f"{at}: must be a non-empty string")
            continue
        if len(note) <= 10:
            errors.append(f"{at}: note must be longer than 10 characters")
        # The card prints «word — note», so the note must not start with the word again.
        # As a whole word: «indica que…» does not start with `in`.
        if re.match(re.escape(word) + r"(?!\w)", note, re.IGNORECASE):
            errors.append(f"{at}: note starts with {word!r}")
        _script(lang, at, note, errors)

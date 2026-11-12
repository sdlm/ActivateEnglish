"""The record of data/words.i18n.json: a words.json record with the texts of every language side by side."""

from .translation_rules import LANGS


def i18n_record(record: dict, by_lang: dict[str, dict]) -> dict:
    """`record` is a words.json record (its texts are Russian); `by_lang` holds valid translations by language code.

    The English part and the key order stay as they are. Languages go in LANGS order, only those present.
    """
    langs = [lang for lang in LANGS[1:] if lang in by_lang]
    return {
        **record,
        "translations": {"ru": record["translations"], **{lang: by_lang[lang]["translations"] for lang in langs}},
        "examples": [
            {"en": x["en"], "ru": x["ru"], **{lang: by_lang[lang]["examples"][i] for lang in langs}}
            for i, x in enumerate(record["examples"])
        ],
        "similar": [
            {"word": s["word"], "note": {"ru": s["note"], **{lang: by_lang[lang]["similar"][i] for lang in langs}}}
            for i, s in enumerate(record["similar"])
        ],
        "cloze": [
            {
                "en": c["en"],
                "ru": c["ru"],
                **{lang: by_lang[lang]["cloze"][i] for lang in langs},
                "options": c["options"],
                "alsoFits": c["alsoFits"],
            }
            for i, c in enumerate(record["cloze"])
        ],
    }

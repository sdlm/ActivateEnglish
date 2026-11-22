from helpers import make_card, make_translation

from content.translate.i18n import i18n_record


def record():
    card = make_card("wordaa")
    return {"id": "wordaa", "word": "wordaa", "forms": [], "pos": "noun", "level": "A1", "register": "neutral",
            "freqRank": 1, **{k: card[k] for k in ("translations", "definition", "examples", "collocations", "similar", "cloze")}}


def test_languages_sit_next_to_english_in_lang_order():
    es, hi = make_translation("es"), make_translation("hi")
    r = i18n_record(record(), {"es": es, "hi": hi})
    assert list(r) == list(record())
    assert list(r["translations"]) == ["ru", "hi", "es"] and r["translations"]["es"] == es["translations"]
    assert list(r["examples"][0]) == ["en", "ru", "hi", "es"] and r["examples"][0]["hi"] == hi["examples"][0]
    assert r["similar"][1] == {"word": "beta", "note": {"ru": "второе близкое слово", "hi": hi["similar"][1], "es": es["similar"][1]}}
    assert list(r["cloze"][9]) == ["en", "ru", "hi", "es", "options", "alsoFits"]


def test_russian_only_record():
    r = i18n_record(record(), {})
    assert r["translations"] == {"ru": record()["translations"]}
    assert r["examples"] == record()["examples"]


def test_english_part_is_untouched():
    r = i18n_record(record(), {"es": make_translation("es")})
    src = record()
    for key in ("id", "word", "forms", "pos", "level", "register", "freqRank", "definition", "collocations"):
        assert r[key] == src[key]
    assert [c["en"] for c in r["cloze"]] == [c["en"] for c in src["cloze"]]
    assert r["cloze"][0]["options"] == src["cloze"][0]["options"] and r["cloze"][0]["alsoFits"] == []

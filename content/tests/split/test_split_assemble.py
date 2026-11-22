from helpers import make_card, make_data, make_translation, names, write_batch, write_translation_batch
from split_helpers import part_answer, write_part_batch

from content.assemble import assemble
from content.dictionary import POS, DictWord
from content.files import read_json
from content.split.validate import part_dir, part_items
from content.translate.rules import translation_item
from content.translate.validate import translation_dir


def setup(tmp_path, n=21):
    lemmas = [(w, POS[i % len(POS)]) for i, w in enumerate(names(n))]
    paths = make_data(tmp_path, lemmas)
    words = [w for w, _ in lemmas]
    write_batch(paths, 1, {w: make_card(w) for w in words})
    return paths, words, lemmas


def legacy(paths, lemmas, word, translation):
    i, pos = next((i, p) for i, (w, p) in enumerate(lemmas) if w == word)
    item = translation_item(DictWord(word, pos, "A1", i + 1), make_card(word))
    write_translation_batch(translation_dir(paths, "es"), 1, [item], None, {word: translation})


def write_dict(paths, words, answer):
    items = part_items(paths, "dict", "es")
    write_part_batch(part_dir(paths, "dict", "es"), 1, [items[w] for w in words], {w: answer for w in words})


def write_sentences(paths, words, answer, num=1):
    items = part_items(paths, "sentences", "es")
    write_part_batch(part_dir(paths, "sentences", "es"), num, [items[w] for w in words], {w: answer for w in words})


def es_of(paths, word):
    record = next(r for r in read_json(paths.words_i18n) if r["id"] == word)
    return record


def old_translation():
    tr = make_translation("es")
    tr["examples"] = ["Frase vieja."] * 3
    tr["translations"] = [{"text": "viejo", "share": 100}]
    return tr


def test_assemble_prefers_legacy(tmp_path):
    paths, words, lemmas = setup(tmp_path)
    legacy(paths, lemmas, words[0], old_translation())
    new_sent = {**part_answer("sentences"), "examples": ["Frase nueva."] * 3}
    write_dict(paths, words[:1], {"translations": [{"text": "nuevo", "share": 100}], "similar": part_answer("dict")["similar"]})
    write_sentences(paths, words[:1], new_sent)
    result = assemble(paths)
    record = es_of(paths, words[0])
    assert record["examples"][0]["es"] == "Frase vieja."
    assert record["translations"]["es"] == [{"text": "viejo", "share": 100}]
    assert result.missing["es"] == 20


def test_assemble_uses_split_parts(tmp_path):
    paths, words, _ = setup(tmp_path)
    write_dict(paths, words[:2], part_answer("dict"))
    write_sentences(paths, words[:2], part_answer("sentences"))
    result = assemble(paths)
    record = es_of(paths, words[1])
    assert record["examples"][0]["es"] == "Frase de ejemplo."
    assert record["translations"]["es"] == make_translation("es")["translations"]
    assert record["cloze"][0]["es"] == "Frase traducida."
    assert [r["id"] for r in read_json(paths.words_i18n) if "es" in r["translations"]] == words[:2]
    assert result.missing["es"] == 19


def test_assemble_falls_back_when_legacy_stale(tmp_path):
    paths, words, lemmas = setup(tmp_path)
    i, pos = 0, lemmas[0][1]
    item = translation_item(DictWord(words[0], pos, "A1", 1), make_card(words[0]))
    write_translation_batch(translation_dir(paths, "es"), 1, [{**item, "source": "old"}], None, {words[0]: old_translation()})
    write_dict(paths, words[:1], part_answer("dict"))
    write_sentences(paths, words[:1], part_answer("sentences"))
    result = assemble(paths)
    assert es_of(paths, words[0])["examples"][0]["es"] == "Frase de ejemplo."
    assert result.missing["es"] == 20


def test_assemble_needs_both_parts(tmp_path):
    paths, words, _ = setup(tmp_path)
    write_dict(paths, words[:1], part_answer("dict"))
    result = assemble(paths)
    assert "es" not in es_of(paths, words[0])["translations"]
    assert result.missing["es"] == 21
    write_sentences(paths, words[:1], part_answer("sentences"))
    assert assemble(paths).missing["es"] == 20


def test_assemble_skips_stale_sentences(tmp_path):
    paths, words, _ = setup(tmp_path)
    write_dict(paths, words[:1], part_answer("dict"))
    write_sentences(paths, words[:1], part_answer("sentences"))
    # the dictionary part is translated again: the sentences were made for the old one
    other = {**part_answer("dict"), "translations": [{"text": "otra", "share": 100}]}
    write_part_batch(part_dir(paths, "dict", "es"), 2, [part_items(paths, "dict", "es")[words[0]]], {words[0]: other})
    result = assemble(paths)
    assert "es" not in es_of(paths, words[0])["translations"]
    assert result.missing["es"] == 21


def test_assemble_computes_english_cards_once(tmp_path, monkeypatch):
    import content.assemble as assemble_module
    import content.split.validate as validate_module

    paths, words, lemmas = setup(tmp_path)
    write_dict(paths, words[:2], part_answer("dict"))
    write_sentences(paths, words[:2], part_answer("sentences"))
    calls = []

    def counting(p):
        calls.append(1)
        return real(p)

    real = assemble_module.english_cards
    monkeypatch.setattr(assemble_module, "english_cards", counting)
    monkeypatch.setattr(validate_module, "english_cards", counting)
    assemble(paths)
    assert len(calls) == 1

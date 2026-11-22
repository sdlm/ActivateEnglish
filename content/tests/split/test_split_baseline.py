import pytest
from content.dictionary import DictWord
from content.files import ContentError, read_json
from content.split.baseline import write_baseline
from content.split.batches import BASELINE_RUN, pilot_ids
from content.split.parts import FIELDS
from content.split.validate import part_dir, validate_part_lang
from content.translate.rules import translation_item
from content.translate.validate import translation_dir
from helpers import (
    make_card,
    make_data,
    make_translation,
    names,
    write_batch,
    write_translation_batch,
)


def setup(tmp_path, lang="es", n=45):
    words = names(n)
    paths = make_data(tmp_path, [(w, "noun") for w in words])
    write_batch(paths, 1, {w: make_card(w) for w in words})
    items = [translation_item(DictWord(w, "noun", "A1", i + 1), make_card(w)) for i, w in enumerate(words)]
    reviewed = {w: make_translation(lang) for w in words}
    # The first word is told apart by its translation text, to see that the answers are sliced, not regenerated.
    reviewed[words[0]]["translations"] = [{"text": "único", "share": 85}, {"text": "otro", "share": 15}]
    write_translation_batch(translation_dir(paths, lang, BASELINE_RUN), 1, items, None, reviewed)
    return paths, words, reviewed


def test_baseline_splits_reviewed_translations(tmp_path):
    paths, words, reviewed = setup(tmp_path)
    chosen = pilot_ids(paths, "es")
    created = write_baseline(paths, "es")
    dict_d, sent_d = part_dir(paths, "dict", "es", BASELINE_RUN), part_dir(paths, "sentences", "es", BASELINE_RUN)
    assert created == [dict_d.in_path(1), dict_d.in_path(2), sent_d.in_path(1), sent_d.in_path(2)]
    for part, d in (("dict", dict_d), ("sentences", sent_d)):
        assert [len(read_json(d.in_path(n))) for n in (1, 2)] == [20, 20]
        asked = [item["word"] for n in (1, 2) for item in read_json(d.in_path(n))]
        assert asked == chosen
        for n in (1, 2):
            for id_, answer in read_json(d.out_path(n)).items():
                assert answer == {k: reviewed[id_][k] for k in FIELDS[part]}
        report = validate_part_lang(paths, part, "es", run=BASELINE_RUN)
        assert (report.valid, report.invalid, report.stale, report.missing) == (40, {}, [], 0)


def test_baseline_sentences_carry_own_translations(tmp_path):
    paths, words, reviewed = setup(tmp_path, "hi")
    write_baseline(paths, "hi")
    d = part_dir(paths, "sentences", "hi", BASELINE_RUN)
    items = [item for n in (1, 2) for item in read_json(d.in_path(n))]
    assert len(items) == 40
    for item in items:
        assert item["translations"] == reviewed[item["word"]]["translations"]
    dict_items = [item for n in (1, 2) for item in read_json(part_dir(paths, "dict", "hi", BASELINE_RUN).in_path(n))]
    assert all("translations" not in item for item in dict_items)


@pytest.mark.parametrize("existing", ["dict", "sentences"])
def test_baseline_refuses_existing_run(tmp_path, existing):
    paths, words, _ = setup(tmp_path)
    other = "sentences" if existing == "dict" else "dict"
    taken = part_dir(paths, existing, "es", BASELINE_RUN)
    taken.dir.mkdir(parents=True)
    with pytest.raises(ContentError, match=BASELINE_RUN):
        write_baseline(paths, "es")
    assert not part_dir(paths, other, "es", BASELINE_RUN).dir.exists()  # nothing written
    assert list(taken.dir.iterdir()) == []

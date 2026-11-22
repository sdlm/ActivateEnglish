import pytest
from helpers import make_card, make_data, names, write_batch
from split_helpers import part_answer, write_part_batch

from content.files import ContentError, read_json
from content.split.batches import split_batches
from content.split.halves import HIGH_MAX_RANK, half_of, read_halves
from content.split.validate import part_dir
from content.translate.batches import stuck_path


def setup(tmp_path, n):
    words = names(n)
    paths = make_data(tmp_path, [(w, "noun") for w in words])
    write_batch(paths, 1, {w: make_card(w) for w in words})
    return paths, words


def ids_of(created):
    return [item["word"] for p in created for item in read_json(p)]


def boundary(monkeypatch, rank):
    monkeypatch.setattr("content.split.halves.HIGH_MAX_RANK", rank)


def test_half_of_boundary_is_inclusive():
    assert HIGH_MAX_RANK == 1435
    assert half_of(1435) == "high" and half_of(1436) == "low" and half_of(1) == "high"


def test_batches_never_mix_halves(tmp_path, monkeypatch):
    boundary(monkeypatch, 12)
    paths, words = setup(tmp_path, 25)
    created = split_batches(paths, "dict", "es")
    assert [len(read_json(p)) for p in created] == [12, 13]
    assert ids_of(created[:1]) == words[:12]
    assert read_halves(part_dir(paths, "dict", "es")) == {1: "high", 2: "low"}


def test_ids_batches_split_by_half(tmp_path, monkeypatch):
    boundary(monkeypatch, 2)
    paths, words = setup(tmp_path, 4)
    created = split_batches(paths, "dict", "es", ids=[words[3], words[0]])
    assert [ids_of([p]) for p in created] == [[words[0]], [words[3]]]  # high first
    assert read_halves(part_dir(paths, "dict", "es")) == {1: "high", 2: "low"}


def test_half_takes_only_its_words(tmp_path, monkeypatch):
    boundary(monkeypatch, 30)
    paths, words = setup(tmp_path, 45)
    assert [len(read_json(p)) for p in split_batches(paths, "dict", "es", half="low")] == [15]
    assert [len(read_json(p)) for p in split_batches(paths, "dict", "es", half="high")] == [20, 10]
    assert split_batches(paths, "dict", "es") == []  # pending batches of both halves block their words
    assert read_halves(part_dir(paths, "dict", "es")) == {1: "low", 2: "high", 3: "high"}


def test_limit_counts_batches_of_both_halves(tmp_path, monkeypatch):
    boundary(monkeypatch, 3)
    paths, words = setup(tmp_path, 6)
    assert [ids_of([p]) for p in split_batches(paths, "dict", "es", limit=1)] == [words[:3]]


def test_stuck_md_keeps_the_other_half(tmp_path, monkeypatch):
    boundary(monkeypatch, 1)
    paths, words = setup(tmp_path, 2)
    d = part_dir(paths, "dict", "es")
    bad = part_answer("dict")
    bad["similar"].pop()
    for n in (1, 2, 3):
        [created] = split_batches(paths, "dict", "es", half="high")
        [item] = read_json(created)
        write_part_batch(d, n, [item], {words[0]: bad})
    split_batches(paths, "dict", "es", half="low")
    stuck = stuck_path(d).read_text(encoding="utf-8")
    assert f"## {words[0]} (noun)" in stuck


@pytest.mark.parametrize(
    "kwargs, message",
    [
        ({"half": "mid"}, "--half: 'mid' is not one of high, low"),
        ({"half": "high", "ids": ["wordaa"]}, "--half works only without --pilot and --ids"),
        ({"half": "high", "pilot": True, "run": "r"}, "--half works only without --pilot and --ids"),
    ],
)
def test_half_argument_errors(tmp_path, kwargs, message):
    paths, _ = setup(tmp_path, 1)
    with pytest.raises(ContentError, match=message):
        split_batches(paths, "dict", "es", **kwargs)

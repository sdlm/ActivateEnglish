from pathlib import Path

from content.files import write_json
from content.store import REVIEW_STAGES, BatchDir, in_path_for


def review_dir(tmp_path):
    return BatchDir(tmp_path / "es", REVIEW_STAGES)


def test_review_stages_pending_until_reviewed(tmp_path):
    d = review_dir(tmp_path)
    for n in (1, 2, 3):
        write_json(d.in_path(n), [{"word": "house", "source": "s1"}])
    write_json(d.out_path(2, ".json"), {"house": {}})
    write_json(d.out_path(3, ".json"), {"house": {}})
    write_json(d.out_path(3), {"house": {"v": 3}})
    assert d.pending() == [1, 2]
    assert d.missing(".json") == [1]
    assert d.missing(".reviewed.json") == [2]
    assert [(v.num, v.source) for v in d.versions()["house"]] == [(3, "s1")]


def test_next_number_counts_reviewed_outputs(tmp_path):
    d = review_dir(tmp_path)
    write_json(d.dir / "004.reviewed.json", {})
    assert d.next_number() == 5


def test_in_path_for_every_output_name():
    for name in ("007.json", "007.draft.json", "007.reviewed.json", "007.review.draft.json"):
        assert in_path_for(Path("x") / name) == Path("x") / "007.in.json"


def test_card_versions_have_no_source(tmp_path):
    d = BatchDir(tmp_path / "cards")
    write_json(d.in_path(1), [{"word": "house"}])
    write_json(d.out_path(1), {"house": {}})
    assert d.versions()["house"][0].source is None

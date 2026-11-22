"""Builders for the batches of the split translation parts."""

from helpers import make_translation

from content.files import write_json
from content.split.parts import FIELDS


def part_answer(part: str, lang: str = "es") -> dict:
    """A translator's answer for `part` that passes validate_part: the fields of the part from make_translation."""
    tr = make_translation(lang)
    return {k: tr[k] for k in FIELDS[part]}


def write_part_batch(d, num: int, items: list[dict], answers: dict | None) -> None:
    """Batch `num` of a part in a BatchDir: its input and, unless None, its output."""
    write_json(d.in_path(num), items)
    if answers is not None:
        write_json(d.out_path(num), answers)

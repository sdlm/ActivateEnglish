"""The two frequency halves of the dictionary: frequent words go to one model, rare words to another.

The boundary is a fixed freqRank, not recomputed from the dictionary: adding or dropping cards must not move a word
into the other half between its tries. `high` is freqRank ≤ HIGH_MAX_RANK (the first 1367 of 2733 words), `low` the
rest. Every batch belongs to one half; halves.json in the language directory says which.
"""

from pathlib import Path

from ..files import read_json, write_json
from ..store import BatchDir

HIGH_MAX_RANK = 1435
HALVES = ("high", "low")


def half_of(rank: int) -> str:
    return "high" if rank <= HIGH_MAX_RANK else "low"


def halves_path(d: BatchDir) -> Path:
    return d.dir / "halves.json"


def read_halves(d: BatchDir) -> dict[int, str]:
    path = halves_path(d)
    return {int(num): half for num, half in read_json(path).items()} if path.exists() else {}


def record_halves(d: BatchDir, new: dict[int, str]) -> None:
    """Adds the halves of new batches to halves.json, keeping the earlier ones."""
    halves = {**read_halves(d), **new}
    write_json(halves_path(d), {f"{num:03}": halves[num] for num in sorted(halves)})

"""Batch files in a directory under data/gen: NNN.in.json is the input, the stage files are the subagents' outputs.

Cards have one stage, NNN.json. Translations have two: NNN.json (translated) and NNN.reviewed.json (reviewed).
A subagent writes and fixes a draft (NNN.draft.json, NNN.review.draft.json) and renames it when it is done,
so a batch stays pending while its work is being fixed.

The latest version of an id is the one in the highest-numbered last-stage output; attempts are the outputs holding the id.
"""

import re
from dataclasses import dataclass
from pathlib import Path

from .files import ContentError, read_json
from .paths import Paths

IN_NAME = re.compile(r"^(\d+)\.in\.json$")
LEADING_NUMBER = re.compile(r"^\d+")
REVIEW_STAGES = (".json", ".reviewed.json")


@dataclass(frozen=True)
class Version:
    num: int
    card: object
    source: str | None = None  # the `source` of the input item this version answers, when the batch has one


@dataclass(frozen=True)
class BatchDir:
    """One sequence of batches; `stages` are the output suffixes in the order the work goes through them."""

    dir: Path
    stages: tuple[str, ...] = (".json",)

    def in_path(self, num: int) -> Path:
        return self.dir / f"{num:03}.in.json"

    def out_path(self, num: int, stage: str | None = None) -> Path:
        return self.dir / f"{num:03}{stage or self.stages[-1]}"

    def batch_numbers(self) -> list[int]:
        if not self.dir.exists():
            return []
        return sorted(int(m[1]) for p in self.dir.iterdir() if (m := IN_NAME.match(p.name)))

    def next_number(self) -> int:
        """First free batch number: one above the highest in use, counting orphan outputs without an input too."""
        if not self.dir.exists():
            return 1
        suffixes = (".in.json", *self.stages)
        used = [
            int(stem)
            for p in self.dir.iterdir()
            for suffix in suffixes
            if p.name.endswith(suffix) and (stem := p.name.removesuffix(suffix)).isdigit()
        ]
        return max(used, default=0) + 1

    def pending(self) -> list[int]:
        """Batches whose last-stage output is not written yet."""
        return [n for n in self.batch_numbers() if not self.out_path(n).exists()]

    def missing(self, stage: str) -> list[int]:
        """Batches ready for `stage` and still without it: the stage before is written (for the first one, the input)."""
        before = self.stages.index(stage) - 1
        return [
            n
            for n in self.batch_numbers()
            if not self.out_path(n, stage).exists() and (before < 0 or self.out_path(n, self.stages[before]).exists())
        ]

    def input_items(self, num: int) -> list[dict]:
        return read_json(self.in_path(num))

    def input_ids(self, num: int) -> list[str]:
        return read_input_ids(self.in_path(num))

    def versions(self) -> dict[str, list[Version]]:
        """Every last-stage version of every id, oldest first; only ids the batch asked for count."""
        history: dict[str, list[Version]] = {}
        for num in self.batch_numbers():
            path = self.out_path(num)
            if path.exists():
                asked = {item["word"].lower(): item.get("source") for item in self.input_items(num)}
                for id_, card in read_output(path).items():
                    if id_ in asked:
                        history.setdefault(id_, []).append(Version(num, card, asked[id_]))
        return history


def in_path_for(output: Path) -> Path:
    """The NNN.in.json next to any output or draft of batch NNN (007.json, 007.draft.json, 007.review.draft.json, …)."""
    if m := LEADING_NUMBER.match(output.name):
        return output.with_name(m[0] + ".in.json")
    return output.with_name(output.name.removesuffix(".json") + ".in.json")


def read_input_ids(path: Path) -> list[str]:
    return [item["word"].lower() for item in read_json(path)]


def read_output(path: Path) -> dict:
    top: list = []

    def keep_pairs(pairs):
        top[:] = pairs  # the outermost object is built last, so this ends up as the top level
        return dict(pairs)

    data = read_json(path, object_pairs_hook=keep_pairs)
    if not isinstance(data, dict):
        raise ContentError(f"{path.name}: must be an object keyed by id")
    seen: set[str] = set()
    for key, _ in top:
        if key in seen:
            raise ContentError(f"{path.name}: duplicate id {key!r}")
        seen.add(key)
    return data


# Card batches: the same functions as before, over data/gen/cards.


def in_path(paths: Paths, num: int) -> Path:
    return BatchDir(paths.cards_dir).in_path(num)


def out_path(paths: Paths, num: int) -> Path:
    return BatchDir(paths.cards_dir).out_path(num)


def next_number(paths: Paths) -> int:
    return BatchDir(paths.cards_dir).next_number()


def batch_numbers(paths: Paths) -> list[int]:
    return BatchDir(paths.cards_dir).batch_numbers()


def pending(paths: Paths) -> list[int]:
    """Batches whose output is not written yet."""
    return BatchDir(paths.cards_dir).pending()


def input_ids(paths: Paths, num: int) -> list[str]:
    return BatchDir(paths.cards_dir).input_ids(num)


def versions(paths: Paths) -> dict[str, list[Version]]:
    """Every written version of every card, oldest first; only ids the batch asked for count."""
    return BatchDir(paths.cards_dir).versions()

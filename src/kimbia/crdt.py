"""State-based CRDTs. Every merge must be commutative, associative and idempotent,
so replicas that have seen the same updates end in the same state, whatever the order.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass, field
from typing import Any

Stamp = tuple[int, str]  # (timestamp, node id); node id breaks ties deterministically


@dataclass
class GCounter:
    """Grow-only counter: one slot per node, merged by taking the max of each slot."""

    counts: dict[str, int] = field(default_factory=dict)

    def increment(self, node: str, n: int = 1) -> None:
        if n < 0:
            raise ValueError("a grow-only counter cannot decrease")
        self.counts[node] = self.counts.get(node, 0) + n

    @property
    def value(self) -> int:
        return sum(self.counts.values())

    def merge(self, other: "GCounter") -> None:
        for node, c in other.counts.items():
            self.counts[node] = max(self.counts.get(node, 0), c)


@dataclass
class PNCounter:
    """Counter that can go up and down: two grow-only counters."""

    p: GCounter = field(default_factory=GCounter)
    n: GCounter = field(default_factory=GCounter)

    def add(self, node: str, amount: int) -> None:
        (self.p if amount >= 0 else self.n).increment(node, abs(amount))

    @property
    def value(self) -> int:
        return self.p.value - self.n.value

    def merge(self, other: "PNCounter") -> None:
        self.p.merge(other.p)
        self.n.merge(other.n)


@dataclass
class LWWRegister:
    """Last-writer-wins register: the write with the highest stamp wins."""

    value: Any = None
    stamp: Stamp = (0, "")

    def set(self, value: Any, stamp: Stamp) -> None:
        if stamp > self.stamp:
            self.value, self.stamp = value, stamp

    def merge(self, other: "LWWRegister") -> None:
        self.set(other.value, other.stamp)


_tags = itertools.count()


@dataclass
class ORSet:
    """Observed-remove set: a remove only cancels the adds it has seen, so a concurrent add survives."""

    adds: dict[Any, set[str]] = field(default_factory=dict)  # element -> unique add tags
    removed: set[str] = field(default_factory=set)  # tombstoned tags

    def add(self, element: Any, node: str) -> None:
        self.adds.setdefault(element, set()).add(f"{node}:{next(_tags)}")

    def remove(self, element: Any) -> None:
        self.removed |= self.adds.get(element, set())

    @property
    def elements(self) -> set[Any]:
        return {e for e, tags in self.adds.items() if tags - self.removed}

    def merge(self, other: "ORSet") -> None:
        for e, tags in other.adds.items():
            self.adds.setdefault(e, set()).update(tags)
        self.removed |= other.removed

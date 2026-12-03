"""A replica (one device, or the server) holding records as maps of LWW fields.

Current version stamps every write with the device's WALL CLOCK. Known gap:
tablets in the field often have wrong clocks, so a device whose clock is behind
loses even when its edit was made after it had already seen the other one (see
the xfail test). Hybrid logical clocks / causal ordering, deletes, partial sync,
delta sync and resumable transfer are planned work.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from kimbia.crdt import LWWRegister

Clock = Callable[[], int]  # milliseconds


class Replica:
    def __init__(self, node_id: str, clock: Clock) -> None:
        self.node_id = node_id
        self.clock = clock
        self.records: dict[str, dict[str, LWWRegister]] = {}

    def write(self, record_id: str, field: str, value: Any) -> None:
        reg = self.records.setdefault(record_id, {}).setdefault(field, LWWRegister())
        reg.set(value, (self.clock(), self.node_id))

    def read(self, record_id: str) -> dict[str, Any]:
        return {f: r.value for f, r in sorted(self.records.get(record_id, {}).items())}

    def merge(self, other: "Replica") -> None:
        for rid, fields in other.records.items():
            mine = self.records.setdefault(rid, {})
            for f, reg in fields.items():
                mine.setdefault(f, LWWRegister()).merge(reg)

    def snapshot(self) -> dict[str, dict[str, Any]]:
        return {rid: self.read(rid) for rid in sorted(self.records)}


def sync(a: Replica, b: Replica) -> None:
    """Full two-way state exchange (planned: send only what the other side is missing)."""
    a.merge(b)
    b.merge(a)

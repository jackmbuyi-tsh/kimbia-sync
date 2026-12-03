import copy
import itertools
import random

import pytest

from kimbia.crdt import GCounter, LWWRegister, ORSet, PNCounter
from kimbia.replica import Replica, sync


class FakeClock:
    def __init__(self, start: int) -> None:
        self.now = start

    def __call__(self) -> int:
        self.now += 1
        return self.now


def merged(states, order):
    acc = copy.deepcopy(states[order[0]])
    for i in order[1:]:
        acc.merge(copy.deepcopy(states[i]))
    return acc


def random_counters(rng):
    out = []
    for node in "abc":
        c = PNCounter()
        for _ in range(rng.randint(0, 5)):
            c.add(node, rng.randint(-5, 5))
        out.append(c)
    return out


@pytest.mark.parametrize("seed", range(20))
def test_pn_counter_merge_is_order_independent_and_idempotent(seed):
    states = random_counters(random.Random(seed))
    values = {merged(states, order).value for order in itertools.permutations(range(3))}
    assert len(values) == 1
    once = merged(states, (0, 1, 2))
    once.merge(copy.deepcopy(once))
    assert once.value == values.pop()


def test_gcounter_refuses_decrease():
    with pytest.raises(ValueError):
        GCounter().increment("a", -1)


def test_lww_register_highest_stamp_wins_with_deterministic_tie_break():
    a, b = LWWRegister(), LWWRegister()
    a.set("from a", (10, "a"))
    b.set("from b", (10, "b"))
    a.merge(b)
    b.merge(a)
    assert a.value == b.value == "from b"


def test_or_set_concurrent_add_survives_remove():
    x, y = ORSet(), ORSet()
    x.add("vaccine-A", "x")
    y.merge(copy.deepcopy(x))
    y.remove("vaccine-A")  # y removes the add it has seen
    x.add("vaccine-A", "x")  # meanwhile x adds it again
    x.merge(copy.deepcopy(y))
    y.merge(copy.deepcopy(x))
    assert x.elements == y.elements == {"vaccine-A"}


def test_replicas_converge_after_offline_edits():
    clinic, server = Replica("clinic-1", FakeClock(1000)), Replica("server", FakeClock(2000))
    clinic.write("patient-7", "village", "Kisenso")
    server.write("patient-7", "phone", "+243810000000")
    clinic.write("patient-8", "village", "Ngaliema")
    sync(clinic, server)
    assert clinic.snapshot() == server.snapshot()
    assert clinic.read("patient-7") == {"village": "Kisenso", "phone": "+243810000000"}


@pytest.mark.parametrize("seed", range(10))
def test_many_devices_converge_in_any_sync_order(seed):
    rng = random.Random(seed)
    devices = [Replica(f"d{i}", FakeClock(rng.randint(0, 10_000))) for i in range(5)]
    for _ in range(50):
        d = rng.choice(devices)
        d.write(f"r{rng.randint(1, 5)}", rng.choice(("name", "status", "qty")), rng.randint(0, 99))
    pairs = [(a, b) for a in devices for b in devices if a is not b]
    for _ in range(2):  # one random round does not guarantee every change reaches everyone
        rng.shuffle(pairs)
        for a, b in pairs:
            sync(a, b)
    first = devices[0].snapshot()
    assert all(d.snapshot() == first for d in devices)


@pytest.mark.xfail(strict=True, reason="Planned work: hybrid logical clocks. A device with a slow clock loses an edit it made after seeing the other one.")
def test_causally_later_edit_wins_despite_slow_clock():
    server = Replica("server", FakeClock(1_000_000))
    tablet = Replica("tablet", FakeClock(5_000))  # clock far behind
    server.write("stock-1", "qty", 40)
    sync(server, tablet)  # tablet now sees qty = 40
    tablet.write("stock-1", "qty", 38)  # nurse uses 2 doses AFTER seeing 40
    sync(server, tablet)
    assert server.read("stock-1")["qty"] == 38

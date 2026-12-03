# kimbia-sync

A sync engine for apps used where the network is unreliable: clinics, schools and small shops in the DRC, where a tablet can be offline for days. Each device keeps working offline, then syncs with a server and other devices when a connection appears, without losing data and without silently overwriting someone else's changes. *Kimbia* means "run" in Swahili.
- **CRDTs** (data structures that merge automatically) for records, counters, sets and text fields
- **causal ordering**: a change that depends on another is never applied before it, even when device clocks are wrong
- **partial sync**: each device receives only the data it's allowed to see (one clinic, one school), and access rules can change while it's offline
- **deletes and tombstones** that don't grow forever
- **sync over slow, interrupted links**: resume where it stopped, send only what's missing

## The hard problem

Guaranteed convergence with causal correctness and access control under long partitions: thousands of devices, offline for up to a week with wrong clocks, must always end in the same state with no lost or misordered changes, and never receive data outside their scope.

## Targets

- 1,000 simulated devices, each offline for up to a week, always converge to the same state after syncing, with no lost changes
- a device back after a week syncs in under 10 seconds over a simulated slow link (256 kbps, packet loss)
- a device never receives data outside its access scope, even after a scope change while offline
- storage stays bounded thanks to tombstone cleanup

## Plan

1. CRDT types (registers, counters, sets, maps) with merge laws tested, a document model.
2. Causal ordering (hybrid logical clocks), sync protocol (what each side is missing), resumable transfer.
3. Partial sync with access scopes, scope changes, tombstone cleanup.
4. Simulator with 1,000 devices and slow links, performance, property-based tests that merge in random orders and check convergence.

## Stack

Python 3.12, SQLite on each simulated device, PostgreSQL on the server, asyncio for the network simulator, pydantic, FastAPI, pytest and hypothesis. Slow links and partitions are simulated in-process, since the workspace has no real network to test against. No internet, GPU or Docker needed.

## Status

This is the starting scaffold.

| Area | State |
|---|---|
| CRDTs: grow-only counter, up/down counter, last-writer-wins register, observed-remove set | done |
| Merge laws tested: any merge order gives the same result, merging twice changes nothing | done |
| Replica with records as maps of last-writer-wins fields | done |
| Full two-way state sync; convergence of many devices in random sync orders | done |
| Hybrid logical clocks so wrong device clocks can't reorder causally related edits | planned |
| Record deletes, tombstones and their cleanup | planned |
| Delta sync (send only what's missing) and resumable transfer | planned |
| Partial sync by access scope, scope changes while offline | planned |
| SQLite storage per device, PostgreSQL on the server | planned |
| Network simulator: 1,000 devices, slow links, partitions; property-based tests | planned |

`tests/test_sync.py` has one test marked `xfail(strict=True)`: a tablet whose
clock is far behind sees a stock of 40, records 38 after using two doses, and
loses to the older value when it syncs.

## Run

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
```

## License

MIT, see [LICENSE](LICENSE).

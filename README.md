# kimbia-sync

Offline-first sync for apps used where the network is unreliable: clinics,
schools and small shops where a tablet can be offline for days. Each device
keeps working offline, then syncs when a connection appears, without losing
data and without silently overwriting someone else's changes.

*Kimbia* means "run" in Swahili.

## Targets

- 1,000 simulated devices, each offline up to a week, always converge to the same state with no lost changes
- a device back after a week syncs in under 10 s over a simulated 256 kbps link with packet loss
- a device never receives data outside its access scope, even after a scope change while offline
- storage stays bounded thanks to tombstone cleanup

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

# NFS 2015 tools

Read-only Python 3 probes for the running `NFS16.exe`. `probe.py` needs
`numpy`; `gamevar.py` needs `pefile`.

- `probe.py info` - print PID, base and live engine block values.
- `probe.py dump ADDR [SIZE]` - hex dump memory.
- `probe.py scan VALUE` - find qwords with a value in writable memory.
- `probe.py police [SECS]` - watch `WYWActive` and `PursuitActive`.
- `pursuit.py [--once] [--secs N] [--hz N]` - same pursuit watch, standalone.
  Prints `State`, `PursuitActive`, `Trio` (three band state bytes) and
  `SafeZone` (state 3 and trio 2).
- `watch_pursuit.py --secs N --out FILE` - logs every byte change in the
  writable module regions and the entity pool blocks with a timestamp, plus
  `STATE` lines when the pursuit state changes (`--stop-after-end S` stops S
  seconds after the first 3->2).
- `snap.py` - snapshot/diff of small writable regions; `poll_cands.py` - poll
  the candidates in `work/mod_candidates.pkl`.
- `gamevar.py`, `poll_wyw.py` - older investigation helpers.

See `../docs/pursuit-detection.md` for the pursuit chain and offsets.

# NFS 2015 pursuit state

The read-only probe `tools/pursuit.py` (and `probe.py police`) reads the
pursuit state from the running `NFS16.exe`:

| Step | Address | Meaning |
|---|---|---|
| 1 | `0x140000000 + 0x2AD3278` | pool table (48 block pointers) |
| 2 | entry 7 (`+0x38`) | block `0x11c3c34b0` (known layout) |
| 3 | `[block + 0x8030]` | `CopAudioInterfaceEntityData` vtable `0x142277D18` |
| 4 | `[block + 0x8038]` | state byte |

State byte at object `+0x08`:

| Value | Meaning |
|---|---|
| `2` | free roam / no pursuit |
| `3` | police pursuit active |

If the pool layout changes after a game update, both the plugin and
`tools/pursuit.py` scan every pool block for the `CopAudioInterfaceEntityData`
vtable and read the byte at `+0x08`.

## Usage

Start the game (free roam or a pursuit), then run from the project root:

```bash
python tools/probe.py police          # prints every 0.5 s until Ctrl+C
python tools/probe.py police 30       # prints for 30 seconds
python tools/pursuit.py --once        # one sample
```

Run the terminal as administrator if the game runs elevated. The probe is
read-only (`OpenProcess` + `ReadProcessMemory`) and needs Python 3 with
`numpy` (imported by `probe.py`).

Expected check:

1. In free roam: `State=2 PursuitActive=0`.
2. Get the police behind you: `State=3 PursuitActive=1`.
3. Escape or get busted: `State=2 PursuitActive=0` again.

The plugin uses `PursuitActive` to flash the lightbar with `PursuitColorA` and
`PursuitColorB`. When `PursuitActive` goes from 1 to 0 it shows `SafeColor`
for `SafeAfterPursuitSec` seconds. The log line
`pursuit: valid=... wyw=... pursuit=... safe=... cooldown=...` records each
change.

## Safe zone (end of the pursuit)

The `+0x08` byte stays at 3 during the game's safe zone (the last ~10 s,
cooldown), so it cannot show when the safe zone starts. No other change was
found at its start (module data, pools and the 119 MB pool were watched).

The plugin does NOT use any safe-zone start signal for now (future
improvement). Known partial signal: three entities of the same block
(`band+0x152b0`, `+0x15330`, `+0x15350`; state byte at `+0x08`) pass from 3
to 2 3.6-4.0 s before `PursuitActive` goes to 0 (4 captures), and they did
not flip at all when the pursuit ended while stopped (busted).
`tools/pursuit.py` prints them as `Trio=[..] SafeZone=..` for research.

Next idea for the real 10 s start: detect the on-screen safe-zone text
(screen capture, region compare), because the text is compressed in the game
files and no memory flag was found.

## Notes from the search

- `WYWScoreDisplayEntityData` (`+0x40` `WYWActive`, `+0x41` `PursuitActive`)
  stays at 0 during a real pursuit, so it is not used.
- `PursuitUIControllerEntityData` (`0x14223e7e8`): the only instance in the
  known search was a template (`0x281279b0`), always inactive.
- The pursuit game-mode entities live in the 128 KB block
  `0x11c3c34b0` (`0x11c3c34b0..0x11c3e34c0`). Entering a pursuit switched
  the `+0x08` byte from 2 to 3 on 103 objects of that block at once (for
  example `CooldownGameModeStateEntityData`, `EscapeGameModeStateEntityData`,
  `CopSearchManagerEntityData` and `CopAudioInterfaceEntityData`), and
  leaving the pursuit switched them back to 2.

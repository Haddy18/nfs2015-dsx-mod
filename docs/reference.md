# NFS 2015 DSX mod — reference

Settings, how it works, build and contributing. For install and troubleshooting
see the [README](../README.md).

## Settings

`NFSDualSenseTriggers.ini`, next to the `.asi`, holds every number. The mod
reads it when the game starts, so close the game, edit the file, and start
again. Delete the file, or a line, to use the built-in defaults. `0` is off,
`1` is on. Every key is commented in the file: throttle, brake, wheelspin,
wheel lock, rev limiter, shift blip, collisions, smoothing, rumble and the log
(`LogTelemetry=1` writes `NFSDualSenseTriggers.log`). The `[Lightbar]` section
holds the lightbar on/off switch, brightness, the colours (`IdleColor`,
`AccelLowColor`, `AccelMidColor`, `AccelHighColor`, `BrakeColor`,
`LimiterColor`, `LimiterBlinkColor`, `PursuitColorA`, `PursuitColorB`), the limiter blink
(`LimiterBlink`, `LimiterBlinkHz`) and the pursuit flash (`PursuitEnabled`,
`PursuitBlinkHz`). Colours are written as `R,G,B` with values from 0 to 255. Set `Enabled=0` in `[Lightbar]` to leave the lightbar to
your DSX profile.

## Verify lines

- `%LOCALAPPDATA%\nfs2015-dsxhelper.log`: says pipe or UDP, DSX replies and
  diagnostics.
- `scripts\NFSDualSenseTriggers.log` (with `LogTelemetry=1`): says that the DSX
  queue is ready and that the helper started, whether car data was found, each
  lightbar change (`lightbar: accel (0,200,80) brightness 120`), the reset to
  the DSX profile, the pursuit changes, and the car data and the chosen effects
  twice a second.

## How it works

- A background thread reads the car's engine block through a pointer chain and
  derives the trigger effects and rumble, with the same logic as the original
  mod.
- Packets go through shared memory (`Local\NFS2015DsxQueue`) to
  `NFSDSXHelper.exe`, a separate process, because DSX ignores trigger packets
  sent from inside the game process. The plugin starts the helper when the game
  starts.
- While accelerating, the lightbar colour is interpolated from green at low
  RPM to yellow in the middle and red at the redline, and it blinks between
  red and white at the rev limiter. During a police pursuit it flashes between
  `PursuitColorA` and `PursuitColorB`; when the pursuit ends, the normal
  driving colours return. The colour changes are sent at most 30 times a second
  to keep the gradient smooth.
- The helper sends `TriggerUpdate`, `Haptics` and `RGBUpdate` packets to DSX
  through the mod pipe (`\\.\pipe\DSX.Mod.v1`) and falls back to UDP with the
  port from `DSX_UDP_PortNumber.txt` (6969 by default). On a pad without
  haptics (a DualShock 4) it sends `Rumble` instead. It sends a keep-alive
  every second, and sends `ResetToUserSettings` when the game closes, so the
  triggers and the lightbar go back to your DSX profile. `ResetToUserSettings`
  is also sent when the mod pauses (menu, loading, paused game).

## Build

```bash
./build.sh        # -> build/NFSDualSenseTriggers.asi and build/NFSDSXHelper.exe
./package.sh 1.1.0   # -> dist/nfs2015-dsx-1.1.0.zip
```

Needs MinGW-w64 (`x86_64-w64-mingw32-g++` and `x86_64-w64-mingw32-gcc`), for
example: `winget install BrechtSanders.WinLibs.POSIX.UCRT`.

There is no automated test suite: the only end-to-end check is a game session
with DSX, the logs, and the DSX **Settings → Networking** live feed.

## Contributing

Bug reports, fixes, new effects and updates for other game builds are welcome.
Open an issue before a larger change, so the approach stays in one line.

### Report a bug or a mod that does not work

Open an issue with the **Bug report** template. Send logs as text or files, not
screenshots, and send both from the **same game session**:

- `scripts\NFSDualSenseTriggers.log` (in the game folder, next to the `.asi`)
- `%LOCALAPPDATA%\nfs2015-dsxhelper.log`

Before you start:

1. Close the game and delete both log files.
2. In `NFSDualSenseTriggers.ini` set `LogTelemetry=1`.
3. Start DSX (**Settings → Networking → Mod System** on, **Xbox** or **PS4**
   profile for the game, not PS5), then the game.
4. Drive 2-3 minutes: accelerate, shift, brake to a stop, hit something.
5. Close the game and send both logs with the issue. Say the game version and
   store, mod version, DSX version, controller model and whether Steam Input is
   off.

### Pull requests

- One change per pull request. Say what it changes and why.
- The car data map is the `kChains` table in `main.cpp`. If a game update
  breaks it, open an issue with the game build and logs, or send a pull request
  with the updated chain.
- Play the change in game with DSX and send the logs from that session.
- New tunables go in the `.ini` comments, the built-in defaults in the code and
  the Settings section above.
- Keep the code, comments and docs in English.
- Contributions are MIT-licensed, like this project.

# NFS 2015 DSX mod

![Need for Speed (2015)](docs/cover-keyart.jpg)

Adaptive triggers, haptics, rumble and lightbar for **Need for Speed (2015)** on PC, through
[DSX](https://store.steampowered.com/app/1812620/DSX/).

This is a DSX edition of
[NFSDualSenseTriggers](https://github.com/kovapatrik/nfs2015-dualsense) by
kovapatrik. The original mod reads the car data and writes raw HID reports to
the DualSense, so it needs TrueControllerFix, Steam Input off, and no DSX in
between. This edition exists for DSX users: the telemetry reading, the effect
logic and the settings are the same, but the output goes to DSX's Mod System.
The game can then use the Xbox (or PS4) profile in DSX, and DSX applies the
triggers and the rumble to the DualSense. No TrueControllerFix and no direct
HID access are needed.

## What it does

| Input | Effect |
|---|---|
| R2, accelerating | resistance grows with the throttle, and gets firmer on wheelspin |
| R2, rev limiter | a light buzz near the redline |
| L2, braking | resistance grows with the deceleration, and gets firmer when the front wheels lock |
| Gear change | a short blip on both triggers |
| Impacts, wheelspin, wheel lock, gear change, engine | haptics (rumble on a pad without haptics) |
| Lightbar | blue cruising or standing still, green to yellow to red while accelerating with RPM, red braking, red/white blink at the rev limiter |
| Lightbar, police pursuit | flashes red/blue while a pursuit is active, and is solid blue for a while after it ends |

Everything switches off in menus, on pause, while loading and when standing still, and the triggers return to your DSX profile. The lightbar also goes back to your DSX profile in menus, on pause and while loading.

> **Store support:** the **EA app** and **Steam** versions of the game are
> supported. Both ship the same `NFS16.exe` (same SHA-256), so the pointer
> chains and offsets work on both.

## Requirements

- Need for Speed (2015) on PC (**EA app** or **Steam**, `NFS16.exe`).
- An ASI loader in the game folder: `dinput8.dll` next to `NFS16.exe` (the
  shared loader that comes with TrueControllerFix, or Ultimate ASI Loader, x64
  build; the loader can stay after you remove the mod).
- A DualSense for haptics. A DualShock 4 has no haptics, so the mod sends
  rumble instead.
- DSX 3.2 or newer, running.
- In DSX: **Settings → Networking → Mod System** on (or **Incoming UDP** on,
  which the helper uses as a fallback).
- In DSX: the **Xbox** or **PS4** profile for NFS 2015. Do not use a PS5
  profile: the game does not see that virtual controller.
- Steam Input disabled for the game (Properties → Controller → Disable Steam
  Input).
- No TrueControllerFix, and no HID access to the controller.

## Install

1. Download `nfs2015-dsx-1.1.0.zip` from the
   [releases page](https://github.com/Haddy18/nfs2015-dsx-mod/releases).
2. Copy these files into `...\Need for Speed\scripts\`:
   - `NFSDualSenseTriggers.asi`
   - `NFSDSXHelper.exe`
   - `NFSDualSenseTriggers.ini`
3. Remove `TrueControllerFix.asi`, `TrueControllerFix.ini` and the
   `TrueControllerFix` folder. Keep `dinput8.dll` in the game folder (if you
   do not have one, put the x64 Ultimate ASI Loader there).
4. Start the game. There is no key to press and no menu to open.

To remove the mod, delete the three files from `scripts`.

## Verify

- `%LOCALAPPDATA%\nfs2015-dsxhelper.log`: says pipe or UDP, DSX replies and
  diagnostics.
- DSX Settings → Networking live feed shows packets from `nfs2015-dsx`.

There is no log file by default. With `LogTelemetry=1` in the ini,
`scripts\NFSDualSenseTriggers.log` says that the DSX queue is ready and that
the helper started, whether car data was found, each lightbar change
(`lightbar: accel (0,200,80) brightness 120`), the reset to the DSX profile,
the pursuit changes, and the car data and the chosen effects twice a second.

## Settings

`NFSDualSenseTriggers.ini`, next to the `.asi`, holds every number. The mod
reads it when the game starts, so close the game, edit the file, and start
again. Delete the file, or a line, to use the built-in defaults. `0` is off,
`1` is on. Every key is commented in the file: throttle, brake, wheelspin,
wheel lock, rev limiter, shift blip, collisions, smoothing, rumble and the
log (`LogTelemetry=1` writes `NFSDualSenseTriggers.log`). The `[Lightbar]` section holds the
lightbar on/off switch, brightness, the colours (`IdleColor`, `AccelLowColor`,
`AccelMidColor`, `AccelHighColor`, `BrakeColor`, `LimiterColor`,
`LimiterBlinkColor`, `PursuitColorA`, `PursuitColorB`, `SafeColor`), the limiter
blink (`LimiterBlink`, `LimiterBlinkHz`), the pursuit flash (`PursuitEnabled`,
`PursuitBlinkHz`) and the safe-zone colour (`SafeEnabled`,
`SafeAfterPursuitSec`).
Colours are written as `R,G,B` with values from 0 to 255. Set `Enabled=0` in
`[Lightbar]` to leave the lightbar to your DSX profile.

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
  `PursuitColorA` and `PursuitColorB`; after the pursuit ends it is solid
  `SafeColor` for `SafeAfterPursuitSec` seconds. The colour changes are sent
  at most 30 times a second to keep the gradient smooth.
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

The [Verify](#verify) section lists the lines a healthy session shows.

### Build and test

```bash
./build.sh              # -> build/...asi and build/...exe
./package.sh 1.1.0      # -> dist/...zip (release and source)
```

Needs MinGW-w64 (`x86_64-w64-mingw32-g++` and `x86_64-w64-mingw32-gcc`), for
example: `winget install BrechtSanders.WinLibs.POSIX.UCRT`.

There is no automated test suite: the only end-to-end check is a game session
with DSX, the logs, and the DSX **Settings → Networking** live feed.

### Pull requests

- One change per pull request. Say what it changes and why.
- The car data map is the `kChains` table in `main.cpp`. If a game update
  breaks it, open an issue with the game build and logs, or send a pull request
  with the updated chain.
- Play the change in game with DSX and send the logs from that session.
- New tunables go in the `.ini` comments, the built-in defaults in the code and
  the Settings section of this README.
- Keep the code, comments and docs in English.
- Contributions are MIT-licensed, like this project.

## Credits

- Original mod: **kovapatrik**,
  [NFSDualSenseTriggers v0.5.0](https://github.com/kovapatrik/nfs2015-dualsense)
  (MIT). The telemetry reading, the effect logic and the settings are theirs;
  this edition only replaces the output with DSX packets.
- Trigger effect documentation: Nielk1.
- Effect design informed by Gran Turismo 7, the F1 games,
  [ForzaDualSense](https://github.com/patmagauran/ForzaDualSense) and
  [HorizonHaptics](https://github.com/haritha99ch/HorizonHaptics).
- PlayStation controller support and the shared `dinput8.dll` ASI loader come
  from [TrueControllerFix](https://www.nexusmods.com/needforspeed2016/mods/155),
  a separate mod that is not part of this repository and is no longer needed.
- DSX Mod System helper pattern: the Watch Dogs DSX mod by Haddy18.

## License

MIT, see [LICENSE](LICENSE).

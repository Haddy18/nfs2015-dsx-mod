# NFS 2015 DSX mod

![Need for Speed (2015)](docs/cover-keyart.jpg)

Adaptive triggers, haptics, rumble and lightbar for **Need for Speed (2015)**
on PC, through [DSX](https://store.steampowered.com/app/1812620/DSX/).

A DSX edition of
[NFSDualSenseTriggers](https://github.com/kovapatrik/nfs2015-dualsense) by
kovapatrik: same telemetry reading, effect logic and settings, but the output
goes to DSX's Mod System. No TrueControllerFix and no direct HID access.

> **Store support:** the **EA app** and **Steam** versions are supported. Both
> ship the same `NFS16.exe` (same SHA-256).

## What it does

| Input | Effect |
|---|---|
| R2, accelerating | resistance grows with the throttle, and gets firmer on wheelspin |
| R2, rev limiter | a light buzz near the redline |
| L2, braking | resistance grows with the deceleration, and gets firmer when the front wheels lock |
| Gear change | a short blip on both triggers |
| Impacts, wheelspin, wheel lock, gear change, engine | haptics (rumble on a pad without haptics) |
| Lightbar | blue cruising or standing still, green to yellow to red while accelerating with RPM, red braking, red/white blink at the rev limiter |
| Lightbar, police pursuit | flashes red/blue while a pursuit is active; the normal driving light returns when it ends |

Everything switches off in menus, on pause, while loading and when standing
still, and the triggers and lightbar return to your DSX profile.

## Requirements

- Need for Speed (2015) on PC (**EA app** or **Steam**, `NFS16.exe`).
- An ASI loader in the game folder: `dinput8.dll` next to `NFS16.exe`
  (Ultimate ASI Loader x64, or the shared loader from TrueControllerFix).
- A DualSense for haptics. A DualShock 4 gets rumble instead.
- DSX 3.2 or newer, running.
- In DSX: **Settings → Networking → Mod System** on (or **Incoming UDP** on,
  used as fallback), and the **Xbox** or **PS4** profile for the game. Do not
  use a PS5 profile.
- Steam Input disabled for the game (Properties → Controller → Disable Steam
  Input).
- No TrueControllerFix and no HID access to the controller.

## Install

1. Download `nfs2015-dsx-1.2.1.zip` from the
   [releases page](https://github.com/Haddy18/nfs2015-dsx-mod/releases).
2. Copy these files into `...\Need for Speed\scripts\`:
   `NFSDualSenseTriggers.asi`, `NFSDSXHelper.exe`,
   `NFSDualSenseTriggers.ini`.
3. Remove `TrueControllerFix.asi`, `TrueControllerFix.ini` and the
   `TrueControllerFix` folder. Keep `dinput8.dll` in the game folder (if you
   do not have one, put the x64 Ultimate ASI Loader there).
4. Start the game. There is no key to press and no menu to open.

To remove the mod, delete the three files from `scripts`.

## Verify

- `%LOCALAPPDATA%\nfs2015-dsxhelper.log`: says pipe or UDP, DSX replies and
  diagnostics.
- DSX Settings → Networking live feed shows packets from `nfs2015-dsx`.
- With `LogTelemetry=1` in the ini, `scripts\NFSDualSenseTriggers.log` logs the
  queue, the helper, the car data and the chosen effects.

## If it does not work

Check these in order. After each change, restart DSX and the game.

1. **DSX Mod System.** In DSX open **Settings → Networking** and turn on **Mod
   System** (and **Incoming UDP** as fallback). Turn on adaptive triggers,
   lights and haptics/rumble. DSX must run before the game.
2. **Right controller profile.** In DSX set the profile for this game to
   **Xbox** or **PS4**. Do not use a **PS5** profile: the game does not see
   that virtual controller.
3. **Disable Steam Input.** On Steam, right-click the game → **Properties →
   Controller → Disable Steam Input**. Also turn off Steam controller support
   in **Steam → Settings → Controller** while testing, and any controller
   option inside the game.
4. **Hide the real controller with HidHide.** Without it the game may see both
   the real DualSense and the DSX virtual pad (double input, no effect, or the
   car does not respond). Install HidHide, open its Configuration Client,
   enable **Device Hiding**, select the physical controller, and add DSX and
   `NFS16.exe` to the Applications tab. Reconnect the pad. Do this once for
   USB and once for Bluetooth.
5. **Remove TrueControllerFix.** It conflicts with DSX. Keep only the
   `dinput8.dll` loader.
6. **Close other controller tools.** DS4Windows, reWASD, JoyShockMapper and
   x360ce must not run together with DSX.
7. **Test with a USB cable.** Use a data cable and check Windows sees the pad
   in `joy.cpl`. Haptics need USB; some effects are limited over Bluetooth.
8. **One controller.** Disconnect extra pads, wheels or joysticks, or select
   your DualSense in DSX. The mod sends to controller index `0`.
9. **Same elevation.** If the game runs as administrator, run DSX as
   administrator too.
10. **Check the logs.** If DSX receives packets but the game has no effects,
    the problem is the profile or Steam Input. If DSX receives nothing, the
    problem is the install or the car data map (a game update can break it).
11. **A DualShock 4** has no haptics; the mod sends rumble instead.

To report a bug, open an issue with the **Bug report** template and send both
logs from the same session as text files. Steps and full details are in
[docs/reference.md](docs/reference.md).

## Settings

`NFSDualSenseTriggers.ini` next to the `.asi` holds every number: throttle,
brake, wheelspin, wheel lock, rev limiter, shift blip, collisions, smoothing,
rumble, lightbar colours and the log. Close the game, edit, start again. Every
key is commented in the file; see
[docs/reference.md](docs/reference.md#settings) for the full list.

## Build and contributing

Build and pull request rules are in
[docs/reference.md](docs/reference.md#build). Bug reports and pull requests
are welcome; keep the code, comments and docs in English.

## Credits

- Original mod: **kovapatrik**,
  [NFSDualSenseTriggers v0.5.0](https://github.com/kovapatrik/nfs2015-dualsense)
  (MIT). The telemetry reading, effect logic and settings are theirs; this
  edition only replaces the output with DSX packets.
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

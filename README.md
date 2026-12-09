<p align="center">
  <img src="assets/icon.png" width="96" height="96" alt="asus-kbd-backlight icon: a keycap with a soft rose glow under it">
</p>

<h1 align="center">asus-kbd-backlight</h1>

<p align="center">
  <b>Your ASUS keyboard lights up when you type and goes dark when you stop. The mouse and touchpad never wake it.</b>
</p>

<p align="center">
  <a href="https://github.com/etobod/asus-kbd-backlight/actions/workflows/ci.yml"><img src="https://github.com/etobod/asus-kbd-backlight/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://github.com/etobod/asus-kbd-backlight/releases/latest"><img src="https://img.shields.io/github/v/release/etobod/asus-kbd-backlight" alt="Latest release"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="License: MIT"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-blue.svg" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6.svg" alt="Windows 10 | 11">
</p>

- Runs in the **system tray** — right-click for a dark Settings / Pause / Quit menu; the tooltip shows the current timeout.
- **Elevates itself** on start (one UAC prompt); declining exits cleanly.
- A dark **settings window** for the timeout and brightness, applied live — no restart, and hand-edits to `config.toml` are picked up the same way.
- **Starts with Windows** by default, via a Task Scheduler entry it manages itself (no logon UAC prompt).

> ### Required: turn off "Turn off backlight after …" in Armoury Crate
>
> ⚠️ **Armoury Crate → Lighting → Advanced Settings → disable "Turn off backlight after (Battery / AC)"** (and the same in G‑Helper, if you use it).
> While it is on, Armoury Crate re‑lights the keyboard on any input, mouse and touchpad included, and fights this tool: you get flicker or a keyboard that lights up when you move the mouse.

## Quick start

1. **Turn off Armoury Crate's own idle timer:** Armoury Crate → Lighting → Advanced Settings → disable "Turn off backlight after (Battery / AC)". See [the note above](#required-turn-off-turn-off-backlight-after--in-armoury-crate).
2. **Download** `asus-kbd-backlight.exe` from the [latest release](https://github.com/etobod/asus-kbd-backlight/releases/latest) and put it in a permanent folder, e.g. `%LOCALAPPDATA%\Programs\asus-kbd-backlight\`. Start with Windows records the exe's own path, so moving or deleting it later breaks autostart.
3. **Run it.** The exe is unsigned, so SmartScreen may say "Windows protected your PC": click **More info → Run anyway**. Accept the one UAC prompt and type: the keyboard lights up, the tray icon appears, and Start with Windows is on.

## Screenshots

<p align="center">
  <img src="assets/screenshots/settings.png" width="380" alt="The settings window: a stay-on slider in seconds, a brightness slider with three stops and a Start with Windows switch">
  <img src="assets/screenshots/tray-menu.png" width="220" alt="The tray icon's right-click menu: Settings, Pause and Quit">
</p>

## Requirements

- Windows 10 or 11
- ASUS System Control Interface driver installed
- **Administrator privileges.** Required twice over: writing through ATKACPI needs elevation, and an unelevated hook cannot see keys typed into elevated windows, so the backlight would stay dark while you work in an admin console.
- **"Turn off backlight after …" disabled in Armoury Crate** (Lighting → Advanced Settings), and any equivalent in G-Helper. See the callout at the top — this is not optional. While Armoury Crate's idle timer is on, it re-lights the keyboard on mouse/touchpad input and fights this tool for the same state.
- Python 3.10+ only for the pip and source installs below; the prebuilt exe needs no Python.

## Install

**Prebuilt exe (recommended).** Download `asus-kbd-backlight.exe` and `SHA256SUMS.txt` from the [Releases page](https://github.com/etobod/asus-kbd-backlight/releases), and check that the exe is the one GitHub Actions built (this prints `True`):

```powershell
(Get-FileHash .\asus-kbd-backlight.exe).Hash -eq ((Select-String '  asus-kbd-backlight\.exe$' .\SHA256SUMS.txt).Line -split ' ')[0]
```

Then put it in a permanent folder and run it, as in [Quick start](#quick-start). `asus-kbd-backlight-debug.exe` is the same program with a console and a live log, for troubleshooting.

**With pip** (Python 3.10+):

```powershell
pip install git+https://github.com/etobod/asus-kbd-backlight
asus-kbd-backlight
```

**From source:**

```powershell
git clone https://github.com/etobod/asus-kbd-backlight
cd asus-kbd-backlight
pip install -e .
python -m asus_kbd_backlight
.\scripts\build.ps1    # optional: build the two exes (needs: pip install pyinstaller)
```

The program needs Administrator rights and asks for them itself: start it normally and answer the single UAC prompt. `asus-kbd-backlight.exe` and `python -m asus_kbd_backlight` both start unelevated and re-launch themselves elevated once — so the settings window, which runs from the same program, can stay unelevated and opens with no prompt. Declining the prompt exits cleanly rather than leaving a half-working hook.

`--dry-run` runs the logic against a no-op backlight and never prompts.
`--set LEVEL` (set the backlight once and exit — for probing `device_id`)
needs an elevated prompt; without one it exits 1 with a message. Like the other
one-shot flags, run it from `asus-kbd-backlight-debug.exe` or
`python -m asus_kbd_backlight` to see its output — the windowed exe has no
console.

## Install with Claude Code

Paste this prompt into [Claude Code](https://claude.com/claude-code) on the laptop. It is a prompt, not a plugin: Claude Code follows the steps, shows you each command, and waits for you where a step needs you.

```text
Install asus-kbd-backlight (https://github.com/etobod/asus-kbd-backlight) on this PC and start it.

1. Check that this is Windows 10 or 11 on an ASUS laptop
   ((Get-CimInstance Win32_ComputerSystem).Manufacturer). If not, stop and tell me.
2. Remind me to open Armoury Crate -> Lighting -> Advanced Settings and turn off
   "Turn off backlight after (Battery / AC)", and the same in G-Helper if I use it.
   Wait until I confirm that it is off.
3. Download asus-kbd-backlight.exe and SHA256SUMS.txt of the newest release into a
   temporary folder: with
   gh release download --repo etobod/asus-kbd-backlight --pattern asus-kbd-backlight.exe --pattern SHA256SUMS.txt
   or, without gh, with Invoke-WebRequest from the asset URLs that
   https://api.github.com/repos/etobod/asus-kbd-backlight/releases?per_page=1 lists.
4. Compare the exe's SHA-256 (Get-FileHash) with its line in SHA256SUMS.txt.
   If they differ, delete the download and stop.
5. Move the exe to %LOCALAPPDATA%\Programs\asus-kbd-backlight\ (create the folder).
   Start with Windows remembers this path, so it must stay there.
6. Start it with Start-Process. Tell me to click "More info" -> "Run anyway" if
   SmartScreen warns, and to accept the one UAC prompt. Then ask me to type and
   confirm that the keyboard lights up and the tray icon is there.

If the download fails, install it with Python 3.10+ instead:
pip install git+https://github.com/etobod/asus-kbd-backlight
then run: asus-kbd-backlight
```

## Why this exists

ASUS laptops expose only four backlight steps: 0% / 33% / 66% / 100%. The 33% minimum is a firmware default and, per ASUS support, cannot be lowered further in static mode. In a dark room it is too bright.

The idle timeouts built into Armoury Crate and G-Helper do not help, because they measure idleness globally: any input event wakes the backlight, including a touchpad tap. So the keyboard stays lit while you are only reading.

This tool measures idleness of the **keyboard alone**, using a `WH_KEYBOARD_LL` hook — a keyboard-only hook that pointer devices do not pass through.

This tool does **not** and cannot make the backlight dimmer than 33%. That limit is in firmware. If 33% is still too bright for you even with idle-off working, see [Going below 33%](#going-below-33) below.

## Privacy: this installs a global keyboard hook

Read this before running anything.

To know when you last typed, the program installs a system-wide low-level keyboard hook. That is the same Windows mechanism a keylogger uses, so you should not take anyone's word for what it does with it — including mine.

What the hook callback does, in full:

```python
def _proc(nCode, wParam, lParam):
    global last_key
    if nCode == 0:
        last_key = time.monotonic()          # timestamp only
    return user32.CallNextHookEx(None, nCode, wParam, lParam)
```

It assigns a timestamp and passes the event on. It does not read the virtual key code, does not accumulate anything, does not write to disk, and the program opens no network connections at all. There is no telemetry, no update check, no crash reporting.

Verify it yourself: the callback is the only place `lParam` is touched, in [`src/asus_kbd_backlight/hook.py`](src/asus_kbd_backlight/hook.py). It is about fifteen lines. Please read them.

Your antivirus may still flag the hook. That is a reasonable heuristic doing its job, not a false alarm to wave away — decide for yourself whether you trust the source you just read.

## Configuration

<details>
<summary>The config keys, the settings window and Start with Windows</summary>

| Setting | Default | Meaning |
|---|---|---|
| `timeout` | `3.0` | Seconds of keyboard idleness before turning off |
| `on_level` | `1` | Brightness while typing: 1 = 33%, 2 = 66%, 3 = 100% |
| `autostart` | `true` | Start elevated at logon via a Task Scheduler entry the app manages |
| `device_id` | `0x00050021` | ASUS ACPI endpoint for backlight brightness |

Edits are applied live — save the file (or use the settings window) and the
running daemon picks the change up within about a second, no restart.

A commented sample of every key is in [`config.example.toml`](config.example.toml).

### Settings window

Right-click the tray icon → **Settings** (or run `asus-kbd-backlight --settings`)
for a small dark window: a "stay on after typing" slider (1–60 s, with a
typeable box beside it), a brightness slider with three stops (33 / 66 / 100 %),
a **Start with Windows** checkbox, and the version. **Save** writes
`config.toml` and the change takes effect within a second; **Cancel** or closing
the window leaves everything running. `device_id` has no control here — it is a
hardware value, edited in the file on the rare occasion it is needed.

The window runs **without** Administrator rights even though the daemon is
elevated, so the config file keeps a normal owner. Opening Settings a second
time just focuses the window already open.

### Start with Windows

On by default. The app keeps a Task Scheduler entry (`asus-kbd-backlight`, *Run
with highest privileges*, *At log on*) that starts it elevated at logon with no
UAC prompt, and the elevated daemon creates or removes that entry to match the
**Start with Windows** checkbox in the settings window (config key `autostart`).
Untick it and Save, or run `asus-kbd-backlight --uninstall-task` from an
elevated prompt (*Run as administrator*), to stop it launching at logon;
`--install-task` puts it back. Both exit non-zero if they fail — use
`asus-kbd-backlight-debug.exe` or `python -m asus_kbd_backlight` to see the
message, since the windowed exe has no console. You never need to touch Task
Scheduler by hand. (Running with an explicit `--config` does not manage the
task — the scheduled entry always uses the default config location.)

</details>

## Verified models

The ACPI endpoint and level mapping are not guaranteed to be identical across the ASUS range. This table lists what is actually known to work.

| Model | Device ID | Levels | Status | Reported by |
|---|---|---|---|---|
| TUF Gaming A14 (FA401) | `0x00050021` | 0–3 | Working | maintainer |

**Please add yours.** If you get this running on a model that is not listed, open a PR adding a row, or an issue with:

- exact model string (`wmic csproduct get name`, or Settings → System → About)
- BIOS version
- the `device_id` and level mapping that worked

Negative results are just as useful as positive ones. A row saying *"Zenbook S16 — firmware re-lights the backlight, does not work"* saves the next person an evening.

### Known to have the underlying brightness problem, not yet verified with this tool

Reported by users in ASUS and G-Helper forum threads: Zenbook S14, Zenbook S16 (2024), ProArt P16 (2024), some ROG Strix models. These are listed as leads for testing, not as supported hardware.

## Going below 33%

<details>
<summary>A hardware mod, out of scope for this tool</summary>

Out of scope for this project, but since people arrive here looking for it: the only known way is a hardware modification — a resistor in series on the keyboard backlight FFC cable. A 22 Ω resistor takes measured current on a Zenbook S16 from 104/170/259 mA down to 28/45/68 mA across the three levels; 33 Ω or 47 Ω goes darker still.

Documented, with photos and a parts list, in [g-helper discussion #3731](https://github.com/seerge/g-helper/discussions/3731). It voids your warranty. It is not my mod and I have not tried it.

</details>

## License

MIT

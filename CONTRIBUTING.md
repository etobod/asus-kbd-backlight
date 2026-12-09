# Contributing

## Dev setup

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```

## Checks

```powershell
ruff check .
ruff format --check .
pytest -q
```

`pytest` runs without hardware: the WMI path is replaced by `NullBacklight`
(`--dry-run` / non-Windows), and the ctypes hook is not unit-tested.

## Trying it on real hardware

Disable "Turn off backlight after …" in Armoury Crate first (see the README).
Then, from an elevated shell:

```powershell
python -m asus_kbd_backlight --set 3     # probe: does the backlight reach level 3 and stay?
python -m asus_kbd_backlight --dry-run   # logic only, backlight untouched
python -m asus_kbd_backlight             # live
```

## Releasing

1. Bump the version in both `pyproject.toml` and
   `src/asus_kbd_backlight/__init__.py` (`tests/test_version.py` checks they
   match).
2. In `CHANGELOG.md`, rename `## [Unreleased]` to `## [X.Y.Z] - YYYY-MM-DD` and
   add a new empty `## [Unreleased]` above it.
3. Commit, then tag and push the tag:

   ```powershell
   git tag vX.Y.Z
   git push origin vX.Y.Z
   ```

The `Release` workflow (`.github/workflows/release.yml`) runs ruff and pytest,
builds both exes, and publishes a GitHub Release with the exes, their
`SHA256SUMS.txt` and the version's CHANGELOG section as notes.

## Reporting a model

Open an issue using the **Model report** template, or a PR adding a row to the
verified-models table in `README.md`. Negative results (backlight won't hold,
different `device_id`, different level mapping) are wanted too.

## Privacy-sensitive code

`src/asus_kbd_backlight/hook.py` installs a global keyboard hook. Any change to
the hook callback must keep it to "timestamp only, no key data" and
must be called out explicitly in the PR description.

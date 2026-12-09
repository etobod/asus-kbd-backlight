"""Asset lookup, frozen and from a source checkout."""

import sys
from pathlib import Path

if sys.version_info >= (3, 11):
    import tomllib
else:  # pragma: no cover - Python 3.10
    import tomli as tomllib

from asus_kbd_backlight import paths

PACKAGE = Path(__file__).resolve().parents[1] / "src" / "asus_kbd_backlight"
PYPROJECT = Path(__file__).resolve().parents[1] / "pyproject.toml"


def test_asset_dir_points_at_the_package_assets_when_not_frozen():
    assert paths.asset_dir() == PACKAGE / "assets"


def test_package_data_ships_both_icons():
    # A regular `pip install git+...` installs only what package-data names;
    # without the icons the tray and settings window fall back to defaults.
    setuptools = tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))["tool"]["setuptools"]
    patterns = setuptools["package-data"]["asus_kbd_backlight"]
    shipped = {p.name for pattern in patterns for p in PACKAGE.glob(pattern)}
    assert {"icon.ico", "icon-paused.ico"} <= shipped


def test_asset_dir_follows_meipass_when_frozen(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    assert paths.asset_dir() == tmp_path / "assets"


def test_icons_are_present_and_are_real_ico_files():
    for name in ("icon.ico", "icon-paused.ico"):
        found = paths.asset(name)
        assert found is not None, f"{name} missing - run python scripts/make-icon.py"
        head = found.read_bytes()[:6]
        # ICONDIR: reserved 0, type 1 (icon), then the image count.
        assert head[:4] == b"\x00\x00\x01\x00"
        assert int.from_bytes(head[4:6], "little") >= 5  # 16/24/32/48/256


def test_missing_asset_is_none_not_an_error(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    assert paths.asset("icon.ico") is None


def test_windowless_executable_swaps_the_debug_build_for_its_windowed_twin(fake_exe):
    tmp = fake_exe("asus-kbd-backlight-debug.exe", "asus-kbd-backlight.exe", frozen=True)
    assert paths.windowless_executable() == str(tmp / "asus-kbd-backlight.exe")


def test_windowless_executable_debug_build_without_a_twin_uses_itself(fake_exe):
    tmp = fake_exe("asus-kbd-backlight-debug.exe", frozen=True)
    assert paths.windowless_executable() == str(tmp / "asus-kbd-backlight-debug.exe")


def test_windowless_executable_keeps_a_renamed_windowed_exe(fake_exe):
    # A browser download saved as "(1)" next to an older copy must not hand the
    # settings window / logon task to that older copy.
    tmp = fake_exe("asus-kbd-backlight (1).exe", "asus-kbd-backlight.exe", frozen=True)
    assert paths.windowless_executable() == str(tmp / "asus-kbd-backlight (1).exe")


def test_windowless_executable_prefers_pythonw_from_source(fake_exe):
    tmp = fake_exe("python.exe", "pythonw.exe")
    assert paths.windowless_executable() == str(tmp / "pythonw.exe")


def test_windowless_executable_falls_back_to_python_without_pythonw(fake_exe):
    tmp = fake_exe("python.exe")
    assert paths.windowless_executable() == str(tmp / "python.exe")

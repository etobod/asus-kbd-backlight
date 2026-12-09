"""The tray dispatch table, tooltip text and Explorer-restart re-add.

The window itself, the menu pixels and the icon swap are manual;
what is pinned here is that a menu id reaches the right callback, that a
handler blowing up cannot crash the message pump, that ``TaskbarCreated``
re-adds the icon, and that the tooltip tracks the pause state. Every Win32 call
is stubbed so no test touches the real shell.
"""

import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="tray is Windows-only")

from asus_kbd_backlight import tray as tray_mod  # noqa: E402
from asus_kbd_backlight.tray import TrayIcon  # noqa: E402


@pytest.fixture
def win32(monkeypatch):
    """Neutralise the Win32 surface: no real shell icon, no real quit post."""
    notify = Mock(return_value=1)
    post_quit = Mock()
    monkeypatch.setattr(tray_mod._shell32, "Shell_NotifyIconW", notify)
    monkeypatch.setattr(tray_mod._user32, "PostQuitMessage", post_quit)
    monkeypatch.setattr(TrayIcon, "_load_icon", lambda self: None)
    # install() must never reach the real uxtheme.dll from a test.
    monkeypatch.setattr(tray_mod, "_load_uxtheme", lambda: _RecordingDll([]))
    return Mock(notify=notify, post_quit=post_quit)


class _RecordingDll:
    """A uxtheme stand-in: ``dll[n]`` returns a callable that records
    ``(n, args)`` in ``calls`` instead of calling into Windows."""

    def __init__(self, calls):
        self.calls = calls

    def __getitem__(self, ordinal):
        return lambda *args: self.calls.append((ordinal, args))


@pytest.fixture
def callbacks():
    return Mock(settings=Mock(), toggle=Mock(), quit=Mock())


def _tray(callbacks):
    return TrayIcon(
        on_settings=callbacks.settings,
        on_toggle_pause=callbacks.toggle,
        on_quit=callbacks.quit,
    )


def test_menu_ids_reach_their_callbacks(win32, callbacks):
    t = _tray(callbacks)
    t._dispatch(TrayIcon.ID_SETTINGS)
    t._dispatch(TrayIcon.ID_PAUSE)
    callbacks.settings.assert_called_once_with()
    callbacks.toggle.assert_called_once_with()


def test_quit_id_calls_back_then_posts_wm_quit(win32, callbacks):
    t = _tray(callbacks)
    t._dispatch(TrayIcon.ID_QUIT)
    callbacks.quit.assert_called_once_with()
    win32.post_quit.assert_called_once_with(0)


def test_unknown_command_id_is_ignored(win32, callbacks):
    t = _tray(callbacks)
    t._dispatch(4242)  # e.g. a stray WM_COMMAND
    callbacks.settings.assert_not_called()
    callbacks.toggle.assert_not_called()
    callbacks.quit.assert_not_called()


def test_a_raising_handler_does_not_propagate(win32, callbacks):
    callbacks.settings.side_effect = RuntimeError("boom")
    t = _tray(callbacks)
    t._dispatch(TrayIcon.ID_SETTINGS)  # must not raise - would kill the pump


def test_wm_command_is_routed_through_dispatch(win32, callbacks):
    t = _tray(callbacks)
    t._wndproc(0, tray_mod.WM_COMMAND, TrayIcon.ID_PAUSE, 0)
    callbacks.toggle.assert_called_once_with()


def test_left_click_opens_settings(win32, callbacks):
    t = _tray(callbacks)
    t._wndproc(0, tray_mod.WM_TRAYICON, 0, tray_mod.WM_LBUTTONDBLCLK)
    callbacks.settings.assert_called_once_with()


def test_right_click_shows_the_menu(win32, callbacks, monkeypatch):
    shown = Mock()
    monkeypatch.setattr(TrayIcon, "_show_menu", shown)
    t = _tray(callbacks)
    t._wndproc(0, tray_mod.WM_TRAYICON, 0, tray_mod.WM_RBUTTONUP)
    shown.assert_called_once()


def test_wm_close_and_endsession_quit(win32, callbacks):
    t = _tray(callbacks)
    assert t._wndproc(0, tray_mod.WM_QUERYENDSESSION, 0, 0) == 1
    t._wndproc(0, tray_mod.WM_CLOSE, 0, 0)
    assert callbacks.quit.call_count == 2
    assert win32.post_quit.call_count == 2


def test_taskbar_created_readds_the_icon(win32, callbacks):
    t = _tray(callbacks)
    win32.notify.reset_mock()
    t._wndproc(0, t._taskbar_created, 0, 0)
    win32.notify.assert_called_once()
    assert win32.notify.call_args[0][0] == tray_mod.NIM_ADD


def test_tooltip_tracks_pause_state(win32, callbacks):
    t = _tray(callbacks)
    assert "running" in t.tooltip()
    t.set_paused(True)
    assert "paused" in t.tooltip()
    t.set_paused(False)
    assert "running" in t.tooltip()


def test_load_icon_picks_the_paused_variant_when_paused(callbacks, monkeypatch):
    asked = []
    monkeypatch.setattr(tray_mod.paths, "asset", lambda name: asked.append(name) or None)
    t = _tray(callbacks)

    t._load_icon()
    t._paused = True
    t._load_icon()
    assert asked == ["icon.ico", "icon-paused.ico"]


def test_status_provider_supplies_the_tooltip_and_falls_back_on_error(win32, callbacks):
    text = ["asus-kbd-backlight 0.2.0 — running, off after 3s"]
    t = TrayIcon(
        on_settings=callbacks.settings, on_toggle_pause=callbacks.toggle,
        on_quit=callbacks.quit, status_provider=lambda: text[0],
    )
    assert t.tooltip() == text[0]
    text[0] = "off after 6s"
    assert "6s" in t.tooltip()

    def boom():
        raise RuntimeError("nope")

    t._status_provider = boom
    assert "running" in t.tooltip()  # fell back to the static string, no raise


def test_wm_timer_pushes_a_modify_only_when_the_tooltip_changed(win32, callbacks):
    tip = ["off after 3s"]
    t = TrayIcon(
        on_settings=callbacks.settings, on_toggle_pause=callbacks.toggle,
        on_quit=callbacks.quit, status_provider=lambda: tip[0],
    )
    t._hwnd = 77
    t._notify(tray_mod.NIM_ADD)          # seeds _last_tip
    win32.notify.reset_mock()

    t._wndproc(77, tray_mod.WM_TIMER, tray_mod._TOOLTIP_TIMER_ID, 0)
    win32.notify.assert_not_called()     # unchanged -> no churn

    tip[0] = "off after 30s"
    t._wndproc(77, tray_mod.WM_TIMER, tray_mod._TOOLTIP_TIMER_ID, 0)
    win32.notify.assert_called_once()
    assert win32.notify.call_args[0][0] == tray_mod.NIM_MODIFY


def test_set_paused_pushes_a_modify_when_installed(win32, callbacks):
    t = _tray(callbacks)
    t._hwnd = 1234  # pretend install() ran
    win32.notify.reset_mock()
    t.set_paused(True)
    win32.notify.assert_called_once()
    assert win32.notify.call_args[0][0] == tray_mod.NIM_MODIFY


def test_notify_frees_the_icon_on_a_paused_state_change(win32, callbacks, monkeypatch):
    # LoadImageW is used without LR_SHARED, so a genuine icon swap owns an
    # HICON that must be released or the daemon leaks a GDI handle per Pause
    # toggle. A tooltip-only NIM_MODIFY (unchanged paused state) must not
    # reload at all - see test_notify_skips_the_icon_reload_when_unchanged.
    handles = iter([111, 222])
    monkeypatch.setattr(TrayIcon, "_load_icon", lambda self: next(handles))
    destroyed = Mock()
    monkeypatch.setattr(tray_mod._user32, "DestroyIcon", destroyed)
    t = _tray(callbacks)
    t._hwnd = 1  # pretend install() ran

    t._notify(tray_mod.NIM_ADD)       # nothing loaded yet -> loads 111
    t._paused = True
    t._notify(tray_mod.NIM_MODIFY)    # paused state changed -> frees 111, loads 222

    assert [c.args[0] for c in destroyed.call_args_list] == [111]
    assert t._hicon == 222


def test_notify_skips_the_icon_reload_when_paused_state_is_unchanged(win32, callbacks, monkeypatch):
    # A tooltip-only update (e.g. a live-reloaded timeout, polled every 2s)
    # must not touch disk (LoadImageW) or GDI (DestroyIcon) at all.
    load_icon = Mock(return_value=111)
    monkeypatch.setattr(TrayIcon, "_load_icon", load_icon)
    destroyed = Mock()
    monkeypatch.setattr(tray_mod._user32, "DestroyIcon", destroyed)
    t = _tray(callbacks)
    t._hwnd = 1

    t._notify(tray_mod.NIM_ADD)
    load_icon.reset_mock()

    t._notify(tray_mod.NIM_MODIFY, tip="off after 6s")
    t._notify(tray_mod.NIM_MODIFY, tip="off after 9s")

    load_icon.assert_not_called()
    destroyed.assert_not_called()
    assert t._hicon == 111


def test_remove_frees_the_icon_and_is_reentrant_via_wm_destroy(win32, callbacks, monkeypatch):
    monkeypatch.setattr(TrayIcon, "_load_icon", lambda self: 999)
    destroyed = Mock()
    monkeypatch.setattr(tray_mod._user32, "DestroyIcon", destroyed)
    t = _tray(callbacks)

    def fake_destroy_window(hwnd):
        # Windows dispatches WM_DESTROY synchronously from DestroyWindow; that
        # handler calls back into remove().
        t._wndproc(hwnd, tray_mod.WM_DESTROY, 0, 0)

    destroy_window = Mock(side_effect=fake_destroy_window)
    monkeypatch.setattr(tray_mod._user32, "DestroyWindow", destroy_window)

    t._hwnd = 4321
    t._hicon = 999
    win32.notify.reset_mock()
    t.remove()

    deletes = [c for c in win32.notify.call_args_list if c.args[0] == tray_mod.NIM_DELETE]
    assert len(deletes) == 1          # not doubled by the re-entrant remove()
    destroy_window.assert_called_once_with(4321)
    destroyed.assert_called_once_with(999)
    assert t._hwnd is None


@pytest.fixture
def stubbed_user32(monkeypatch):
    """Replace the whole user32 surface: every window call is a Mock, the
    window gets a fixed fake handle, and DefWindowProcW answers 0."""
    user32 = Mock()
    user32.CreateWindowExW.return_value = 4321
    user32.DefWindowProcW.return_value = 0
    monkeypatch.setattr(tray_mod, "_user32", user32)
    return user32


def test_failed_icon_add_keeps_the_window_and_does_not_quit(win32, callbacks, stubbed_user32):
    # The shell refuses NIM_ADD (e.g. Explorer not up yet at logon); every
    # other Shell_NotifyIconW message still succeeds.
    win32.notify.side_effect = lambda msg, *a, **k: 0 if msg == tray_mod.NIM_ADD else 1
    t = _tray(callbacks)

    t.install()  # must not raise

    stubbed_user32.DestroyWindow.assert_not_called()
    stubbed_user32.PostQuitMessage.assert_not_called()
    assert t._hwnd == 4321  # the window survives so TaskbarCreated can re-add


def test_wm_destroy_does_not_post_quit(win32, callbacks, stubbed_user32):
    t = _tray(callbacks)
    t._hwnd = 4321  # pretend install() ran
    t._wndproc(4321, tray_mod.WM_DESTROY, 0, 0)
    stubbed_user32.PostQuitMessage.assert_not_called()


def test_no_modify_while_the_icon_is_not_shown(win32, callbacks):
    tip = ["off after 3s"]
    t = TrayIcon(
        on_settings=callbacks.settings, on_toggle_pause=callbacks.toggle,
        on_quit=callbacks.quit, status_provider=lambda: tip[0],
    )
    t._hwnd = 77            # the window exists ...
    t._icon_missing = True  # ... but the shell refused the icon
    tip[0] = "off after 30s"
    win32.notify.reset_mock()

    t._wndproc(77, tray_mod.WM_TIMER, tray_mod._TOOLTIP_TIMER_ID, 0)
    t.set_paused(True)

    modifies = [c for c in win32.notify.call_args_list if c.args[0] == tray_mod.NIM_MODIFY]
    assert modifies == []


def _refuse_add(msg, *a, **k):
    # Explorer not up yet: the shell refuses NIM_ADD, and NIM_MODIFY too (there
    # is no icon to modify); NIM_DELETE still answers success.
    return 0 if msg in (tray_mod.NIM_ADD, tray_mod.NIM_MODIFY) else 1


def _modifies(notify):
    return [c for c in notify.call_args_list if c.args[0] == tray_mod.NIM_MODIFY]


def test_retry_timer_adds_the_icon_and_stops(win32, callbacks, stubbed_user32):
    win32.notify.side_effect = _refuse_add
    t = TrayIcon(
        on_settings=callbacks.settings, on_toggle_pause=callbacks.toggle,
        on_quit=callbacks.quit, status_provider=lambda: "off after 3s",
    )
    t.install()  # NIM_ADD refused -> retry timer armed

    # The shell is up now: the next retry tick's NIM_ADD succeeds.
    win32.notify.side_effect = None
    win32.notify.return_value = 1
    win32.notify.reset_mock()
    stubbed_user32.reset_mock()

    t._wndproc(4321, tray_mod.WM_TIMER, tray_mod._RETRY_TIMER_ID, 0)

    adds = [c for c in win32.notify.call_args_list if c.args[0] == tray_mod.NIM_ADD]
    assert len(adds) == 1
    killed = [c.args[:2] for c in stubbed_user32.KillTimer.call_args_list]
    assert (4321, tray_mod._RETRY_TIMER_ID) in killed
    started = [c.args[:2] for c in stubbed_user32.SetTimer.call_args_list]
    assert (4321, tray_mod._TOOLTIP_TIMER_ID) in started

    # The icon is marked shown: a pause change now pushes NIM_MODIFY.
    win32.notify.reset_mock()
    t.set_paused(True)
    assert len(_modifies(win32.notify)) == 1


def test_taskbar_created_adds_the_icon_after_a_failed_install(win32, callbacks, stubbed_user32):
    for retries_gave_up in (False, True):
        win32.notify.side_effect = _refuse_add
        t = _tray(callbacks)
        t.install()  # NIM_ADD refused
        if retries_gave_up:
            for _ in range(30):  # every retry tick is refused too
                t._wndproc(4321, tray_mod.WM_TIMER, tray_mod._RETRY_TIMER_ID, 0)

        # Explorer (re)starts and broadcasts TaskbarCreated; NIM_ADD now succeeds.
        win32.notify.side_effect = None
        win32.notify.return_value = 1
        win32.notify.reset_mock()

        t._wndproc(4321, t._taskbar_created, 0, 0)

        adds = [c for c in win32.notify.call_args_list if c.args[0] == tray_mod.NIM_ADD]
        assert len(adds) == 1, f"retries_gave_up={retries_gave_up}"

        # Marked shown: set_paused() is no longer swallowed.
        win32.notify.reset_mock()
        t.set_paused(True)
        assert len(_modifies(win32.notify)) == 1, f"retries_gave_up={retries_gave_up}"


def test_retry_gives_up_after_the_limit(win32, callbacks, stubbed_user32):
    win32.notify.side_effect = _refuse_add
    t = _tray(callbacks)
    t.install()  # NIM_ADD refused -> retry timer armed
    stubbed_user32.reset_mock()

    for _ in range(30):  # the plan's limit: 30 tries, 2 s apart
        t._wndproc(4321, tray_mod.WM_TIMER, tray_mod._RETRY_TIMER_ID, 0)

    killed = [c.args[:2] for c in stubbed_user32.KillTimer.call_args_list]
    assert killed == [(4321, tray_mod._RETRY_TIMER_ID)]

    win32.notify.reset_mock()
    t._wndproc(4321, tray_mod.WM_TIMER, tray_mod._RETRY_TIMER_ID, 0)  # a late tick
    adds = [c for c in win32.notify.call_args_list if c.args[0] == tray_mod.NIM_ADD]
    assert adds == []


def test_a_retry_that_succeeds_on_the_last_try_still_kills_the_timer(
    win32, callbacks, stubbed_user32
):
    win32.notify.side_effect = _refuse_add
    t = _tray(callbacks)
    t.install()
    for _ in range(29):  # tries 1..29 refused
        t._wndproc(4321, tray_mod.WM_TIMER, tray_mod._RETRY_TIMER_ID, 0)
    stubbed_user32.reset_mock()
    win32.notify.side_effect = None
    win32.notify.return_value = 1

    t._wndproc(4321, tray_mod.WM_TIMER, tray_mod._RETRY_TIMER_ID, 0)  # try 30 works

    killed = [c.args[:2] for c in stubbed_user32.KillTimer.call_args_list]
    assert killed == [(4321, tray_mod._RETRY_TIMER_ID)]


def test_a_retry_counts_an_icon_the_shell_already_has_as_shown(
    win32, callbacks, stubbed_user32
):
    # The first add timed out but the icon got added: NIM_ADD now fails for the
    # existing uid while NIM_MODIFY works.
    win32.notify.side_effect = lambda msg, *a, **k: 0 if msg == tray_mod.NIM_ADD else 1
    t = _tray(callbacks)
    t.install()
    stubbed_user32.reset_mock()

    t._wndproc(4321, tray_mod.WM_TIMER, tray_mod._RETRY_TIMER_ID, 0)

    killed = [c.args[:2] for c in stubbed_user32.KillTimer.call_args_list]
    assert killed == [(4321, tray_mod._RETRY_TIMER_ID)]
    win32.notify.reset_mock()
    t.set_paused(True)
    assert len(_modifies(win32.notify)) == 1


def test_install_lets_taskbar_created_through_uipi(win32, callbacks, stubbed_user32):
    stubbed_user32.RegisterWindowMessageW.return_value = 0xC123
    t = _tray(callbacks)
    t.install()
    stubbed_user32.ChangeWindowMessageFilterEx.assert_called_once()
    hwnd, msg, action = stubbed_user32.ChangeWindowMessageFilterEx.call_args.args[:3]
    assert (hwnd, msg, action) == (4321, 0xC123, 1)  # MSGFLT_ALLOW


def test_remove_kills_the_retry_timer(win32, callbacks, stubbed_user32):
    win32.notify.side_effect = _refuse_add
    t = _tray(callbacks)
    t.install()  # NIM_ADD refused -> retry timer armed
    stubbed_user32.reset_mock()

    t.remove()

    killed = [c.args[:2] for c in stubbed_user32.KillTimer.call_args_list]
    assert (4321, tray_mod._RETRY_TIMER_ID) in killed


def test_a_raising_quit_callback_still_posts_wm_quit(win32, callbacks):
    # WM_CLOSE / WM_QUERYENDSESSION reach _quit straight off the WndProc
    # boundary; a raising on_quit must not skip PostQuitMessage.
    callbacks.quit.side_effect = RuntimeError("boom")
    t = _tray(callbacks)
    t._wndproc(0, tray_mod.WM_CLOSE, 0, 0)  # must not raise
    win32.post_quit.assert_called_once_with(0)


class _NoOrdinalsDll:
    """A uxtheme stand-in whose ordinal lookup fails, as ctypes does for a
    missing export: ``dll[135]`` / ``dll[136]`` raise AttributeError."""

    def __getitem__(self, ordinal):
        raise AttributeError(f"function ordinal {ordinal} not found")


def _loader_raises_oserror():
    raise OSError("uxtheme.dll could not be loaded")


def test_install_survives_missing_dark_menu_support(
    win32, callbacks, stubbed_user32, monkeypatch
):
    # Pin a 1903+ build so the uxtheme lookups are really attempted.
    monkeypatch.setattr(
        tray_mod.sys, "getwindowsversion", lambda: SimpleNamespace(build=18362)
    )
    for label, loader in (
        ("loader raises OSError", _loader_raises_oserror),
        ("ordinal lookup raises AttributeError", lambda: _NoOrdinalsDll()),
    ):
        monkeypatch.setattr(tray_mod, "_load_uxtheme", loader)
        win32.notify.reset_mock()
        stubbed_user32.reset_mock()
        stubbed_user32.CreateWindowExW.return_value = 4321
        t = _tray(callbacks)

        try:
            t.install()
        except Exception as exc:  # noqa: BLE001 - the criterion is "raises nothing"
            pytest.fail(f"{label}: install() raised {exc!r}")

        stubbed_user32.CreateWindowExW.assert_called_once()
        assert t._hwnd == 4321, label
        stubbed_user32.DestroyWindow.assert_not_called()
        adds = [c for c in win32.notify.call_args_list if c.args[0] == tray_mod.NIM_ADD]
        assert len(adds) == 1, label


def test_install_forces_dark_menus(win32, callbacks, stubbed_user32, monkeypatch):
    # uxtheme ordinal 135 is SetPreferredAppMode (2 = ForceDark), ordinal 136
    # is FlushMenuThemes; both once, in that order.
    calls = []
    monkeypatch.setattr(tray_mod, "_load_uxtheme", lambda: _RecordingDll(calls))
    monkeypatch.setattr(  # Windows 10 1903 (18362) and later
        tray_mod.sys, "getwindowsversion", lambda: SimpleNamespace(build=18362)
    )
    t = _tray(callbacks)

    t.install()

    assert calls == [(135, (2,)), (136, ())]


def test_install_skips_the_uxtheme_ordinals_before_1903(
    win32, callbacks, stubbed_user32, monkeypatch
):
    # Windows 10 1809 is build 17763: there ordinal 135 is AllowDarkModeForApp,
    # so neither ordinal may be called; the tray still installs.
    calls = []
    monkeypatch.setattr(tray_mod, "_load_uxtheme", lambda: _RecordingDll(calls))
    monkeypatch.setattr(
        tray_mod.sys, "getwindowsversion", lambda: SimpleNamespace(build=17763)
    )
    t = _tray(callbacks)

    t.install()

    assert calls == []
    assert t._hwnd == 4321
    adds = [c for c in win32.notify.call_args_list if c.args[0] == tray_mod.NIM_ADD]
    assert len(adds) == 1

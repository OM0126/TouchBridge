from unittest.mock import Mock, call

import pytest
from evdev import ecodes as e

from touchbridge.controllers import linux_controller as linux
from touchbridge.controllers.mock_controller import MockController


@pytest.fixture
def device(monkeypatch):
    monkeypatch.setattr(linux.os, "geteuid", lambda: 1000)
    monkeypatch.setattr(linux.Path, "is_char_device", lambda path: True)
    monkeypatch.setattr(linux.os, "access", lambda *args: True)
    factory = Mock()
    monkeypatch.setattr(linux, "UInput", factory)
    return factory


def test_slow_movement_and_session_reset():
    c = MockController(0.5)
    for _ in range(10):
        c.move(0.2, -0.2)
    c.move(-1, 1)
    c.release_all()
    c.move(-1, 1)
    assert list(c.events) == [("move", 1, -1)]
    c.move(-3, 3)
    assert c.events[-1] == ("move", -2, 2)


@pytest.mark.parametrize("bad", [True, float("nan"), float("inf"), 2049, -2049, "5", None])
def test_reject_bad_axes_atomically(bad):
    c = MockController()
    with pytest.raises(ValueError):
        c.move(0.9, bad)
    c.move(0.2, 0)
    assert not c.events


def test_clicks_and_drag_on_exception():
    with pytest.raises(ConnectionError), MockController() as c:
        c.double_click()
        c.right_click()
        c.press_left()
        c.press_left()
        c.left_click()
        c.move(3, 4)
        raise ConnectionError
    click = [("button", "left", True), ("button", "left", False)]
    assert list(c.events) == click * 2 + [
        ("button", "right", True),
        ("button", "right", False),
        click[0],
        ("move", 3, 4),
        click[1],
        ("close",),
    ]
    c.close()
    with pytest.raises(RuntimeError):
        c.move(1, 1)


def test_mouse_reports(device):
    with linux.LinuxController() as c:
        c.move(5, -3)
        c.left_click()
        c.right_click()
    assert device.call_args.args[0][e.EV_KEY] == [e.BTN_LEFT, e.BTN_RIGHT]
    assert device.return_value.method_calls == [
        call.write(e.EV_REL, e.REL_X, 5),
        call.write(e.EV_REL, e.REL_Y, -3),
        call.syn(),
        call.write(e.EV_KEY, e.BTN_LEFT, 1),
        call.syn(),
        call.write(e.EV_KEY, e.BTN_LEFT, 0),
        call.syn(),
        call.write(e.EV_KEY, e.BTN_RIGHT, 1),
        call.syn(),
        call.write(e.EV_KEY, e.BTN_RIGHT, 0),
        call.syn(),
        call.close(),
    ]


@pytest.mark.parametrize("fine", [True, False])
def test_scroll(device, fine):
    with linux.LinuxController(high_resolution=fine) as c:
        c.scroll(60, -60)
        c.scroll_horizontal(60)
        c.scroll_vertical(-60)
        c.scroll_vertical(-110)
        c.release_all()
        c.scroll_vertical(-10)
    reports = device.return_value.write.call_args_list
    assert reports.count(call(e.EV_REL, e.REL_WHEEL, -1)) == 1
    assert reports.count(call(e.EV_REL, e.REL_HWHEEL, 1)) == 1
    assert (call(e.EV_REL, e.REL_WHEEL_HI_RES, -60) in reports) == fine
    assert (call(e.EV_REL, e.REL_HWHEEL_HI_RES, 60) in reports) == fine


def test_failed_sync_still_releases(device):
    device.return_value.syn.side_effect = [OSError(), None]
    with pytest.raises(OSError), linux.LinuxController() as c:
        c.press_left()
    device.return_value.write.assert_called_with(e.EV_KEY, e.BTN_LEFT, 0)
    device.return_value.close.assert_called_once()


def test_permissions(device, monkeypatch):
    monkeypatch.setattr(linux.os, "access", lambda *args: False)
    with pytest.raises(PermissionError, match="/dev/uinput"):
        linux.LinuxController()
    device.assert_not_called()

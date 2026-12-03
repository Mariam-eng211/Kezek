"""Hardware protocol (ESP32 messages) and T2's feature/model helpers, on synthetic inputs."""
from __future__ import annotations

import numpy as np
import pytest

from kezek.hardware import LinkState, VirtualLink, encode, parse_line


def test_parse_line_accepts_messages_and_ignores_noise():
    assert parse_line(b'{"t":"hb","id":2,"seq":5,"rssi":-40}\r\n') == {"t": "hb", "id": 2, "seq": 5, "rssi": -40}
    assert parse_line("ets Jun  8 2016 00:22:57 rst:0x1") is None     # ESP32 boot noise
    assert parse_line("{broken json") is None
    assert parse_line('{"no_type": 1}') is None
    assert parse_line(encode({"t": "cmd", "id": 2, "op": "verify"})) == {"t": "cmd", "id": 2, "op": "verify"}


def test_heartbeat_timeout_declares_board_lost_then_back():
    s = LinkState(timeout_s=1.0)
    s.handle({"t": "hb", "id": 2}, now=0.0)
    assert s.update(now=0.5) == []                     # first heartbeat: alive, no event
    assert s.update(now=1.6) == [("drone_lost", 2)]    # silent for more than 1 s
    s.handle({"t": "hb", "id": 2}, now=2.0)
    assert s.update(now=2.1) == [("drone_back", 2)]


def test_boot_button_toggles_ground_link():
    s = LinkState()
    s.handle({"t": "link", "up": 0}, now=0.0)
    assert s.link_up is False and s.update(now=0.1) == [("link_lost",)]
    s.handle({"t": "link", "up": 1}, now=0.2)
    assert s.update(now=0.3) == [("link_back",)]


def test_virtual_link_led_commands_only_on_change():
    v = VirtualLink()
    v.set_led(2, True); v.set_led(2, True); v.set_led(2, False)
    assert [m["op"] for m in v.sent] == ["verify", "fly"]


def test_t2_features_and_metrics_on_synthetic_image():
    pytest.importorskip("sklearn")
    from kezek.features import features
    from kezek.model import FEATURES, auc, to_unit, top_precision, top_recall

    rng = np.random.default_rng(0)
    rgb = rng.uniform(0, 255, (64, 64, 3))
    nir = rng.uniform(0, 255, (64, 64))
    f = features(rgb, nir, np.ones((64, 64), bool))
    assert set(FEATURES) <= set(f)                      # all 15 model inputs are produced
    y = np.array([1, 1, 0, 0, 1])
    s = np.array([0.9, 0.8, 0.1, 0.2, 0.7])
    assert auc(y, s) == 1.0
    assert top_recall(y, s, 0.4) == pytest.approx(2 / 3)
    assert top_precision(y, s, 0.4) == 1.0
    u = to_unit(np.array([5.0, -1.0, 3.0]))
    assert u.min() == 0 and u.max() == 1 and list(np.argsort(u)) == [1, 2, 0]

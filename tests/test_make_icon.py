"""scripts/make-icon.py: the generated assets."""

from __future__ import annotations

import importlib.util
import struct
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "make-icon.py"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def _load_script():
    spec = importlib.util.spec_from_file_location("make_icon", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_writes_a_128px_png(monkeypatch, tmp_path):
    make_icon = _load_script()
    # Only the .png is under test; keep the .ico renders small so the test is quick.
    monkeypatch.setattr(make_icon, "SIZES", (16,))

    assert make_icon.main(tmp_path) == 0

    png = tmp_path / "icon.png"
    assert png.is_file()
    data = png.read_bytes()
    assert data[:8] == PNG_SIGNATURE
    # The first chunk is IHDR: length 13, then width, height, bit depth, colour type.
    length, tag = struct.unpack(">I4s", data[8:16])
    assert (length, tag) == (13, b"IHDR")
    width, height, depth, colour = struct.unpack(">IIBB", data[16:26])
    assert (width, height) == (128, 128)
    assert (depth, colour) == (8, 6)  # 8-bit RGBA, so the transparent corners survive

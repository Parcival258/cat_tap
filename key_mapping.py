"""Keyboard layout definition and pynput key-to-keycap mapping.

Defines the visual 65% mechanical keyboard rows (white keycaps with orange
accent keys matching the reference cat overlay) and maps global keyboard
events to a normalized key ID, display label, and keyboard coordinates.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class KeyCap:
    """Single keycap on the rendered 65% mechanical keyboard."""

    key_id: str
    row: int
    x_units: float
    width_units: float
    accent: bool = False


# 5 rows x 15 units wide (65%-style compact mechanical keyboard)
# Matches the visual style in the reference: mostly white keys with orange
# accent keys on the left modifier/tab cluster and bottom-right enter/arrow.
KEYBOARD_ROWS: tuple[tuple[KeyCap, ...], ...] = (
    # Row 0: Esc, 1..0, -, =, Backspace (total 15u)
    (
        KeyCap("esc", 0, 0.0, 1.0),
        KeyCap("1", 0, 1.0, 1.0),
        KeyCap("2", 0, 2.0, 1.0),
        KeyCap("3", 0, 3.0, 1.0),
        KeyCap("4", 0, 4.0, 1.0),
        KeyCap("5", 0, 5.0, 1.0),
        KeyCap("6", 0, 6.0, 1.0),
        KeyCap("7", 0, 7.0, 1.0),
        KeyCap("8", 0, 8.0, 1.0),
        KeyCap("9", 0, 9.0, 1.0),
        KeyCap("0", 0, 10.0, 1.0),
        KeyCap("minus", 0, 11.0, 1.0),
        KeyCap("equal", 0, 12.0, 1.0),
        KeyCap("backspace", 0, 13.0, 2.0),
    ),
    # Row 1: Tab, Q..P, [, ], \ (total 15u)
    (
        KeyCap("tab", 1, 0.0, 1.5, accent=True),
        KeyCap("q", 1, 1.5, 1.0),
        KeyCap("w", 1, 2.5, 1.0),
        KeyCap("e", 1, 3.5, 1.0),
        KeyCap("r", 1, 4.5, 1.0),
        KeyCap("t", 1, 5.5, 1.0),
        KeyCap("y", 1, 6.5, 1.0),
        KeyCap("u", 1, 7.5, 1.0),
        KeyCap("i", 1, 8.5, 1.0),
        KeyCap("o", 1, 9.5, 1.0),
        KeyCap("p", 1, 10.5, 1.0),
        KeyCap("bracketleft", 1, 11.5, 1.0),
        KeyCap("bracketright", 1, 12.5, 1.0),
        KeyCap("backslash", 1, 13.5, 1.5),
    ),
    # Row 2: Caps, A..L, ;, ', Enter (total 15u)
    (
        KeyCap("caps_lock", 2, 0.0, 1.75, accent=True),
        KeyCap("a", 2, 1.75, 1.0),
        KeyCap("s", 2, 2.75, 1.0),
        KeyCap("d", 2, 3.75, 1.0),
        KeyCap("f", 2, 4.75, 1.0),
        KeyCap("g", 2, 5.75, 1.0),
        KeyCap("h", 2, 6.75, 1.0),
        KeyCap("j", 2, 7.75, 1.0),
        KeyCap("k", 2, 8.75, 1.0),
        KeyCap("l", 2, 9.75, 1.0),
        KeyCap("semicolon", 2, 10.75, 1.0),
        KeyCap("apostrophe", 2, 11.75, 1.0),
        KeyCap("enter", 2, 12.75, 2.25),
    ),
    # Row 3: Shift, Z..M, ,, ., /, Shift (total 15u)
    (
        KeyCap("shift", 3, 0.0, 2.25),
        KeyCap("z", 3, 2.25, 1.0),
        KeyCap("x", 3, 3.25, 1.0),
        KeyCap("c", 3, 4.25, 1.0),
        KeyCap("v", 3, 5.25, 1.0),
        KeyCap("b", 3, 6.25, 1.0),
        KeyCap("n", 3, 7.25, 1.0),
        KeyCap("m", 3, 8.25, 1.0),
        KeyCap("comma", 3, 9.25, 1.0),
        KeyCap("period", 3, 10.25, 1.0),
        KeyCap("slash", 3, 11.25, 1.0),
        KeyCap("shift_r", 3, 12.25, 2.75),
    ),
    # Row 4: Ctrl, Win, Alt, Space, Alt, Fn, Left, Down/Up, Right (total 15u)
    (
        KeyCap("ctrl", 4, 0.0, 1.25),
        KeyCap("cmd", 4, 1.25, 1.25),
        KeyCap("alt", 4, 2.5, 1.25),
        KeyCap("space", 4, 3.75, 6.25),
        KeyCap("alt_r", 4, 10.0, 1.0),
        KeyCap("fn", 4, 11.0, 1.0),
        KeyCap("left", 4, 12.0, 1.0),
        KeyCap("down", 4, 13.0, 1.0),
        KeyCap("right", 4, 14.0, 1.0, accent=True),
    ),
)

KEYBOARD_TOTAL_UNITS = 15.0
KEYBOARD_TOTAL_ROWS = 5.0

KEYCAP_BY_ID: dict[str, KeyCap] = {
    cap.key_id: cap for row in KEYBOARD_ROWS for cap in row
}

_CHAR_TO_KEY_ID: dict[str, str] = {
    "-": "minus",
    "_": "minus",
    "=": "equal",
    "+": "equal",
    "[": "bracketleft",
    "{": "bracketleft",
    "]": "bracketright",
    "}": "bracketright",
    "\\": "backslash",
    "|": "backslash",
    ";": "semicolon",
    ":": "semicolon",
    "'": "apostrophe",
    '"': "apostrophe",
    ",": "comma",
    "<": "comma",
    ".": "period",
    ">": "period",
    "/": "slash",
    "?": "slash",
    "!": "1",
    "@": "2",
    "#": "3",
    "$": "4",
    "%": "5",
    "^": "6",
    "&": "7",
    "*": "8",
    "(": "9",
    ")": "0",
}

_SPECIAL_NAME_TO_KEY_ID: dict[str, tuple[str, str]] = {
    "esc": ("esc", "ESC"),
    "tab": ("tab", "TAB"),
    "caps_lock": ("caps_lock", "CAPS"),
    "shift": ("shift", "SHIFT"),
    "shift_l": ("shift", "SHIFT"),
    "shift_r": ("shift_r", "SHIFT"),
    "ctrl": ("ctrl", "CTRL"),
    "ctrl_l": ("ctrl", "CTRL"),
    "ctrl_r": ("ctrl", "CTRL"),
    "alt": ("alt", "ALT"),
    "alt_l": ("alt", "ALT"),
    "alt_r": ("alt_r", "ALT"),
    "alt_gr": ("alt_r", "ALT"),
    "cmd": ("cmd", "WIN"),
    "cmd_l": ("cmd", "WIN"),
    "cmd_r": ("cmd", "WIN"),
    "space": ("space", "SPACE"),
    "enter": ("enter", "ENTER"),
    "return": ("enter", "ENTER"),
    "backspace": ("backspace", "⌫"),
    "delete": ("backspace", "DEL"),
    "left": ("left", "←"),
    "right": ("right", "→"),
    "up": ("down", "↑"),
    "down": ("down", "↓"),
}

# Windows virtual key codes -> (key_id, label)
_VK_SPECIAL: dict[int, tuple[str, str]] = {
    0x08: ("backspace", "⌫"),
    0x09: ("tab", "TAB"),
    0x0D: ("enter", "ENTER"),
    0x14: ("caps_lock", "CAPS"),
    0x1B: ("esc", "ESC"),
    0x20: ("space", "SPACE"),
    0x25: ("left", "←"),
    0x26: ("down", "↑"),
    0x27: ("right", "→"),
    0x28: ("down", "↓"),
    0x2E: ("backspace", "DEL"),
    0x5B: ("cmd", "WIN"),
    0x5C: ("cmd", "WIN"),
    0xA0: ("shift", "SHIFT"),
    0xA1: ("shift_r", "SHIFT"),
    0xA2: ("ctrl", "CTRL"),
    0xA3: ("ctrl", "CTRL"),
    0xA4: ("alt", "ALT"),
    0xA5: ("alt_r", "ALT"),
    0xBA: ("semicolon", ";"),
    0xBB: ("equal", "="),
    0xBC: ("comma", ","),
    0xBD: ("minus", "-"),
    0xBE: ("period", "."),
    0xBF: ("slash", "/"),
    0xC0: ("esc", "`"),
    0xDB: ("bracketleft", "["),
    0xDC: ("backslash", "\\"),
    0xDD: ("bracketright", "]"),
    0xDE: ("apostrophe", "'"),
}

_VK_TO_CHAR: dict[int, str] = {
    **{code: chr(code).lower() for code in range(0x30, 0x3A)},  # 0-9
    **{code: chr(code).lower() for code in range(0x41, 0x5B)},  # A-Z
    0x20: " ",
}

# Exact list of keyboard virtual keys to poll with GetAsyncKeyState on Windows
# (excludes mouse buttons 0x01..0x06 and aggregate modifier VKs 0x10..0x12).
POLLABLE_VKS: tuple[int, ...] = tuple(
    sorted(
        set(_VK_SPECIAL.keys())
        | set(range(0x30, 0x3A))
        | set(range(0x41, 0x5B))
        | set(range(0x70, 0x7C))  # F1..F12
    )
)


@dataclass(frozen=True)
class MappedKey:
    """Resolved key identity, floating label, and normalized keyboard position."""

    key_id: str
    label: str
    norm_x: float  # [0.0, 1.0] across keyboard width
    norm_y: float  # [0.0, 1.0] across keyboard height


def _coords_for_key_id(key_id: str) -> tuple[float, float]:
    cap = KEYCAP_BY_ID.get(key_id)
    if cap is None:
        return (0.5, 0.5)
    cx = (cap.x_units + cap.width_units * 0.5) / KEYBOARD_TOTAL_UNITS
    cy = (cap.row + 0.5) / KEYBOARD_TOTAL_ROWS
    return (cx, cy)


def resolve_vk(vk: int) -> MappedKey:
    """Map a Windows virtual key code directly to a MappedKey."""
    if vk in _VK_SPECIAL:
        key_id, label = _VK_SPECIAL[vk]
        nx, ny = _coords_for_key_id(key_id)
        return MappedKey(key_id=key_id, label=label, norm_x=nx, norm_y=ny)
    if vk in _VK_TO_CHAR:
        return _resolve_char_or_name(_VK_TO_CHAR[vk])
    if 0x70 <= vk <= 0x7B:
        f_num = vk - 0x6F
        nx = min(0.95, 0.08 + (f_num - 1) * 0.075)
        return MappedKey(key_id=f"f{f_num}", label=f"F{f_num}", norm_x=nx, norm_y=0.1)
    return MappedKey(key_id="space", label="KEY", norm_x=0.5, norm_y=0.5)


def resolve_key(key: Any) -> MappedKey:
    """Map a pynput Key / KeyCode (or string in tests) to a MappedKey."""
    if isinstance(key, str):
        return _resolve_char_or_name(key)

    # pynput Key enum has .name (e.g., "space", "shift_l", "enter")
    name = getattr(key, "name", None)
    if isinstance(name, str):
        key_id, label = _SPECIAL_NAME_TO_KEY_ID.get(
            name.lower(), (name.lower(), name.upper()[:5])
        )
        nx, ny = _coords_for_key_id(key_id)
        return MappedKey(key_id=key_id, label=label, norm_x=nx, norm_y=ny)

    # pynput KeyCode has .char and .vk
    char = getattr(key, "char", None)
    vk = getattr(key, "vk", None)
    if isinstance(char, str) and len(char) == 1 and char.isprintable():
        return _resolve_char_or_name(char)

    if isinstance(vk, int):
        return resolve_vk(vk)

    return MappedKey(key_id="space", label="KEY", norm_x=0.5, norm_y=0.5)


def _resolve_char_or_name(raw: str) -> MappedKey:
    low = raw.lower()
    if low in _SPECIAL_NAME_TO_KEY_ID:
        key_id, label = _SPECIAL_NAME_TO_KEY_ID[low]
        nx, ny = _coords_for_key_id(key_id)
        return MappedKey(key_id=key_id, label=label, norm_x=nx, norm_y=ny)

    if low == " ":
        nx, ny = _coords_for_key_id("space")
        return MappedKey(key_id="space", label="SPACE", norm_x=nx, norm_y=ny)

    if low in KEYCAP_BY_ID:
        nx, ny = _coords_for_key_id(low)
        return MappedKey(key_id=low, label=low.upper(), norm_x=nx, norm_y=ny)

    mapped = _CHAR_TO_KEY_ID.get(raw)
    if mapped is not None:
        nx, ny = _coords_for_key_id(mapped)
        return MappedKey(key_id=mapped, label=raw, norm_x=nx, norm_y=ny)

    # Fallback for accented/unicode letters (e.g. ñ, á, etc.)
    label = raw.upper()[:3] if raw.strip() else "KEY"
    return MappedKey(key_id="l" if low == "ñ" else "space", label=label, norm_x=0.55, norm_y=0.5)

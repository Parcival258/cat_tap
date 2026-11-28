"""Thread-safe global mouse and keyboard input listener.

On Windows, uses direct Win32 polling (GetCursorPos + GetAsyncKeyState) so
input never stops due to Windows LowLevelHooksTimeout detaching hooks when
switching across browsers, games, or installers. Also supports global shortcuts
(Ctrl+Alt+L for Lock/Click-through, Ctrl+Alt+P for Privacy Mode) and optional
mouse scroll wheel detection.
"""

from __future__ import annotations

import ctypes
import sys
import threading
import time
from collections import deque
from ctypes import wintypes
from typing import Callable

from key_mapping import POLLABLE_VKS, resolve_key, resolve_vk
from pet_state import PetState

BoundsProvider = Callable[[], tuple[int, int, int, int]]


class _Win32Poller:
    """Polls cursor position, mouse buttons, keyboard VKs, and hotkeys via user32."""

    _VK_LBUTTON = 0x01
    _VK_RBUTTON = 0x02
    _VK_MBUTTON = 0x04

    _VK_LCONTROL = 0xA2
    _VK_RCONTROL = 0xA3
    _VK_LMENU = 0xA4
    _VK_RMENU = 0xA5
    _VK_L = 0x4C
    _VK_P = 0x50

    _SM_XVIRTUALSCREEN = 76
    _SM_YVIRTUALSCREEN = 77
    _SM_CXVIRTUALSCREEN = 78
    _SM_CYVIRTUALSCREEN = 79

    def __init__(self, enqueue: Callable[[tuple], None]) -> None:
        self._enqueue = enqueue
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._user32 = ctypes.windll.user32

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run, name="Win32InputPoller", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=0.3)
            self._thread = None

    def _virtual_bounds(self) -> tuple[int, int, int, int]:
        left = self._user32.GetSystemMetrics(self._SM_XVIRTUALSCREEN)
        top = self._user32.GetSystemMetrics(self._SM_YVIRTUALSCREEN)
        width = max(1, self._user32.GetSystemMetrics(self._SM_CXVIRTUALSCREEN))
        height = max(1, self._user32.GetSystemMetrics(self._SM_CYVIRTUALSCREEN))
        return (left, top, width, height)

    def _run(self) -> None:
        pt = wintypes.POINT()
        last_cursor: tuple[int, int] | None = None
        btn_down = {"left": False, "right": False, "other": False}
        vk_down: dict[int, bool] = {vk: False for vk in POLLABLE_VKS}
        hotkey_lock_armed = True
        hotkey_priv_armed = True

        # Clear stale 0x0001 transition bits on startup
        for vk in (self._VK_LBUTTON, self._VK_RBUTTON, self._VK_MBUTTON, *POLLABLE_VKS):
            self._user32.GetAsyncKeyState(vk)

        while not self._stop_event.is_set():
            # 1. Cursor position (works everywhere, including over elevated installers)
            if self._user32.GetCursorPos(ctypes.byref(pt)):
                cur = (pt.x, pt.y)
                if cur != last_cursor:
                    last_cursor = cur
                    left, top, width, height = self._virtual_bounds()
                    nx = max(-1.0, min(1.0, ((pt.x - left) / width) * 2.0 - 1.0))
                    ny = max(-1.0, min(1.0, ((pt.y - top) / height) * 2.0 - 1.0))
                    self._enqueue(("move_raw", pt.x, pt.y, nx, ny))

            # 2. Mouse buttons
            for vk, name in (
                (self._VK_LBUTTON, "left"),
                (self._VK_RBUTTON, "right"),
                (self._VK_MBUTTON, "other"),
            ):
                raw = self._user32.GetAsyncKeyState(vk)
                is_down = bool(raw & 0x8000)
                was_tapped = bool(raw & 0x0001)
                prev = btn_down[name]
                if is_down != prev:
                    btn_down[name] = is_down
                    self._enqueue(("click", name, is_down))
                elif not is_down and was_tapped and not prev:
                    self._enqueue(("click", name, True))
                    self._enqueue(("click", name, False))

            # 3. Keyboard virtual keys
            for vk in POLLABLE_VKS:
                raw = self._user32.GetAsyncKeyState(vk)
                is_down = bool(raw & 0x8000)
                was_tapped = bool(raw & 0x0001)
                prev = vk_down[vk]
                if is_down != prev:
                    vk_down[vk] = is_down
                    mapped = resolve_vk(vk)
                    if is_down:
                        self._enqueue(
                            ("key_down", mapped.key_id, mapped.label, mapped.norm_x, mapped.norm_y)
                        )
                    else:
                        self._enqueue(("key_up", mapped.key_id))
                elif not is_down and was_tapped and not prev:
                    mapped = resolve_vk(vk)
                    self._enqueue(
                        ("key_down", mapped.key_id, mapped.label, mapped.norm_x, mapped.norm_y)
                    )
                    self._enqueue(("key_up", mapped.key_id))

            # 4. Global hotkeys: Ctrl+Alt+L (lock) and Ctrl+Alt+P (privacy)
            ctrl_held = vk_down.get(self._VK_LCONTROL, False) or vk_down.get(self._VK_RCONTROL, False)
            alt_held = vk_down.get(self._VK_LMENU, False) or vk_down.get(self._VK_RMENU, False)
            l_held = vk_down.get(self._VK_L, False)
            p_held = vk_down.get(self._VK_P, False)

            if ctrl_held and alt_held and l_held:
                if hotkey_lock_armed:
                    hotkey_lock_armed = False
                    self._enqueue(("hotkey", "toggle_lock"))
            else:
                hotkey_lock_armed = True

            if ctrl_held and alt_held and p_held:
                if hotkey_priv_armed:
                    hotkey_priv_armed = False
                    self._enqueue(("hotkey", "toggle_privacy"))
            else:
                hotkey_priv_armed = True

            time.sleep(0.004)  # ~250 Hz lightweight poll for rapid keystrokes


class GlobalInputBridge:
    """Captures global OS mouse, scroll, keyboard, and hotkey events reliably."""

    def __init__(self, bounds_provider: BoundsProvider) -> None:
        self._bounds_provider = bounds_provider
        self._queue: deque[tuple] = deque(maxlen=512)
        self._lock = threading.Lock()
        self._win32_poller: _Win32Poller | None = None
        self._scroll_listener = None
        self._mouse_listener = None
        self._key_listener = None
        self._running = False
        self.cursor_screen_pos: tuple[int, int] | None = None

    def start(self) -> None:
        """Start background input capture."""
        if self._running:
            return
        self._running = True
        if sys.platform == "win32":
            self._win32_poller = _Win32Poller(self._enqueue)
            self._win32_poller.start()
            # Optional lightweight scroll-only listener (never impacts move/click/key)
            try:
                from pynput import mouse

                self._scroll_listener = mouse.Listener(
                    on_scroll=lambda x, y, dx, dy: self._enqueue(("scroll", dy))
                )
                self._scroll_listener.daemon = True
                self._scroll_listener.start()
            except Exception:
                self._scroll_listener = None
            return

        from pynput import keyboard, mouse

        self._mouse_listener = mouse.Listener(
            on_move=self._on_move,
            on_click=self._on_click,
            on_scroll=self._on_scroll,
        )
        self._key_listener = keyboard.Listener(
            on_press=self._on_key_press,
            on_release=self._on_key_release,
        )
        self._mouse_listener.daemon = True
        self._key_listener.daemon = True
        self._mouse_listener.start()
        self._key_listener.start()

    def stop(self) -> None:
        """Stop global listeners cleanly."""
        self._running = False
        if self._win32_poller is not None:
            self._win32_poller.stop()
            self._win32_poller = None
        for attr in ("_scroll_listener", "_mouse_listener", "_key_listener"):
            listener = getattr(self, attr)
            if listener is not None:
                try:
                    listener.stop()
                except Exception:
                    pass
                setattr(self, attr, None)

    def drain_into(
        self,
        state: PetState,
        on_new_key: Callable[[str], None] | None = None,
        on_new_click: Callable[[], None] | None = None,
        on_hotkey: Callable[[str], None] | None = None,
    ) -> None:
        """Apply all pending input events onto PetState (call from UI thread)."""
        with self._lock:
            if not self._queue:
                return
            events = list(self._queue)
            self._queue.clear()

        for ev in events:
            kind = ev[0]
            if kind == "move_raw":
                self.cursor_screen_pos = (ev[1], ev[2])
                state.on_mouse_move(ev[3], ev[4])
            elif kind == "move":
                state.on_mouse_move(ev[1], ev[2])
            elif kind == "click":
                if state.on_mouse_button(ev[1], ev[2]) and on_new_click is not None:
                    on_new_click()
            elif kind == "scroll":
                state.on_mouse_scroll(ev[1] if len(ev) > 1 else 1.0)
            elif kind == "key_down":
                if state.on_key_press(ev[1], ev[2], ev[3], ev[4]) and on_new_key is not None:
                    on_new_key(ev[1])
            elif kind == "key_up":
                state.on_key_release(ev[1])
            elif kind == "hotkey" and on_hotkey is not None:
                on_hotkey(ev[1])

    def _enqueue(self, item: tuple) -> None:
        with self._lock:
            self._queue.append(item)

    def _normalize_cursor(self, x: float, y: float) -> tuple[float, float]:
        left, top, width, height = self._bounds_provider()
        width = max(1, width)
        height = max(1, height)
        nx = ((x - left) / width) * 2.0 - 1.0
        ny = ((y - top) / height) * 2.0 - 1.0
        return (max(-1.0, min(1.0, nx)), max(-1.0, min(1.0, ny)))

    def _on_move(self, x: float, y: float) -> None:
        nx, ny = self._normalize_cursor(x, y)
        self._enqueue(("move_raw", int(x), int(y), nx, ny))

    def _on_click(self, x: float, y: float, button: object, pressed: bool) -> None:
        nx, ny = self._normalize_cursor(x, y)
        self._enqueue(("move", nx, ny))
        name = getattr(button, "name", "other")
        btn_name = name if name in ("left", "right") else "other"
        self._enqueue(("click", btn_name, pressed))

    def _on_scroll(self, x: float, y: float, dx: float, dy: float) -> None:
        nx, ny = self._normalize_cursor(x, y)
        self._enqueue(("move", nx, ny))
        self._enqueue(("scroll", dy))

    def _on_key_press(self, key: object) -> None:
        mapped = resolve_key(key)
        self._enqueue(("key_down", mapped.key_id, mapped.label, mapped.norm_x, mapped.norm_y))

    def _on_key_release(self, key: object) -> None:
        mapped = resolve_key(key)
        self._enqueue(("key_up", mapped.key_id))

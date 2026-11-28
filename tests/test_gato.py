"""Tests for key mapping, LittleOne behaviors, config persistence, sound fx, and rendering."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from PySide6.QtGui import QGuiApplication, QImage, QPainter

from cat_renderer import BASE_HEIGHT, BASE_WIDTH, render_cat_scene
from config import (
    VALID_ACCESSORIES,
    VALID_COATS,
    VALID_SOUND_PROFILES,
    VALID_THEMES,
    OverlayConfig,
    load_config,
    save_config,
)
from input_listener import GlobalInputBridge
from key_mapping import POLLABLE_VKS, resolve_key, resolve_vk
from pet_state import PetState
from sound_fx import (
    SoundPlayer,
    synthesize_iphone_click,
    synthesize_iphone_delete,
    synthesize_iphone_modifier,
    synthesize_iphone_mouse_tap,
    synthesize_key_thock,
    synthesize_mouse_click,
)


@dataclass
class _FakeEnumKey:
    name: str


@dataclass
class _FakeKeyCode:
    char: str | None = None
    vk: int | None = None


def test_resolve_letter_and_special_keys() -> None:
    s_key = resolve_key(_FakeKeyCode(char="s"))
    assert s_key.key_id == "s"
    assert s_key.label == "S"
    assert 0.0 <= s_key.norm_x <= 1.0
    assert 0.0 <= s_key.norm_y <= 1.0

    space_key = resolve_key(_FakeEnumKey(name="space"))
    assert space_key.key_id == "space"
    assert space_key.label == "SPACE"

    enter_key = resolve_key(_FakeEnumKey(name="enter"))
    assert enter_key.key_id == "enter"
    assert enter_key.norm_x > s_key.norm_x


def test_resolve_ctrl_combo_via_vk() -> None:
    ctrl_s = resolve_key(_FakeKeyCode(char="\x13", vk=0x53))
    assert ctrl_s.key_id == "s"
    assert ctrl_s.label == "S"


def test_two_paw_typing_and_mouse_hold() -> None:
    state = PetState()
    # When mouse was recently moved, left paw stays on mouse even on left-side keys
    state.on_mouse_move(0.2, 0.1)
    assert state.mouse_hold_timer > 0.0
    state.on_key_press("s", "S", 0.22, 0.5)
    assert state.left_paw_tap_timer == 0.0
    assert state.paw_tap_timer > 0.0

    # Once mouse_hold_timer expires, left-side keys animate the left paw on the keyboard
    state.mouse_hold_timer = 0.0
    state.on_key_press("a", "A", 0.15, 0.5)
    assert state.left_paw_tap_timer > 0.0
    assert state.typing_poise_timer > 0.0
    for _ in range(25):
        state.step(0.01)
    assert state.left_paw_blend > 0.5
    assert state.key_levels.get("a", 0.0) > 0.2
    assert state.paws_raised_blend > 0.5


def test_sleep_daydream_wake_and_patting() -> None:
    state = PetState()
    for _ in range(300):
        state.step(0.04)  # 12s -> daydream
    assert state.mood == "daydream"

    for _ in range(380):
        state.step(0.04)  # +15.2s -> sleep (total 27.2s)
    assert state.mood == "sleep"
    assert state.sleep_blend > 0.8

    # Pressing a key wakes it up with a head-shake
    state.on_key_press("w", "W", 0.2, 0.3)
    assert state.mood == "active"
    assert state.wake_shake_timer > 0.0

    state.set_patting(True, lean_x=0.5)
    for _ in range(15):
        state.step(0.02)
    assert state.pat_amount > 0.7


def test_privacy_mode_hides_exact_key_label() -> None:
    state = PetState(privacy_mode=True)
    state.on_key_press("p", "P", 0.75, 0.3)
    assert state.badge_label == ""
    assert state.badge_ttl == 0.0
    assert "p" not in state.pressed_keys


def test_config_roundtrip_and_validation(tmp_path: Path) -> None:
    cfg_path = tmp_path / "config.json"
    cfg = OverlayConfig(
        x=120,
        y=340,
        scale=1.3,
        opacity=0.85,
        click_through=True,
        mirrored=True,
        keyboard_theme="cyber",
        accessory="headphones",
        cat_coat="siamese",
        sound_enabled=False,
        sound_profile="mechanical",
        mouse_sensitivity=1.6,
        privacy_mode=True,
        green_screen=True,
    )
    save_config(cfg, cfg_path)

    loaded = load_config(cfg_path)
    assert loaded.cat_coat == "siamese"
    assert loaded.opacity == 0.85
    assert loaded.sound_profile == "mechanical"
    assert loaded.privacy_mode is True
    assert loaded.green_screen is True

    cfg_path.write_text('{"cat_coat": "orange", "opacity": 0.01}', encoding="utf-8")
    migrated = load_config(cfg_path)
    assert migrated.cat_coat == "orange_tabby"
    assert migrated.opacity == 0.3
    assert migrated.sound_profile == "iphone"

    cfg_path.write_text(
        '{"cat_coat": "dragon", "opacity": 0.01, "sound_profile": "typewriter"}',
        encoding="utf-8",
    )
    sanitized = load_config(cfg_path)
    assert sanitized.cat_coat == "black"
    assert sanitized.opacity == 0.3
    assert sanitized.sound_profile == "iphone"

    cfg_path.write_text("{broken json", encoding="utf-8")
    assert load_config(cfg_path) == OverlayConfig()


def test_sound_fx_generates_and_caches_wavs(tmp_path: Path) -> None:
    for wav_bytes in (
        synthesize_key_thock(),
        synthesize_mouse_click(),
        synthesize_iphone_click(),
        synthesize_iphone_delete(),
        synthesize_iphone_modifier(),
        synthesize_iphone_mouse_tap(),
    ):
        assert wav_bytes[:4] == b"RIFF"

    assert "iphone" in VALID_SOUND_PROFILES
    assert "mechanical" in VALID_SOUND_PROFILES

    player = SoundPlayer(enabled=True, profile="iphone", cache_dir=tmp_path)
    for filename in (
        "key_soft.wav",
        "key_deep.wav",
        "mouse_click.wav",
        "iphone_click.wav",
        "iphone_delete.wav",
        "iphone_modifier.wav",
        "iphone_tap.wav",
    ):
        assert (tmp_path / filename).exists()

    played: list[str] = []
    player._play_file = lambda wav_path, min_interval: played.append(Path(wav_path).name)  # type: ignore[method-assign]

    player.play_key("s")
    player.play_key("backspace")
    player.play_key("space")
    player.play_key("enter")
    player.play_click()
    assert played == [
        "iphone_click.wav",
        "iphone_delete.wav",
        "iphone_modifier.wav",
        "iphone_modifier.wav",
        "iphone_tap.wav",
    ]

    played.clear()
    player.profile = "mechanical"
    player.play_key("s")
    player.play_key("space")
    player.play_click()
    assert played == ["key_soft.wav", "key_deep.wav", "mouse_click.wav"]
    player.close()


def test_sound_fx_rapid_multi_key_burst_polyphony(tmp_path: Path) -> None:
    player = SoundPlayer(enabled=True, profile="iphone", cache_dir=tmp_path)
    # 1. Verify real waveOut / fallback engine handles a tight multi-key burst
    burst_keys = ("a", "s", "d", "f", "space", "j", "k", "l", "enter", "backspace")
    for key_id in burst_keys:
        player.play_key(key_id)

    # 2. Verify GlobalInputBridge -> PetState -> SoundPlayer drops zero distinct rapid keys
    bridge = GlobalInputBridge(lambda: (0, 0, 1920, 1080))
    state = PetState()
    played: list[str] = []
    player._play_file = lambda wav_path, min_interval: played.append(Path(wav_path).name)  # type: ignore[method-assign]

    for k in ("q", "w", "e", "r", "space", "backspace"):
        bridge._enqueue(("key_down", k, k.upper(), 0.3, 0.3))
        bridge._enqueue(("key_up", k))
    bridge.drain_into(state, on_new_key=player.play_key)

    assert played == [
        "iphone_click.wav",
        "iphone_click.wav",
        "iphone_click.wav",
        "iphone_click.wav",
        "iphone_modifier.wav",
        "iphone_delete.wav",
    ]
    player.close()


def test_resolve_vk_and_pollable_vks() -> None:
    for excluded in (0x01, 0x02, 0x04, 0x10, 0x11, 0x12):
        assert excluded not in POLLABLE_VKS

    assert resolve_vk(0x53).label == "S"
    assert resolve_vk(0x20).key_id == "space"
    assert resolve_vk(0x0D).key_id == "enter"
    assert resolve_vk(0xA0).key_id == "shift"


def test_win32_poller_starts_and_stops_cleanly() -> None:
    bridge = GlobalInputBridge(lambda: (0, 0, 1920, 1080))
    bridge.start()
    state = PetState()
    bridge.drain_into(state)
    bridge.stop()


def test_offscreen_render_all_coats_moods_and_themes() -> None:
    app = QGuiApplication.instance() or QGuiApplication([])
    assert app is not None

    state = PetState()
    state.on_mouse_move(-0.6, 0.4)
    state.on_mouse_scroll(1.0)
    state.on_key_press("s", "S", 0.22, 0.5)
    state.cursor_proximity = 0.9
    state.step(0.016)

    for idx, coat in enumerate(VALID_COATS):
        theme = VALID_THEMES[idx % len(VALID_THEMES)]
        acc = VALID_ACCESSORIES[idx % len(VALID_ACCESSORIES)]
        img = QImage(BASE_WIDTH, BASE_HEIGHT, QImage.Format.Format_ARGB32_Premultiplied)
        img.fill(0)
        painter = QPainter(img)
        render_cat_scene(
            painter,
            state,
            scale=1.0,
            show_key_badge=True,
            keyboard_theme=theme,
            accessory=acc,
            cat_coat=coat,
            green_screen=(idx == 0),
        )
        painter.end()

        non_empty = sum(
            1
            for y in range(0, BASE_HEIGHT, 8)
            for x in range(0, BASE_WIDTH, 8)
            if img.pixelColor(x, y).alpha() > 0
        )
        assert non_empty > 100

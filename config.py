"""Persistent user preferences for the Gato Teclado desktop overlay."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

CONFIG_PATH = Path(__file__).resolve().parent / "config.json"

VALID_THEMES = ("classic", "dark_gamer", "pastel", "cyber")
VALID_ACCESSORIES = ("none", "headphones", "cap", "bowtie", "glasses")
VALID_SOUND_PROFILES = ("iphone", "mechanical")
VALID_COATS = (
    "tuxedo",
    "orange_tabby",
    "brown_tabby",
    "calico",
    "siamese",
    "black",
    "white",
    "blue_gray",
    "gray_white",
    "orange_white",
    "tortoiseshell",
    "cream",
    "silver",
)

# Backwards-compatible alias mapping for older saved configs
_LEGACY_COAT_MAP = {
    "orange": "orange_tabby",
    "gray": "blue_gray",
}


@dataclass
class OverlayConfig:
    """User-configurable settings saved locally."""

    x: int | None = None
    y: int | None = None
    scale: float = 1.0
    opacity: float = 1.0
    always_on_top: bool = True
    click_through: bool = False
    show_key_badge: bool = True
    mirrored: bool = False
    keyboard_theme: str = "classic"
    accessory: str = "none"
    cat_coat: str = "black"
    sound_enabled: bool = True
    sound_profile: str = "iphone"
    mouse_sensitivity: float = 1.0
    privacy_mode: bool = False
    green_screen: bool = False

    def clamped_scale(self) -> float:
        return max(0.5, min(2.0, float(self.scale)))

    def clamped_opacity(self) -> float:
        return max(0.3, min(1.0, float(self.opacity)))

    def clamped_sensitivity(self) -> float:
        return max(0.4, min(3.0, float(self.mouse_sensitivity)))


def load_config(path: Path = CONFIG_PATH) -> OverlayConfig:
    """Load config from disk, returning defaults on missing or invalid JSON."""
    if not path.exists():
        return OverlayConfig()
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return OverlayConfig()
        defaults = asdict(OverlayConfig())
        filtered = {k: raw[k] for k in defaults if k in raw}
        cfg = OverlayConfig(**filtered)
        cfg.scale = cfg.clamped_scale()
        cfg.opacity = cfg.clamped_opacity()
        cfg.mouse_sensitivity = cfg.clamped_sensitivity()
        if cfg.keyboard_theme not in VALID_THEMES:
            cfg.keyboard_theme = "classic"
        if cfg.accessory not in VALID_ACCESSORIES:
            cfg.accessory = "none"
        cfg.cat_coat = _LEGACY_COAT_MAP.get(cfg.cat_coat, cfg.cat_coat)
        if cfg.cat_coat not in VALID_COATS:
            cfg.cat_coat = "black"
        if cfg.sound_profile not in VALID_SOUND_PROFILES:
            cfg.sound_profile = "iphone"
        return cfg
    except (OSError, ValueError, TypeError):
        return OverlayConfig()


def save_config(cfg: OverlayConfig, path: Path = CONFIG_PATH) -> None:
    """Persist config safely to disk."""
    try:
        path.write_text(
            json.dumps(asdict(cfg), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
    except OSError:
        pass

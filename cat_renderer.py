"""Exact LittleOne-matched vector renderer with all 13 coats, poses, and themes."""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)

from key_mapping import KEYBOARD_ROWS, KEYBOARD_TOTAL_ROWS, KEYBOARD_TOTAL_UNITS
from pet_state import PetState

BASE_WIDTH = 360
BASE_HEIGHT = 270

# Keyboard surface geometry in logical coordinates (trapezoid perspective)
KB_LEFT = 100.0
KB_TOP = 192.0
KB_WIDTH = 212.0
KB_HEIGHT = 44.0
KB_TOP_INSET = 13.0

MOUSE_BASE_X = 72.0
MOUSE_BASE_Y = 218.0
MOUSE_RANGE_X = 9.0
MOUSE_RANGE_Y = 7.0

PUPIL_DARK = QColor(16, 16, 20)


@dataclass(frozen=True)
class CatCoat:
    """Color & marking definition for each of the 13 LittleOne coats."""

    fur_light: QColor
    fur_mid: QColor
    fur_shadow: QColor
    ear_inner: QColor | None  # None hides inner ear triangle (matches black cat photo)
    eye_outer: QColor
    eye_inner: QColor
    whisker: QColor
    paw_color: QColor
    tail_color: QColor
    leg_line: QColor
    pattern: str = "solid"  # solid, bicolour, calico, tabby, siamese, tortie
    patch_a: QColor = field(default_factory=lambda: QColor(0, 0, 0))
    patch_b: QColor = field(default_factory=lambda: QColor(0, 0, 0))


CAT_COATS: dict[str, CatCoat] = {
    "black": CatCoat(
        fur_light=QColor(22, 22, 24),
        fur_mid=QColor(18, 18, 20),
        fur_shadow=QColor(14, 14, 16),
        ear_inner=None,
        eye_outer=QColor(214, 180, 74),
        eye_inner=QColor(224, 192, 88),
        whisker=QColor(220, 222, 226, 205),
        paw_color=QColor(248, 248, 248),  # iconic white sock paws from user's image!
        tail_color=QColor(18, 18, 20),
        leg_line=QColor(122, 124, 128, 210),
    ),
    "tuxedo": CatCoat(
        fur_light=QColor(28, 29, 34),
        fur_mid=QColor(22, 23, 27),
        fur_shadow=QColor(16, 17, 20),
        ear_inner=QColor(238, 176, 186),
        eye_outer=QColor(214, 176, 68),
        eye_inner=QColor(236, 202, 92),
        whisker=QColor(246, 246, 248, 215),
        paw_color=QColor(248, 248, 250),
        tail_color=QColor(22, 23, 27),
        leg_line=QColor(118, 120, 126, 180),
        pattern="bicolour",
        patch_a=QColor(248, 248, 250),
    ),
    "orange_tabby": CatCoat(
        fur_light=QColor(244, 166, 86),
        fur_mid=QColor(230, 142, 60),
        fur_shadow=QColor(202, 114, 42),
        ear_inner=QColor(248, 188, 178),
        eye_outer=QColor(208, 172, 62),
        eye_inner=QColor(232, 198, 86),
        whisker=QColor(255, 250, 244, 210),
        paw_color=QColor(250, 236, 216),
        tail_color=QColor(224, 134, 54),
        leg_line=QColor(178, 96, 32, 175),
        pattern="tabby",
        patch_a=QColor(186, 92, 28),
        patch_b=QColor(252, 236, 216),
    ),
    "brown_tabby": CatCoat(
        fur_light=QColor(152, 120, 90),
        fur_mid=QColor(124, 94, 68),
        fur_shadow=QColor(92, 68, 48),
        ear_inner=QColor(226, 170, 166),
        eye_outer=QColor(204, 174, 64),
        eye_inner=QColor(228, 200, 88),
        whisker=QColor(248, 242, 234, 210),
        paw_color=QColor(236, 222, 204),
        tail_color=QColor(112, 84, 60),
        leg_line=QColor(74, 52, 36, 180),
        pattern="tabby",
        patch_a=QColor(68, 48, 32),
        patch_b=QColor(238, 224, 206),
    ),
    "calico": CatCoat(
        fur_light=QColor(252, 250, 246),
        fur_mid=QColor(244, 240, 234),
        fur_shadow=QColor(224, 218, 210),
        ear_inner=QColor(244, 176, 184),
        eye_outer=QColor(206, 166, 54),
        eye_inner=QColor(232, 194, 78),
        whisker=QColor(146, 136, 126, 180),
        paw_color=QColor(252, 250, 246),
        tail_color=QColor(28, 28, 32),
        leg_line=QColor(188, 182, 174, 180),
        pattern="calico",
        patch_a=QColor(226, 146, 74),
        patch_b=QColor(28, 28, 32),
    ),
    "siamese": CatCoat(
        fur_light=QColor(246, 236, 220),
        fur_mid=QColor(232, 216, 194),
        fur_shadow=QColor(206, 186, 160),
        ear_inner=QColor(124, 92, 76),
        eye_outer=QColor(82, 174, 248),
        eye_inner=QColor(148, 212, 255),
        whisker=QColor(110, 92, 80, 175),
        paw_color=QColor(84, 60, 48),
        tail_color=QColor(80, 56, 44),
        leg_line=QColor(156, 134, 110, 170),
        pattern="siamese",
        patch_a=QColor(78, 54, 44),
    ),
    "white": CatCoat(
        fur_light=QColor(254, 254, 255),
        fur_mid=QColor(244, 245, 248),
        fur_shadow=QColor(220, 224, 232),
        ear_inner=QColor(246, 184, 198),
        eye_outer=QColor(98, 188, 252),
        eye_inner=QColor(162, 222, 255),
        whisker=QColor(156, 162, 174, 170),
        paw_color=QColor(250, 250, 252),
        tail_color=QColor(242, 244, 248),
        leg_line=QColor(186, 190, 200, 185),
    ),
    "blue_gray": CatCoat(
        fur_light=QColor(134, 144, 162),
        fur_mid=QColor(112, 122, 140),
        fur_shadow=QColor(86, 94, 110),
        ear_inner=QColor(188, 156, 168),
        eye_outer=QColor(214, 176, 58),
        eye_inner=QColor(238, 204, 88),
        whisker=QColor(240, 244, 250, 200),
        paw_color=QColor(112, 122, 140),
        tail_color=QColor(106, 116, 132),
        leg_line=QColor(72, 80, 94, 180),
    ),
    "gray_white": CatCoat(
        fur_light=QColor(144, 150, 162),
        fur_mid=QColor(122, 128, 140),
        fur_shadow=QColor(96, 102, 114),
        ear_inner=QColor(238, 180, 190),
        eye_outer=QColor(198, 184, 72),
        eye_inner=QColor(224, 210, 98),
        whisker=QColor(150, 154, 164, 180),
        paw_color=QColor(248, 248, 250),
        tail_color=QColor(118, 124, 136),
        leg_line=QColor(164, 168, 176, 180),
        pattern="bicolour",
        patch_a=QColor(248, 248, 250),
    ),
    "orange_white": CatCoat(
        fur_light=QColor(244, 168, 90),
        fur_mid=QColor(230, 144, 64),
        fur_shadow=QColor(198, 114, 44),
        ear_inner=QColor(248, 190, 184),
        eye_outer=QColor(206, 174, 62),
        eye_inner=QColor(230, 198, 86),
        whisker=QColor(164, 148, 134, 175),
        paw_color=QColor(250, 248, 244),
        tail_color=QColor(226, 138, 58),
        leg_line=QColor(190, 124, 64, 175),
        pattern="bicolour",
        patch_a=QColor(250, 248, 244),
    ),
    "tortoiseshell": CatCoat(
        fur_light=QColor(56, 44, 40),
        fur_mid=QColor(38, 30, 28),
        fur_shadow=QColor(24, 20, 19),
        ear_inner=QColor(116, 86, 80),
        eye_outer=QColor(218, 168, 52),
        eye_inner=QColor(244, 202, 84),
        whisker=QColor(244, 236, 224, 200),
        paw_color=QColor(48, 38, 34),
        tail_color=QColor(38, 30, 28),
        leg_line=QColor(116, 94, 82, 180),
        pattern="tortie",
        patch_a=QColor(214, 124, 48),
        patch_b=QColor(238, 174, 84),
    ),
    "cream": CatCoat(
        fur_light=QColor(252, 236, 206),
        fur_mid=QColor(242, 218, 178),
        fur_shadow=QColor(216, 188, 146),
        ear_inner=QColor(244, 188, 178),
        eye_outer=QColor(186, 178, 72),
        eye_inner=QColor(214, 206, 102),
        whisker=QColor(166, 148, 126, 175),
        paw_color=QColor(250, 238, 214),
        tail_color=QColor(234, 208, 164),
        leg_line=QColor(186, 160, 122, 175),
    ),
    "silver": CatCoat(
        fur_light=QColor(218, 224, 232),
        fur_mid=QColor(186, 194, 206),
        fur_shadow=QColor(152, 160, 174),
        ear_inner=QColor(226, 178, 190),
        eye_outer=QColor(136, 196, 152),
        eye_inner=QColor(172, 224, 184),
        whisker=QColor(118, 124, 136, 180),
        paw_color=QColor(232, 236, 242),
        tail_color=QColor(174, 182, 194),
        leg_line=QColor(124, 132, 144, 185),
        pattern="tabby",
        patch_a=QColor(112, 120, 134),
        patch_b=QColor(238, 242, 246),
    ),
}


@dataclass(frozen=True)
class KeyboardTheme:
    """Color palette for keyboard, mouse accents, and highlights."""

    case_top: QColor
    case_front: QColor
    key_main: QColor
    key_mod: QColor
    key_accent: QColor
    press_glow: QColor
    mouse_fill: QColor


KEYBOARD_THEMES: dict[str, KeyboardTheme] = {
    "classic": KeyboardTheme(
        case_top=QColor(34, 34, 38),
        case_front=QColor(24, 24, 28),
        key_main=QColor(252, 252, 250),
        key_mod=QColor(218, 214, 204),
        key_accent=QColor(228, 168, 98),
        press_glow=QColor(228, 168, 98, 125),
        mouse_fill=QColor(252, 252, 250),
    ),
    "dark_gamer": KeyboardTheme(
        case_top=QColor(22, 22, 26),
        case_front=QColor(12, 12, 15),
        key_main=QColor(54, 56, 64),
        key_mod=QColor(38, 40, 46),
        key_accent=QColor(228, 56, 68),
        press_glow=QColor(240, 68, 78, 135),
        mouse_fill=QColor(46, 48, 56),
    ),
    "pastel": KeyboardTheme(
        case_top=QColor(242, 226, 232),
        case_front=QColor(214, 190, 200),
        key_main=QColor(255, 250, 252),
        key_mod=QColor(238, 218, 226),
        key_accent=QColor(142, 224, 198),
        press_glow=QColor(255, 152, 188, 120),
        mouse_fill=QColor(255, 246, 250),
    ),
    "cyber": KeyboardTheme(
        case_top=QColor(38, 24, 62),
        case_front=QColor(22, 13, 38),
        key_main=QColor(72, 48, 112),
        key_mod=QColor(52, 34, 86),
        key_accent=QColor(44, 224, 228),
        press_glow=QColor(44, 224, 228, 130),
        mouse_fill=QColor(68, 46, 106),
    ),
}


def render_cat_scene(
    painter: QPainter,
    state: PetState,
    scale: float = 1.0,
    show_key_badge: bool = True,
    mirrored: bool = False,
    keyboard_theme: str = "classic",
    accessory: str = "none",
    cat_coat: str = "black",
    green_screen: bool = False,
) -> None:
    """Draw the LittleOne-matched continuous cat, mouse, keyboard, and mood scene."""
    theme = KEYBOARD_THEMES.get(keyboard_theme, KEYBOARD_THEMES["classic"])
    coat = CAT_COATS.get(cat_coat, CAT_COATS["black"])

    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

    if green_screen:
        painter.fillRect(0, 0, round(BASE_WIDTH * scale), round(BASE_HEIGHT * scale), QColor(0, 255, 0))

    painter.scale(scale, scale)

    if mirrored:
        painter.translate(BASE_WIDTH, 0)
        painter.scale(-1.0, 1.0)

    breath = math.sin(state.elapsed * (1.4 if state.sleep_blend > 0.5 else 2.2)) * (0.9 + 0.4 * state.sleep_blend)
    type_bounce = max(state.paw_press, state.left_paw_press) * 1.1

    mx = MOUSE_BASE_X + state.mouse_x * MOUSE_RANGE_X
    my = MOUSE_BASE_Y + state.mouse_y * MOUSE_RANGE_Y

    # 1. Soft ground shadow
    _draw_ground_shadow(painter, mx, my)

    # 2. Smooth S-curve tail emerging from lower-right hip
    _draw_tail(painter, state, breath, coat)

    # 3. Continuous bottle-silhouette body + head (no neck pinch!) + hind paws
    _draw_continuous_body_and_head(
        painter, state, breath, type_bounce, mirrored, accessory, theme, coat
    )

    # 4. Outlined white mouse on the left
    _draw_mouse(painter, mx, my, state, theme)

    # 5. Trapezoid mechanical keyboard with gray/white/orange keys
    _draw_keyboard(painter, state, theme)

    # 6. Front legs & paws (resting vertically behind keyboard, holding mouse, or typing!)
    _draw_front_legs_and_paws(painter, mx, my, state, breath, coat)

    # 7. Bowtie accessory (if selected)
    if accessory == "bowtie":
        _draw_bowtie(painter, breath, type_bounce)

    # 8. Floating Zzz or patting hearts
    if state.sleep_blend > 0.2:
        _draw_sleep_zzz(painter, state, mirrored)
    if state.pat_amount > 0.12:
        _draw_pat_hearts(painter, state)

    # 9. Floating keycap badge (e.g. "S")
    if show_key_badge and state.badge_ttl > 0.0 and state.badge_label:
        _draw_key_badge(painter, state, mirrored)

    painter.restore()


def _draw_ground_shadow(painter: QPainter, mx: float, my: float) -> None:
    painter.save()
    painter.setPen(Qt.PenStyle.NoPen)

    kb_shadow = QRadialGradient(204, 244, 122)
    kb_shadow.setColorAt(0.0, QColor(0, 0, 0, 48))
    kb_shadow.setColorAt(0.75, QColor(0, 0, 0, 14))
    kb_shadow.setColorAt(1.0, QColor(0, 0, 0, 0))
    painter.setBrush(kb_shadow)
    painter.drawEllipse(QRectF(78, 228, 250, 28))

    m_shadow = QRadialGradient(mx, my + 12, 24)
    m_shadow.setColorAt(0.0, QColor(0, 0, 0, 48))
    m_shadow.setColorAt(1.0, QColor(0, 0, 0, 0))
    painter.setBrush(m_shadow)
    painter.drawEllipse(QRectF(mx - 20, my + 4, 40, 16))
    painter.restore()


def _draw_tail(painter: QPainter, state: PetState, breath: float, coat: CatCoat) -> None:
    sway = math.sin(state.tail_phase) * 7.0 * (1.0 - 0.7 * state.sleep_blend)
    sway_tip = math.cos(state.tail_phase * 0.9) * 5.5 * (1.0 - 0.7 * state.sleep_blend)
    sleep_drop = state.sleep_blend * 26.0

    # Matches the smooth S-curve tail emerging from lower right in the photo
    path = QPainterPath()
    path.moveTo(220, 186 + breath * 0.4)
    path.cubicTo(
        248,
        192 + sway * 0.3 + sleep_drop * 0.4,
        262,
        156 + sway * 0.6 + sleep_drop * 0.8,
        282,
        154 + sway_tip + sleep_drop,
    )

    painter.save()
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(QPen(coat.tail_color, 11.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    painter.drawPath(path)
    painter.restore()


def _draw_continuous_body_and_head(
    painter: QPainter,
    state: PetState,
    breath: float,
    type_bounce: float,
    mirrored: bool,
    accessory: str,
    theme: KeyboardTheme,
    coat: CatCoat,
) -> None:
    """Draw the seamless LittleOne bell/bottle silhouette (head flowing into torso)."""
    painter.save()

    sleep_nod = state.sleep_blend * 4.0
    daydream_lift = state.daydream_blend * -2.0
    wake_shake = (
        math.sin(state.wake_shake_timer * 44.0) * 6.5 * (state.wake_shake_timer / 0.40)
        if state.wake_shake_timer > 0.0
        else 0.0
    )
    pat_tilt = state.pat_amount * state.pat_lean_x * 5.0
    head_dx = state.head_sway_x * 2.5 + state.pat_amount * state.pat_lean_x * 2.0
    head_dy = breath * 0.6 + type_bounce * 0.45 + state.head_sway_y * 1.1 + sleep_nod + daydream_lift + state.pat_amount * 1.8

    # Headphones band behind ears
    if accessory == "headphones":
        band = QPainterPath()
        band.moveTo(156 + head_dx - 35, 76 + head_dy)
        band.cubicTo(156 + head_dx - 38, 30 + head_dy, 156 + head_dx + 38, 30 + head_dy, 156 + head_dx + 35, 76 + head_dy)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor(38, 40, 48), 7.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawPath(band)
        painter.setPen(QPen(theme.key_accent, 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawPath(band)

    # Ears (blended directly into top of head)
    cx = 168.0 + head_dx - state.left_mouse_blend * 16.0 + state.head_turn * 3.5
    top_y = 54.0 + head_dy + state.left_mouse_blend * 3.5
    flick_l = math.sin(state.ear_flick_l * math.pi * 2.0) * 6.5 if state.ear_flick_l > 0.01 else 0.0
    flick_r = math.sin(state.ear_flick_r * math.pi * 2.0) * 6.5 if state.ear_flick_r > 0.01 else 0.0
    twitch_l = state.ear_twitch * 4.0 + flick_l
    twitch_r = state.ear_twitch * 4.0 + flick_r

    l_ear = QPainterPath()
    l_ear.moveTo(cx - 30, top_y + 18)
    l_ear.quadTo(cx - 32 - twitch_l * 0.3, top_y - 12 + twitch_l * 0.45, cx - 22 + flick_l * 0.35, top_y - 14 + abs(flick_l) * 0.5)
    l_ear.quadTo(cx - 11, top_y - 2, cx - 8, top_y + 7)
    l_ear.closeSubpath()

    r_ear = QPainterPath()
    r_ear.moveTo(cx + 30, top_y + 18)
    r_ear.quadTo(cx + 32 + twitch_r * 0.3, top_y - 12 + twitch_r * 0.45, cx + 22 - flick_r * 0.35, top_y - 14 + abs(flick_r) * 0.5)
    r_ear.quadTo(cx + 11, top_y - 2, cx + 8, top_y + 7)
    r_ear.closeSubpath()

    def _ear_color(is_left: bool) -> QColor:
        if coat.pattern == "calico":
            return coat.patch_a if is_left else coat.patch_b
        if coat.pattern == "siamese":
            return coat.patch_a
        return coat.fur_mid

    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(_ear_color(True))
    painter.drawPath(l_ear)
    painter.setBrush(_ear_color(False))
    painter.drawPath(r_ear)

    if coat.ear_inner is not None:
        painter.setBrush(coat.ear_inner)
        for sign, tw in ((-1.0, twitch_l), (1.0, twitch_r)):
            inner = QPainterPath()
            inner.moveTo(cx + sign * 26, top_y + 13)
            inner.lineTo(cx + sign * 21, top_y - 8 + tw * 0.3)
            inner.lineTo(cx + sign * 12, top_y + 8)
            inner.closeSubpath()
            painter.drawPath(inner)

    # ONE continuous LittleOne body+head silhouette (leans naturally toward mouse when holding it)
    hip_cx = 168.0 + head_dx * 0.35
    body = QPainterPath()
    body.moveTo(cx, top_y + 4)
    body.cubicTo(cx + 22, top_y + 4, cx + 34, top_y + 16, cx + 34, top_y + 32)
    body.cubicTo(cx + 36, top_y + 46, cx + 29, top_y + 52, cx + 30, top_y + 58)
    body.cubicTo(hip_cx + 42, top_y + 76, hip_cx + 56, 154, hip_cx + 54, 198)
    body.lineTo(hip_cx - 52, 198)
    body.cubicTo(hip_cx - 54, 154, cx - 40, top_y + 76, cx - 30, top_y + 58)
    body.cubicTo(cx - 29, top_y + 52, cx - 36, top_y + 46, cx - 34, top_y + 32)
    body.cubicTo(cx - 34, top_y + 16, cx - 22, top_y + 4, cx, top_y + 4)
    body.closeSubpath()

    body_grad = QRadialGradient(cx - 10, top_y + 45, 115)
    body_grad.setColorAt(0.0, coat.fur_light)
    body_grad.setColorAt(0.7, coat.fur_mid)
    body_grad.setColorAt(1.0, coat.fur_shadow)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(body_grad)
    painter.drawPath(body)

    # Coat markings clipped cleanly inside continuous silhouette
    painter.save()
    painter.setClipPath(body)
    if coat.pattern == "bicolour":
        # Inverted-V muzzle + bib starting cleanly below the eyes
        bib = QPainterPath()
        bib.moveTo(cx, top_y + 36)
        bib.cubicTo(cx - 12, top_y + 44, cx - 32, top_y + 56, cx - 32, 198)
        bib.lineTo(cx + 32, 198)
        bib.cubicTo(cx + 32, top_y + 56, cx + 12, top_y + 44, cx, top_y + 36)
        bib.closeSubpath()
        painter.setBrush(coat.patch_a)
        painter.drawPath(bib)
    elif coat.pattern == "calico":
        painter.setBrush(coat.patch_a)
        painter.drawEllipse(QRectF(cx - 40, top_y, 35, 36))
        painter.drawEllipse(QRectF(cx + 22, 134, 42, 44))
        painter.setBrush(coat.patch_b)
        painter.drawEllipse(QRectF(cx + 5, top_y - 2, 34, 34))
        painter.drawEllipse(QRectF(cx - 56, 152, 34, 36))
    elif coat.pattern == "siamese":
        mask_grad = QRadialGradient(cx, top_y + 34, 26)
        mask_grad.setColorAt(0.0, coat.patch_a)
        mask_grad.setColorAt(0.72, QColor(coat.patch_a.red(), coat.patch_a.green(), coat.patch_a.blue(), 195))
        mask_grad.setColorAt(1.0, QColor(coat.patch_a.red(), coat.patch_a.green(), coat.patch_a.blue(), 0))
        painter.setBrush(mask_grad)
        painter.drawEllipse(QRectF(cx - 28, top_y + 14, 56, 40))
    elif coat.pattern == "tabby":
        painter.setBrush(coat.patch_b)
        painter.drawEllipse(QRectF(cx - 18, top_y + 36, 36, 26))
        painter.drawEllipse(QRectF(cx - 26, 130, 52, 72))
        painter.setPen(QPen(coat.patch_a, 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        for sx in (-6.0, 0.0, 6.0):
            painter.drawLine(QPointF(cx + sx, top_y + 6), QPointF(cx + sx * 0.7, top_y + 14))
        for side in (-1.0, 1.0):
            painter.drawLine(QPointF(cx + side * 26, top_y + 26), QPointF(cx + side * 34, top_y + 24))
            painter.drawLine(QPointF(cx + side * 26, top_y + 32), QPointF(cx + side * 34, top_y + 32))
    elif coat.pattern == "tortie":
        painter.setBrush(coat.patch_a)
        painter.drawEllipse(QRectF(cx - 32, top_y + 4, 24, 22))
        painter.drawEllipse(QRectF(cx + 12, 134, 32, 30))
        painter.setBrush(coat.patch_b)
        painter.drawEllipse(QRectF(cx + 10, top_y + 10, 18, 18))
    painter.restore()

    # Tucked outer hind paws peeking beside front paws (just like the user's photo!)
    for px in (hip_cx - 34.0, hip_cx + 34.0):
        painter.setPen(QPen(QColor(138, 140, 146, 200), 1.2))
        painter.setBrush(coat.paw_color)
        painter.drawEllipse(QRectF(px - 11.0, 180.0, 22.0, 16.0))

    # Face elements (rotated & shifted gently with head turn, tilt, mouse lean, wake shake)
    painter.save()
    face_y = top_y + 30.0
    painter.translate(cx + state.head_turn * 4.5, face_y)
    painter.rotate(
        state.head_sway_x * 2.2 * (1.0 - state.sleep_blend)
        + state.head_tilt
        - state.left_mouse_blend * 3.5
        + state.sleep_blend * 4.5
        + wake_shake
        + pat_tilt
    )

    if state.pat_amount > 0.05:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(255, 130, 155, int(135 * state.pat_amount)))
        painter.drawEllipse(QRectF(-27, 8, 11, 6))
        painter.drawEllipse(QRectF(16, 8, 11, 6))

    # Eyes (large golden-amber/coat-colored ovals with big round dark pupils!)
    eye_offsets = (-14.5, 14.5)
    if state.pat_amount > 0.45:
        squint_c = QColor(240, 244, 248) if coat.fur_mid.lightness() < 95 else QColor(36, 36, 42)
        painter.setPen(QPen(squint_c, 2.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        for ex in eye_offsets:
            arc = QPainterPath()
            arc.moveTo(ex - 8.5, -1.0)
            arc.quadTo(ex, -9.5, ex + 8.5, -1.0)
            painter.drawPath(arc)
    elif state.sleep_blend > 0.65 or state.blink_amount > 0.72:
        # Golden-amber sleepy / blink crescent lids (matches LittleOne sleepy image!)
        lid_c = coat.eye_outer if coat.fur_mid.lightness() < 95 else QColor(64, 62, 68)
        painter.setPen(QPen(lid_c, 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        for ex in eye_offsets:
            arc = QPainterPath()
            arc.moveTo(ex - 9.5, -3.5)
            arc.quadTo(ex, 1.8, ex + 9.5, -3.5)
            painter.drawPath(arc)
    else:
        look_x = ((state.mouse_x * 3.4) + (state.paw_x - 0.5) * 1.4) * (1.0 - state.daydream_blend * 0.85)
        look_y = ((state.mouse_y * 2.8) + max(state.paw_press, state.left_paw_press) * 0.8) * (1.0 - state.daydream_blend) - state.daydream_blend * 2.2

        for ex in eye_offsets:
            ey = -3.0
            eye_rect = QRectF(ex - 11.2, ey - 8.6, 22.4, 17.2)

            e_grad = QRadialGradient(ex, ey, 12.0)
            e_grad.setColorAt(0.0, coat.eye_inner)
            e_grad.setColorAt(1.0, coat.eye_outer)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(e_grad)
            painter.drawEllipse(eye_rect)

            clip_path = QPainterPath()
            clip_path.addEllipse(eye_rect)
            painter.save()
            painter.setClipPath(clip_path)

            # Big expressive LittleOne round/oval pupil (widens further when cursor is near)
            px = ex + max(-4.2, min(4.2, look_x))
            py = ey + max(-3.0, min(3.0, look_y))
            pw = 10.6 + state.pupil_roundness * 3.2
            ph = 11.6 + state.pupil_roundness * 2.2
            painter.setBrush(PUPIL_DARK)
            painter.drawEllipse(QRectF(px - pw * 0.5, py - ph * 0.5, pw, ph))

            lid_close = max(state.blink_amount, state.sleep_blend)
            if lid_close > 0.01:
                lid_h = eye_rect.height() * lid_close
                painter.setBrush(coat.patch_a if coat.pattern == "siamese" else coat.fur_mid)
                painter.drawRect(
                    QRectF(eye_rect.left() - 1, eye_rect.top() - 1, eye_rect.width() + 2, lid_h + 1)
                )

            painter.restore()

    # Subtle cute smile only when patted (no nose dot, matching the photo!)
    if state.pat_amount > 0.35:
        painter.setPen(QPen(QColor(186, 170, 174, 190), 1.3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        smile = QPainterPath()
        smile.moveTo(-4.0, 13.0)
        smile.quadTo(0.0, 16.5, 4.0, 13.0)
        painter.drawPath(smile)

    # 3 slightly downward-curved delicate whiskers per cheek (exact match to photo!)
    painter.setPen(QPen(coat.whisker, 1.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    for side in (-1.0, 1.0):
        for idx, (y0, y1) in enumerate(((6.5, 9.0), (9.5, 13.5), (12.5, 18.0))):
            w_path = QPainterPath()
            w_path.moveTo(side * 19.0, y0)
            w_path.quadTo(side * 30.0, y0 + 1.0, side * 38.0, y1)
            painter.drawPath(w_path)

    if accessory == "glasses":
        _draw_glasses(painter)
    elif accessory == "cap":
        _draw_beanie_cap(painter, theme)
    elif accessory == "headphones":
        _draw_headphone_cups(painter, theme)

    painter.restore()
    painter.restore()


def _draw_mouse(
    painter: QPainter, mx: float, my: float, state: PetState, theme: KeyboardTheme
) -> None:
    """Outlined white oval mouse with tiny orange/dark scroll wheel."""
    painter.save()
    press_offset = 1.4 if state.left_button_down else state.mouse_click_pulse * 1.2

    if state.mouse_click_pulse > 0.05:
        ring_r = 15.0 + (1.0 - state.mouse_click_pulse) * 12.0
        ring_alpha = int(135 * state.mouse_click_pulse)
        ring_c = QColor(theme.key_accent)
        ring_c.setAlpha(ring_alpha)
        painter.setPen(QPen(ring_c, 1.8))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawEllipse(QPointF(mx, my + 2), ring_r, ring_r * 0.72)

    painter.translate(mx, my + press_offset * 0.4)
    painter.rotate(-22.0)

    # Crisp dark outline + clean white fill (matches user's image)
    painter.setPen(QPen(QColor(32, 32, 36), 1.4))
    painter.setBrush(theme.mouse_fill)
    painter.drawEllipse(QRectF(-13.0, -14.5, 26.0, 29.0))

    if state.left_button_down or state.mouse_click_pulse > 0.2:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(theme.press_glow)
        painter.drawChord(QRectF(-12.0, -13.5, 24.0, 24.0), 90 * 16, 90 * 16)

    # Tiny scroll wheel in center-top
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(theme.key_accent)
    painter.drawRoundedRect(QRectF(-2.0, -8.5, 4.0, 7.5), 1.6, 1.6)
    tick_y = -7.5 + (state.scroll_phase % 1.0) * 4.5
    painter.setBrush(QColor(38, 38, 42))
    painter.drawRect(QRectF(-1.4, tick_y, 2.8, 2.2))

    painter.restore()


def _kb_point(norm_x: float, norm_y: float) -> QPointF:
    """Convert normalized [0..1] keyboard coords to LittleOne perspective.

    Flips Y so the Spacebar row sits at the top edge closest to the cat
    and the number/Esc row sits at the bottom edge closest to the viewer.
    """
    vis_y = 1.0 - max(0.0, min(1.0, norm_y))
    inset = (1.0 - vis_y) * KB_TOP_INSET
    row_left = KB_LEFT + inset
    row_width = KB_WIDTH - inset * 2.0
    x = row_left + norm_x * row_width
    y = KB_TOP + vis_y * KB_HEIGHT
    return QPointF(x, y)


def _draw_keyboard(painter: QPainter, state: PetState, theme: KeyboardTheme) -> None:
    """Draw 3D-perspective LittleOne keyboard facing the cat (Spacebar row on top)."""
    painter.save()

    # Outer trapezoid case with thick front lip (facing the viewer)
    pad_x = 8.0
    pad_top = 4.0
    pad_bot = 11.0  # thick front wall matching the screenshot!
    tl = QPointF(KB_LEFT + KB_TOP_INSET - pad_x, KB_TOP - pad_top)
    tr = QPointF(KB_LEFT + KB_WIDTH - KB_TOP_INSET + pad_x, KB_TOP - pad_top)
    br = QPointF(KB_LEFT + KB_WIDTH + pad_x, KB_TOP + KB_HEIGHT + pad_bot)
    bl = QPointF(KB_LEFT - pad_x, KB_TOP + KB_HEIGHT + pad_bot)

    case_path = QPainterPath()
    case_path.moveTo(tl.x() + 6, tl.y())
    case_path.lineTo(tr.x() - 6, tr.y())
    case_path.quadTo(tr.x(), tr.y(), tr.x() + 2, tr.y() + 6)
    case_path.lineTo(br.x() + 1, br.y() - 5)
    case_path.quadTo(br.x() + 1, br.y() + 2, br.x() - 6, br.y() + 2)
    case_path.lineTo(bl.x() + 6, bl.y() + 2)
    case_path.quadTo(bl.x() - 1, bl.y() + 2, bl.x() - 1, bl.y() - 5)
    case_path.lineTo(tl.x() - 2, tl.y() + 6)
    case_path.quadTo(tl.x(), tl.y(), tl.x() + 6, tl.y())
    case_path.closeSubpath()

    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(theme.case_top)
    painter.drawPath(case_path)

    # Subtle front bevel highlight line
    painter.setPen(QPen(theme.case_front.darker(115), 1.0))
    painter.drawLine(QPointF(bl.x() + 5, br.y() + 1), QPointF(br.x() - 5, br.y() + 1))

    # Draw from top visual row (Spacebar row = cap.row 4) down to bottom visual row (cap.row 0)
    # so closer bottom-row keycaps naturally overlap back-row skirts in 3D perspective.
    for row in reversed(KEYBOARD_ROWS):
        vis_row = 4 - row[0].row
        y0_base = vis_row / KEYBOARD_TOTAL_ROWS
        y1_base = (vis_row + 1) / KEYBOARD_TOTAL_ROWS

        for cap in row:
            level = state.key_levels.get(cap.key_id, 0.0)
            press_dy = level * 2.1

            x0 = (cap.x_units + 0.08) / KEYBOARD_TOTAL_UNITS
            x1 = (cap.x_units + cap.width_units - 0.08) / KEYBOARD_TOTAL_UNITS
            y0 = y0_base + 0.025
            y1 = y1_base - 0.025

            # Map back to _kb_point (which expects unflipped norm_y, so pass 1 - vis_y)
            b_tl = _kb_point(x0, 1.0 - y0)
            b_tr = _kb_point(x1, 1.0 - y0)
            b_br = _kb_point(x1, 1.0 - y1)
            b_bl = _kb_point(x0, 1.0 - y1)

            # Keycap top face rises slightly above base and depresses on press
            lift = 2.8 - press_dy
            t_tl = QPointF(b_tl.x() + 0.8, b_tl.y() - lift)
            t_tr = QPointF(b_tr.x() - 0.8, b_tr.y() - lift)
            t_br = QPointF(b_br.x() - 0.4, b_br.y() - lift - 0.4)
            t_bl = QPointF(b_bl.x() + 0.4, b_bl.y() - lift - 0.4)

            # Match exact LittleOne color layout:
            # - wide orange key on left of row 2 from top (shift)
            # - single orange key on bottom-right corner (backspace)
            # - light gray outer modifiers, bright white inner alphanumeric + spacebar
            if cap.key_id in ("shift", "backspace"):
                top_color = theme.key_accent
            elif (
                cap.row == 4 and cap.key_id != "space"
            ) or (
                cap.x_units < 1.3
            ) or (
                cap.x_units + cap.width_units > 13.0 and cap.key_id != "backspace"
            ):
                top_color = theme.key_mod
            else:
                top_color = theme.key_main

            if level > 0.05:
                top_color = top_color.darker(int(100 + level * 14))

            # 3D keycap front/side skirt
            skirt = QPainterPath()
            skirt.moveTo(t_bl)
            skirt.lineTo(t_br)
            skirt.lineTo(b_br)
            skirt.lineTo(b_bl)
            skirt.closeSubpath()
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(top_color.darker(126))
            painter.drawPath(skirt)

            # 3D keycap top face
            face = QPainterPath()
            face.moveTo(t_tl)
            face.lineTo(t_tr)
            face.lineTo(t_br)
            face.lineTo(t_bl)
            face.closeSubpath()
            painter.setBrush(top_color)
            painter.drawPath(face)

            # Tiny dark corner shadow dot between keycaps (gives crisp mechanical grid depth)
            painter.setBrush(QColor(18, 18, 22, 165))
            painter.drawEllipse(QPointF(b_br.x() + 0.5, b_br.y() - 0.2), 1.0, 0.8)

            if level > 0.05:
                glow = QColor(theme.press_glow)
                glow.setAlpha(int(theme.press_glow.alpha() * level))
                painter.setBrush(glow)
                painter.drawPath(face)

    painter.restore()


def _draw_front_legs_and_paws(
    painter: QPainter,
    mx: float,
    my: float,
    state: PetState,
    breath: float,
    coat: CatCoat,
) -> None:
    """Draw chunky tapered front legs & plump sock paws (resting, raised on chest, mouse, or typing)."""
    lean_dx = state.head_sway_x * 2.5 - state.left_mouse_blend * 16.0 + state.head_turn * 1.5
    head_cx = 168.0 + lean_dx
    hip_cx = 168.0 + state.head_sway_x * 0.9

    # Resting positions blend smoothly between down behind keyboard and curled up on chest!
    pr = state.paws_raised_blend
    l_rest_paw = QPointF(hip_cx - (14.0 + pr * 7.0), 189.0 - pr * 31.0 + breath * 0.3 * pr)
    r_rest_paw = QPointF(hip_cx + (14.0 + pr * 7.0), 189.0 - pr * 31.0 + breath * 0.3 * pr)

    # Mouse & keyboard target positions
    m_press_dy = 2.0 if state.left_button_down else state.mouse_click_pulse * 1.4
    l_mouse_paw = QPointF(mx + 1.0, my - 6.0 + m_press_dy)

    l_kb_pt = _kb_point(state.left_paw_x, state.left_paw_y)
    l_hover = (1.0 - state.left_paw_press) * 10.0 + state.left_paw_travel_arc * 8.0
    l_kb_paw = QPointF(l_kb_pt.x(), l_kb_pt.y() - 3.0 - l_hover)

    r_kb_pt = _kb_point(state.paw_x, state.paw_y)
    r_hover = (1.0 - state.paw_press) * 10.0 + state.paw_travel_arc * 8.0
    r_kb_paw = QPointF(r_kb_pt.x(), r_kb_pt.y() - 3.0 - r_hover)

    tm = state.left_mouse_blend
    tk = state.left_paw_blend
    l_active = QPointF(
        l_rest_paw.x() * (1.0 - tm) + l_mouse_paw.x() * tm,
        l_rest_paw.y() * (1.0 - tm) + l_mouse_paw.y() * tm,
    )
    l_paw = QPointF(
        l_active.x() * (1.0 - tk) + l_kb_paw.x() * tk,
        l_active.y() * (1.0 - tk) + l_kb_paw.y() * tk,
    )

    tr = state.right_kb_blend
    r_paw = QPointF(
        r_rest_paw.x() * (1.0 - tr) + r_kb_paw.x() * tr,
        r_rest_paw.y() * (1.0 - tr) + r_kb_paw.y() * tr,
    )

    l_shoulder = QPointF(head_cx - 21.0, 144.0 + breath * 0.4)
    r_shoulder = QPointF(head_cx + 21.0, 144.0 + breath * 0.4)

    arm_fur = coat.patch_a if coat.pattern == "bicolour" else coat.fur_mid

    def _draw_tapered_leg(shoulder: QPointF, paw: QPointF, side: float, active_reach: float) -> None:
        # When paws are curled up on the chest (raised poise) and not reaching out, draw short tucked elbow lines
        if pr > 0.35 and active_reach < 0.25:
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(coat.leg_line, 1.35, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            elbow_x = paw.x() + side * 6.5
            elbow_y = paw.y() - 4.0
            painter.drawLine(QPointF(paw.x() - side * 4.0, paw.y() - 9.0), QPointF(elbow_x, elbow_y))
            painter.drawLine(QPointF(elbow_x, elbow_y), QPointF(paw.x() + side * 3.0, paw.y() - 18.0))
        else:
            dx = paw.x() - shoulder.x()
            dy = paw.y() - shoulder.y()
            length = max(1.0, math.hypot(dx, dy))
            nx = -dy / length
            ny = dx / length

            w_top = 11.5
            w_bot = 7.2

            s_outer = QPointF(shoulder.x() + nx * w_top, shoulder.y() + ny * w_top)
            s_inner = QPointF(shoulder.x() - nx * w_top, shoulder.y() - ny * w_top)
            p_outer = QPointF(paw.x() + nx * w_bot, paw.y() + ny * w_bot)
            p_inner = QPointF(paw.x() - nx * w_bot, paw.y() - ny * w_bot)

            leg_poly = QPainterPath()
            leg_poly.moveTo(s_outer)
            leg_poly.lineTo(p_outer)
            leg_poly.lineTo(p_inner)
            leg_poly.lineTo(s_inner)
            leg_poly.closeSubpath()

            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(arm_fur)
            painter.drawPath(leg_poly)

            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(coat.leg_line, 1.35, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            s_outer_blend = QPointF(
                s_outer.x() + (p_outer.x() - s_outer.x()) * 0.12,
                s_outer.y() + (p_outer.y() - s_outer.y()) * 0.12,
            )
            s_inner_blend = QPointF(
                s_inner.x() + (p_inner.x() - s_inner.x()) * 0.24,
                s_inner.y() + (p_inner.y() - s_inner.y()) * 0.24,
            )
            painter.drawLine(s_outer_blend, p_outer)
            painter.drawLine(s_inner_blend, p_inner)

        # Plump rounded sock paw cleanly attached at wrist
        painter.setPen(QPen(QColor(138, 140, 146, 205), 1.2))
        painter.setBrush(coat.paw_color)
        painter.drawEllipse(QRectF(paw.x() - 11.2, paw.y() - 7.5, 22.4, 15.6))

    painter.save()
    _draw_tapered_leg(l_shoulder, l_paw, -1.0, max(tm, tk))
    _draw_tapered_leg(r_shoulder, r_paw, 1.0, tr)
    painter.restore()


def _draw_bowtie(painter: QPainter, breath: float, type_bounce: float) -> None:
    painter.save()
    bx = 166.0
    by = 122.0 + breath * 0.5 + type_bounce * 0.35
    painter.translate(bx, by)

    left_wing = QPainterPath()
    left_wing.moveTo(0, 0)
    left_wing.quadTo(-14, -9, -15, 0)
    left_wing.quadTo(-14, 9, 0, 0)

    right_wing = QPainterPath()
    right_wing.moveTo(0, 0)
    right_wing.quadTo(14, -9, 15, 0)
    right_wing.quadTo(14, 9, 0, 0)

    painter.setPen(QPen(QColor(95, 18, 28, 140), 1.0))
    painter.setBrush(QColor(232, 68, 86))
    painter.drawPath(left_wing)
    painter.drawPath(right_wing)
    painter.drawEllipse(QRectF(-4.2, -4.2, 8.4, 8.4))
    painter.restore()


def _draw_glasses(painter: QPainter) -> None:
    painter.save()
    painter.setPen(QPen(QColor(232, 198, 108), 2.0))
    painter.setBrush(QColor(255, 255, 255, 20))
    painter.drawRoundedRect(QRectF(-28.0, -14.0, 25.5, 21.0), 7.0, 7.0)
    painter.drawRoundedRect(QRectF(2.5, -14.0, 25.5, 21.0), 7.0, 7.0)
    painter.drawLine(QPointF(-2.5, -5.0), QPointF(2.5, -5.0))
    painter.drawLine(QPointF(-34.0, -6.0), QPointF(-28.0, -6.0))
    painter.drawLine(QPointF(28.0, -6.0), QPointF(34.0, -6.0))
    painter.restore()


def _draw_beanie_cap(painter: QPainter, theme: KeyboardTheme) -> None:
    painter.save()
    dome = QPainterPath()
    dome.moveTo(-21, -22)
    dome.cubicTo(-20, -47, 20, -47, 21, -22)
    dome.closeSubpath()

    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(theme.key_accent)
    painter.drawPath(dome)

    painter.setBrush(theme.key_accent.darker(118))
    painter.drawRoundedRect(QRectF(-23.0, -27.0, 46.0, 9.5), 4.5, 4.5)

    painter.setBrush(QColor(250, 250, 252))
    painter.drawEllipse(QRectF(-6.5, -50.5, 13.0, 12.0))
    painter.restore()


def _draw_headphone_cups(painter: QPainter, theme: KeyboardTheme) -> None:
    painter.save()
    for side in (-1.0, 1.0):
        cx = side * 35.5
        cy = -2.0
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(42, 45, 56))
        painter.drawRoundedRect(QRectF(cx - 6.5, cy - 12.0, 13.0, 24.0), 5.5, 5.5)

        painter.setPen(QPen(theme.key_accent, 1.8))
        painter.setBrush(QColor(26, 28, 34))
        painter.drawEllipse(QRectF(cx - 4.0, cy - 7.0, 8.0, 14.0))
    painter.restore()


def _draw_sleep_zzz(painter: QPainter, state: PetState, mirrored: bool) -> None:
    painter.save()
    for i, (dx, dy, size) in enumerate(((26.0, -34.0, 10), (42.0, -52.0, 12), (56.0, -70.0, 14))):
        cycle = (state.zzz_phase + i * 0.33) % 1.0
        zx = 185.0 + dx + math.sin(cycle * math.pi * 2.0) * 4.0
        zy = 86.0 + dy - cycle * 16.0
        alpha = math.sin(cycle * math.pi)
        painter.save()
        painter.setOpacity(state.sleep_blend * alpha)
        painter.translate(zx, zy)
        if mirrored:
            painter.scale(-1.0, 1.0)
        painter.setFont(QFont("Segoe UI", size, QFont.Weight.Bold))
        painter.setPen(QColor(235, 240, 255))
        painter.drawText(QRectF(-12, -12, 24, 24), Qt.AlignmentFlag.AlignCenter, "Z")
        painter.restore()
    painter.restore()


def _draw_pat_hearts(painter: QPainter, state: PetState) -> None:
    painter.save()
    for i, (dx, base_y) in enumerate(((-28.0, 42.0), (26.0, 36.0))):
        cycle = (state.heart_phase + i * 0.45) % 1.0
        hx = 166.0 + dx + math.sin(cycle * math.pi * 2.0) * 4.0
        hy = base_y - cycle * 18.0
        alpha = math.sin(cycle * math.pi) * state.pat_amount
        painter.save()
        painter.setOpacity(alpha)
        painter.translate(hx, hy)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(255, 104, 142))
        heart = QPainterPath()
        heart.moveTo(0, 4)
        heart.cubicTo(-7, -2, -7, -8, 0, -4)
        heart.cubicTo(7, -8, 7, -2, 0, 4)
        painter.drawPath(heart)
        painter.restore()
    painter.restore()


def _draw_key_badge(painter: QPainter, state: PetState, mirrored: bool) -> None:
    alpha = 1.0
    if state.badge_ttl < 0.35:
        alpha = max(0.0, state.badge_ttl / 0.35)
    pop_scale = 1.0 + (state.badge_pop ** 2) * 0.18

    bx = 268.0
    by = 152.0 - state.badge_pop * 4.0

    label = state.badge_label
    font = QFont("Segoe UI", 11 if len(label) <= 2 else 8, QFont.Weight.Bold)
    painter.save()
    painter.setOpacity(alpha)
    painter.translate(bx, by)
    if mirrored:
        painter.scale(-1.0, 1.0)
    painter.scale(pop_scale, pop_scale)

    width = max(28.0, 14.0 + len(label) * 7.5)
    height = 26.0
    rect = QRectF(-width * 0.5, -height * 0.5, width, height)

    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(0, 0, 0, 50))
    painter.drawRoundedRect(rect.translated(0, 3.0), 6.5, 6.5)

    painter.setPen(QPen(QColor(42, 45, 54), 1.3))
    painter.setBrush(QColor(214, 219, 228))
    painter.drawRoundedRect(rect.translated(0, 2.0), 6.5, 6.5)

    painter.setPen(QPen(QColor(42, 45, 54), 1.2))
    painter.setBrush(QColor(255, 255, 255))
    painter.drawRoundedRect(rect, 6.5, 6.5)

    painter.setFont(font)
    painter.setPen(QColor(24, 26, 32))
    painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, label)
    painter.restore()

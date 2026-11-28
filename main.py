"""Gato Teclado — Transparent always-on-top desktop pet inspired by LittleOne."""

from __future__ import annotations

import math
import sys
import time
from typing import Callable

from PySide6.QtCore import QPoint, QRectF, Qt, QTimer
from PySide6.QtGui import QAction, QActionGroup, QColor, QCursor, QGuiApplication, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon, QWidget

from cat_renderer import BASE_HEIGHT, BASE_WIDTH, render_cat_scene
from config import OverlayConfig, load_config, save_config
from input_listener import GlobalInputBridge
from pet_state import PetState
from sound_fx import SoundPlayer


def create_tray_icon() -> QIcon:
    """Render a crisp mini black-cat icon for the Windows system tray."""
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)
    p = QPainter(pixmap)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(18, 19, 24))
    p.drawPolygon([QPoint(12, 26), QPoint(16, 8), QPoint(28, 18)])
    p.drawPolygon([QPoint(52, 26), QPoint(48, 8), QPoint(36, 18)])
    p.drawEllipse(QRectF(10, 14, 44, 40))

    p.setBrush(QColor(183, 232, 52))
    p.drawEllipse(QRectF(16, 26, 13, 11))
    p.drawEllipse(QRectF(35, 26, 13, 11))

    p.setBrush(QColor(10, 11, 14))
    p.drawEllipse(QRectF(21, 27, 3, 9))
    p.drawEllipse(QRectF(40, 27, 3, 9))
    p.end()
    return QIcon(pixmap)


class CatOverlayWindow(QWidget):
    """Frameless, transparent desktop overlay displaying the interactive cat."""

    def __init__(self, cfg: OverlayConfig) -> None:
        super().__init__()
        self.cfg = cfg
        self.state = PetState(
            mouse_sensitivity=cfg.clamped_sensitivity(),
            privacy_mode=cfg.privacy_mode,
        )
        self.sound = SoundPlayer(enabled=cfg.sound_enabled, profile=cfg.sound_profile)
        self._drag_offset: QPoint | None = None
        self._press_origin: QPoint | None = None
        self._holding_head = False
        self._last_tick = time.perf_counter()

        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self._apply_window_flags(initial=True)
        self._apply_scale()
        self.setWindowOpacity(self.cfg.clamped_opacity())
        self._restore_or_default_position()

        self.input_bridge = GlobalInputBridge(self._virtual_screen_bounds)
        self.input_bridge.start()

        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._timer.setInterval(8)  # ~120 FPS fluid animation
        self._timer.timeout.connect(self._on_tick)
        self._timer.start()

        self._setup_tray()

    def _virtual_screen_bounds(self) -> tuple[int, int, int, int]:
        screen = QGuiApplication.primaryScreen()
        if screen is None:
            return (0, 0, 1920, 1080)
        geo = screen.virtualGeometry()
        return (geo.x(), geo.y(), geo.width(), geo.height())

    def _apply_window_flags(self, initial: bool = False) -> None:
        flags = Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool
        if self.cfg.always_on_top:
            flags |= Qt.WindowType.WindowStaysOnTopHint
        if self.cfg.click_through:
            flags |= Qt.WindowType.WindowTransparentForInput
        self.setWindowFlags(flags)
        if not initial:
            self.show()

    def _apply_scale(self) -> None:
        scale = self.cfg.clamped_scale()
        self.setFixedSize(round(BASE_WIDTH * scale), round(BASE_HEIGHT * scale))

    def _restore_or_default_position(self) -> None:
        screen = QGuiApplication.primaryScreen()
        avail = screen.availableGeometry() if screen else None
        if self.cfg.x is not None and self.cfg.y is not None:
            self.move(self.cfg.x, self.cfg.y)
            return
        if avail is not None:
            x = avail.right() - self.width() - 24
            y = avail.bottom() - self.height() - 12
            self.move(x, y)

    def _setup_tray(self) -> None:
        self.tray = QSystemTrayIcon(create_tray_icon(), self)
        self.tray.setToolTip("Gato Teclado")
        self.tray.setContextMenu(self._build_menu())
        self.tray.activated.connect(self._on_tray_activated)
        self.tray.show()

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self._reset_position()

    def _add_choice_submenu(
        self,
        menu: QMenu,
        title: str,
        choices: tuple[tuple[str, object], ...],
        current: object,
        on_select: Callable[[object], None],
    ) -> None:
        sub = menu.addMenu(title)
        group = QActionGroup(sub)
        group.setExclusive(True)
        for label, value in choices:
            act = QAction(label, sub, checkable=True)
            if isinstance(value, float) and isinstance(current, float):
                act.setChecked(abs(current - value) < 0.05)
            else:
                act.setChecked(current == value)
            act.triggered.connect(lambda checked, v=value: on_select(v) if checked else None)
            group.addAction(act)
            sub.addAction(act)

    def _build_menu(self) -> QMenu:
        menu = QMenu()

        self._add_choice_submenu(
            menu,
            "Pelaje del gato (13 estilos)",
            (
                ("Negro", "black"),
                ("Tuxedo (Blanco y negro)", "tuxedo"),
                ("Naranja Atigrado", "orange_tabby"),
                ("Café Atigrado", "brown_tabby"),
                ("Calicó Tricolor", "calico"),
                ("Siamés", "siamese"),
                ("Blanco", "white"),
                ("Gris Azulado", "blue_gray"),
                ("Gris y Blanco", "gray_white"),
                ("Naranja y Blanco", "orange_white"),
                ("Carey (Tortoiseshell)", "tortoiseshell"),
                ("Crema", "cream"),
                ("Plateado (Silver)", "silver"),
            ),
            self.cfg.cat_coat,
            self._set_coat,
        )

        self._add_choice_submenu(
            menu,
            "Tema del teclado",
            (
                ("Clásico Blanco/Naranja", "classic"),
                ("Negro/Rojo Gamer", "dark_gamer"),
                ("Pastel Rosa/Menta", "pastel"),
                ("Morado Synthwave", "cyber"),
            ),
            self.cfg.keyboard_theme,
            self._set_theme,
        )

        self._add_choice_submenu(
            menu,
            "Accesorio",
            (
                ("Ninguno", "none"),
                ("Audífonos gamer", "headphones"),
                ("Gorrito tejido", "cap"),
                ("Corbatín rojo", "bowtie"),
                ("Lentes dorados", "glasses"),
            ),
            self.cfg.accessory,
            self._set_accessory,
        )

        self._add_choice_submenu(
            menu,
            "Tamaño",
            (
                ("Mini (75%)", 0.75),
                ("Normal (100%)", 1.0),
                ("Grande (130%)", 1.3),
                ("Muy grande (160%)", 1.6),
            ),
            self.cfg.scale,
            self._set_scale,
        )

        self._add_choice_submenu(
            menu,
            "Opacidad",
            (
                ("100% (Sólido)", 1.0),
                ("85%", 0.85),
                ("70%", 0.7),
                ("50% (Sutil)", 0.5),
            ),
            self.cfg.opacity,
            self._set_opacity,
        )

        self._add_choice_submenu(
            menu,
            "Sensibilidad del mouse",
            (
                ("Baja (0.6x)", 0.6),
                ("Normal (1.0x)", 1.0),
                ("Alta (1.6x)", 1.6),
                ("Muy alta (2.2x)", 2.2),
            ),
            self.cfg.mouse_sensitivity,
            self._set_sensitivity,
        )

        menu.addSeparator()

        self._add_choice_submenu(
            menu,
            "Tipo de sonido",
            (
                ("Teclado iPhone (iOS reciente)", "iphone"),
                ("Mecánico suave", "mechanical"),
            ),
            self.cfg.sound_profile,
            self._set_sound_profile,
        )

        sound_act = QAction("Sonido al teclear y clic", menu, checkable=True)
        sound_act.setChecked(self.cfg.sound_enabled)
        sound_act.toggled.connect(self._toggle_sound)
        menu.addAction(sound_act)

        badge_act = QAction("Mostrar tecla flotante", menu, checkable=True)
        badge_act.setChecked(self.cfg.show_key_badge)
        badge_act.toggled.connect(self._toggle_badge)
        menu.addAction(badge_act)

        privacy_act = QAction("Modo privacidad (Ctrl+Alt+P)", menu, checkable=True)
        privacy_act.setChecked(self.cfg.privacy_mode)
        privacy_act.toggled.connect(self._toggle_privacy)
        menu.addAction(privacy_act)

        mirror_act = QAction("Voltear horizontalmente", menu, checkable=True)
        mirror_act.setChecked(self.cfg.mirrored)
        mirror_act.toggled.connect(self._toggle_mirrored)
        menu.addAction(mirror_act)

        top_act = QAction("Siempre visible (Encima)", menu, checkable=True)
        top_act.setChecked(self.cfg.always_on_top)
        top_act.toggled.connect(self._toggle_always_on_top)
        menu.addAction(top_act)

        ghost_act = QAction("Bloquear / Atravesar clics (Ctrl+Alt+L)", menu, checkable=True)
        ghost_act.setChecked(self.cfg.click_through)
        ghost_act.toggled.connect(self._toggle_click_through)
        menu.addAction(ghost_act)

        obs_act = QAction("Fondo verde para streaming (OBS)", menu, checkable=True)
        obs_act.setChecked(self.cfg.green_screen)
        obs_act.toggled.connect(self._toggle_green_screen)
        menu.addAction(obs_act)

        menu.addSeparator()

        reset_act = QAction("Reiniciar posición", menu)
        reset_act.triggered.connect(self._reset_position)
        menu.addAction(reset_act)

        quit_act = QAction("Salir", menu)
        quit_act.triggered.connect(self._quit_app)
        menu.addAction(quit_act)

        return menu

    def _set_coat(self, value: object) -> None:
        self.cfg.cat_coat = str(value)
        save_config(self.cfg)
        self.tray.setContextMenu(self._build_menu())

    def _set_scale(self, value: object) -> None:
        self.cfg.scale = float(value)
        self._apply_scale()
        save_config(self.cfg)
        self.tray.setContextMenu(self._build_menu())

    def _set_opacity(self, value: object) -> None:
        self.cfg.opacity = float(value)
        self.setWindowOpacity(self.cfg.clamped_opacity())
        save_config(self.cfg)
        self.tray.setContextMenu(self._build_menu())

    def _set_theme(self, value: object) -> None:
        self.cfg.keyboard_theme = str(value)
        save_config(self.cfg)
        self.tray.setContextMenu(self._build_menu())

    def _set_accessory(self, value: object) -> None:
        self.cfg.accessory = str(value)
        save_config(self.cfg)
        self.tray.setContextMenu(self._build_menu())

    def _set_sensitivity(self, value: object) -> None:
        self.cfg.mouse_sensitivity = float(value)
        self.state.mouse_sensitivity = self.cfg.clamped_sensitivity()
        save_config(self.cfg)
        self.tray.setContextMenu(self._build_menu())

    def _set_sound_profile(self, value: object) -> None:
        self.cfg.sound_profile = str(value)
        self.sound.profile = self.cfg.sound_profile
        save_config(self.cfg)
        self.tray.setContextMenu(self._build_menu())

    def _toggle_sound(self, checked: bool) -> None:
        self.cfg.sound_enabled = checked
        self.sound.enabled = checked
        save_config(self.cfg)
        self.tray.setContextMenu(self._build_menu())

    def _toggle_badge(self, checked: bool) -> None:
        self.cfg.show_key_badge = checked
        save_config(self.cfg)
        self.tray.setContextMenu(self._build_menu())

    def _toggle_privacy(self, checked: bool) -> None:
        self.cfg.privacy_mode = checked
        self.state.privacy_mode = checked
        if checked:
            self.state.badge_label = ""
            self.state.badge_ttl = 0.0
            self.state.pressed_keys.clear()
        save_config(self.cfg)
        self.tray.setContextMenu(self._build_menu())

    def _toggle_mirrored(self, checked: bool) -> None:
        self.cfg.mirrored = checked
        save_config(self.cfg)
        self.tray.setContextMenu(self._build_menu())

    def _toggle_always_on_top(self, checked: bool) -> None:
        self.cfg.always_on_top = checked
        save_config(self.cfg)
        self._apply_window_flags()
        self.tray.setContextMenu(self._build_menu())

    def _toggle_click_through(self, checked: bool) -> None:
        self.cfg.click_through = checked
        save_config(self.cfg)
        self._apply_window_flags()
        self.tray.setContextMenu(self._build_menu())

    def _toggle_green_screen(self, checked: bool) -> None:
        self.cfg.green_screen = checked
        save_config(self.cfg)
        self.tray.setContextMenu(self._build_menu())

    def _handle_hotkey(self, action: str) -> None:
        if action == "toggle_lock":
            self._toggle_click_through(not self.cfg.click_through)
        elif action == "toggle_privacy":
            self._toggle_privacy(not self.cfg.privacy_mode)

    def _is_point_on_head(self, local_pos: QPoint) -> bool:
        scale = self.cfg.clamped_scale()
        lx = local_pos.x() / scale
        ly = local_pos.y() / scale
        if self.cfg.mirrored:
            lx = BASE_WIDTH - lx
        return math.hypot(lx - 162.0, ly - 92.0) <= 44.0

    def _update_pointer_proximity_and_pat(self) -> None:
        global_pt = QCursor.pos()
        local_pt = self.mapFromGlobal(global_pt)
        scale = self.cfg.clamped_scale()
        lx = local_pt.x() / scale
        ly = local_pt.y() / scale
        if self.cfg.mirrored:
            lx = BASE_WIDTH - lx

        dist = math.hypot(lx - 162.0, ly - 115.0)
        # Dilate pupils when pointer comes within ~200 logical px of the cat
        self.state.cursor_proximity = max(0.0, min(1.0, 1.0 - (dist / 200.0)))

        # Patting: holding click on head without dragging, or gently hovering/rubbing head
        if self._holding_head:
            lean = max(-1.0, min(1.0, (lx - 162.0) / 36.0))
            self.state.set_patting(True, lean)
        else:
            self.state.set_patting(False, 0.0)

    def _reset_position(self) -> None:
        self.cfg.x = None
        self.cfg.y = None
        self._restore_or_default_position()
        self.cfg.x = self.x()
        self.cfg.y = self.y()
        save_config(self.cfg)

    def _quit_app(self) -> None:
        self.input_bridge.stop()
        self.sound.close()
        self.tray.hide()
        QApplication.quit()

    def _on_tick(self) -> None:
        now = time.perf_counter()
        dt = now - self._last_tick
        self._last_tick = now

        self.input_bridge.drain_into(
            self.state,
            on_new_key=self.sound.play_key,
            on_new_click=self.sound.play_click,
            on_hotkey=self._handle_hotkey,
        )
        self._update_pointer_proximity_and_pat()
        self.state.step(dt)
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        render_cat_scene(
            painter,
            self.state,
            scale=self.cfg.clamped_scale(),
            show_key_badge=self.cfg.show_key_badge,
            mirrored=self.cfg.mirrored,
            keyboard_theme=self.cfg.keyboard_theme,
            accessory=self.cfg.accessory,
            cat_coat=self.cfg.cat_coat,
            green_screen=self.cfg.green_screen,
        )
        painter.end()

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            pos = event.position().toPoint()
            self._press_origin = event.globalPosition().toPoint()
            self._drag_offset = self._press_origin - self.frameGeometry().topLeft()
            self._holding_head = self._is_point_on_head(pos)
            event.accept()
        elif event.button() == Qt.MouseButton.RightButton:
            menu = self._build_menu()
            menu.exec(event.globalPosition().toPoint())
            event.accept()

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        if self._drag_offset is not None and event.buttons() & Qt.MouseButton.LeftButton:
            cur = event.globalPosition().toPoint()
            if self._press_origin is not None and (cur - self._press_origin).manhattanLength() > 6:
                # User started dragging the window -> switch from head pat to window drag
                self._holding_head = False
                self.move(cur - self._drag_offset)
            event.accept()

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._holding_head = False
            self._press_origin = None
            if self._drag_offset is not None:
                self._drag_offset = None
                self.cfg.x = self.x()
                self.cfg.y = self.y()
                save_config(self.cfg)
            event.accept()

    def closeEvent(self, event) -> None:  # noqa: N802
        self.input_bridge.stop()
        self.sound.close()
        super().closeEvent(event)


def main() -> int:
    """Launch the Gato Teclado desktop overlay."""
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    cfg = load_config()
    window = CatOverlayWindow(cfg)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())

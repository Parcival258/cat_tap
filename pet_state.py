"""Fluid spring-based animation and interaction state machine inspired by LittleOne."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field


def _spring_step(
    value: float,
    velocity: float,
    target: float,
    stiffness: float,
    damping: float,
    dt: float,
) -> tuple[float, float]:
    """Advance a 1D damped spring smoothly (semi-implicit Euler)."""
    force = (target - value) * stiffness - velocity * damping
    velocity += force * dt
    value += velocity * dt
    return value, velocity


@dataclass
class PetState:
    """Holds all live animation state updated smoothly at high frame rate."""

    mouse_sensitivity: float = 1.0
    privacy_mode: bool = False

    # Mouse tracking with second-order spring smoothing
    mouse_target_x: float = 0.0
    mouse_target_y: float = 0.0
    mouse_x: float = 0.0
    mouse_y: float = 0.0
    _mouse_vx: float = 0.0
    _mouse_vy: float = 0.0

    left_button_down: bool = False
    right_button_down: bool = False
    mouse_click_pulse: float = 0.0
    mouse_active_timer: float = 0.0
    mouse_hold_timer: float = 0.0
    scroll_phase: float = 0.0
    scroll_pulse: float = 0.0

    # Cursor proximity [0..1] to the cat window (dilates pupils when close)
    cursor_proximity: float = 0.0
    pupil_roundness: float = 0.0

    # Smooth per-keycap depression [0..1]
    pressed_keys: set[str] = field(default_factory=set)
    key_levels: dict[str, float] = field(default_factory=dict)

    # Right keyboard paw spring animation
    paw_target_x: float = 0.68
    paw_target_y: float = 0.45
    paw_x: float = 0.68
    paw_y: float = 0.45
    _paw_vx: float = 0.0
    _paw_vy: float = 0.0
    paw_press: float = 0.0
    paw_tap_timer: float = 0.0
    paw_travel_arc: float = 0.0

    # Left paw spring animation (resting behind kb <-> raised poise <-> mouse <-> left kb)
    left_mouse_blend: float = 0.0  # 0.0 = resting/poised, 1.0 = holding mouse
    left_paw_blend: float = 0.0    # 0.0 = not typing on kb, 1.0 = typing on kb
    right_kb_blend: float = 0.0    # 0.0 = resting/poised, 1.0 = typing on kb
    paws_raised_blend: float = 0.0 # 0.0 = down behind kb, 1.0 = curled up on chest
    typing_poise_timer: float = 0.0
    left_paw_target_x: float = 0.28
    left_paw_target_y: float = 0.48
    left_paw_x: float = 0.28
    left_paw_y: float = 0.48
    _lpaw_vx: float = 0.0
    _lpaw_vy: float = 0.0
    left_paw_press: float = 0.0
    left_paw_tap_timer: float = 0.0
    left_paw_travel_arc: float = 0.0

    typing_activity: float = 0.0

    # Secondary head follow-through motion
    head_sway_x: float = 0.0
    head_sway_y: float = 0.0
    _head_vx: float = 0.0
    _head_vy: float = 0.0

    # Floating keycap indicator (e.g. "S")
    badge_label: str = ""
    badge_ttl: float = 0.0
    badge_pop: float = 0.0

    # Moods: active -> daydream -> sleep, plus patting & wake-up shake
    idle_seconds: float = 0.0
    mood: str = "active"
    sleep_blend: float = 0.0
    daydream_blend: float = 0.0
    wake_shake_timer: float = 0.0
    zzz_phase: float = 0.0

    is_patting: bool = False
    pat_amount: float = 0.0
    pat_lean_x: float = 0.0
    heart_phase: float = 0.0

    # Expressive idle & micro-gesture animations
    elapsed: float = 0.0
    tail_phase: float = 0.0
    blink_timer: float = 3.0
    blink_amount: float = 0.0
    ear_twitch: float = 0.0
    ear_flick_l: float = 0.0
    ear_flick_r: float = 0.0
    gesture_timer: float = 3.2
    head_turn: float = 0.0
    head_turn_target: float = 0.0
    head_tilt: float = 0.0
    head_tilt_target: float = 0.0
    head_gesture_ttl: float = 0.0
    idle_poise_ttl: float = 0.0

    def _wake_up(self) -> None:
        if self.sleep_blend > 0.35 or self.mood == "sleep":
            self.wake_shake_timer = 0.40
        self.idle_seconds = 0.0
        self.mood = "active"

    def on_mouse_move(self, norm_x: float, norm_y: float) -> None:
        """Update mouse target from normalized screen coordinates in [-1, 1]."""
        sens = max(0.4, min(3.0, float(self.mouse_sensitivity)))
        self.mouse_target_x = max(-1.0, min(1.0, norm_x * sens))
        self.mouse_target_y = max(-1.0, min(1.0, norm_y * sens))
        self.mouse_active_timer = 0.45
        self.mouse_hold_timer = 1.4
        self._wake_up()

    def on_mouse_button(self, button_name: str, pressed: bool) -> bool:
        """Record mouse button press/release; returns True on fresh press."""
        if button_name == "left":
            self.left_button_down = pressed
        elif button_name == "right":
            self.right_button_down = pressed
        if pressed:
            self.mouse_click_pulse = 1.0
            self.mouse_active_timer = 0.45
            self.mouse_hold_timer = 1.6
            self.ear_twitch = max(self.ear_twitch, 0.65)
            self._wake_up()
            return True
        return False

    def on_mouse_scroll(self, delta: float = 1.0) -> None:
        """Flick the little mouse wheel when the user scrolls."""
        self.mouse_click_pulse = max(self.mouse_click_pulse, 0.35)
        self.mouse_active_timer = 0.4
        self.mouse_hold_timer = 1.4
        self.scroll_pulse = 1.0
        self.scroll_phase += (1.0 if delta >= 0 else -1.0) * 1.6
        self._wake_up()

    def on_key_press(self, key_id: str, label: str, norm_x: float, norm_y: float) -> bool:
        """Trigger smooth spring paw strike, key lighting, and badge; True on new press."""
        self._wake_up()
        is_left_zone = norm_x < 0.46

        if self.privacy_mode:
            is_new_press = True
            target_x = 0.28 if is_left_zone else 0.70
            target_y = 0.50
            synthetic_id = f"__priv_{'l' if is_left_zone else 'r'}"
            self.pressed_keys.add(synthetic_id)
        else:
            is_new_press = key_id not in self.pressed_keys
            self.pressed_keys.add(key_id)
            target_x = max(0.05, min(0.95, norm_x))
            target_y = max(0.08, min(0.92, norm_y))

        use_left_paw = is_left_zone and self.mouse_hold_timer <= 0.0
        if use_left_paw:
            dist = math.hypot(target_x - self.left_paw_x, target_y - self.left_paw_y)
            self.left_paw_travel_arc = min(1.0, dist * 2.5)
            self.left_paw_target_x = target_x
            self.left_paw_target_y = target_y
            self.left_paw_tap_timer = 0.12
        else:
            dist = math.hypot(target_x - self.paw_x, target_y - self.paw_y)
            self.paw_travel_arc = min(1.0, dist * 2.5)
            self.paw_target_x = target_x
            self.paw_target_y = target_y
            self.paw_tap_timer = 0.12

        self.typing_activity = 1.0
        self.typing_poise_timer = 2.6
        if is_new_press and not self.privacy_mode:
            self.badge_label = label
            self.badge_ttl = 1.35
            self.badge_pop = 1.0
            self.ear_twitch = max(self.ear_twitch, 0.42)
        elif self.privacy_mode:
            self.badge_label = ""
            self.badge_ttl = 0.0
        return is_new_press

    def on_key_release(self, key_id: str) -> None:
        """Release a held key."""
        if self.privacy_mode:
            self.pressed_keys.discard("__priv_l")
            self.pressed_keys.discard("__priv_r")
        else:
            self.pressed_keys.discard(key_id)

    def set_patting(self, active: bool, lean_x: float = 0.0) -> None:
        """Set head-patting state from cursor interaction on the cat's head."""
        self.is_patting = active
        if active:
            self.pat_lean_x = max(-1.0, min(1.0, lean_x))
            self._wake_up()

    def step(self, dt: float) -> None:
        """Advance all animation springs, moods, and timers by dt seconds."""
        dt = max(0.001, min(0.04, dt))
        # Sub-step spring physics when dt > 0.012 for rock-solid stability
        substeps = 2 if dt > 0.012 else 1
        sub_dt = dt / substeps

        for _ in range(substeps):
            self.mouse_x, self._mouse_vx = _spring_step(
                self.mouse_x, self._mouse_vx, self.mouse_target_x, 220.0, 26.0, sub_dt
            )
            self.paw_x, self._paw_vx = _spring_step(
                self.paw_x, self._paw_vx, self.paw_target_x, 340.0, 32.0, sub_dt
            )
            self.paw_y, self._paw_vy = _spring_step(
                self.paw_y, self._paw_vy, self.paw_target_y, 340.0, 32.0, sub_dt
            )
            self.left_paw_x, self._lpaw_vx = _spring_step(
                self.left_paw_x, self._lpaw_vx, self.left_paw_target_x, 340.0, 32.0, sub_dt
            )
            self.left_paw_y, self._lpaw_vy = _spring_step(
                self.left_paw_y, self._lpaw_vy, self.left_paw_target_y, 340.0, 32.0, sub_dt
            )

            head_target_x = self.mouse_x * 0.65 + (self.paw_x - 0.5) * 0.7
            head_target_y = self.mouse_y * 0.5 + max(self.paw_press, self.left_paw_press) * 0.65
            self.head_sway_x, self._head_vx = _spring_step(
                self.head_sway_x, self._head_vx, head_target_x, 120.0, 18.0, sub_dt
            )
            self.head_sway_y, self._head_vy = _spring_step(
                self.head_sway_y, self._head_vy, head_target_y, 120.0, 18.0, sub_dt
            )

        self.mouse_y += (self.mouse_target_y - self.mouse_y) * (1.0 - math.exp(-18.0 * dt))
        self.elapsed += dt
        self.mouse_hold_timer = max(0.0, self.mouse_hold_timer - dt)

        # Smooth transitions between idle-resting behind keyboard, mouse, and typing
        want_mouse = 1.0 if self.mouse_hold_timer > 0.0 else 0.0
        m_speed = 16.0 if want_mouse > self.left_mouse_blend else 5.0
        self.left_mouse_blend += (want_mouse - self.left_mouse_blend) * (1.0 - math.exp(-m_speed * dt))

        want_left_kb = (
            1.0
            if (self.mouse_hold_timer <= 0.0 and (self.left_paw_tap_timer > 0.0 or self.typing_activity > 0.15))
            else 0.0
        )
        blend_speed = 16.0 if want_left_kb > self.left_paw_blend else 8.0
        self.left_paw_blend += (want_left_kb - self.left_paw_blend) * (1.0 - math.exp(-blend_speed * dt))

        want_right_kb = 1.0 if (self.paw_tap_timer > 0.0 or (self.pressed_keys and self.left_paw_blend < 0.2)) else 0.0
        r_speed = 18.0 if want_right_kb > self.right_kb_blend else 6.0
        self.right_kb_blend += (want_right_kb - self.right_kb_blend) * (1.0 - math.exp(-r_speed * dt))

        # Keep paws raised on chest between keystrokes or during brief attentive pauses
        self.typing_poise_timer = max(0.0, self.typing_poise_timer - dt)
        self.idle_poise_ttl = max(0.0, self.idle_poise_ttl - dt)
        want_raised = 1.0 if ((self.typing_poise_timer > 0.0 or self.idle_poise_ttl > 0.0) and self.sleep_blend < 0.3) else 0.0
        raised_speed = 11.0 if want_raised > self.paws_raised_blend else 5.5
        self.paws_raised_blend += (want_raised - self.paws_raised_blend) * (1.0 - math.exp(-raised_speed * dt))

        # Left paw press & travel arc
        self.left_paw_tap_timer = max(0.0, self.left_paw_tap_timer - dt)
        l_target_press = 1.0 if self.left_paw_tap_timer > 0.0 else 0.0
        l_speed = 42.0 if l_target_press > self.left_paw_press else 15.0
        self.left_paw_press += (l_target_press - self.left_paw_press) * (1.0 - math.exp(-l_speed * dt))
        self.left_paw_travel_arc = max(0.0, self.left_paw_travel_arc - dt * 6.5)

        # Right paw press & travel arc
        self.paw_tap_timer = max(0.0, self.paw_tap_timer - dt)
        target_press = 1.0 if (self.pressed_keys or self.paw_tap_timer > 0.0) else 0.0
        press_speed = 42.0 if target_press > self.paw_press else 15.0
        self.paw_press += (target_press - self.paw_press) * (1.0 - math.exp(-press_speed * dt))
        self.paw_travel_arc = max(0.0, self.paw_travel_arc - dt * 6.5)

        # Smooth per-key depression levels
        active_keys = set(self.pressed_keys) | set(self.key_levels.keys())
        for k in active_keys:
            target_k = 1.0 if k in self.pressed_keys else 0.0
            cur_k = self.key_levels.get(k, 0.0)
            k_speed = 48.0 if target_k > cur_k else 20.0
            new_k = cur_k + (target_k - cur_k) * (1.0 - math.exp(-k_speed * dt))
            if target_k == 0.0 and new_k < 0.01:
                self.key_levels.pop(k, None)
            else:
                self.key_levels[k] = new_k

        # Activity & scroll decay
        self.mouse_click_pulse = max(0.0, self.mouse_click_pulse - dt * 5.0)
        self.mouse_active_timer = max(0.0, self.mouse_active_timer - dt)
        self.scroll_pulse = max(0.0, self.scroll_pulse - dt * 4.5)
        self.typing_activity = max(0.0, self.typing_activity - dt * 1.4)
        self.ear_twitch = max(0.0, self.ear_twitch - dt * 4.5)
        self.ear_flick_l = max(0.0, self.ear_flick_l - dt * 6.0)
        self.ear_flick_r = max(0.0, self.ear_flick_r - dt * 6.0)
        self.wake_shake_timer = max(0.0, self.wake_shake_timer - dt)

        # Occasional natural micro-gestures: curious head turn/tilt, ear flicks, raised paws
        self.gesture_timer -= dt
        if self.gesture_timer <= 0.0:
            self.gesture_timer = random.uniform(2.6, 5.8)
            if self.sleep_blend < 0.25 and not self.is_patting:
                roll = random.random()
                if roll < 0.42:
                    self.head_turn_target = random.uniform(-1.0, 1.0)
                    self.head_tilt_target = random.uniform(-7.5, 7.5)
                    self.head_gesture_ttl = random.uniform(1.1, 2.2)
                elif roll < 0.68:
                    self.ear_flick_l = 1.0
                elif roll < 0.90:
                    self.ear_flick_r = 1.0
                else:
                    self.ear_flick_l = 1.0
                    self.ear_flick_r = 1.0
                    self.idle_poise_ttl = random.uniform(1.4, 2.4)

        if self.head_gesture_ttl > 0.0:
            self.head_gesture_ttl = max(0.0, self.head_gesture_ttl - dt)
        else:
            self.head_turn_target = 0.0
            self.head_tilt_target = 0.0

        self.head_turn += (self.head_turn_target - self.head_turn) * (1.0 - math.exp(-6.5 * dt))
        self.head_tilt += (self.head_tilt_target - self.head_tilt) * (1.0 - math.exp(-6.5 * dt))

        # Pupil dilation when pointer is close
        self.pupil_roundness += (self.cursor_proximity - self.pupil_roundness) * (1.0 - math.exp(-9.0 * dt))

        # Head patting blend
        target_pat = 1.0 if self.is_patting else 0.0
        self.pat_amount += (target_pat - self.pat_amount) * (1.0 - math.exp(-10.0 * dt))
        if self.pat_amount > 0.05:
            self.heart_phase += dt * 2.2
        else:
            self.pat_lean_x *= math.exp(-6.0 * dt)

        # Idle -> Daydream -> Sleep state progression
        if not self.pressed_keys and not self.left_button_down and not self.is_patting:
            self.idle_seconds += dt
        if self.idle_seconds >= 25.0:
            self.mood = "sleep"
        elif self.idle_seconds >= 10.0:
            self.mood = "daydream"
        else:
            self.mood = "active"

        target_sleep = 1.0 if self.mood == "sleep" else 0.0
        target_daydream = 1.0 if self.mood == "daydream" else 0.0
        self.sleep_blend += (target_sleep - self.sleep_blend) * (1.0 - math.exp(-2.8 * dt))
        self.daydream_blend += (target_daydream - self.daydream_blend) * (1.0 - math.exp(-3.0 * dt))
        if self.sleep_blend > 0.25:
            self.zzz_phase += dt * 1.35

        # Floating keycap badge lifetime and pop animation
        if self.badge_ttl > 0.0:
            self.badge_ttl = max(0.0, self.badge_ttl - dt)
        self.badge_pop = max(0.0, self.badge_pop - dt * 6.5)

        # Tail sway
        activity_boost = 1.0 + 1.1 * max(self.typing_activity, 1.0 if self.mouse_active_timer > 0 else 0.0)
        tail_speed = 2.2 * activity_boost * (1.0 - 0.75 * self.sleep_blend)
        self.tail_phase += dt * tail_speed

        # Natural blinking
        self.blink_timer -= dt
        if self.blink_timer <= 0.0:
            self.blink_timer = random.uniform(2.6, 5.8)
        if self.blink_timer < 0.16:
            progress = 1.0 - (self.blink_timer / 0.16)
            self.blink_amount = math.sin(progress * math.pi)
        else:
            self.blink_amount = 0.0

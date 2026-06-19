"""Deteccion de swipes (gestos dinamicos direccionales).

Guarda la posicion de un punto de referencia (p. ej. el centro de la palma) en
una ventana temporal y detecta un deslizamiento rapido en una direccion. Dispara
una sola vez por gesto y luego se bloquea un tiempo (cooldown) para no repetir.
"""

from __future__ import annotations

from collections import deque


class SwipeDetector:
    def __init__(
        self,
        min_dist: float,
        min_vel: float,
        cooldown: float,
        window: float,
    ):
        self.min_dist = min_dist
        self.min_vel = min_vel
        self.cooldown = cooldown
        self.window = window
        self._buf: deque[tuple[float, float, float]] = deque()
        self._last_fire = 0.0

    def reset(self) -> None:
        """Limpia la historia (llamar al salir del modo comando)."""
        self._buf.clear()

    def update(self, point: tuple[float, float], now: float) -> str | None:
        """Registra un punto y devuelve 'left'/'right'/'up'/'down' o None.

        `point` son coords normalizadas [0..1]; `now` es time.time().
        """
        x, y = point
        self._buf.append((now, x, y))
        while self._buf and now - self._buf[0][0] > self.window:
            self._buf.popleft()

        if now - self._last_fire < self.cooldown:
            return None
        if len(self._buf) < 3:
            return None

        t0, x0, y0 = self._buf[0]
        dt = now - t0
        if dt <= 1e-3:
            return None

        dx, dy = x - x0, y - y0
        adx, ady = abs(dx), abs(dy)

        # Horizontal: dominante sobre la vertical, rapido y con recorrido suficiente.
        if adx > self.min_dist and adx > 1.5 * ady and adx / dt > self.min_vel:
            self._fire(now)
            return "right" if dx > 0 else "left"
        if ady > self.min_dist and ady > 1.5 * adx and ady / dt > self.min_vel:
            self._fire(now)
            return "down" if dy > 0 else "up"
        return None

    def _fire(self, now: float) -> None:
        self._last_fire = now
        self._buf.clear()

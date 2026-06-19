"""Movimiento del cursor: traduce la posicion de la mano a ordenes de ydotool.

Soporta dos modos (ver Config.move_mode):
  - "relative": acumula el desplazamiento de la mano entre frames y lo envia
    como movimiento relativo. Robusto con cualquier numero de monitores.
  - "absolute": mapea la posicion de la mano a un pixel exacto de la pantalla.
"""

from __future__ import annotations

from .config import Config
from .controller import Controller


def map_to_screen(
    nx: float, ny: float, cfg: Config, sw: int, sh: int
) -> tuple[int, int]:
    """Mapea coords normalizadas de la region activa a pixeles de pantalla."""
    m = cfg.active_margin
    span = max(1e-6, 1.0 - 2 * m)
    x = min(max((nx - m) / span, 0.0), 1.0)
    y = min(max((ny - m) / span, 0.0), 1.0)
    return int(x * sw), int(y * sh)


class CursorMover:
    def __init__(self, controller: Controller, cfg: Config, sw: int, sh: int):
        self.c = controller
        self.cfg = cfg
        self.sw = sw
        self.sh = sh
        self._smooth: tuple[float, float] | None = None
        self._acc_x = 0.0
        self._acc_y = 0.0

    def reset(self) -> None:
        """Reinicia el estado (llamar al perder la mano) para evitar saltos."""
        self._smooth = None
        self._acc_x = self._acc_y = 0.0

    def _apply_smoothing(self, p: tuple[float, float]) -> tuple[float, float] | None:
        """Suaviza la posicion normalizada. Devuelve la anterior (o None si es la 1a)."""
        if self._smooth is None:
            self._smooth = p
            return None
        prev = self._smooth
        a = 1.0 / self.cfg.smoothing
        self._smooth = (prev[0] + (p[0] - prev[0]) * a, prev[1] + (p[1] - prev[1]) * a)
        return prev

    def update(self, cursor_norm: tuple[float, float]) -> None:
        prev = self._apply_smoothing(cursor_norm)
        assert self._smooth is not None

        if self.cfg.move_mode == "absolute":
            x, y = map_to_screen(self._smooth[0], self._smooth[1], self.cfg, self.sw, self.sh)
            self.c.move_to(x, y)
            return

        # Modo relativo: desplazamiento desde la posicion suavizada anterior.
        if prev is None:
            return  # primer frame con la mano: no mover, solo fijar referencia
        self._acc_x += (self._smooth[0] - prev[0]) * self.sw * self.cfg.relative_gain
        self._acc_y += (self._smooth[1] - prev[1]) * self.sh * self.cfg.relative_gain
        dx, dy = int(self._acc_x), int(self._acc_y)
        self._acc_x -= dx
        self._acc_y -= dy
        if dx or dy:
            self.c.move_relative(dx, dy)

"""Clasificacion de la pose de la mano (que dedos estan extendidos).

Sirve para separar modos: p. ej. 'point' = mover cursor, 'open' = comandos.

La deteccion es invariante a la orientacion: un dedo esta extendido si su yema
esta MAS LEJOS de la muneca que su articulacion media (al cerrarse, la yema se
acerca a la palma). El pulgar se mide por separado (se mueve de lado).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .hand_tracker import HandLandmarks, INDEX_MCP, WRIST

# (mcp, pip, tip) por dedo
_FINGERS = {
    "index": (5, 6, 8),
    "middle": (9, 10, 12),
    "ring": (13, 14, 16),
    "pinky": (17, 18, 20),
}
_THUMB_TIP = 4


def _d(a: tuple[float, float], b: tuple[float, float]) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


@dataclass
class Pose:
    fingers: dict[str, bool]  # incluye la clave 'thumb'
    name: str  # 'fist' | 'point' | 'open' | 'other'

    @property
    def count(self) -> int:
        """Numero de dedos (sin contar el pulgar) extendidos."""
        return sum(v for k, v in self.fingers.items() if k != "thumb" and v)


# Umbral del pulgar: fraccion del tamano de la mano para considerarlo extendido.
_THUMB_RATIO = 0.7


def classify(hand: HandLandmarks) -> Pose:
    wrist = hand[WRIST]
    fingers: dict[str, bool] = {}
    for name, (_mcp, pip, tip) in _FINGERS.items():
        fingers[name] = _d(hand[tip], wrist) > _d(hand[pip], wrist)

    # Pulgar: extendido si la yema se aleja del nudillo del indice.
    scale = _d(wrist, hand[INDEX_MCP]) or 1e-6
    fingers["thumb"] = _d(hand[_THUMB_TIP], hand[INDEX_MCP]) > _THUMB_RATIO * scale

    count = sum(v for k, v in fingers.items() if k != "thumb" and v)
    if count == 0:
        name = "fist"
    elif count == 1 and fingers["index"]:
        name = "point"
    elif count == 2 and fingers["index"] and fingers["middle"]:
        name = "peace"
    elif count >= 4:
        name = "open"
    else:
        name = "other"

    return Pose(fingers=fingers, name=name)

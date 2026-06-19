"""Logica de gestos: convierte landmarks en acciones."""

from __future__ import annotations

import math
from dataclasses import dataclass

from .hand_tracker import (
    HandLandmarks,
    INDEX_MCP,
    INDEX_TIP,
    MIDDLE_TIP,
    THUMB_TIP,
    WRIST,
)


def _dist(a: tuple[float, float], b: tuple[float, float]) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


@dataclass
class GestureState:
    cursor_norm: tuple[float, float]  # posicion del dedo indice (x, y) en [0..1]
    left_pinch: bool
    right_pinch: bool
    hand_scale: float  # tamano de referencia de la mano (para depurar)


def detect(hand: HandLandmarks) -> GestureState:
    """Extrae el estado de gestos de una mano.

    El "pellizco" se normaliza dividiendo por el tamano de la mano
    (muneca -> nudillo del indice) para que funcione cerca o lejos de la camara.
    """
    cursor = hand[INDEX_TIP]

    # Escala de referencia de la mano (invariante a la distancia a la camara).
    hand_scale = _dist(hand[WRIST], hand[INDEX_MCP]) or 1e-6

    left_pinch_ratio = _dist(hand[THUMB_TIP], hand[INDEX_TIP]) / hand_scale
    right_pinch_ratio = _dist(hand[THUMB_TIP], hand[MIDDLE_TIP]) / hand_scale

    return GestureState(
        cursor_norm=cursor,
        left_pinch=left_pinch_ratio < _PINCH,
        right_pinch=right_pinch_ratio < _PINCH,
        hand_scale=hand_scale,
    )


# Se inyecta desde la app al iniciar (ver app.configure_gestures).
_PINCH = 0.35


def configure(pinch_threshold: float) -> None:
    global _PINCH
    _PINCH = pinch_threshold

"""Deteccion de manos con MediaPipe Tasks API (HandLandmarker).

La API legacy `mp.solutions.hands` fue eliminada en mediapipe 0.10.35, asi que
usamos `mediapipe.tasks.vision.HandLandmarker` en modo VIDEO (sincrono).
Devuelve los 21 landmarks normalizados [0..1].
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import cv2
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision

# Indices utiles de landmarks (segun MediaPipe Hands)
WRIST = 0
THUMB_TIP = 4
INDEX_MCP = 5
INDEX_TIP = 8
MIDDLE_TIP = 12

# Conexiones entre landmarks para dibujar el esqueleto de la mano.
_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),          # pulgar
    (0, 5), (5, 6), (6, 7), (7, 8),          # indice
    (5, 9), (9, 10), (10, 11), (11, 12),     # medio
    (9, 13), (13, 14), (14, 15), (15, 16),   # anular
    (13, 17), (17, 18), (18, 19), (19, 20),  # menique
    (0, 17),                                  # palma
]

_MODEL = Path(__file__).resolve().parents[2] / "models" / "hand_landmarker.task"


@dataclass
class HandLandmarks:
    """Landmarks de una mano. Cada punto es (x, y) normalizado en [0..1]."""

    points: list[tuple[float, float]]

    def __getitem__(self, idx: int) -> tuple[float, float]:
        return self.points[idx]


class HandTracker:
    def __init__(self, max_hands: int, det_conf: float, track_conf: float):
        if not _MODEL.exists():
            raise FileNotFoundError(
                f"No se encontro el modelo en {_MODEL}. "
                "Descargalo (ver README) antes de ejecutar."
            )
        options = vision.HandLandmarkerOptions(
            base_options=mp_python.BaseOptions(model_asset_path=str(_MODEL)),
            running_mode=vision.RunningMode.VIDEO,
            num_hands=max_hands,
            min_hand_detection_confidence=det_conf,
            min_hand_presence_confidence=det_conf,
            min_tracking_confidence=track_conf,
        )
        self.landmarker = vision.HandLandmarker.create_from_options(options)
        self._ts = 0

    def process(self, frame_bgr) -> HandLandmarks | None:
        """Procesa un frame BGR y devuelve la primera mano detectada o None."""
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        self._ts += 1
        result = self.landmarker.detect_for_video(mp_image, self._ts)
        if not result.hand_landmarks:
            return None
        hand = result.hand_landmarks[0]
        points = [(lm.x, lm.y) for lm in hand]
        return HandLandmarks(points=points)

    @staticmethod
    def draw(frame_bgr, hand: HandLandmarks):
        h, w = frame_bgr.shape[:2]
        px = [(int(x * w), int(y * h)) for x, y in hand.points]
        for a, b in _CONNECTIONS:
            cv2.line(frame_bgr, px[a], px[b], (0, 255, 0), 2)
        for p in px:
            cv2.circle(frame_bgr, p, 4, (0, 0, 255), -1)

    def close(self):
        self.landmarker.close()

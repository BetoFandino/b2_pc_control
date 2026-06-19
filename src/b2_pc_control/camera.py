"""Captura de video con OpenCV.

La captura corre en un HILO aparte que siempre guarda el frame mas reciente.
Asi el bucle principal nunca procesa frames viejos en cola (menos latencia) ni
se bloquea esperando a la camara. Util sobre todo con camaras lentas (p. ej.
15 FPS), donde la cola de frames es la mayor fuente de retardo percibido.
"""

from __future__ import annotations

import threading

import cv2


class Camera:
    def __init__(self, index: int, width: int, height: int, flip: bool = True):
        self.flip = flip
        self.cap = cv2.VideoCapture(index)
        if not self.cap.isOpened():
            raise RuntimeError(
                f"No se pudo abrir la camara {index}. "
                f"Verifica /dev/video{index} y los permisos del grupo 'video'."
            )
        # MJPG suele dar mas FPS que el YUYV crudo; buffer minimo = menos latencia.
        self.cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        ok, frame = self.cap.read()
        if not ok:
            self.cap.release()
            raise RuntimeError(f"La camara {index} no entrega frames.")

        self._lock = threading.Lock()
        self._frame = self._prep(frame)
        self._new = threading.Event()
        self._new.set()
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def _prep(self, frame):
        return cv2.flip(frame, 1) if self.flip else frame

    def _loop(self):
        while self._running:
            ok, frame = self.cap.read()
            if not ok:
                continue
            f = self._prep(frame)
            with self._lock:
                self._frame = f
            self._new.set()

    def read(self, timeout: float = 1.0):
        """Devuelve el frame mas reciente; espera hasta que haya uno nuevo.

        Devuelve None si no llega ningun frame nuevo en `timeout` segundos.
        """
        if not self._new.wait(timeout):
            return None
        with self._lock:
            self._new.clear()
            return self._frame.copy()

    def release(self):
        self._running = False
        self._thread.join(timeout=1.0)
        self.cap.release()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.release()

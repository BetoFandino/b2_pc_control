"""Deteccion de la resolucion de pantalla.

En GNOME/Wayland no hay un CLI universal, asi que probamos varias fuentes
y caemos a un valor por defecto si todo falla.
"""

from __future__ import annotations

import re
import subprocess


def _try_xrandr() -> tuple[int, int] | None:
    # Funciona via XWayland en GNOME.
    try:
        out = subprocess.run(
            ["xrandr"], capture_output=True, text=True, timeout=2
        ).stdout
    except (FileNotFoundError, subprocess.SubprocessError):
        return None
    m = re.search(r"current\s+(\d+)\s*x\s*(\d+)", out)
    if m:
        return int(m.group(1)), int(m.group(2))
    return None


def detect(fallback: tuple[int, int]) -> tuple[int, int]:
    for source in (_try_xrandr,):
        res = source()
        if res:
            return res
    return fallback

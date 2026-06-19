"""Acciones de alto nivel del SO mapeadas desde gestos.

Traduce un evento de gesto (pose de comando + direccion del swipe) a una accion
concreta de GNOME. Aqui se centraliza el mapeo para reasignar gestos sin tocar
el resto del codigo.

Mapeo actual:
  Mano abierta ('open'):  <-/-> cambiar ventana ;  arriba/abajo volumen +/-
  Sena de paz ('peace'):  <-/-> mover ventana al monitor izq/der
"""

from __future__ import annotations

from .controller import Controller

# Codigos de tecla del kernel (linux/input-event-codes.h)
KEY_LEFTSHIFT = 42
KEY_LEFTALT = 56
KEY_LEFTMETA = 125  # tecla Super / Windows
KEY_TAB = 15
KEY_LEFT = 105
KEY_RIGHT = 106

# Sink de audio por defecto (PipeWire) y paso de volumen.
_SINK = "@DEFAULT_AUDIO_SINK@"
_VOL_STEP = "5%"


def switch_window_next(c: Controller) -> None:
    """Alt+Tab: ir a la siguiente ventana."""
    c.key_combo(KEY_LEFTALT, KEY_TAB)


def switch_window_prev(c: Controller) -> None:
    """Alt+Shift+Tab: ir a la ventana anterior."""
    c.key_combo(KEY_LEFTALT, KEY_LEFTSHIFT, KEY_TAB)


def move_window_left(c: Controller) -> None:
    """Super+Shift+Left: mover la ventana al monitor de la izquierda."""
    c.key_combo(KEY_LEFTMETA, KEY_LEFTSHIFT, KEY_LEFT)


def move_window_right(c: Controller) -> None:
    """Super+Shift+Right: mover la ventana al monitor de la derecha."""
    c.key_combo(KEY_LEFTMETA, KEY_LEFTSHIFT, KEY_RIGHT)


def volume_up(c: Controller) -> None:
    c.run_command(["wpctl", "set-volume", "-l", "1.0", _SINK, f"{_VOL_STEP}+"])


def volume_down(c: Controller) -> None:
    c.run_command(["wpctl", "set-volume", _SINK, f"{_VOL_STEP}-"])


def dispatch(c: Controller, cmd_pose: str, direction: str) -> str:
    """Ejecuta la accion segun la pose de comando y la direccion del swipe.

    Devuelve una etiqueta legible, o "" si la combinacion no tiene accion.
    """
    if cmd_pose == "open":
        if direction == "right":
            switch_window_next(c)
            return "ventana siguiente"
        if direction == "left":
            switch_window_prev(c)
            return "ventana anterior"
        if direction == "up":
            volume_up(c)
            return "volumen +"
        if direction == "down":
            volume_down(c)
            return "volumen -"
    elif cmd_pose == "peace":
        if direction == "left":
            move_window_left(c)
            return "ventana -> monitor izq"
        if direction == "right":
            move_window_right(c)
            return "ventana -> monitor der"
    return ""

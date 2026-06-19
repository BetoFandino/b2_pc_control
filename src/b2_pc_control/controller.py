"""Capa de interaccion con el sistema operativo via ydotool.

ydotool inyecta eventos a nivel de /dev/uinput, por lo que funciona en
Wayland (GNOME, Hyprland, etc.) a diferencia de pyautogui.

Requisitos del demonio (ydotoold) para que el control funcione:
  - Si tu sesion ya tiene acceso a /dev/uinput (ACL de logind), NO necesitas
    sudo; arrancalo como tu usuario para que el socket sea tuyo:
      ydotoold -p /run/user/$(id -u)/.ydotool_socket &
  - NO uses --touch-on: en algunos kernels la creacion del dispositivo
    EV_ABS falla y el demonio sale con rc=2.

Botones de `ydotool click`:
    0xC0 = clic izquierdo (press+release)
    0xC1 = clic derecho
    0xC2 = clic central
"""

from __future__ import annotations

import os
import shutil
import subprocess

LEFT = "0xC0"
RIGHT = "0xC1"
MIDDLE = "0xC2"


def _resolve_socket() -> str | None:
    """Devuelve la ruta del socket de ydotoold, o None si no se encuentra."""
    env = os.environ.get("YDOTOOL_SOCKET")
    if env and os.path.exists(env):
        return env
    candidates = [
        f"/run/user/{os.getuid()}/.ydotool_socket",
        "/tmp/.ydotool_socket",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return None


class Controller:
    def __init__(self, dry_run: bool = True, key_delay_ms: int = 40):
        self.dry_run = dry_run
        self.key_delay_ms = key_delay_ms
        self.available = shutil.which("ydotool") is not None
        self._error_shown = False
        self._env = dict(os.environ)

        if dry_run:
            return

        if not self.available:
            raise RuntimeError(
                "ydotool no esta instalado. Instalalo con 'sudo apt install ydotool' "
                "y arranca el demonio, o ejecuta en modo dry-run (sin --live)."
            )

        socket = _resolve_socket()
        if socket is None:
            raise RuntimeError(
                "No se encontro el socket de ydotoold. Arranca el demonio:\n"
                "  ydotoold -p /run/user/$(id -u)/.ydotool_socket &"
            )
        self._env["YDOTOOL_SOCKET"] = socket

        ok, msg = self._self_test()
        if not ok:
            raise RuntimeError(
                f"ydotool no puede controlar el cursor: {msg}\n"
                f"Socket: {socket}\n"
                "Revisa que el socket sea de tu usuario (no de root) y que el "
                "demonio (ydotoold) este corriendo."
            )

    def _run(self, args: list[str]) -> tuple[bool, str]:
        if self.dry_run:
            return True, ""
        try:
            subprocess.run(
                ["ydotool", *args],
                check=True,
                capture_output=True,
                env=self._env,
            )
            return True, ""
        except subprocess.CalledProcessError as e:
            err = e.stderr.decode(errors="ignore").strip()
            if not self._error_shown:
                print(f"[ydotool] fallo: {err or e}")
                self._error_shown = True
            return False, err or str(e)

    def _self_test(self) -> tuple[bool, str]:
        """Comprueba la conexion con ydotoold sin mover el cursor (delta 0,0)."""
        return self._run(["mousemove", "-x", "0", "-y", "0"])

    def move_to(self, x: int, y: int) -> None:
        """Mueve el cursor a un pixel absoluto (puede fallar en multi-monitor)."""
        self._run(["mousemove", "--absolute", "-x", str(x), "-y", str(y)])

    def move_relative(self, dx: int, dy: int) -> None:
        """Desplaza el cursor de forma relativa (tipo trackpad)."""
        self._run(["mousemove", "-x", str(dx), "-y", str(dy)])

    def key_combo(self, *codes: int) -> None:
        """Envia un atajo: presiona las teclas en orden y las suelta al reves.

        `codes` son codigos del kernel (linux/input-event-codes.h), p. ej.
        56=LEFTALT, 15=TAB -> key_combo(56, 15) = Alt+Tab.
        """
        seq = [f"{c}:1" for c in codes] + [f"{c}:0" for c in reversed(codes)]
        self._run(["key", "-d", str(self.key_delay_ms), *seq])

    def run_command(self, args: list[str]) -> None:
        """Ejecuta un comando del sistema (p. ej. wpctl). Respeta dry_run."""
        if self.dry_run:
            return
        try:
            subprocess.run(args, check=True, capture_output=True)
        except (subprocess.CalledProcessError, FileNotFoundError) as e:
            print(f"[cmd] fallo: {' '.join(args)} -> {e}")

    def click(self, button: str = LEFT) -> None:
        self._run(["click", button])

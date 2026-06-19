"""Bucle principal: camara -> manos -> gestos -> control del SO."""

from __future__ import annotations

import argparse
import time

import cv2

from . import actions, gestures, pose, screen
from .camera import Camera
from .config import Config
from .controller import Controller, LEFT, RIGHT
from .cursor import CursorMover
from .hand_tracker import HandTracker
from .swipe import SwipeDetector

# Centro de la palma (nudillo del dedo medio): punto estable para los swipes.
_PALM = 9


def run(cfg: Config) -> None:
    gestures.configure(cfg.pinch_threshold)

    fallback = (cfg.fallback_screen_width, cfg.fallback_screen_height)
    det_w, det_h = screen.detect(fallback)
    sw = cfg.screen_width or det_w
    sh = cfg.screen_height or det_h
    print(f"Resolucion de pantalla destino: {sw}x{sh}")
    print(f"Modo movimiento: {cfg.move_mode}")
    print(f"Control: {'DRY-RUN (sin control real)' if cfg.dry_run else 'ACTIVO'}")

    controller = Controller(dry_run=cfg.dry_run, key_delay_ms=cfg.key_delay_ms)
    tracker = HandTracker(
        cfg.max_num_hands, cfg.detection_confidence, cfg.tracking_confidence
    )
    mover = CursorMover(controller, cfg, sw, sh)
    swiper = SwipeDetector(
        cfg.swipe_min_dist, cfg.swipe_min_vel, cfg.swipe_cooldown, cfg.swipe_window
    )

    last_click = 0.0
    last_right_click = 0.0
    last_swipe_txt = ""
    last_swipe_t = 0.0
    last_cmd_t = 0.0   # ultima vez que se vio una pose de comando (latch)
    cmd_pose = ""      # pose de comando vigente ('open' o 'peace')
    prev_pose = ""     # para imprimir transiciones de pose en modo debug
    prev_t = time.time()

    with Camera(
        cfg.camera_index, cfg.frame_width, cfg.frame_height, cfg.flip_horizontal
    ) as cam:
        while True:
            frame = cam.read()
            if frame is None:
                print("No se recibe frame de la camara; saliendo.")
                break

            hand = tracker.process(frame)
            status = "sin mano"
            pose_txt = ""

            if hand is not None:
                state = gestures.detect(hand)
                p = pose.classify(hand)
                # Dedos extendidos (Pulgar, Indice, Medio, Anular, meNique)
                ini = {"thumb": "P", "index": "I", "middle": "M", "ring": "A", "pinky": "N"}
                up = [ini[k] for k in ini if p.fingers[k]]
                pose_txt = f"pose: {p.name} [{''.join(up) or '-'}]"
                now = time.time()

                if cfg.debug and p.name != prev_pose:
                    print(f"[pose] {prev_pose or '-'} -> {p.name} {pose_txt}")
                    prev_pose = p.name

                # Latch: al ver una pose de comando ('open' o 'peace') se entra
                # en modo comando y se mantiene 'command_hold' segundos aunque la
                # pose parpadee. Se recuerda cual fue la ultima pose de comando.
                if p.name in ("open", "peace"):
                    last_cmd_t = now
                    cmd_pose = p.name
                in_command = (now - last_cmd_t) < cfg.command_hold

                if in_command:
                    # Modo comando: detectar swipes, sin mover el cursor.
                    mover.reset()
                    direction = swiper.update(hand[_PALM], now)
                    if direction:
                        label = actions.dispatch(controller, cmd_pose, direction)
                        last_swipe_txt = f"{cmd_pose} {direction}" + (
                            f" -> {label}" if label else ""
                        )
                        last_swipe_t = now
                        print(f"[swipe] {cmd_pose} {direction} -> {label or '(sin accion)'}")
                    status = f"modo comando ({cmd_pose})"
                elif p.name == "point":
                    # Modo cursor: solo con el dedo indice.
                    swiper.reset()
                    if state.left_pinch or state.right_pinch:
                        # Congelar el cursor mientras se pellizca: el clic cae
                        # donde apuntabas y no salta al soltar.
                        mover.reset()
                        if state.left_pinch and now - last_click > cfg.click_cooldown:
                            controller.click(LEFT)
                            last_click = now
                            status = "CLIC IZQUIERDO"
                        elif state.right_pinch and now - last_right_click > cfg.click_cooldown:
                            controller.click(RIGHT)
                            last_right_click = now
                            status = "CLIC DERECHO"
                        else:
                            status = "pellizco..."
                    else:
                        mover.update(state.cursor_norm)
                        status = "moviendo cursor"
                else:
                    # Puno u otra pose: en espera, sin mover el cursor.
                    swiper.reset()
                    mover.reset()
                    status = f"en espera ({p.name})"

                if cfg.show_window:
                    HandTracker.draw(frame, hand)
            else:
                mover.reset()
                swiper.reset()

            # Mantener visible el ultimo swipe ~1.2s para poder leerlo.
            if last_swipe_txt and time.time() - last_swipe_t < 1.2:
                status = last_swipe_txt

            if cfg.show_window:
                now = time.time()
                fps = 1.0 / max(1e-6, now - prev_t)
                prev_t = now
                _overlay(frame, status, fps, cfg.dry_run, pose_txt)
                cv2.imshow("b2_pc_control  [q para salir]", frame)
                if cv2.waitKey(1) & 0xFF in (ord("q"), 27):
                    break

    tracker.close()
    cv2.destroyAllWindows()


def _overlay(frame, status: str, fps: float, dry_run: bool, pose_txt: str = "") -> None:
    color = (0, 255, 0) if not dry_run else (0, 200, 255)
    cv2.putText(
        frame, f"{status}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2
    )
    if pose_txt:
        cv2.putText(
            frame, pose_txt, (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 200, 0), 2
        )
    cv2.putText(
        frame, f"FPS: {fps:.0f}", (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1
    )
    tag = "DRY-RUN" if dry_run else "CONTROL ACTIVO"
    cv2.putText(
        frame, tag, (10, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Control del PC por gestos de la mano.")
    parser.add_argument(
        "--live",
        action="store_true",
        help="Activa el control real del cursor (requiere ydotool). Por defecto: dry-run.",
    )
    parser.add_argument("--camera", type=int, default=0, help="Indice de la camara.")
    parser.add_argument(
        "--no-window", action="store_true", help="No mostrar la ventana de video."
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Imprime en la terminal los cambios de pose (diagnostico de gestos).",
    )
    args = parser.parse_args()

    cfg = Config(
        camera_index=args.camera,
        dry_run=not args.live,
        show_window=not args.no_window,
        debug=args.debug,
    )
    run(cfg)


if __name__ == "__main__":
    main()

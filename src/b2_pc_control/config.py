"""Configuracion central del proyecto.

Ajusta estos valores para calibrar la sensibilidad sin tocar la logica.
"""

from dataclasses import dataclass


@dataclass
class Config:
    # --- Camara ---
    camera_index: int = 0
    frame_width: int = 640
    frame_height: int = 480
    flip_horizontal: bool = True  # efecto espejo

    # --- Pantalla destino (donde se movera el cursor) ---
    # Si es None se intenta autodetectar; si falla se usa el fallback.
    screen_width: int | None = None
    screen_height: int | None = None
    fallback_screen_width: int = 1920
    fallback_screen_height: int = 1080

    # --- Region activa de la camara ---
    # Margen normalizado [0..0.5] que se recorta en cada borde del frame para
    # mapearlo a toda la pantalla. Asi no necesitas llegar a los bordes reales.
    active_margin: float = 0.15

    # --- Modo de movimiento del cursor ---
    # "relative": mueve segun cuanto desplazas la mano (tipo trackpad). Funciona
    #             con cualquier numero de monitores. RECOMENDADO.
    # "absolute": mapea la posicion de la mano a un pixel exacto. Puede fallar
    #             con multiples monitores (ydotool satura el eje X).
    move_mode: str = "relative"
    # Sensibilidad en modo relativo (mas alto = el cursor viaja mas por gesto).
    relative_gain: float = 1.8

    # --- Suavizado del cursor (1 = sin suavizado/maxima respuesta, mas alto =
    #     mas suave pero con mas retardo). Con camaras lentas, mantenlo bajo. ---
    smoothing: float = 2.0

    # --- Gestos ---
    # Umbral de "pellizco" (distancia dedo-pulgar normalizada al ancho de la mano).
    pinch_threshold: float = 0.35
    # Tiempo minimo entre clics para evitar disparos repetidos (segundos).
    click_cooldown: float = 0.4

    # --- Swipes (modo comando, con la mano abierta) ---
    # Desplazamiento minimo normalizado [0..1] para contar como swipe.
    swipe_min_dist: float = 0.18
    # Velocidad minima (desplazamiento normalizado por segundo).
    swipe_min_vel: float = 0.5
    # Bloqueo tras un swipe para no repetirlo (segundos).
    swipe_cooldown: float = 0.8
    # Ventana de historia para medir el gesto (segundos).
    swipe_window: float = 0.5
    # Tras ver la mano abierta, seguir en "modo comando" este tiempo aunque la
    # pose parpadee (evita perder el gesto cuando MediaPipe falla por el
    # desenfoque de movimiento). Mantiene vivo el historial del swipe.
    command_hold: float = 0.6

    # --- Teclado (ydotool key) ---
    # Retardo entre eventos de tecla en ms. GNOME a veces ignora atajos con
    # modificadores (Alt+Tab) si los eventos llegan demasiado rapido.
    key_delay_ms: int = 40

    # --- MediaPipe ---
    max_num_hands: int = 1
    detection_confidence: float = 0.7
    tracking_confidence: float = 0.6

    # --- Ejecucion ---
    # dry_run=True: NO controla el PC, solo muestra los gestos en pantalla.
    #               Util para probar la deteccion sin ydotool/sudo.
    dry_run: bool = True
    show_window: bool = True
    # debug=True: imprime en la terminal los cambios de pose y el estado del
    # modo comando, para diagnosticar la deteccion de gestos.
    debug: bool = False

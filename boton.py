"""Botón de pausa y LED de estado.

Un toque al botón pausa o reanuda el doblaje (por ejemplo, cuando suena la canción de los
créditos o la niña quiere oír el original). LED encendido = traduciendo; parpadeando = en pausa.
Al pausar o reanudar, el programa lo dice por la bocina ("Pausa." / "Sigo traduciendo.").

En la Raspberry Pi usa los pines de config.PIN_BOTON y config.PIN_LED (propuesta a mecatrónica):
  botón entre GPIO17 (pin 11) y GND (pin 9), sin resistencia: usa la interna de la Pi
  LED en GPIO27 (pin 13) con una resistencia de 330 Ω a GND (pin 14)
En la Mac o Windows no hay botón: Enter en la terminal hace lo mismo, para probar.
"""
import sys
import threading

import config

pausa = threading.Event()   # puesto = en pausa
_boton = _led = None        # se guardan para que Python no los borre


def _mostrar():
    if _led is None:
        return
    if pausa.is_set():
        _led.blink(on_time=0.5, off_time=0.5)
    else:
        _led.on()


def alternar():
    if pausa.is_set():
        pausa.clear()
    else:
        pausa.set()
    _mostrar()


def _escuchar_teclado():
    for _ in sys.stdin:     # cada Enter
        alternar()


def iniciar():
    """Conecta el botón y el LED si los hay. Devuelve cómo se pausa ("" si no se puede)."""
    global _boton, _led
    formas = []
    if config.PIN_BOTON is not None:
        try:
            # gpiozero y lgpio vienen en Raspberry Pi OS (el .venv los ve: instalar_pi.sh)
            from gpiozero import LED, Button
            _boton = Button(config.PIN_BOTON, pull_up=True, bounce_time=0.05)
            _boton.when_pressed = alternar
            if config.PIN_LED is not None:
                _led = LED(config.PIN_LED)
            formas.append(f"el botón (GPIO{config.PIN_BOTON})")
        except Exception as error:   # sin gpiozero, sin permisos, o no es una Pi
            print(f"⚠️  Sin botón de pausa: {error}")
    # Con el arranque automático no hay terminal: ahí stdin no es un teclado
    if sys.stdin is not None and sys.stdin.isatty():
        threading.Thread(target=_escuchar_teclado, daemon=True).start()
        formas.append("Enter en la terminal")
    _mostrar()
    return " o ".join(formas)

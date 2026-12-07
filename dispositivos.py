"""Busca y abre los dispositivos de audio de config.py, igual en la Mac que en la Pi."""
import time

import sounddevice as sd

import config

FRECUENCIA_MODELO = 16000   # la que usan el VAD y el reconocedor


def listar():
    """Todos los dispositivos, para los mensajes de error."""
    return "\n".join(f"   {i}: {d['name']}  (entradas {d['max_input_channels']}, "
                     f"salidas {d['max_output_channels']})"
                     for i, d in enumerate(sd.query_devices()))


def buscar(nombres, canales, evitar=()):
    """El primer dispositivo cuyo nombre contenga alguno de `nombres` (en ese orden),
    que tenga `canales` ("max_input_channels" o "max_output_channels") y cuyo nombre
    no contenga nada de `evitar`."""
    dispositivos = [d for d in sd.query_devices() if d[canales] > 0
                    and not any(e.lower() in d["name"].lower() for e in evitar)]
    for buscado in nombres:
        for d in dispositivos:
            if buscado.lower() in d["name"].lower():
                return d
    return None


def elegir_salida():
    """Devuelve (número, nombre) de la salida para la voz en español. Si no encuentra
    ninguna de config.SALIDAS, usa la del sistema en vez de detener el programa:
    en la Pi no hay nadie frente a una pantalla para ver el error.
    NUNCA elige una de config.EVITAR_SALIDAS (BlackHole, VB-CABLE): si la voz saliera por
    donde escuchamos, el programa traduciría su propia voz."""
    evitar = config.EVITAR_SALIDAS
    d = buscar(config.SALIDAS, "max_output_channels", evitar)
    if d is None:
        d = sd.query_devices(kind="output")
        if any(e.lower() in d["name"].lower() for e in evitar):
            # La salida del sistema es el cable (así se configura en Windows): otra cualquiera
            d = buscar([""], "max_output_channels", evitar)
            if d is None:
                raise RuntimeError(f"No hay ninguna salida de audio fuera de {evitar}:\n{listar()}")
        print(f"⚠️  No encontré ninguna salida de {config.SALIDAS}; uso {d['name']}")
    return d["index"], d["name"]


def abrir_entrada(al_recibir):
    """Abre la entrada (BlackHole en la Mac, el adaptador USB en la Pi) y le pasa a
    al_recibir(hora, audio) cada 0.1 s de audio ya en mono y a 16000 Hz.
    Devuelve (stream, nombre); el stream se usa con `with`."""
    d = buscar(config.ENTRADAS, "max_input_channels")
    if d is None:
        raise RuntimeError(f"No encuentro la entrada de audio {config.ENTRADAS}. "
                           f"Revisa config.py; estos son los dispositivos:\n{listar()}")
    canales = min(2, d["max_input_channels"])   # si es estéreo, juntamos los 2 canales
    # 48000 la aceptan casi todos (y es de 3 en 3 a 16000); si no, 16000 directo
    for frecuencia in (48000, FRECUENCIA_MODELO):
        try:
            sd.check_input_settings(device=d["index"], channels=canales,
                                    samplerate=frecuencia, dtype="float32")
            break
        except Exception:
            continue
    else:
        raise RuntimeError(f"{d['name']} no acepta 48000 ni 16000 Hz")
    paso = frecuencia // FRECUENCIA_MODELO   # 3 o 1

    def al_llegar_audio(indata, frames, tiempo, status):
        mono = indata.mean(axis=1)
        if paso > 1:
            mono = mono[: len(mono) // paso * paso].reshape(-1, paso).mean(axis=1)
        al_recibir(time.monotonic(), mono)

    stream = sd.InputStream(device=d["index"], channels=canales, samplerate=frecuencia,
                            dtype="float32", blocksize=frecuencia // 10,
                            callback=al_llegar_audio)
    return stream, d["name"]


def esperar_entrada(al_recibir, avisar, cada=10):
    """Como abrir_entrada, pero si no encuentra el adaptador de audio no se detiene:
    avisa UNA vez (en la Pi, por la bocina) y vuelve a buscar cada `cada` segundos,
    por si lo conectan después de prender la Pi."""
    avisado = False
    while True:
        try:
            return abrir_entrada(al_recibir)
        except RuntimeError as error:
            if not avisado:
                print(error)
                avisar("No encuentro el adaptador de audio de la tele. Revisa que esté conectado.")
                avisado = True
            time.sleep(cada)
            # PortAudio solo ve los aparatos que había al arrancar: lo reiniciamos para
            # que vea el adaptador si lo acaban de conectar
            sd._terminate()
            sd._initialize()

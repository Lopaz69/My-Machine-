"""Graba lo que entra por BlackHole (o el adaptador USB en la Pi, ver config.py) en un .wav, para probar el traductor siempre con el
mismo audio. Uso: python grabar.py jjk_cap1   → se guarda en grabaciones/jjk_cap1.wav
Dale play al capítulo justo cuando diga "🔴 Grabando", y Ctrl + C cuando termine."""
import os
import queue
import sys
import wave

import numpy as np

from dispositivos import abrir_entrada, FRECUENCIA_MODELO as FRECUENCIA_GUARDADA

nombre = sys.argv[1] if len(sys.argv) > 1 else "grabacion"
carpeta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "grabaciones")
os.makedirs(carpeta, exist_ok=True)
ruta = os.path.join(carpeta, f"{nombre}.wav")
if os.path.exists(ruta):
    # grabaciones/grabacion.wav es el capítulo 1 de JJK de todas las pruebas: no se pisa
    sys.exit(f"❌ Ya existe {ruta}. Usa otro nombre:  python grabar.py <nombre_de_la_serie>")

cola = queue.Queue()


with wave.open(ruta, "wb") as archivo:
    archivo.setnchannels(1)
    archivo.setsampwidth(2)
    archivo.setframerate(FRECUENCIA_GUARDADA)
    segundos = 0.0
    nivel = 0.0        # el sonido más fuerte desde el último aviso
    try:
        # Llega ya en mono y a 16000 Hz
        entrada, nombre_entrada = abrir_entrada(lambda hora, audio: cola.put(audio))
        with entrada:
            print(f"🔴 Grabando {nombre_entrada} en {ruta}  (Ctrl + C para terminar)")
            while True:
                bloque = cola.get()
                archivo.writeframes((np.clip(bloque, -1, 1) * 32767).astype(np.int16).tobytes())
                segundos += len(bloque) / FRECUENCIA_GUARDADA
                nivel = max(nivel, float(np.abs(bloque).max()))
                # Aviso a los 5 s (para darte cuenta pronto si no llega nada) y cada 30 s
                paso = segundos - len(bloque) / FRECUENCIA_GUARDADA
                if (int(segundos) == 5 and int(paso) < 5) or \
                        (int(segundos) % 30 == 0 and int(paso) % 30 != 0):
                    minuto, segundo = divmod(int(segundos), 60)
                    if nivel < 0.001:
                        print(f"   ⚠️  {minuto}:{segundo:02d} grabados, pero NO llega sonido: revisa que la "
                              f"salida de sonido de la Mac incluya BlackHole y que el video esté en play")
                    elif nivel < 0.1:
                        # La de JJK llega a 0.3-0.7; spy_family con 0.01 casi no servía
                        print(f"   ⚠️  {minuto}:{segundo:02d} grabados, pero MUY BAJITO (nivel {nivel:.2f}): "
                              f"sube Crunchyroll al 100 % (para los audífonos, baja solo su volumen "
                              f"en Configuración de Audio MIDI)")
                    else:
                        print(f"   ⏺️  {minuto}:{segundo:02d} grabados  (nivel {nivel:.2f}, bien)")
                    nivel = 0.0
    except KeyboardInterrupt:
        pass

minuto, segundo = divmod(int(segundos), 60)
print(f"\n✅ Listo: {minuto}:{segundo:02d} guardados en {ruta}")

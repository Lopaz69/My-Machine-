"""Mide cuánto tarda cada pieza del traductor con frases reales de una grabación.
Uso: python 15_medir_piezas.py [grabación] [cuántas frases]
     python 15_medir_piezas.py grabaciones/grabacion.wav 30

No usa bocinas ni micrófono, así que corre igual en la Mac, en Docker y en la Raspberry Pi:
es para saber si la Pi alcanza a doblar en vivo y qué traductor le conviene.
El resultado queda en registros/medir_piezas_<fecha>.txt"""
import gc
import os
import platform
import sys
import time
import wave
from datetime import datetime

import ctranslate2
import numpy as np
import sherpa_onnx

import config
import traducir as t   # reconocedor, NLLB, glosario y Piper, igual que la app

GRABACION = sys.argv[1] if len(sys.argv) > 1 else "grabaciones/grabacion.wav"
CUANTAS = int(sys.argv[2]) if len(sys.argv) > 2 else 30
FRECUENCIA = 16000
# Los mismos valores que 8_personajes.py
SEGURIDAD_VOZ, MIN_SILENCIO, MAX_FRASE = 0.6, 0.25, 6
MODELO_HUELLAS = "3dspeaker_speech_campplus_sv_zh_en_16k-common_advanced.onnx"
VOCES = ["es_MX-ald-medium", "es_MX-claude-high"]   # una "medium" y una "high"
NOMBRES_NLLB = {"nllb-600m": "NLLB 600M", "nllb-1.3b": "NLLB 1.3B"}


def frases_de(ruta):
    """Corta la grabación en frases con el VAD (como la app) y devuelve las de 1 s o más."""
    with wave.open(ruta) as f:
        datos = np.frombuffer(f.readframes(f.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    config = sherpa_onnx.VadModelConfig()
    config.silero_vad.model = "silero_vad.onnx"
    config.silero_vad.min_silence_duration = MIN_SILENCIO
    config.silero_vad.min_speech_duration = 0.3
    config.silero_vad.threshold = SEGURIDAD_VOZ
    config.silero_vad.max_speech_duration = MAX_FRASE
    config.sample_rate = FRECUENCIA
    vad = sherpa_onnx.VoiceActivityDetector(config, buffer_size_in_seconds=60)
    frases, ventana = [], config.silero_vad.window_size
    inicio = time.perf_counter()
    for i in range(0, len(datos) - ventana, ventana):
        vad.accept_waveform(datos[i:i + ventana])
        while not vad.empty():
            if len(vad.front.samples) >= FRECUENCIA:
                frases.append(np.array(vad.front.samples, dtype=np.float32))
            vad.pop()
        if len(frases) >= CUANTAS:
            break
    segundos_audio = i / FRECUENCIA
    return frases, (time.perf_counter() - inicio) / segundos_audio


def medir(funcion, *argumentos):
    inicio = time.perf_counter()
    resultado = funcion(*argumentos)
    return resultado, time.perf_counter() - inicio


def main():
    lineas = []

    def decir(texto=""):
        print(texto, flush=True)
        lineas.append(texto)

    decir(f"🖥️  {platform.platform()} · {os.cpu_count()} núcleos · Python {platform.python_version()}")
    decir(f"📼 {GRABACION}, primeras {CUANTAS} frases de 1 s o más\n")

    decir("⏳ Cargando modelos...")
    inicio = time.perf_counter()
    reconocedor = t.cargar_reconocedor()
    extractor = sherpa_onnx.SpeakerEmbeddingExtractor(
        sherpa_onnx.SpeakerEmbeddingExtractorConfig(model=MODELO_HUELLAS, num_threads=2))
    for voz in VOCES:
        t.cargar_voz(voz)
    decir(f"   {time.perf_counter() - inicio:.1f} s\n")

    frases, vad_por_segundo = frases_de(GRABACION)
    # Sin Ollama: en la Pi Gemma 4B es muy lenta (ver 14_comparar_traductor.py)
    tiempos = {"Reconocedor (SenseVoice)": [], "Huella de voz (CAM++)": []}
    duraciones, japoneses = [], []

    for n, muestras in enumerate(frases, 1):
        duraciones.append(len(muestras) / FRECUENCIA)
        japones, s = medir(t.entender, reconocedor, FRECUENCIA, muestras)
        tiempos["Reconocedor (SenseVoice)"].append(s)
        japoneses.append(japones)

        def huella():
            stream = extractor.create_stream()
            stream.accept_waveform(sample_rate=FRECUENCIA, waveform=muestras)
            stream.input_finished()
            return extractor.compute(stream)
        _, s = medir(huella)
        tiempos["Huella de voz (CAM++)"].append(s)
        print(f"\r   reconocedor y huella: frase {n}/{len(frases)}", end="", flush=True)
    print()

    variantes, espanoles = [], []

    def medir_traductor(etiqueta):
        variantes.append(etiqueta)
        tiempos[etiqueta] = []
        for n, japones in enumerate(japoneses, 1):
            texto, s = medir(t.traducir, japones)
            tiempos[etiqueta].append(s)
            if len(espanoles) < len(japoneses):
                espanoles.append(texto)   # el español del primero, para medir las voces
            print(f"\r   {etiqueta}: frase {n}/{len(japoneses)}", end="", flush=True)
        print()

    # beam 2 = compara 2 traducciones (como hasta ahora); beam 1 = más rápido
    # Primero opus-mt, el traductor de la Pi
    if os.path.isdir(config.CARPETA_OPUS):
        t.MOTOR = "opus"
        for beam in (2, 1):
            config.OPUS_BEAM = beam
            medir_traductor(f"opus-mt beam {beam}")
        t.opus = None   # suelta la memoria antes de cargar NLLB
        gc.collect()

    # Un NLLB a la vez: dos juntos no caben en la Pi de 4 GB. Se suelta antes de cargar el otro.
    t.MOTOR = "nllb"
    carpetas = [c for c in [config.CARPETA_NLLB] + list(NOMBRES_NLLB)
                if os.path.isdir(c) and os.path.isdir("nllb-600m")]   # ahí va su tokenizador
    carpetas = list(dict.fromkeys(carpetas))   # sin repetir
    for carpeta in carpetas:
        nombre = NOMBRES_NLLB.get(carpeta, carpeta)
        if t.nllb is None:
            inicio = time.perf_counter()
            t.nllb = ctranslate2.Translator(carpeta)   # las dos versiones usan el mismo tokenizador
            decir(f"   (cargar {nombre}: {time.perf_counter() - inicio:.1f} s)")
        for beam in (2, 1):
            config.NLLB_BEAM = beam
            medir_traductor(f"{nombre} beam {beam}")
        t.nllb = None
        gc.collect()

    tiempos.update({f"Voz {voz}": [] for voz in VOCES})
    for n, espanol in enumerate(espanoles, 1):
        for voz in VOCES:
            _, s = medir(t.hablar, espanol or "Hola.", "voz_medicion.wav", voz)
            tiempos[f"Voz {voz}"].append(s)
        print(f"\r   voces: frase {n}/{len(espanoles)}", end="", flush=True)
    print()
    if os.path.exists("voz_medicion.wav"):
        os.remove("voz_medicion.wav")

    decir(f"\n📊 {len(frases)} frases, {np.mean(duraciones):.1f} s de voz en promedio")
    decir(f"   Detector de voz (VAD): {vad_por_segundo * 1000:.1f} ms por segundo de audio")
    for pieza, lista in tiempos.items():
        decir(f"   {pieza:28} promedio {np.mean(lista):.2f} s   máximo {np.max(lista):.2f} s")
    reconocer = np.mean(tiempos["Reconocedor (SenseVoice)"])
    huella = np.mean(tiempos["Huella de voz (CAM++)"])
    voz = np.mean(tiempos[f"Voz {VOCES[0]}"])
    decir("\n⏱️  Por frase, sin contar la espera del VAD (~0.25 s) ni la fila de voces")
    decir("   (opciones de config.py: MOTOR, OPUS_BEAM, NLLB_BEAM, CARPETA_NLLB, HILOS y PERSONAJES = False = sin huella)")
    decir(f"   {'':24} {'con voces por personaje':>24} {'una sola voz':>14}")
    for etiqueta in variantes:
        total = reconocer + np.mean(tiempos[etiqueta]) + voz
        decir(f"   {etiqueta:24} {total + huella:>22.2f} s {total:>12.2f} s")
    decir("   Para doblar en vivo conviene quedarse en unos 3 s o menos (en la Mac son ~1 s).")
    try:
        import resource   # no existe en Windows
        memoria = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        memoria /= 1024 ** 3 if sys.platform == "darwin" else 1024 ** 2   # Mac en bytes, Linux en KB
        decir(f"🧠 Memoria máxima usada: {memoria:.1f} GB")
    except ImportError:
        pass

    os.makedirs("registros", exist_ok=True)
    salida = f"registros/medir_piezas_{datetime.now():%Y-%m-%d_%H-%M}.txt"
    with open(salida, "w", encoding="utf-8") as archivo:
        archivo.write("\n".join(lineas) + "\n")
    print(f"\n📝 Quedó guardado en: {salida}")


if __name__ == "__main__":
    main()

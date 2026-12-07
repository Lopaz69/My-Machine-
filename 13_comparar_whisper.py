"""Compara SenseVoice (el reconocedor actual) con Whisper, usando la grabación.
Uso:
    python 13_comparar_whisper.py grabaciones/grabacion.wav            → todo el capítulo (~10 min)
    python 13_comparar_whisper.py grabaciones/grabacion.wav escenas    → solo las escenas difíciles (~2 min)

Antes, una sola vez:  pip install mlx-whisper
(la primera vez descarga los modelos de Whisper, ~1.5 GB cada uno)

Cada frase se corta igual que en 8_personajes.py (mismo VAD, mismo relleno de 0.5 s al inicio)
y se la pasamos a cada reconocedor. Al final dice cuántas letras sacó cada uno, cuánto tarda
por frase, y cuántas veces Whisper "inventó" texto (le pasa con música o silencio).
Todo el detalle, frase por frase, queda en registros/comparar_whisper_<fecha>.txt"""
import os
import re
import sys
import time
import wave
from datetime import datetime

import numpy as np
import sherpa_onnx
import mlx_whisper

FRECUENCIA = 16000
CARPETA_SENSEVOICE = "sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17"
RELLENO_INICIO = 0.5   # igual que 8_personajes.py

# Nombres y términos para Whisper: se le pueden dar como "texto anterior" y así
# los escribe bien desde el principio (en vez de corregirlos después con el glosario)
NOMBRES = "虎杖悠仁、伏黒恵、五条悟、両面宿儺、呪術高専、呪力、呪霊、特級呪物、オカルト研究会。"

#  nombre que se muestra: (modelo de Whisper o None = SenseVoice, ¿con nombres?)
RECONOCEDORES = {
    "SenseVoice": (None, False),
    "Whisper turbo": ("mlx-community/whisper-large-v3-turbo", False),
    "Kotoba": ("kaiinui/kotoba-whisper-v2.0-mlx", False),
    "Kotoba+nombres": ("kaiinui/kotoba-whisper-v2.0-mlx", True),
}

# Frases que ya sabemos que fallan (minuto en la grabación, desde, hasta, qué debería decir)
ESCENAS = [
    ("3:00", "3:12", "こっくりさん… 生徒会長が…"),
    ("7:25", "7:35", "「乳部性」: debería tener sentido"),
    ("13:20", "13:27", "そいつ死ぬぞ"),
    ("15:53", "16:00", "あいつに言われた通り、待つだけなのか"),
    ("16:08", "16:20", "泣いたのは怖かったからじゃない"),
    ("16:35", "16:39", "呪いの数が増えてきた"),
    ("22:15", "22:32", "お前はもう人間じゃない / 呪術規定に基づき虎杖悠仁、お前を呪いとして祓う"),
]

# Frases que Whisper inventa cuando no hay voz (las aprendió de videos de YouTube)
INVENTADAS = ["ご視聴ありがとうございました", "チャンネル登録", "おやすみなさい", "字幕"]
ESPACIOS = re.compile(r"(?<![A-Za-z0-9])\s+|\s+(?![A-Za-z0-9])")   # igual que traducir.py


def a_segundos(texto):
    minuto, segundo = texto.split(":")
    return int(minuto) * 60 + float(segundo)


def hora(segundos):
    return f"{int(segundos // 60)}:{segundos % 60:04.1f}"


def leer_wav(ruta):
    with wave.open(ruta) as f:
        if f.getframerate() != FRECUENCIA:
            raise ValueError("La grabación debe ser de 16000 Hz (hazla con grabar.py)")
        datos = f.readframes(f.getnframes())
    return np.frombuffer(datos, dtype=np.int16).astype(np.float32) / 32768


def frases_del_vad(audio):
    """Igual que 8_personajes.py: mismo VAD, volumen automático y relleno al inicio."""
    config = sherpa_onnx.VadModelConfig()
    config.silero_vad.model = "silero_vad.onnx"
    config.silero_vad.min_silence_duration = 0.25
    config.silero_vad.min_speech_duration = 0.3
    config.silero_vad.threshold = 0.6
    config.silero_vad.max_speech_duration = 6
    config.sample_rate = FRECUENCIA
    vad = sherpa_onnx.VoiceActivityDetector(config, buffer_size_in_seconds=60)
    nivel, frases, fin_anterior = 0.3, [], 0
    for i in range(0, len(audio) - 512, 512):
        trozo = audio[i:i + 512]
        nivel = max(float(np.abs(trozo).max()), nivel * 0.5 ** 0.032)
        vad.accept_waveform(trozo * min(15.0, max(1.0, 0.3 / max(nivel, 1e-4))))
        while not vad.empty():
            inicio, largo = vad.front.start, len(vad.front.samples)
            desde = max(inicio - int(RELLENO_INICIO * FRECUENCIA), fin_anterior)
            # El audio original (sin el volumen automático), para que todos oigan lo mismo
            frases.append((inicio / FRECUENCIA, audio[desde:inicio + largo]))
            fin_anterior = inicio + largo
            vad.pop()
    return frases


def cargar_sensevoice():
    return sherpa_onnx.OfflineRecognizer.from_sense_voice(
        model=f"{CARPETA_SENSEVOICE}/model.int8.onnx",
        tokens=f"{CARPETA_SENSEVOICE}/tokens.txt",
        language="ja",
        use_itn=True,
        num_threads=4,
    )


def reconocer(nombre, muestras, sensevoice):
    modelo, con_nombres = RECONOCEDORES[nombre]
    if modelo is None:
        stream = sensevoice.create_stream()
        stream.accept_waveform(FRECUENCIA, muestras)
        sensevoice.decode_stream(stream)
        texto = stream.result.text
    else:
        resultado = mlx_whisper.transcribe(
            muestras.astype(np.float32),
            path_or_hf_repo=modelo,
            language="ja",
            temperature=0.0,                    # siempre lo mismo, sin "creatividad"
            condition_on_previous_text=False,   # cada frase va sola, como en la app
            initial_prompt=NOMBRES if con_nombres else None,
            verbose=None,
        )
        texto = resultado["text"]
    return ESPACIOS.sub("", texto).strip()


def letras(texto):
    return len([c for c in texto if c not in "、。，,.？?！!… 「」"])


def main():
    ruta = sys.argv[1] if len(sys.argv) > 1 else "grabaciones/grabacion.wav"
    solo_escenas = len(sys.argv) > 2 and sys.argv[2] == "escenas"
    audio = leer_wav(ruta)

    print("⏳ Cortando frases con el detector de voz...")
    frases = frases_del_vad(audio)
    if solo_escenas:
        rangos = [(a_segundos(d), a_segundos(h)) for d, h, _ in ESCENAS]
        frases = [(t, m) for t, m in frases if any(d <= t <= h for d, h in rangos)]
    print(f"   {len(frases)} frases\n")

    print("⏳ Cargando modelos (la primera vez Whisper se descarga, tarda unos minutos)...")
    sensevoice = cargar_sensevoice()
    silencio = np.zeros(FRECUENCIA, dtype=np.float32)
    for nombre in RECONOCEDORES:          # "calentamos" cada uno: la 1ª vez tarda más
        reconocer(nombre, silencio, sensevoice)

    textos = []   # por frase: {nombre: texto}
    totales = {nombre: {"letras": 0, "segundos": 0.0, "inventadas": 0} for nombre in RECONOCEDORES}
    for n, (inicio, muestras) in enumerate(frases, 1):
        print(f"\r   Reconociendo frase {n}/{len(frases)}...", end="", flush=True)
        fila = {}
        for nombre in RECONOCEDORES:
            antes = time.perf_counter()
            fila[nombre] = reconocer(nombre, muestras, sensevoice)
            totales[nombre]["segundos"] += time.perf_counter() - antes
            totales[nombre]["letras"] += letras(fila[nombre])
            if any(frase in fila[nombre] for frase in INVENTADAS):
                totales[nombre]["inventadas"] += 1
        textos.append((inicio, len(muestras) / FRECUENCIA, fila))
    print("\n")

    # Resumen
    resumen = [f"📊 {len(frases)} frases de {ruta}" + (" (solo escenas difíciles)" if solo_escenas else ""),
               f"   {'':16} {'letras':>7} {'ms por frase':>13} {'inventadas':>11}"]
    for nombre, t in totales.items():
        resumen.append(f"   {nombre:16} {t['letras']:7} {t['segundos'] / max(len(frases), 1) * 1000:13.0f}"
                       f" {t['inventadas']:11}")

    # Escenas difíciles
    escenas = ["", "🎬 ESCENAS DIFÍCILES"]
    for desde, hasta, deberia in ESCENAS:
        d, h = a_segundos(desde), a_segundos(hasta)
        escenas.append(f"\n🕐 {desde}–{hasta}   (debería: {deberia})")
        for inicio, duracion, fila in textos:
            if d <= inicio <= h:
                escenas.append(f"   {hora(inicio)} ({duracion:.1f} s)")
                for nombre, texto in fila.items():
                    escenas.append(f"      {nombre:16} {texto or '(nada)'}")

    os.makedirs("registros", exist_ok=True)
    salida = f"registros/comparar_whisper_{datetime.now():%Y-%m-%d_%H-%M}.txt"
    with open(salida, "w", encoding="utf-8") as archivo:
        archivo.write("\n".join(resumen + escenas) + "\n\n📜 TODAS LAS FRASES\n")
        for inicio, duracion, fila in textos:
            archivo.write(f"\n{hora(inicio)} ({duracion:.1f} s)\n")
            for nombre, texto in fila.items():
                archivo.write(f"   {nombre:16} {texto or '(nada)'}\n")

    print("\n".join(resumen + escenas))
    print(f"\n📝 Todo, frase por frase, quedó en: {salida}\n")


if __name__ == "__main__":
    main()

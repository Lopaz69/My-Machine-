"""Compara el reconocedor actual (ReazonSpeech) con SenseVoice usando la grabación.
Uso: python 12_comparar_reconocedores.py grabaciones/grabacion.wav

1. Escenas difíciles donde ReazonSpeech se comía pedazos (completas y cortadas a media frase)
2. Todas las frases del capítulo (como las corta el detector de voz): cuántas letras saca
   cada uno y cuánto tarda. Si uno saca MUCHAS menos letras en una frase, se la comió."""
import sys
import time

import numpy as np
import sherpa_onnx

from traducir import cargar_reconocedor, entender, leer_wav

FRECUENCIA = 16000
CARPETA_SENSEVOICE = "sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17"

# (desde en segundos, duración, qué es)
ESCENAS = [
    (311.6, 12.0, "5:11 escena completa"),
    (311.6, 8.0, "5:11 cortada a los 8 s"),
    (311.6, 4.0, "5:11 cortada a los 4 s"),
    (384.0, 9.5, "6:24 varios hablando"),
    (386.5, 12.5, "6:26 SASUKE"),
    (690.0, 6.6, "11:30 completa"),
    (693.0, 3.6, "11:33 solo el final"),
    (242.3, 8.5, "4:02 completa"),
    (1219.1, 5.4, "20:19 completa"),
]


def cargar_sensevoice():
    return sherpa_onnx.OfflineRecognizer.from_sense_voice(
        model=f"{CARPETA_SENSEVOICE}/model.int8.onnx",
        tokens=f"{CARPETA_SENSEVOICE}/tokens.txt",
        language="ja",
        use_itn=True,      # pone puntuación (、。？), le puede ayudar a Qwen
        num_threads=4,
    )


def frases_del_vad(audio):
    """Igual que 8_personajes.py: mismo VAD y mismo volumen automático."""
    config = sherpa_onnx.VadModelConfig()
    config.silero_vad.model = "silero_vad.onnx"
    config.silero_vad.min_silence_duration = 0.25
    config.silero_vad.min_speech_duration = 0.3
    config.silero_vad.threshold = 0.6
    config.silero_vad.max_speech_duration = 6
    config.sample_rate = FRECUENCIA
    vad = sherpa_onnx.VoiceActivityDetector(config, buffer_size_in_seconds=60)
    nivel, frases = 0.3, []
    for i in range(0, len(audio) - 512, 512):
        trozo = audio[i:i + 512]
        nivel = max(float(np.abs(trozo).max()), nivel * 0.5 ** 0.032)
        vad.accept_waveform(trozo * min(15.0, max(1.0, 0.3 / max(nivel, 1e-4))))
        while not vad.empty():
            inicio = vad.front.start
            frases.append((inicio / FRECUENCIA, audio[inicio:inicio + len(vad.front.samples)]))
            vad.pop()
    return frases


def letras(texto):
    return len([c for c in texto if c not in "、。，,.？?！! "])


def hora(segundos):
    return f"{int(segundos // 60)}:{segundos % 60:04.1f}"


def main():
    frecuencia, audio = leer_wav(sys.argv[1] if len(sys.argv) > 1 else "grabaciones/grabacion.wav")
    reazon = cargar_reconocedor()
    sense = cargar_sensevoice()

    print("\n1️⃣  ESCENAS DIFÍCILES")
    for desde, duracion, nombre in ESCENAS:
        pedazo = audio[int(desde * FRECUENCIA):int((desde + duracion) * FRECUENCIA)]
        print(f"\n🎬 {nombre}")
        print(f"   ReazonSpeech: {entender(reazon, FRECUENCIA, pedazo)}")
        print(f"   SenseVoice:   {entender(sense, FRECUENCIA, pedazo)}")

    print("\n\n2️⃣  TODO EL CAPÍTULO (frases del detector de voz)")
    frases = frases_del_vad(audio)
    totales = {"ReazonSpeech": [0, 0.0], "SenseVoice": [0, 0.0]}
    diferencias = []
    for inicio, muestras in frases:
        textos = {}
        for nombre, reconocedor in (("ReazonSpeech", reazon), ("SenseVoice", sense)):
            antes = time.time()
            textos[nombre] = entender(reconocedor, FRECUENCIA, muestras).strip()
            totales[nombre][1] += time.time() - antes
            totales[nombre][0] += letras(textos[nombre])
        a, b = letras(textos["ReazonSpeech"]), letras(textos["SenseVoice"])
        if max(a, b) >= 6 and min(a, b) < max(a, b) * 0.6:
            diferencias.append((inicio, len(muestras) / FRECUENCIA, textos))

    print(f"\n   {len(frases)} frases, {len(audio) / FRECUENCIA / 60:.1f} min de audio")
    for nombre, (total_letras, segundos) in totales.items():
        print(f"   {nombre:13} {total_letras:5} letras   {segundos / len(frases) * 1000:4.0f} ms por frase")

    print(f"\n   Frases donde uno sacó MUCHO menos que el otro ({len(diferencias)}):")
    for inicio, duracion, textos in diferencias:
        print(f"\n   🕐 {hora(inicio)} ({duracion:.1f} s)")
        print(f"      ReazonSpeech: {textos['ReazonSpeech'] or '(nada)'}")
        print(f"      SenseVoice:   {textos['SenseVoice'] or '(nada)'}")
    print()


if __name__ == "__main__":
    main()

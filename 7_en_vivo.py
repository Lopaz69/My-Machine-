import queue
import wave

import numpy as np
import sounddevice as sd
import sherpa_onnx

from traducir import cargar_reconocedor, entender, traducir, hablar

FRECUENCIA_BLACKHOLE = 48000
FRECUENCIA_MODELO = 16000
BOCINAS = "Bocinas de MacBook Pro"  


def crear_vad():
    config = sherpa_onnx.VadModelConfig()
    config.silero_vad.model = "silero_vad.onnx"
    config.silero_vad.min_silence_duration = 0.4
    config.silero_vad.min_speech_duration = 0.3
    config.silero_vad.max_speech_duration = 8
    config.sample_rate = FRECUENCIA_MODELO
    return sherpa_onnx.VoiceActivityDetector(config, buffer_size_in_seconds=60)


def reproducir_en_bocinas(ruta):
    with wave.open(ruta) as f:
        frecuencia = f.getframerate()
        datos = np.frombuffer(f.readframes(f.getnframes()), dtype=np.int16)
    sd.play(datos, frecuencia, device=BOCINAS)
    sd.wait()


cola_audio = queue.Queue()


def al_recibir_audio(indata, frames, tiempo, status):
    cola_audio.put(indata[:, 0].copy())


def main():
    print("⏳ Cargando modelos...")
    reconocedor = cargar_reconocedor()
    vad = crear_vad()
    ventana = 512 
    pendiente = np.zeros(0, dtype=np.float32)

    print("🎧 Escuchando... pon el anime. (Ctrl + C para salir)\n")
    with sd.InputStream(
        device="BlackHole",
        channels=1,
        samplerate=FRECUENCIA_BLACKHOLE,
        dtype="float32",
        blocksize=4800,
        callback=al_recibir_audio,
    ):
        while True:
            bloque = cola_audio.get()
            bloque_16k = bloque.reshape(-1, 3).mean(axis=1)
            pendiente = np.concatenate([pendiente, bloque_16k])

            while len(pendiente) >= ventana:
                vad.accept_waveform(pendiente[:ventana])
                pendiente = pendiente[ventana:]

            while not vad.empty():
                frase = np.array(vad.front.samples, dtype=np.float32)
                vad.pop()

                japones = entender(reconocedor, FRECUENCIA_MODELO, frase)
                if not japones.strip():
                    continue   # era ruido, no voz

                espanol = traducir(japones)
                print(f"🇯🇵 {japones}")
                print(f"🇲🇽 {espanol}\n")
                reproducir_en_bocinas(hablar(espanol))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n👋 Traductor detenido.")
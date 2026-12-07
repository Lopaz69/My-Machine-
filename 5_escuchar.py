import subprocess
import sounddevice as sd

from traducir import cargar_reconocedor, entender, traducir, hablar

SEGUNDOS = 8
FRECUENCIA = 48000   # BlackHole trabaja a 48 kHz

reconocedor = cargar_reconocedor()

input("▶️  Pon el anime en japonés y presiona Enter para empezar a escuchar...")
print(f"🎧 Escuchando {SEGUNDOS} segundos...")
grabacion = sd.rec(
    int(SEGUNDOS * FRECUENCIA),
    samplerate=FRECUENCIA,
    channels=1,
    dtype="float32",
    device="BlackHole",   # busca el dispositivo por su nombre
)
sd.wait()   # espera a que termine de grabar
muestras = grabacion[:, 0]

japones = entender(reconocedor, FRECUENCIA, muestras)
print(f"🇯🇵 {japones}")

espanol = traducir(japones)
print(f"🇲🇽 {espanol}")

subprocess.run(["afplay", hablar(espanol)])
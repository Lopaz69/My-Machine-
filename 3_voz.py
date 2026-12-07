import subprocess
import sys

VOZ = "es_MX-claude-high"   # o "es_MX-ald-medium"
texto = "¡Hola! Mi nombre es Naruto. ¡Definitivamente seré Hokage!"

# Generar la voz con Piper (igual que el comando con echo, pero desde Python)
subprocess.run(
    [sys.executable, "-m", "piper", "-m", VOZ, "-f", "voz.wav"],
    input=texto,   # el texto que antes le pasábamos con echo
    text=True,     # le dice a Python que "input" es texto, no bytes
    check=True,    # si Piper falla, muestra el error en lugar de seguir
)
print("✅ Voz generada: voz.wav")

# Reproducir
subprocess.run(["afplay", "voz.wav"])
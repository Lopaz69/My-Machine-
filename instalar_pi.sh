#!/usr/bin/env bash
# Instala el traductor en la Raspberry Pi (Raspberry Pi OS de 64 bits).
# Uso, dentro de la carpeta del proyecto:   bash instalar_pi.sh
#   bash instalar_pi.sh --arrancar-solo   → además, que el traductor arranque solo al
#                                           prender la Pi y se reinicie si se cae
# Se puede correr varias veces: lo que ya está instalado no se repite.
set -euo pipefail
cd "$(dirname "$0")"

# En la Pi hace falta sudo para apt; en Docker ya somos root
SUDO=""
if [ "$(id -u)" -ne 0 ]; then SUDO="sudo"; fi

echo "📦 Paquetes del sistema..."
$SUDO apt-get update -qq
# python3-venv: el entorno aislado · libportaudio2: lo que usa sounddevice para el audio
$SUDO apt-get install -y -qq python3 python3-venv python3-pip libportaudio2 > /dev/null
# Botón de pausa y LED (boton.py): en Raspberry Pi OS los pines van con lgpio, que no se instala bien
# con pip; vienen como paquetes del sistema. Fuera de Raspberry Pi OS pueden no existir.
$SUDO apt-get install -y -qq python3-gpiozero python3-lgpio > /dev/null 2>&1 \
    || echo "   (sin paquetes de GPIO: el botón de pausa no va a funcionar en este equipo)"

# mpv y ffmpeg: ver un episodio guardado, con imagen y doblaje (episodio.py)
$SUDO apt-get install -y -qq mpv ffmpeg > /dev/null

echo "🐍 Entorno de Python (.venv)..."
if [ ! -x .venv/bin/python ]; then
    # --system-site-packages: para que el .venv vea gpiozero y lgpio del sistema
    python3 -m venv --system-site-packages .venv
fi
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q -r requirements.txt

# Al entrar a la Pi (con teclado o por ssh), ya en la carpeta del proyecto y con el .venv activo:
# basta con escribir  python 8_personajes.py. Se agrega una sola vez a ~/.bashrc del usuario.
# (Sin esto, "python" era el del sistema y decía que no estaba numpy.)
if [ "$(id -u)" -ne 0 ] && ! grep -q "TraductorAnime: al entrar" ~/.bashrc 2>/dev/null; then
    echo "🖥️  Al entrar a la Pi: carpeta del proyecto y entorno activo (~/.bashrc)..."
    cat >> ~/.bashrc <<BASHRC

# TraductorAnime: al entrar, ya en la carpeta del proyecto y con su entorno (.venv) activo
if [ -z "\${VIRTUAL_ENV:-}" ] && [ -f "$(pwd)/.venv/bin/activate" ]; then
    cd "$(pwd)" && source .venv/bin/activate
fi
BASHRC
fi

# El comando "ver" (ver.sh): un episodio guardado, con imagen y doblaje, desde cualquier carpeta
chmod +x ver.sh
$SUDO ln -sf "$(pwd)/ver.sh" /usr/local/bin/ver

echo "🔎 Revisando los modelos (se copian junto con la carpeta del proyecto)..."
FALTAN=0
for archivo in \
    silero_vad.onnx \
    3dspeaker_speech_campplus_sv_zh_en_16k-common_advanced.onnx \
    sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17/model.int8.onnx \
    sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17/tokens.txt \
    opus-ja-es/model.bin \
    opus-ja-es/tokenizador/source.spm \
    es_MX-claude-high.onnx es_MX-ald-medium.onnx es_AR-daniela-high.onnx es_ES-davefx-medium.onnx
do
    if [ ! -e "$archivo" ]; then echo "   ❌ Falta: $archivo"; FALTAN=1; fi
done
# En la Pi traduce opus-mt; NLLB solo sirve para comparar (15_medir_piezas.py): es ~7 veces más lento
[ -e nllb-600m/model.bin ] || echo "   (opcional) no está nllb-600m/: 15_medir_piezas.py solo medirá opus-mt"
{ [ -e fugumt-ja-en/model.bin ] && [ -e opus-en-es/model.bin ]; } \
    || echo "   (opcional) no están fugumt-ja-en/ y opus-en-es/: episodio.py traducirá un poco peor"
[ -e es_ES-sharvard-medium.onnx ] || echo "   (opcional) no está es_ES-sharvard-medium.onnx: habrá 3 voces en vez de 4"

echo "🧪 Probando que todo se importe..."
.venv/bin/python -c "
import numpy, sounddevice, sherpa_onnx, ctranslate2, transformers, piper, requests
print('   numpy', numpy.__version__, '| sherpa-onnx', sherpa_onnx.__version__,
      '| ctranslate2', ctranslate2.__version__, '| transformers', transformers.__version__)
"

if [ "$FALTAN" -eq 1 ]; then
    echo "⚠️  Instalado, pero faltan modelos: bájalos del Release del repositorio y descomprímelos aquí (README, sección Modelos)."
    exit 1
fi
echo "✅ Listo. Para medir la velocidad de cada pieza:  .venv/bin/python 15_medir_piezas.py"

if [ "${1:-}" = "--arrancar-solo" ]; then
    echo "🔁 Arranque automático (servicio 'traductor')..."
    CARPETA="$(pwd)"
    USUARIO="$(id -un)"
    $SUDO tee /etc/systemd/system/traductor.service > /dev/null <<SERVICIO
[Unit]
Description=TraductorAnime: doblaje en vivo del anime
After=sound.target

[Service]
User=$USUARIO
SupplementaryGroups=audio
WorkingDirectory=$CARPETA
Environment=HF_HUB_OFFLINE=1
Environment=PYTHONUNBUFFERED=1
ExecStart=$CARPETA/.venv/bin/python 8_personajes.py
# Si algo falla (se desconecta el adaptador de audio, etc.), lo vuelve a intentar a los 5 s
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
SERVICIO
    $SUDO systemctl daemon-reload
    $SUDO systemctl enable --now traductor.service
    echo "✅ El traductor ya arranca solo. Ver qué está haciendo:  journalctl -u traductor -f"
    echo "   Detenerlo: sudo systemctl stop traductor · Quitar el arranque: sudo systemctl disable traductor"
fi

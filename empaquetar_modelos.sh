#!/usr/bin/env bash
# Junta los modelos (no van con el código porque pesan GB) en 3 paquetes .zip de menos de 2 GB
# cada uno, el límite de un archivo en los Releases de GitHub, donde se publican (ver README,
# sección Modelos). También sirven para pasarlos por USB.
#
# Uso, en la Mac dentro de la carpeta del proyecto:   bash empaquetar_modelos.sh
# En el otro equipo, cada .zip se descomprime DENTRO de la carpeta del proyecto:
#   Pi / Linux:  unzip modelos_basicos.zip   (y los demás igual)
#   Windows:     clic derecho → Extraer todo… → la carpeta del proyecto
#
# Lo viejo (ReazonSpeech, opus ja-en, el SenseVoice sin comprimir) se queda fuera. La voz en
# inglés (en_US-lessac-medium.onnx) tampoco: se entrenó con grabaciones que solo tienen licencia
# de investigación, así que no la volvemos a publicar; se baja de su página oficial (README).
# Créditos y licencias de cada modelo: LICENCIAS_MODELOS.md
set -euo pipefail
cd "$(dirname "$0")"

# 1. Sin esto el traductor no funciona
BASICOS=(
    silero_vad.onnx                                                     # detector de voz
    3dspeaker_speech_campplus_sv_zh_en_16k-common_advanced.onnx         # huella de voz
    sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17/model.int8.onnx  # reconocedor
    sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17/tokens.txt
    sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17/LICENSE
    nllb-600m                                                           # traductor (y su tokenizador)
    opus-ja-es                                                          # traductor de la Pi (y su tokenizador)
    # Voces de Piper. Sus .onnx.json NO van: ya vienen en GitHub, y si van en los dos lados
    # el descompresor pregunta si los reemplaza
    es_MX-claude-high.onnx es_MX-ald-medium.onnx es_AR-daniela-high.onnx es_ES-davefx-medium.onnx
    es_ES-sharvard-medium.onnx   # en la Pi, en lugar de daniela (ver VOCES en config.py)
)
# 2. La mejor traducción de los episodios guardados (episodio.py) y los otros idiomas del menú
#    de 8_personajes.py (idiomas.py)
IDIOMAS=(
    fugumt-ja-en opus-en-es
    sherpa-onnx-nemo-fast-conformer-ctc-es-1424-int8 sherpa-onnx-whisper-tiny
    opus-es-en fugumt-en-ja ja_JP-hi_fi_captain-medium.onnx
)
# 3. Traductor más grande, para Windows; sin él usa NLLB 600M
GRANDE=(nllb-1.3b)

LIMITE=2000000000   # bytes: un poco menos de los 2 GiB que acepta GitHub por archivo

armar() {   # armar <archivo.zip> <obligatorio: si | no> <modelos...>
    local salida=$1 obligatorio=$2 incluir=()
    shift 2
    for m in "$@"; do
        if [ -e "$m" ]; then
            incluir+=("$m")
        elif [ "$obligatorio" = si ]; then
            echo "❌ Falta $m: sin eso el traductor no funciona"; exit 1
        else
            echo "⚠️  No está $m (opcional), se queda fuera"
        fi
    done
    rm -f "$salida"
    if [ ${#incluir[@]} -eq 0 ]; then echo "   (no hay nada para $salida)"; return; fi
    echo "📦 Armando $salida..."
    # Comprimido: tarda unos minutos, pero los modelos sí se achican un poco (medido 2026-12-16:
    # SenseVoice 33 %, opus-mt 16 %, voces 7 %)
    zip -r -q "$salida" "${incluir[@]}" -x '*.DS_Store'
    local peso
    peso=$(wc -c < "$salida" | tr -d ' ')
    if [ "$peso" -ge "$LIMITE" ]; then
        echo "❌ $salida pesa $peso bytes: GitHub no lo acepta (máximo 2 GB). Pasa modelos a otro paquete."
        exit 1
    fi
    echo "✅ $(du -h "$salida" | cut -f1) en $salida"
}

armar modelos_basicos.zip si "${BASICOS[@]}"
armar modelos_idiomas.zip no "${IDIOMAS[@]}"
armar modelos_nllb_1.3b.zip no "${GRANDE[@]}"
echo "   Cópialos a la carpeta del proyecto en el otro equipo y descomprímelos ahí."

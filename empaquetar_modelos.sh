#!/usr/bin/env bash
# Junta en un solo .zip los modelos que necesita el traductor (no están en GitHub porque pesan
# GB), para pasarlos por USB o por un link PRIVADO a la Raspberry Pi o a un compañero.
#
# Uso, en la Mac dentro de la carpeta del proyecto:   bash empaquetar_modelos.sh
# En el otro equipo: descomprimir modelos_traductoranime.zip DENTRO de la carpeta del proyecto
#   Pi / Linux:  unzip modelos_traductoranime.zip
#   Windows:     clic derecho → Extraer todo… → la carpeta del proyecto
#
# Solo lleva lo que usa el programa hoy (~3 GB). Lo viejo (ReazonSpeech, opus ja-en, el
# SenseVoice sin comprimir) se queda fuera: son otros ~2.5 GB que nadie necesita copiar.
set -euo pipefail
cd "$(dirname "$0")"

SALIDA="modelos_traductoranime.zip"
NECESARIOS=(
    silero_vad.onnx                                                     # detector de voz
    3dspeaker_speech_campplus_sv_zh_en_16k-common_advanced.onnx         # huella de voz
    sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17/model.int8.onnx  # reconocedor
    sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17/tokens.txt
    nllb-600m                                                           # traductor (y su tokenizador)
    opus-ja-es                                                          # traductor de la Pi (y su tokenizador)
    # Voces de Piper. Sus .onnx.json NO van: ya vienen en GitHub, y si van en los dos lados
    # el descompresor pregunta si los reemplaza
    es_MX-claude-high.onnx es_MX-ald-medium.onnx es_AR-daniela-high.onnx es_ES-davefx-medium.onnx
    es_ES-sharvard-medium.onnx   # en la Pi, en lugar de daniela (ver VOCES en config.py)
)
OPCIONALES=(
    nllb-1.3b    # traductor de Windows; sin él usa NLLB 600M
    fugumt-ja-en opus-en-es    # mejor traducción para los episodios guardados (episodio.py)
    # Los otros idiomas del menú de 8_personajes.py (idiomas.py)
    sherpa-onnx-nemo-fast-conformer-ctc-es-1424-int8 sherpa-onnx-whisper-tiny
    opus-es-en fugumt-en-ja ja_JP-hi_fi_captain-medium.onnx en_US-lessac-medium.onnx
)

for m in "${NECESARIOS[@]}"; do
    if [ ! -e "$m" ]; then echo "❌ Falta $m: sin eso el traductor no funciona"; exit 1; fi
done
INCLUIR=("${NECESARIOS[@]}")
for m in "${OPCIONALES[@]}"; do
    if [ -e "$m" ]; then INCLUIR+=("$m"); else echo "⚠️  No está $m (opcional), se queda fuera"; fi
done

rm -f "$SALIDA"
echo "📦 Armando $SALIDA..."
# Comprimido: tarda unos minutos, pero los modelos sí se achican (medido 2026-12-16: SenseVoice
# 33 %, opus-mt 16 %, voces 7 %) y así el paquete cabe en una USB más chica
zip -r -q "$SALIDA" "${INCLUIR[@]}" -x '*.DS_Store'
echo "✅ Listo: $(du -h "$SALIDA" | cut -f1) en $SALIDA"
echo "   Cópialo a la carpeta del proyecto en el otro equipo y descomprímelo ahí."

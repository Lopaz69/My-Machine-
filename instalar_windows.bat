@echo off
rem Instala el traductor en Windows (para pruebas). Doble clic aqui, en la carpeta del proyecto.
rem Sin acentos a proposito: la consola de Windows a veces no los muestra bien.
chcp 65001 > nul
cd /d "%~dp0"

where py >nul 2>nul
if errorlevel 1 (
    echo Falta Python: instala Python 3.12 de python.org y marca "Add python.exe to PATH"
    pause
    exit /b 1
)

if not exist .venv\Scripts\python.exe (
    echo Creando el entorno de Python...
    py -3.12 -m venv .venv || py -m venv .venv
)
echo Instalando librerias, tarda unos minutos...
.venv\Scripts\python -m pip install -q --upgrade pip
.venv\Scripts\python -m pip install -q -r requirements.txt
if errorlevel 1 (
    echo Error instalando librerias. Si habla de una DLL, instala "Microsoft Visual C++ Redistributable".
    pause
    exit /b 1
)

echo Revisando modelos...
set FALTAN=0
for %%A in (silero_vad.onnx 3dspeaker_speech_campplus_sv_zh_en_16k-common_advanced.onnx sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17\model.int8.onnx sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17\tokens.txt nllb-600m\model.bin nllb-600m\tokenizador\tokenizer.json es_MX-claude-high.onnx es_MX-ald-medium.onnx es_AR-daniela-high.onnx es_ES-davefx-medium.onnx) do (
    if not exist "%%A" (
        echo    Falta: %%A
        set FALTAN=1
    )
)
if not exist nllb-1.3b\model.bin echo    Opcional: no esta nllb-1.3b, se usara NLLB 600M

.venv\Scripts\python -c "import numpy, sounddevice, sherpa_onnx, ctranslate2, transformers, piper; print('   Librerias: OK')"
.venv\Scripts\python -c "import sounddevice as sd; ok = any('CABLE Output' in d['name'] for d in sd.query_devices()); print('   VB-CABLE: ' + ('OK' if ok else 'NO esta instalado (vb-audio.com/Cable)'))"

if %FALTAN%==1 (
    echo Faltan modelos: bajalos de Releases en GitHub y descomprimelos en esta carpeta (README, Modelos).
    pause
    exit /b 1
)
echo Listo. Para probar:  .venv\Scripts\activate  y luego  python 8_personajes.py
pause

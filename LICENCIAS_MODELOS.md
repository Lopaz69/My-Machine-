# Créditos y licencias de los modelos

Los modelos no son nuestros: los hicieron los autores de abajo y los publicamos sin cambios (o solo
convertidos a CTranslate2 int8) en los Releases del repositorio, como pide cada licencia. Varios
son **solo para uso no comercial**, así que TraductorAnime también lo es. Revisado el 2026-12-25
en la página de cada modelo.

| Archivo o carpeta | Qué es | Autor y origen | Licencia |
| --- | --- | --- | --- |
| `silero_vad.onnx` | Detector de voz | Silero Team, [snakers4/silero-vad](https://github.com/snakers4/silero-vad) (versión de sherpa-onnx) | MIT |
| `sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17/` | Reconocedor SenseVoice Small (japonés, inglés) | Alibaba Group, [FunAudioLLM/SenseVoiceSmall](https://huggingface.co/FunAudioLLM/SenseVoiceSmall), convertido por [k2-fsa/sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) | [FunASR Model License](https://github.com/modelscope/FunASR/blob/main/MODEL_LICENSE): uso, copia y distribución libres dando el autor y conservando el nombre del modelo (texto en su carpeta, `LICENSE`) |
| `3dspeaker_speech_campplus_sv_zh_en_16k-common_advanced.onnx` | Huella de voz CAM++ | [modelscope/3D-Speaker](https://github.com/modelscope/3D-Speaker), versión de sherpa-onnx | Apache 2.0 |
| `nllb-600m/`, `nllb-1.3b/` | Traductor NLLB-200 (distilled 600M y 1.3B) | Meta AI, [facebook/nllb-200-distilled-600M](https://huggingface.co/facebook/nllb-200-distilled-600M) y [-1.3B](https://huggingface.co/facebook/nllb-200-distilled-1.3B) | CC BY-NC 4.0 (no comercial) |
| `opus-ja-es/`, `opus-en-es/`, `opus-es-en/` | Traductores opus-mt | Helsinki-NLP, [opus-mt-ja-es](https://huggingface.co/Helsinki-NLP/opus-mt-ja-es), [opus-mt-en-es](https://huggingface.co/Helsinki-NLP/opus-mt-en-es), [opus-mt-es-en](https://huggingface.co/Helsinki-NLP/opus-mt-es-en) | Apache 2.0 |
| `fugumt-ja-en/`, `fugumt-en-ja/` | Traductores FuguMT | staka, [staka/fugumt-ja-en](https://huggingface.co/staka/fugumt-ja-en), [staka/fugumt-en-ja](https://huggingface.co/staka/fugumt-en-ja) | CC BY-SA 4.0 (la versión convertida sigue con la misma licencia) |
| `sherpa-onnx-nemo-fast-conformer-ctc-es-1424-int8/` | Reconocedor de español | NVIDIA, [nvidia/stt_es_fastconformer_hybrid_large_pc](https://huggingface.co/nvidia/stt_es_fastconformer_hybrid_large_pc), convertido por sherpa-onnx | CC BY 4.0 |
| `sherpa-onnx-whisper-tiny/` | Whisper tiny, para saber qué idioma se habla | OpenAI, [openai/whisper-tiny](https://huggingface.co/openai/whisper-tiny), convertido por sherpa-onnx | Apache 2.0 |
| `es_MX-claude-high.onnx` | Voz de Piper | [rhasspy/piper-voices](https://huggingface.co/rhasspy/piper-voices), datos de HirCoir | Apache 2.0 |
| `es_MX-ald-medium.onnx` | Voz de Piper | rhasspy/piper-voices, datos de rmcpantoja (Ald Mexican Spanish) | Unlicense (dominio público) |
| `es_AR-daniela-high.onnx` | Voz de Piper | rhasspy/piper-voices (entrenada por larcanio), datos de [OpenSLR 61](https://www.openslr.org/61/) | CC BY-SA 4.0 |
| `es_ES-davefx-medium.onnx` | Voz de Piper | rhasspy/piper-voices, datos de OHF-Voice | CC0 (dominio público) |
| `es_ES-sharvard-medium.onnx` | Voz de Piper | rhasspy/piper-voices, corpus Sharvard, [Universidad de Edimburgo](https://datashare.ed.ac.uk/handle/10283/574) | CC BY 3.0 |
| `ja_JP-hi_fi_captain-medium.onnx` | Voz japonesa de Piper | rhasspy/piper-voices, corpus [Hi-Fi-CAPTAIN](https://ast-astrec.nict.go.jp/en/release/hi-fi-captain/) de NICT | CC BY-NC-SA 4.0 (no comercial) |

**No la publicamos:** `en_US-lessac-medium.onnx` (voz en inglés). Se entrenó con las grabaciones
Lessac del Blizzard Challenge 2013, que solo tienen licencia de investigación. Quien la necesite
la baja de su página oficial y la pone en la carpeta del proyecto:
[en_US-lessac-medium.onnx](https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium.onnx).

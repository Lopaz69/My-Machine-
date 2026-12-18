"""Los demás idiomas del traductor: español → japonés, español → inglés, inglés → español y
japonés → inglés. El doblaje de anime (japonés → español) NO pasa por aquí: sigue en traducir.py.

Se usa a través de traducir.py:
    entender(reconocedor, frecuencia, muestras, idioma="auto")   → (texto, "ja" | "es" | "en")
    traducir(texto, origen="es", destino="ja")                   → texto traducido

Cada modelo se carga la primera vez que se usa (o con preparar()), para que el modo anime no
ocupe memoria de más en la Raspberry Pi.

Por qué estos modelos (medido en la Mac el 2026-12-16):
  - SenseVoice NO sabe español: "Hola, buenos días" lo escribía como "オラボのスーダース", y con
    language="auto" también fallaba. Con inglés sí puede, así que solo el español usa otro modelo
    (NeMo CTC): perdió 1 palabra de 55 en 8 frases.
  - Para saber el idioma, Whisper tiny: acertó 23 de 24 frases en español y 16 de 16 en japonés
    limpio, pero en anime (con música y gritos) falló 6 de 60. Por eso el modo automático es para
    conversar; para ver anime hay que elegir japonés → español.
  - Español → japonés en dos pasos (español → inglés → japonés): en 10 frases quedó tan bien como
    Gemma y NLLB, y tarda 0.09 s contra 0.59 y 0.33. No hay un opus-mt directo es → ja.
"""
import os
import re
import threading

import config   # antes que ctranslate2 y transformers: trae sus ajustes (OMP_WAIT_POLICY)

import ctranslate2
import sherpa_onnx
import transformers

from modo_ninos import suavizar

CARPETA_ESPANOL = "sherpa-onnx-nemo-fast-conformer-ctc-es-1424-int8"   # reconocedor de español
CARPETA_WHISPER = "sherpa-onnx-whisper-tiny"                           # detecta el idioma

# Qué traductores usa cada dirección, en orden
PASOS = {
    ("es", "ja"): ["opus-es-en", "fugumt-en-ja"],
    ("es", "en"): ["opus-es-en"],
    ("en", "es"): ["opus-en-es"],
    ("ja", "en"): ["fugumt-ja-en"],
}
ANIME_EN_DOS_PASOS = ["fugumt-ja-en", "opus-en-es"]   # japonés → español con config.DOS_PASOS

JAPONES = re.compile(r"[぀-ヿ一-鿿]")
# Idiomas que Whisper confunde con el español en frases cortas ("Sí, claro." → italiano)
PARECIDOS_AL_ESPANOL = {"es", "it", "pt", "ca", "gl"}
# Cada oración se traduce sola: juntas, a veces se comía la segunda. Partir también en las comas
# dejaba el japonés cortado ("アニメが大好きです特に戦い"), por eso solo en . ? !
FIN_DE_ORACION = re.compile(r"(?<=[.?!])\s+|(?<=[。？！])\s*")

_cargados = {}
_candado = threading.RLock()


def _una_vez(nombre, cargar):
    with _candado:
        if nombre not in _cargados:
            if not os.path.isdir(nombre):
                raise FileNotFoundError(f"falta la carpeta de modelos {nombre} (ver README)")
            _cargados[nombre] = cargar()
        return _cargados[nombre]


# ---------- Qué idioma es y qué dice ----------
def _detector():
    return _una_vez(CARPETA_WHISPER, lambda: sherpa_onnx.SpokenLanguageIdentification(
        sherpa_onnx.SpokenLanguageIdentificationConfig(
            whisper=sherpa_onnx.SpokenLanguageIdentificationWhisperConfig(
                encoder=f"{CARPETA_WHISPER}/tiny-encoder.int8.onnx",
                decoder=f"{CARPETA_WHISPER}/tiny-decoder.int8.onnx"),
            num_threads=config.HILOS or 4)))


def _reconocedor_espanol():
    return _una_vez(CARPETA_ESPANOL, lambda: sherpa_onnx.OfflineRecognizer.from_nemo_ctc(
        model=f"{CARPETA_ESPANOL}/model.int8.onnx",
        tokens=f"{CARPETA_ESPANOL}/tokens.txt",
        num_threads=config.HILOS or 4))


def es_espanol(frecuencia, muestras):
    stream = _detector().create_stream()
    stream.accept_waveform(frecuencia, muestras)
    return _detector().compute(stream) in PARECIDOS_AL_ESPANOL


def entender_espanol(frecuencia, muestras):
    stream = _reconocedor_espanol().create_stream()
    stream.accept_waveform(frecuencia, muestras)
    _reconocedor_espanol().decode_stream(stream)
    return stream.result.text.strip()


# ---------- Traducir ----------
def separar(texto):
    """Las oraciones de un texto. Las que solo traen signos se quitan: de un "。" suelto salía
    "Nos vemos." y de un "！", "¡Sí!"."""
    return [o for o in FIN_DE_ORACION.split(texto.strip()) if o and re.search(r"\w", o)]


def _traductor(carpeta):
    return _una_vez(carpeta, lambda: (
        # int8_float32 es lo que usa de todos modos; decírselo quita un aviso en inglés
        ctranslate2.Translator(carpeta, compute_type="int8_float32", intra_threads=config.HILOS or 0),
        transformers.AutoTokenizer.from_pretrained(f"{carpeta}/tokenizador")))


def _un_paso(carpeta, oraciones):
    traductor, tok = _traductor(carpeta)
    tokens = [tok.convert_ids_to_tokens(tok.encode(o)) for o in oraciones]
    resultados = traductor.translate_batch(
        tokens,
        beam_size=config.OPUS_BEAM,
        repetition_penalty=1.2,
        no_repeat_ngram_size=3,
        max_decoding_length=max(len(t) for t in tokens) * 3 + 10,
    )
    return [tok.decode(tok.convert_tokens_to_ids(r.hypotheses[0]), skip_special_tokens=True).strip()
            for r in resultados]


def traducir(texto, origen, destino):
    if (origen, destino) not in PASOS:
        raise ValueError(f"No sé traducir de {origen} a {destino}")
    oraciones = separar(texto)
    if not oraciones:
        return ""
    for carpeta in PASOS[origen, destino]:
        oraciones = _un_paso(carpeta, oraciones)
    traducido = ("" if destino == "ja" else " ").join(oraciones)
    if destino == "es" and config.MODO_NINOS:
        traducido = suavizar(traducido, config.INSULTOS_LEVES)
    return traducido


def en_dos_pasos(texto):
    """Japonés → inglés → español para traducir.py, que pone y quita los nombres del glosario.
    Una oración a la vez: con dos juntas, fugumt se comía la segunda."""
    oraciones = separar(texto)
    for carpeta in ANIME_EN_DOS_PASOS if oraciones else []:
        oraciones = _un_paso(carpeta, oraciones)
    return " ".join(oraciones)


def preparar(origen, destino):
    """Carga de una vez lo que necesita esa dirección ("auto", "auto" = las del modo automático),
    para que la primera frase no tarde. Japonés → español solo carga algo con config.DOS_PASOS."""
    automatico = origen == "auto"
    if automatico:
        _detector()
    if automatico or origen == "es":
        _reconocedor_espanol()
    for direccion in [("es", "ja"), ("en", "es")] if automatico else [(origen, destino)]:
        for carpeta in PASOS.get(direccion, []):
            _traductor(carpeta)
    if config.DOS_PASOS and (origen, destino) == ("ja", "es"):
        for carpeta in ANIME_EN_DOS_PASOS:
            _traductor(carpeta)

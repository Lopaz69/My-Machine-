import re
import time
import warnings
import wave
from collections import deque

import config   # antes que ctranslate2 y transformers: trae sus ajustes (OMP_WAIT_POLICY)

import numpy as np
import onnxruntime
import requests
import sherpa_onnx
import ctranslate2
import transformers
from piper import PiperVoice, SynthesisConfig

import glosario
import idiomas
from glosario import GLOSARIO, antes_de_traducir, despues_de_traducir, terminos_en, pistas_en

# "sensevoice" o "reazon". Con 12_comparar_reconocedores.py, en el cap. 1 de JJK,
# ReazonSpeech se comía el principio de 67 frases (sacó 2361 letras contra 3491 de
# SenseVoice). SenseVoice escribe peor los nombres (いたどり, スクナ), eso va en el glosario.
RECONOCEDOR = "sensevoice"
CARPETA_MODELO = "sherpa-onnx-zipformer-ja-reazonspeech-2024-08-01"
CARPETA_SENSEVOICE = "sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17"
VOZ = "es_MX-claude-high"   # cámbiala por la que más les gustó


def cargar_reconocedor():
    if RECONOCEDOR == "sensevoice":
        return sherpa_onnx.OfflineRecognizer.from_sense_voice(
            model=f"{CARPETA_SENSEVOICE}/model.int8.onnx",
            tokens=f"{CARPETA_SENSEVOICE}/tokens.txt",
            language="ja",
            use_itn=True,      # pone puntuación (、。？): ayuda a partir las oraciones
            num_threads=config.HILOS or 4,
        )
    return sherpa_onnx.OfflineRecognizer.from_transducer(
        encoder=f"{CARPETA_MODELO}/encoder-epoch-99-avg-1.int8.onnx",
        decoder=f"{CARPETA_MODELO}/decoder-epoch-99-avg-1.onnx",
        joiner=f"{CARPETA_MODELO}/joiner-epoch-99-avg-1.int8.onnx",
        tokens=f"{CARPETA_MODELO}/tokens.txt",
        num_threads=4,
    )


# SenseVoice a veces separa las palabras con espacios ("ちゃんと 伝え たん だ"), y eso
# rompería el glosario. Quitamos los espacios, menos entre palabras en letras latinas.
ESPACIOS = re.compile(r"(?<![A-Za-z0-9])\s+|\s+(?![A-Za-z0-9])")


def leer_wav(ruta):
    with wave.open(ruta) as f:
        frecuencia = f.getframerate()
        datos = f.readframes(f.getnframes())
    muestras = np.frombuffer(datos, dtype=np.int16).astype(np.float32) / 32768
    return frecuencia, muestras


def entender(reconocedor, frecuencia, muestras, idioma=None):
    """Sin `idioma` (anime): devuelve el texto en japonés.
    Con idioma "ja", "es", "en" o "auto": devuelve (texto, idioma que se habló)."""
    if idioma == "es" or (idioma == "auto" and idiomas.es_espanol(frecuencia, muestras)):
        return idiomas.entender_espanol(frecuencia, muestras), "es"   # SenseVoice no sabe español
    stream = reconocedor.create_stream()
    stream.accept_waveform(frecuencia, muestras)
    reconocedor.decode_stream(stream)
    texto = stream.result.text.strip()
    if idioma == "auto":     # SenseVoice escribe el inglés en letras latinas: así se distinguen
        idioma = "ja" if idiomas.JAPONES.search(texto) else "en"
    if idioma != "en":
        texto = ESPACIOS.sub("", texto)
    return texto if idioma is None else (texto, idioma)


# ---------- PIEZA 2: TRADUCIR (NLLB u opus-mt + glosario) ----------
# Cada traductor se carga solo si se usa: en la Pi (opus-mt) NLLB ocuparía memoria de más
nllb = nllb_tok = opus = opus_tok = None
warnings.filterwarnings("ignore", message="Recommended: pip install sacremoses")   # opus-mt


def cargar_nllb():
    global nllb, nllb_tok
    if nllb is None:
        nllb = ctranslate2.Translator(config.CARPETA_NLLB, intra_threads=config.HILOS or 0)   # 600M o 1.3B: ver config.py
    if nllb_tok is None:
        # El tokenizador va guardado en la carpeta del proyecto: la Pi no necesita internet
        nllb_tok = transformers.AutoTokenizer.from_pretrained("nllb-600m/tokenizador", src_lang="jpn_Jpan")


def cargar_opus():
    global opus, opus_tok
    if opus is None:
        opus = ctranslate2.Translator(config.CARPETA_OPUS, intra_threads=config.HILOS or 0)
        opus_tok = transformers.AutoTokenizer.from_pretrained(f"{config.CARPETA_OPUS}/tokenizador")


if config.MOTOR == "opus":
    if not config.DOS_PASOS:
        cargar_opus()
else:
    cargar_nllb()   # con "qwen" también: es su respaldo si Ollama falla


# El reconocedor no pone puntos, así que a veces junta 2 oraciones en una
# y el traductor se come la segunda mitad. Las partimos en estas palabras.
CONECTORES = ["しかし", "そして", "これは", "一方で", "ところが", "そこで"]
SIGNOS_FINALES = "。！？!?⁉"
MIN_PEDAZO = 8   # caracteres: no partimos si un pedazo queda más corto que esto


def partir_frase(texto):
    """Parte una frase larga en oraciones: después de ⁉/。 y antes de "しかし", "そして", etc."""
    marcado = re.sub(f"([{SIGNOS_FINALES}]+)", r"\1|", texto)
    for conector in CONECTORES:
        marcado = marcado.replace(conector, "|" + conector)
    pedazos = []
    for pedazo in marcado.split("|"):
        if not pedazo.strip():
            continue
        # Si el pedazo anterior o este quedan muy cortos, mejor los dejamos juntos
        if pedazos and (len(pedazos[-1]) < MIN_PEDAZO or len(pedazo) < MIN_PEDAZO):
            pedazos[-1] += pedazo
        else:
            pedazos.append(pedazo)
    return pedazos


# ---------- Qwen (modelo de lenguaje local en Ollama) ----------
# Traduce mucho mejor que NLLB el habla informal y las frases largas (ver 9_comparar_llm.py),
# pero tarda ~1.5 s por frase. Si Ollama falla, usamos NLLB como respaldo.
MOTOR = config.MOTOR       # "qwen" (Ollama), "nllb" u "opus": ver config.py
MODELO_LLM = "gemma3:4b"   # antes qwen2.5:7b: misma velocidad (~1 s), pero Gemma suena más
                            # a doblaje, no mete inglés y usa menos memoria (10_comparar_modelos.py)
URL_OLLAMA = "http://localhost:11434/api/chat"

INSTRUCCIONES = (
    "Eres un traductor de diálogos de anime del japonés al español de México. "
    "El texto viene de un reconocedor de voz: no tiene puntuación, puede juntar "
    "varias oraciones y a veces trae errores. Traduce TODO el contenido, de forma "
    "natural y hablada, como en un doblaje. Las palabras que ya vienen en letras "
    "latinas (romaji) son nombres o términos: déjalas exactamente igual. "
    "NUNCA dejes palabras en japonés ni en inglés: todo debe quedar en español "
    "(por ejemplo, en fútbol 'striker' es 'delantero'). "
    "Esto se va a doblar en vivo: la traducción debe poder decirse en el mismo tiempo "
    "que el original, así que sé breve y directo, como un subtítulo. Si una frase es "
    "muy larga, resúmela sin perder la idea principal. "
    "Escribe solo en letras latinas: nunca uses caracteres chinos ni japoneses; si no "
    "sabes traducir una palabra, escríbela en romaji. "
    "Responde ÚNICAMENTE con la traducción, sin comillas ni explicaciones."
)

# Las últimas frases traducidas: se las pasamos a Qwen para que entienda la escena
contexto = deque(maxlen=3)
CARACTERES_JAPONESES = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff]")


PALABRAS_POR_SEGUNDO = 2.6   # lo que alcanza a decir la voz en español sin atrasarse
                             # (con 2.2 recortaba de más y se perdía el sentido)

# Palabras en inglés que Qwen a veces suelta ("Especially en schools...")
PALABRAS_INGLES = {"the", "and", "is", "are", "there", "this", "that", "with", "of", "to",
                   "especially", "schools", "still", "sleeps", "thinks", "senior", "seniors",
                   "it", "you", "my", "your", "he", "she", "they", "what", "lot"}


def problema_en(espanol):
    """Devuelve qué tiene de malo la traducción ("chino" o "inglés"), o None si está bien."""
    if CARACTERES_JAPONESES.search(espanol):
        return "chino"
    palabras = re.findall(r"[a-záéíóúñü]+", espanol.lower())
    if sum(p in PALABRAS_INGLES for p in palabras) >= 2:
        return "inglés"
    return None


# Las mismas instrucciones en inglés: a Qwen le cuesta menos no mezclar chino así,
# y falla en frases distintas que con las de español (ver prueba con 4 estrategias)
INSTRUCCIONES_INGLES = (
    "You are a professional anime dubbing translator. Translate the Japanese line into "
    "natural, spoken Mexican Spanish. The text comes from speech recognition: no punctuation, "
    "may contain errors. Words already in Latin letters are names: keep them. "
    "Output ONLY the Spanish translation, using only Latin letters. "
    "Never output Chinese, Japanese or English."
)

# Si Qwen mete chino o inglés, reintentamos con OTRA forma de preguntar (repetir
# la misma daba exactamente el mismo error). Cada intento tarda ~0.8 s.
#   (instrucciones, cómo va la frase, temperatura)
INTENTOS = [
    (INSTRUCCIONES, "{}", 0),
    (INSTRUCCIONES_INGLES, "Japanese: {}\nSpanish:", 0),
    (INSTRUCCIONES, "{}", 0.7),     # un poco de variación para que no repita lo mismo
]


def pistas_de_terminos(terminos):
    """Le dice a Gemma qué significa cada término de ESTA frase. Sin esto, "Juryoku" le llegaba
    sin explicación y lo traducía a su manera ("sin entrenamiento", "más poder") o lo borraba
    para cumplir el límite de palabras (12 de 29 frases con términos, prueba 12-28)."""
    if not terminos:
        return ""
    significados = [f"{r} = {e}" for r, e in terminos if r.lower() != e.lower()]
    nombres = [r for r, e in terminos if r.lower() == e.lower()]
    pista = ""
    if significados:
        pista += (" En esta frase vienen estos términos; tradúcelos EXACTAMENTE así: "
                  + "; ".join(significados) + ".")
    if nombres:
        pista += f" Estos son nombres, no los omitas: {', '.join(nombres)}."
    return pista


def traducir_qwen(texto, segundos=None):
    terminos = terminos_en(texto)
    # "objeto maldito de grado especial" son 5 palabras: que no le gane al límite de palabras
    palabras_extra = sum(len(e.split()) - 1 for r, e in terminos)
    pistas = pistas_de_terminos(terminos)
    if pistas_en(texto):    # palabras normales con otro significado en el anime (払う)
        pistas += " Ojo: " + "; ".join(pistas_en(texto)) + "."
    for instrucciones, formato, temperatura in INTENTOS:
        instrucciones += pistas
        if segundos:
            # Un número concreto le funciona mejor a Qwen que solo pedirle "sé breve".
            # Va en las instrucciones y no junto a la frase, porque ahí lo traducía ("lo máximo")
            maximo = max(4, round(segundos * PALABRAS_POR_SEGUNDO)) + palabras_extra
            instrucciones += f" Tu próxima traducción debe tener {maximo} palabras o menos."
        mensajes = [{"role": "system", "content": instrucciones}]
        for japones, espanol in contexto:
            mensajes.append({"role": "user", "content": formato.format(japones)})
            mensajes.append({"role": "assistant", "content": espanol})
        mensajes.append({"role": "user", "content": formato.format(texto)})
        espanol = preguntar_a_ollama(mensajes, temperatura)
        problema = problema_en(espanol)
        if problema is None:
            contexto.append((texto, espanol))
            return espanol
        if problema == "inglés":
            con_ingles = espanol     # se entiende, así que lo guardamos por si nada sale mejor
    if "con_ingles" in locals():
        return con_ingles
    raise ValueError(f"Qwen respondió con caracteres japoneses/chinos: {espanol}")


def preguntar_a_ollama(mensajes, temperatura=0):
    respuesta = requests.post(URL_OLLAMA, json={
        "model": MODELO_LLM,
        "messages": mensajes,
        "stream": False,
        "keep_alive": "60m",                 # que se quede cargado en memoria
        "options": {"temperature": temperatura,  # 0 = siempre la misma traducción, sin inventar
                    "num_predict": 150},     # tope por si se le va la mano (~25 s de voz)
    }, timeout=10)
    respuesta.raise_for_status()
    espanol = respuesta.json()["message"]["content"].strip().strip('"「」')
    # Gemma a veces pone comillas “así”; si las dejamos, las copia en todas las
    # frases siguientes (las ve en el contexto) y Piper no las necesita
    espanol = re.sub(r"[“”«»\"]", "", espanol)
    espanol = " ".join(espanol.split())   # a veces parte la frase en 2 renglones
    # Tampoco dejamos "..." al inicio: si una frase lo trae, Gemma lo copia en todas las siguientes
    espanol = re.sub(r"^(\.{2,}|…)\s*", "", espanol)
    # Si responde solo con una nota entre paréntesis, como "(Afectuoso)", no hay nada que decir
    if re.fullmatch(r"\(.*\)", espanol):
        return ""
    espanol = espanol.replace("，", ", ").replace("。", ". ")   # a veces usa comas chinas
    # Por si acaso repite el aviso del límite ("Máximo 15 palabras: ...")
    return re.sub(r"^\(?m[aá]ximo \d+ palabras\)?:?\s*", "", espanol, flags=re.IGNORECASE)


def traducir(texto_japones, segundos=None, origen="ja", destino="es"):
    """segundos = lo que dura la frase en japonés, para que Qwen no traduzca de más.
    Las demás direcciones (es → ja, es → en, en → es, ja → en) están en idiomas.py."""
    if (origen, destino) != ("ja", "es"):
        return idiomas.traducir(texto_japones, origen, destino)
    limpio = texto_japones.strip()
    glosario.escuchar(limpio)   # con SERIE = "auto", cambia al glosario de la serie que se oye
    # Si solo dijeron un nombre, no hace falta traducir. Sin los signos, porque SenseVoice
    # pone "救呪物。" con punto y así no lo encontraba (Gemma lo tradujo "Magia de invocación")
    solo_nombre = limpio.strip("。、？！?!… ")
    if solo_nombre in GLOSARIO:
        espanol = GLOSARIO[solo_nombre][1]
        return espanol[0].upper() + espanol[1:] + "."
    if MOTOR == "qwen":
        try:
            # Los nombres conocidos van ya en romaji, para que Qwen no los invente
            return despues_de_traducir(traducir_qwen(antes_de_traducir(limpio), segundos))
        except Exception as error:
            print(f"⚠️  Qwen falló, uso NLLB para esta frase: {error}")
    # (Probado 2026-12-07: traducir los pedazos juntos en una sola llamada NO fue más rápido
    # y cambiaba 2-4 de 81 traducciones, así que siguen uno por uno)
    pedazos = partir_frase(limpio)
    traducir_uno = traducir_pedazo_opus if MOTOR == "opus" else traducir_pedazo
    if len(pedazos) > 1:
        return " ".join(traducir_uno(p) for p in pedazos)
    return traducir_uno(limpio)


def traducir_pedazo_opus(texto_japones):
    """opus-mt: unas 8 veces más rápido que NLLB en la Pi. Los nombres van como números."""
    marcas = []
    texto = antes_de_traducir(texto_japones, marcas)
    if config.DOS_PASOS:    # japonés → inglés → español: mejor, pero tarda el doble (config.py)
        return despues_de_traducir(idiomas.en_dos_pasos(texto), marcas)
    cargar_opus()
    tokens = opus_tok.convert_ids_to_tokens(opus_tok.encode(texto))
    resultado = opus.translate_batch(
        [tokens],
        beam_size=config.OPUS_BEAM,
        repetition_penalty=1.2,
        no_repeat_ngram_size=3,
        max_decoding_length=len(tokens) * 3 + 10,
    )
    salida = resultado[0].hypotheses[0]
    espanol = opus_tok.decode(opus_tok.convert_tokens_to_ids(salida), skip_special_tokens=True)
    return despues_de_traducir(espanol, marcas)


def traducir_pedazo(texto_japones):
    cargar_nllb()
    texto = antes_de_traducir(texto_japones)
    tokens = nllb_tok.convert_ids_to_tokens(nllb_tok.encode(texto))
    resultado = nllb.translate_batch(
        [tokens],
        target_prefix=[["spa_Latn"]],
        # 2 = compara 2 traducciones (como siempre); 1 = 16-30 % más rápido, calidad parecida
        beam_size=config.NLLB_BEAM,
        repetition_penalty=1.2,
        no_repeat_ngram_size=3,
        max_decoding_length=len(tokens) * 3 + 10,
    )
    salida = resultado[0].hypotheses[0][1:]   # quitamos la etiqueta "spa_Latn"
    espanol = nllb_tok.decode(nllb_tok.convert_tokens_to_ids(salida))
    return despues_de_traducir(espanol)


# ---------- PIEZA 3: HABLAR (Piper) ----------
# Cada voz se carga UNA sola vez y se queda en memoria.
# Antes se cargaba de nuevo en cada frase y eso tardaba ~1 s extra.
voces_cargadas = {}


def separar_voz(voz):
    """"es_ES-sharvard-medium:F" → ("es_ES-sharvard-medium", "F"). Algunos modelos traen varios
    hablantes (sharvard: un hombre "M" y una mujer "F"); sin ":" se usa el único que trae."""
    modelo, _, hablante = voz.partition(":")
    return modelo, hablante or None


def cargar_voz(voz):
    modelo, _ = separar_voz(voz)   # los hablantes de un mismo modelo lo comparten
    if modelo not in voces_cargadas:
        voces_cargadas[modelo] = PiperVoice.load(f"{modelo}.onnx")
        if config.HILOS:
            # Piper no deja escoger los núcleos al cargar: le cambiamos la sesión (ver config.HILOS)
            opciones = onnxruntime.SessionOptions()
            opciones.intra_op_num_threads, opciones.inter_op_num_threads = config.HILOS, 1
            # Que sus hilos no se queden "dando vueltas" al terminar: estorban al reconocedor
            opciones.add_session_config_entry("session.intra_op.allow_spinning", "0")
            voces_cargadas[modelo].session = onnxruntime.InferenceSession(
                f"{modelo}.onnx", sess_options=opciones, providers=["CPUExecutionProvider"])
    return voces_cargadas[modelo]


def ajustes_de_voz(voz, rapidez):
    """Qué hablante del modelo y qué tan rápido. rapidez 1.0 = normal; 1.3 = 30 % más rápido
    (Piper lo llama "length_scale", al revés)."""
    _, hablante = separar_voz(voz)
    numero = cargar_voz(voz).config.speaker_id_map[hablante] if hablante else None
    return SynthesisConfig(speaker_id=numero, length_scale=1.0 / rapidez)


def hablar(texto, salida="voz_es.wav", voz=VOZ, rapidez=1.0):
    with wave.open(salida, "wb") as archivo:
        cargar_voz(voz).synthesize_wav(texto, archivo, syn_config=ajustes_de_voz(voz, rapidez))
    return salida


# Pedazos de lo que se va a decir: en la Pi, Piper tarda ~0.43 s por cada segundo de voz, y
# una frase larga (9 s de voz) tardaba 4 s en estar lista. Partida en comas y puntos, el primer
# pedazo sale en 1.8 s y los demás se generan mientras suena el anterior (medido 2026-12-16).
PEDAZO_MINIMO = 12   # letras: pedazos más cortos se pegan al de al lado ("Por cierto," + ...)


def partir_para_hablar(texto):
    """Parte el texto en oraciones y comas, sin pedazos de menos de PEDAZO_MINIMO letras.
    Solo corta donde hay un signo seguido de espacio, así "3:00" o "007" no se parten."""
    pedazos, desde = [], 0
    for corte in [m.end() for m in re.finditer(r"[,;:.!?…]+\s+", texto)] + [len(texto)]:
        pedazo, desde = texto[desde:corte].strip(), corte
        if not pedazo:
            continue
        if pedazos and (len(pedazos[-1]) < PEDAZO_MINIMO or len(pedazo) < PEDAZO_MINIMO):
            pedazos[-1] += " " + pedazo
        else:
            pedazos.append(pedazo)
    return pedazos


def hablar_en_memoria(texto, voz=VOZ, rapidez=1.0):
    """Como hablar(), pero sin archivo: devuelve (muestras int16, frecuencia)."""
    voz_cargada = cargar_voz(voz)
    ajustes = ajustes_de_voz(voz, rapidez)
    trozos = [c.audio_int16_array for c in voz_cargada.synthesize(texto, syn_config=ajustes)]
    muestras = np.concatenate(trozos) if trozos else np.zeros(0, dtype=np.int16)
    return muestras, voz_cargada.config.sample_rate


# ---------- PROGRAMA PRINCIPAL ----------
def main():
    print("⏳ Cargando modelos...")
    inicio = time.perf_counter()
    reconocedor = cargar_reconocedor()
    print(f"   Listo en {time.perf_counter() - inicio:.1f} s\n")

    frecuencia, muestras = leer_wav("prueba.wav")
    duracion = len(muestras) / frecuencia

    t = time.perf_counter()
    japones = entender(reconocedor, frecuencia, muestras)
    t_entender = time.perf_counter() - t
    print(f"🇯🇵 {japones}   ({t_entender:.2f} s)")

    t = time.perf_counter()
    espanol = traducir(japones)
    t_traducir = time.perf_counter() - t
    print(f"🇲🇽 {espanol}   ({t_traducir:.2f} s)")

    t = time.perf_counter()
    archivo = hablar(espanol)
    t_hablar = time.perf_counter() - t
    print(f"🔊 Voz generada   ({t_hablar:.2f} s)")

    total = t_entender + t_traducir + t_hablar
    print(f"\n⏱️ Retraso total: {total:.2f} s (para {duracion:.1f} s de audio)")

    # Sirve en Mac, Windows y Linux (antes era afplay, que solo existe en la Mac)
    import sounddevice as sd
    with wave.open(archivo) as f:
        datos = np.frombuffer(f.readframes(f.getnframes()), dtype=np.int16)
        sd.play(datos, f.getframerate())
    sd.wait()


if __name__ == "__main__":
    main()
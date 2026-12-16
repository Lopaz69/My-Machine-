import os
import queue
import re
import sys
import threading
import time
import wave
from datetime import datetime
from difflib import SequenceMatcher

import numpy as np
import sounddevice as sd
import sherpa_onnx

from traducir import (cargar_reconocedor, cargar_voz, entender, traducir, hablar, MOTOR, contexto,
                      hablar_en_memoria, partir_para_hablar)
from dispositivos import elegir_salida, esperar_entrada   # Mac o Raspberry Pi: ver config.py
import boton   # botón de pausa en la Pi, Enter en la terminal
import config

class TerminalYArchivo:
    """Todo lo que se imprime sale en la terminal Y se guarda en un archivo,
    porque en sesiones largas la terminal pierde el principio."""
    def __init__(self, ruta):
        self.terminal = sys.stdout
        self.archivo = open(ruta, "a", encoding="utf-8")

    def write(self, texto):
        self.terminal.write(texto)
        self.archivo.write(texto)
        self.archivo.flush()      # se guarda al momento, aunque cierres con Ctrl + C

    def flush(self):
        self.terminal.flush()


# Siempre en TraductorAnime/registros, aunque corras el programa desde otra carpeta
CARPETA_REGISTROS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "registros")
os.makedirs(CARPETA_REGISTROS, exist_ok=True)
RUTA_REGISTRO = os.path.join(CARPETA_REGISTROS, f"sesion_{datetime.now():%Y-%m-%d_%H-%M}.txt")
sys.stdout = TerminalYArchivo(RUTA_REGISTRO)

FRECUENCIA_MODELO = 16000

# Modo prueba: python 8_personajes.py grabaciones/grabacion.wav
# En vez de escuchar BlackHole, lee la grabación (hecha con grabar.py) a velocidad normal,
# así cada cambio se prueba SIEMPRE con el mismo audio y se pueden comparar los registros.
ARCHIVO_PRUEBA = sys.argv[1] if len(sys.argv) > 1 else None
VOLUMEN_ORIGINAL = 0.3   # el japonés se oye más bajito para que se entienda el español encima
BOCINAS, NOMBRE_BOCINAS = elegir_salida()   # las salidas se eligen en config.py
MIN_SILENCIO = 0.25  # pausa (s) que separa una frase de otra (con 0.4 juntaba a 2 personajes en una frase)
SEGURIDAD_VOZ = 0.6  # Qué tan seguro debe estar el VAD de que es voz. Probado con JJK cap. 1:
                     #  0.6: la mejor. Solo pierde voces bajitas con música ("お前を呪いとして" del final)
                     #  0.5: frases de 5 s o más 38 → 61, pegaba personajes (22:11 Sukuna + Itadori)
                     #  0.4: sí oye las voces bajitas, pero la música entre frases también le parecía
                     #       voz: cortes 🎵 14 → 49, frases de 5 s o más 38 → 76
                     # Para las voces bajitas hay que buscar otra solución, no bajar este número.
MAX_FRASE = 6        # segundos: frase más larga que esto se corta (antes 8)

# Aviso si el audio llega muy bajito (en la Pi no hay pantalla: el aviso es hablado).
# Las grabaciones buenas llegan a 0.34-0.80 cada minuto; la de spy_family con BlackHole
# mal configurado llegaba a 0.01-0.02 y el reconocedor casi no entendía nada.
NIVEL_BAJO = 0.05        # el sonido más fuerte de un minuto por debajo de esto = bajito
MINUTOS_BAJO = 2         # minutos seguidos bajito antes de avisar (una escena callada no cuenta)
REPETIR_AVISO = 10 * 60  # segundos: no repetir el mismo aviso antes de esto
VOZ_AVISOS = "es_MX-ald-medium"

MODELO_HUELLAS = "3dspeaker_speech_campplus_sv_zh_en_16k-common_advanced.onnx"
PARECIDO_MINIMO = 0.5    # de 0 a 1: qué tan parecida debe ser una voz para ser "el mismo personaje"
DURACION_MINIMA = 1.0    # segundos: en frases más cortas la huella no es confiable
DURACION_NUEVO = 1.5     # segundos: solo una frase así de larga puede crear un personaje nuevo

# Pedazos: si el personaje hace una pausa a media frase, el VAD la parte ("死" + "何が違う").
# Un pedazo corto no se traduce luego: se espera un poco por si sigue hablando y se juntan.
# El VAD se da cuenta TARDE de que empezaron a hablar y se comía las primeras sílabas
# ("あいつに言われた通り" → "に言われた通り", "俺の数が増えてきた" → "増えてきた"; con
# seguridad 0.4 igual, ver 11_revisar_minuto.py). Guardamos el audio reciente y le pegamos
# a cada frase lo que sonó justo antes (sin meternos en la frase anterior).
RELLENO_INICIO = 0.5     # segundos de audio que se agregan antes de cada frase
HISTORIAL = 20           # segundos de audio reciente que guardamos para eso

PEDAZO_SEGUNDOS = 1.0    # frase (sin contar el relleno) más corta que esto es pedazo...
PEDAZO_LETRAS = 2        # ...o si el reconocedor sacó 2 letras o menos
JUNTAR_SI_PAUSA = 0.8    # s: si lo siguiente empieza antes de esto, se junta con el pedazo
# s de AUDIO: si en este tiempo nadie habla, el pedazo se traduce solo. Con 0.5 casi nunca
# se juntaban ("そいつ。" + "死ねぞ。" → "Él." + "Que se muerda."): el VAD tarda 0.3 s de voz
# en avisar que alguien habla, así que la siguiente frase "llegaba tarde". Tiene que alcanzar
# para JUNTAR_SI_PAUSA (menos el silencio que ya esperó el VAD) + esos 0.3 s.
ESPERA_PEDAZO = 0.9
KANA = re.compile(r"[぀-ヿ]")   # hiragana y katakana (sin kanji)

# Con música, ruido, quejidos o risas detrás, el VAD cree que el personaje sigue hablando
# y no suelta la frase (hubo frases con 8 s de ruido de más). Por eso, mientras "hay voz",
# revisamos qué palabras van: si ya no salen palabras nuevas, la frase terminó.
REVISAR_CADA = config.REVISAR_CADA   # s: cada cuánto vemos qué palabras lleva la frase (None = nunca)
SIN_PALABRAS_NUEVAS = 1.0    # s: si en este tiempo no hay palabras nuevas, cortamos ahí
MUESTRAS_MINIMAS = int(0.2 * 16000)   # frases de menos de 0.2 s no se mandan al reconocedor

# Volumen automático para el VAD. Probado con prueba.wav: con la voz 30 veces más baja
# el VAD perdía 1 s de la frase, y 100 veces más baja casi toda (el reconocedor sí la
# entendía bien). Por eso las frases bajitas o después de un silencio no se traducían.
NIVEL_OBJETIVO = 0.3   # volumen (pico) al que llevamos el audio que oye el VAD
GANANCIA_MAX = 15.0    # lo más que lo subimos (con ruido puro no inventó voz ni con 30)
BAJADA_NIVEL = 0.5 ** (0.032 / 1)   # el "volumen reciente" baja a la mitad cada 1 s
# (con 3 s, tras una escena fuerte tardaba en subir y la voz bajita se seguía perdiendo)

# Gritos y quejidos: no se traducen, se deja escuchar el audio original
INTERJECCIONES = {"あ", "あっ", "ああ", "あぁ", "うわ", "うわっ", "うわあ", "え", "えっ", "ええ",
                  "おう", "おお", "おっ", "ん", "んっ", "うん", "うう", "くっ", "ぐっ", "はぁ",
                  "はっ", "ふん", "ほう", "って", "ちっ", "ひえ", "ひら", "なよ", "ちょ", "ちょっ",
                  "ハハ", "アハハ", "はは", "あはは"}   # risas (ハハ también es "mamá" y así lo traducía)

# Frases "comodín" que el traductor inventa cuando le llega un pedazo de frase
# (して → "¿Qué es eso?"). Si la frase en japonés es así de corta, mejor no decir nada.
RELLENOS = {"¿Qué es eso?", "No, no es así.", "¿Qué pasa?", "¿Qué quieres decir?",
            "Sí, está bien.", "Sí, es cierto.", "¿Por qué no?", "¿Qué es esto?", "¿Qué quieres?"}
LARGO_RELLENO = 5   # caracteres en japonés

# Respuestas cortas que el traductor inventa de más ("はい" → "Sí, es cierto.")
RESPUESTAS_CORTAS = {"はい": "Sí.", "いや": "No.", "いいえ": "No.",
                     "そうですね": "Así es.", "そうだね": "Así es.", "なんで": "¿Por qué?",
                     "何で": "¿Por qué?", "どうして": "¿Por qué?", "先輩": "Senpai.",
                     "おい": "¡Oye!", "おはよう": "Buenos días.", "ただいま": "Ya llegué.",
                     "よろしく": "Mucho gusto.", "急げ": "¡Rápido!", "もしもし": "¿Bueno?"}

VOCES = config.VOCES   # en la Pi va sin es_AR-daniela-high (muy lenta ahí, ver config.py)


def crear_vad():
    config = sherpa_onnx.VadModelConfig()
    config.silero_vad.model = "silero_vad.onnx"
    config.silero_vad.min_silence_duration = MIN_SILENCIO
    config.silero_vad.min_speech_duration = 0.3
    # Qué tan seguro debe estar de que es voz (0 a 1, normal 0.5). Más alto =
    # ignora mejor el ruido de fondo (público, música), que si no "nunca deja de hablar"
    config.silero_vad.threshold = SEGURIDAD_VOZ
    # Si no encuentra una pausa, corta la frase a los X s y la manda a traducir
    config.silero_vad.max_speech_duration = MAX_FRASE
    config.sample_rate = FRECUENCIA_MODELO
    return sherpa_onnx.VoiceActivityDetector(config, buffer_size_in_seconds=60)


# ---------- Huellas de voz ----------
def crear_extractor():
    config = sherpa_onnx.SpeakerEmbeddingExtractorConfig(model=MODELO_HUELLAS, num_threads=2)
    if not config.validate():
        raise ValueError("No encuentro el modelo de huellas de voz, revisa el nombre del archivo")
    return sherpa_onnx.SpeakerEmbeddingExtractor(config)


def sacar_huella(extractor, muestras):
    stream = extractor.create_stream()
    stream.accept_waveform(sample_rate=FRECUENCIA_MODELO, waveform=muestras)
    stream.input_finished()
    huella = np.array(extractor.compute(stream), dtype=np.float32)
    return huella / np.linalg.norm(huella)   # la "normalizamos" para poder compararlas


huellas = []   # una huella promedio por cada personaje conocido
conteos = []   # cuántas frases lleva cada personaje


def quien_habla(huella, puede_ser_nuevo=True):
    """Devuelve (número de personaje, detalle)."""
    if huellas:
        parecidos = [float(np.dot(huella, h)) for h in huellas]   # parecido coseno
        mejor = int(np.argmax(parecidos))
        if parecidos[mejor] >= PARECIDO_MINIMO:
            # Es alguien conocido: mejoramos su huella promediándola con la nueva
            conteos[mejor] += 1
            huellas[mejor] += (huella - huellas[mejor]) / conteos[mejor]
            huellas[mejor] /= np.linalg.norm(huellas[mejor])
            return mejor, f"parecido {parecidos[mejor]:.2f}"
        if not puede_ser_nuevo:
            # Frase muy corta para confiar en ella: le damos el más parecido,
            # pero sin tocar su huella para no "ensuciarla"
            return mejor, f"dudoso {parecidos[mejor]:.2f}"
    # No se parece a nadie: personaje nuevo
    huellas.append(huella.copy())
    conteos.append(1)
    return len(huellas) - 1, "nuevo"


cola_reproduccion = queue.Queue()

segundos_en_cola = 0.0   # frases que todavía no empiezan a sonar
fin_actual = 0.0         # hora (time.monotonic) en que termina la frase que suena
candado_fila = threading.Lock()
# El reproductor es el ÚNICO hilo que toca sounddevice para la voz. En la Pi, un sd.stop()
# desde otro hilo mientras el reproductor esperaba con sd.wait() lo dejó trabado para
# siempre: después del primer ✂️ ya no sonó ni una frase (sesion_2026-12-15_14-17, 8:36).
# Por eso los demás solo avisan: `cortar` = calla la que suena; `turno` sube al tirar la
# fila, y las frases de un turno viejo ya no se tocan.
cortar = threading.Event()
turno = 0


def segundos_en_fila():
    # max: segundos_en_cola suma y resta decimales y a veces queda en -0.0000000001
    # (el registro decía "fila: -0.0 s")
    return max(0.0, segundos_en_cola) + max(0.0, fin_actual - time.monotonic())


def rapidez_segun_fila():
    """Si la voz se está quedando atrás, que hable más rápido para alcanzar al anime."""
    fila = segundos_en_fila()
    if fila < 1:
        return 1.0
    if fila < 3:
        return 1.2
    return 1.4


MAX_FILA = 6.0   # segundos: si la voz va más atrasada que esto, nos saltamos lo viejo
# Igual antes de traducir: una frase que ya lleva más que esto esperando y con otras detrás
# se salta (traducirla gastaría ~2 s de la Pi en algo que ya no sirve)
MAX_ATRASO = 6.0
# Piper usa espeak-ng, que no aguanta dos hilos a la vez (el traductor y los avisos)
candado_voz = threading.Lock()


def alcanzar_al_anime():
    """Si la voz va muy atrasada, tira las frases que aún no suenan, y si con eso
    no alcanza, corta la que está sonando. Mejor perder frases viejas que oír todo 30 s tarde."""
    global fin_actual
    cortada = False
    with candado_fila:
        if segundos_en_fila() <= MAX_FILA:
            return 0, False
        saltadas = tirar_fila()
        if segundos_en_fila() > MAX_FILA:
            cortar.set()               # la frase que suena es enorme: la cortamos
            fin_actual = time.monotonic()
            cortada = True
    return saltadas, cortada


def tirar_fila():
    """Tira las frases que aún no suenan (llamar con candado_fila). Devuelve cuántas."""
    global segundos_en_cola, turno
    turno += 1   # por si el reproductor ya sacó una de la fila y no ha empezado a tocarla
    tiradas = 0
    while True:
        try:
            datos, frecuencia, _ = cola_reproduccion.get_nowait()
        except queue.Empty:
            return tiradas
        segundos_en_cola -= len(datos) / frecuencia
        tiradas += 1


def leer_audio(ruta):
    with wave.open(ruta) as f:
        frecuencia = f.getframerate()
        datos = np.frombuffer(f.readframes(f.getnframes()), dtype=np.int16)
    return datos, frecuencia


def reproductor():
    global segundos_en_cola, fin_actual
    while True:
        datos, frecuencia, su_turno = cola_reproduccion.get()
        duracion = len(datos) / frecuencia
        with candado_fila:
            segundos_en_cola -= duracion
            if su_turno != turno:
                continue   # la tiraron (pausa o atraso) justo cuando la sacábamos de la fila
            fin_actual = time.monotonic() + duracion
            cortar.clear()
        try:
            sd.play(datos, frecuencia, device=BOCINAS)
            if cortar.wait(duracion):   # espera a que acabe... o a que pidan cortarla
                sd.stop()
            else:
                sd.wait()
        except Exception as error:
            # Si este hilo se muere, ya no suena nada más (ej. desconectaron la bocina USB)
            print(f"⚠️  No pude tocar una frase: {error}\n")


def callar():
    """Al pausar: tira lo que faltaba por decir y corta lo que está sonando."""
    global fin_actual
    with candado_fila:
        tirar_fila()
        cortar.set()
        fin_actual = time.monotonic()


def reproducir_en_bocinas(ruta):
    poner_en_fila(*leer_audio(ruta))


def poner_en_fila(datos, frecuencia, su_turno=None):
    """Pone audio en la fila de la bocina y devuelve su turno. Los pedazos 2, 3... de una
    frase llevan el turno del primero: si tiran la fila a media frase (pausa), ya no suenan."""
    global segundos_en_cola
    with candado_fila:
        if su_turno is None:
            su_turno = turno
        elif su_turno != turno:
            return su_turno   # tiraron la fila mientras generábamos este pedazo
        segundos_en_cola += len(datos) / frecuencia
        cola_reproduccion.put((datos, frecuencia, su_turno))
    return su_turno


cola_audio = queue.Queue()


def abrir_grabacion(ruta):
    """Hace como si la grabación fuera BlackHole: la reproduce en las bocinas (bajito)
    y al mismo tiempo manda cada bloque a cola_audio, al ritmo real del audio."""
    with wave.open(ruta) as f:
        if f.getframerate() != FRECUENCIA_MODELO or f.getnchannels() != 1:
            raise ValueError(f"La grabación debe ser mono de {FRECUENCIA_MODELO} Hz (hazla con grabar.py)")
        datos = np.frombuffer(f.readframes(f.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    posicion = 0

    def al_pedir_audio(outdata, frames, tiempo, status):
        nonlocal posicion
        trozo = datos[posicion:posicion + frames]
        posicion += frames
        outdata[:len(trozo), 0] = trozo * VOLUMEN_ORIGINAL
        outdata[len(trozo):] = 0
        if len(trozo):
            cola_audio.put((time.monotonic(), trozo.copy()))
        if len(trozo) < frames:
            cola_audio.put((time.monotonic(), None))   # None = se acabó la grabación
            raise sd.CallbackStop

    minuto, segundo = divmod(int(len(datos) / FRECUENCIA_MODELO), 60)
    print(f"📼 Probando con la grabación: {ruta}  ({minuto}:{segundo:02d})")
    return sd.OutputStream(device=BOCINAS, channels=1, samplerate=FRECUENCIA_MODELO,
                           dtype="float32", blocksize=1600, callback=al_pedir_audio)


def avisar(texto):
    """Lo imprime y lo dice por la bocina: en la Pi nadie ve la pantalla."""
    print(f"📢 {texto}\n")
    try:
        with candado_voz:
            archivo = hablar(texto, salida="aviso.wav", voz=VOZ_AVISOS)
        reproducir_en_bocinas(archivo)
    except Exception as error:
        print(f"⚠️  No pude decir el aviso: {error}\n")


def main():
    global BOCINAS, NOMBRE_BOCINAS
    print("⏳ Cargando modelos...")
    reconocedor = cargar_reconocedor()
    vad = crear_vad()
    extractor = crear_extractor()
    for voz in VOCES:          # cargamos las voces desde el inicio, no a media escena
        cargar_voz(voz)
    traducir("こんにちは")      # "calentamos" el traductor: la 1ª traducción tarda más
    contexto.clear()           # el saludo de prueba no es parte del anime
    threading.Thread(target=reproductor, daemon=True).start()
    como_pausar = boton.iniciar()
    en_pausa = False
    ventana = 512
    nivel = NIVEL_OBJETIVO   # volumen más alto reciente (para el volumen automático)
    pendiente = np.zeros(0, dtype=np.float32)
    ultimo_personaje = 0
    pedazo = None                        # pedazo de frase esperando continuación
    pedazo_reloj = pedazo_bloque = 0.0   # pedazo_reloj: en segundos de audio (ver `reloj`)
    pedazo_relleno = 0                   # muestras de RELLENO_INICIO al principio del pedazo
    texto_en_curso, hora_cambio, ultima_revision = "", 0.0, 0.0   # para cortar por ruido
    # Reloj del AUDIO (segundos de anime que ya escuchamos), no del reloj de la Mac.
    # Con el de la Mac, mientras Qwen traducía (1-2 s) parecía que "no salían palabras
    # nuevas" y cortaba frases a la mitad sin razón.
    reloj = 0.0
    # Si cortamos una frase por ruido, recordamos cuál era (dónde empezó), cuánto audio
    # y qué texto ya mandamos, para mandar después SOLO lo que siga, sin reiniciar el VAD
    cortado_inicio, cortado_hasta, texto_enviado = None, 0, ""
    # Audio reciente (tal como lo oyó el VAD) para pegar el RELLENO_INICIO a cada frase.
    # Las posiciones son "muestra número N desde que empezó el VAD", igual que vad.front.start
    historial = np.zeros(0, dtype=np.float32)
    historial_desde = 0      # número de muestra de historial[0]
    fin_anterior = 0         # dónde terminó la última frase (para no meternos en ella)

    def con_relleno(inicio, muestras):
        """La frase con el audio que sonó justo antes de que el VAD la detectara."""
        desde = max(inicio - int(RELLENO_INICIO * FRECUENCIA_MODELO), fin_anterior, historial_desde)
        previo = historial[desde - historial_desde:max(desde, inicio) - historial_desde]
        return np.concatenate([previo, np.array(muestras, dtype=np.float32)])
    pedazo_texto = None

    cola_frases = queue.Queue()   # frases ya reconocidas que esperan huella, traducción y voz

    def mandar(frase, hora_bloque, japones, juntada=False, relleno=0):
        cola_frases.put((frase, hora_bloque, japones, juntada, relleno, time.monotonic()))

    def traductor_aparte():
        """Huella, traducción y voz van en este hilo, y el principal solo escucha y reconoce:
        así, mientras se traduce una frase, ya se está reconociendo la siguiente. En la Pi,
        todo en un solo hilo tardaba ~4 s por frase, casi lo que dura cada frase: la fila
        crecía y la voz llegaba 10-30 s tarde (sesion_2026-12-15_14-17)."""
        while True:
            frase, hora_bloque, japones, juntada, relleno, en_fila_desde = cola_frases.get()
            try:
                # Muy atrasada y con otras esperando: mejor saltarla que oír todo tarde
                if not cola_frases.empty() and time.monotonic() - hora_bloque > MAX_ATRASO:
                    print(f"⏭️  Me salté una frase vieja para alcanzar al anime: {japones}\n")
                else:
                    procesar(frase, hora_bloque, japones, juntada, relleno,
                             esperando=time.monotonic() - en_fila_desde)
            finally:
                cola_frases.task_done()

    def procesar(frase, hora_bloque, japones=None, juntada=False, relleno=0, esperando=0.0):
        """Reconoce, decide quién habla, traduce y pone la voz en la fila.
        relleno = muestras del RELLENO_INICIO al principio: le sirven al reconocedor, pero NO
        a la huella de voz (con música o silencio ahí salían 32 personajes en vez de 23)."""
        nonlocal ultimo_personaje
        if boton.pausa.is_set():
            return   # en pausa: se sigue escuchando (para no perder el hilo), pero no se traduce
        try:
            if japones is None:
                japones = entender(reconocedor, FRECUENCIA_MODELO, frase).strip()
            limpio = japones.strip("!?！？。、…ー〜ッっ")
            # Una sola letra en kana ("え", "よ") es ruido; un kanji solo ("誰", "死") sí se traduce
            sola_kana = len(limpio) < 2 and (not limpio or KANA.match(limpio))
            if sola_kana or japones in INTERJECCIONES or limpio in INTERJECCIONES:
                if japones:
                    print(f"🔇 No traduzco (grito o risa): {japones}\n")
                elif len(frase) >= FRECUENCIA_MODELO * 0.5:
                    # Antes esto pasaba sin avisar: así sabremos si se pierden frases aquí
                    print(f"🔇 Oí algo de {len(frase) / FRECUENCIA_MODELO:.1f} s pero no entendí palabras\n")
                return   # ruido, grito o quejido: se queda el audio original

            # ¿Quién habla?
            reloj_piezas = time.monotonic()
            voz_sola = frase[relleno:]
            duracion = len(voz_sola) / FRECUENCIA_MODELO
            if not config.PERSONAJES:
                personaje, detalle = 0, "una sola voz (config.PERSONAJES = False)"
            elif duracion >= DURACION_MINIMA:
                huella = sacar_huella(extractor, voz_sola)
                personaje, detalle = quien_habla(huella, duracion >= DURACION_NUEVO)
            else:
                personaje, detalle = ultimo_personaje, "frase corta, se asume el anterior"
            ultimo_personaje = personaje
            voz = VOCES[personaje % len(VOCES)]
            t_huella = time.monotonic() - reloj_piezas

            reloj_piezas = time.monotonic()
            espanol = RESPUESTAS_CORTAS.get(limpio) or traducir(japones, segundos=duracion)
            t_traducir = time.monotonic() - reloj_piezas
            # Sin letras (solo "¡!" o "..."), Piper no genera audio y truena con
            # "# channels not specified" (pasó 1 vez en sesion_2026-12-01_11-17)
            if not re.search(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9]", espanol):
                print(f"🔇 El traductor no devolvió nada para: {japones} → {espanol!r}\n")
                return
            if espanol.strip().lstrip("- ") in RELLENOS and len(limpio) <= LARGO_RELLENO:
                print(f"🔇 No traduzco (pedazo sin sentido): {japones} → {espanol}\n")
                return   # pedazo de frase sin sentido: se queda el audio original
            saltadas, cortada = alcanzar_al_anime()
            rapidez = rapidez_segun_fila()
            # Por pedazos (comas y puntos): el primero suena en cuanto está listo y los demás
            # se generan mientras tanto (ver partir_para_hablar en traducir.py)
            pedazos = partir_para_hablar(espanol)
            reloj_piezas = time.monotonic()
            su_turno = None
            for pedazo in pedazos:
                with candado_voz:
                    datos, frecuencia = hablar_en_memoria(pedazo, voz=voz, rapidez=rapidez)
                if boton.pausa.is_set():
                    return   # pusieron pausa mientras la traducíamos
                if not len(datos):
                    continue
                if su_turno is None:
                    t_voz = time.monotonic() - reloj_piezas
                    # Atraso = cuánto tiempo pasó desde que el personaje terminó de hablar
                    # (el último audio que recibimos + la pausa que espera el VAD)
                    atraso = time.monotonic() - hora_bloque + MIN_SILENCIO
                    # Pero antes de sonar, esta frase tiene que esperar a las que ya están en fila
                    espera = segundos_en_fila()
                su_turno = poner_en_fila(datos, frecuencia, su_turno)
            if su_turno is None:
                print(f"🔇 Piper no generó audio para: {espanol!r}\n")
                return
            t_voz_total = time.monotonic() - reloj_piezas

            # Todo en un solo print: el hilo principal también imprime y no deben mezclarse
            texto = ""
            if saltadas:
                texto += f"⏭️  Me salté {saltadas} frase(s) atrasada(s) para alcanzar al anime\n\n"
            if cortada:
                texto += "✂️  Corté una frase muy larga que seguía sonando, para alcanzar al anime\n\n"
            if juntada:
                texto += "🔗 Junté un pedazo con la frase que siguió\n"
            minuto, segundo = divmod(int(hora_bloque - inicio), 60)
            texto += (f"🕐 {minuto}:{segundo:02d}   🎭 Personaje {personaje + 1} ({detalle}) → {voz}   "
                      f"🎙️ {duracion:.1f} s\n"
                      f"🇯🇵 {japones}\n"
                      f"🇲🇽 {espanol}\n"
                      f"⏱️  Atraso: {atraso:.1f} s  +  fila: {espera:.1f} s  "
                      f"=  se escucha {atraso + espera:.1f} s tarde  (voz x{rapidez})\n"
                      f"   (esperó {esperando:.1f} · huella {t_huella:.1f} · traducir {t_traducir:.1f}"
                      f" · voz {t_voz:.1f} s"
                      + (f"; {len(pedazos)} pedazos en {t_voz_total:.1f} s" if len(pedazos) > 1 else "")
                      + ")\n")
            print(texto)
        except Exception as error:
            # Si una frase falla, la saltamos y seguimos traduciendo las demás
            print(f"⚠️  Error con una frase, la salto: {error}\n")

    print(f"🔈 La voz en español sale por: {NOMBRE_BOCINAS}")
    print(f"🧠 Traductor: {MOTOR}")
    if ARCHIVO_PRUEBA:
        entrada = abrir_grabacion(ARCHIVO_PRUEBA)
        print("🎧 Reproduciendo la grabación... (Ctrl + C para salir)\n")
    else:
        # Llega ya en mono y a 16000 Hz, junto con la hora en que llegó (para medir el atraso)
        entrada, nombre_entrada = esperar_entrada(
            lambda hora, audio: cola_audio.put((hora, audio)), avisar)
        # Si conectaron el adaptador mientras esperábamos, los números de los aparatos
        # cambiaron: elegimos la salida de nuevo (y, si es el mismo adaptador, sale por ahí)
        BOCINAS, NOMBRE_BOCINAS = elegir_salida()
        print(f"🔈 La voz en español sale por: {NOMBRE_BOCINAS}")
        print(f"🎧 Escuchando {nombre_entrada}... pon el anime. (Ctrl + C para salir)\n")
    if como_pausar:
        print(f"⏯️  Para pausar o seguir: {como_pausar}\n")
    inicio = time.monotonic()   # para mostrar en qué minuto del capítulo va cada frase
    threading.Thread(target=traductor_aparte, daemon=True).start()
    # Volumen de lo que llega (ANTES del volumen automático), minuto por minuto
    nivel_minuto, segundos_minuto, minutos_bajito = 0.0, 0.0, 0
    ultimo_aviso = -REPETIR_AVISO
    with entrada:
        while True:
            hora_bloque, bloque = cola_audio.get()
            if bloque is None:
                break   # se acabó la grabación
            if boton.pausa.is_set() != en_pausa:   # alguien apretó el botón (o Enter)
                en_pausa = boton.pausa.is_set()
                if en_pausa:
                    callar()
                avisar("Pausa." if en_pausa else "Sigo traduciendo.")
            nivel_minuto = max(nivel_minuto, float(np.abs(bloque).max()))
            segundos_minuto += len(bloque) / FRECUENCIA_MODELO
            if segundos_minuto >= 60:
                # Silencio total (tele apagada o en pausa) es normal: no se avisa
                bajito = 0.001 < nivel_minuto < NIVEL_BAJO
                minutos_bajito = minutos_bajito + 1 if bajito else 0
                if minutos_bajito >= MINUTOS_BAJO and reloj - ultimo_aviso >= REPETIR_AVISO:
                    avisar("El audio de la tele llega muy bajito. Sube el volumen de la tele.")
                    ultimo_aviso = reloj
                nivel_minuto, segundos_minuto = 0.0, 0.0
            pendiente = np.concatenate([pendiente, bloque])

            oido = []   # lo que le pasamos al VAD en este bloque, para el historial
            while len(pendiente) >= ventana:
                trozo = pendiente[:ventana]
                pendiente = pendiente[ventana:]
                # Volumen automático: si la escena está bajita (susurros, después de un
                # silencio), subimos el audio para que el VAD sí note que hablan
                nivel = max(float(np.abs(trozo).max()), nivel * BAJADA_NIVEL)
                ganancia = min(GANANCIA_MAX, max(1.0, NIVEL_OBJETIVO / max(nivel, 1e-4)))
                oido.append(trozo * ganancia)
                vad.accept_waveform(oido[-1])
                reloj += ventana / FRECUENCIA_MODELO
            if oido:
                historial = np.concatenate([historial] + oido)
                sobra = len(historial) - HISTORIAL * FRECUENCIA_MODELO
                if sobra > 0:
                    historial, historial_desde = historial[sobra:], historial_desde + sobra

            # Frases que ya terminaron (el VAD encontró la pausa)
            listas = []   # (audio, japonés ya reconocido o None si falta reconocerlo)
            while not vad.empty():
                terminada = con_relleno(vad.front.start, vad.front.samples)
                # Después de con_relleno: el relleno de ESTA frase no debe meterse en la anterior
                fin_anterior = vad.front.start + len(vad.front.samples)
                relleno = len(terminada) - len(vad.front.samples)   # muestras que no son voz
                japones = None
                if vad.front.start == cortado_inicio:
                    # El principio ya se tradujo. Reconocemos la frase COMPLETA y le quitamos
                    # lo ya enviado: el reconocedor con SOLO el final (que empieza a media
                    # oración) se comía palabras ("お前が持っている呪物は…" desapareció así)
                    try:
                        completo = entender(reconocedor, FRECUENCIA_MODELO, terminada).strip()
                        japones = resto_del_texto(completo, texto_enviado)
                        terminada, relleno = terminada[cortado_hasta:], 0
                        if not japones and len(terminada) >= FRECUENCIA_MODELO:
                            # Más de 1 s de voz después del corte y "nada nuevo": segunda
                            # opinión, reconociendo solo ese final
                            japones = entender(reconocedor, FRECUENCIA_MODELO, terminada).strip()
                    except Exception as error:
                        print(f"⚠️  El reconocedor falló con una frase, la salto: {error}\n")
                        japones = ""
                    cortado_inicio = None
                if japones != "":   # "" = después del corte ya no dijo nada nuevo
                    listas.append((terminada, japones, relleno))
                vad.pop()

            # ¿Ya terminó de hablar aunque siga sonando música o ruido?
            if not vad.is_speech_detected():
                texto_en_curso, hora_cambio = "", reloj
            elif REVISAR_CADA and reloj - ultima_revision >= REVISAR_CADA:
                ultima_revision = reloj
                segmento = vad.current_segment
                # Con el mismo relleno que tendrá al terminar, para que cortado_hasta coincida
                completo = con_relleno(segmento.start, segmento.samples)
                ya_cortada = segmento.start == cortado_inicio
                en_curso = completo[cortado_hasta:] if ya_cortada else completo
                if len(en_curso) >= MUESTRAS_MINIMAS:
                    try:
                        # Siempre la frase completa (ver arriba por qué)
                        texto = entender(reconocedor, FRECUENCIA_MODELO, completo).strip()
                    except Exception:
                        texto = texto_en_curso
                    if texto != texto_en_curso:
                        texto_en_curso, hora_cambio = texto, reloj     # sigue hablando
                    elif texto and reloj - hora_cambio >= SIN_PALABRAS_NUEVAS:
                        # Mandamos lo que lleva y NO reiniciamos el VAD: con vad.reset() se
                        # "olvidaba" de la voz y se perdía el inicio de la siguiente frase.
                        # Solo anotamos hasta dónde llegamos para no repetirlo.
                        nuevo = resto_del_texto(texto, texto_enviado if ya_cortada else "")
                        if nuevo:
                            relleno = 0 if ya_cortada else len(completo) - len(segmento.samples)
                            listas.append((en_curso, nuevo, relleno))
                            print("🎵 Ya no hay palabras nuevas (ruido o música): no espero el silencio\n")
                        cortado_inicio, cortado_hasta, texto_enviado = segmento.start, len(completo), texto
                        texto_en_curso, hora_cambio = "", reloj

            # relleno = muestras del RELLENO_INICIO: no cuentan para medir si es un pedazo
            for frase, japones, relleno in listas:
                if len(frase) < MUESTRAS_MINIMAS and not japones:
                    continue   # pedacito sin audio: el reconocedor truena con audio vacío
                ahora = time.monotonic()
                juntada = False

                # ¿Había un pedazo esperando? Si esta frase empezó justo después, van juntas.
                # Con el reloj del AUDIO: con el de la Mac, si Gemma estaba traduciendo otra
                # frase (1-2 s), parecía que la pausa era larguísima y no se juntaban
                if pedazo is not None:
                    pausa = (reloj - (len(frase) - relleno) / FRECUENCIA_MODELO) - pedazo_reloj
                    if pausa <= JUNTAR_SI_PAUSA:
                        silencio = np.zeros(int(0.15 * FRECUENCIA_MODELO), dtype=np.float32)
                        frase = np.concatenate([pedazo, silencio, frase])
                        relleno = pedazo_relleno
                        if japones is not None:
                            japones = pedazo_texto + japones
                        juntada = True
                    else:
                        mandar(pedazo, pedazo_bloque, pedazo_texto, relleno=pedazo_relleno)   # no tenía continuación: va solo
                    pedazo = None

                if japones is None:
                    try:
                        japones = entender(reconocedor, FRECUENCIA_MODELO, frase).strip()
                    except Exception as error:
                        print(f"⚠️  El reconocedor falló con una frase, la salto: {error}\n")
                        continue
                if es_pedazo(frase, japones, relleno):
                    pedazo, pedazo_texto, pedazo_reloj, pedazo_bloque = frase, japones, reloj, hora_bloque
                    pedazo_relleno = relleno
                    continue
                mandar(frase, hora_bloque, japones, juntada, relleno)

            # Si el pedazo se quedó solo (ya nadie está hablando), lo traducimos tal cual
            if (pedazo is not None and not vad.is_speech_detected()
                    and reloj - pedazo_reloj > ESPERA_PEDAZO):
                mandar(pedazo, pedazo_bloque, pedazo_texto, relleno=pedazo_relleno)
                pedazo = None

    # Terminó la grabación: dejamos que acabe de sonar el español que falta
    print("🏁 Se acabó la grabación\n")
    cola_frases.join()   # que se traduzca lo que faltaba
    # Con margen: segundos_en_cola suma y resta decimales y puede quedar en 0.0000000001 aunque
    # ya no falte nada (así se quedó esperando para siempre en la prueba del 2026-12-16)
    while segundos_en_fila() > 0.05:
        time.sleep(0.2)


def resto_del_texto(completo, enviado):
    """Lo que dice `completo` después de lo que ya `enviado`.
    Con frases largas y música, el reconocedor no siempre repite igual el principio:
    a veces cambia letras ("悪いな" → "悪いが") y a veces se lo come completo
    ("そこでこの三十年前の新聞記事です" desapareció y solo quedó lo nuevo).
    Por eso buscamos qué partes de `enviado` aparecen en `completo`:
      - si aparece buena parte, lo nuevo es lo que viene después;
      - si casi no aparece, el reconocedor se olvidó del principio: todo es nuevo."""
    if not enviado:
        return completo
    if completo.startswith(enviado):
        return completo[len(enviado):].strip()
    bloques = [b for b in SequenceMatcher(None, enviado, completo).get_matching_blocks() if b.size >= 2]
    coinciden = sum(b.size for b in bloques)
    if coinciden >= max(2, len(enviado) * 0.5):
        fin = max(b.b + b.size for b in bloques)
        return completo[fin:].strip()
    return completo   # mejor repetir algo que perderlo


def es_pedazo(frase, japones, relleno=0):
    """¿Es un pedazo de frase (o un "えっ") que conviene juntar con lo que sigue?
    relleno = muestras del RELLENO_INICIO al principio de la frase (no son voz)."""
    limpio = japones.strip("!?！？。、…ー〜ッっ")
    if limpio in RESPUESTAS_CORTAS:       # "はい", "おい": frases completas, van luego
        return False
    voz = (len(frase) - relleno) / FRECUENCIA_MODELO
    return voz < PEDAZO_SEGUNDOS or len(limpio) <= PEDAZO_LETRAS


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    print(f"\n👋 Traductor detenido. Personajes detectados: {len(huellas)}")
    print(f"📝 Todo quedó guardado en: {RUTA_REGISTRO}")
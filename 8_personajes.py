import os
import queue
import re
import select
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
from dispositivos import elegir_salida, esperar_entrada
import boton
import idiomas
import config


MODOS_TRADUCCION = {
    "1": ("🔄 Automático (JA→ES | ES→JA | EN→ES)", ("auto", "auto")),
    "2": ("🇯🇵 Japonés  ➔  🇲🇽 Español", ("ja", "es")),
    "3": ("🇲🇽 Español  ➔  🇯🇵 Japonés", ("es", "ja")),
    "4": ("🇲🇽 Español  ➔  🇺🇸 Inglés",  ("es", "en")),
    "5": ("🇺🇸 Inglés   ➔  🇲🇽 Español", ("en", "es")),
    "6": ("🇯🇵 Japonés  ➔  🇺🇸 Inglés",  ("ja", "en")),
}


def configuracion_inicial_terminal():
    """Menú interactivo en terminal para elegir hardware de audio y dirección de traducción."""
    archivo_prueba = sys.argv[1] if len(sys.argv) > 1 else None

    print("\n" + "=" * 60)
    print("🎛️  PASO 1: CONFIGURACIÓN DE AUDIO (RASPBERRY PI 4)")
    print("=" * 60)
    if archivo_prueba:
        print(f"📼 Archivo detectado por argumento: {archivo_prueba}")
        modo_audio = "archivo"
    else:
        print("1. Audífonos con mic (Adaptador USB-Jack 3.5mm) [Pruebas]")
        print("2. Dispositivo USB (Capturadora HDMI / Interfaz / Mic USB)")
        print("3. Jack 3.5mm nativo de la Pi (Solo salida) + Mic USB")
        print("4. Listar dispositivos de audio disponibles")

        while True:
            op_audio = input("\nElige hardware [1-4] (Enter = 3): ").strip() or "3"   # 3 = voz por el auxiliar
            if op_audio == "4":
                print("\nDispositivos detectados:")
                print(sd.query_devices())
                continue
            if op_audio in {"1", "2", "3"}:
                modo_audio = f"modo_{op_audio}"
                break
            print("❌ Opción no válida.")

    print("\n" + "=" * 60)
    print("🌐 PASO 2: DIRECCIÓN DE TRADUCCIÓN")
    print("=" * 60)
    for clave, (etiqueta, _) in MODOS_TRADUCCION.items():
        print(f"{clave}. {etiqueta}")

    while True:
        op_trad = input("\nElige traducción [1-6] (Enter = 1): ").strip() or "1"
        if op_trad in MODOS_TRADUCCION:
            etiqueta_trad, direccion = MODOS_TRADUCCION[op_trad]
            break
        print("❌ Opción no válida.")

    print(f"\n✅ Configurado: {etiqueta_trad}\n")
    return modo_audio, archivo_prueba, direccion


MODO_AUDIO, ARCHIVO_PRUEBA, DIRECCION_INICIAL = configuracion_inicial_terminal()


class TerminalYArchivo:
    """Todo lo que se imprime sale en la terminal Y se guarda en un archivo."""
    def __init__(self, ruta):
        self.terminal = sys.stdout
        self.archivo = open(ruta, "a", encoding="utf-8")

    def write(self, texto):
        self.terminal.write(texto)
        self.archivo.write(texto)
        self.archivo.flush()

    def flush(self):
        self.terminal.flush()


CARPETA_REGISTROS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "registros")
os.makedirs(CARPETA_REGISTROS, exist_ok=True)
RUTA_REGISTRO = os.path.join(CARPETA_REGISTROS, f"sesion_{datetime.now():%Y-%m-%d_%H-%M}.txt")
sys.stdout = TerminalYArchivo(RUTA_REGISTRO)

FRECUENCIA_MODELO = 16000
VOLUMEN_ORIGINAL = 0.3
MIN_SILENCIO = 0.25
SEGURIDAD_VOZ = 0.6
MAX_FRASE = 6

NIVEL_BAJO = 0.05
MINUTOS_BAJO = 2
REPETIR_AVISO = 10 * 60
VOZ_AVISOS = "es_MX-ald-medium"

VOZ_JAPONES = getattr(config, "VOZ_JAPONES", "ja_JP-openjtalk")
VOZ_INGLES = getattr(config, "VOZ_INGLES", "en_US-lessac-medium")

MODELO_HUELLAS = "3dspeaker_speech_campplus_sv_zh_en_16k-common_advanced.onnx"
PARECIDO_MINIMO = 0.5
DURACION_MINIMA = 1.0
DURACION_NUEVO = 1.5

RELLENO_INICIO = 0.5
HISTORIAL = 20

PEDAZO_SEGUNDOS = 1.0
PEDAZO_LETRAS = 2
JUNTAR_SI_PAUSA = 0.8
ESPERA_PEDAZO = 0.9
KANA = re.compile(r"[぀-ヿ]")
JAPONES_CHARS = re.compile(r"[぀-ヿ一-龯]")

REVISAR_CADA = config.REVISAR_CADA
SIN_PALABRAS_NUEVAS = 1.0
MUESTRAS_MINIMAS = int(0.2 * 16000)

NIVEL_OBJETIVO = 0.3
GANANCIA_MAX = 15.0
BAJADA_NIVEL = 0.5 ** (0.032 / 1)

INTERJECCIONES = {"あ", "あっ", "ああ", "あぁ", "うわ", "うわっ", "うわあ", "え", "えっ", "ええ",
                  "おう", "おお", "おっ", "ん", "んっ", "うん", "うう", "くっ", "ぐっ", "はぁ",
                  "はっ", "ふん", "ほう", "って", "ちっ", "ひえ", "ひら", "なよ", "ちょ", "ちょっ",
                  "ハハ", "アハハ", "はは", "あはは", "ah", "oh", "uh", "um", "hm", "hmm", "eh"}

RELLENOS = {"¿Qué es eso?", "No, no es así.", "¿Qué pasa?", "¿Qué quieres decir?",
            "Sí, está bien.", "Sí, es cierto.", "¿Por qué no?", "¿Qué es esto?", "¿Qué quieres?"}
LARGO_RELLENO = 5

RESPUESTAS_CORTAS_JA = {"はい": "Sí.", "いや": "No.", "いいえ": "No.",
                        "そうですね": "Así es.", "そうだね": "Así es.", "なんで": "¿Por qué?",
                        "何で": "¿Por qué?", "どうして": "¿Por qué?", "先輩": "Senpai.",
                        "おい": "¡Oye!", "おはよう": "Buenos días.", "ただいま": "Ya llegué.",
                        "よろしく": "Mucho gusto.", "急げ": "¡Rápido!", "もしもし": "¿Bueno?"}

VOCES = config.VOCES
MAX_FILA = 6.0
MAX_ATRASO = 6.0

NOMBRES_IDIOMA = {
    "ja": "🇯🇵 Japonés",
    "es": "🇲🇽 Español",
    "en": "🇺🇸 Inglés",
}

direccion_actual = DIRECCION_INICIAL
candado_direccion = threading.Lock()


def obtener_direccion():
    with candado_direccion:
        return direccion_actual


def establecer_direccion(origen, destino):
    global direccion_actual
    with candado_direccion:
        direccion_actual = (origen, destino)


# ==============================================================================
# HARDWARE DE AUDIO PARA RASPBERRY PI 4
# ==============================================================================

def elegir_salida_pi(modo):
    dispositivos = sd.query_devices()
    if modo == "modo_3":
        for i, dev in enumerate(dispositivos):
            if dev["max_output_channels"] > 0 and ("Headphones" in dev["name"] or "bcm2835" in dev["name"]):
                return i, dev["name"]
    for i, dev in enumerate(dispositivos):
        if dev["max_output_channels"] > 0 and "USB" in dev["name"]:
            return i, dev["name"]
    return elegir_salida()


def abrir_entrada_pi(modo, callback_audio, fn_avisar):
    dispositivos = sd.query_devices()
    id_entrada = None
    nombre_entrada = "Desconocido"

    for i, dev in enumerate(dispositivos):
        if dev["max_input_channels"] > 0 and "USB" in dev["name"]:
            id_entrada = i
            nombre_entrada = dev["name"]
            break

    if id_entrada is None:
        id_entrada = sd.default.device[0]
        if id_entrada is None or id_entrada < 0:
            fn_avisar("No detecto micrófono. Recuerda que el auxiliar de la Pi es solo salida.")
            return esperar_entrada(callback_audio, fn_avisar)
        nombre_entrada = dispositivos[id_entrada]["name"]

    info = dispositivos[id_entrada]
    freq_nativa = int(info["default_samplerate"])
    canales = min(1, info["max_input_channels"])

    def al_recibir_audio(indata, frames, tiempo, status):
        mono = indata[:, 0].copy()
        if freq_nativa != FRECUENCIA_MODELO:
            factor = freq_nativa / FRECUENCIA_MODELO
            indices = np.arange(0, len(mono), factor).astype(int)
            indices = indices[indices < len(mono)]
            mono = mono[indices]
        callback_audio(time.monotonic(), mono)

    stream = sd.InputStream(
        device=id_entrada,
        channels=canales,
        samplerate=freq_nativa,
        dtype="float32",
        blocksize=int(freq_nativa * 0.032),
        callback=al_recibir_audio
    )
    return stream, f"{nombre_entrada} ({freq_nativa} Hz → {FRECUENCIA_MODELO} Hz)"


BOCINAS, NOMBRE_BOCINAS = elegir_salida_pi(MODO_AUDIO)


# ==============================================================================
# DETECCIÓN Y ENRUTAMIENTO DE IDIOMAS
# ==============================================================================

def detectar_idioma_texto(texto, lang_asr=""):
    lang = (lang_asr or "").replace("<|", "").replace("|>", "").strip().lower()
    if lang in {"ja", "es", "en"}:
        return lang

    if JAPONES_CHARS.search(texto):
        return "ja"

    texto_low = texto.lower()
    if re.search(r"[áéíóúüñ¿¡]", texto_low):
        return "es"

    palabras = set(re.findall(r"\b[a-z]+\b", texto_low))
    comunes_es = {"el", "la", "los", "las", "de", "que", "y", "en", "un", "una", "por", "con",
                  "no", "si", "como", "esta", "pero", "hola", "buenos", "gracias", "quiero", "tengo"}
    comunes_en = {"the", "and", "is", "are", "you", "to", "of", "in", "it", "that", "for",
                  "on", "with", "as", "this", "but", "hello", "thanks", "what", "how", "can"}

    if len(palabras & comunes_es) > len(palabras & comunes_en):
        return "es"
    return "en"


def reconocer_con_idioma(reconocedor, frecuencia, muestras):
    # El español necesita otro reconocedor (idiomas.py): hay que decirle qué idioma esperamos
    resultado = entender(reconocedor, frecuencia, muestras, idioma=obtener_direccion()[0])
    if isinstance(resultado, tuple):
        texto, lang_asr = resultado[0].strip(), resultado[1]
    else:
        texto, lang_asr = str(resultado).strip(), ""

    origen_cfg, _ = obtener_direccion()
    if origen_cfg != "auto":
        idioma = origen_cfg
    else:
        idioma = detectar_idioma_texto(texto, lang_asr)
    return texto, idioma


def traducir_bidireccional(texto, idioma_origen, idioma_destino, segundos=1.0):
    try:
        return traducir(texto, segundos=segundos, origen=idioma_origen, destino=idioma_destino)
    except TypeError:
        return traducir(texto, segundos=segundos)


# ==============================================================================
# VAD Y HUELLAS DE VOZ
# ==============================================================================

def crear_vad():
    cfg = sherpa_onnx.VadModelConfig()
    cfg.silero_vad.model = "silero_vad.onnx"
    cfg.silero_vad.min_silence_duration = MIN_SILENCIO
    cfg.silero_vad.min_speech_duration = 0.3
    cfg.silero_vad.threshold = SEGURIDAD_VOZ
    cfg.silero_vad.max_speech_duration = MAX_FRASE
    cfg.sample_rate = FRECUENCIA_MODELO
    return sherpa_onnx.VoiceActivityDetector(cfg, buffer_size_in_seconds=60)


def crear_extractor():
    cfg = sherpa_onnx.SpeakerEmbeddingExtractorConfig(model=MODELO_HUELLAS, num_threads=2)
    if not cfg.validate():
        raise ValueError("No encuentro el modelo de huellas de voz, revisa el nombre del archivo")
    return sherpa_onnx.SpeakerEmbeddingExtractor(cfg)


def sacar_huella(extractor, muestras):
    stream = extractor.create_stream()
    stream.accept_waveform(sample_rate=FRECUENCIA_MODELO, waveform=muestras)
    stream.input_finished()
    huella = np.array(extractor.compute(stream), dtype=np.float32)
    return huella / np.linalg.norm(huella)


huellas = []
conteos = []


def quien_habla(huella, puede_ser_nuevo=True):
    if huellas:
        parecidos = [float(np.dot(huella, h)) for h in huellas]
        mejor = int(np.argmax(parecidos))
        if parecidos[mejor] >= PARECIDO_MINIMO:
            conteos[mejor] += 1
            huellas[mejor] += (huella - huellas[mejor]) / conteos[mejor]
            huellas[mejor] /= np.linalg.norm(huellas[mejor])
            return mejor, f"parecido {parecidos[mejor]:.2f}"
        if not puede_ser_nuevo:
            return mejor, f"dudoso {parecidos[mejor]:.2f}"
    huellas.append(huella.copy())
    conteos.append(1)
    return len(huellas) - 1, "nuevo"


# ==============================================================================
# COLA DE REPRODUCCIÓN DE VOZ
# ==============================================================================

cola_reproduccion = queue.Queue()
segundos_en_cola = 0.0
fin_actual = 0.0
candado_fila = threading.Lock()
candado_voz = threading.Lock()
cortar = threading.Event()
turno = 0


def segundos_en_fila():
    return max(0.0, segundos_en_cola) + max(0.0, fin_actual - time.monotonic())


def rapidez_segun_fila():
    fila = segundos_en_fila()
    if fila < 1:
        return 1.0
    if fila < 3:
        return 1.2
    return 1.4


def alcanzar_al_anime():
    global fin_actual
    cortada = False
    with candado_fila:
        if segundos_en_fila() <= MAX_FILA:
            return 0, False
        saltadas = tirar_fila()
        if segundos_en_fila() > MAX_FILA:
            cortar.set()
            fin_actual = time.monotonic()
            cortada = True
    return saltadas, cortada


def tirar_fila():
    global segundos_en_cola, turno
    turno += 1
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
                continue
            fin_actual = time.monotonic() + duracion
            cortar.clear()
        try:
            sd.play(datos, frecuencia, device=BOCINAS)
            if cortar.wait(duracion):
                sd.stop()
            else:
                sd.wait()
        except Exception as error:
            print(f"⚠️  No pude tocar una frase: {error}\n")


def callar():
    global fin_actual
    with candado_fila:
        tirar_fila()
        cortar.set()
        fin_actual = time.monotonic()


def reproducir_en_bocinas(ruta):
    poner_en_fila(*leer_audio(ruta))


def poner_en_fila(datos, frecuencia, su_turno=None):
    global segundos_en_cola
    with candado_fila:
        if su_turno is None:
            su_turno = turno
        elif su_turno != turno:
            return su_turno
        segundos_en_cola += len(datos) / frecuencia
        cola_reproduccion.put((datos, frecuencia, su_turno))
    return su_turno


cola_audio = queue.Queue()


def abrir_grabacion(ruta):
    with wave.open(ruta) as f:
        if f.getframerate() != FRECUENCIA_MODELO or f.getnchannels() != 1:
            raise ValueError(f"La grabación debe ser mono de {FRECUENCIA_MODELO} Hz")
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
            cola_audio.put((time.monotonic(), None))
            raise sd.CallbackStop

    minuto, segundo = divmod(int(len(datos) / FRECUENCIA_MODELO), 60)
    print(f"📼 Probando con la grabación: {ruta}  ({minuto}:{segundo:02d})")
    return sd.OutputStream(device=BOCINAS, channels=1, samplerate=FRECUENCIA_MODELO,
                           dtype="float32", blocksize=1600, callback=al_pedir_audio)


def avisar(texto):
    print(f"📢 {texto}\n")
    try:
        with candado_voz:
            archivo = hablar(texto, salida="aviso.wav", voz=VOZ_AVISOS)
        reproducir_en_bocinas(archivo)
    except Exception as error:
        print(f"⚠️  No pude decir el aviso: {error}\n")


def escuchar_comandos_terminal():
    """Hilo en segundo plano para cambiar el modo de traducción (1-6) o pausar (Enter) en vivo."""
    while True:
        try:
            linea = sys.stdin.readline()
            if not linea:
                break
            cmd = linea.strip()
            if cmd in MODOS_TRADUCCION:
                etiqueta, (orig, dest) = MODOS_TRADUCCION[cmd]
                establecer_direccion(orig, dest)
                print(f"\n🔀 Modo de traducción cambiado en vivo a: {etiqueta}\n")
            elif cmd == "":
                if boton.pausa.is_set():
                    boton.pausa.clear()
                else:
                    boton.pausa.set()
            elif cmd.lower() in {"ayuda", "help", "h", "?"}:
                print("\n📌 Comandos disponibles en vivo:")
                for k, (etq, _) in MODOS_TRADUCCION.items():
                    print(f"   [{k}] {etq}")
                print("   [Enter] Pausar / Reanudar\n")
        except Exception:
            break


# ==============================================================================
# BUCLE PRINCIPAL
# ==============================================================================

def main():
    global BOCINAS, NOMBRE_BOCINAS
    print("⏳ Cargando modelos...")
    reconocedor = cargar_reconocedor()
    vad = crear_vad()
    extractor = crear_extractor()

    for voz in VOCES:
        cargar_voz(voz)

    # Cargar voz japonesa
    voz_ja_disponible = False
    try:
        cargar_voz(VOZ_JAPONES)
        voz_ja_disponible = True
        print(f"✅ Voz japonesa lista: {VOZ_JAPONES}")
    except Exception as e:
        print(f"⚠️  Sin voz japonesa ({VOZ_JAPONES}): {e}")

    # Cargar voz inglesa
    voz_en_disponible = False
    try:
        cargar_voz(VOZ_INGLES)   # devuelve la voz ya cargada (no su ruta); si falta, da error
        voz_en_disponible = True
        print(f"✅ Voz inglesa lista: {VOZ_INGLES}")
    except Exception as e:
        print(f"⚠️  Sin voz inglesa ({VOZ_INGLES}): {e}")

    traducir("こんにちは")
    contexto.clear()
    try:
        idiomas.preparar(*obtener_direccion())   # para que la primera frase no tarde
    except Exception as e:
        print(f"⚠️  Faltan modelos para esta dirección: {e}")

    threading.Thread(target=reproductor, daemon=True).start()
    threading.Thread(target=escuchar_comandos_terminal, daemon=True).start()
    boton.iniciar()

    en_pausa = False
    ventana = 512
    nivel = NIVEL_OBJETIVO
    pendiente = np.zeros(0, dtype=np.float32)
    ultimo_personaje = 0
    pedazo = None
    pedazo_reloj = pedazo_bloque = 0.0
    pedazo_relleno = 0
    texto_en_curso, hora_cambio, ultima_revision = "", 0.0, 0.0
    reloj = 0.0
    cortado_inicio, cortado_hasta, texto_enviado = None, 0, ""
    historial = np.zeros(0, dtype=np.float32)
    historial_desde = 0
    fin_anterior = 0
    pedazo_texto = None
    pedazo_lang = "ja"

    def con_relleno(inicio_m, muestras):
        desde = max(inicio_m - int(RELLENO_INICIO * FRECUENCIA_MODELO), fin_anterior, historial_desde)
        previo = historial[desde - historial_desde:max(desde, inicio_m) - historial_desde]
        return np.concatenate([previo, np.array(muestras, dtype=np.float32)])

    cola_frases = queue.Queue()

    def mandar(frase, hora_bloque, texto_rec, lang_orig, juntada=False, relleno=0):
        cola_frases.put((frase, hora_bloque, texto_rec, lang_orig, juntada, relleno, time.monotonic()))

    def resolver_destino(lang_orig):
        origen_cfg, destino_cfg = obtener_direccion()
        if origen_cfg != "auto" and destino_cfg != "auto":
            return origen_cfg, destino_cfg
        mapa_auto = {"ja": "es", "es": "ja", "en": "es"}
        return lang_orig, mapa_auto.get(lang_orig, "es")

    def traductor_aparte():
        while True:
            frase, hora_bloque, texto_rec, lang_orig, juntada, relleno, en_fila_desde = cola_frases.get()
            try:
                if not cola_frases.empty() and time.monotonic() - hora_bloque > MAX_ATRASO:
                    print(f"⏭️  Me salté una frase vieja: {texto_rec}\n")
                else:
                    procesar(frase, hora_bloque, texto_rec, lang_orig, juntada, relleno,
                             esperando=time.monotonic() - en_fila_desde)
            finally:
                cola_frases.task_done()

    def procesar(frase, hora_bloque, texto_rec=None, lang_orig=None, juntada=False, relleno=0, esperando=0.0):
        nonlocal ultimo_personaje
        if boton.pausa.is_set():
            return
        try:
            if texto_rec is None or lang_orig is None:
                texto_rec, lang_orig = reconocer_con_idioma(reconocedor, FRECUENCIA_MODELO, frase)

            limpio = texto_rec.strip("!?！？。、…ー〜ッっ.,")
            sola_kana = (lang_orig == "ja" and len(limpio) < 2 and (not limpio or KANA.match(limpio)))
            if sola_kana or texto_rec.lower() in INTERJECCIONES or limpio.lower() in INTERJECCIONES:
                if texto_rec:
                    print(f"🔇 No traduzco (grito o risa): {texto_rec}\n")
                elif len(frase) >= FRECUENCIA_MODELO * 0.5:
                    print(f"🔇 Oí algo de {len(frase) / FRECUENCIA_MODELO:.1f} s pero no entendí palabras\n")
                return

            reloj_piezas = time.monotonic()
            voz_sola = frase[relleno:]
            duracion = len(voz_sola) / FRECUENCIA_MODELO
            if not config.PERSONAJES:
                personaje, detalle = 0, "una sola voz"
            elif duracion >= DURACION_MINIMA:
                huella = sacar_huella(extractor, voz_sola)
                personaje, detalle = quien_habla(huella, duracion >= DURACION_NUEVO)
            else:
                personaje, detalle = ultimo_personaje, "frase corta"
            ultimo_personaje = personaje
            t_huella = time.monotonic() - reloj_piezas

            lang_orig, lang_dest = resolver_destino(lang_orig)
            etiq_orig = NOMBRES_IDIOMA.get(lang_orig, lang_orig.upper())
            etiq_dest = NOMBRES_IDIOMA.get(lang_dest, lang_dest.upper())

            if lang_dest == "ja":
                if not voz_ja_disponible:
                    print(f"⚠️  Falta voz japonesa ({VOZ_JAPONES}) para pronunciar: {texto_rec}\n")
                    return
                voz = VOZ_JAPONES
            elif lang_dest == "en":
                if not voz_en_disponible:
                    print(f"⚠️  Falta voz inglesa ({VOZ_INGLES}) para pronunciar: {texto_rec}\n")
                    return
                voz = VOZ_INGLES
            else:
                voz = VOCES[personaje % len(VOCES)]

            reloj_piezas = time.monotonic()
            if lang_orig == "ja" and lang_dest == "es" and limpio in RESPUESTAS_CORTAS_JA:
                texto_traducido = RESPUESTAS_CORTAS_JA[limpio]
            else:
                texto_traducido = traducir_bidireccional(
                    texto_rec, idioma_origen=lang_orig, idioma_destino=lang_dest, segundos=duracion
                )
            t_traducir = time.monotonic() - reloj_piezas

            if not texto_traducido or not texto_traducido.strip():
                print(f"🔇 El traductor no devolvió nada para: {texto_rec}\n")
                return
            if lang_dest == "es" and texto_traducido.strip().lstrip("- ") in RELLENOS and len(limpio) <= LARGO_RELLENO:
                print(f"🔇 No traduzco (pedazo sin sentido): {texto_rec} → {texto_traducido}\n")
                return

            saltadas, cortada = alcanzar_al_anime()
            rapidez = rapidez_segun_fila()
            pedazos = partir_para_hablar(texto_traducido) if lang_dest in {"es", "en"} else [texto_traducido]
            reloj_piezas = time.monotonic()
            su_turno = None
            for ped in pedazos:
                with candado_voz:
                    datos, frecuencia = hablar_en_memoria(ped, voz=voz, rapidez=rapidez)
                if boton.pausa.is_set():
                    return
                if not len(datos):
                    continue
                if su_turno is None:
                    t_voz = time.monotonic() - reloj_piezas
                    atraso = time.monotonic() - hora_bloque + MIN_SILENCIO
                    espera = segundos_en_fila()
                su_turno = poner_en_fila(datos, frecuencia, su_turno)
            if su_turno is None:
                print(f"🔇 No se generó audio para: {texto_traducido!r}\n")
                return
            t_voz_total = time.monotonic() - reloj_piezas

            texto = ""
            if saltadas:
                texto += f"⏭️  Me salté {saltadas} frase(s) atrasada(s)\n"
            if cortada:
                texto += "✂️  Corté una frase muy larga\n"
            if juntada:
                texto += "🔗 Junté un pedazo con la frase que siguió\n"
            minuto, segundo = divmod(int(hora_bloque - inicio), 60)
            texto += (f"🕐 {minuto}:{segundo:02d}   🎭 Hablante {personaje + 1} ({detalle}) → 🔊 {voz}   "
                      f"🎙️ {duracion:.1f} s\n"
                      f"{etiq_orig}: {texto_rec}\n"
                      f"{etiq_dest}: {texto_traducido}\n"
                      f"⏱️  Atraso: {atraso:.1f} s  +  fila: {espera:.1f} s  "
                      f"=  {atraso + espera:.1f} s tarde  (voz x{rapidez})\n"
                      f"   (esperó {esperando:.1f} · huella {t_huella:.1f} · traducir {t_traducir:.1f}"
                      f" · voz {t_voz:.1f} s"
                      + (f"; {len(pedazos)} pedazos en {t_voz_total:.1f} s" if len(pedazos) > 1 else "")
                      + ")\n")
            print(texto)
        except Exception as error:
            print(f"⚠️  Error con una frase, la salto: {error}\n")

    print(f"🔈 La voz sale por: {NOMBRE_BOCINAS}")
    print(f"🧠 Traductor: {MOTOR}")
    if MODO_AUDIO == "archivo":
        entrada = abrir_grabacion(ARCHIVO_PRUEBA)
        print("🎧 Reproduciendo la grabación... (Ctrl + C para salir)\n")
    else:
        entrada, nombre_entrada = abrir_entrada_pi(
            MODO_AUDIO,
            lambda hora, audio: cola_audio.put((hora, audio)),
            avisar
        )
        BOCINAS, NOMBRE_BOCINAS = elegir_salida_pi(MODO_AUDIO)
        print(f"🔈 La voz sale por: {NOMBRE_BOCINAS}")
        print(f"🎧 Escuchando {nombre_entrada}... (Ctrl + C para salir)\n")

    print("💡 Tip en vivo: escribe [1-6] + Enter para cambiar idiomas, [Enter] para pausar, o 'ayuda'.\n")

    inicio = time.monotonic()
    threading.Thread(target=traductor_aparte, daemon=True).start()
    nivel_minuto, segundos_minuto, minutos_bajito = 0.0, 0.0, 0
    ultimo_aviso = -REPETIR_AVISO

    with entrada:
        while True:
            hora_bloque, bloque = cola_audio.get()
            if bloque is None:
                break
            if boton.pausa.is_set() != en_pausa:
                en_pausa = boton.pausa.is_set()
                if en_pausa:
                    callar()
                avisar("Pausa." if en_pausa else "Sigo traduciendo.")
            nivel_minuto = max(nivel_minuto, float(np.abs(bloque).max()))
            segundos_minuto += len(bloque) / FRECUENCIA_MODELO
            if segundos_minuto >= 60:
                bajito = 0.001 < nivel_minuto < NIVEL_BAJO
                minutos_bajito = minutos_bajito + 1 if bajito else 0
                if minutos_bajito >= MINUTOS_BAJO and reloj - ultimo_aviso >= REPETIR_AVISO:
                    avisar("El audio llega muy bajito. Sube el volumen.")
                    ultimo_aviso = reloj
                nivel_minuto, segundos_minuto = 0.0, 0.0
            pendiente = np.concatenate([pendiente, bloque])

            oido = []
            while len(pendiente) >= ventana:
                trozo = pendiente[:ventana]
                pendiente = pendiente[ventana:]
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

            listas = []
            while not vad.empty():
                terminada = con_relleno(vad.front.start, vad.front.samples)
                fin_anterior = vad.front.start + len(vad.front.samples)
                relleno = len(terminada) - len(vad.front.samples)
                texto_rec, lang_orig = None, None
                if vad.front.start == cortado_inicio:
                    try:
                        completo, lang_orig = reconocer_con_idioma(reconocedor, FRECUENCIA_MODELO, terminada)
                        texto_rec = resto_del_texto(completo, texto_enviado)
                        terminada, relleno = terminada[cortado_hasta:], 0
                        if not texto_rec and len(terminada) >= FRECUENCIA_MODELO:
                            texto_rec, lang_orig = reconocer_con_idioma(reconocedor, FRECUENCIA_MODELO, terminada)
                    except Exception as error:
                        print(f"⚠️  El reconocedor falló con una frase, la salto: {error}\n")
                        texto_rec = ""
                    cortado_inicio = None
                if texto_rec != "":
                    listas.append((terminada, texto_rec, lang_orig, relleno))
                vad.pop()

            if not vad.is_speech_detected():
                texto_en_curso, hora_cambio = "", reloj
            elif REVISAR_CADA and reloj - ultima_revision >= REVISAR_CADA:
                ultima_revision = reloj
                segmento = vad.current_segment
                completo = con_relleno(segmento.start, segmento.samples)
                ya_cortada = segmento.start == cortado_inicio
                en_curso = completo[cortado_hasta:] if ya_cortada else completo
                if len(en_curso) >= MUESTRAS_MINIMAS:
                    try:
                        texto, lang_curso = reconocer_con_idioma(reconocedor, FRECUENCIA_MODELO, completo)
                    except Exception:
                        texto, lang_curso = texto_en_curso, "ja"
                    if texto != texto_en_curso:
                        texto_en_curso, hora_cambio = texto, reloj
                    elif texto and reloj - hora_cambio >= SIN_PALABRAS_NUEVAS:
                        nuevo = resto_del_texto(texto, texto_enviado if ya_cortada else "")
                        if nuevo:
                            relleno = 0 if ya_cortada else len(completo) - len(segmento.samples)
                            listas.append((en_curso, nuevo, lang_curso, relleno))
                            print("🎵 Ya no hay palabras nuevas (ruido o música): no espero el silencio\n")
                        cortado_inicio, cortado_hasta, texto_enviado = segmento.start, len(completo), texto
                        texto_en_curso, hora_cambio = "", reloj

            for frase, texto_rec, lang_orig, relleno in listas:
                if len(frase) < MUESTRAS_MINIMAS and not texto_rec:
                    continue
                juntada = False

                if pedazo is not None:
                    pausa = (reloj - (len(frase) - relleno) / FRECUENCIA_MODELO) - pedazo_reloj
                    if pausa <= JUNTAR_SI_PAUSA:
                        silencio = np.zeros(int(0.15 * FRECUENCIA_MODELO), dtype=np.float32)
                        frase = np.concatenate([pedazo, silencio, frase])
                        relleno = pedazo_relleno
                        if texto_rec is not None:
                            sep = " " if pedazo_lang in {"es", "en"} else ""
                            texto_rec = pedazo_texto + sep + texto_rec
                            lang_orig = pedazo_lang
                        juntada = True
                    else:
                        mandar(pedazo, pedazo_bloque, pedazo_texto, pedazo_lang, relleno=pedazo_relleno)
                    pedazo = None

                if texto_rec is None or lang_orig is None:
                    try:
                        texto_rec, lang_orig = reconocer_con_idioma(reconocedor, FRECUENCIA_MODELO, frase)
                    except Exception as error:
                        print(f"⚠️  El reconocedor falló con una frase, la salto: {error}\n")
                        continue
                if es_pedazo(frase, texto_rec, relleno):
                    pedazo, pedazo_texto, pedazo_lang = frase, texto_rec, lang_orig
                    pedazo_reloj, pedazo_bloque, pedazo_relleno = reloj, hora_bloque, relleno
                    continue
                mandar(frase, hora_bloque, texto_rec, lang_orig, juntada, relleno)

            if (pedazo is not None and not vad.is_speech_detected()
                    and reloj - pedazo_reloj > ESPERA_PEDAZO):
                mandar(pedazo, pedazo_bloque, pedazo_texto, pedazo_lang, relleno=pedazo_relleno)
                pedazo = None

    print("🏁 Se acabó la grabación\n")
    cola_frases.join()
    while segundos_en_fila() > 0.05:
        time.sleep(0.2)


def resto_del_texto(completo, enviado):
    if not enviado:
        return completo
    if completo.startswith(enviado):
        return completo[len(enviado):].strip()
    bloques = [b for b in SequenceMatcher(None, enviado, completo).get_matching_blocks() if b.size >= 2]
    coinciden = sum(b.size for b in bloques)
    if coinciden >= max(2, len(enviado) * 0.5):
        fin = max(b.b + b.size for b in bloques)
        return completo[fin:].strip()
    return completo


def es_pedazo(frase, texto, relleno=0):
    limpio = texto.strip("!?！？。、…ー〜ッっ.,")
    if limpio in RESPUESTAS_CORTAS_JA:
        return False
    voz = (len(frase) - relleno) / FRECUENCIA_MODELO
    return voz < PEDAZO_SEGUNDOS or len(limpio) <= PEDAZO_LETRAS


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    print(f"\n👋 Traductor detenido. Hablantes detectados: {len(huellas)}")
    print(f"📝 Todo quedó guardado en: {RUTA_REGISTRO}")
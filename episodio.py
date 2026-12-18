"""Reproduce un episodio guardado (video con imagen, o solo audio) y lo dobla al mismo tiempo.

    .venv/bin/python episodio.py capitulo.mp4            japonés → español
    .venv/bin/python episodio.py pelicula.mp4 en es      inglés → español (ver idiomas.py)

Al terminar, las voces se guardan junto al video: la siguiente vez empieza en segundos, sin volver a
traducir, sin pausas y sin calentar la Raspberry. Para doblarlo otra vez en el momento (por ejemplo,
después de cambiar el glosario), se agrega --vivo al final.
Si el nombre del archivo trae el de la serie ("Blue Lock 1.mp4"), usa su glosario desde el principio.
Enter (o el botón) pausa la imagen y el doblaje; Ctrl + C sale.
Necesita mpv y ffmpeg:   sudo apt install -y mpv ffmpeg   (Raspberry Pi; una sola vez, con internet)

Diferencia con 8_personajes.py: ahí el audio llega en vivo, así que la voz siempre sale unos
segundos tarde. Aquí el archivo ya está completo: el traductor va leyendo ADELANTE de la imagen y
cada frase se guarda con el segundo en que habla el personaje, para decirla justo ahí. Si la
Raspberry no alcanza a ir adelante, la imagen se pausa sola un momento y sigue, sin perder frases.
"""
import json
import os
import queue
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime

import numpy as np
import sherpa_onnx
import sounddevice as sd

import boton
import config
import glosario
import idiomas
from dispositivos import elegir_salida

# Traducción en dos pasos: más lenta pero mejor (config.py). Aquí alcanza el tiempo, porque el
# traductor va adelante de la imagen. Antes de importar traducir, para que no cargue el otro.
if config.MOTOR == "opus" and all(os.path.isdir(os.path.join(config.CARPETA, c))
                                  for c in idiomas.ANIME_EN_DOS_PASOS):
    config.DOS_PASOS = True
from traducir import cargar_reconocedor, cargar_voz, contexto, entender, hablar_en_memoria, traducir

FRECUENCIA = 16000
VOLUMEN_ORIGINAL = 67    # escala de mpv (cúbica): 67 = 0.3 del volumen, como en 8_personajes.py

# Segundos de episodio ya doblados que debe haber por delante de la imagen
PARA_EMPEZAR = 20        # antes de empezar, y para seguir después de una pausa automática
MINIMO = 2               # con menos que esto, la imagen se pausa sola
MAXIMO = 120             # con más que esto el traductor descansa (memoria y calor de la Raspberry)

# Mismos valores que 8_personajes.py (ahí está de dónde salió cada uno)
MIN_SILENCIO, SEGURIDAD_VOZ, MAX_FRASE = 0.25, 0.6, 6
RELLENO_INICIO = 0.5
PEDAZO_SEGUNDOS, PEDAZO_LETRAS, JUNTAR_SI_PAUSA = 1.0, 2, 0.8
NIVEL_OBJETIVO, GANANCIA_MAX, BAJADA_NIVEL = 0.3, 15.0, 0.5 ** 0.032
MODELO_HUELLAS = "3dspeaker_speech_campplus_sv_zh_en_16k-common_advanced.onnx"
PARECIDO_MINIMO, DURACION_MINIMA, DURACION_NUEVO = 0.5, 1.0, 1.5
MAX_ATRASO = 6.0         # si la voz ya va más atrasada que esto, la frase se salta
SEPARACION = 0.15        # silencio entre una voz y la siguiente

SIGNOS = "!?！？。、…ー〜ッっ., "
INTERJECCIONES = {"あ", "ああ", "あぁ", "うわ", "うわあ", "え", "ええ", "おう", "おお", "ん", "うん", "うう",
                  "く", "ぐ", "はぁ", "は", "ね", "あは", "ふん", "ほう", "って", "ち", "ひえ", "ひら", "なよ", "ちょ",
                  "ハハ", "アハハ", "はは", "あはは", "ah", "oh", "uh", "um", "hm", "hmm", "eh"}
RELLENOS = {"¿Qué es eso?", "No, no es así.", "¿Qué pasa?", "¿Qué quieres decir?", "Sí, está bien.",
            "Sí, es cierto.", "¿Por qué no?", "¿Qué es esto?", "¿Qué quieres?"}
RESPUESTAS_CORTAS = {"はい": "Sí.", "いや": "No.", "いいえ": "No.", "いいや": "No.", "そうですね": "Así es.",
                     "そうだね": "Así es.", "なんで": "¿Por qué?", "何で": "¿Por qué?",
                     "どうして": "¿Por qué?", "先輩": "Senpai.", "おい": "¡Oye!",
                     "おはよう": "Buenos días.", "ただいま": "Ya llegué.", "よろしく": "Mucho gusto.",
                     "急げ": "¡Rápido!", "もしもし": "¿Bueno?", "もし": "Si...", "いやあ": "Vaya.",
                     "俺は": "Yo..."}


def minutos(segundos):
    return f"{int(segundos) // 60}:{int(segundos) % 60:02d}"


# ---------- El reproductor de video (mpv) ----------
class Reproductor:
    """Abre mpv en pausa y lo controla por un socket: en qué segundo va, pausar y seguir."""

    def __init__(self, ruta, pista):
        self.ruta_socket = os.path.join(tempfile.mkdtemp(prefix="episodio_"), "mpv")
        orden = ["mpv", "--no-config", "--no-terminal", "--pause", "--fullscreen", "--osc=no",
                 "--sid=no", f"--aid={pista + 1}", f"--volume={VOLUMEN_ORIGINAL}",
                 f"--input-ipc-server={self.ruta_socket}"]
        if not config.EN_MAC:
            # Raspberry Pi sin escritorio: la imagen va directo a la pantalla (HDMI), el video se
            # decodifica en su chip y el audio original sale por el auxiliar, igual que la voz
            orden += ["--profile=fast", "--hwdec=v4l2m2m-copy",
                      "--audio-device=alsa/plughw:CARD=Headphones,DEV=0"]
        self.proceso = subprocess.Popen(orden + ["--", ruta], stdin=subprocess.DEVNULL)
        self.conexion, self.recibido, self.numero = None, b"", 0
        limite = time.monotonic() + 20
        while self.conexion is None:
            if not self.abierto() or time.monotonic() > limite:
                raise RuntimeError("mpv no pudo abrir el episodio. Pruébalo solo:  mpv " + ruta)
            try:
                conexion = socket.socket(socket.AF_UNIX)
                conexion.connect(self.ruta_socket)
                conexion.settimeout(5)
                self.conexion = conexion
            except OSError:
                time.sleep(0.1)

    def abierto(self):
        return self.proceso.poll() is None

    def _ordenar(self, *orden):
        """Manda una orden y devuelve su respuesta (None si mpv ya se cerró o aún no hay dato)."""
        self.numero += 1
        try:
            self.conexion.sendall(json.dumps({"command": orden, "request_id": self.numero}).encode() + b"\n")
            while True:
                while b"\n" not in self.recibido:
                    trozo = self.conexion.recv(4096)
                    if not trozo:
                        return None
                    self.recibido += trozo
                renglon, self.recibido = self.recibido.split(b"\n", 1)
                respuesta = json.loads(renglon)
                if respuesta.get("request_id") == self.numero and "error" in respuesta:
                    return respuesta.get("data")   # lo demás son avisos de mpv
        except OSError:
            return None

    def segundo(self):
        return self._ordenar("get_property", "time-pos")

    def pausar(self, si):
        self._ordenar("set_property", "pause", si)

    def cerrar(self):
        if self.abierto():
            self.proceso.terminate()


# ---------- Leer el audio del episodio ----------
def serie_del_nombre(ruta):
    """La serie del glosario que aparece en el nombre del archivo o de su carpeta, o None.
    "Blue-Lock.mp4" → "blue_lock"."""
    simple = lambda texto: re.sub(r"[^a-z0-9]", "", texto.lower())
    nombre = simple("".join(ruta.split(os.sep)[-2:]))
    return next((serie for serie, modulo in glosario.SERIES.items()
                 if simple(serie) in nombre or simple(modulo.NOMBRE) in nombre), None)


def elegir_pista(ruta, origen):
    """Si el video trae varios audios (japonés, inglés...), el del idioma que vamos a traducir."""
    salida = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries",
         "stream=index:stream_tags=language", "-of", "json", ruta],
        capture_output=True, text=True)
    pistas = json.loads(salida.stdout or "{}").get("streams", [])
    if not pistas:
        sys.exit(f"❌ No pude leer el audio de {ruta}. {salida.stderr.strip()}")
    codigos = {"ja": {"jpn", "ja"}, "en": {"eng", "en"}, "es": {"spa", "es"}}.get(origen, set())
    for numero, pista in enumerate(pistas):
        if pista.get("tags", {}).get("language", "").lower() in codigos:
            return numero
    return 0


def frases_del_episodio(ruta, pista):
    """Va leyendo el episodio y entrega (inicio, muestras, relleno, reloj) por cada frase, y
    (None, None, 0, reloj) cada segundo para saber hasta dónde va. Tiempos en segundos."""
    cfg = sherpa_onnx.VadModelConfig()
    cfg.silero_vad.model = "silero_vad.onnx"
    cfg.silero_vad.min_silence_duration = MIN_SILENCIO
    cfg.silero_vad.min_speech_duration = 0.3
    cfg.silero_vad.threshold = SEGURIDAD_VOZ
    cfg.silero_vad.max_speech_duration = MAX_FRASE
    cfg.sample_rate = FRECUENCIA
    vad = sherpa_onnx.VoiceActivityDetector(cfg, buffer_size_in_seconds=60)

    lector = subprocess.Popen(
        ["ffmpeg", "-v", "fatal", "-nostdin", "-i", ruta, "-map", f"0:a:{pista}", "-ac", "1",
         "-ar", str(FRECUENCIA), "-f", "s16le", "-"], stdout=subprocess.PIPE)
    ventana, nivel, leidas, fin_anterior = 512, NIVEL_OBJETIVO, 0, 0
    # Se lee de 32 en 32 ventanas (~1 s). Con 1 s exacto no caben ventanas completas: se rellenaba
    # con silencio cada segundo y la voz se iba atrasando (36 s al final de un episodio)
    bloque = 32 * ventana
    historial, historial_desde = np.zeros(0, dtype=np.float32), 0
    terminado = False
    while not terminado:
        crudo = lector.stdout.read(bloque * 2)
        terminado = len(crudo) < bloque * 2
        audio = np.frombuffer(crudo[:len(crudo) // 2 * 2], dtype=np.int16).astype(np.float32) / 32768
        sobra = -len(audio) % ventana                  # solo en el último bloque
        audio = np.concatenate([audio, np.zeros(sobra, dtype=np.float32)])
        for i in range(0, len(audio), ventana):        # volumen automático para oír voces bajitas
            trozo = audio[i:i + ventana]
            nivel = max(float(np.abs(trozo).max()), nivel * BAJADA_NIVEL)
            audio[i:i + ventana] = trozo * min(GANANCIA_MAX, max(1.0, NIVEL_OBJETIVO / max(nivel, 1e-4)))
            vad.accept_waveform(audio[i:i + ventana])
        leidas += len(audio)
        historial = np.concatenate([historial, audio])[-20 * FRECUENCIA:]
        historial_desde = leidas - len(historial)
        if terminado:
            vad.flush()
        while not vad.empty():
            inicio, voz = vad.front.start, np.array(vad.front.samples, dtype=np.float32)
            vad.pop()
            # El VAD se come las primeras sílabas: le pegamos lo que sonó justo antes
            desde = max(inicio - int(RELLENO_INICIO * FRECUENCIA), fin_anterior, historial_desde)
            previo = historial[desde - historial_desde:max(desde, inicio) - historial_desde]
            fin_anterior = inicio + len(voz)
            yield inicio / FRECUENCIA, np.concatenate([previo, voz]), len(previo), leidas / FRECUENCIA
        yield None, None, 0, leidas / FRECUENCIA
    lector.wait()


# ---------- El doblaje guardado ----------
def archivo_doblaje(ruta, origen, destino):
    return f"{os.path.splitext(ruta)[0]}.{origen}-{destino}.npz"


def guardar_doblaje(archivo, ruta, frases):
    with open(archivo + ".tmp", "wb") as f:
        np.savez(f, video=os.path.getsize(ruta), segundos=[c for c, _, _, _ in frases],
                 largos=[len(d) for _, d, _, _ in frases], frecuencias=[fr for _, _, fr, _ in frases],
                 textos=[t for _, _, _, t in frases], voz=np.concatenate([d for _, d, _, _ in frases]))
        f.flush()
        os.fsync(f.fileno())
    os.replace(archivo + ".tmp", archivo)     # al final: si se apaga a la mitad, no queda uno incompleto


def abrir_doblaje(archivo, ruta):
    """Las frases guardadas, o None si no hay o son de otro video que se llamaba igual."""
    if not os.path.isfile(archivo):
        return None
    try:
        with np.load(archivo) as d:
            if int(d["video"]) != os.path.getsize(ruta):
                return None
            voces = np.split(d["voz"], np.cumsum(d["largos"])[:-1])
            return list(zip(d["segundos"].tolist(), voces, d["frecuencias"].tolist(), d["textos"].tolist()))
    except Exception as error:
        print(f"⚠️  No pude abrir el doblaje guardado, lo hago de nuevo: {error}")
        return None


class DoblajeGuardado:
    """Hace el papel de Doblaje cuando las voces ya están hechas: no carga ningún modelo."""
    terminado, error, listo_hasta = True, None, float("inf")

    def __init__(self, frases):
        self.imagen_en = 0.0
        self.frases = queue.Queue()
        for frase in frases:
            self.frases.put(frase)


# ---------- El traductor, que va adelante de la imagen ----------
class Doblaje:
    def __init__(self, ruta, pista, origen, destino):
        self.ruta, self.pista, self.origen, self.destino = ruta, pista, origen, destino
        self.hechas = []                # todas las frases, para guardarlas al final
        self.frases = queue.Queue()     # (segundo en que se dice, muestras, frecuencia, texto)
        self.listo_hasta = 0.0          # hasta qué segundo del episodio ya está doblado
        self.imagen_en = 0.0            # en qué segundo va la imagen
        self.terminado = False
        self.error = None
        self.voz_libre = 0.0            # en qué segundo termina la última voz
        self.huellas, self.conteos, self.ultimo = [], [], 0

        print("⏳ Cargando modelos...")
        self.reconocedor = cargar_reconocedor()
        if config.PERSONAJES and destino == "es":
            self.extractor = sherpa_onnx.SpeakerEmbeddingExtractor(
                sherpa_onnx.SpeakerEmbeddingExtractorConfig(model=MODELO_HUELLAS, num_threads=config.HILOS or 2))
        self.voces = {"ja": [config.VOZ_JAPONES], "en": [config.VOZ_INGLES]}.get(destino, config.VOCES)
        for voz in self.voces:
            cargar_voz(voz)
        if (origen, destino) == ("ja", "es"):
            traducir("こんにちは")
            contexto.clear()
        idiomas.preparar(origen, destino)

    def quien_habla(self, voz):
        duracion = len(voz) / FRECUENCIA
        if len(self.voces) == 1 or not config.PERSONAJES or duracion < DURACION_MINIMA:
            return self.ultimo
        stream = self.extractor.create_stream()
        stream.accept_waveform(sample_rate=FRECUENCIA, waveform=voz)
        stream.input_finished()
        huella = np.array(self.extractor.compute(stream), dtype=np.float32)
        huella /= np.linalg.norm(huella)
        parecidos = [float(np.dot(huella, h)) for h in self.huellas]
        mejor = int(np.argmax(parecidos)) if parecidos else None
        if mejor is not None and parecidos[mejor] >= PARECIDO_MINIMO:
            self.conteos[mejor] += 1
            self.huellas[mejor] += (huella - self.huellas[mejor]) / self.conteos[mejor]
            self.huellas[mejor] /= np.linalg.norm(self.huellas[mejor])
        elif mejor is None or duracion >= DURACION_NUEVO:
            self.huellas.append(huella)
            self.conteos.append(1)
            mejor = len(self.huellas) - 1
        self.ultimo = mejor
        return mejor

    def doblar(self, inicio, muestras, relleno, texto):
        limpio = texto.strip(SIGNOS)
        if not limpio or limpio.lower() in INTERJECCIONES:
            return                                     # gritos y risas: se oye el original
        voz_sola = muestras[relleno:]
        personaje = self.quien_habla(voz_sola)
        if (self.origen, self.destino) == ("ja", "es") and limpio in RESPUESTAS_CORTAS:
            traducido = RESPUESTAS_CORTAS[limpio]
        else:
            traducido = traducir(texto, len(voz_sola) / FRECUENCIA, origen=self.origen, destino=self.destino)
        if not re.search(r"\w", traducido or "") or (traducido.lstrip("- ") in RELLENOS and len(limpio) <= 5):
            return
        atraso = max(0.0, self.voz_libre - inicio)     # la voz anterior todavía no acaba
        if atraso > MAX_ATRASO:
            print(f"⏭️  {minutos(inicio)} saltada, la voz va muy atrasada: {traducido}")
            return
        rapidez = 1.0 if atraso < 1 else 1.2 if atraso < 3 else 1.4
        voz = self.voces[personaje % len(self.voces)]
        datos, frecuencia = hablar_en_memoria(traducido, voz=voz, rapidez=rapidez)
        if not len(datos):
            return
        cuando = inicio + atraso
        self.voz_libre = cuando + len(datos) / frecuencia + SEPARACION
        frase = (cuando, datos, frecuencia,
                 f"🕐 {minutos(inicio)}  🎭 {personaje + 1} ({voz}, x{rapidez}, {atraso:.1f} s después)\n"
                 f"   {texto}\n   {traducido}")
        self.frases.put(frase)
        self.hechas.append(frase)

    def trabajar(self):
        pedazo = None     # frase muy corta: se espera a ver si el personaje sigue hablando
        try:
            for inicio, muestras, relleno, reloj in frases_del_episodio(self.ruta, self.pista):
                if inicio is not None:
                    if pedazo is not None:
                        p_inicio, p_muestras, p_relleno, p_texto, p_fin = pedazo
                        pedazo = None
                        if inicio - p_fin <= JUNTAR_SI_PAUSA:
                            silencio = np.zeros(int(0.15 * FRECUENCIA), dtype=np.float32)
                            muestras = np.concatenate([p_muestras, silencio, muestras])
                            inicio, relleno = p_inicio, p_relleno
                        else:
                            self.intentar(p_inicio, p_muestras, p_relleno, p_texto)
                    texto = self.leer(muestras)
                    voz = (len(muestras) - relleno) / FRECUENCIA
                    limpio = texto.strip(SIGNOS)
                    if limpio not in RESPUESTAS_CORTAS and (voz < PEDAZO_SEGUNDOS or len(limpio) <= PEDAZO_LETRAS):
                        pedazo = (inicio, muestras, relleno, texto, inicio + voz)
                    else:
                        self.intentar(inicio, muestras, relleno, texto)
                elif pedazo is not None and reloj - pedazo[4] > MAX_FRASE + 2:
                    self.intentar(*pedazo[:4])
                    pedazo = None
                # Puede haber una frase empezada que aún no acaba: hasta ahí no está listo
                self.listo_hasta = reloj - MAX_FRASE - 1
                if pedazo is not None:
                    self.listo_hasta = min(self.listo_hasta, pedazo[0])
                while self.listo_hasta - self.imagen_en > MAXIMO:
                    time.sleep(0.5)
            if pedazo is not None:
                self.intentar(*pedazo[:4])
        except Exception as error:
            self.error = error
        self.terminado = True
        if self.hechas and not self.error:
            try:
                guardar_doblaje(archivo_doblaje(self.ruta, self.origen, self.destino), self.ruta, self.hechas)
            except OSError as error:
                print(f"⚠️  No pude guardar el doblaje: {error}")

    def leer(self, muestras):
        try:
            return entender(self.reconocedor, FRECUENCIA, muestras, idioma=self.origen)[0]
        except Exception as error:
            print(f"⚠️  No entendí una frase, la salto: {error}")
            return ""

    def intentar(self, *frase):
        try:
            self.doblar(*frase)
        except Exception as error:
            print(f"⚠️  Error con una frase, la salto: {error}")


# ---------- Programa principal ----------
def main():
    vivo = "--vivo" in sys.argv
    datos = [a for a in sys.argv[1:] if a != "--vivo"]
    if len(datos) not in (1, 3):
        sys.exit("Uso:  .venv/bin/python episodio.py capitulo.mp4   (o con idiomas:  ... pelicula.mp4 en es)")
    ruta = os.path.abspath(datos[0])
    origen, destino = datos[1:] or ("ja", "es")
    if not os.path.isfile(ruta):
        sys.exit(f"❌ No encuentro el archivo {ruta}")
    if (origen, destino) != ("ja", "es") and (origen, destino) not in idiomas.PASOS:
        sys.exit(f"❌ No sé traducir de {origen} a {destino}")
    faltan = [p for p in ("mpv", "ffmpeg", "ffprobe") if shutil.which(p) is None]
    if faltan:
        sys.exit(f"❌ Falta instalar {', '.join(faltan)}. Con internet:  sudo apt install -y mpv ffmpeg")
    os.chdir(config.CARPETA)     # los modelos se buscan en la carpeta del proyecto

    serie = serie_del_nombre(ruta) if config.SERIE == "auto" and origen == "ja" else None
    if serie:
        config.SERIE = serie         # fija; si no, hay que esperar a oír dos nombres de la serie
        glosario.activar(serie)
        print(f"📺 Uso el glosario de {glosario.SERIES[serie].NOMBRE} (por el nombre del archivo)")

    bocinas, nombre_bocinas = elegir_salida()
    pista = elegir_pista(ruta, origen)
    guardado = None if vivo else abrir_doblaje(archivo_doblaje(ruta, origen, destino), ruta)
    if guardado:
        print("💾 Este episodio ya está doblado: uso las voces guardadas. Para doblarlo otra vez: --vivo")
    doblaje = DoblajeGuardado(guardado) if guardado else Doblaje(ruta, pista, origen, destino)
    os.makedirs("registros", exist_ok=True)
    registro = open(f"registros/episodio_{datetime.now():%Y-%m-%d_%H-%M-%S}.txt", "w", encoding="utf-8")
    pausar_con = boton.iniciar()
    print(f"🔈 La voz sale por: {nombre_bocinas}" + (f"   ⏸️  Pausa con {pausar_con}" if pausar_con else ""))
    if not guardado:
        print("⏳ Preparando el principio del episodio...")
        threading.Thread(target=doblaje.trabajar, daemon=True).start()

    def preparado(segundos):
        return doblaje.terminado or doblaje.listo_hasta - doblaje.imagen_en >= segundos

    while not preparado(PARA_EMPEZAR):
        time.sleep(0.1)
    if doblaje.error:
        sys.exit(f"❌ {doblaje.error}")

    reproductor = Reproductor(ruta, pista)
    esperando = en_pausa = True      # abre en pausa; abajo se quita
    siguiente, pausas = None, 0
    try:
        while reproductor.abierto():
            segundo = reproductor.segundo()
            if segundo is not None:
                doblaje.imagen_en = segundo
            if not esperando and not preparado(MINIMO):
                esperando, pausas = True, pausas + 1
                print(f"⏳ {minutos(doblaje.imagen_en)} La imagen espera a que el traductor se adelante...")
            elif esperando and preparado(PARA_EMPEZAR):
                esperando = False
            if (esperando or boton.pausa.is_set()) != en_pausa:
                en_pausa = not en_pausa
                reproductor.pausar(en_pausa)
            if siguiente is None and not doblaje.frases.empty():
                siguiente = doblaje.frases.get()
            if siguiente is not None and not en_pausa and segundo is not None and segundo >= siguiente[0]:
                cuando, datos, frecuencia, texto = siguiente
                siguiente = None
                sd.play(datos, frecuencia, device=bocinas)
                adelante = "doblaje guardado" if guardado else f"traductor {doblaje.listo_hasta - segundo:.0f} s adelante"
                renglon = f"{texto}\n   ⏱️ sincronía {segundo - cuando:+.2f} s · {adelante}\n"
                print(renglon)
                registro.write(renglon + "\n")
                registro.flush()
            time.sleep(0.03)
        sd.wait()     # la última frase
        if doblaje.error:
            print(f"❌ El traductor se detuvo: {doblaje.error}")
        print(f"🏁 Terminó el episodio. La imagen tuvo que esperar {pausas} veces. Registro: {registro.name}")
    except KeyboardInterrupt:
        sd.stop()
        print("\n👋 Detenido.")
    finally:
        reproductor.cerrar()


if __name__ == "__main__":
    main()
    sys.stdout.flush()
    os._exit(0)     # el traductor puede ir a media frase: con una salida normal decía "Aborted"

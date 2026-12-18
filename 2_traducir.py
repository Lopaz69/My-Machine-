import os

import re

import subprocess

import wave

import numpy as np

import sherpa\_onnx

import argostranslate.translate



try:

&#x20;   from glosario import aplicar\_glosario

except ImportError:

&#x20;   def aplicar\_glosario(texto):

&#x20;       return texto



try:

&#x20;   import pyopenjtalk

&#x20;   TIENE\_OPENJTALK = True

except ImportError:

&#x20;   TIENE\_OPENJTALK = False



MOTOR = "Argos Translate + SenseVoice + Piper/OpenJTalk"

contexto = \[]



\# Ruta de la carpeta del modelo SenseVoice descargado

CARPETA\_SENSEVOICE = "sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17"

\# Carpeta donde guardas tus modelos .onnx de Piper en español

CARPETA\_VOCES = os.path.dirname(os.path.abspath(\_\_file\_\_))



\_voces\_cargadas = {}





\# ==============================================================================

\# 1. RECONOCIMIENTO DE VOZ MULTILINGÜE (JA / ES / EN)

\# ==============================================================================



def cargar\_reconocedor():

&#x20;   """Carga SenseVoice (detecta automáticamente Japonés, Español e Inglés)."""

&#x20;   modelo = os.path.join(CARPETA\_SENSEVOICE, "model.int8.onnx")

&#x20;   tokens = os.path.join(CARPETA\_SENSEVOICE, "tokens.txt")



&#x20;   if not os.path.exists(modelo):

&#x20;       raise FileNotFoundError(

&#x20;           f"No encuentro {modelo}. Descarga y descomprime sherpa-onnx-sense-voice."

&#x20;       )



&#x20;   return sherpa\_onnx.OfflineRecognizer.from\_sense\_voice(

&#x20;       model=modelo,

&#x20;       tokens=tokens,

&#x20;       num\_threads=3,

&#x20;       use\_itn=True,

&#x20;       language="auto",   # Detecta automáticamente ja, es, en

&#x20;   )





def entender(reconocedor, frecuencia, muestras):

&#x20;   """Devuelve (texto\_limpio, codigo\_idioma) -> ej. ('Hola', 'es')."""

&#x20;   stream = reconocedor.create\_stream()

&#x20;   stream.accept\_waveform(frecuencia, muestras)

&#x20;   reconocedor.decode\_stream(stream)

&#x20;   res = stream.result



&#x20;   texto = res.text.strip()

&#x20;   # SenseVoice entrega etiquetas como '<|ja|>', '<|es|>', '<|en|>'

&#x20;   lang\_raw = getattr(res, "lang", "")

&#x20;   lang = lang\_raw.replace("<|", "").replace("|>", "").strip().lower()



&#x20;   # Limpiar posibles etiquetas residuales en el texto

&#x20;   texto = re.sub(r"<\\|.\*?\\|>", "", texto).strip()



&#x20;   if lang not in {"ja", "es", "en"}:

&#x20;       if re.search(r"\[぀-ヿ一-龯]", texto):

&#x20;           lang = "ja"

&#x20;       elif re.search(r"\[áéíóúüñ¿¡]", texto.lower()):

&#x20;           lang = "es"

&#x20;       else:

&#x20;           lang = "en"



&#x20;   return texto, lang





\# ==============================================================================

\# 2. TRADUCCIÓN BIDIRECCIONAL (JA -> ES | ES -> JA | EN -> ES)

\# ==============================================================================



def traducir(texto, segundos=1.0, origen="ja", destino="es"):

&#x20;   """Traduce usando Argos Translate en la dirección solicitada."""

&#x20;   if not texto or origen == destino:

&#x20;       return texto



&#x20;   # Argos Translate realiza automáticamente el puente vía inglés si es necesario

&#x20;   # (ej. ja -> en -> es  o  es -> en -> ja)

&#x20;   traduccion = argostranslate.translate.translate(texto, origen, destino)



&#x20;   if destino == "es":

&#x20;       traduccion = aplicar\_glosario(traduccion)



&#x20;   contexto.append((origen, destino, texto, traduccion))

&#x20;   if len(contexto) > 10:

&#x20;       contexto.pop(0)



&#x20;   return traduccion.strip()





\# ==============================================================================

\# 3. SÍNTESIS DE VOZ (PIPER PARA ESPAÑOL / OPENJTALK PARA JAPONÉS)

\# ==============================================================================



def cargar\_voz(nombre\_voz):

&#x20;   """Verifica y registra la ruta del modelo Piper o OpenJTalk."""

&#x20;   if nombre\_voz == "ja\_JP-openjtalk" or nombre\_voz.startswith("ja\_JP"):

&#x20;       \_voces\_cargadas\[nombre\_voz] = "openjtalk"

&#x20;       return "openjtalk"



&#x20;   ruta\_onnx = os.path.join(CARPETA\_VOCES, f"{nombre\_voz}.onnx")

&#x20;   if not os.path.exists(ruta\_onnx):

&#x20;       # Buscar también dentro de subcarpeta 'voces/' por si las tienes organizadas ahí

&#x20;       alt = os.path.join(CARPETA\_VOCES, "voces", f"{nombre\_voz}.onnx")

&#x20;       if os.path.exists(alt):

&#x20;           ruta\_onnx = alt



&#x20;   \_voces\_cargadas\[nombre\_voz] = ruta\_onnx

&#x20;   return ruta\_onnx





def partir\_para\_hablar(texto):

&#x20;   """Divide frases largas en español por signos de puntuación para bajar la latencia."""

&#x20;   partes = re.split(r"(?<=\[.!?;:])\\s+", texto.strip())

&#x20;   return \[p for p in partes if p]





def hablar\_en\_memoria(texto, voz="es\_MX-ald-medium", rapidez=1.0):

&#x20;   """Genera el audio (numpy int16, frecuencia) en memoria sin escribir archivos."""

&#x20;   if not texto.strip():

&#x20;       return np.zeros(0, dtype=np.int16), 22050



&#x20;   # --- MODO JAPONÉS (cuando hablas Español -> Japonés) ---

&#x20;   if voz.startswith("ja\_JP") or \_voces\_cargadas.get(voz) == "openjtalk":

&#x20;       if not TIENE\_OPENJTALK:

&#x20;           raise RuntimeError("pyopenjtalk no está instalado (pip install pyopenjtalk)")

&#x20;       audio\_float, sr = pyopenjtalk.tts(texto, speed=rapidez)

&#x20;       audio\_int16 = np.clip(audio\_float, -32768, 32767).astype(np.int16)

&#x20;       return audio\_int16, sr



&#x20;   # --- MODO ESPAÑOL (Piper TTS) ---

&#x20;   ruta\_modelo = \_voces\_cargadas.get(voz) or cargar\_voz(voz)

&#x20;   length\_scale = str(round(1.0 / max(0.5, rapidez), 2))



&#x20;   # Ejecutar piper leyendo PCM crudo directo por stdout

&#x20;   comando = \[

&#x20;       "piper",

&#x20;       "--model", ruta\_modelo,

&#x20;       "--length\_scale", length\_scale,

&#x20;       "--output-raw"

&#x20;   ]

&#x20;   proceso = subprocess.run(

&#x20;       comando,

&#x20;       input=texto.encode("utf-8"),

&#x20;       stdout=subprocess.PIPE,

&#x20;       stderr=subprocess.DEVNULL

&#x20;   )

&#x20;   datos = np.frombuffer(proceso.stdout, dtype=np.int16)

&#x20;   return datos, 22050





def hablar(texto, salida="aviso.wav", voz="es\_MX-ald-medium", rapidez=1.0):

&#x20;   """Guarda el audio sintetizado en un archivo WAV (usado para los avisos del sistema)."""

&#x20;   datos, frecuencia = hablar\_en\_memoria(texto, voz=voz, rapidez=rapidez)

&#x20;   with wave.open(salida, "wb") as f:

&#x20;       f.setnchannels(1)

&#x20;       f.setsampwidth(2)

&#x20;       f.setframerate(frecuencia)

&#x20;       f.writeframes(datos.tobytes())

&#x20;   return salida


# TraductorAnime

Dobla al español, en vivo y con voz, el anime japonés que se ve en una tele. Escucha el audio,
lo pasa a texto, lo traduce y lo dice en español con una voz distinta para cada personaje,
unos 2 segundos después del original en la Mac y unos 6 en la Raspberry Pi 4. Todo corre en
el equipo, sin internet ni pagos.

- **Equipo final:** Raspberry Pi 4 Model B de 4 GB, conectada a la tele por un adaptador de audio USB.
- **Pruebas:** Mac (escuchando Crunchyroll por BlackHole) o Windows (por VB-CABLE).

## Cómo funciona

1. **Audio:** BlackHole en la Mac, VB-CABLE en Windows o el adaptador USB en la Pi (`dispositivos.py`, `config.py`).
2. **Detector de voz:** Silero VAD decide dónde empieza y termina cada frase.
3. **Reconocedor:** SenseVoice pasa el japonés a texto (~0.1 s por frase en la Mac, ~2 s en la Pi).
4. **Personajes:** CAM++ saca una huella de voz para darle a cada personaje siempre la misma voz.
5. **Glosario:** nombres y términos de la serie (`glosarios/general.py` + uno por serie). Con
   `SERIE = "auto"` el programa reconoce la serie por los nombres que oye y activa su glosario;
   una serie sin glosario se queda con el general.
6. **Traductor:** Gemma 3 4B en Ollama (Mac), NLLB (Windows) u opus-mt japonés → español
   (Raspberry Pi: el único lo bastante rápido ahí; los nombres del glosario le llegan como
   números para que no los cambie). En la Pi, la huella, la traducción y la voz van en un hilo
   aparte: mientras se traduce una frase, ya se reconoce la siguiente.
7. **Modo niños:** cambia groserías por palabras suaves (`modo_ninos.py`).
8. **Voz:** Piper lee la traducción con una de cuatro voces en español, por pedazos (comas y
   puntos): el primero suena en cuanto está listo.

## Archivos

| Archivo | Para qué |
| --- | --- |
| `8_personajes.py` | El traductor completo en vivo. Con una grabación como argumento, la usa en lugar del audio en vivo |
| `episodio.py` | Reproduce un episodio guardado (video o audio) y lo dobla al mismo tiempo, con la voz justo donde habla cada personaje |
| `ver.sh` | El comando `ver` de la Pi: abre un episodio guardado con `episodio.py` |
| `traducir.py` | Carga el reconocedor, el traductor y las voces |
| `idiomas.py` | Los otros idiomas (español, inglés y japonés) y la traducción en dos pasos de `episodio.py` |
| `config.py` | Lo que cambia entre Mac y Pi, la serie, el modo niños |
| `dispositivos.py` | Encuentra y abre la entrada y la salida de audio |
| `glosario.py`, `glosarios/` | Glosario general y uno por serie: `jjk`, `spy_family`, `demon_slayer`, `my_hero_academia`, `one_piece`, `naruto`, `dragon_ball`, `frieren`, `blue_lock`. Detecta la serie sola |
| `modo_ninos.py` | Filtro de groserías (dos niveles, ver `config.INSULTOS_LEVES`) |
| `instalar_pi.sh` | Instala todo en la Raspberry Pi (`--arrancar-solo` = arranque automático) |
| `instalar_windows.bat` | Instala todo en Windows, para pruebas |
| `empaquetar_modelos.sh` | Junta los modelos en 3 .zip para publicarlos en un Release o copiarlos por USB |
| `LICENCIAS_MODELOS.md` | Autor y licencia de cada modelo |
| `boton.py` | Botón de pausa y LED en la Pi (GPIO17 y GPIO27); Enter en la terminal en Mac o Windows |
| `grabar.py` | Graba un capítulo para probar siempre con el mismo audio |
| `14_comparar_traductor.py` | Compara traductores con frases reales (`frases_prueba/`) |
| `15_medir_piezas.py` | Mide cuánto tarda cada pieza (sirve en la Pi) |
| `1_…` a `13_…` | Versiones anteriores y pruebas que se conservan para volver a medir |

## Modelos (no vienen en el repositorio)

Pesan varios GB, así que no van con el código: están en la sección **Releases** del repositorio
(*Modelos de TraductorAnime*), en 3 paquetes. Se bajan y se descomprimen **dentro** de la carpeta
del proyecto:

| Paquete | Para qué | ¿Hace falta? |
| --- | --- | --- |
| `modelos_basicos.zip` | Reconocer, traducir japonés → español y las voces en español | Siempre |
| `modelos_idiomas.zip` | La traducción en dos pasos de `episodio.py` y los otros idiomas del menú | Para episodios guardados y otros idiomas |
| `modelos_nllb_1.3b.zip` | Traductor NLLB más grande | Solo en Windows (sin él usa NLLB 600M) |

En la Pi, dentro de la carpeta del proyecto y con internet:

```
wget https://github.com/Lopaz69/My-Machine-/releases/download/modelos-v1/modelos_basicos.zip
wget https://github.com/Lopaz69/My-Machine-/releases/download/modelos-v1/modelos_idiomas.zip
unzip modelos_basicos.zip && unzip modelos_idiomas.zip && rm modelos_*.zip
```

En Windows: bájalos de la página de Releases y en cada uno *clic derecho → Extraer todo…* → la
carpeta del proyecto (que no cree una subcarpeta). Los modelos son de otros autores y varios son
solo para uso no comercial: ver `LICENCIAS_MODELOS.md`. La voz en inglés (`en_US-lessac-medium.onnx`)
no va en los paquetes por su licencia; ahí mismo dice de dónde bajarla. Para volver a armar los
paquetes en la Mac: `bash empaquetar_modelos.sh`. Lo que llevan:

| Carpeta o archivo | Qué es | De dónde sale |
| --- | --- | --- |
| `silero_vad.onnx` | Detector de voz | Modelos de sherpa-onnx (k2-fsa) |
| `sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17/` | Reconocedor (se usa `model.int8.onnx` y `tokens.txt`) | Modelos de sherpa-onnx (k2-fsa) |
| `3dspeaker_speech_campplus_sv_zh_en_16k-common_advanced.onnx` | Huella de voz | Modelos de sherpa-onnx (k2-fsa) |
| `nllb-1.3b/`, `nllb-600m/` | Traductor NLLB en formato CTranslate2 int8 | `ct2-transformers-converter --model facebook/nllb-200-distilled-1.3B --output_dir nllb-1.3b --quantization int8` (igual con `-600M`) |
| `nllb-600m/tokenizador/` | Tokenizador de NLLB, para no necesitar internet | `AutoTokenizer.from_pretrained("facebook/nllb-200-distilled-600M").save_pretrained(...)` |
| `opus-ja-es/` | Traductor de la Pi: opus-mt japonés → español en formato CTranslate2 int8 (78 MB) | `ct2-transformers-converter --model Helsinki-NLP/opus-mt-ja-es --output_dir opus-ja-es --quantization int8` |
| `opus-ja-es/tokenizador/` | Tokenizador de opus-mt, para no necesitar internet | `AutoTokenizer.from_pretrained("Helsinki-NLP/opus-mt-ja-es").save_pretrained(...)` |
| `fugumt-ja-en/`, `opus-en-es/` (con su `tokenizador/`) | Traducción en dos pasos (japonés → inglés → español) para `episodio.py`: más lenta, pero conserva mejor los nombres. FuguMT es CC BY-SA 4.0 | `staka/fugumt-ja-en` y `Helsinki-NLP/opus-mt-en-es`, convertidos igual que `opus-ja-es` |
| `sherpa-onnx-nemo-fast-conformer-ctc-es-1424-int8/`, `sherpa-onnx-whisper-tiny/`, `opus-es-en/`, `fugumt-en-ja/`, `en_US-lessac-medium.onnx`, `ja_JP-hi_fi_captain-medium.onnx` | Los otros idiomas del menú de `8_personajes.py`. La voz japonesa es CC BY-NC-SA 4.0 (solo uso no comercial) | Modelos de sherpa-onnx, `Helsinki-NLP/opus-mt-es-en`, `staka/fugumt-en-ja` y voces de Piper |
| `es_MX-claude-high.onnx`, `es_MX-ald-medium.onnx`, `es_AR-daniela-high.onnx`, `es_ES-davefx-medium.onnx` | Voces de Piper (sus `.json` sí están aquí) | Voces de Piper (rhasspy/piper-voices) |
| `es_ES-sharvard-medium.onnx` | Voz de Piper para la Pi: su hablante mujer (`F`) va en lugar de `es_AR-daniela-high`, que en la Pi es muy lenta (ver `VOCES` en `config.py`). Licencia CC BY 3.0: corpus Sharvard, Universidad de Edimburgo | Voces de Piper (rhasspy/piper-voices) |

En la Mac, además: `ollama pull gemma3:4b`.

## Uso

**Mac (pruebas)**

```
source .venv/bin/activate
pip install -r requirements.txt
python 8_personajes.py                              # en vivo, escuchando BlackHole
python 8_personajes.py grabaciones/<nombre>.wav     # con una grabación
```

**Windows (pruebas)**

1. Instala Python 3.12 de [python.org](https://www.python.org) y marca *Add python.exe to PATH*.
2. Instala VB-CABLE, gratis, de [vb-audio.com/Cable](https://vb-audio.com/Cable/), y reinicia.
   Es el equivalente de BlackHole: un cable de audio virtual.
3. Baja `modelos_basicos.zip` (y `modelos_nllb_1.3b.zip` si quieres el traductor grande) de
   la sección *Releases* del repositorio y descomprímelos dentro de la carpeta del proyecto (ver
   *Modelos*).
4. Doble clic en `instalar_windows.bat`.
5. Manda el audio del navegador al cable: *Configuración → Sistema → Sonido → Mezclador de
   volumen*, en tu navegador elige la salida **CABLE Input**.
6. Para seguir oyendo el japonés: *Panel de control → Sonido → Grabar → CABLE Output →
   Propiedades → Escuchar*, marca **Escuchar este dispositivo** y elige tus audífonos o bocinas.
7. En la carpeta del proyecto: `.venv\Scripts\activate` y luego `python 8_personajes.py`.

En Windows el traductor es NLLB, que no necesita Ollama. Para usar Gemma: instala Ollama,
`ollama pull gemma3:4b` y en `config.py` cambia `MOTOR` a `"qwen"` (necesita una computadora
rápida). La voz en español nunca sale por el cable, para que el programa no se escuche a sí mismo.

**Raspberry Pi 4 Model B de 4 GB (Raspberry Pi OS Lite de 64 bits)**

```
bash instalar_pi.sh                   # instala y revisa que estén los modelos
.venv/bin/python 15_medir_piezas.py   # mide la velocidad real (con grabaciones/grabacion.wav)
bash instalar_pi.sh --arrancar-solo   # que arranque solo al prender la Pi
journalctl -u traductor -f            # ver qué está haciendo
```

En la Pi traduce opus-mt si está la carpeta `opus-ja-es/` (menos de 1 s por frase); si no,
NLLB 600M, que funciona pero tarda de 5 a 7 s por frase. En una prueba de 13 min (diciembre 2026) la voz en español se escuchó
en promedio 6 s después del japonés, sin errores. Si va lenta, en `config.py`: `OPUS_BEAM = 1`
(un poco más rápido) o `PERSONAJES = False` (una sola voz, sin huella de voz). `HILOS = 2`
reparte los 4 núcleos entre el reconocedor y lo demás (con 4 y 4 se estorbaban). En la Pi no se
usa la voz `es_AR-daniela-high` (ahí tarda más de lo que dura lo que dice): va la mujer de
`es_ES-sharvard-medium`. En las pruebas la Pi llegó a 76-83 °C y desde 80 °C se frena:
necesita disipador y ventilador. La voz en español sale siempre por el conector de 3.5 mm
(auxiliar) de la Pi, a una bocina; el adaptador USB es solo para que entre el audio de la tele
(la Pi no tiene entrada de audio).

**Ver un episodio guardado, con imagen (Raspberry Pi con pantalla por HDMI)**

Los episodios van en la carpeta `episodios/`. En la Pi se escribe, desde cualquier carpeta:

```
ver                                  el primer episodio de episodios/
ver "episodios/Blue Lock 1.mp4"      otro episodio
ver vivo                             volver a traducirlo en ese momento
```

`ver` lo instala `instalar_pi.sh` (es `ver.sh`); sin él:
`.venv/bin/python episodio.py "episodios/Blue Lock 1.mp4"`. La imagen sale por HDMI y las voces
por el conector de 3.5 mm. No necesita internet ni el adaptador USB. Enter (o el botón) pausa y
Ctrl + C sale. Si el nombre del archivo trae el de la serie, usa su glosario.

La primera vez, como el archivo ya está completo, el traductor va adelante de la imagen y la voz
en español cae justo cuando habla el personaje; si la Pi no alcanza, la imagen espera sola y
sigue. Al terminar, las voces se guardan junto al video (`Blue Lock 1.ja-es.npz`, que no se sube
a GitHub) y las siguientes veces empieza en unos 4 s, sin traducir de nuevo, sin pausas y sin
calentar la Pi. Después de cambiar el glosario hay que traducirlo otra vez: `ver vivo`.

Medido en la Pi 4 con el cap. 1 de Blue Lock (2026-12-17): traduciendo en ese momento tarda
1.5 min en empezar y los primeros 7 min salen sin pausas; después, con diálogo seguido, la imagen
se detiene a ratos para esperar al traductor (en 7:33, en 8:08...) y la Pi llegó a 82 °C. Con el
doblaje guardado solo reproduce el video y bajó a 62-67 °C. Para que la Pi trabaje menos,
conviene un video de 720p:

```
ffmpeg -i original.mp4 -map 0:v:0 -map 0:a -vf scale=-2:720 -c:v libx264 -crf 22 -pix_fmt yuv420p -c:a copy "episodios/Blue Lock 1.mp4"
```

La Pi avisa por la bocina si no encuentra el adaptador de audio o si el audio de la tele
llega muy bajito. Un toque al botón de pausa detiene el doblaje y otro lo reanuda (en la Mac o
Windows, Enter en la terminal).

## Pruebas

Las grabaciones, los episodios (`episodios/`) y los registros de las pruebas no están en el
repositorio: tienen derechos de autor y solo se usan para pruebas internas. Para probar con una
serie nueva:

```
python grabar.py <nombre_de_la_serie>
python 8_personajes.py grabaciones/<nombre_de_la_serie>.wav
```

Los glosarios de Demon Slayer, My Hero Academia, One Piece, Naruto, Dragon Ball y Frieren se
hicieron sin grabar un episodio: tienen los nombres bien escritos y los términos, pero no los
errores del reconocedor. Grabando un episodio se completan como los de JJK y Spy x Family.

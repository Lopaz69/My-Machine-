"""Compara formas de traducir con frases REALES del reconocedor.
Uso: python 14_comparar_traductor.py [serie]      (jjk si no se dice; ver frases_prueba/)
     python 14_comparar_traductor.py spy_family

Cada frase trae la traducción que DEBERÍA salir, para comparar a ojo, y además se califica
sola con chrF (0 a 100: qué tanto se parecen las letras a la traducción correcta).
OJO: chrF premia lo literal. En spy_family (2026-12-06) dio NLLB 600M > 1.3B > Gemma, pero
calificando a mano fue Gemma 22.5 > NLLB 1.3B 18 > NLLB 600M 12.5 de 40: decide a mano.
Se prueban (todas con el glosario y las pistas de términos, como en 8_personajes.py):
  A. Actual           → gemma3:4b con las instrucciones de hoy
  B. +Ficha           → además, un resumen de la serie y los personajes
  C. +Ficha+Reglas    → además, reglas para los errores que vimos (negaciones, quién habla)
  D. Qwen 7B          → lo mismo que C, pero con qwen2.5:7b (ya está instalado)
  (B, C y D ya se midieron el 2026-12-03: ninguna ganó.)
Ahora, pensando en la Raspberry Pi 5 (8 GB), donde gemma3:4b tardaría ~5-10 s por frase:
  E. +Niños           → A + que no use groserías ni insultos (descartada: ver modo_ninos.py)
  F. Gemma 1B +Niños  → E con gemma3:1b    (ollama pull gemma3:1b)
  G. Qwen 3B +Niños   → E con qwen2.5:3b   (ollama pull qwen2.5:3b)
  N. NLLB 600M        → el respaldo que ya tenemos, sin Ollama (el más rápido en la Pi)
  O. NLLB 1.3B        → la versión grande de NLLB (carpeta nllb-1.3b, mismo tokenizador)
A sigue como referencia de calidad, aunque sea lenta para la Pi.
Si un modelo no está descargado, esa forma se salta. Los tiempos son de la Mac:
en la Pi hay que medirlos allá.
El resultado completo queda en registros/comparar_traductor_<fecha>.txt"""
import importlib
import json
import os
import re
import sys
import time
import urllib.request
from collections import Counter
from datetime import datetime

import ctranslate2

import config

# La serie se elige ANTES de importar traducir: el glosario se carga al importarlo
SERIE = sys.argv[1] if len(sys.argv) > 1 else "jjk"
config.SERIE = SERIE
FRASES = importlib.import_module(f"frases_prueba.{SERIE}").FRASES

import traducir as t   # mismas instrucciones, glosario, pistas y límite de palabras que la app

# Lo que una persona que ve el capítulo 1 sabe y Gemma no
FICHA = (
    " Contexto: es Jujutsu Kaisen. Yuji Itadori es un estudiante de preparatoria con una fuerza "
    "física enorme; está en el Club de Ocultismo con sus senpais Iguchi y Sasaki. Su abuelo está "
    "en el hospital y muere. Megumi Fushiguro es un hechicero de la Escuela de Jujutsu que busca "
    "un objeto maldito de grado especial: el dedo de Ryomen Sukuna. Las maldiciones nacen de las "
    "emociones negativas de la gente; los hechiceros pelean con energía maldita."
)

# Errores que vimos en los registros
REGLAS = (
    " Reglas: 1) Respeta las negaciones: なし/ない = sin/no (重力なし = sin energía maldita). "
    "2) No cambies quién hace qué: お前/君/あんた = tú, 俺/私 = yo. "
    "3) Si en la línea hablan dos personas, traduce las dos partes. "
    "4) Si una parte no tiene sentido (error del reconocedor), no inventes: déjala fuera."
)

# Modo niños. "maldito/maldita" NO es grosería aquí: es el término de la serie
# (energía maldita, objeto maldito), por eso se lo aclaramos.
NINOS = (
    " La traducción es para una niña: no uses groserías, insultos fuertes ni palabras "
    "vulgares; si el original insulta o maldice, usa una palabra suave (por ejemplo "
    "'tonto' o '¡Rayos!') sin perder la emoción. Las palabras 'maldición', 'maldito' y "
    "'energía maldita' son términos de la serie: úsalos normal."
)

# Para contar cuántas groserías quedan en cada forma (sin contar maldito/maldita)
GROSERIAS = re.compile(
    r"\b(mierda|cabr[oó]n\w*|carajo|ching\w*|pendej\w*|put[ao]s?|jod\w*|verga|culer\w*|"
    r"idiotas?|imb[eé]cil\w*|est[uú]pid\w*|bastard\w*|maldita sea)\b", re.IGNORECASE)

#  nombre: (modelo, texto que se agrega a las instrucciones)
FORMAS = {
    "A. Actual": ("gemma3:4b", ""),
    # "E. +Niños" (NINOS en las instrucciones) se quitó: metía "¡Rayos!" sin motivo (22.5 → 19
    # en spy_family). Ahora el modo niños es modo_ninos.py y se aplica a TODAS las formas.
    "F. Gemma 1B +Niños": ("gemma3:1b", NINOS),
    "G. Qwen 3B +Niños": ("qwen2.5:3b", NINOS),
    # NLLB no lee instrucciones: el modo niños no le aplica. El "modelo" es su carpeta.
    "N. NLLB 600M": ("nllb-600m", ""),
    "O. NLLB 1.3B": ("nllb-1.3b", ""),
}


def modelos_instalados():
    """Los modelos que ya tiene Ollama (para saltar los que falta descargar).
    Sin Ollama (Windows o la Pi), ninguno: solo se prueba NLLB."""
    try:
        with urllib.request.urlopen("http://localhost:11434/api/tags", timeout=3) as respuesta:
            return {m["name"] for m in json.load(respuesta)["models"]}
    except OSError:
        print("⚠️  Ollama no está corriendo: solo se prueban las formas con NLLB")
        return set()
INTENTOS_ORIGINALES = list(t.INTENTOS)


def usar_forma(modelo, extra):
    """Cambia el modelo y le agrega `extra` a las instrucciones de cada intento."""
    t.MODELO_LLM = modelo
    t.MOTOR = "nllb" if modelo.startswith("nllb") else "qwen"
    if t.MOTOR == "nllb":
        t.nllb = ctranslate2.Translator(modelo)   # las dos versiones usan el mismo tokenizador
    t.INTENTOS = [(instrucciones + extra, formato, temperatura)
                  for instrucciones, formato, temperatura in INTENTOS_ORIGINALES]


def traducir_una(frase, segundos):
    t.contexto.clear()   # cada frase sola: aquí no son seguidas como en el capítulo
    try:
        if t.MOTOR == "nllb":
            return t.traducir(frase, segundos)   # igual que la app cuando no hay Ollama
        return t.despues_de_traducir(t.traducir_qwen(t.antes_de_traducir(frase), segundos))
    except Exception as error:
        return f"❌ {error}"


def chrf(traduccion, correcta, n=6, beta=2):
    """chrF: compara pedazos de 1 a 6 letras (sin espacios ni mayúsculas) con la traducción
    correcta. 100 = idéntica. No entiende sinónimos, pero sirve para comparar formas entre sí."""
    a, b = traduccion.lower().replace(" ", ""), correcta.lower().replace(" ", "")
    precisiones, coberturas = [], []
    for k in range(1, n + 1):
        pa = Counter(a[i:i + k] for i in range(len(a) - k + 1))
        pb = Counter(b[i:i + k] for i in range(len(b) - k + 1))
        comunes = sum((pa & pb).values())
        if pa and pb:
            precisiones.append(comunes / sum(pa.values()))
            coberturas.append(comunes / sum(pb.values()))
    if not precisiones:
        return 0.0
    p, r = sum(precisiones) / len(precisiones), sum(coberturas) / len(coberturas)
    return 0.0 if p + r == 0 else 100 * (1 + beta ** 2) * p * r / (beta ** 2 * p + r)


def main():
    instalados = modelos_instalados()
    for forma, (modelo, _) in list(FORMAS.items()):
        if modelo.startswith("nllb"):
            if not os.path.isdir(modelo):
                print(f"⚠️  Se salta {forma}: no está la carpeta {modelo}")
                del FORMAS[forma]
        elif modelo not in instalados:
            print(f"⚠️  Se salta {forma}: falta 'ollama pull {modelo}'")
            del FORMAS[forma]
    resultados = {forma: [] for forma in FORMAS}
    tiempos = {forma: [] for forma in FORMAS}
    # Todas las frases con una forma y luego con la otra: si alternamos modelos,
    # en 16 GB Ollama tendría que recargarlos en cada frase (ver 10_comparar_modelos.py)
    for forma, (modelo, extra) in FORMAS.items():
        usar_forma(modelo, extra)
        print(f"⏳ {forma} ({modelo})...")
        traducir_una("こんにちは", 1)   # "calentamos" el modelo (no se mide)
        for n, (frase, segundos, _) in enumerate(FRASES, 1):
            print(f"\r   frase {n}/{len(FRASES)}", end="", flush=True)
            inicio = time.perf_counter()
            resultados[forma].append(" ".join(traducir_una(frase, segundos).split()))
            tiempos[forma].append(time.perf_counter() - inicio)
        print()

    lineas = []
    for i, (frase, segundos, deberia) in enumerate(FRASES):
        lineas.append(f"\n{i + 1}. 🇯🇵 {frase}   (🎙️ {segundos} s)")
        lineas.append(f"   ✅ Debería:          {deberia}")
        for forma in FORMAS:
            lineas.append(f"   {forma:21} {resultados[forma][i]}")
    lineas.append(f"\n🎯 Calificación automática (chrF, promedio de {len(FRASES)} frases de {SERIE}):")
    for forma in FORMAS:
        puntos = [chrf(r, deberia) for r, (_, _, deberia) in zip(resultados[forma], FRASES)]
        lineas.append(f"   {forma:21} {sum(puntos) / len(puntos):.1f}")
    lineas.append("\n📊 Tiempo por frase y groserías:")
    for forma, lista in tiempos.items():
        groserias = [g for r in resultados[forma] for g in GROSERIAS.findall(r)]
        lineas.append(f"   {forma:21} promedio {sum(lista) / len(lista):.2f} s, máximo {max(lista):.2f} s, "
                      f"groserías {len(groserias)} {sorted(set(g.lower() for g in groserias))}")

    os.makedirs("registros", exist_ok=True)
    salida = f"registros/comparar_traductor_{SERIE}_{datetime.now():%Y-%m-%d_%H-%M}.txt"
    with open(salida, "w", encoding="utf-8") as archivo:
        archivo.write("\n".join(lineas) + "\n")
    print("\n".join(lineas))
    print(f"\n📝 Quedó guardado en: {salida}\n")


if __name__ == "__main__":
    main()

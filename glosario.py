import importlib
import pkgutil
import re
from collections import deque

import config
import glosarios
from config import INSULTOS_LEVES, MODO_NINOS
from modo_ninos import suavizar
from glosarios import general

# Todas las series que tienen archivo en glosarios/ (menos general.py)
SERIES = {m.name: importlib.import_module(f"glosarios.{m.name}")
          for m in pkgutil.iter_modules(glosarios.__path__) if m.name != "general"}

# El glosario en uso = el general (siempre) + el de la serie activa. Se cambian EN SU LUGAR
# (clear/update), porque traducir.py guarda una referencia a GLOSARIO.
GLOSARIO, CORRECCIONES, PROTEGIDAS, PISTAS, LIMPIAR, REESCRIBIR = {}, [], [], {}, [], []
serie_activa = None


def activar(nombre):
    """Usa el glosario de la serie `nombre` además del general (None o "ninguna" = solo general)."""
    global serie_activa
    serie = SERIES.get(nombre)
    tomar = lambda campo, vacio: getattr(serie, campo, vacio) if serie else vacio
    GLOSARIO.clear()
    GLOSARIO.update({**general.GLOSARIO, **tomar("GLOSARIO", {})})
    CORRECCIONES[:] = tomar("CORRECCIONES", []) + general.CORRECCIONES
    PROTEGIDAS[:] = tomar("PROTEGIDAS", [])
    PISTAS.clear()
    PISTAS.update(tomar("PISTAS", {}))
    LIMPIAR[:] = tomar("LIMPIAR", [])      # muletillas que se quitan antes de traducir
    REESCRIBIR[:] = tomar("REESCRIBIR", [])  # verbos que se cambian conjugación por conjugación
    serie_activa = nombre if serie else None


# ---------- Detección automática de la serie (config.SERIE = "auto") ----------
# En la Pi nadie edita config.py cuando la niña cambia de serie. Cada glosario trae SENALES:
# nombres que solo salen en esa serie. Si en las últimas VENTANA frases se oyen al menos
# MINIMO distintas de una serie, se activa su glosario. Una serie sin glosario no activa
# nada y se queda con el general, que es lo más seguro (nunca el glosario equivocado).
VENTANA = 40       # frases (unos 3-4 minutos)
MINIMO = 2         # señales DISTINTAS: un solo nombre suelto puede ser casualidad
OLVIDAR = 100      # frases sin oír nada de la serie activa → regresa al general (otra serie).
                   # Dentro de un episodio llegan a pasar 76 frases (~7 min) sin ningún nombre
                   # (JJK 11:36 → 18:31): con menos de eso soltaría el glosario a media serie
recientes = deque(maxlen=OLVIDAR)   # por frase: {serie: señales que traía}


def escuchar(texto):
    """Revisa las señales de cada serie en una frase (japonés tal como lo reconoció
    SenseVoice) y cambia de glosario si hace falta. Solo con config.SERIE = "auto"."""
    if config.SERIE != "auto":
        return
    hallado = {n: {s for s in getattr(m, "SENALES", []) if s in texto} for n, m in SERIES.items()}
    recientes.append({n: s for n, s in hallado.items() if s})
    ultimas = list(recientes)[-VENTANA:]
    # Otra serie solo cuenta lo que se oyó DESPUÉS del último nombre de la serie activa.
    # Antes se comparaban todas las señales de la ventana y, al pasar de un capítulo de JJK
    # a uno de Spy x Family, los nombres de JJK de hace 3 minutos frenaban el cambio
    # (tardaba 2.5 min y salía "Westeros" y "Austria")
    ultima = max((i for i, f in enumerate(ultimas) if serie_activa in f), default=-1)
    nueva, oidas = serie_activa, set()
    for n in SERIES:
        suyas = set().union(*(f.get(n, set()) for f in ultimas[ultima + 1:]))
        if n != serie_activa and len(suyas) >= MINIMO and len(suyas) > len(oidas):
            nueva, oidas = n, suyas
    if nueva == serie_activa and serie_activa and len(recientes) == OLVIDAR \
            and not any(serie_activa in f for f in recientes):
        nueva = None
    if nueva != serie_activa:
        activar(nueva)
        recientes.clear() if nueva is None else None
        if nueva:
            print(f"📺 Serie detectada: {SERIES[nueva].NOMBRE} (oí {', '.join(sorted(oidas))}). "
                  f"Uso su glosario.\n")
        else:
            print("📺 Ya no oigo nombres de la serie: regreso al glosario general.\n")


activar(None if config.SERIE in ("auto", "ninguna") else config.SERIE)


def ordenado_por_largo():
    """Devuelve el glosario empezando por las palabras más largas."""
    return sorted(GLOSARIO.items(), key=lambda par: len(par[0]), reverse=True)


# Marcas para opus-mt (el traductor de la Pi): el romaji lo cambia por otras palabras
# ("Itadori" → "Haadori", "Ostania" → "Oceanía"), pero los números los deja igual.
# En 180 frases de los registros salieron bien 169 de 204 términos con números y solo 31 con
# romaji (2026-12-15). De 3 cifras para que no les ponga coma de miles.
MARCAS = ["703", "804", "905", "306", "407", "508", "609", "201"]


def antes_de_traducir(texto, marcas=None):
    """Cambia los términos en japonés por su romaji, con espacios alrededor.
    Para opus-mt se pasa una lista vacía en `marcas`: los términos van como números
    (MARCAS) y en la lista queda [(número, español)] para despues_de_traducir."""
    for muletilla in LIMPIAR:
        texto = texto.replace(muletilla, "")
    for patron, cambio, excepto in REESCRIBIR:   # 払えない → 除霊できない (ver glosarios/jjk.py)
        if not any(palabra in texto for palabra in excepto):
            texto = re.sub(patron, cambio, texto)
    for i, palabra in enumerate(PROTEGIDAS):     # las escondemos un momento...
        texto = texto.replace(palabra, f"⟦{i}⟧")
    for japones, (romaji, espanol) in ordenado_por_largo():
        if japones not in texto:
            continue
        cambio = romaji
        if marcas is not None:
            usada = next((numero for numero, e in marcas if e == espanol), None)
            libres = [m for m in MARCAS if m not in texto and m not in dict(marcas)]
            if usada or libres:     # si se acaban las marcas, el resto va en romaji
                cambio = usada or libres[0]
                if not usada:
                    marcas.append((cambio, espanol))
        texto = texto.replace(japones, f" {cambio} ")
    for i, palabra in enumerate(PROTEGIDAS):     # ...y las regresamos
        texto = texto.replace(f"⟦{i}⟧", palabra)
    return " ".join(texto.split())


def pistas_en(texto):
    """Las explicaciones de PISTAS que aplican a esta frase."""
    return [explicacion for kanji, (explicacion, excepto) in PISTAS.items()
            if kanji in texto and not any(palabra in texto for palabra in excepto)]


def terminos_en(texto):
    """Los términos del glosario que trae `texto` (ya pasado por antes_de_traducir),
    como [(romaji, español)]. Si uno viene dentro de otro más largo, solo va el largo
    ("Ryomen Sukuna", no también "Sukuna")."""
    espanol_de = {r: e for r, e in GLOSARIO.values()}
    hallados = [r for r in espanol_de if re.search(rf"(?<!\w){re.escape(r)}(?!\w)", texto)]
    hallados = [r for r in hallados if not any(r != otro and r in otro for otro in hallados)]
    return [(r, espanol_de[r]) for r in hallados]


def despues_de_traducir(texto, marcas=()):
    """Cambia el romaji (o los números de `marcas`, con opus-mt) por su versión en español."""
    for numero, espanol in marcas:
        texto = re.sub(rf"(?<!\d){numero}(?!\d)", espanol, texto)
    # Ordenado por el largo del romaji: así "Jutsushiki" se cambia antes que "Jutsushi"
    for romaji, espanol in sorted({r: e for r, e in GLOSARIO.values()}.items(),
                                  key=lambda par: len(par[0]), reverse=True):
        # Solo palabras completas: si no, "Reo" cambiaba "creo" → "cReo" y "Ego" "juego" → "juEgo"
        texto = re.sub(rf"(?<!\w){re.escape(romaji)}(?!\w)", espanol, texto, flags=re.IGNORECASE)
    texto = corregir_gramatica(texto)
    if MODO_NINOS:      # al final: así aplica a Gemma, a NLLB y a los términos del glosario
        texto = suavizar(texto, INSULTOS_LEVES)
    # Si la frase empieza con un término del glosario ("el Club de Ocultismo..."), va con mayúscula,
    # también después de ¡ o ¿ ("¡demonio está..." → "¡Demonio está...")
    if texto[:1].islower():
        texto = texto[0].upper() + texto[1:]
    texto = re.sub(r"(^|[.!?…]\s+)([¡¿]+)([a-záéíóúñ])",
                   lambda m: m.group(1) + m.group(2) + m.group(3).upper(), texto)
    return texto


def corregir_gramatica(texto):
    """Arregla artículos como "el técnica" → "la técnica"; al inicio de oración lleva mayúscula."""
    for patron, cambio in CORRECCIONES:
        def reemplazo(m):
            nuevo = m.expand(cambio)
            inicio = m.string[:m.start()].rstrip()
            if inicio == "" or inicio[-1] in ".!?¡¿":
                return nuevo[0].upper() + nuevo[1:]
            return nuevo
        texto = re.sub(patron, reemplazo, texto, flags=re.IGNORECASE)
    return texto
import importlib
import re

from config import INSULTOS_LEVES, MODO_NINOS, SERIE
from modo_ninos import suavizar
from glosarios import general

# El glosario que se usa = el general (siempre) + el de la serie de config.SERIE
# ("ninguna" = solo el general, para series que todavía no tienen archivo).
serie = importlib.import_module(f"glosarios.{SERIE}") if SERIE != "ninguna" else None


def de_la_serie(nombre, vacio):
    return getattr(serie, nombre, vacio) if serie else vacio


GLOSARIO = {**general.GLOSARIO, **de_la_serie("GLOSARIO", {})}
CORRECCIONES = de_la_serie("CORRECCIONES", []) + general.CORRECCIONES
PROTEGIDAS = de_la_serie("PROTEGIDAS", [])
PISTAS = de_la_serie("PISTAS", {})


def ordenado_por_largo():
    """Devuelve el glosario empezando por las palabras más largas."""
    return sorted(GLOSARIO.items(), key=lambda par: len(par[0]), reverse=True)


def antes_de_traducir(texto):
    """Cambia los términos en japonés por su romaji, con espacios alrededor."""
    for i, palabra in enumerate(PROTEGIDAS):     # las escondemos un momento...
        texto = texto.replace(palabra, f"⟦{i}⟧")
    for japones, (romaji, espanol) in ordenado_por_largo():
        texto = texto.replace(japones, f" {romaji} ")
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


def despues_de_traducir(texto):
    """Cambia el romaji por su versión en español (sin importar mayúsculas)."""
    # Ordenado por el largo del romaji: así "Jutsushiki" se cambia antes que "Jutsushi"
    for romaji, espanol in sorted({r: e for r, e in GLOSARIO.values()}.items(),
                                  key=lambda par: len(par[0]), reverse=True):
        # Solo palabras completas: si no, "Reo" cambiaba "creo" → "cReo" y "Ego" "juego" → "juEgo"
        texto = re.sub(rf"(?<!\w){re.escape(romaji)}(?!\w)", espanol, texto, flags=re.IGNORECASE)
    texto = corregir_gramatica(texto)
    if MODO_NINOS:      # al final: así aplica a Gemma, a NLLB y a los términos del glosario
        texto = suavizar(texto, INSULTOS_LEVES)
    # Si la frase empieza con un término del glosario ("el Club de Ocultismo..."), va con mayúscula
    if texto[:1].islower():
        texto = texto[0].upper() + texto[1:]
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
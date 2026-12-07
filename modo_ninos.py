"""Modo niños: cambia groserías e insultos por palabras suaves DESPUÉS de traducir.

Va después de traducir (no en las instrucciones) porque así funciona con cualquier traductor:
NLLB, que es el de la Raspberry Pi, no lee instrucciones. Además, pedírselo a Gemma en las
instrucciones la hacía meter "¡Rayos!" donde nadie había maldecido (14_comparar_traductor.py,
spy_family: 22.5 → 19 puntos de 40).

Se activa con MODO_NINOS en config.py. "maldito/maldita" NO se toca: en JJK es el término de
la serie (energía maldita, objeto maldito). "Tonto" sí se permite.

Dos niveles (la niña tiene más de 10 años, dic. 2026):
  REEMPLAZOS       → siempre: groserías, insultos vulgares y "suicidio"
  INSULTOS_LEVES   → idiota, estúpido, imbécil, desgraciado: a partir de 10 años son normales
                     en doblajes latinos para niños, así que se dejan si config.INSULTOS_LEVES
                     es True (para alguien más chico, ponerlo en False)
"""
import re

#   (patrón, cambio). Van en orden: primero las frases ("olor a mierda") y al final las
#   palabras sueltas ("mierda"), para que la frase completa quede natural.
REEMPLAZOS = [
    # --- mierda ---
    (r"\bolor a mierda\b", "olor horrible"),                # "El olor a mierda es demasiado fuerte"
    (r"\b(hablar|decir|dices|digas) mierdas?\b", r"\1 tonterías"),
    (r"\bmuerde la mierda\b", "muerde el polvo"),
    (r"\bde mierda\b", "horrible"),                         # "un lugar de mierda"
    (r"\b(una|la|esta|esa|qué) mierda\b", r"\1 porquería"),
    (r"\bmierdas?\b", "rayos"),                             # "¡Mierda, la presencia es...!"
    # --- carajo, joder, verga, chingar ---
    (r"\bqué carajos?\b", "qué rayos"),
    (r"\bal carajo\b", "a volar"),
    (r"\bcarajos?\b", "rayos"),                             # "¡Es una maldición, carajo!"
    (r"\bjódete\b", "aguántate"),
    (r"\bjodid([oa]s?)\b", r"fregad\1"),
    (r"\bjoder\b", "rayos"),
    (r"\ba la verga\b", "a volar"),
    (r"\bvale verga\b", "no importa"),
    (r"\bverga\b", "rayos"),
    (r"\b(a la|la) chingada\b", "a volar"),
    (r"\bun chingón\b", "un genio"),                         # "es un chingón" → "es un genio"
    (r"\buna chingona\b", "una genia"),
    (r"\bchingón\b", "genial"),
    (r"\bchingon(a|es|as)\b", "genial"),
    (r"\bching(\w*)", r"freg\1"),                           # chingar → fregar, chingado → fregado
    (r"\bmaldita sea\b", "rayos"),
    # --- insultos ---
    (r"\bhij[oa]s? de puta\b", "malvado"),
    (r"\bputa madre\b", "rayos"),
    (r"\b(el|la|los|las|un|una|este|esta|ese|esa) put[oa]s? ", r"\1 "),   # "el puto examen" → "el examen"
    (r"\bput[oa]s?\b", "tonto"),
    (r"\bmaldit[oa]s? bastard([oa]s?)\b", r"malvad\1"),
    (r"\bbastard([oa]s?)\b", r"malvad\1"),
    (r"\bculer([oa]s?)\b", r"mal\1"),
    (r"\bcabron(a|as|es|azo)\b", lambda m: {"a": "tonta", "as": "tontas", "es": "tontos",
                                            "azo": "tonto"}[m.group(1).lower()]),
    (r"\bcabrón\b", "tonto"),                               # "¡Qué broma, cabrón!"
    (r"\bmaric(ón|a|ones|as)\b", "tonto"),
    (r"\b(una|la|esa|esta|las|unas|esas|estas) pendeja(s)?\b",
     lambda m: f"{m.group(1)} tonta{m.group(2) or ''}"),
    (r"\bpendej([oa]s?)\b", r"tont\1"),
    # --- temas delicados ---
    # 自故死 (accidente) salía "se suicidó": eso ya se arregla en el glosario general,
    # pero si el anime de verdad lo dice, para una niña basta con "murió"
    (r"\bse suicidó\b", "murió"),
    (r" por suicidio\b", ""),                               # "murió por suicidio" → "murió"
    (r"\bdel suicidio\b", "de la muerte"),
    (r"\bal suicidio\b", "a la muerte"),
    (r"\b(el|un) suicidio\b", lambda m: "la muerte" if m.group(1).lower() == "el" else "una muerte"),
    (r"\bsuicidarse\b", "morir"),
    (r"\bsuicidio\b", "muerte"),
]

# Solo si config.INSULTOS_LEVES es False (niños más chicos)
INSULTOS_LEVES = [
    (r"\bdesgraciad([oa]s?)\b", r"malvad\1"),
    # "idiota" no dice si es hombre o mujer: si va con "una/la/esa..." es femenino
    (r"\b(una|la|esa|esta|las|unas|esas|estas) (idiota|imbécil|estúpida)(s|es)?\b",
     lambda m: f"{m.group(1)} tonta{'s' if m.group(3) else ''}"),
    (r"\b(idiota|imbécil)(s|es)\b", "tontos"),
    (r"\b(idiota|imbécil)\b", "tonto"),                     # "¡No me muevas, idiota!"
    (r"\bestúpid([oa]s?)\b", r"tont\1"),
    (r"\b(estupidez|idiotez)\b", "tontería"),
    (r"\b(estupideces|idioteces)\b", "tonterías"),
]


def _con_mayuscula(original, nuevo):
    """Si la palabra original empezaba con mayúscula ("¡Mierda!"), el cambio también."""
    if original[:1].isupper() and nuevo:
        return nuevo[0].upper() + nuevo[1:]
    return nuevo


def suavizar(texto, insultos_leves=True):
    """insultos_leves=True los deja pasar (idiota, estúpido...); False también los cambia."""
    reglas = REEMPLAZOS if insultos_leves else REEMPLAZOS + INSULTOS_LEVES
    for patron, cambio in reglas:
        def reemplazo(m):
            nuevo = cambio(m) if callable(cambio) else m.expand(cambio)
            return _con_mayuscula(m.group(0), nuevo)
        texto = re.sub(patron, reemplazo, texto, flags=re.IGNORECASE)
    return texto

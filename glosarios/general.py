"""Lo que sirve para CUALQUIER anime. Aquí no van nombres ni términos de una serie:
esos cambian palabras normales en otras series (en JJK, 雀 es Kenjaku; en otra, "gorrión")."""

#   japonés: (romaji que ve el traductor, cómo queda en español)
GLOSARIO = {
    # Errores del reconocedor que cambian el sentido. Aquí el "romaji" es el japonés correcto:
    # 自故死 no existe; es 事故死 (morir en un accidente) y los 4 traductores decían
    # "se suicidó" por el 自 (Spy x Family cap. 1, 0:38)
    "自故死": ("事故死", "muerte en un accidente"),
    # Errores del traductor: NLLB dice "reuniones de cortejo" o "cita de noviazgo" para 懇親会
    # (reunión social); con 社交会 dice "reuniones sociales" (Spy x Family cap. 1, 3:32)
    "懇親会": ("社交会", "reunión social"),
    "先生": ("sensei", "sensei"),
}

# Se aplican después de las de la serie
CORRECCIONES = [
    # Artículo doble cuando el término ya trae el suyo: "el la Fruta del Diablo" → "la Fruta..."
    (r"\b(?:el|la|los|las|un|una) (el|la|los|las)\b", r"\1"),
    (r"\bde el\b", "del"),
    (r"\ba el\b", "al"),
]

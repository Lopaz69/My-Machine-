"""Spy x Family: nombres y errores del reconocedor (sesion_2026-12-06_18-54, cap. 1).
Sin glosario salían "Crepúsculo", "Lloyd", "Foggarty", "Badzmond", "Arnie", "Anya Uzumaki"
y "Operation Skeleton Sticks"."""

#   japonés: (romaji que ve el traductor, cómo queda en español)
GLOSARIO = {
    # Twilight, el nombre clave de Loid. 黄昏 solo también es "atardecer", pero en esta serie
    # casi siempre es él. El reconocedor lo escribe de muchas formas:
    "黄昏": ("Twilight", "Twilight"),
    "黄昏れ": ("Twilight", "Twilight"),                     # salía "Crepúsculo"
    "黄昏り": ("Twilight", "Twilight"),                     # salía "en esta hora"
    "誘昏れく": ("Twilight", "Twilight"),                   # 黄昏くん: si no, salía "Twilight K."
    "誘昏れ": ("Twilight", "Twilight"),                     # salía "qué noche tan oscura"
    "誘まれ": ("Twilight", "Twilight"),                     # "コードネーム誘まれ" salía "Llamado de código"
    "タソ昏れ": ("Twilight", "Twilight"),
    "たそがれ": ("Twilight", "Twilight"),
    "タソガレ": ("Twilight", "Twilight"),
    # Loid Forger
    "ロイドフォージャー": ("Loid Forger", "Loid Forger"),   # salía "Lloyd Forger"
    "ロイド・フォージャー": ("Loid Forger", "Loid Forger"),
    "ロイド": ("Loid", "Loid"),
    "フォージャー": ("Forger", "Forger"),                   # salía "Foggarty"
    # Anya (habla de sí misma en tercera persona: "アーニャ これ 好き")
    "アーニャ": ("Anya", "Anya"),
    "アーニゃ": ("Anya", "Anya"),                           # salía "Arnie"/"Arny"
    "アーゃ": ("Anya", "Anya"),
    "あーニゃ": ("Anya", "Anya"),
    "ああにゃ": ("Anya", "Anya"),                           # salía "Aoni"
    "あにゃ": ("Anya", "Anya"),
    "あニゃ": ("Anya", "Anya"),
    "アニャ": ("Anya", "Anya"),
    # Otros personajes
    "フランキー": ("Franky", "Franky"),
    "フランキ": ("Franky", "Franky"),                       # salía "Frank"
    "ヨル": ("Yor", "Yor"),
    "ドノバンデズモンド": ("Donovan Desmond", "Donovan Desmond"),
    "ドノバン・デズモンド": ("Donovan Desmond", "Donovan Desmond"),
    "ドのバデズモンド": ("Donovan Desmond", "Donovan Desmond"),   # salía "Badzmond"
    "バデズモンド": ("Desmond", "Desmond"),
    "デズモンド": ("Desmond", "Desmond"),
    # Lugares y organizaciones
    "オペレーションストリックス": ("Operation Strix", "la Operación Strix"),
    "オペレーション・ストリクス": ("Operation Strix", "la Operación Strix"),
    "ストリックス": ("Strix", "Strix"),                     # salía "Skeleton Sticks"
    "ストリクス": ("Strix", "Strix"),
    "イーデン": ("Eden", "Eden"),
    "ウェスタリス": ("Westalis", "Westalis"),
    "オスタニア": ("Ostania", "Ostania"),
}

CORRECCIONES = [
    (r"\bForger-sama\b", "señor Forger"),                    # フォージャー様
    (r"\bc[óo]digo nombre\b", "nombre clave"),               # コードネーム
    (r"\bOperation Strix\b", "la Operación Strix"),
    (r"\b(el|la) la Operación\b", "la Operación"),
    (r"\bde la Operación Strix\b", "de la Operación Strix"),
]

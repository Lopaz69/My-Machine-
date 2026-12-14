"""Spy x Family: nombres y errores del reconocedor (sesion_2026-12-06_18-54, cap. 1).
Sin glosario salían "Crepúsculo", "Lloyd", "Foggarty", "Badzmond", "Arnie", "Anya Uzumaki"
y "Operation Skeleton Sticks"."""

NOMBRE = "Spy x Family"

# Palabras que solo salen en esta serie (incluye cómo las escribe SenseVoice: 誘昏れ, あニゃ)
SENALES = ["アーニャ", "アーニゃ", "あーニゃ", "あにゃ", "ロイド", "フォージャー", "黄昏", "誘昏れ",
           "遅昏れ", "ウェスタリス", "オスタニア", "イーデン", "ストリックス", "ヨル"]

#   japonés: (romaji que ve el traductor, cómo queda en español)
GLOSARIO = {
    # Twilight, el nombre clave de Loid. 黄昏 solo también es "atardecer", pero en esta serie
    # casi siempre es él. El reconocedor lo escribe de muchas formas:
    "黄昏": ("Tasogare", "Twilight"),
    "黄昏れ": ("Tasogare", "Twilight"),                     # salía "Crepúsculo"
    "黄昏り": ("Tasogare", "Twilight"),                     # salía "en esta hora"
    "誘昏れく": ("Tasogare", "Twilight"),                   # 黄昏くん: si no, salía "Twilight K."
    "誘昏れ": ("Tasogare", "Twilight"),                     # salía "qué noche tan oscura"
    "誘まれ": ("Tasogare", "Twilight"),                     # "コードネーム誘まれ" salía "Llamado de código"
    "遅昏れ": ("Tasogare", "Twilight"),                     # salía "Me estoy quedando inconsciente"
    "タソ昏れ": ("Tasogare", "Twilight"),
    "たそがれ": ("Tasogare", "Twilight"),
    "タソガレ": ("Tasogare", "Twilight"),
    # Loid Forger
    "ロイドフォージャー": ("Roido Fojya", "Loid Forger"),   # salía "Lloyd Forger"
    "ロイド・フォージャー": ("Roido Fojya", "Loid Forger"),
    "ロイド": ("Loid", "Loid"),
    "フォージャー": ("Fojya", "Forger"),                   # salía "Foggarty"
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
    "オペレーションストリックス": ("Opereshon Sutorikkusu", "la Operación Strix"),
    "オペレーション・ストリクス": ("Opereshon Sutorikkusu", "la Operación Strix"),
    "ストリックス": ("Sutorikkusu", "Strix"),                     # salía "Skeleton Sticks"
    "ストリクス": ("Sutorikkusu", "Strix"),
    "イーデン": ("Eden", "Eden"),
    "ウェスタリス": ("Westalis", "Westalis"),
    "オスタニア": ("Ostania", "Ostania"),
}


# Los nombres que también son palabras en inglés van romanizados para el traductor: NLLB
# traduce "Twilight" → "Crepúsculo" y "All Might" → "Todo Poderoso", pero respeta "Tasogare"
# y "Orumaito". Después se cambian por el nombre que va en español.
CORRECCIONES = [
    (r"\bForger-sama\b", "señor Forger"),                    # フォージャー様
    (r"\bc[óo]digo nombre\b", "nombre clave"),               # コードネーム
    (r"\b(el|la) la Operación\b", "la Operación"),
    (r"\bde la Operación Strix\b", "de la Operación Strix"),
]

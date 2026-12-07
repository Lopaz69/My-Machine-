"""Frieren (Sousou no Frieren). Los nombres van en katakana, así que el reconocedor suele
escribirlos bien. Hecho sin grabar un episodio."""

NOMBRE = "Frieren"

SENALES = ["フリーレン", "フェルン", "シュタルク", "ヒンメル", "ハイター", "アイゼン", "ゼーリエ"]


# Los nombres que también son palabras en inglés van romanizados para el traductor: NLLB
# traduce "Twilight" → "Crepúsculo" y "All Might" → "Todo Poderoso", pero respeta "Tasogare"
# y "Orumaito". Después se cambian por el nombre que va en español.
GLOSARIO = {
    "フリーレン様": ("Frieren", "Frieren"),    # Fern le dice así; si no, NLLB ponía "Señor Frieren"
    "フリーレン": ("Frieren", "Frieren"),
    "フェルン": ("Ferun", "Fern"),
    "シュタルク": ("Shutaruku", "Stark"),
    "ヒンメル": ("Himmel", "Himmel"),
    "ハイター": ("Heiter", "Heiter"),
    "アイゼン": ("Eisen", "Eisen"),
    "ザイン": ("Sein", "Sein"),
    "ゼーリエ": ("Zerie", "Serie"),
    "フランメ": ("Flamme", "Flamme"),
    "アウラ": ("Aura", "Aura"),
}

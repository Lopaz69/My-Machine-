"""One Piece. Hecho sin grabar un episodio: nombres y términos, sin los errores del reconocedor."""

NOMBRE = "One Piece"

SENALES = ["ルフィ", "ゾロ", "ウソップ", "サンジ", "チョッパー", "麦わら", "悪魔の実", "海賊王",
           "シャンクス", "ジンベエ"]

GLOSARIO = {
    "モンキー・D・ルフィ": ("Monkey D. Luffy", "Monkey D. Luffy"),
    "モンキーDルフィ": ("Monkey D. Luffy", "Monkey D. Luffy"),
    "ルフィ": ("Luffy", "Luffy"),
    "ロロノア・ゾロ": ("Roronoa Zoro", "Roronoa Zoro"),
    "ロロノアゾロ": ("Roronoa Zoro", "Roronoa Zoro"),
    "ゾロ": ("Zoro", "Zoro"),
    "ナミ": ("Nami", "Nami"),
    "ウソップ": ("Usopp", "Usopp"),
    "サンジ": ("Sanji", "Sanji"),
    "チョッパー": ("Choppa", "Chopper"),
    "ニコ・ロビン": ("Nico Robin", "Nico Robin"),
    "ロビン": ("Robin", "Robin"),
    "フランキー": ("Franky", "Franky"),
    "ブルック": ("Brook", "Brook"),
    "ジンベエ": ("Jinbe", "Jinbe"),
    "シャンクス": ("Shanks", "Shanks"),
    "エース": ("Esu", "Ace"),
    "サボ": ("Sabo", "Sabo"),
    "黒ひげ": ("Kurohige", "Barbanegra"),
    "白ひげ": ("Shirohige", "Barbablanca"),
    # Términos
    "悪魔の実": ("Akuma no Mi", "la Fruta del Diablo"),
    "海賊王": ("Kaizoku-o", "el Rey de los Piratas"),
    "麦わらの一味": ("Mugiwara no Ichimi", "los Piratas del Sombrero de Paja"),
    "麦わら": ("Mugiwara", "Sombrero de Paja"),
    "覇気": ("Haki", "Haki"),
    "ゴムゴムの": ("Gomu Gomu no", "Gomu Gomu no"),
    "四皇": ("Yonko", "los Cuatro Emperadores"),
    "七武海": ("Shichibukai", "los Siete Señores de la Guerra"),
    "ワンピース": ("Wanpisu", "el One Piece"),
    "グランドライン": ("Gurandorain", "el Grand Line"),
}


# Los nombres que también son palabras en inglés van romanizados para el traductor: NLLB
# traduce "Twilight" → "Crepúsculo" y "All Might" → "Todo Poderoso", pero respeta "Tasogare"
# y "Orumaito". Después se cambian por el nombre que va en español.
CORRECCIONES = [
    (r"\b(el|la) el One Piece\b", "el One Piece"),
]

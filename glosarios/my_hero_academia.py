"""My Hero Academia (Boku no Hero Academia). Hecho sin grabar un episodio: nombres y términos,
sin los errores del reconocedor."""

NOMBRE = "My Hero Academia"

SENALES = ["緑谷", "デク", "爆豪", "雄英", "オールマイト", "轟焦凍", "死柄木", "ワンフォーオール",
           "ワン・フォー・オール", "麗日", "相澤", "かっちゃん"]

GLOSARIO = {
    "緑谷出久": ("Izuku Midoriya", "Izuku Midoriya"),
    "緑谷": ("Midoriya", "Midoriya"),
    "出久": ("Izuku", "Izuku"),
    "デク": ("Deku", "Deku"),
    "爆豪勝己": ("Katsuki Bakugo", "Katsuki Bakugo"),
    "爆豪": ("Bakugo", "Bakugo"),
    "かっちゃん": ("Kacchan", "Kacchan"),
    "轟焦凍": ("Shoto Todoroki", "Shoto Todoroki"),
    "轟": ("Todoroki", "Todoroki"),
    "麗日お茶子": ("Ochaco Uraraka", "Ochaco Uraraka"),
    "麗日": ("Uraraka", "Uraraka"),
    "飯田天哉": ("Tenya Iida", "Tenya Iida"),
    "飯田": ("Iida", "Iida"),
    "オールマイト": ("Orumaito", "All Might"),
    "相澤消太": ("Shota Aizawa", "Shota Aizawa"),
    "相澤": ("Aizawa", "Aizawa"),
    "イレイザーヘッド": ("Ireizaheddo", "Eraserhead"),
    "死柄木弔": ("Tomura Shigaraki", "Tomura Shigaraki"),
    "死柄木": ("Shigaraki", "Shigaraki"),
    "エンデヴァー": ("Endeva", "Endeavor"),
    "切島鋭児郎": ("Eijiro Kirishima", "Eijiro Kirishima"),
    "切島": ("Kirishima", "Kirishima"),
    "蛙吹梅雨": ("Tsuyu Asui", "Tsuyu Asui"),
    "蛙吹": ("Asui", "Asui"),
    "八百万百": ("Momo Yaoyorozu", "Momo Yaoyorozu"),
    "常闇踏陰": ("Fumikage Tokoyami", "Fumikage Tokoyami"),
    "心操人使": ("Hitoshi Shinso", "Hitoshi Shinso"),
    "ホークス": ("Hokusu", "Hawks"),
    "荼毘": ("Dabi", "Dabi"),
    "トガヒミコ": ("Himiko Toga", "Himiko Toga"),
    # Términos (doblaje latino: "Don" para 個性)
    "雄英高校": ("Yuei Koko", "la Academia U.A."),
    "雄英": ("Yuei", "U.A."),
    "個性": ("Kosei", "Don"),
    "ワン・フォー・オール": ("Wan Fo Oru", "One For All"),
    "ワンフォーオール": ("Wan Fo Oru", "One For All"),
    "オール・フォー・ワン": ("Oru Fo Wan", "All For One"),
    "オールフォーワン": ("Oru Fo Wan", "All For One"),
    "ヴィラン": ("Viran", "villano"),
}


# Los nombres que también son palabras en inglés van romanizados para el traductor: NLLB
# traduce "Twilight" → "Crepúsculo" y "All Might" → "Todo Poderoso", pero respeta "Tasogare"
# y "Orumaito". Después se cambian por el nombre que va en español.
CORRECCIONES = [
    (r"\b(los|unos|estos|esos|varios|muchos|otros) villano\b", r"\1 villanos"),
]

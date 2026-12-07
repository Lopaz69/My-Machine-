"""Dragon Ball (Z, Super, Daima). Nombres como en el doblaje latino (Gokú, Krilin, Freezer,
Milk). Hecho sin grabar un episodio: sin los errores del reconocedor."""

NOMBRE = "Dragon Ball"

SENALES = ["悟空", "ベジータ", "悟飯", "カカロット", "かめはめ波", "サイヤ人", "ドラゴンボール",
           "フリーザ", "ピッコロ", "クリリン"]


# Los nombres que también son palabras en inglés van romanizados para el traductor: NLLB
# traduce "Twilight" → "Crepúsculo" y "All Might" → "Todo Poderoso", pero respeta "Tasogare"
# y "Orumaito". Después se cambian por el nombre que va en español.
GLOSARIO = {
    "孫悟空": ("Son Goku", "Gokú"),
    "悟空": ("Goku", "Gokú"),
    "カカロット": ("Kakarotto", "Kakaroto"),
    "ベジータ": ("Vegeta", "Vegeta"),
    "孫悟飯": ("Son Gohan", "Gohan"),
    "悟飯": ("Gohan", "Gohan"),
    "悟天": ("Goten", "Goten"),
    "トランクス": ("Torankusu", "Trunks"),
    "ピッコロ": ("Piccolo", "Piccolo"),
    "ブルマ": ("Bulma", "Bulma"),
    "クリリン": ("Kuririn", "Krilin"),
    "亀仙人": ("Kame Sennin", "el Maestro Roshi"),
    "フリーザ": ("Furiza", "Freezer"),
    "魔人ブウ": ("Majin Buu", "Majin Boo"),
    "ブウ": ("Buu", "Boo"),
    "ビルス": ("Birusu", "Bills"),
    "ウイス": ("Whis", "Whis"),
    "天津飯": ("Tenshinhan", "Ten Shin Han"),
    "ヤムチャ": ("Yamcha", "Yamcha"),
    "チチ": ("Chi-Chi", "Milk"),
    # Términos
    "かめはめ波": ("Kamehameha", "Kamehameha"),
    "界王拳": ("Kaioken", "Kaio-ken"),
    "元気玉": ("Genkidama", "Genkidama"),
    "スーパーサイヤ人": ("Super Saiyajin", "Super Saiyajin"),
    "サイヤ人": ("Saiyajin", "saiyajin"),
    "ドラゴンボール": ("Doragon Boru", "las Esferas del Dragón"),
    "神龍": ("Shenron", "Shenlong"),
    "筋斗雲": ("Kintoun", "la Nube Voladora"),
}

"""Jujutsu Kaisen: nombres, técnicas y errores del reconocedor (nombres del doblaje latino)."""

NOMBRE = "Jujutsu Kaisen"

# Palabras que solo salen en esta serie (incluye cómo las escribe SenseVoice: いたどり, スクナ)
SENALES = ["虎杖", "いたどり", "宿儺", "スクナ", "伏黒", "五条悟", "呪術", "呪霊", "呪物", "釘崎", "高専"]

#   japonés: (romaji que ve el traductor, cómo queda en español)
GLOSARIO = {
    "虎杖悠仁": ("Yuji Itadori", "Yuji Itadori"),
    "虎杖": ("Itadori", "Itadori"),
    "五条悟": ("Satoru Gojo", "Satoru Gojo"),
    "五条": ("Gojo", "Gojo"),
    "里佳": ("Rika", "Rika"),
    "領域展開": ("Ryoiki Tenkai", "Expansión de dominio"),
    "呪力": ("Juryoku", "energía maldita"),
    "呪術": ("Jujutsu", "jujutsu"),
    "平安": ("Heian", "Heian"),
    "ユージ": ("Yuji", "Yuji"),
    "悠仁": ("Yuji", "Yuji"),
    "コガネ": ("Kogane", "Kogane"),
    "コガメ": ("Kogane", "Kogane"),  
    "死滅回遊": ("Shimetsu Kaiyu", "Juego del Sacrificio"),
    "総監部": ("Sokanbu", "los altos mandos"),
    "夏油傑": ("Suguru Geto", "Suguru Geto"),
    "夏油": ("Geto", "Geto"),
    "羂索": ("Kenjaku", "Kenjaku"),
    "賢雀": ("Kenjaku", "Kenjaku"),                         
    "宿儺": ("Sukuna", "Sukuna"),
    "伏黒": ("Fushiguro", "Fushiguro"),
    "呪霊": ("Jurei", "maldiciones"),
    "加茂憲倫": ("Noritoshi Kamo", "Noritoshi Kamo"),
    "加茂紀俊": ("Noritoshi Kamo", "Noritoshi Kamo"),       
    "死別海幽": ("Shimetsu Kaiyu", "Juego del Sacrificio"),
    "獄門疆": ("Gokumonkyo", "Reino de la Prisión"),
    # --- Agregados tras la prueba 5 ---
    "里香": ("Rika", "Rika"),                              # se escribe de 2 formas
    "乙骨憂太": ("Yuta Okkotsu", "Yuta Okkotsu"),
    "乙骨": ("Okkotsu", "Okkotsu"),
    "乙悠太": ("Yuta Okkotsu", "Yuta Okkotsu"),             # error del reconocedor
    "禪院": ("Zenin", "Zenin"),
    "禅院": ("Zenin", "Zenin"),
    "直哉": ("Naoya", "Naoya"),
    "直也": ("Naoya", "Naoya"),                             # error del reconocedor
    "伏黒恵": ("Megumi Fushiguro", "Megumi Fushiguro"),
    "伏黒甚爾": ("Toji Fushiguro", "Toji Fushiguro"),
    "脹相": ("Choso", "Choso"),
    "呪術総監部": ("Sokanbu", "los altos mandos"),
    "反転術式": ("Hanten Jutsushiki", "técnica maldita inversa"),
    "特級術師": ("Tokkyu Jutsushi", "hechicero de grado especial"),
    "術師": ("Jutsushi", "hechicero"),
    # --- Agregados tras la prueba de 8_personajes.py ---
    "非術師": ("Hijutsushi", "no hechiceros"),
    "ピ術師": ("Hijutsushi", "no hechiceros"),              # error del reconocedor
    "術式": ("Jutsushiki", "técnica"),
    "式神": ("Shikigami", "shikigami"),
    "式紙": ("Shikigami", "shikigami"),        # así lo escribe SenseVoice; salía "mi papel"
    "結界": ("Kekkai", "barrera"),
    "呪具": ("Jugu", "herramienta maldita"),
    "天与呪縛": ("Tenyo Jubaku", "Restricción Celestial"),
    "無為転変": ("Mui Tenpen", "Transfiguración Inerte"),
    "無為典変": ("Mui Tenpen", "Transfiguración Inerte"),   # error del reconocedor
    "構築術式": ("Kochiku Jutsushiki", "técnica de construcción"),
    "渋谷事変": ("Shibuya Jihen", "el Incidente de Shibuya"),
    "呪術高専": ("Jujutsu Kosen", "la Escuela de Jujutsu"),
    # --- Agregados tras probar Gemma en vivo (JJK cap. 1) ---
    "勇次": ("Yuji", "Yuji"),                               # error del reconocedor
    "雄二": ("Yuji", "Yuji"),                               # error del reconocedor
    "祐二": ("Yuji", "Yuji"),                               # error del reconocedor
    "裕二": ("Yuji", "Yuji"),                               # error del reconocedor ("Hiroki")
    "祐司": ("Yuji", "Yuji"),                               # error del reconocedor ("Yusuke")
    "おか研": ("Okaken", "el Club de Ocultismo"),
    "オカルト研究会": ("Okaken", "el Club de Ocultismo"),
    "オカ研": ("Okaken", "el Club de Ocultismo"),
    "オカケン": ("Okaken", "el Club de Ocultismo"),
    "おかけん": ("Okaken", "el Club de Ocultismo"),
    "虎研": ("Okaken", "el Club de Ocultismo"),               # error del reconocedor
    "高木": ("Takagi", "Takagi"),
    "高専": ("Kosen", "la Escuela de Jujutsu"),
    "雀": ("Kenjaku", "Kenjaku"),                           # el reconocedor se come el 羂
    "互助": ("Gojo", "Gojo"),                               # error del reconocedor (五条)
    "傑": ("Suguru", "Suguru"),
    "悟": ("Satoru", "Satoru"),
    "雄二": ("Yuji", "Yuji"),
    "悠二": ("Yuji", "Yuji"),
    "虎鳥": ("Itadori", "Itadori"),
    "善院": ("Zenin", "Zenin"),
    "直人": ("Naobito", "Naobito"),
    "甚爾": ("Toji", "Toji"),
    "長宗": ("Choso", "Choso"),
    "天元": ("Tengen", "Tengen"),
    "九十九": ("Tsukumo", "Tsukumo"),
    "夜蛾": ("Yaga", "Yaga"),
    "正道": ("Masamichi", "Masamichi"),
    "矢賀正通": ("Masamichi Yaga", "Masamichi Yaga"),        # error del reconocedor
    "積木": ("Tsumiki", "Tsumiki"),
    "津美紀": ("Tsumiki", "Tsumiki"),
    "真希": ("Maki", "Maki"),
    "槇": ("Maki", "Maki"),
    "真木": ("Maki", "Maki"),
    "マキ": ("Maki", "Maki"),
    "真依": ("Mai", "Mai"),
    "秤": ("Hakari", "Hakari"),
    "ハカリ": ("Hakari", "Hakari"),
    "パカリ": ("Hakari", "Hakari"),
    "金次": ("Kinji", "Kinji"),
    "日車": ("Higuruma", "Higuruma"),
    "火車": ("Higuruma", "Higuruma"),
    "荷車": ("Higuruma", "Higuruma"),
    "綺羅羅": ("Kirara", "Kirara"),
    "キララ": ("Kirara", "Kirara"),
    "ヒララ": ("Kirara", "Kirara"),
    "八画": ("Hakari", "Hakari"),                           # error del reconocedor
    "朱里": ("Hakari", "Hakari"),                           # error del reconocedor
    "呪骸": ("Jugai", "cadáver maldito"),
    "授害": ("Jugai", "cadáver maldito"),                   # error del reconocedor
    "舞": ("Mai", "Mai"),                                   # la gemela de Maki (ojo: 舞台 está protegida)
    # --- Agregados tras la prueba 7 ---
    "マイ": ("Mai", "Mai"),
    "パンダ": ("Panda", "Panda"),                           # es un nombre, no "los pandas"
    "Handa": ("Panda", "Panda"),                            # error del reconocedor
    "雅道": ("Masamichi", "Masamichi"),                     # error del reconocedor
    "ジェイン": ("Zenin", "Zenin"),                         # error del reconocedor
    "互譲": ("Gojo", "Gojo"),                               # error del reconocedor
    "摘木": ("Tsumiki", "Tsumiki"),                         # error del reconocedor
    "気車": ("Higuruma", "Higuruma"),                       # error del reconocedor
    "刈先輩": ("Hakari", "Hakari"),                         # error del reconocedor
    "ピー術師": ("Hijutsushi", "no hechiceros"),            # error del reconocedor
    "黄金": ("Kogane", "Kogane"),                           # el shikigami del Juego del Sacrificio
    # --- Agregados tras la prueba 8 ---
    "左骨": ("Okkotsu", "Okkotsu"),                         # error del reconocedor
    "趙宗": ("Choso", "Choso"),                             # error del reconocedor
    "歯利": ("Hakari", "Hakari"),                           # error del reconocedor
    "羽先輩": ("Hakari", "Hakari"),                         # error del reconocedor
    "賢元": ("Tengen", "Tengen"),                           # error del reconocedor
    "善人直哉": ("Naoya Zenin", "Naoya Zenin"),             # error del reconocedor (善人 solo = "buena persona")
    # --- Agregados tras la prueba 9 ---
    "回遊": ("Shimetsu Kaiyu", "Juego del Sacrificio"),     # a veces solo escucha la mitad de 死滅回遊
    "雅通": ("Masamichi", "Masamichi"),                     # error del reconocedor
    "錦司": ("Kinji", "Kinji"),                             # error del reconocedor
    "羽刈": ("Hakari", "Hakari"),                           # error del reconocedor
    "金ちゃん": ("Kin-chan", "Kin-chan"),                   # así le dice Kirara a Hakari
    # --- Agregados al cambiar a SenseVoice (12_comparar_reconocedores.py, JJK cap. 1) ---
    # SenseVoice escribe muchos nombres en hiragana/katakana o con kanji equivocados
    "いたどりゆうじ": ("Yuji Itadori", "Yuji Itadori"),
    "いたどりゆじ": ("Yuji Itadori", "Yuji Itadori"),
    "いどり裕じ": ("Yuji Itadori", "Yuji Itadori"),
    "板谷勇ジ": ("Yuji Itadori", "Yuji Itadori"),
    "いたどり": ("Itadori", "Itadori"),
    "イタドリ": ("Itadori", "Itadori"),
    "板どり": ("Itadori", "Itadori"),
    "ダ鳥り": ("Itadori", "Itadori"),
    "鳥り": ("Itadori", "Itadori"),                         # se come el "いた"
    "ゆうじ": ("Yuji", "Yuji"),                             # ojo: ゆうじん (amigo) está protegida
    "ゆじ": ("Yuji", "Yuji"),
    "ユウジ": ("Yuji", "Yuji"),
    "ゆじ君": ("Yuji-kun", "Yuji"),
    "両面宿儺": ("Ryomen Sukuna", "Ryomen Sukuna"),
    "両面スクナ": ("Ryomen Sukuna", "Ryomen Sukuna"),
    "スクナ": ("Sukuna", "Sukuna"),
    "特級呪物": ("Tokkyu Jubutsu", "objeto maldito de grado especial"),
    "特急呪物": ("Tokkyu Jubutsu", "objeto maldito de grado especial"),   # "特急" = tren rápido
    "重力": ("Juryoku", "energía maldita"),                 # confunde 呪力 con "gravedad"
    "地力": ("Juryoku", "energía maldita"),                 # (自力 no: es palabra común)
    "施術規定": ("Jujutsu Kitei", "las reglas de la hechicería"),
    "呪術規定": ("Jujutsu Kitei", "las reglas de la hechicería"),
    "杉沢第三高校": ("Sugisawa Daisan Koko", "la Preparatoria Sugisawa n.º 3"),
    # --- Agregados tras la primera prueba con SenseVoice (sesion_2026-11-28_14-30) ---
    "三谷勇ジ": ("Yuji Itadori", "Yuji Itadori"),           # salía "Minato Yuji"
    "いど裕二": ("Yuji Itadori", "Yuji Itadori"),
    "いどり": ("Itadori", "Itadori"),
    "ビたどり": ("Itadori", "Itadori"),
    "勇ジ": ("Yuji", "Yuji"),
    "勇じ": ("Yuji", "Yuji"),                               # "理勇じ" salía "Ryuuji"
    "裕じ": ("Yuji", "Yuji"),
    "ゆジ": ("Yuji", "Yuji"),
    "呪術構専": ("Jujutsu Kosen", "la Escuela de Jujutsu"),
    "呪術光専": ("Jujutsu Kosen", "la Escuela de Jujutsu"),  # salía "experto en luz"
    "節黒": ("Fushiguro", "Fushiguro"),
    "丘県": ("Okaken", "el Club de Ocultismo"),             # salía "la prefectura de Ido"
    "おかけ": ("Okaken", "el Club de Ocultismo"),           # salía "Eiya"/"Okato" (ojo: おかけください está protegida)
    "両面スクな": ("Ryomen Sukuna", "Ryomen Sukuna"),       # salía "protector de doble cara"
    "少なの指": ("Sukuna no yubi", "el dedo de Sukuna"),    # 少な solo NO va: es "pocos"
    "救呪物": ("Tokkyu Jubutsu", "objeto maldito de grado especial"),
    "十霊": ("Jurei", "maldiciones"),
    # --- Agregados tras la prueba sesion_2026-11-30_12-28 ---
    "い鳥り有事": ("Yuji Itadori", "Yuji Itadori"),          # salía "¡Qué lío!" (有事 solo = "emergencia")
    "い鳥り": ("Itadori", "Itadori"),                        # si no, quedaba "い Itadori"
    "板谷裕人": ("Yuji Itadori", "Yuji Itadori"),            # salía "Katai Yuito"
    "板谷裕子": ("Yuji Itadori", "Yuji Itadori"),            # salía "Yatate Yuko"
    "三谷勇人": ("Yuji Itadori", "Yuji Itadori"),            # salía "Tsuburi Yuu"
    # --- Elenco principal de JJK (para otros capítulos, escritura correcta) ---
    # Sin kanjis sueltos que también son palabras normales: 棘 (espina), 硝子 (vidrio),
    # 葵 (malva), 歌姫 (diva), 帳 (cuaderno, como en 手帳)
    "釘崎野薔薇": ("Nobara Kugisaki", "Nobara Kugisaki"),
    "釘崎": ("Kugisaki", "Kugisaki"),
    "クギサキ": ("Kugisaki", "Kugisaki"),
    "野薔薇": ("Nobara", "Nobara"),
    "ノバラ": ("Nobara", "Nobara"),
    "七海建人": ("Kento Nanami", "Kento Nanami"),
    "七海": ("Nanami", "Nanami"),
    "ナナミ": ("Nanami", "Nanami"),
    "ナナミン": ("Nanamin", "Nanamin"),                     # así le dice Gojo
    "狗巻棘": ("Toge Inumaki", "Toge Inumaki"),
    "狗巻": ("Inumaki", "Inumaki"),
    "イヌマキ": ("Inumaki", "Inumaki"),
    "禪院真希": ("Maki Zenin", "Maki Zenin"),
    "禅院真希": ("Maki Zenin", "Maki Zenin"),
    "伊地知潔高": ("Kiyotaka Ijichi", "Kiyotaka Ijichi"),
    "伊地知": ("Ijichi", "Ijichi"),
    "家入硝子": ("Shoko Ieiri", "Shoko Ieiri"),
    "家入": ("Ieiri", "Ieiri"),
    "東堂葵": ("Aoi Todo", "Aoi Todo"),
    "東堂": ("Todo", "Todo"),
    "加茂憲紀": ("Noritoshi Kamo", "Noritoshi Kamo"),
    "加茂": ("Kamo", "Kamo"),
    "三輪霞": ("Kasumi Miwa", "Kasumi Miwa"),
    "西宮桃": ("Momo Nishimiya", "Momo Nishimiya"),
    "メカ丸": ("Mechamaru", "Mechamaru"),
    "庵歌姫": ("Utahime Iori", "Utahime Iori"),
    "楽巌寺": ("Gakuganji", "Gakuganji"),
    "冥冥": ("Mei Mei", "Mei Mei"),
    "吉野順平": ("Junpei Yoshino", "Junpei Yoshino"),
    "順平": ("Junpei", "Junpei"),
    "真人": ("Mahito", "Mahito"),
    "マヒト": ("Mahito", "Mahito"),
    "漏瑚": ("Jogo", "Jogo"),
    "花御": ("Hanami", "Hanami"),
    "陀艮": ("Dagon", "Dagon"),
    # Técnicas y términos (nombres del doblaje latino)
    "無量空処": ("Muryo Kusho", "Vacío Inconmensurable"),
    "伏魔御廚子": ("Fukuma Mizushi", "Santuario Malévolo"),
    "黒閃": ("Kokusen", "Destello Negro"),
    "無下限": ("Mugen", "el Infinito"),
    "六眼": ("Rikugan", "los Seis Ojos"),
    "十種影法術": ("Totsuka no Kage", "Técnica de las Diez Sombras"),
    "玉犬": ("Gyokken", "los perros divinos"),
    "魔虚羅": ("Mahoraga", "Mahoraga"),
    "芻霊呪法": ("Sūrei Juho", "Técnica de la Muñeca de Paja"),
    "姉妹校交流会": ("Koryukai", "el Evento de Intercambio"),
    "交流会": ("Koryukai", "el Evento de Intercambio"),
    "京都校": ("Kyoto-ko", "la escuela de Kioto"),
}

CORRECCIONES = [
    (r"\bJotsushiki\b", "técnica"),                          # el traductor deforma el romaji
    (r"\bJuroku\b", "energía maldita"),                      # salió "sin Juroku" en vez de Juryoku
    # Gemma deforma "Jujutsu Kosen" ("jujutsu Kōseki", "jujutsu Kaisen" como el anime)
    (r"\bjujutsu (K[oō]sen|K[oō]seki|Kaisen)\b", "la Escuela de Jujutsu"),
    (r"\b(el )?Protocolo jujutsu\b", "las reglas de la hechicería"),   # de "Jujutsu Kitei"
    (r"\bun técnica\b", "una técnica"),
    (r"\bdel técnica\b", "de la técnica"),
    (r"\ba técnica\b", "a la técnica"),
    (r"\bpropio técnica\b", "propia técnica"),
    (r"\b(el|un) herramienta maldita\b", "la herramienta maldita"),
    (r"\btodos (el|la|los) energía maldita\b", "toda la energía maldita"),
    (r"\bel técnica\b", "la técnica"),
    (r"\bdel energía maldita\b", "de la energía maldita"),
    (r"\b(el|los|las) energía maldita\b", "la energía maldita"),
    (r"\bdel barrera\b", "de la barrera"),
    (r"\bel barrera\b", "la barrera"),
    (r"\bdel la Escuela\b", "de la Escuela"),
    (r"\b(el|la|los) la Escuela\b", "la Escuela"),
    (r"\bEscuela de jujutsu\b", "Escuela de Jujutsu"),
    (r"\b(los|unos|muchos|varios|otros) hechicero\b", r"\1 hechiceros"),
    (r"\bde Juego del Sacrificio\b", "del Juego del Sacrificio"),
    (r"\ben Juego del Sacrificio\b", "en el Juego del Sacrificio"),
    (r"\ba Juego del Sacrificio\b", "al Juego del Sacrificio"),
]

# Palabras normales que contienen un término del glosario: no se tocan (覚悟 ≠ 悟 Satoru)
PROTEGIDAS = ["ゆうじん", "覚悟", "悟り", "舞台", "見舞","百九十九", "九十九名", "九十九人", "九十九位", "九十九点",
              "おかけください", "おかけにな", "をおかけ", "おかけし",   # おかけ = "siéntese"/"llamar"
              "真人間"]                                                # "persona decente", no Mahito

# Palabras normales que en este anime significan otra cosa: se le explican a Gemma.
#   kanji: (explicación, si la frase trae alguna de estas palabras NO se da la pista)
PISTAS = {
    "払": ("払う (harau) aquí significa 'exorcizar' a una maldición, no 'pagar' "
           "(払えない = no se puede exorcizar)", ["金", "支払", "料"]),   # 22:28 salía "Pagaré"
    "祓": ("祓う (harau) significa 'exorcizar' a una maldición", []),
}

# NLLB no lee pistas y traducía 払う como "pagar" ("Te lo voy a pagar", "La maldición sólo
# puede ser pagada"). Un término del glosario rompería las conjugaciones, así que el verbo
# se reescribe como 除霊する (exorcizar), conjugación por conjugación, antes de traducir.
# Con 追い払う decía "echar" o "expulsar" y con NLLB 600M "¡Ejecutémoslo!".
# No se toca si la frase habla de dinero o el kanji es parte de otra palabra (酔っ払い = borracho).
#   (patrón, cambio, si la frase trae alguna de estas palabras NO se cambia)
_NO_ES_EXORCIZAR = ["金", "円", "料", "支払", "払い戻", "前払", "後払", "酔っ払", "振り払", "追い払"]
REESCRIBIR = [(patron, cambio, _NO_ES_EXORCIZAR) for patron, cambio in [
    (r"お[払祓]い", "除霊"),                     # お祓い (el ritual)
    (r"[払祓]われ", "除霊され"),                 # 払われる
    (r"[払祓]わせ", "除霊させ"),                 # 払わせる
    (r"[払祓]わ", "除霊し"),                     # 払わない
    (r"[払祓]えば", "除霊すれば"),               # 払えば
    (r"[払祓]え(?=[るなまたてずれ])", "除霊でき"),  # 払える, 払えない, 払えた
    (r"[払祓]え", "除霊しろ"),                   # 払え！
    (r"[払祓]お", "除霊しよ"),                   # 払おう
    (r"[払祓][っい]", "除霊し"),                 # 払って, 払った, 払います
    (r"[払祓]う", "除霊する"),                   # 払う
]]

"""Demon Slayer (Kimetsu no Yaiba). Hecho sin grabar un episodio: tiene los nombres bien
escritos y los términos, pero no los errores del reconocedor (esos salen al grabar)."""

NOMBRE = "Demon Slayer"

# Palabras que solo salen en esta serie: si se oyen varias, se activa este glosario
SENALES = ["炭治郎", "禰豆子", "鬼殺隊", "善逸", "伊之助", "無惨", "日輪刀", "煉獄", "竈門", "鱗滝"]

#   japonés: (romaji que ve el traductor, cómo queda en español)
GLOSARIO = {
    "竈門炭治郎": ("Tanjiro Kamado", "Tanjiro Kamado"),
    "炭治郎": ("Tanjiro", "Tanjiro"),
    "竈門禰豆子": ("Nezuko Kamado", "Nezuko Kamado"),
    "禰豆子": ("Nezuko", "Nezuko"),
    "竈門": ("Kamado", "Kamado"),
    "我妻善逸": ("Zenitsu Agatsuma", "Zenitsu Agatsuma"),
    "善逸": ("Zenitsu", "Zenitsu"),
    "嘴平伊之助": ("Inosuke Hashibira", "Inosuke Hashibira"),
    "伊之助": ("Inosuke", "Inosuke"),
    "冨岡義勇": ("Giyu Tomioka", "Giyu Tomioka"),
    "冨岡": ("Tomioka", "Tomioka"),
    "鬼舞辻無惨": ("Muzan Kibutsuji", "Muzan Kibutsuji"),
    "無惨": ("Muzan", "Muzan"),
    "煉獄杏寿郎": ("Kyojuro Rengoku", "Kyojuro Rengoku"),
    "煉獄": ("Rengoku", "Rengoku"),
    "胡蝶しのぶ": ("Shinobu Kocho", "Shinobu Kocho"),
    "栗花落カナヲ": ("Kanao Tsuyuri", "Kanao Tsuyuri"),
    "カナヲ": ("Kanao", "Kanao"),
    "鱗滝左近次": ("Sakonji Urokodaki", "Sakonji Urokodaki"),
    "鱗滝": ("Urokodaki", "Urokodaki"),
    "宇髄天元": ("Tengen Uzui", "Tengen Uzui"),
    "時透無一郎": ("Muichiro Tokito", "Muichiro Tokito"),
    "甘露寺蜜璃": ("Mitsuri Kanroji", "Mitsuri Kanroji"),
    "不死川実弥": ("Sanemi Shinazugawa", "Sanemi Shinazugawa"),
    "伊黒小芭内": ("Obanai Iguro", "Obanai Iguro"),
    "悲鳴嶼行冥": ("Gyomei Himejima", "Gyomei Himejima"),
    "産屋敷耀哉": ("Kagaya Ubuyashiki", "Kagaya Ubuyashiki"),
    "猗窩座": ("Akaza", "Akaza"),
    "珠世": ("Tamayo", "Tamayo"),
    "愈史郎": ("Yushiro", "Yushiro"),
    # Términos
    "鬼殺隊": ("Kisatsutai", "el Cuerpo de Cazadores de Demonios"),
    "日輪刀": ("Nichirinto", "la espada Nichirin"),
    "全集中の呼吸": ("Zen Shuchu no Kokyu", "la Respiración de Concentración Total"),
    "全集中": ("Zen Shuchu", "Concentración Total"),
    "水の呼吸": ("Mizu no Kokyu", "la Respiración del Agua"),
    "雷の呼吸": ("Kaminari no Kokyu", "la Respiración del Trueno"),
    "炎の呼吸": ("Hono no Kokyu", "la Respiración de la Llama"),
    "獣の呼吸": ("Kedamono no Kokyu", "la Respiración de la Bestia"),
    "ヒノカミ神楽": ("Hinokami Kagura", "la Danza del Dios del Fuego"),
    "十二鬼月": ("Juni Kizuki", "las Doce Lunas Demoníacas"),
    "鬼": ("Oni", "demonio"),     # en esta serie siempre son los demonios (ojo: 鬼ごっこ protegida)
}

CORRECCIONES = [
    (r"\b(los|unos|estos|esos|varios|muchos|otros|dos|tres) demonio\b", r"\1 demonios"),
    (r"\bel demonio demonio\b", "el demonio"),
]

# Palabras normales que contienen un término: no se tocan
PROTEGIDAS = ["鬼ごっこ", "鬼才"]

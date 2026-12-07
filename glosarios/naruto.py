"""Naruto. Hecho sin grabar un episodio: nombres y términos, sin los errores del reconocedor."""

NOMBRE = "Naruto"

SENALES = ["ナルト", "サスケ", "カカシ", "木ノ葉", "火影", "写輪眼", "螺旋丸", "だってばよ", "我愛羅",
           "大蛇丸", "自来也"]

GLOSARIO = {
    "うずまきナルト": ("Naruto Uzumaki", "Naruto Uzumaki"),
    "ナルト": ("Naruto", "Naruto"),
    "うちはサスケ": ("Sasuke Uchiha", "Sasuke Uchiha"),
    "サスケ": ("Sasuke", "Sasuke"),
    "春野サクラ": ("Sakura Haruno", "Sakura Haruno"),
    "サクラ": ("Sakura", "Sakura"),
    "はたけカカシ": ("Kakashi Hatake", "Kakashi Hatake"),
    "カカシ": ("Kakashi", "Kakashi"),
    "イルカ先生": ("Iruka-sensei", "Iruka-sensei"),
    "我愛羅": ("Gaara", "Gaara"),
    "自来也": ("Jiraiya", "Jiraiya"),
    "大蛇丸": ("Orochimaru", "Orochimaru"),
    "綱手": ("Tsunade", "Tsunade"),
    "うちはイタチ": ("Itachi Uchiha", "Itachi Uchiha"),
    "イタチ": ("Itachi", "Itachi"),
    "日向ヒナタ": ("Hinata Hyuga", "Hinata Hyuga"),
    "ヒナタ": ("Hinata", "Hinata"),
    "日向ネジ": ("Neji Hyuga", "Neji Hyuga"),
    "シカマル": ("Shikamaru", "Shikamaru"),
    "ロック・リー": ("Rock Lee", "Rock Lee"),
    # Términos
    "木ノ葉隠れの里": ("Konohagakure", "la Aldea Oculta de la Hoja"),
    "木ノ葉": ("Konoha", "la Aldea de la Hoja"),
    "火影": ("Hokage", "Hokage"),
    "写輪眼": ("Sharingan", "Sharingan"),
    "白眼": ("Byakugan", "Byakugan"),
    "螺旋丸": ("Rasengan", "Rasengan"),
    "千鳥": ("Chidori", "Chidori"),
    "影分身の術": ("Kage Bunshin no Jutsu", "Jutsu de Clones de Sombra"),
    "影分身": ("Kage Bunshin", "clones de sombra"),
    "チャクラ": ("chakra", "chakra"),
    "九尾": ("Kyubi", "el Nueve Colas"),
    "暁": ("Akatsuki", "Akatsuki"),
    "忍術": ("Ninjutsu", "ninjutsu"),
}

# Se quitan antes de traducir. だってばよ es la muletilla de Naruto (no significa nada) y con
# ella NLLB volteaba el sentido: "俺は火影になるんだってばよ" → "¡No quiero ser Hokage!"
LIMPIAR = ["ってばよ"]

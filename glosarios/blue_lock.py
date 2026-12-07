"""Blue Lock (pruebas anteriores con 10_comparar_modelos.py)."""

NOMBRE = "Blue Lock"

SENALES = ["ブルーロック", "潔世一", "蜂楽", "凪誠士郎", "絵心", "糸師凛", "國神", "国神", "千切豹馬", "馬狼"]

GLOSARIO = {
    # 潔 solo NO va: también es palabra común (潔く = "con dignidad"), por eso va con くん
    "潔世一": ("Yoichi Isagi", "Yoichi Isagi"),
    "潔くん": ("Isagi-kun", "Isagi"),
    "世一": ("Yoichi", "Yoichi"),
    "吉良涼介": ("Ryosuke Kira", "Ryosuke Kira"),
    "吉良凌介": ("Ryosuke Kira", "Ryosuke Kira"),           # error del reconocedor
    "吉良": ("Kira", "Kira"),
    "大川": ("Okawa", "Okawa"),
    "蜂楽": ("Bachira", "Bachira"),
    "國神": ("Kunigami", "Kunigami"),
    "国神": ("Kunigami", "Kunigami"),                       # se escribe de 2 formas
    "千切豹馬": ("Hyoma Chigiri", "Hyoma Chigiri"),         # 千切 solo es "despedazar"
    "絵心甚八": ("Jinpachi Ego", "Jinpachi Ego"),
    "絵心": ("Ego", "Ego"),
    "糸師凛": ("Rin Itoshi", "Rin Itoshi"),
    "馬狼": ("Barou", "Barou"),
    "凪誠士郎": ("Seishiro Nagi", "Seishiro Nagi"),         # 凪 solo es "calma"
    "御影玲王": ("Reo Mikage", "Reo Mikage"),
    "玲王": ("Reo", "Reo"),
    "ブルーロック": ("Buru Rokku", "Blue Lock"),
}

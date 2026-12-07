import time

import requests

from traducir import traducir   # NLLB + glosario, tal como lo usa 8_personajes.py

# ---------- Qwen (modelo de lenguaje local, corre en Ollama) ----------
MODELO_LLM = "qwen2.5:7b"
URL_OLLAMA = "http://localhost:11434/api/chat"

INSTRUCCIONES = (
    "Eres un traductor de diálogos de anime del japonés al español de México. "
    "El texto viene de un reconocedor de voz: no tiene puntuación, puede juntar "
    "varias oraciones y a veces trae errores. Traduce TODO el contenido, de forma "
    "natural y hablada, como en un doblaje. Deja los nombres propios en romaji. "
    "Responde ÚNICAMENTE con la traducción, sin comillas ni explicaciones."
)


def traducir_qwen(texto):
    respuesta = requests.post(URL_OLLAMA, json={
        "model": MODELO_LLM,
        "messages": [
            {"role": "system", "content": INSTRUCCIONES},
            {"role": "user", "content": texto},
        ],
        "stream": False,
        "keep_alive": "30m",                 # que se quede cargado en memoria
        "options": {"temperature": 0},       # siempre la misma traducción, sin inventar
    }, timeout=120)
    respuesta.raise_for_status()
    return respuesta.json()["message"]["content"].strip()


# ---------- Frases difíciles de las pruebas ----------
frases = [
    # Blue Lock: discursos largos de Ego que NLLB cortaba
    "他人を思いやる国民性の賜物と言えるでもそれ以外は間違いなく二流だお前らに聞くサッカーとは何だ十一人で力を合わせて戦う絆を大事に献身的に仲間のためにだからこの国のサッカーはいつまでたっても弱小なんだ",
    "今日からここで共同生活を行いオレの考えた特殊なトップトレーニングをこなしてもらう家には帰れないし今までのサッカー生活とは決別してもらう",
    "制限時間は百三十六秒ボールに当たったヤツが鬼となりタイムアップの瞬間に鬼だった者が鬼になる",
    "この二百九十九名の屍の上に立つたった一人の英雄を",
    "世界一のエゴイストでなければ世界一のストライカーにはなれない",
    "それがストライカーだろ",
    # Blue Lock: varias personas juntas (Isagi y su mamá en la cena)
    "どうだった試合負けた負けたおなかすいた残念今日はとんかつにしたのにこういうのって普通前日に食うやつっしょああそうかうまいぞ食え食え",
    "プレー視野広いっつかサッカーIQ高いっつうか一緒のチームだったらめっちゃいいパスくれそうだなって",
    "十一人でやるスポーツだ",
    "俺さ寺の息子なんだけどぜってえ継ぎたくなくてさ",
    # Jujutsu Kaisen: habla informal que NLLB traducía raro
    "儂が憎くないのか",
    "次のカモを連れてきてくれるのかな",
    "手出すなよ",
    "一筋縄じゃいかないか",
    "君の後ろ盾がのうなったから",
    "てめえは俺に命を懸けさせるだけの熱を今ここで伝えなきゃなんねえんだよ",
    "適当に雑用こなして適当に生きればよかったじゃない",
    # Jujutsu Kaisen: narrador
    "直哉は虎杖悠仁の死刑執行に乗じて伏黒甚爾との制約上により次期禪院家当主に指名された伏黒恵の暗殺を画策",
    "回遊の結界に侵入するとプレイヤーは九つの地点にランダムに転送されるこれは死滅回遊のルールにはない結界のルール",
    "槇は本来持って生まれるはずだった術式と引き換えに人間離れした身体能力を与えられた天与呪縛のフィジカルギフテッド",
]

print(f"⏳ Cargando {MODELO_LLM} (la primera vez tarda unos segundos)...")
traducir_qwen("こんにちは")      # "calentamos" Qwen para que no cuente en los tiempos
traducir("こんにちは")           # y también NLLB

tiempos = {"NLLB": [], "Qwen": []}
for frase in frases:
    print(f"\n🇯🇵 {frase}")
    for nombre, funcion in [("NLLB", traducir), ("Qwen", traducir_qwen)]:
        t = time.perf_counter()
        resultado = funcion(frase)
        segundos = time.perf_counter() - t
        tiempos[nombre].append(segundos)
        print(f"   {nombre}: {resultado}   ({segundos:.2f} s)")

print("\n⏱️  Tiempo por frase:")
for nombre, lista in tiempos.items():
    print(f"   {nombre}: promedio {sum(lista) / len(lista):.2f} s, máximo {max(lista):.2f} s")

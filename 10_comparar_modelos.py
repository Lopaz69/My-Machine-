import time

import traducir as t   # usamos las mismas instrucciones, glosario y límite que 8_personajes.py

MODELOS = ["qwen2.5:7b", "gemma3:4b"]

# Frases reales donde Qwen metió chino o inglés, o se inventó nombres (con su duración en s)
frases = [
    ("逆に怖いっていう虎杖さんお電話", 6.4),
    ("何遍も断れって言ってんだろダメだダメなの⁉だが俺も鬼ではない俺が負けたらお前のことは諦めよう正々堂々陸上競技で勝負だおもしれえやってやんよ", 15.1),
    ("いろいろあって五時までに帰りたいからさ先輩がいいならいさせてよ", 6.9),
    ("マジでこんなんで俺の未来決まんのかよ", 3.9),
    ("ワールドカップ優勝するっていう俺のアホみたいな夢が", 6.2),
    ("こんなの絶対間違ってる", 2.5),
    ("共同生活とか意味分かんねえし", 2.5),
    ("なんか見たことある奴いるな洗脳のエース大川", 6.9),
    ("特に学校や病院には膨大な怨念がたまりやすい", 6.2),
    ("多くの学校などに魔除けとしての呪物をひそかに置いていた", 4.8),
    ("こいつまだ寝てやがるもらった", 3.3),
    ("マジか吉良凌介に褒められた", 3.3),
    ("よろしく潔くんあっウース", 6.4),
    ("お前は強いから人を助けろ", 2.6),
    ("自分が知ってる人くらいは正しく死んでほしいって思うんだ", 3.8),
    ("呪物両面宿儺の指だもろとも食われなかったのは奇跡だな食ってどうすんだ", 6.2),
    ("今日からここで共同生活を行いオレの考えた特殊なトップトレーニングをこなしてもらう家には帰れないし今までのサッカー生活とは決別してもらう", 11.8),
    ("儂が憎くないのか", 1.5),
    ("手出すなよ", 1.5),
    ("次のカモを連れてきてくれるのかな", 2.5),
]


def probar(modelo, frase, segundos):
    """Traduce con un modelo sin respaldo de NLLB, para ver sus errores tal cual."""
    t.MODELO_LLM = modelo
    t.contexto.clear()
    try:
        return t.despues_de_traducir(t.traducir_qwen(t.antes_de_traducir(frase), segundos)), True
    except Exception as error:
        return f"❌ {error}", False


# Probamos TODAS las frases con un modelo y luego con el otro. Si los alternamos,
# en 16 GB no caben los dos: Ollama descarga uno y recarga el otro en cada frase,
# y los tiempos salen inflados (~5-9 s en vez de ~1 s).
tiempos = {m: [] for m in MODELOS}
fallas = {m: 0 for m in MODELOS}
resultados = {m: [] for m in MODELOS}
for modelo in MODELOS:
    print(f"⏳ Cargando {modelo}...")
    probar(modelo, "こんにちは", 1)          # "calentamos" el modelo (esto no se mide)
    for frase, segundos in frases:
        inicio = time.perf_counter()
        resultado, bien = probar(modelo, frase, segundos)
        tiempos[modelo].append(time.perf_counter() - inicio)
        fallas[modelo] += not bien
        resultados[modelo].append(" ".join(resultado.split()))   # sin saltos de línea

for i, (frase, segundos) in enumerate(frases):
    print(f"\n🇯🇵 {frase}   (🎙️ {segundos} s)")
    for modelo in MODELOS:
        print(f"   {modelo:12} {resultados[modelo][i]}   ({tiempos[modelo][i]:.2f} s)")

print("\n📊 Resumen:")
for modelo in MODELOS:
    lista = tiempos[modelo]
    print(f"   {modelo:12} promedio {sum(lista) / len(lista):.2f} s, máximo {max(lista):.2f} s, "
          f"falló {fallas[modelo]} de {len(frases)}")

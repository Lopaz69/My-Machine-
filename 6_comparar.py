import time
import ctranslate2
import transformers
from glosario import antes_de_traducir, despues_de_traducir

# ---------- Ayudante para modelos Opus ----------
def crear_opus(carpeta, nombre_hf):
    modelo = ctranslate2.Translator(carpeta)
    tokenizer = transformers.AutoTokenizer.from_pretrained(nombre_hf)

    def traducir(texto):
        tokens = tokenizer.convert_ids_to_tokens(tokenizer.encode(texto))
        salida = modelo.translate_batch([tokens])[0].hypotheses[0]
        return tokenizer.decode(tokenizer.convert_tokens_to_ids(salida), skip_special_tokens=True)

    return traducir


opus_ja_es = crear_opus("opus-ja-es", "Helsinki-NLP/opus-mt-ja-es")
opus_ja_en = crear_opus("opus-ja-en", "Helsinki-NLP/opus-mt-ja-en")
opus_en_es = crear_opus("opus-en-es", "Helsinki-NLP/opus-mt-en-es")


def opus_puente(texto):
    ingles = opus_ja_en(texto)
    return f"{opus_en_es(ingles)}   [🇺🇸 {ingles}]"


# ---------- NLLB ----------
nllb = ctranslate2.Translator("nllb-600m")
nllb_tok = transformers.AutoTokenizer.from_pretrained(
    "facebook/nllb-200-distilled-600M", src_lang="jpn_Jpan"
)


def traducir_nllb(texto):
    tokens = nllb_tok.convert_ids_to_tokens(nllb_tok.encode(texto))
    resultado = nllb.translate_batch([tokens], target_prefix=[["spa_Latn"]])
    salida = resultado[0].hypotheses[0][1:]   # quitamos la etiqueta "spa_Latn"
    return nllb_tok.decode(nllb_tok.convert_tokens_to_ids(salida))


# ---------- Frases reales de Jujutsu Kaisen ----------
frases = [
    "悪いけどまだ死ぬわけにはいかねえんだ",
    "とんでもねえ呪力量だ",
    "話は終わり",
    "俺の弟に手を出して生きて帰れると思っているのか",
    "全てのひずみがあの時始まったのかもしれない",
    "全部壊して",
    "抱いてやる",
    "俺のせいで大勢死んだんだぞ",
    "頼むお前の力が必要だ",
    "自分のためだけに生きるのはきっといつか限界が来る",
    "行くよ里佳",
    "虎杖悠仁は僕が殺します",
    "ごめんね虎杖君",
    "五条悟が封印された",
    "五条先生の教え子だもん",
    "領域展開",
    "呪術全盛平安のような",
]

traductores = [
    ("Opus directo", opus_ja_es),
    ("Opus puente ", opus_puente),
    ("NLLB        ", traducir_nllb),
]

for frase in frases:
    print(f"\n🇯🇵 {frase}")
    print(f"📖 {antes_de_traducir(frase)}")
    for nombre, funcion in traductores:
        t = time.perf_counter()
        resultado = despues_de_traducir(funcion(antes_de_traducir(frase)))
        print(f"   {nombre}: {resultado}   ({time.perf_counter() - t:.2f} s)")


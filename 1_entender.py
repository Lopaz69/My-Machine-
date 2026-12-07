import wave
import numpy as np
import sherpa_onnx

carpeta = "sherpa-onnx-zipformer-ja-reazonspeech-2024-08-01"
reconocedor = sherpa_onnx.OfflineRecognizer.from_transducer(
    encoder=f"{carpeta}/encoder-epoch-99-avg-1.int8.onnx",
    decoder=f"{carpeta}/decoder-epoch-99-avg-1.onnx",
    joiner=f"{carpeta}/joiner-epoch-99-avg-1.int8.onnx",
    tokens=f"{carpeta}/tokens.txt",
    num_threads=4,
)

with wave.open("prueba.wav") as f:
    frecuencia = f.getframerate()
    datos = f.readframes(f.getnframes())
muestras = np.frombuffer(datos, dtype=np.int16).astype(np.float32) / 32768

stream = reconocedor.create_stream()
stream.accept_waveform(frecuencia, muestras)
reconocedor.decode_stream(stream)
print("🇯🇵", stream.result.text)
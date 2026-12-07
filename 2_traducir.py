import argostranslate.package
import ctranslate2
import transformers
from glosario import aplicar_glosario


# Solo la primera vez: descarga los paquetes de idioma
argostranslate.package.update_package_index()
disponibles = argostranslate.package.get_available_packages()
for origen, destino in [("ja", "en"), ("en", "es")]:
    paquete = next(p for p in disponibles if p.from_code == origen and p.to_code == destino)
    argostranslate.package.install_from_path(paquete.download())

texto = "こんにちは!僕の名前はナルトだ。絶対に火影になってやる!"
print("🇲🇽", argostranslate.translate.translate(texto, "ja", "es"))
#!/bin/bash
# Ver un episodio guardado, doblado al español (episodio.py). En la Raspberry Pi, instalar_pi.sh
# lo deja como el comando "ver", que se escribe desde cualquier carpeta:
#   ver                                  el primer episodio de la carpeta episodios/
#   ver episodios/otro_capitulo.mp4      otro episodio
#   ver vivo                             traduce en ese momento, sin usar el doblaje guardado
# El botón o Enter pausan; Ctrl + C sale.
CARPETA=$(dirname "$(readlink -f "$0")")
[ "$1" = vivo ] && { vivo=--vivo; shift; }
if [ -n "$1" ]; then
    ruta=$(realpath -m "$1")
    shift
else
    ruta=$(ls "$CARPETA"/episodios/*.{mp4,mkv,webm,mov,avi} 2>/dev/null | head -1)
    [ -n "$ruta" ] || { echo "❌ No hay ningún video en $CARPETA/episodios"; exit 1; }
fi
# Con "sudo su" quedaban archivos de root que después el usuario normal ya no podía usar
dueno=$(stat -c %U "$CARPETA")
if [ "$(id -u)" = 0 ] && [ "$dueno" != root ]; then
    exec sudo -u "$dueno" "$0" ${vivo:+vivo} "$ruta" "$@"
fi
# Si ya había un episodio corriendo, lo cierra: dos a la vez se estorban
for anterior in $(pgrep -u "$(id -u)" -f "^.venv/bin/python episodio.py"); do
    pkill -P "$anterior"
    kill "$anterior"
    sleep 1
done 2>/dev/null
cd "$CARPETA" && exec .venv/bin/python episodio.py "$ruta" "$@" $vivo

"""Habla con yt-dlp y con internet.

Pide los datos de un video, lo descarga y baja su miniatura.
"""

import io
import logging
import os
import urllib.request
from typing import Callable

import yt_dlp
from PIL import Image

# Formato de un solo archivo: video y audio juntos, sin usar ffmpeg.
# Si el sitio no ofrece mp4, se conforma con el mejor archivo unico que haya.
FORMATO_VIDEO = "best[ext=mp4]/best"

# Tamaño maximo con el que se guardan las miniaturas (mantinene proporciones de youtube).
# hace que pasen a pesar unos pocos KB en vez de varios cientos.
TAMANIO_MINIATURA_GUARDADA = (320, 180)

SEGUNDOS_ESPERA_MINIATURA = 10


class ErrorDescarga(Exception):
    """Error al pedir datos o descargar, con un mensaje para el usuario."""


def traducir_error(error: yt_dlp.utils.DownloadError) -> str:
    """Convierte un error de yt-dlp en un mensaje corto."""
    texto = str(error).lower()

    if "private" in texto:
        return "El video es privado."
    if "is not a valid url" in texto or "unsupported url" in texto:
        return "El link no es valido o el sitio no tiene soporte."
    if "unavailable" in texto or "removed" in texto or "deleted" in texto:
        return "El video no esta disponible. Puede que lo hayan borrado."
    if "getaddrinfo" in texto or "timed out" in texto or "connection" in texto:
        return "No se pudo conectar. Revisa tu conexion a internet."
    return "No se pudo descargar el video. Revisa el link e intenta de nuevo."


def formatear_duracion(segundos: float | None) -> str:
    """Convierte segundos a texto como 4:32 o 1:02:15.

    Los directos no tienen duracion, en ese caso devuelve desconocida.
    """
    if segundos is None:
        return "desconocida"
    # yt-dlp da la duracion en segundos.
    horas, resto = divmod(int(segundos), 3600)
    minutos, segundos_sueltos = divmod(resto, 60)

    if horas > 0:
        return f"{horas}:{minutos:02d}:{segundos_sueltos:02d}"
    return f"{minutos}:{segundos_sueltos:02d}"


def obtener_informacion(url: str) -> dict:
    """Pide los datos del video sin descargarlo.

    Devuelve un diccionario con titulo, canal, duracion, miniatura_url e
    identificador. Si algo sale mal tira ErrorDescarga.
    """
    opciones = {
        # quiet hace que no salte nada en la terminal.
        # noplaylist hace que solo descargue el video del link aunque
        # en la url este una playlist adjunta.
        "quiet": True,
        "noplaylist": True,
    }

    try:
        with yt_dlp.YoutubeDL(opciones) as descargador:
            datos = descargador.extract_info(url, download=False)
    except yt_dlp.utils.DownloadError as error:
        logging.error("No se pudo obtener informacion de %s: %s", url, error)
        raise ErrorDescarga(traducir_error(error))

    informacion = {
        # Diccionario propio, porque yt-dlp trae muchos datos.
        "titulo": datos.get("title", "Sin titulo"),
        "canal": datos.get("uploader", "Canal desconocido"),
        "duracion": formatear_duracion(datos.get("duration")),
        "miniatura_url": datos.get("thumbnail", ""),
        "identificador": datos.get("id", "sin_identificador"),
    }
    logging.info("Informacion obtenida: %s", informacion["titulo"])
    return informacion


def descargar_video(url: str, carpeta: str, funcion_progreso: Callable[[dict], None]) -> str:
    """Descarga el video en la carpeta seleccionada y devuelve la ruta del archivo.

    yt-dlp llama a funcion_progreso muchas veces durante la descarga, con un
    diccionario que trae el estado y los bytes bajados. Si algo sale mal lanza
    ErrorDescarga.
    """
    opciones = {
        "format": FORMATO_VIDEO,
        "outtmpl": os.path.join(carpeta, "%(title)s.%(ext)s"),
        "noplaylist": True,
        # Sin overwrites igual a True yt-dlp no permite sobrescribir archivos existentes.
        "overwrites": True,
        "quiet": True,
        "noprogress": True,
        "progress_hooks": [funcion_progreso],
    }

    try:
        with yt_dlp.YoutubeDL(opciones) as descargador:
            datos = descargador.extract_info(url, download=True)
            ruta_archivo = descargador.prepare_filename(datos)
    except yt_dlp.utils.DownloadError as error:
        logging.error("No se pudo descargar %s: %s", url, error)
        raise ErrorDescarga(traducir_error(error))

    logging.info("Video descargado en %s", ruta_archivo)
    return ruta_archivo


def descargar_miniatura(url_miniatura: str, identificador: str, carpeta: str) -> str:
    """Baja la miniatura del video y la guarda como <identificador>.jpg.

    Devuelve la ruta de la imagen guardada, o un string vacio si no se pudo.
    """
    if url_miniatura == "":
        return ""

    os.makedirs(carpeta, exist_ok=True)
    ruta_miniatura = os.path.join(carpeta, identificador + ".jpg")

    try:
        with urllib.request.urlopen(url_miniatura, timeout=SEGUNDOS_ESPERA_MINIATURA) as respuesta:
            contenido = respuesta.read()

        # Muchos sitios mandan la imagen en formato webp.
        # La paso por Pillow, eso asegura que lo que se guarda sea un jpg (pesa menos).
        with Image.open(io.BytesIO(contenido)) as imagen:
            imagen_rgb = imagen.convert("RGB")
        imagen_rgb.thumbnail(TAMANIO_MINIATURA_GUARDADA)
        imagen_rgb.save(ruta_miniatura, "JPEG")

    # OSError cubre los errores de red, los de disco y las imagenes que Pillow
    # no reconoce, porque todos esos errores heredan de OSError.
    except OSError as error:
        logging.warning("No se pudo bajar la miniatura %s: %s", url_miniatura, error)
        return ""

    return ruta_miniatura

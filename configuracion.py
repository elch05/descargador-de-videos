"""Guarda y lee las preferencias del usuario.

Por ahora la unica preferencia es la carpeta donde se guardan los videos.
"""

import json
import logging
import os

# Todas las rutas se arman a partir de la carpeta donde esta este archivo.
# Asi el programa encuentra sus archivos aunque se ejecute desde otro lugar.
CARPETA_PROYECTO = os.path.dirname(os.path.abspath(__file__))

ARCHIVO_CONFIGURACION = os.path.join(CARPETA_PROYECTO, "configuracion.json")
CARPETA_POR_DEFECTO = os.path.join(CARPETA_PROYECTO, "descargas")


def cargar_configuracion() -> dict:
    """Lee la configuracion guardada.

    Si el archivo no existe o esta roto, devuelve la configuracion por defecto
    en vez de fallar.
    """
    configuracion_por_defecto = {"carpeta_descargas": CARPETA_POR_DEFECTO}

    try:
        with open(ARCHIVO_CONFIGURACION, "r", encoding="utf-8") as archivo:
            configuracion = json.load(archivo)
    except FileNotFoundError:
        # Es normal la primera vez que se abre el programa.
        return configuracion_por_defecto
    except json.JSONDecodeError as error:
        logging.warning("El archivo de configuracion esta roto: %s", error)
        return configuracion_por_defecto

    # Si alguien edito el archivo a mano y no quedo un diccionario, no sirve.
    if not isinstance(configuracion, dict):
        logging.warning("El archivo de configuracion no tiene el formato esperado")
        return configuracion_por_defecto

    return configuracion


def obtener_carpeta_descargas() -> str:
    """Devuelve la carpeta de descarga guardada, o la carpeta por defecto."""
    configuracion = cargar_configuracion()
    return configuracion.get("carpeta_descargas", CARPETA_POR_DEFECTO)


def guardar_carpeta_descargas(ruta: str) -> None:
    """Guarda en el archivo de configuracion la carpeta de descarga seleccionada."""
    configuracion = cargar_configuracion()
    configuracion["carpeta_descargas"] = ruta

    with open(ARCHIVO_CONFIGURACION, "w", encoding="utf-8") as archivo:
        json.dump(configuracion, archivo, ensure_ascii=False, indent=4)

    logging.info("Nueva carpeta de descarga: %s", ruta)

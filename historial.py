"""Lee y escribe el historial de descargas y sus miniaturas.

Cada entrada del historial es un diccionario con las claves titulo, canal,
url, duracion, archivo, miniatura, fecha e identificador. La entrada mas
reciente va siempre primera en la lista.
"""

import json
import logging
import os

from configuracion import CARPETA_PROYECTO

ARCHIVO_HISTORIAL = os.path.join(CARPETA_PROYECTO, "historial.json")
CARPETA_MINIATURAS = os.path.join(CARPETA_PROYECTO, "miniaturas")

# Guardar 1000 entradas no cuesta nada, pero dibujar 1000 filas en la ventana
# es lentooo. Por eso se guardan muchas y se muestran pocas.
LIMITE_HISTORIAL = 1000
FILAS_VISIBLES = 50


def cargar_historial() -> list:
    """Lee el historial guardado.

    Si el archivo no existe o esta roto, devuelve una lista vacia.
    """
    try:
        with open(ARCHIVO_HISTORIAL, "r", encoding="utf-8") as archivo:
            entradas = json.load(archivo)
    except FileNotFoundError:
        # Es normal la primera vez que se abre el programa.
        return []
    except json.JSONDecodeError as error:
        logging.warning("El archivo de historial esta roto: %s", error)
        return []

    if not isinstance(entradas, list):
        logging.warning("El archivo de historial no tiene el formato esperado")
        return []

    return entradas


def guardar_historial(entradas: list) -> None:
    """Escribe la lista completa de entradas en el archivo de historial."""
    with open(ARCHIVO_HISTORIAL, "w", encoding="utf-8") as archivo:
        json.dump(entradas, archivo, ensure_ascii=False, indent=4)


def borrar_miniatura(ruta_miniatura: str, entradas_restantes: list) -> None:
    """Borra el archivo de una miniatura, salvo que otra entrada todavia la use.

    Si el mismo video se descargo dos veces, las dos entradas comparten la
    miniatura, y borrarla dejaria a la otra entrada sin imagen.
    """
    if ruta_miniatura == "":
        return

    for entrada in entradas_restantes:
        if entrada["miniatura"] == ruta_miniatura:
            return

    try:
        os.remove(ruta_miniatura)
    except FileNotFoundError:
        # Si ya no estaba, no hay nada que borrar.
        return
    except OSError as error:
        logging.warning("No se pudo borrar la miniatura %s: %s", ruta_miniatura, error)


def mismo_archivo(ruta_uno: str, ruta_dos: str) -> bool:
    """Indica si dos rutas apuntan al mismo archivo."""
    return os.path.normcase(ruta_uno) == os.path.normcase(ruta_dos)


def agregar_entrada(entrada: dict) -> list:
    """Agrega una entrada al principio del historial y lo guarda.

    Si se pasa del limite, borra las entradas mas viejas junto con sus
    miniaturas. Devuelve la lista actualizada y descarta las entradas
    anteriores que apuntan al mismo archivo.
    """
    entradas_anteriores = cargar_historial()

    # Volver a descargar un video en la misma carpeta pisa el mismo archivo.
    # La entrada vieja apuntaria a ese archivo y quedaria repetida.
    entradas = [entrada]
    entradas_descartadas = []
    for entrada_anterior in entradas_anteriores:
        if mismo_archivo(entrada_anterior["archivo"], entrada["archivo"]):
            entradas_descartadas.append(entrada_anterior)
        else:
            entradas.append(entrada_anterior)

    while len(entradas) > LIMITE_HISTORIAL:
        # pop() sin argumento saca la ultima, que es la mas vieja.
        entradas_descartadas.append(entradas.pop())

    # Las miniaturas se borran al final, cuando ya se sabe que entradas quedan.
    for entrada_descartada in entradas_descartadas:
        borrar_miniatura(entrada_descartada["miniatura"], entradas)

    guardar_historial(entradas)
    return entradas


def quitar_entrada(ruta_archivo: str) -> None:
    """Saca del historial las entradas de un archivo y borra su miniatura si nadie mas la usa."""
    entradas_anteriores = cargar_historial()

    entradas = []
    entradas_descartadas = []
    for entrada in entradas_anteriores:
        if mismo_archivo(entrada["archivo"], ruta_archivo):
            entradas_descartadas.append(entrada)
        else:
            entradas.append(entrada)

    for entrada_descartada in entradas_descartadas:
        borrar_miniatura(entrada_descartada["miniatura"], entradas)

    guardar_historial(entradas)


def archivo_sigue_existiendo(ruta: str) -> bool:
    """Indica si el archivo descargado todavia esta donde se guardo."""
    return os.path.isfile(ruta)
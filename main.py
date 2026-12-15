"""Punto de entrada del Descargador de Videos: prepara el log y abre la ventana."""

import logging
import os

from configuracion import CARPETA_PROYECTO
from interfaz import VentanaPrincipal

ARCHIVO_LOG = os.path.join(CARPETA_PROYECTO, "descargador.log")


def configurar_registro() -> None:
    """Configura el log para que guarde fecha, hora, nivel y mensaje en un archivo."""
    logging.basicConfig(
        filename=ARCHIVO_LOG,
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        encoding="utf-8",
    )


def main() -> None:
    """Arranca el programa y espera interaccion o cierre."""
    configurar_registro()
    ventana = VentanaPrincipal()
    ventana.mainloop()


if __name__ == "__main__":
    main()

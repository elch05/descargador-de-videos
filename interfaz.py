"""La ventana del programa y las geniales filas de su lista de hermosas descargas."""

import logging
import os
import subprocess
import sys
from datetime import datetime
from tkinter import Event, filedialog
from typing import Callable

import customtkinter as ctk
from PIL import Image

import configuracion
import descargas
import historial

TITULO_VENTANA = "All-ish-Descargas"
TAMANIO_VENTANA = "850x600"
ESCALA_WIDGETS = 1.1

TAMANIO_MINIATURA = (128, 72)
ANCHO_TEXTO_FILA = 380
COLOR_ERROR = "#E5484D"
COLOR_GRIS = "gray50"
ICONO_CARPETA = "\U0001F4C1"
ICONO_REFRESCAR = "\U0001F504"
SEPARACION_FILAS = 5


def calcular_porcentaje(datos: dict) -> int | None:
    """Calcula el porcentaje descargado a partir de un aviso de yt-dlp.

    Devuelve None si el aviso no es de descarga o si no se sabe el tamaño total.
    """
    if datos["status"] != "downloading":
        return None

    # A veces yt-dlp no sabe el tamaño total y solo tiene una estimacion,
    # y a veces no tiene ninguna de las dos.
    total = datos.get("total_bytes") or datos.get("total_bytes_estimate")
    if not total:
        return None

    # Con una estimacion, lo bajado puede pasarse un poco del total.
    return min(int(datos["downloaded_bytes"] * 100 / total), 100)


class FilaDescarga(ctk.CTkFrame):
    """Una fila de la lista: un video, info y el estado de su descarga.

    La fila arranca en estado 'Obteniendo informacion' y despues se le van
    llamando los metodos mostrar_... a medida que avanza la descarga.
    """

    def __init__(
        self,
        contenedor: ctk.CTkScrollableFrame,
        url: str,
        funcion_volver_a_descargar: Callable[[str], None],
    ) -> None:
        """Arma todos los widgets de la fila y muestra el texto de espera."""
        super().__init__(contenedor)
        self.url = url
        self.funcion_volver_a_descargar = funcion_volver_a_descargar
        self.ruta_archivo = ""

        # Hay que guardar la imagen en la fila. Si no se guarda, Python la
        # borra de memoria y la miniatura desaparece de la pantalla.
        self.imagen_miniatura = None

        # La columna del texto es la unica que se estira con la ventana.
        self.grid_columnconfigure(1, weight=1)

        self.etiqueta_miniatura = ctk.CTkLabel(
            self, text="", width=TAMANIO_MINIATURA[0], height=TAMANIO_MINIATURA[1]
        )
        self.etiqueta_titulo = ctk.CTkLabel(
            self,
            text=url,
            anchor="w",
            justify="left",
            wraplength=ANCHO_TEXTO_FILA,
            font=ctk.CTkFont(weight="bold"),
        )
        self.etiqueta_detalle = ctk.CTkLabel(self, text="", anchor="w")
        self.etiqueta_estado = ctk.CTkLabel(
            self,
            text="Obteniendo informacion...",
            anchor="w",
            justify="left",
            wraplength=ANCHO_TEXTO_FILA,
        )
        self.barra_progreso = ctk.CTkProgressBar(self)
        self.barra_progreso.set(0)
        self.boton_abrir_carpeta = ctk.CTkButton(
            self, text="Abrir carpeta", width=110, command=self.abrir_carpeta
        )
        self.boton_volver_a_descargar = ctk.CTkButton(
            self, text="Volver a descargar", width=140, command=self.volver_a_descargar
        )

        self.boton_cerrar = ctk.CTkButton(
            self,
            text="X",
            width=28,
            height=28,
            fg_color="transparent",
            hover_color=COLOR_ERROR,
            border_width=1,
            command=self.cerrar,
        )

        # VISUALIZACION DE LA GRILLA COMO REFERNCIA:
        #
        #  columna 0   columna 1                       columna 2       columna 3
        # +-----------+-------------------------------+---------------+--------------------+
        # |           | Titulo               (fila 0) |               |                    |
        # | miniatura | Canal | duracion     (fila 1) | Abrir carpeta | Volver a descargar |
        # | (ocupa 4  | Estado               (fila 2) |               |                    |
        # |  filas)   | [barra de progreso]  (fila 3) |               |                    |
        # +-----------+-------------------------------+---------------+--------------------+
        # La barra de progreso y los botones se crean ahora, pero se ubican en
        # la fila recien cuando hacen falta.
        self.etiqueta_miniatura.grid(row=0, column=0, rowspan=4, padx=10, pady=10)
        self.etiqueta_titulo.grid(row=0, column=1, sticky="w", pady=(10, 0))
        self.etiqueta_detalle.grid(row=1, column=1, sticky="w")
        self.etiqueta_estado.grid(row=2, column=1, sticky="w", pady=(0, 10))

    def mostrar_datos(self, titulo: str, canal: str, duracion: str, ruta_miniatura: str) -> None:
        """Muestra el titulo, el canal, la duracion y la miniatura del video."""
        self.etiqueta_titulo.configure(text=titulo)
        self.etiqueta_detalle.configure(text=f"{canal}  |  {duracion}")
        self.mostrar_miniatura(ruta_miniatura)

    def mostrar_miniatura(self, ruta_miniatura: str) -> None:
        """Abre la imagen guardada y la pone a la izquierda de la fila."""
        if ruta_miniatura == "":
            self.etiqueta_miniatura.configure(text="Sin imagen")
            return

        try:
            with Image.open(ruta_miniatura) as archivo_imagen:
                # Se hace una copia porque el archivo se cierra al salir del with.
                imagen = archivo_imagen.copy()
        except OSError as error:
            logging.warning("No se pudo abrir la miniatura %s: %s", ruta_miniatura, error)
            self.etiqueta_miniatura.configure(text="Sin imagen")
            return

        self.imagen_miniatura = ctk.CTkImage(
            light_image=imagen, dark_image=imagen, size=TAMANIO_MINIATURA
        )
        self.etiqueta_miniatura.configure(image=self.imagen_miniatura)

    def mostrar_descargando(self) -> None:
        """Pasa la fila al estado 'Descargando', con la barra en cero."""
        self.etiqueta_estado.configure(text="Descargando... 0%")
        self.barra_progreso.set(0)
        self.barra_progreso.grid(row=3, column=1, sticky="ew", padx=(0, 10), pady=(0, 10))

    def mostrar_progreso(self, porcentaje: int) -> None:
        """Actualiza la barra y el porcentaje de la descarga."""
        self.barra_progreso.set(porcentaje / 100)
        self.etiqueta_estado.configure(text=f"Descargando... {porcentaje}%")

    def mostrar_descargado(self, ruta_archivo: str) -> None:
        """Pasa la fila al estado 'Descargado' y muestra sus dos botones."""
        self.ruta_archivo = ruta_archivo
        self.barra_progreso.grid_remove()
        self.etiqueta_estado.configure(text="Descargado")
        self.boton_abrir_carpeta.grid(row=0, column=2, rowspan=4, padx=(0, 5))
        self.boton_volver_a_descargar.grid(row=0, column=3, rowspan=4, padx=(0, 10))

    def mostrar_archivo_no_encontrado(self, ruta_archivo: str) -> None:
        """Igual que 'Descargado', pero avisa que el archivo ya no esta."""
        self.mostrar_descargado(ruta_archivo)
        self.etiqueta_estado.configure(text="Archivo no encontrado", text_color=COLOR_GRIS)
        self.boton_abrir_carpeta.grid_remove()
        self.boton_cerrar.grid(row=0, column=4, rowspan=4, padx=(0, 10))

    def mostrar_error(self, mensaje: str) -> None:
        """Muestra el mensaje de error en rojo."""
        self.barra_progreso.grid_remove()
        self.etiqueta_estado.configure(text=mensaje, text_color=COLOR_ERROR)
        self.boton_cerrar.grid(row=0, column=4, rowspan=4, padx=(0, 10))

    def abrir_carpeta(self) -> None:
        """Abre el explorador de archivos en la carpeta donde quedo el video."""
        # Puede que el archivo se haya borrado despues de abrir el programa.
        if not historial.archivo_sigue_existiendo(self.ruta_archivo):
            self.mostrar_archivo_no_encontrado(self.ruta_archivo)
            return

        carpeta = os.path.dirname(self.ruta_archivo)

        # Cada sistema operativo tiene su propia forma de abrir una carpeta.
        try:
            if sys.platform == "win32":
                os.startfile(carpeta)
            elif sys.platform == "darwin":
                subprocess.run(["open", carpeta], check=False)
            else:
                subprocess.run(["xdg-open", carpeta], check=False)
        except OSError as error:
            logging.error("No se pudo abrir la carpeta %s: %s", carpeta, error)

    def cerrar(self) -> None:
        """Saca la fila de la lista.

        Si la fila es de un archivo que ya no esta, tambien lo saca del
        historial, para que no vuelva a aparecer al abrir el programa.
        """
        if self.ruta_archivo != "":
            historial.quitar_entrada(self.ruta_archivo)
        # destroy() es un metodo que la fila hereda de CTkFrame: la borra de la
        # ventana junto con todo lo que tiene adentro.
        self.destroy()

    def volver_a_descargar(self) -> None:
        """Le pide a la ventana que descargue otra vez el link de esta fila."""
        self.funcion_volver_a_descargar(self.url)


class VentanaPrincipal(ctk.CTk):
    """La ventana del programa: carpeta arriba, lista en el medio y link abajo."""

    def __init__(self) -> None:
        """Arma la ventana y dibuja las descargas guardadas en el historial."""
        super().__init__()
        self.title(TITULO_VENTANA)
        self.geometry(TAMANIO_VENTANA)
        self.resizable(False, False)
        ctk.set_widget_scaling(ESCALA_WIDGETS)

        self.carpeta_descargas = configuracion.obtener_carpeta_descargas()
        self.descargando = False

        # Datos de la descarga en curso, que usa la funcion de progreso.
        self.fila_actual = None
        self.ultimo_porcentaje = -1

        # Cada vez que cambia el texto del campo, tkinter llama a al_cambiar_link.
        self.texto_link = ctk.StringVar()
        self.texto_link.trace_add("write", self.al_cambiar_link)

        # La fila 1 (la lista) es la que se estira cuando se agranda la ventana.
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self.crear_barra_superior()
        self.crear_lista_descargas()
        self.crear_barra_inferior()
        # Apretar Enter en el campo hace lo mismo que el boton Descargar.
        self.campo_link.bind("<Return>", self.al_apretar_enter)
        self.cargar_filas_del_historial()

        self.protocol("WM_DELETE_WINDOW", self.al_cerrar_ventana)

    def crear_barra_superior(self) -> None:
        """Crea el boton de carpeta y la etiqueta con la ruta de descarga."""
        barra_superior = ctk.CTkFrame(self, fg_color="transparent")
        barra_superior.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 5))
        barra_superior.grid_columnconfigure(1, weight=1)

        self.boton_carpeta = ctk.CTkButton(
            barra_superior,
            text=ICONO_CARPETA,
            width=40,
            font=ctk.CTkFont(size=18),
            command=self.elegir_carpeta,
        )
        self.boton_carpeta.grid(row=0, column=0)

        self.etiqueta_carpeta = ctk.CTkLabel(
            barra_superior, text=self.carpeta_descargas, anchor="w"
        )
        self.etiqueta_carpeta.grid(row=0, column=1, sticky="ew", padx=(10, 0))

        self.boton_refrescar = ctk.CTkButton(
            barra_superior,
            text=ICONO_REFRESCAR,
            width=40,
            font=ctk.CTkFont(size=18),
            command=self.refrescar_lista,
        )
        self.boton_refrescar.grid(row=0, column=2, padx=(10, 0))

    def crear_lista_descargas(self) -> None:
        """Crea la lista con barra de desplazamiento donde van las filas."""
        self.lista_descargas = ctk.CTkScrollableFrame(self)
        self.lista_descargas.grid(row=1, column=0, sticky="nsew", padx=10, pady=5)

    def crear_barra_inferior(self) -> None:
        """Crea el campo para pegar el link y el boton Descargar."""
        barra_inferior = ctk.CTkFrame(self, fg_color="transparent")
        barra_inferior.grid(row=2, column=0, sticky="ew", padx=10, pady=(5, 10))
        barra_inferior.grid_columnconfigure(1, weight=1)

        etiqueta_link = ctk.CTkLabel(barra_inferior, text="Link del video:")
        etiqueta_link.grid(row=0, column=0, padx=(0, 10))

        self.campo_link = ctk.CTkEntry(barra_inferior, textvariable=self.texto_link)
        self.campo_link.grid(row=0, column=1, sticky="ew")

        # Arranca deshabilitado porque el campo arranca vacio.
        self.boton_descargar = ctk.CTkButton(
            barra_inferior,
            text="Descargar",
            state="disabled",
            command=self.al_apretar_descargar,
        )
        self.boton_descargar.grid(row=0, column=2, padx=(10, 0))

    def cargar_filas_del_historial(self) -> None:
        """Dibuja las descargas mas recientes del historial, de la mas nueva a la mas vieja."""
        entradas = historial.cargar_historial()

        for entrada in entradas[:historial.FILAS_VISIBLES]:
            fila = FilaDescarga(self.lista_descargas, entrada["url"], self.descargar)
            fila.mostrar_datos(
                entrada["titulo"], entrada["canal"], entrada["duracion"], entrada["miniatura"]
            )

            if historial.archivo_sigue_existiendo(entrada["archivo"]):
                fila.mostrar_descargado(entrada["archivo"])
            else:
                fila.mostrar_archivo_no_encontrado(entrada["archivo"])

            # El historial ya viene de la mas nueva a la mas vieja, asi que
            # alcanza con ir agregando cada fila abajo de la anterior.
            fila.pack(fill="x", padx=SEPARACION_FILAS, pady=SEPARACION_FILAS)

    def refrescar_lista(self) -> None:
        """Borra las filas y las vuelve a dibujar desde el historial.

        Sirve para ver si algun archivo se borro o volvio mientras el programa
        estaba abierto, porque al dibujar cada fila se revisa si su archivo esta.
        """
        for fila in self.lista_descargas.pack_slaves():
            fila.destroy()
        self.cargar_filas_del_historial()

    def agregar_fila_arriba(self, url: str) -> FilaDescarga:
        """Crea una fila nueva y la ubica primera en la lista."""
        fila = FilaDescarga(self.lista_descargas, url, self.descargar)
        filas_existentes = self.lista_descargas.pack_slaves()

        if len(filas_existentes) > 0:
            fila.pack(
                fill="x",
                padx=SEPARACION_FILAS,
                pady=SEPARACION_FILAS,
                before=filas_existentes[0],
            )
        else:
            fila.pack(fill="x", padx=SEPARACION_FILAS, pady=SEPARACION_FILAS)

        return fila

    def al_cambiar_link(self, nombre_variable: str, indice: str, modo: str) -> None:
        """Se ejecuta cada vez que cambia el texto del campo del link.

        tkinter siempre le pasa estos tres datos a la funcion, aunque aca no
        hagan falta.
        """
        self.actualizar_boton_descargar()

    def actualizar_boton_descargar(self) -> None:
        """Habilita el boton Descargar solo si hay un link escrito y nada descargando."""
        if self.descargando or self.texto_link.get().strip() == "":
            self.boton_descargar.configure(state="disabled")
        else:
            self.boton_descargar.configure(state="normal")

    def elegir_carpeta(self) -> None:
        """Abre el selector de carpetas y guarda la carpeta elegida."""
        carpeta_elegida = filedialog.askdirectory(
            initialdir=self.carpeta_descargas, title="Elegir carpeta de descarga"
        )

        # Si el usuario cancela, el selector devuelve una cadena vacia.
        if not carpeta_elegida:
            return

        # normpath acomoda las barras de la ruta segun el sistema operativo.
        self.carpeta_descargas = os.path.normpath(carpeta_elegida)
        self.etiqueta_carpeta.configure(text=self.carpeta_descargas)
        configuracion.guardar_carpeta_descargas(self.carpeta_descargas)

    def bloquear_controles(self) -> None:
        """Deshabilita los botones mientras hay una descarga en curso."""
        self.descargando = True
        self.boton_descargar.configure(state="disabled")
        self.boton_carpeta.configure(state="disabled")
        self.boton_refrescar.configure(state="disabled")

    def desbloquear_controles(self) -> None:
        """Vuelve a habilitar los botones cuando termina la descarga."""
        self.descargando = False
        self.boton_carpeta.configure(state="normal")
        self.boton_refrescar.configure(state="normal")
        # El boton Descargar vuelve solo si quedo un link escrito en el campo.
        self.actualizar_boton_descargar()

    def al_apretar_descargar(self) -> None:
        """Toma el link del campo, limpia el campo y empieza la descarga."""
        url = self.texto_link.get().strip()
        self.texto_link.set("")
        self.descargar(url)

    def al_apretar_enter(self, evento: Event) -> None:
        """Hace lo mismo que apretar el boton Descargar.

        invoke() no hace nada si el boton esta deshabilitado: con el campo
        vacio o durante una descarga, Enter no dispara nada.
        """
        self.boton_descargar.invoke()

    def descargar(self, url: str) -> None:
        """Descarga un link de punta a punta, mostrando el avance en una fila nueva.

        La usan el boton Descargar y el boton Volver a descargar de cada fila.
        """
        # Durante la descarga la ventana sigue atendiendo clics (por el
        # self.update de la funcion de progreso), asi que alguien podria apretar
        # Volver a descargar en otra fila. Se ignora hasta que termine esta.
        if self.descargando:
            return

        self.bloquear_controles()
        fila = self.agregar_fila_arriba(url)

        try:
            self.procesar_descarga(url, fila)
        except descargas.ErrorDescarga as error:
            fila.mostrar_error(str(error))

        self.desbloquear_controles()

    def procesar_descarga(self, url: str, fila: FilaDescarga) -> None:
        """Pide los datos, baja la miniatura y el video, y lo guarda en el historial.

        Si algo falla en el camino lanza ErrorDescarga.
        """
        # Pedir los datos tarda unos segundos y mientras tanto la ventana no se
        # redibuja. Por eso se fuerza el dibujo de la fila nueva antes.
        self.update()
        informacion = descargas.obtener_informacion(url)

        ruta_miniatura = descargas.descargar_miniatura(
            informacion["miniatura_url"],
            informacion["identificador"],
            historial.CARPETA_MINIATURAS,
        )
        fila.mostrar_datos(
            informacion["titulo"], informacion["canal"], informacion["duracion"], ruta_miniatura
        )
        fila.mostrar_descargando()
        self.update()

        self.fila_actual = fila
        self.ultimo_porcentaje = -1
        ruta_archivo = descargas.descargar_video(
            url, self.carpeta_descargas, self.actualizar_progreso
        )
        fila.mostrar_descargado(ruta_archivo)
        self.quitar_filas_repetidas(fila, ruta_archivo)


        entrada = {
            "titulo": informacion["titulo"],
            "canal": informacion["canal"],
            "url": url,
            "duracion": informacion["duracion"],
            "archivo": ruta_archivo,
            "miniatura": ruta_miniatura,
            "fecha": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "identificador": informacion["identificador"],
        }

        # El video ya esta bajado. Si falla el guardado del historial no tiene
        # sentido mostrar un error en la fila, alcanza con dejarlo en el log.
        try:
            historial.agregar_entrada(entrada)
        except OSError as error:
            logging.error("No se pudo guardar el historial: %s", error)

    def quitar_filas_repetidas(self, fila_nueva: FilaDescarga, ruta_archivo: str) -> None:
        """Saca de la lista las filas viejas que apuntan al mismo archivo que la nueva."""
        for fila in self.lista_descargas.pack_slaves():
            if fila is fila_nueva:
                continue
            if historial.mismo_archivo(fila.ruta_archivo, ruta_archivo):
                fila.destroy()

    def actualizar_progreso(self, datos: dict) -> None:
        """Recibe los avisos de progreso de yt-dlp y actualiza la fila actual."""
        porcentaje = calcular_porcentaje(datos)

        # yt-dlp avisa muchisimas veces por segundo. La barra solo se toca
        # cuando cambia el porcentaje entero, para no hacer trabajo de mas.
        if porcentaje is not None and porcentaje != self.ultimo_porcentaje:
            self.ultimo_porcentaje = porcentaje
            self.fila_actual.mostrar_progreso(porcentaje)

        # update() va en cada aviso, cambie o no el porcentaje. Si se llamara
        # solo cuando cambia, entre un cambio y otro la ventana no atiende a
        # nadie y queda congelada, varios segundos si la descarga es lenta.
        self.update()

    def al_cerrar_ventana(self) -> None:
        """Cierra la ventana, salvo que haya una descarga en curso.

        Si se cerrara en medio de una descarga, la funcion de progreso
        intentaria dibujar sobre widgets que ya no existen.
        """
        if not self.descargando:
            self.destroy()

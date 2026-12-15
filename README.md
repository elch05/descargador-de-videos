# All-ish-Descargas

Un programa de escritorio para descargar videos pegando el link. Lo hice como
trabajo final de Programacion 1 (Ciencia de Datos, ISTEA), pero sobre todo
porque ya bajaba videos con yt-dlp desde la terminal y queria algo mas comodo.

Pegas el link, le das a descargar (o enter) y el video queda guardado en mp4 en la carpeta
que elegiste. Cada descarga queda en una lista con su miniatura, su titulo y su
canal, y esa lista sigue ahi la proxima vez que abris el programa.



## Que hace

- Descarga videos en mp4 pegando el link
- Muestra titulo, canal, duracion y miniatura de cada uno
- Barra de progreso mientras baja
- Elegis la carpeta donde se descargan los videos y queda guardada
- Lista historial de descargas que se guarda y se vuelve a cargar al abrir el programa
- Boton para abrir la carpeta donde quedo cada video
- Boton para volver a descargar
- Si borraste el video te avisa y podes sacarlo de la lista
- Boton de refrescar para volver a revisar que archivos siguen estando

Debería funcionar con cualquier sitio soportado por yt-dlp, no solo YouTube, solo probe twitter aparte de youtube.



## Que necesitas

Python 3.10 o mas nuevo. Nada mas. Todo se instala con pip.



## Instalacion

    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt

En Linux o Mac la segunda linea es source .venv/bin/activate



## Como se usa

    python main.py

1. Con el boton de la carpeta elegis donde se guardan los videos
2. Pegas el link abajo y apretas descargar, o enter
3. Cuando termina podes abrir la carpeta o volver a descargarlo



## Las librerias que usa:

- yt-dlp, que es la que descarga los videos. La instalo como yt-dlp[default],
  que es la version completa porque trae unos scripts extra que YouTube pide para
  dejar bajar el video. Con la version basica la descarga falla.
- deno, el motor que corre esos scripts. Se instala con pip asi que no hay que
  bajar nada por afuera
- customtkinter, para la ventana y todo eso, sé que esta fuera de los que vimos
- pillow, para las miniaturas

Los videos se bajan en un formato que ya viene con imagen y sonido en el mismo
archivo. Podria utilizar ffmpeg, pero es un programa que pip no puede instalar.
Por lo tanto la calidad queda limitada, pero tampoco es un gran problema. 



## Los archivos y que hacen

- main.py: arranca el programa y configura el log
- interfaz.py: la ventana y las filas de la lista
- descargas.py: todo lo que habla con yt-dlp y con internet
- historial.py: guarda y lee el historial y las miniaturas
- configuracion.py: se acuerda de la carpeta elegida

La primera vez que lo corres se crean solos historial.json, configuracion.json,
descargador.log y las carpetas descargas y miniaturas.



Nota

Lo hice para uso personal a futuro para guardar videos, musica o memes rapido. (musica en mp4, por ahora)
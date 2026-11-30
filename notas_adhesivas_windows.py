# =====================================================================
# IMPORTACIONES
# =====================================================================
import json
import base64
import io
import hashlib
import re
import webbrowser
import os
import tkinter as tk
from tkinter import messagebox
from tkinter import filedialog
from tkinter import ttk
from tkinter import font as tkfont
import sys
import socket
import threading
import queue
import time                         # Para medir el tiempo de las animaciones (así duran siempre lo mismo)
import ctypes
import ctypes.wintypes
import pystray
from PIL import Image, ImageDraw
from PIL import ImageTk, ImageGrab


# =====================================================================
# CONFIGURACIÓN
# =====================================================================

# Colores que aparecen en el menú de colores (el primero es el de las notas nuevas)
# Para agregar un color, solo súmalo a esta lista
# Los 7 primeros son los de siempre; los otros 7 son la segunda fila del menú de colores
COLORES = ["#fff475", "#ccff90", "#a7ffeb", "#aecbfa", "#f8bbd0", "#ffd180", "#e6c9a8",
           "#fff8b8", "#c5e1a5", "#cbf0f8", "#d7aefb", "#fdcfe8", "#ffab91", "#e8eaed"]
COLORES_POR_FILA = 7

# Cómo se ve una pestaña fijada con 📌: botón rojo y una franja roja arriba de la pestaña
COLOR_FIJADA = "#d9534f"
# Color del 📌 cuando la pestaña abierta NO está fijada (gris, se ve "apagado")
COLOR_SIN_FIJAR = "#8a8a8a"

# Texto gris que aparece en el título cuando está vacío
AVISO_TITULO = "Escribe un título..."

# Letra de las pestañas nuevas (se cambia en la barra de abajo de cada nota)
FUENTE_POR_DEFECTO = "Segoe UI"
TAMANO_POR_DEFECTO = 11
# Tamaños que se pueden elegir en la barra de abajo
TAMANOS = [8, 9, 10, 11, 12, 14, 16, 18, 20, 24, 28, 32, 36]

# Máximo de notas abiertas a la vez (muchas notas juntas pueden poner lento o trabar el PC)
# Al llegar al máximo, "Nueva nota" abre una pestaña nueva en la última nota en vez de otra nota
MAX_NOTAS = 4

# Cuánto dura la animación de ocultar las notas en la manija (o de sacarlas de ella), en segundos
DURACION_OCULTAR = 0.22

# Colores de la barra: texto de los botones, la ✕ al pasar el mouse (rojo de Windows) y los links
COLOR_TEXTO_BARRA = "#333333"
COLOR_CERRAR = "#e81123"
COLOR_LINK = "#1d4f91"

# Íconos de la nota: (ícono de la fuente de Windows, símbolo de respaldo si el PC no tiene esa fuente)
# La fuente de íconos es la misma que usan el Explorador y la Configuración de Windows 10 y 11
ICONOS = {
    "menu": ("\ue700", "☰"),
    "agregar": ("\ue710", "+"),
    "minimizar": ("\ue921", "—"),
    "desplegar": ("\ue70d", "▢"),
    "maximizar": ("\ue922", "🗖"),
    "restaurar": ("\ue923", "🗗"),
    "cerrar": ("\ue8bb", "✕"),
    "fijar": ("\ue718", "📌"),
    "fijada": ("\ue840", "📌"),
    "letra": ("\ue8d2", "Aa"),
}

# Cómo reconocer un link: algo que empieza con http://, https:// o www.
# y sigue hasta el próximo espacio o salto de línea
PATRON_LINK = re.compile(r"(https?://\S+|www\.\S+)")

# Archivos de nota: se guardan con la extensión .nota (por dentro son JSON)
EXTENSION = ".nota"
TIPOS_ARCHIVO = [("Nota adhesiva", "*.nota"), ("Todos los archivos", "*.*")]
# Imágenes que se pueden insertar desde ☰ → Insertar imagen
TIPOS_IMAGEN = [("Imágenes", "*.png *.jpg *.jpeg *.gif *.bmp"), ("Todos los archivos", "*.*")]
# Tamaño máximo (en píxeles) con que se guarda una imagen: las más grandes se achican (pesan menos)
IMAGEN_MAXIMA = 1600

# Atajos de teclado POR DEFECTO (funcionan desde cualquier programa)
# Cada usuario puede cambiarlos en ☰ → Configuración
TECLA_RAPIDA = "N"    # Ctrl + Alt + N: crea una nota nueva
TECLA_OCULTAR = "B"   # Ctrl + Alt + B: oculta todas las notas (o las vuelve a mostrar)

# Letras y números que se pueden elegir para los atajos
TECLAS_PERMITIDAS = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")

# Archivo donde se guardan los atajos que elige el usuario
# (en la carpeta de datos de Windows, ej: C:\Users\alons\AppData\Roaming\Notas-adhesivas)
ARCHIVO_CONFIG = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")),
                              "Notas-adhesivas", "config.json")

# Archivo donde se guardan solas las pestañas fijadas con 📌 (en la misma carpeta)
ARCHIVO_FIJADAS = os.path.join(os.path.dirname(ARCHIVO_CONFIG), "fijadas.json")

# Carpeta donde se guardan (una sola vez) las imágenes de las pestañas fijadas
# Así fijadas.json solo anota qué imagen va en cada pestaña y queda liviano
CARPETA_IMAGENES = os.path.join(os.path.dirname(ARCHIVO_CONFIG), "imagenes")

# Carpeta donde se abren Guardar y Abrir: Documentos\Notas (se crea sola la primera vez)
CARPETA_NOTAS = "Notas"

# Puerto interno que usa la app para saber si ya hay una copia abierta
PUERTO_INTERNO = 47231

# Imagen del ícono de la barra de íconos ocultos (va dentro del .exe al compilar)
ARCHIVO_ICONO = "icono.ico"


# =====================================================================
# FUNCIONES DE AYUDA
# =====================================================================

def carpeta_documentos():
    # Devuelve la carpeta Documentos del usuario, preguntándole a Windows dónde está
    # (si OneDrive la tiene, queda en C:\Users\<usuario>\OneDrive\Documentos; si no, en C:\Users\<usuario>\Documents)
    class GUID(ctypes.Structure):
        # Así Windows identifica sus carpetas especiales (Documentos, Imágenes, Escritorio...)
        _fields_ = [("a", ctypes.c_uint32), ("b", ctypes.c_uint16), ("c", ctypes.c_uint16),
                    ("d", ctypes.c_ubyte * 8)]

    documentos = GUID(0xFDD39AD0, 0x238F, 0x46AF,
                      (ctypes.c_ubyte * 8)(0xAD, 0xB4, 0x6C, 0x85, 0x48, 0x03, 0x69, 0xC7))
    ruta = ctypes.c_wchar_p()
    try:
        if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(documentos), 0, None, ctypes.byref(ruta)) == 0:
            try:
                return ruta.value
            finally:
                ctypes.windll.ole32.CoTaskMemFree(ruta)
    except (AttributeError, OSError):
        pass  # Si no se pudo preguntar a Windows, usa la pantalla completa
    return os.path.join(os.path.expanduser("~"), "Documents")


def carpeta_notas():
    # Devuelve Documentos\Notas, y la crea si todavía no existe
    # Si no se puede crear (raro), devuelve Documentos
    documentos = carpeta_documentos()
    ruta = os.path.join(documentos, CARPETA_NOTAS)
    try:
        os.makedirs(ruta, exist_ok=True)
        return ruta
    except OSError:
        return documentos


def oscurecer(color_hex, factor=0.85):
    # Recibe un color como "#fff475" y devuelve uno un poco más oscuro
    # Se usa para que la barra de arriba se note distinta del papel
    # Un color "#RRGGBB" tiene 3 partes: rojo, verde y azul
    # Cada parte se convierte a número (0 a 255) y se multiplica por 0.85
    r = int(int(color_hex[1:3], 16) * factor)
    g = int(int(color_hex[3:5], 16) * factor)
    b = int(int(color_hex[5:7], 16) * factor)
    return f"#{r:02x}{g:02x}{b:02x}"


def acortar(texto, largo):
    # Corta un texto a "largo" letras como máximo, terminando en "…" si se cortó
    return texto if len(texto) <= largo else texto[:largo - 1] + "…"


def pestana_nueva(datos=None):
    # Devuelve una pestaña con todos sus datos; lo que no venga en "datos" queda con el valor por defecto
    datos = datos or {}
    return {
        "titulo": datos.get("titulo", ""),
        "texto": datos.get("texto", ""),
        "color": datos.get("color", COLORES[0]),
        "ruta": datos.get("ruta"),
        "fijada": datos.get("fijada", False),
        "fuente": datos.get("fuente", FUENTE_POR_DEFECTO),
        "tamano": datos.get("tamano", TAMANO_POR_DEFECTO),
        "estilos": list(datos.get("estilos", [])),
        "imagenes": list(datos.get("imagenes", [])),
    }


def lista_encima(lista):
    # Hace que la lista que se despliega de un ttk.Combobox aparezca ENCIMA de las notas
    desplegable = lista.tk.call("ttk::combobox::PopdownWindow", lista)
    lista.tk.call("wm", "attributes", desplegable, "-topmost", 1)


def ruta_recurso(nombre):
    # Devuelve dónde está un archivo que va incluido en la app (como el ícono)
    carpeta = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(carpeta, nombre)


def imagen_icono():
    # Carga la imagen del ícono; si no la encuentra, dibuja una nota amarilla simple
    try:
        return Image.open(ruta_recurso(ARCHIVO_ICONO))
    except OSError:
        imagen = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        dibujo = ImageDraw.Draw(imagen)
        dibujo.rounded_rectangle((6, 6, 58, 58), radius=8, fill=COLORES[0])
        dibujo.rectangle((6, 6, 58, 18), fill=oscurecer(COLORES[0]))
        return imagen


def area_de_trabajo(ventana, x, y):
    # Devuelve (izquierda, arriba, derecha, abajo) de la pantalla donde está el punto (x, y),
    # sin contar la barra de tareas de Windows (así la nota maximizada no la tapa)
    try:
        class INFO_PANTALLA(ctypes.Structure):
            _fields_ = [("cbSize", ctypes.wintypes.DWORD), ("rcMonitor", ctypes.wintypes.RECT),
                        ("rcWork", ctypes.wintypes.RECT), ("dwFlags", ctypes.wintypes.DWORD)]
        user32 = ctypes.windll.user32
        user32.MonitorFromPoint.argtypes = [ctypes.wintypes.POINT, ctypes.wintypes.DWORD]
        user32.MonitorFromPoint.restype = ctypes.c_void_p
        user32.GetMonitorInfoW.argtypes = [ctypes.c_void_p, ctypes.POINTER(INFO_PANTALLA)]
        # Con varias pantallas, usa la que tiene a la nota (2 = la más cercana)
        pantalla = user32.MonitorFromPoint(ctypes.wintypes.POINT(x, y), 2)
        info = INFO_PANTALLA(cbSize=ctypes.sizeof(INFO_PANTALLA))
        if user32.GetMonitorInfoW(pantalla, ctypes.byref(info)):
            area = info.rcWork  # rcWork = la pantalla sin la barra de tareas
            return area.left, area.top, area.right, area.bottom
    except (AttributeError, OSError):
        pass  # Si no se pudo preguntar a Windows, usa la pantalla completa
    return 0, 0, ventana.winfo_screenwidth(), ventana.winfo_screenheight()


def redondear_esquinas(ventana):
    # Windows 11: le pide a Windows que dibuje la ventana con esquinas redondeadas
    # (en Windows 10 Windows simplemente lo ignora y la ventana queda cuadrada)
    try:
        user32, dwmapi = ctypes.windll.user32, ctypes.windll.dwmapi
        user32.GetParent.argtypes = [ctypes.c_void_p]
        user32.GetParent.restype = ctypes.c_void_p
        dwmapi.DwmSetWindowAttribute.argtypes = [ctypes.c_void_p, ctypes.wintypes.DWORD,
                                                 ctypes.c_void_p, ctypes.wintypes.DWORD]
        ventana.update_idletasks()
        hwnd = user32.GetParent(ventana.winfo_id())
        redondas = ctypes.c_int(2)  # 33 = preferencia de esquinas, 2 = redondeadas
        dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(redondas), ctypes.sizeof(redondas))
    except (AttributeError, OSError):
        pass  # Fuera de Windows (o si falla): las esquinas quedan como estaban


def imagen_a_texto(imagen):
    # Convierte una imagen en texto (PNG en base64), para guardarla dentro del archivo .nota
    buffer = io.BytesIO()
    imagen.save(buffer, "PNG")
    return base64.b64encode(buffer.getvalue()).decode("ascii")


def texto_a_imagen(datos):
    # Lo contrario: convierte ese texto otra vez en imagen
    imagen = Image.open(io.BytesIO(base64.b64decode(datos)))
    imagen.load()  # La lee completa ahora (si no, Pillow la leería después, cuando ya no está el buffer)
    return imagen


def preparar_imagen(imagen):
    # Deja la imagen lista para la nota: en colores normales y no más grande que IMAGEN_MAXIMA
    if imagen.mode not in ("RGB", "RGBA"):
        imagen = imagen.convert("RGBA")
    imagen.thumbnail((IMAGEN_MAXIMA, IMAGEN_MAXIMA))
    return imagen


def leer_portapapeles():
    # Devuelve el texto copiado, leído directo del portapapeles de Windows
    # (Tkinter guarda su propia copia y a veces pega algo viejo; así siempre se pega lo último copiado)
    # Devuelve None si no se pudo leer o si no hay texto (ahí Tkinter pega como siempre)
    try:
        user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
    except AttributeError:
        return None  # No es Windows
    user32.GetClipboardData.restype = ctypes.c_void_p
    kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
    if not abrir_portapapeles(user32, None):
        return None
    try:
        datos = user32.GetClipboardData(13)
        if not datos:
            return None
        puntero = kernel32.GlobalLock(datos)
        if not puntero:
            return None
        try:
            return ctypes.wstring_at(puntero)
        finally:
            kernel32.GlobalUnlock(datos)
    finally:
        user32.CloseClipboard()


def escribir_portapapeles(texto, ventana):
    # Pone el texto en el portapapeles de Windows (para que lo pueda pegar cualquier programa)
    # "ventana" es una ventana de la app: Windows exige una para saber quién copió
    # Devuelve True si se pudo
    try:
        user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
    except AttributeError:
        return False
    kernel32.GlobalAlloc.restype = ctypes.c_void_p
    kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalFree.argtypes = [ctypes.c_void_p]
    user32.SetClipboardData.argtypes = [ctypes.wintypes.UINT, ctypes.c_void_p]
    user32.SetClipboardData.restype = ctypes.c_void_p
    datos = texto.encode("utf-16-le") + b"\0\0"
    memoria = kernel32.GlobalAlloc(0x0002, len(datos))
    if not memoria:
        return False
    puntero = kernel32.GlobalLock(memoria)
    ctypes.memmove(puntero, datos, len(datos))
    kernel32.GlobalUnlock(memoria)
    if not abrir_portapapeles(user32, ventana.winfo_id()):
        kernel32.GlobalFree(memoria)
        return False
    try:
        user32.EmptyClipboard()
        if not user32.SetClipboardData(13, memoria):
            kernel32.GlobalFree(memoria)  # Si no lo tomó Windows, hay que liberarla nosotros
            return False
        return True  # Desde aquí la memoria es de Windows: no se libera
    finally:
        user32.CloseClipboard()


def abrir_portapapeles(user32, hwnd):
    # Abre el portapapeles; si otro programa lo está usando justo ahora, reintenta unas veces
    user32.OpenClipboard.argtypes = [ctypes.c_void_p]
    for _ in range(10):
        if user32.OpenClipboard(hwnd):
            return True
        time.sleep(0.02)
    return False


# =====================================================================
# CLASE AYUDA (el cartelito que aparece al dejar el mouse quieto sobre un botón)
#
#  Ejemplo: sobre el 📌 aparece "Fijar pestaña". Sale a la derecha del botón
#  (los botones de la columna) y se va al mover el mouse o al hacer clic.
# =====================================================================
class Ayuda:

    def __init__(self, widget, texto):
        # Conecta el cartelito con un botón (add="+" para no quitarle al botón sus otros eventos)
        self.widget = widget
        self.texto = texto
        self.espera = None   # El "after" que muestra el cartel (None = no hay nada esperando)
        self.cartel = None   # La ventanita del cartel (None = no se ve)
        widget.bind("<Enter>", self.programar, add="+")
        widget.bind("<Leave>", self.esconder, add="+")
        widget.bind("<ButtonPress>", self.esconder, add="+")

    def programar(self, evento=None):
        # El mouse entró al botón: si se queda quieto un rato, aparece el cartel
        self.esconder()
        self.espera = self.widget.after(600, self.mostrar)

    def mostrar(self):
        # Muestra el cartel a la derecha del botón
        self.espera = None
        if not self.widget.winfo_exists() or not self.widget.winfo_viewable():
            return
        self.cartel = tk.Toplevel(self.widget)
        self.cartel.overrideredirect(True)
        self.cartel.attributes("-topmost", True)
        etiqueta = tk.Label(self.cartel, text=self.texto, bg="#2b2b30", fg="#f3f3f3",
                            font=("Segoe UI", 9), padx=8, pady=3)
        etiqueta.pack()
        self.cartel.update_idletasks()
        x = self.widget.winfo_rootx() + self.widget.winfo_width() + 6
        y = self.widget.winfo_rooty() + (self.widget.winfo_height() - self.cartel.winfo_reqheight()) // 2
        self.cartel.geometry(f"+{x}+{y}")

    def esconder(self, evento=None):
        # Quita el cartel (y cancela el que estaba por aparecer)
        if self.espera:
            self.widget.after_cancel(self.espera)
            self.espera = None
        if self.cartel:
            self.cartel.destroy()
            self.cartel = None


# =====================================================================
# CLASE PANEL LETRA (la ventanita del botón Aa de la columna)
#
#  Se abre al lado del botón: arriba un buscador con la lista de letras y abajo
#  el tamaño, con − y + (o escribiendo el número). Queda abierta mientras eliges,
#  para que puedas probar varias; se cierra con Aa, Esc, Enter o haciendo clic fuera.
#    Armar             -> __init__, alternar, abrir, cerrar, mostrar
#    Letra             -> llenar, coincidencias, al_escribir, mover, confirmar, elegir_con_clic, elegir_fuente
#    Tamaño            -> cambiar_tamano, tamano_escrito, aplicar_tamano
#    Foco              -> volver_al_panel, al_perder_foco
# =====================================================================
class PanelLetra:

    # -----------------------------------------------------------------
    # ARMAR
    # -----------------------------------------------------------------

    def __init__(self, nota, boton):
        # El panel se crea recién al hacer clic en Aa (así no ocupa memoria mientras no se usa)
        self.nota = nota
        self.boton = boton
        self.ventana = None              # La ventanita (None = cerrada)
        self.fuente = FUENTE_POR_DEFECTO  # Lo que muestra el panel (lo actualiza la nota con mostrar)
        self.tamano = TAMANO_POR_DEFECTO

    def alternar(self):
        # Clic en Aa: abre el panel, o lo cierra si ya estaba abierto
        if self.ventana:
            self.cerrar(devolver_foco=True)
        else:
            self.abrir()

    def abrir(self):
        # Arma la ventanita: buscador + lista de letras, y abajo el tamaño
        self.nota.cerrar_colores()
        fondo, gris = "#ffffff", "#777777"
        marcado = oscurecer(self.nota.color)  # Lo elegido se marca con el color de la nota
        self.ventana = tk.Toplevel(self.nota.ventana)
        self.ventana.overrideredirect(True)
        self.ventana.attributes("-topmost", True)  # Encima de las notas
        self.ventana.config(bg="#c8c8c8", padx=1, pady=1)  # El 1 de margen hace de borde
        cuerpo = tk.Frame(self.ventana, bg=fondo, padx=8, pady=6)
        cuerpo.pack(fill="both", expand=True)

        tk.Label(cuerpo, text="LETRA", bg=fondo, fg=gris, font=("Segoe UI", 7, "bold")).pack(anchor="w")
        self.busqueda = tk.Entry(cuerpo, bd=0, highlightthickness=1, highlightbackground="#d6d6d6",
                                 highlightcolor=oscurecer(marcado, 0.8), font=("Segoe UI", 9),
                                 bg=fondo, insertbackground="#333")
        self.busqueda.pack(fill="x", ipady=3, pady=(2, 4))
        self.lista = tk.Listbox(cuerpo, bd=0, highlightthickness=0, activestyle="none",
                                font=("Segoe UI", 9), exportselection=False, bg=fondo,
                                selectbackground=marcado, selectforeground="#222", height=8, width=28)
        self.lista.pack(fill="both", expand=True)

        tk.Frame(cuerpo, bg="#e6e6e6", height=1).pack(fill="x", pady=(6, 5))
        fila = tk.Frame(cuerpo, bg=fondo)
        fila.pack(fill="x")
        tk.Label(fila, text="TAMAÑO", bg=fondo, fg=gris, font=("Segoe UI", 7, "bold")).pack(side="left")
        mas = tk.Label(fila, text="+", bg=fondo, fg="#333", font=("Segoe UI", 11), width=2, cursor="hand2")
        mas.pack(side="right")
        self.caja_tamano = tk.Entry(fila, width=3, justify="center", bd=0, highlightthickness=1,
                                    highlightbackground="#d6d6d6", font=("Segoe UI", 9), bg=fondo)
        self.caja_tamano.pack(side="right", padx=2, ipady=2)
        menos = tk.Label(fila, text="−", bg=fondo, fg="#333", font=("Segoe UI", 11), width=2, cursor="hand2")
        menos.pack(side="right")
        for boton, paso in ((menos, -1), (mas, 1)):
            boton.bind("<Button-1>", lambda e, p=paso: self.cambiar_tamano(p))
            boton.bind("<Enter>", lambda e, b=boton: b.config(bg=marcado))
            boton.bind("<Leave>", lambda e, b=boton: b.config(bg=fondo))

        self.busqueda.bind("<KeyRelease>", self.al_escribir)
        self.busqueda.bind("<Down>", lambda e: self.mover(1))
        self.busqueda.bind("<Up>", lambda e: self.mover(-1))
        self.busqueda.bind("<Return>", lambda e: self.confirmar())
        self.lista.bind("<ButtonRelease-1>", self.elegir_con_clic)
        self.caja_tamano.bind("<Return>", self.tamano_escrito)
        self.ventana.bind("<Escape>", lambda e: self.cerrar(devolver_foco=True))
        self.ventana.bind("<FocusOut>", lambda e: self.ventana.after(100, self.al_perder_foco))

        self.llenar(self.coincidencias(""))
        self.mostrar(self.fuente, self.tamano)

        # Se abre a la derecha del botón Aa (si no cabe abajo en la pantalla, sube un poco)
        self.ventana.update_idletasks()
        alto = self.ventana.winfo_reqheight()
        x = self.boton.winfo_rootx() + self.boton.winfo_width() + 4
        y = self.boton.winfo_rooty()
        y = max(0, min(y, self.ventana.winfo_screenheight() - alto - 48))  # 48: la barra de tareas
        self.ventana.geometry(f"+{x}+{y}")
        redondear_esquinas(self.ventana)
        self.busqueda.focus_force()

    def cerrar(self, devolver_foco=False):
        # Cierra el panel; con devolver_foco, el cursor vuelve a donde estabas escribiendo
        if not self.ventana:
            return
        self.ventana.destroy()
        self.ventana = None
        if devolver_foco:
            if self.nota.donde_escribe == "titulo":
                self.nota.titulo.focus_force()
            elif self.nota.donde_escribe == "texto":
                self.nota.texto.focus_force()

    def mostrar(self, fuente, tamano):
        # Anota la letra y el tamaño con que se escribe; si el panel está abierto, los marca
        self.fuente, self.tamano = fuente, int(tamano)
        if not self.ventana:
            return
        self.caja_tamano.delete(0, "end")
        self.caja_tamano.insert(0, str(self.tamano))
        opciones = self.lista.get(0, "end")
        if fuente in opciones:
            numero = opciones.index(fuente)
            self.lista.selection_clear(0, "end")
            self.lista.selection_set(numero)
            self.lista.see(numero)

    # -----------------------------------------------------------------
    # LETRA
    # -----------------------------------------------------------------

    def llenar(self, opciones):
        # Pone las letras en la lista y marca la primera
        self.lista.delete(0, "end")
        self.lista.insert("end", *opciones)  # Todas de una vez (más rápido que de a una)
        if opciones:
            self.lista.selection_set(0)
            self.lista.see(0)

    def coincidencias(self, texto):
        # Devuelve las letras que contienen lo escrito (primero las que empiezan así)
        texto = texto.strip().lower()
        fuentes = self.nota.app.fuentes
        if not texto:
            return fuentes
        empiezan = [f for f in fuentes if f.lower().startswith(texto)]
        contienen = [f for f in fuentes if texto in f.lower() and f not in empiezan]
        return empiezan + contienen

    def al_escribir(self, evento):
        # Mientras escribes en el buscador, la lista muestra solo lo que coincide
        if evento.keysym in ("Up", "Down", "Return", "Escape"):
            return
        escrito = self.busqueda.get()
        self.llenar(self.coincidencias(escrito))
        if not escrito.strip():
            self.mostrar(self.fuente, self.tamano)  # Buscador vacío: vuelve a marcar la letra actual

    def mover(self, paso):
        # Flechas ↑ y ↓: recorren la lista
        actual = self.lista.curselection()
        numero = (actual[0] + paso) if actual else 0
        numero = max(0, min(numero, self.lista.size() - 1))
        self.lista.selection_clear(0, "end")
        self.lista.selection_set(numero)
        self.lista.see(numero)
        return "break"  # Evita que el cursor del buscador se mueva

    def confirmar(self):
        # Enter en el buscador: usa la letra marcada y cierra el panel
        if self.lista.curselection():
            self.elegir_fuente(self.lista.get(self.lista.curselection()[0]))
        self.cerrar(devolver_foco=True)

    def elegir_con_clic(self, evento):
        # Clic en una letra: se usa al tiro (el panel sigue abierto para probar otras)
        numero = self.lista.nearest(evento.y)
        if numero >= 0:
            self.elegir_fuente(self.lista.get(numero))

    def elegir_fuente(self, fuente):
        # Le pasa la letra elegida a la nota
        self.fuente = fuente
        self.nota.elegir_fuente(fuente)
        self.volver_al_panel()

    # -----------------------------------------------------------------
    # TAMAÑO
    # -----------------------------------------------------------------

    def cambiar_tamano(self, paso):
        # − y +: pasa al tamaño anterior o siguiente de la lista TAMANOS (entre 6 y 72)
        if paso > 0:
            nuevo = next((n for n in TAMANOS if n > self.tamano), min(72, self.tamano + 4))
        else:
            nuevo = next((n for n in reversed(TAMANOS) if n < self.tamano), max(6, self.tamano - 1))
        self.aplicar_tamano(nuevo)

    def tamano_escrito(self, evento=None):
        # Enter en la cajita del tamaño: usa el número escrito (si está entre 6 y 72)
        escrito = self.caja_tamano.get().strip()
        if escrito.isdigit() and 6 <= int(escrito) <= 72:
            self.aplicar_tamano(int(escrito), enfocar=self.caja_tamano)  # El cursor se queda en la cajita
        else:
            self.mostrar(self.fuente, self.tamano)  # Número no válido: vuelve el que estaba
        return "break"

    def aplicar_tamano(self, tamano, enfocar=None):
        # Le pasa el tamaño a la nota
        self.tamano = tamano
        self.nota.elegir_tamano(tamano)
        self.volver_al_panel(enfocar)

    # -----------------------------------------------------------------
    # FOCO
    # -----------------------------------------------------------------

    def volver_al_panel(self, enfocar=None):
        # La nota se lleva el foco al cambiar la letra: se le devuelve al panel para seguir eligiendo
        # (al buscador, o a "enfocar" si se indica)
        if self.ventana:
            self.mostrar(self.fuente, self.tamano)
            (enfocar or self.busqueda).focus_force()

    def al_perder_foco(self):
        # Si hiciste clic fuera del panel (en la nota u otra ventana), se cierra
        if not self.ventana:
            return
        try:
            enfocado = self.ventana.focus_get()
        except (KeyError, tk.TclError):
            enfocado = None
        if enfocado is None or not str(enfocado).startswith(str(self.ventana)):
            self.cerrar()


# =====================================================================
# CLASE IMAGEN NOTA (una imagen pegada en una nota, como un sticker)
#
#  La imagen flota encima del texto: se mueve arrastrándola y se agranda o achica
#  con la esquina ◢. Va "pegada" a una línea del texto (con una marca de Tkinter),
#  así que se desplaza junto con el texto si la nota baja o si escribes más arriba.
#    Armar             -> __init__, colores, dibujar, colocar, datos
#    Seleccionar       -> seleccionar, deseleccionar
#    Mover             -> empezar_mover, mover, soltar, rueda
#    Cambiar tamaño    -> empezar_tamano, cambiar_tamano, soltar_tamano
#    Borrar            -> borrar
# =====================================================================
class ImagenNota:
    contador = 0  # Para que cada imagen tenga una marca con nombre distinto

    # -----------------------------------------------------------------
    # ARMAR
    # -----------------------------------------------------------------

    def __init__(self, nota, imagen, ancho, ancla, x, dy, datos=None):
        # imagen = la imagen original; ancla = posición del texto a la que va pegada
        self.nota = nota
        self.texto = nota.texto
        self.original = imagen
        self.datos = datos or imagen_a_texto(imagen)
        self.ancho = ancho
        self.x, self.dy = x, dy
        self.arrastre = None
        self.seleccionada = False

        ImagenNota.contador += 1
        self.marca = f"imagen{ImagenNota.contador}"
        self.texto.mark_set(self.marca, ancla)
        self.texto.mark_gravity(self.marca, "left")

        self.marco = tk.Frame(self.texto, bd=0, highlightthickness=2, cursor="fleur")
        self.foto = None
        self.etiqueta = tk.Label(self.marco, bd=0, cursor="fleur")
        self.etiqueta.pack()
        self.esquina = tk.Label(self.marco, text="◢", font=("Segoe UI", 10), bg="white", fg="#555",
                                padx=1, pady=0, cursor="size_nw_se")
        self.cerrar = tk.Label(self.marco, text="✕", font=("Segoe UI", 8, "bold"), bg=COLOR_CERRAR,
                               fg="white", padx=4, cursor="hand2")

        for parte in (self.marco, self.etiqueta):
            parte.bind("<ButtonPress-1>", self.empezar_mover)
            parte.bind("<B1-Motion>", self.mover)
            parte.bind("<ButtonRelease-1>", self.soltar)
            parte.bind("<MouseWheel>", self.rueda)
        self.esquina.bind("<ButtonPress-1>", self.empezar_tamano)
        self.esquina.bind("<B1-Motion>", self.cambiar_tamano)
        self.esquina.bind("<ButtonRelease-1>", self.soltar_tamano)
        self.cerrar.bind("<Button-1>", lambda e: self.borrar())
        self.marco.bind("<Delete>", lambda e: self.borrar())
        self.marco.bind("<BackSpace>", lambda e: self.borrar())

        self.colores()
        self.dibujar()

    def colores(self):
        # Borde azul si está seleccionada; si no, del color del papel (no se nota)
        borde = "#4a86e8" if self.seleccionada else self.nota.color
        self.marco.config(bg=self.nota.color, highlightbackground=borde, highlightcolor=borde)

    def dibujar(self, rapido=False):
        # Muestra la imagen con el ancho elegido (el alto se calcula para que no se deforme)
        # rapido=True mientras la agrandas con el mouse (menos calidad, pero no se traba)
        alto = max(1, round(self.ancho * self.original.height / self.original.width))
        filtro = Image.BILINEAR if rapido else Image.LANCZOS
        self.foto = ImageTk.PhotoImage(self.original.resize((self.ancho, alto), filtro), master=self.texto)
        self.etiqueta.config(image=self.foto)  # Hay que guardar la foto en self: si no, Python la borra

    def colocar(self):
        # La pone en su lugar: x fijo, y según dónde está ahora su línea del texto
        y = self.nota.y_de_marca(self.marca)
        if y is None:
            self.marco.place_forget()
            return
        self.marco.place(x=self.x, y=y + self.dy, bordermode="outside")

    def datos_para_guardar(self):
        # Lo necesario para volver a armarla: la imagen, a qué parte del texto va pegada, dónde y de qué tamaño
        return {"png": self.datos, "ancla": self.nota.posicion(self.marca),
                "x": self.x, "y": self.dy, "ancho": self.ancho}

    # -----------------------------------------------------------------
    # SELECCIONAR
    # -----------------------------------------------------------------

    def seleccionar(self):
        # Clic en la imagen: le pone borde azul y muestra la ◢ y la ✕ (las demás imágenes se deseleccionan)
        for otra in self.nota.imagenes:
            if otra is not self:
                otra.deseleccionar()
        self.seleccionada = True
        self.colores()
        self.esquina.place(relx=1, rely=1, anchor="se")
        self.cerrar.place(relx=1, y=0, anchor="ne")
        self.marco.lift()
        self.marco.focus_set()   # Para que Supr la borre

    def deseleccionar(self):
        # Quita el borde azul y esconde la ◢ y la ✕
        if not self.seleccionada:
            return
        self.seleccionada = False
        self.colores()
        self.esquina.place_forget()
        self.cerrar.place_forget()

    # -----------------------------------------------------------------
    # MOVER
    # -----------------------------------------------------------------

    def empezar_mover(self, evento):
        # Al apretar la imagen: la selecciona y recuerda dónde la agarraste
        self.seleccionar()
        self.arrastre = (evento.x_root, evento.y_root, self.marco.winfo_x(), self.marco.winfo_y())

    def mover(self, evento):
        # Mientras arrastras: la imagen sigue al mouse (sin salirse por la izquierda ni por la derecha)
        if not self.arrastre:
            return
        x0, y0, x_inicio, y_inicio = self.arrastre
        limite = max(0, self.texto.winfo_width() - 30)
        self.x = max(0, min(x_inicio + evento.x_root - x0, limite))
        self.marco.place(x=self.x, y=y_inicio + evento.y_root - y0, bordermode="outside")

    def soltar(self, evento):
        # Al soltar: la "pega" a la línea del texto que quedó a su altura (así se mueve con esa línea)
        if not self.arrastre:
            return
        self.arrastre = None
        y = self.marco.winfo_y()
        indice = self.texto.index(f"@{self.x},{max(0, y)}")
        linea = self.texto.dlineinfo(indice)
        if linea:
            self.texto.mark_set(self.marca, indice)
            self.dy = y - linea[1]

    def rueda(self, evento):
        # La rueda del mouse encima de la imagen también baja o sube el texto
        self.texto.yview_scroll(int(-evento.delta / 120), "units")

    # -----------------------------------------------------------------
    # -----------------------------------------------------------------

    def empezar_tamano(self, evento):
        # Al apretar la esquina: recuerda dónde estaba el mouse y el ancho que tenía
        self.tamano_inicio = (evento.x_root, self.ancho)

    def cambiar_tamano(self, evento):
        # Mientras arrastras: el ancho cambia lo mismo que se movió el mouse (mínimo 40 píxeles)
        x0, ancho_inicio = self.tamano_inicio
        nuevo = max(40, min(ancho_inicio + evento.x_root - x0, 3000))
        if abs(nuevo - self.ancho) >= 2:  # Solo redibuja si cambió algo (así no se traba)
            self.ancho = nuevo
            self.dibujar(rapido=True)

    def soltar_tamano(self, evento):
        # Al soltar: la vuelve a dibujar con buena calidad
        self.dibujar()

    # -----------------------------------------------------------------
    # BORRAR
    # -----------------------------------------------------------------

    def borrar(self):
        # La ✕ o Supr: quita la imagen de la nota
        self.marco.destroy()
        self.texto.mark_unset(self.marca)
        if self in self.nota.imagenes:
            self.nota.imagenes.remove(self)
        self.nota.texto.focus_force()
        return "break"


# =====================================================================
# CLASE NOTA (una sola nota adhesiva)
#
#  Cada vez que se crea una Nota(...) aparece una nota nueva en pantalla.
#  Está dividida en bloques:
#    Armar la nota     -> __init__, crear_boton, icono, abrir_menu_archivo, texto_maximizar
#    Pestañas          -> nueva_pestana, cambiar_pestana, cargar_pestana, guardar_estado_pestana,
#                         cerrar_pestana, dibujar_pestanas, nombre_pestana, fuente_pestana_de,
#                         dibujar_pestanas_con_largo, al_salir_pestana, empezar_arrastre, arrastrar_pestana,
#                         soltar_de_la_fila, destinos, iniciar_animacion, animar_pestanas,
#                         soltar_pestana, terminar_arrastre,
#                         mostrar_pestanas, mostrar_etiqueta
#    Colores           -> aplicar_color, abrir_colores, elegir_color, cerrar_colores
#    Letra (botón Aa)  -> aplicar_fuente, elegir_fuente, elegir_tamano, cambiar_letra, letra_en,
#                         mostrar_letra_actual, poner_letra, partes, posicion,
#                         fijar_letra_del_texto, antes_de_escribir, dar_letra_a_lo_escrito,
#                         leer_estilos, letra_en_nombre, aplicar_estilos, al_enfocar,
#                         al_soltar_clic, seleccionar_todo
#    Título y texto    -> poner_aviso, quitar_aviso, leer_titulo, leer_texto, esta_vacia, todas_vacias,
#                         tiene_contenido_sin_fijar
#    Minimizar         -> alternar_minimizar, minimizar, restaurar, mostrar_contenido, esconder_contenido,
#                         animar_alto, detener_animacion_alto
#    Maximizar         -> alternar_maximizar, maximizar, volver_tamano, dejar_de_maximizar
#    Ocultar           -> ocultar, terminar_ocultar, mostrar, tamano_visible
#    Fijar pestañas    -> alternar_fijar, tiene_fijadas, estado, guardar_cerrada
#    Mover             -> empezar_mover, mover
#    Cambiar tamaño    -> empezar_redimensionar, redimensionar, redibujar_pestanas
#    Borrar            -> borrar, cerrar_nota
#    Imágenes          -> abrir_menu_edicion, eliminar_seleccion, seleccionar_todo_menu, copiar, pegar_texto, pegar_imagen, insertar_desde_archivo, insertar_imagen, cargar_imagenes,
#                         leer_imagenes, deseleccionar_imagenes, programar_recolocar,
#                         recolocar_imagenes, y_de_marca
#    Links             -> al_escribir, marcar_links, resaltar_link, quitar_resaltado, abrir_link
#    Guardar y cargar  -> guardar_en_archivo, abrir_rapido, guardar_rapido, avisar, limpiar_aviso_barra, cargar_contenido
# =====================================================================
class Nota:

    # -----------------------------------------------------------------
    # ARMAR LA NOTA
    # -----------------------------------------------------------------

    def __init__(self, app, datos):
        # Crea la nota completa
        self.app = app

        # --- Pestañas ---
        if datos.get("pestanas"):
            self.pestanas = [pestana_nueva(p) for p in datos["pestanas"]]
            self.actual = min(datos.get("actual", 0), len(self.pestanas) - 1)
        else:
            self.pestanas = [pestana_nueva(datos)]
            self.actual = 0
        inicial = self.pestanas[self.actual]

        # --- Datos de la nota ---
        self.color = inicial["color"]
        self.ruta = inicial["ruta"]
        self.fuente = inicial.get("fuente", FUENTE_POR_DEFECTO)
        self.tamano = inicial.get("tamano", TAMANO_POR_DEFECTO)
        self.menu_colores = None
        self.minimizada = False
        self.oculta = False
        self.maximizada = False
        self.antes_maximizar = None    # Posición y tamaño de antes de maximizar (para volver)

        # Posición y tamaño: los guardamos nosotros mismos para tenerlos
        # siempre a mano (aunque la nota esté minimizada)
        self.ancho = datos.get("ancho", 360)
        self.alto = datos.get("alto", 240)
        self.x = datos.get("x", 100)
        self.y = datos.get("y", 100)

        # --- La ventana ---
        self.ventana = tk.Toplevel(app.raiz)
        self.ventana.overrideredirect(True)
        self.ventana.attributes("-topmost", True)
        self.ventana.geometry(f"{self.ancho}x{self.alto}+{self.x}+{self.y}")

        # --- La columna de la izquierda: las herramientas arriba y, debajo, el espacio para mover la nota ---
        # (va primero, para que ocupe todo el alto; la barra de arriba y el texto quedan a su derecha)
        self.columna = tk.Frame(self.ventana)
        self.columna.pack(side="left", fill="y")
        self.btn_menu = self.crear_boton("menu", self.abrir_menu_archivo, padre=self.columna)
        self.btn_menu.pack(side="top", fill="x")
        # El botón de colores es una paleta: 4 puntitos de colores fuertes (se ven sobre cualquier nota)
        self.btn_color = tk.Canvas(self.columna, width=30, height=30, bd=0, highlightthickness=0, cursor="hand2")
        for color, (x, y) in zip(("#e5534b", "#f4b400", "#3fa34d", "#4a86e8"), ((6, 6), (15, 6), (6, 15), (15, 15))):
            self.btn_color.create_oval(x, y, x + 8, y + 8, fill=color, outline=oscurecer(color, 0.7))
        self.btn_color.bind("<Button-1>", lambda e: self.abrir_colores())
        self.btn_color.bind("<Enter>", lambda e: self.btn_color.config(bg=self.color))
        self.btn_color.bind("<Leave>", lambda e: self.btn_color.config(bg=oscurecer(self.color)))
        self.btn_color.pack(side="top", pady=1)
        self.btn_fijar = self.crear_boton("fijar", self.alternar_fijar, padre=self.columna)
        self.btn_fijar.pack(side="top", fill="x")
        # Aa: abre el panel con la letra y el tamaño (antes estaban en la barra de abajo)
        self.btn_letra = self.crear_boton("letra", lambda: self.panel_letra.alternar(), padre=self.columna)
        self.btn_letra.pack(side="top", fill="x")
        self.panel_letra = PanelLetra(self, self.btn_letra)
        # El resto de la columna está vacío: de ahí se agarra la nota para moverla
        self.zona_mover = tk.Frame(self.columna, cursor="fleur")
        self.zona_mover.pack(side="top", fill="both", expand=True)
        # Cartelitos que explican cada botón al dejar el mouse quieto encima
        Ayuda(self.btn_menu, "Menú: abrir, guardar, imagen…")
        Ayuda(self.btn_color, "Color de la pestaña")
        self.ayuda_fijar = Ayuda(self.btn_fijar, "Fijar pestaña")
        Ayuda(self.btn_letra, "Letra y tamaño")

        # --- La barra de arriba (del color del papel): pestañas, +, — y ✕ ---
        # Su espacio libre también sirve para mover la nota
        self.barra = tk.Frame(self.ventana, height=28)
        self.barra.pack(fill="x")
        self.btn_borrar = self.crear_boton("cerrar", self.borrar, en_papel=True)
        # La ✕ se pone roja al pasar el mouse, como en Windows
        self.btn_borrar.bind("<Enter>", lambda e: self.btn_borrar.config(bg=COLOR_CERRAR, fg="white"))
        self.btn_borrar.bind("<Leave>", lambda e: self.btn_borrar.config(bg=self.color, fg=COLOR_TEXTO_BARRA))
        self.btn_borrar.pack(side="right")
        # El — manda la nota a la manija de arriba (para maximizar: doble clic en la barra, o ☰)
        self.btn_minimizar = self.crear_boton("minimizar", self.alternar_minimizar, en_papel=True)
        self.btn_minimizar.pack(side="right")

        # --- Centro de la barra ---
        self.zona = tk.Frame(self.barra)
        self.zona.pack(side="left", fill="both", expand=True)
        self.btn_pestana = self.crear_boton("agregar", lambda: self.nueva_pestana(), padre=self.zona, en_papel=True)
        self.marco_pestanas = tk.Frame(self.zona)
        self.etiqueta = tk.Label(self.zona, text="", anchor="w",
                                 font=("Segoe UI", 10, "bold"))
        # Letras de las pestañas (normal y negrita); se guardan para poder medir los nombres
        self.fuente_pestana = tkfont.Font(family="Segoe UI", size=9)
        self.fuente_abierta = tkfont.Font(family="Segoe UI", size=9, weight="bold")
        self.aviso_pendiente = None
        self.links_pendiente = None
        self.redibujo_pendiente = None
        self.arrastre = None  # La pestaña que estás arrastrando (None = ninguna)
        self.cerradas = None  # Las pestañas fijadas que cerraste con su × (para que vuelvan al abrir la app)
        self.animacion = None  # El próximo paso de la animación de las pestañas
        self.animacion_alto = None  # El próximo paso de la animación de minimizar/abrir
        self.geom_actual = None

        # --- El título ---
        self.titulo = tk.Entry(self.ventana, bd=0, font=("Segoe UI", 12, "bold"),
                               highlightthickness=0)
        self.hay_aviso = False

        self.titulo.bind("<FocusIn>", self.quitar_aviso)
        self.titulo.bind("<FocusIn>", lambda e: self.al_enfocar("titulo"), add="+")
        self.titulo.bind("<FocusOut>", self.poner_aviso)
        self.titulo.bind("<Button-1>", lambda e: self.titulo.focus_force())
        self.titulo.bind("<Return>", lambda e: self.texto.focus_set())
        self.titulo.bind("<KeyRelease>", lambda e: self.dibujar_pestanas())

        self.linea = tk.Frame(self.ventana, height=1)

        # --- La zona donde se escribe ---
        self.texto = tk.Text(self.ventana, wrap="word", bd=0, font=("Segoe UI", 11),
                             padx=12, pady=8, undo=True, highlightthickness=0,
                             exportselection=False)
        self.texto.bind("<KeyRelease>", self.al_escribir)
        self.imagenes = []
        self.recolocar_pendiente = None
        self.texto.config(yscrollcommand=lambda *a: self.programar_recolocar())
        self.texto.bind("<Configure>", lambda e: self.programar_recolocar(), add="+")
        self.texto.bind("<KeyRelease>", lambda e: self.programar_recolocar(), add="+")
        # Letra por partes (como en Word)
        self.donde_escribe = None      # "titulo" o "texto": dónde está el cursor
        self.letra_escribir = None
        self.escrito_pendiente = None
        self.texto.mark_set("inicio_escrito", "1.0")
        self.texto.mark_gravity("inicio_escrito", "left")  # Si escribes justo ahí, la marca no se corre
        self.texto.bind("<KeyPress>", self.antes_de_escribir, add="+")
        self.texto.bind("<<Paste>>", self.antes_de_escribir, add="+")
        # Ctrl + V con un pantallazo copiado: lo pega como imagen (si no, pega el texto como siempre)
        self.texto.bind("<<Paste>>", self.pegar_imagen, add="+")
        for parte in (self.titulo, self.texto):
            parte.bind("<<Copy>>", lambda e: self.copiar(e.widget))
            parte.bind("<<Cut>>", lambda e: self.copiar(e.widget, cortar=True))
        self.titulo.bind("<<Paste>>", lambda e: self.pegar_texto(self.titulo))
        self.texto.bind("<KeyRelease>", lambda e: self.mostrar_letra_actual(), add="+")
        self.texto.bind("<ButtonRelease-1>", self.al_soltar_clic, add="+")
        self.texto.bind("<FocusIn>", lambda e: self.al_enfocar("texto"), add="+")
        self.texto.bind("<Control-a>", self.seleccionar_todo)
        self.texto.bind("<Control-A>", self.seleccionar_todo)
        # Ctrl + S: guardado rápido (funciona escribiendo en el título o en el texto de esta nota)
        # Va en la ventana para que lo reciban todas sus partes; "S" mayúscula por si está el Bloq Mayús
        self.ventana.bind("<Control-s>", self.guardar_rapido)
        self.ventana.bind("<Control-S>", self.guardar_rapido)
        # Ctrl + F: abre el buscador de archivos para abrir una nota guardada (lo mismo que ☰ → Abrir)
        # En el título y el texto va directo en ellos: Tkinter ya usa Ctrl + F ahí para mover el cursor,
        # y así el "break" de abrir_rapido evita que además lo mueva
        for parte in (self.ventana, self.titulo, self.texto):
            parte.bind("<Control-f>", self.abrir_rapido)
            parte.bind("<Control-F>", self.abrir_rapido)

        # --- Links: se ven azules (subrayados al pasar el mouse) y se abren con un clic ---
        self.texto.tag_config("link", foreground=COLOR_LINK)
        self.texto.tag_config("link_encima", underline=True)  # Solo el link que tiene el mouse encima
        self.texto.tag_bind("link", "<Enter>", self.resaltar_link)
        self.texto.tag_bind("link", "<Leave>", self.quitar_resaltado)
        self.texto.tag_bind("link", "<Button-1>", self.abrir_link)
        self.texto.bind("<Button-1>", lambda e: self.texto.focus_force())
        self.texto.bind("<Button-1>", lambda e: self.deseleccionar_imagenes(), add="+")

        # --- La esquina ◢ para cambiar el tamaño ---
        self.esquina = tk.Label(self.ventana, text="◢", cursor="size_nw_se")

        self.mostrar_contenido()

        # --- Conectar el mouse con las acciones ---
        # Se agarra de la columna (su parte vacía) o del espacio libre de la barra de arriba
        # Doble clic en esas mismas partes: maximiza la nota (o la deja como estaba)
        for parte in (self.columna, self.zona_mover, self.barra, self.zona, self.marco_pestanas, self.etiqueta):
            parte.bind("<ButtonPress-1>", self.empezar_mover)
            parte.bind("<B1-Motion>", self.mover)
            parte.bind("<Double-Button-1>", lambda e: self.alternar_maximizar())

        self.esquina.bind("<ButtonPress-1>", self.empezar_redimensionar)
        self.esquina.bind("<B1-Motion>", self.redimensionar)

        # --- Menú del botón ☰ (Abrir y Guardar) ---
        # Abrir se lo pide a la App, porque abrir puede crear una nota nueva
        # (le pasa esta nota para que, si está vacía, la use en vez de crear otra)
        self.menu_archivo = tk.Menu(self.ventana, tearoff=0, postcommand=self.texto_maximizar)
        self.menu_archivo.add_command(label="Abrir", command=lambda: app.abrir_nota_guardada(self), accelerator="Ctrl+F")
        self.menu_archivo.add_command(label="Guardar", command=self.guardar_en_archivo, accelerator="Ctrl+S")
        self.menu_archivo.add_separator()
        self.menu_archivo.add_command(label="Insertar imagen…", command=self.insertar_desde_archivo)
        self.menu_archivo.add_separator()
        # El texto cambia según cómo está la nota (lo pone texto_maximizar justo antes de abrir el menú)
        self.menu_archivo.add_command(label="Maximizar", command=self.alternar_maximizar,
                                      accelerator="Doble clic en la barra")
        self.indice_maximizar = self.menu_archivo.index("end")  # Su lugar en el menú (para cambiarle el texto)
        self.menu_archivo.add_command(label="Configuración", command=lambda: app.abrir_configuracion(self.ventana))

        # --- Menú de clic derecho en la barra ---
        menu = tk.Menu(self.ventana, tearoff=0)
        menu.add_command(label="Nueva nota", command=app.nueva_nota)
        menu.add_command(label="Salir", command=lambda: app.confirmar_salir(self.ventana))
        for parte in (self.columna, self.zona_mover, self.barra, self.zona, self.marco_pestanas, self.etiqueta):
            parte.bind("<Button-3>", lambda e: menu.tk_popup(e.x_root, e.y_root))

        # --- Menú de clic derecho en el título y el texto (Cortar, Copiar, Pegar...) ---
        self.menu_edicion = tk.Menu(self.ventana, tearoff=0)
        self.parte_menu = self.texto
        # Cada opción hace lo mismo que su atajo: así pegar una imagen o cortar un link funciona igual
        self.menu_edicion.add_command(label="Deshacer", accelerator="Ctrl+Z",
                                      command=lambda: self.parte_menu.event_generate("<<Undo>>"))
        self.menu_edicion.add_command(label="Rehacer", accelerator="Ctrl+Y",
                                      command=lambda: self.parte_menu.event_generate("<<Redo>>"))
        self.menu_edicion.add_separator()
        self.menu_edicion.add_command(label="Cortar", accelerator="Ctrl+X",
                                      command=lambda: self.parte_menu.event_generate("<<Cut>>"))
        self.menu_edicion.add_command(label="Copiar", accelerator="Ctrl+C",
                                      command=lambda: self.parte_menu.event_generate("<<Copy>>"))
        self.menu_edicion.add_command(label="Pegar", accelerator="Ctrl+V",
                                      command=lambda: self.parte_menu.event_generate("<<Paste>>"))
        self.menu_edicion.add_command(label="Eliminar", accelerator="Supr", command=self.eliminar_seleccion)
        self.menu_edicion.add_separator()
        self.menu_edicion.add_command(label="Seleccionar todo", accelerator="Ctrl+A",
                                      command=self.seleccionar_todo_menu)
        for parte in (self.titulo, self.texto):
            parte.bind("<Button-3>", self.abrir_menu_edicion)

        self.ventana.after_idle(redondear_esquinas, self.ventana)  # Esquinas redondeadas (Windows 11)

        # --- Toques finales ---
        self.mostrar_pestanas()
        self.cargar_pestana(self.actual)
        if datos.get("maximizada"):
            self.maximizar()
        # (Las notas que quedaron "enrolladas" en versiones antiguas ahora aparecen abiertas)

    def crear_boton(self, nombre, accion, padre=None, en_papel=False):
        # Crea un botón plano con el ícono "nombre" (ver ICONOS)
        # "padre" = dónde va el botón (si no se indica, va en la barra de arriba)
        # en_papel = True para los botones de la barra de arriba (que es del color del papel)
        if self.app.fuente_iconos:
            medidas = {"width": 0, "padx": 9, "pady": 4}   # Los íconos de Windows ya tienen todos el mismo ancho
        else:
            medidas = {"width": 2, "padx": 6}              # Con los símbolos de respaldo: ancho fijo
        boton = tk.Button(padre or self.barra, command=accion, bd=0, highlightthickness=0,
                          relief="flat", cursor="hand2", fg=COLOR_TEXTO_BARRA, **medidas,
                          **self.icono(nombre))
        # Al pasar el mouse cambia de tono: en la columna se aclara al color del papel,
        # y en la barra de arriba (que ya es del color del papel) se oscurece un poco
        if en_papel:
            boton.bind("<Enter>", lambda e: boton.config(bg=oscurecer(self.color)))
            boton.bind("<Leave>", lambda e: boton.config(bg=self.color))
        else:
            boton.bind("<Enter>", lambda e: boton.config(bg=self.color))
            boton.bind("<Leave>", lambda e: boton.config(bg=oscurecer(self.color)))
        return boton

    def icono(self, nombre, tamano=9):
        # Devuelve el texto y la letra para mostrar un ícono (el de Windows, o el símbolo de respaldo)
        glifo, respaldo = ICONOS[nombre]
        if self.app.fuente_iconos:
            return {"text": glifo, "font": (self.app.fuente_iconos, tamano)}
        return {"text": respaldo, "font": ("Segoe UI", tamano + 1)}

    def abrir_menu_archivo(self):
        # El botón ☰: muestra el menú (Abrir, Guardar...) a la derecha del botón
        self.cerrar_colores()
        x = self.btn_menu.winfo_rootx() + self.btn_menu.winfo_width()
        y = self.btn_menu.winfo_rooty()
        self.menu_archivo.tk_popup(x, y)

    def texto_maximizar(self):
        # Antes de abrir el menú ☰: la opción dice "Maximizar" o "Volver al tamaño normal"
        texto = "Volver al tamaño normal" if self.maximizada else "Maximizar"
        self.menu_archivo.entryconfig(self.indice_maximizar, label=texto)

    # -----------------------------------------------------------------
    # PESTAÑAS (como las de un navegador, dentro de la misma nota)
    #  Todas las pestañas usan el mismo título y texto de la nota:
    #  al cambiar de pestaña se guarda lo que había y se carga lo de la otra
    # -----------------------------------------------------------------

    def nueva_pestana(self, datos=None):
        # El botón +: agrega una pestaña y la deja abierta
        # "datos" = lo que trae la pestaña (al abrir un archivo); si no trae nada, queda vacía
        datos = datos or {}
        self.guardar_estado_pestana()
        self.pestanas.append(pestana_nueva(datos))
        self.cargar_pestana(len(self.pestanas) - 1)
        if not datos:
            self.titulo.focus_force()

    def cambiar_pestana(self, numero):
        # Clic en una pestaña: guarda la que estaba abierta y muestra la elegida
        if numero == self.actual:
            return
        self.guardar_estado_pestana()
        self.cargar_pestana(numero)

    def cargar_pestana(self, numero):
        # Muestra en la nota el título, texto, color y letra de la pestaña indicada
        self.cerrar_colores()
        self.actual = numero
        pestana = self.pestanas[numero]

        self.titulo.delete(0, "end")
        self.titulo.config(fg="#222")
        self.hay_aviso = False
        self.titulo.insert(0, pestana["titulo"])
        self.poner_aviso()

        # Texto (edit_reset borra el "deshacer" para no mezclar pestañas)
        self.texto.delete("1.0", "end")
        self.texto.insert("1.0", pestana["texto"])
        self.texto.edit_reset()
        self.marcar_links()

        self.color = pestana["color"]
        self.ruta = pestana["ruta"]
        self.fuente = pestana.get("fuente", FUENTE_POR_DEFECTO)  # Las notas viejas no traen letra
        self.tamano = pestana.get("tamano", TAMANO_POR_DEFECTO)
        self.aplicar_fuente()
        self.aplicar_estilos(pestana.get("estilos", []))
        self.letra_escribir = tuple(pestana.get("letra_escribir") or (self.fuente, self.tamano))
        self.cargar_imagenes(pestana.get("imagenes", []))
        self.mostrar_letra_actual()
        self.aplicar_color()

        if self.minimizada:
            self.mostrar_etiqueta(self.leer_titulo() or "Sin título")

    def guardar_estado_pestana(self):
        # Copia lo que se ve en la nota a la pestaña abierta (antes de cambiar de pestaña)
        self.pestanas[self.actual].update({
            "titulo": self.leer_titulo(),
            "texto": self.leer_texto(),
            "color": self.color,
            "ruta": self.ruta,
            "fuente": self.fuente,
            "tamano": self.tamano,
            "estilos": self.leer_estilos(),
            "letra_escribir": self.letra_escribir,
            "imagenes": self.leer_imagenes(),
        })

    def cerrar_pestana(self, numero):
        # La × de una pestaña: la cierra (si tiene título o texto y no está fijada, primero pregunta)
        self.guardar_estado_pestana()
        pestana = self.pestanas[numero]
        nombre = pestana["titulo"].strip() or "Sin título"
        era_fijada = pestana.get("fijada")
        if era_fijada:
            self.guardar_cerrada(pestana)
        elif pestana["titulo"].strip() or pestana["texto"].strip():
            if not messagebox.askyesno("Cerrar pestaña",
                                       f"¿Cerrar la pestaña «{nombre}»?\nLo que no guardaste se perderá.",
                                       parent=self.ventana):
                return

        if len(self.pestanas) == 1:
            self.cerrar_nota()
            return

        self.pestanas.pop(numero)
        if numero < self.actual:
            self.actual -= 1
        elif numero == self.actual:
            self.actual = min(numero, len(self.pestanas) - 1)
        self.cargar_pestana(self.actual)
        self.app.guardar_fijadas()
        if era_fijada:
            self.avisar("Cerrada: sigue fijada 📌")

    def dibujar_pestanas(self):
        # Vuelve a dibujar todas las pestañas en el centro de la barra
        # Si no caben, acorta los nombres hasta que quepan (como en el navegador)
        # Espacio libre = ancho del centro de la barra - lo que ocupa el +
        self.ventana.update_idletasks()  # Para que las medidas estén al día
        ancho_centro = self.zona.winfo_width()
        if ancho_centro <= 1:
            # Si la nota todavía no aparece en pantalla, se calcula con el ancho de la nota
            fijos = self.columna.winfo_reqwidth() + sum(b.winfo_reqwidth() for b in (self.btn_borrar, self.btn_minimizar))
            ancho_centro = self.ancho - fijos
        disponible = ancho_centro - self.btn_pestana.winfo_reqwidth() - 2

        # 1) Dibuja con nombres de hasta 14 letras y mide cuánto ocupa todo
        self.dibujar_pestanas_con_largo(14)
        self.marco_pestanas.update_idletasks()
        ocupado = self.marco_pestanas.winfo_reqwidth()
        if ocupado <= disponible:
            return  # Caben: listo, se dibujó una sola vez

        # 2) No caben: calcula (sin dibujar) con qué largo de nombre caben
        #    Lo que no es texto (márgenes, la ×, separaciones) se mantiene igual con cualquier largo
        nombres = [self.nombre_pestana(n) for n in range(len(self.pestanas))]

        def ancho_textos(largo):
            # Cuánto ocupan solo los nombres, cortados a "largo" letras
            return sum(self.fuente_pestana_de(n).measure(acortar(nombre, largo))
                       for n, nombre in enumerate(nombres))

        extra = ocupado - ancho_textos(14)
        largo = 13
        while largo > 2 and ancho_textos(largo) + extra > disponible:
            largo -= 1
        self.dibujar_pestanas_con_largo(largo)  # Segundo y último dibujo, ya con el largo justo

    def nombre_pestana(self, numero):
        # Devuelve el nombre que muestra una pestaña (su título, o "Sin título")
        titulo = self.leer_titulo() if numero == self.actual else self.pestanas[numero]["titulo"]
        return titulo.strip() or "Sin título"

    def fuente_pestana_de(self, numero):
        # La pestaña abierta va en negrita; las demás, normal
        return self.fuente_abierta if numero == self.actual else self.fuente_pestana

    def dibujar_pestanas_con_largo(self, largo):
        # Dibuja las pestañas cortando cada nombre a "largo" letras como máximo
        # Si se estaba arrastrando una pestaña, se cancela (las pestañas se dibujan de nuevo)
        if self.animacion:
            self.ventana.after_cancel(self.animacion)
            self.animacion = None
        self.arrastre = None
        self.marco_pestanas.pack_propagate(True)
        for hijo in self.marco_pestanas.winfo_children():
            hijo.destroy()
        self.marcos_pestanas = []  # Las pestañas dibujadas, en orden (para arrastrarlas)

        # Las pestañas van sobre el papel: la abierta en negrita y subrayada, las demás en un tono apagado
        fondo = self.color
        tinta = oscurecer(self.color, 0.35)    # Letra y subrayado de la pestaña abierta
        apagada = oscurecer(self.color, 0.5)   # Letra de las demás pestañas
        for numero, pestana in enumerate(self.pestanas):
            abierta = numero == self.actual
            nombre = acortar(self.nombre_pestana(numero), largo)
            letra = self.fuente_pestana_de(numero)

            marco = tk.Frame(self.marco_pestanas, bg=fondo)
            marco.pack(side="left", fill="y", padx=(0, 1))
            self.marcos_pestanas.append(marco)
            # Pestaña fijada: franja roja arriba (las demás llevan una franja del mismo color, invisible,
            # para que todas las pestañas tengan el mismo alto)
            franja = COLOR_FIJADA if pestana.get("fijada") else fondo
            tk.Frame(marco, bg=franja, height=3).pack(side="top", fill="x")
            # Subrayado: solo se ve en la pestaña abierta
            tk.Frame(marco, bg=tinta if abierta else fondo, height=2).pack(side="bottom", fill="x", padx=4)
            fila = tk.Frame(marco, bg=fondo)
            fila.pack(side="top", expand=True)
            nombre_pestana = tk.Label(fila, text=nombre, bg=fondo, fg=tinta if abierta else apagada,
                                      font=letra, padx=4, cursor="hand2")
            nombre_pestana.pack(side="left")
            cerrar = tk.Label(fila, bg=fondo, padx=3, cursor="hand2", **self.icono("cerrar", 7))
            cerrar.config(fg="#555" if abierta else fondo)  # En las demás pestañas la × es invisible
            cerrar.pack(side="left")
            # "n=numero" guarda el número de ESTA pestaña para cuando se haga clic
            nombre_pestana.bind("<ButtonPress-1>", lambda e, n=numero: self.empezar_arrastre(e, n))
            nombre_pestana.bind("<B1-Motion>", self.arrastrar_pestana)
            nombre_pestana.bind("<ButtonRelease-1>", self.soltar_pestana)
            cerrar.bind("<Button-1>", lambda e, n=numero: self.cerrar_pestana(n))
            if not abierta:
                # Al pasar el mouse por la pestaña aparece su ×, y al salir se vuelve a esconder
                for parte in (marco, fila, nombre_pestana, cerrar):
                    parte.bind("<Enter>", lambda e, c=cerrar: c.config(fg="#555"), add="+")
                    parte.bind("<Leave>", lambda e, m=marco, c=cerrar: self.al_salir_pestana(e, m, c), add="+")

    def al_salir_pestana(self, evento, marco, cerrar):
        # El mouse salió de una pestaña que no está abierta: esconde su × (si no pasó a otra parte de ella)
        debajo = self.ventana.winfo_containing(evento.x_root, evento.y_root)
        if debajo is None or not str(debajo).startswith(str(marco)):
            cerrar.config(fg=cerrar.cget("bg"))

    def empezar_arrastre(self, evento, numero):
        # Al apretar una pestaña: recuerda cuál es (si la sueltas sin moverla, solo se abre)
        if self.arrastre:
            return  # Todavía se está acomodando la pestaña anterior
        self.arrastre = {"desde": numero, "inicio": evento.x_root, "movida": False,
                         "orden": list(range(len(self.pestanas)))}

    def arrastrar_pestana(self, evento):
        # Mientras arrastras: la pestaña sigue al mouse y las demás se corren para hacerle espacio
        a = self.arrastre
        if not a or a.get("soltando"):
            return
        if not a["movida"]:
            if abs(evento.x_root - a["inicio"]) < 8:
                return  # Un temblor del mouse al hacer clic no cuenta como arrastre
            a["movida"] = True
            evento.widget.config(cursor="sb_h_double_arrow")
            self.soltar_de_la_fila(a)

        # La pestaña arrastrada va justo donde está el mouse (sin salirse de la barra)
        desde = a["desde"]
        x = evento.x_root - self.marco_pestanas.winfo_rootx() - a["agarre"]
        x = max(0, min(x, a["total"] - a["anchos"][desde]))
        a["x"][desde] = x
        self.marcos_pestanas[desde].place_configure(x=round(x))

        # Su nuevo lugar: el hueco cuyo centro está más cerca del centro de la pestaña arrastrada
        centro = x + a["anchos"][desde] / 2
        otras = [n for n in a["orden"] if n != desde]

        def distancia(lugar):
            inicio = sum(a["anchos"][n] + 1 for n in otras[:lugar])
            return abs(inicio + a["anchos"][desde] / 2 - centro)

        lugar = min(range(len(otras) + 1), key=distancia)
        nuevo = otras[:lugar] + [desde] + otras[lugar:]
        if nuevo != a["orden"]:
            a["orden"] = nuevo
            self.iniciar_animacion()

    def soltar_de_la_fila(self, a):
        # Pasa las pestañas de pack a place, para poder moverlas libremente (de a un píxel)
        self.marco_pestanas.update_idletasks()
        a["anchos"] = [m.winfo_width() for m in self.marcos_pestanas]
        a["x"] = [m.winfo_x() for m in self.marcos_pestanas]
        a["total"] = self.marco_pestanas.winfo_width()
        a["agarre"] = a["inicio"] - self.marcos_pestanas[a["desde"]].winfo_rootx()  # Dónde la agarraste
        alto = self.marco_pestanas.winfo_height()
        self.marco_pestanas.config(width=a["total"], height=alto)
        self.marco_pestanas.pack_propagate(False)
        for numero, marco in enumerate(self.marcos_pestanas):
            marco.pack_forget()
            marco.place(x=a["x"][numero], y=0, height=alto)
        self.marcos_pestanas[a["desde"]].lift()  # La arrastrada se ve por encima de las demás

    def destinos(self, a):
        # Devuelve dónde debe quedar cada pestaña según el orden nuevo (una al lado de la otra)
        destinos, x = {}, 0
        for n in a["orden"]:
            destinos[n] = x
            x += a["anchos"][n] + 1  # +1: la separación entre pestañas
        return destinos

    def iniciar_animacion(self):
        # Arranca la animación (si ya está corriendo, ella misma toma los destinos nuevos)
        if not self.animacion:
            self.animar_pestanas()

    def animar_pestanas(self):
        # Un paso de la animación: cada pestaña avanza un 35 % de lo que le falta (va frenando al llegar)
        self.animacion = None
        a = self.arrastre
        if not a or not self.marco_pestanas.winfo_exists():
            return
        falta = False
        for n, destino in self.destinos(a).items():
            if n == a["desde"] and not a.get("soltando"):
                continue  # La arrastrada no se anima: sigue al mouse
            if abs(destino - a["x"][n]) < 1:
                a["x"][n] = destino
            else:
                a["x"][n] += (destino - a["x"][n]) * 0.35
                falta = True
            self.marcos_pestanas[n].place_configure(x=round(a["x"][n]))
        if falta:
            self.animacion = self.ventana.after(15, self.animar_pestanas)  # Unos 60 pasos por segundo
        elif a.get("soltando"):
            self.terminar_arrastre()

    def soltar_pestana(self, evento):
        # Al soltar: si no la moviste, abre esa pestaña; si la moviste, se desliza a su lugar
        a = self.arrastre
        if not a or a.get("soltando"):
            return
        if not a["movida"]:
            self.arrastre = None
            self.cambiar_pestana(a["desde"])
            return
        a["soltando"] = True
        self.iniciar_animacion()  # Al terminar de deslizarse llama a terminar_arrastre

    def terminar_arrastre(self):
        # Deja las pestañas en el orden nuevo y las vuelve a dibujar normalmente
        a, self.arrastre = self.arrastre, None
        abierta = self.pestanas[self.actual]
        self.pestanas = [self.pestanas[n] for n in a["orden"]]
        self.actual = next(i for i, p in enumerate(self.pestanas) if p is abierta)
        self.dibujar_pestanas()
        self.app.guardar_fijadas()  # Las fijadas vuelven a aparecer en este orden

    def mostrar_pestanas(self):
        # El centro de la barra muestra las pestañas y el +
        self.etiqueta.pack_forget()
        self.btn_pestana.pack(side="right")
        self.marco_pestanas.pack(side="left", fill="both", expand=True)

    def mostrar_etiqueta(self, texto):
        # El centro de la barra muestra un texto en vez de las pestañas
        self.marco_pestanas.pack_forget()
        self.btn_pestana.pack_forget()
        self.etiqueta.config(text=texto)
        self.etiqueta.pack(side="left", fill="x", expand=True)

    # -----------------------------------------------------------------
    # COLORES
    # -----------------------------------------------------------------

    def aplicar_color(self):
        # Pinta cada parte de la nota: el papel (y la barra de arriba) con el color, y la columna un poco más oscura
        barra = oscurecer(self.color)
        suave = oscurecer(self.color, 0.9)  # Para la línea fina bajo el título
        self.ventana.config(bg=self.color)
        self.titulo.config(bg=self.color, insertbackground="#333")
        self.texto.config(bg=self.color, insertbackground="#333",
                          inactiveselectbackground=oscurecer(self.color, 0.8))
        self.linea.config(bg=suave)
        for imagen in self.imagenes:
            imagen.colores()
        self.esquina.config(bg=self.color, fg=oscurecer(self.color, 0.7))
        # La columna de la izquierda (más oscura) y sus botones
        self.columna.config(bg=barra)
        self.zona_mover.config(bg=barra)
        for boton in (self.btn_menu, self.btn_fijar, self.btn_letra):
            boton.config(bg=barra, fg=COLOR_TEXTO_BARRA, activebackground=self.color,
                         activeforeground=COLOR_TEXTO_BARRA)
        self.btn_color.config(bg=barra)
        # La barra de arriba, del color del papel, y sus botones
        self.barra.config(bg=self.color)
        self.zona.config(bg=self.color)
        self.marco_pestanas.config(bg=self.color)
        self.etiqueta.config(bg=self.color, fg=COLOR_TEXTO_BARRA)
        for boton in (self.btn_pestana, self.btn_minimizar, self.btn_borrar):
            boton.config(bg=self.color, fg=COLOR_TEXTO_BARRA, activebackground=barra,
                         activeforeground=COLOR_TEXTO_BARRA)
        self.btn_borrar.config(activebackground=COLOR_CERRAR, activeforeground="white")
        # El 📌 muestra cómo está la pestaña abierta: rojo y relleno si está fijada, gris si no
        if self.pestanas[self.actual].get("fijada"):
            self.btn_fijar.config(fg=COLOR_FIJADA, activeforeground=COLOR_FIJADA, **self.icono("fijada"))
            self.ayuda_fijar.texto = "Dejar de fijar la pestaña"
        else:
            self.btn_fijar.config(fg=COLOR_SIN_FIJAR, activeforeground=COLOR_SIN_FIJAR, **self.icono("fijar"))
            self.ayuda_fijar.texto = "Fijar pestaña (vuelve al abrir la app)"
        self.dibujar_pestanas()

    def abrir_colores(self):
        # Abre una ventanita a la derecha del botón de la paleta con un cuadrado por cada color (en 2 filas)
        if self.menu_colores:
            self.cerrar_colores()
            return

        self.menu_colores = tk.Toplevel(self.ventana)
        self.menu_colores.overrideredirect(True)
        self.menu_colores.attributes("-topmost", True)
        self.menu_colores.config(bg="#ffffff", padx=4, pady=4)

        for numero, color in enumerate(COLORES):
            borde = 2 if color == self.color else 0
            cuadro = tk.Frame(self.menu_colores, bg=color, width=22, height=22,
                              cursor="hand2", highlightthickness=borde,
                              highlightbackground="#333")
            cuadro.grid(row=numero // COLORES_POR_FILA, column=numero % COLORES_POR_FILA, padx=2, pady=2)
            # "c=color" guarda el color de ESTE cuadro para cuando se haga clic
            cuadro.bind("<Button-1>", lambda e, c=color: self.elegir_color(c))

        self.panel_letra.cerrar()
        x = self.btn_color.winfo_rootx() + self.btn_color.winfo_width() + 4
        y = self.btn_color.winfo_rooty()
        self.menu_colores.geometry(f"+{x}+{y}")
        redondear_esquinas(self.menu_colores)

        self.menu_colores.bind("<FocusOut>", lambda e: self.cerrar_colores())
        self.menu_colores.bind("<Escape>", lambda e: self.cerrar_colores())
        self.menu_colores.focus_force()

    def elegir_color(self, color):
        # Cambia el color de la pestaña abierta al que se eligió en el menú
        self.color = color
        self.pestanas[self.actual]["color"] = color
        self.aplicar_color()
        self.cerrar_colores()

    def cerrar_colores(self):
        # Cierra la ventanita de colores y el panel de letra (si están abiertos)
        if self.menu_colores:
            self.menu_colores.destroy()
            self.menu_colores = None
        self.panel_letra.cerrar()

    # -----------------------------------------------------------------
    # -----------------------------------------------------------------

    def aplicar_fuente(self):
        # Pone la letra elegida en el título y el texto, y la marca en el panel Aa
        self.titulo.config(font=(self.fuente, self.tamano + 1, "bold"))
        self.texto.config(font=(self.fuente, self.tamano))
        self.panel_letra.mostrar(self.fuente, self.tamano)

    def elegir_fuente(self, fuente):
        # Elegiste una letra en el panel Aa
        self.cambiar_letra(fuente=fuente)

    def elegir_tamano(self, tamano):
        # Elegiste un tamaño en el panel Aa
        self.cambiar_letra(tamano=int(tamano))

    def cambiar_letra(self, fuente=None, tamano=None):
        # Cambia la letra con que se escribe desde ahora (y la de lo seleccionado, si hay algo seleccionado)
        if self.donde_escribe == "texto":
            if self.texto.tag_ranges("sel"):
                for inicio, fin, f, t in self.partes("sel.first", "sel.last"):
                    self.poner_letra(inicio, fin, fuente or f, tamano or t)
            f, t = self.letra_escribir
            self.letra_escribir = (fuente or f, tamano or t)
            self.texto.focus_force()
        else:
            # Cursor en el título (o en ningún lado): cambia la letra base de la pestaña
            if self.donde_escribe == "titulo":
                self.fijar_letra_del_texto()  # Así el texto que ya está escrito no cambia
            self.fuente = fuente or self.fuente
            self.tamano = tamano or self.tamano
            self.pestanas[self.actual].update({"fuente": self.fuente, "tamano": self.tamano})
            self.aplicar_fuente()
            if self.donde_escribe == "titulo":
                self.titulo.focus_force()
            else:
                self.letra_escribir = (self.fuente, self.tamano)
        self.mostrar_letra_actual()

    def letra_en(self, indice):
        # Devuelve (letra, tamaño) de la letra que está en esa posición del texto
        for nombre in self.texto.tag_names(indice):
            if nombre.startswith("letra|"):
                return self.letra_en_nombre(nombre)
        return self.fuente, self.tamano  # Sin marca: usa la letra base de la pestaña

    def mostrar_letra_actual(self):
        # Marca en el panel Aa la letra con que se escribe
        if self.donde_escribe == "texto":
            if self.texto.tag_ranges("sel"):
                fuente, tamano = self.letra_en("sel.first")
            else:
                fuente, tamano = self.letra_escribir
        else:
            fuente, tamano = self.fuente, self.tamano
        self.panel_letra.mostrar(fuente, tamano)

    def poner_letra(self, inicio, fin, fuente, tamano):
        # Le pone esa letra a un pedazo del texto (con una "marca" de Tkinter llamada tag)
        for nombre in self.texto.tag_names():
            if nombre.startswith("letra|"):
                self.texto.tag_remove(nombre, inicio, fin)
        if (fuente, tamano) != (self.fuente, self.tamano):  # Igual a la base: no necesita marca
            nombre = f"letra|{fuente}|{tamano}"
            self.texto.tag_config(nombre, font=(fuente, tamano))
            self.texto.tag_add(nombre, inicio, fin)

    def partes(self, inicio, fin):
        # Corta el pedazo [inicio, fin] en partes que tienen una sola letra cada una
        a, b = self.posicion(inicio), self.posicion(fin)
        cortes = {a, b}
        for nombre in self.texto.tag_names():
            if nombre.startswith("letra|"):
                for borde in self.texto.tag_ranges(nombre):
                    if a < self.posicion(borde) < b:
                        cortes.add(self.posicion(borde))
        cortes = sorted(cortes)
        return [(f"1.0+{x}c", f"1.0+{y}c", *self.letra_en(f"1.0+{x}c"))
                for x, y in zip(cortes, cortes[1:])]

    def posicion(self, indice):
        # Convierte una posición de Tkinter ("3.7") en cuántas letras hay desde el inicio
        cuenta = self.texto.count("1.0", indice, "chars")
        if isinstance(cuenta, tuple):
            cuenta = cuenta[0]
        return cuenta or 0

    def fijar_letra_del_texto(self):
        # Marca con su letra actual todo el texto, para que no cambie si cambia la letra base
        for inicio, fin, fuente, tamano in self.partes("1.0", "end-1c"):
            nombre = f"letra|{fuente}|{tamano}"
            self.texto.tag_config(nombre, font=(fuente, tamano))
            self.texto.tag_add(nombre, inicio, fin)

    def antes_de_escribir(self, evento):
        # Se llama al apretar una tecla o pegar, ANTES de que la letra aparezca en el texto
        if evento.keysym in ("Left", "Right", "Up", "Down", "Home", "End", "Prior", "Next"):
            return
        control = evento.state & 0x4 and not evento.state & 0x20000  # 0x20000 = Alt (AltGr = Ctrl + Alt)
        if control and evento.keysym.lower() != "v":
            return  # Ctrl + Z, Ctrl + C, etc. no escriben nada nuevo
        if self.escrito_pendiente is None:
            seleccion = self.texto.tag_ranges("sel")
            if seleccion and self.texto.compare(seleccion[0], "<=", "insert") \
                    and self.texto.compare("insert", "<=", seleccion[1]):
                self.texto.mark_set("inicio_escrito", seleccion[0])
            else:
                self.texto.mark_set("inicio_escrito", "insert")
            self.escrito_pendiente = self.ventana.after_idle(self.dar_letra_a_lo_escrito)

    def dar_letra_a_lo_escrito(self):
        # Lo recién escrito toma la letra elegida en los botones de abajo (no la del texto de al lado)
        self.escrito_pendiente = None
        if not self.texto.winfo_exists() or self.texto.compare("inicio_escrito", ">=", "insert"):
            return  # La nota se cerró, o no se escribió nada (ej: borraste)
        fuente, tamano = self.letra_escribir
        self.poner_letra("inicio_escrito", "insert", fuente, tamano)
        self.mostrar_letra_actual()

    def leer_estilos(self):
        # Devuelve las partes del texto con otra letra, para guardarlas: [inicio, fin, letra, tamaño]
        estilos = []
        for nombre in self.texto.tag_names():
            if nombre.startswith("letra|"):
                fuente, tamano = self.letra_en_nombre(nombre)
                rangos = self.texto.tag_ranges(nombre)
                for inicio, fin in zip(rangos[0::2], rangos[1::2]):
                    estilos.append([self.posicion(inicio), self.posicion(fin), fuente, tamano])
        return estilos

    def letra_en_nombre(self, nombre):
        # Separa el nombre de la marca: "letra|Arial|14" -> ("Arial", 14)
        fuente, tamano = nombre[len("letra|"):].rsplit("|", 1)
        return fuente, int(tamano)

    def aplicar_estilos(self, estilos):
        # Vuelve a poner las partes con otra letra (al cargar una pestaña o un archivo)
        for estilo in estilos:
            try:
                inicio, fin, fuente, tamano = estilo
                nombre = f"letra|{fuente}|{int(tamano)}"
                self.texto.tag_config(nombre, font=(fuente, int(tamano)))
                self.texto.tag_add(nombre, f"1.0+{int(inicio)}c", f"1.0+{int(fin)}c")
            except (ValueError, TypeError, tk.TclError):
                continue  # Un dato dañado no impide cargar el resto

    def al_enfocar(self, lugar):
        # Recuerda si el cursor está en el título o en el texto (para saber qué cambia la letra)
        self.donde_escribe = lugar
        self.mostrar_letra_actual()

    def al_soltar_clic(self, evento=None):
        # Hiciste clic en el texto (o seleccionaste con el mouse): actualiza los botones de abajo
        self.mostrar_letra_actual()

    def seleccionar_todo(self, evento=None):
        # Ctrl + A: selecciona todo el texto (para cambiarle la letra a todo de una vez)
        self.texto.tag_add("sel", "1.0", "end-1c")
        self.texto.mark_set("insert", "end-1c")
        self.mostrar_letra_actual()
        return "break"

    # -----------------------------------------------------------------
    # TÍTULO Y TEXTO
    # -----------------------------------------------------------------

    def poner_aviso(self, evento=None):
        # Si el título está vacío, muestra "Escribe un título..." en gris
        if not self.titulo.get():
            self.titulo.insert(0, AVISO_TITULO)
            self.titulo.config(fg="#888")
            self.hay_aviso = True

    def quitar_aviso(self, evento=None):
        # Al entrar al título, borra el texto gris para poder escribir
        if self.hay_aviso:
            self.titulo.delete(0, "end")
            self.titulo.config(fg="#222")
            self.hay_aviso = False

    def leer_titulo(self):
        # Devuelve el título real (vacío si solo está el aviso gris)
        return "" if self.hay_aviso else self.titulo.get()

    def leer_texto(self):
        # Devuelve todo el texto de la nota ("end-1c" = sin el salto de línea final)
        return self.texto.get("1.0", "end-1c")

    # -----------------------------------------------------------------
    # MINIMIZAR (el botón — manda la nota a la manija de arriba; enrollarla queda para notas antiguas)
    # -----------------------------------------------------------------

    def alternar_minimizar(self):
        # El botón —: la nota se encoge y sube hasta la manija de arriba (igual que con Ctrl + Alt + B)
        # Solo se va esta nota; para volver a verla, haz clic en la manija
        if self.minimizada:
            self.restaurar(animar=False)  # Si quedó enrollada (de una versión anterior), primero se abre
        self.app.minimizar_nota(self)

    def minimizar(self, animar=True):
        # Enrolla la nota hacia arriba hasta que solo queda la barra
        self.cerrar_colores()
        self.minimizada = True
        alto_barra = self.barra.winfo_reqheight()
        if animar:
            self.animar_alto(alto_barra, al_terminar=self.esconder_contenido)
        else:
            self.detener_animacion_alto()
            self.esconder_contenido()
            self.ventana.geometry(f"{self.ancho}x{alto_barra}")

    def esconder_contenido(self):
        # Esconde todo menos la barra y muestra en ella el título de la pestaña abierta
        if not self.minimizada:
            return  # La volviste a abrir antes de que terminara de enrollarse
        self.titulo.pack_forget()
        self.linea.pack_forget()
        self.texto.pack_forget()
        self.esquina.place_forget()
        self.mostrar_etiqueta(self.leer_titulo() or "Sin título")

    def restaurar(self, animar=True):
        # Despliega la nota hacia abajo hasta su tamaño normal
        self.mostrar_contenido()
        self.mostrar_pestanas()
        self.minimizada = False
        if animar:
            self.animar_alto(self.alto)
        else:
            self.detener_animacion_alto()
            self.ventana.geometry(f"{self.ancho}x{self.alto}")

    def animar_alto(self, hasta, al_terminar=None):
        # Cambia el alto de la nota de a poco: rápido al principio y frenando al final
        self.detener_animacion_alto()
        desde = self.ventana.winfo_height()  # Parte del alto actual (aunque otra animación quedara a medias)
        pasos = 12  # 12 pasos de 15 ms = unos 0,18 segundos

        def paso(numero):
            self.animacion_alto = None
            if not self.ventana.winfo_exists():
                return  # La nota se cerró mientras se animaba
            avance = 1 - (1 - numero / pasos) ** 3
            alto = round(desde + (hasta - desde) * avance)
            self.ventana.geometry(f"{self.ancho}x{alto}")
            if numero < pasos:
                self.animacion_alto = self.ventana.after(15, paso, numero + 1)
            elif al_terminar:
                al_terminar()

        paso(1)

    def detener_animacion_alto(self):
        # Corta la animación de minimizar/abrir si estaba a medias
        if self.animacion_alto:
            self.ventana.after_cancel(self.animacion_alto)
            self.animacion_alto = None

    def mostrar_contenido(self):
        # Muestra el título, la línea, el texto y la esquina (a la derecha de la columna)
        self.titulo.pack(fill="x", padx=12, pady=(8, 0))
        self.linea.pack(fill="x", padx=12, pady=(3, 0))
        self.texto.pack(fill="both", expand=True)
        self.esquina.place(relx=1, rely=1, anchor="se")

    # -----------------------------------------------------------------
    # MAXIMIZAR (la nota ocupa toda la pantalla, sin tapar la barra de tareas)
    # -----------------------------------------------------------------

    def alternar_maximizar(self):
        # Doble clic en la barra (o ☰ → Maximizar): maximiza la nota; si ya estaba maximizada, vuelve al tamaño de antes
        if self.maximizada:
            self.volver_tamano()
        else:
            self.maximizar()

    def maximizar(self):
        # Agranda la nota hasta ocupar la pantalla donde está
        if self.minimizada:
            self.restaurar(animar=False)
        self.cerrar_colores()
        self.antes_maximizar = (self.x, self.y, self.ancho, self.alto)
        izquierda, arriba, derecha, abajo = area_de_trabajo(self.ventana, self.x + self.ancho // 2, self.y + 10)
        self.x, self.y = izquierda, arriba
        self.ancho, self.alto = derecha - izquierda, abajo - arriba
        self.ventana.geometry(f"{self.ancho}x{self.alto}+{self.x}+{self.y}")
        self.maximizada = True
        self.ventana.after(50, self.redibujar_pestanas)  # Con más espacio, las pestañas se reacomodan

    def volver_tamano(self):
        # Deja la nota con la posición y el tamaño que tenía antes de maximizar
        if self.minimizada:
            self.restaurar(animar=False)
        self.cerrar_colores()
        self.x, self.y, self.ancho, self.alto = self.antes_maximizar
        self.ventana.geometry(f"{self.ancho}x{self.alto}+{self.x}+{self.y}")
        self.dejar_de_maximizar()
        self.ventana.after(50, self.redibujar_pestanas)

    def dejar_de_maximizar(self):
        # La nota ya no cuenta como maximizada (ej: la moviste o le cambiaste el tamaño a mano)
        self.maximizada = False

    # -----------------------------------------------------------------
    # OCULTAR Y MOSTRAR (la nota vuela hasta la manija de arriba, o sale de ella)
    # -----------------------------------------------------------------

    def ocultar(self, hacia=None):
        # Esconde la nota tal como está (con sus pestañas, texto y posición)
        self.cerrar_colores()
        self.detener_animacion_alto()
        self.oculta = True
        if hacia is None or self.ventana.state() == "withdrawn":
            self.app.detener_animacion(self)
            self.ventana.withdraw()
            return
        if self not in self.app.animaciones:
            self.geom_actual = (self.x, self.y, 1.0)
        ancho, alto = self.tamano_visible()
        x, y = hacia
        self.app.animar_nota(self, (x - ancho / 2, y - alto / 2, 0.0), al_terminar=self.terminar_ocultar)

    def terminar_ocultar(self):
        # Llegó a la manija: la esconde y la deja en su lugar y sólida (para cuando vuelva a aparecer)
        self.ventana.withdraw()
        self.ventana.geometry(f"+{self.x}+{self.y}")
        self.ventana.attributes("-alpha", 1.0)

    def mostrar(self, desde=None):
        # Vuelve a mostrar la nota donde estaba, encima de las demás ventanas
        desde = desde or self.app.punto_manija
        self.oculta = False
        self.detener_animacion_alto()
        escondida = self.ventana.state() == "withdrawn"
        if self in self.app.animaciones or (desde and escondida):
            if escondida:
                ancho, alto = self.tamano_visible()
                x, y = desde[0] - ancho / 2, desde[1] - alto / 2
                self.geom_actual = (x, y, 0.0)
                self.ventana.attributes("-alpha", 0.0)
                self.ventana.geometry(f"+{round(x)}+{round(y)}")
                self.ventana.deiconify()
            self.app.animar_nota(self, (self.x, self.y, 1.0))
        else:
            self.ventana.deiconify()
        self.ventana.attributes("-topmost", True)
        self.ventana.lift()
        self.app.actualizar_manija()

    def tamano_visible(self):
        # Devuelve (ancho, alto) de la nota tal como se ve (minimizada, solo la barra)
        alto = self.barra.winfo_reqheight() if self.minimizada else self.alto
        return self.ancho, alto

    # -----------------------------------------------------------------
    # FIJAR PESTAÑAS (una pestaña fijada se guarda sola y aparece cada vez que se abre la app)
    # -----------------------------------------------------------------

    def alternar_fijar(self):
        # El botón 📌: fija la pestaña abierta o la deja de fijar
        pestana = self.pestanas[self.actual]
        pestana["fijada"] = not pestana.get("fijada")
        self.aplicar_color()
        self.app.guardar_fijadas()
        self.avisar("Pestaña fijada 📌" if pestana["fijada"] else "Pestaña sin fijar")

    def tiene_fijadas(self):
        # Devuelve True si al menos una pestaña de la nota está fijada
        return any(p.get("fijada") for p in self.pestanas)

    def estado(self):
        # Devuelve lo necesario para volver a armar la nota al abrir la app,
        self.guardar_estado_pestana()
        fijadas = [p for p in self.pestanas if p.get("fijada")]
        # Si la pestaña abierta está fijada, al volver queda abierta esa; si no, la primera fijada
        abierta = self.pestanas[self.actual]
        actual = next((i for i, p in enumerate(fijadas) if p is abierta), 0)
        # Si está maximizada se guarda su tamaño normal (al volver se maximiza de nuevo)
        x, y, ancho, alto = (self.antes_maximizar if self.maximizada
                             else (self.x, self.y, self.ancho, self.alto))
        return {
            "pestanas": fijadas,
            "actual": actual,
            "x": x,
            "y": y,
            "ancho": ancho,
            "alto": alto,
            "minimizada": self.minimizada,
            "maximizada": self.maximizada,
        }

    def guardar_cerrada(self, pestana):
        # Guarda aparte una pestaña fijada que cerraste con su ×, para que vuelva al abrir la app
        # Las que cierras de una misma nota quedan juntas (al volver, aparecen en una sola nota)
        if not any(grupo is self.cerradas for grupo in self.app.fijadas_cerradas):
            self.cerradas = {**self.estado(), "pestanas": [], "actual": 0,
                             "minimizada": False, "maximizada": False}
            self.app.fijadas_cerradas.append(self.cerradas)
        self.cerradas["pestanas"].append(pestana)

    # -----------------------------------------------------------------
    # MOVER LA NOTA
    # -----------------------------------------------------------------

    def empezar_mover(self, evento):
        # Al apretar la barra: recuerda en qué punto de la nota la agarraste
        self.cerrar_colores()
        self.dx = evento.x_root - self.x
        self.dy = evento.y_root - self.y

    def mover(self, evento):
        # Mientras arrastras: mueve la nota siguiendo al mouse
        if self.maximizada:
            # Como en Windows: al arrastrar una nota maximizada, vuelve a su tamaño normal bajo el mouse
            _, _, self.ancho, self.alto = self.antes_maximizar
            self.dx = min(self.dx, self.ancho - 60)  # Que el mouse siga quedando sobre la barra
            alto_visible = self.barra.winfo_reqheight() if self.minimizada else self.alto
            self.ventana.geometry(f"{self.ancho}x{alto_visible}")
            self.dejar_de_maximizar()
            self.ventana.after(50, self.redibujar_pestanas)
        self.x = evento.x_root - self.dx
        self.y = evento.y_root - self.dy
        self.ventana.geometry(f"+{self.x}+{self.y}")

    # -----------------------------------------------------------------
    # CAMBIAR TAMAÑO
    # -----------------------------------------------------------------

    def empezar_redimensionar(self, evento):
        # Al apretar la esquina: recuerda dónde estaba el mouse y el tamaño inicial
        self.inicio_x = evento.x_root
        self.inicio_y = evento.y_root
        self.inicio_ancho = self.ancho
        self.inicio_alto = self.alto

    def redimensionar(self, evento):
        # Mientras arrastras: tamaño inicial + lo que se movió el mouse
        # max() evita que la nota quede más chica que 180 x 150
        self.ancho = max(180, self.inicio_ancho + evento.x_root - self.inicio_x)
        self.alto = max(150, self.inicio_alto + evento.y_root - self.inicio_y)
        if self.maximizada:
            self.dejar_de_maximizar()
        self.ventana.geometry(f"{self.ancho}x{self.alto}")
        # Con más (o menos) espacio, las pestañas se reacomodan, pero no con cada movimiento del mouse:
        # espera un instante (0,05 s) y dibuja una sola vez
        if self.redibujo_pendiente:
            self.ventana.after_cancel(self.redibujo_pendiente)
        self.redibujo_pendiente = self.ventana.after(50, self.redibujar_pestanas)

    def redibujar_pestanas(self):
        # Dibuja las pestañas después de cambiar el tamaño (si la nota sigue abierta)
        self.redibujo_pendiente = None
        if self.ventana.winfo_exists():
            self.dibujar_pestanas()

    # -----------------------------------------------------------------
    # BORRAR
    # -----------------------------------------------------------------

    def borrar(self):
        # El botón ✕: cierra la nota (si tiene pestañas fijadas o algo escrito, primero pregunta)
        self.cerrar_colores()
        if self.tiene_fijadas() or not self.todas_vacias():
            if not messagebox.askyesno("Notas-adhesivas", "¿Seguro que quieres salir?", parent=self.ventana):
                return
        if self.tiene_fijadas():
            # Guarda sus pestañas fijadas aparte, para que vuelvan al abrir la app
            estado = self.estado()
            if any(grupo is self.cerradas for grupo in self.app.fijadas_cerradas):
                self.cerradas.update({**estado, "pestanas": estado["pestanas"] + self.cerradas["pestanas"]})
            else:
                self.app.fijadas_cerradas.append(estado)
        self.cerrar_nota()

    def cerrar_nota(self):
        # Cierra la nota sin preguntar (borrar y cerrar_pestana ya preguntaron)
        self.cerrar_colores()
        # Cancela lo que estaba esperando para después (avisos, links, redibujos)
        for pendiente in (self.aviso_pendiente, self.links_pendiente, self.redibujo_pendiente):
            if pendiente:
                self.ventana.after_cancel(pendiente)
        self.app.notas.remove(self)
        self.ventana.destroy()
        self.app.guardar_fijadas()
        # Aunque sea la última nota, la app sigue abierta en segundo plano
        # para que el atajo de teclado pueda crear otra (Salir la cierra del todo)

    # -----------------------------------------------------------------
    # -----------------------------------------------------------------

    def abrir_menu_edicion(self, evento):
        # Clic derecho en el título o el texto: muestra el menú con Cortar, Copiar, Pegar...
        parte = evento.widget
        self.parte_menu = parte
        parte.focus_set()
        es_texto = isinstance(parte, tk.Text)
        if es_texto:
            punto = parte.index(f"@{evento.x},{evento.y}")
            dentro = parte.tag_ranges("sel") and \
                parte.compare("sel.first", "<=", punto) and parte.compare(punto, "<", "sel.last")
            if not dentro:
                parte.tag_remove("sel", "1.0", "end")
                parte.mark_set("insert", punto)
            hay_seleccion = bool(parte.tag_ranges("sel"))
        else:
            punto = parte.index(f"@{evento.x}")
            dentro = parte.selection_present() and \
                parte.index("sel.first") <= punto < parte.index("sel.last")
            if not dentro:
                parte.selection_clear()
                parte.icursor(punto)
            hay_seleccion = parte.selection_present()
        def estado(activa):
            return "normal" if activa else "disabled"
        se_puede = {"Deshacer": False, "Rehacer": False}
        if es_texto:
            for opcion, orden in (("Deshacer", "canundo"), ("Rehacer", "canredo")):
                try:
                    se_puede[opcion] = bool(int(parte.edit(orden)))
                except tk.TclError:
                    se_puede[opcion] = True
        for opcion in ("Deshacer", "Rehacer"):
            self.menu_edicion.entryconfig(opcion, state=estado(se_puede[opcion]))
        for opcion in ("Cortar", "Copiar", "Eliminar"):
            self.menu_edicion.entryconfig(opcion, state=estado(hay_seleccion))
        self.menu_edicion.tk_popup(evento.x_root, evento.y_root)
        return "break"

    def eliminar_seleccion(self):
        # "Eliminar" del menú: borra lo seleccionado (igual que la tecla Supr)
        parte = self.parte_menu
        if isinstance(parte, tk.Text):
            if not parte.tag_ranges("sel"):
                return
            parte.edit_separator()  # Para que Ctrl + Z lo deshaga de una vez
            parte.delete("sel.first", "sel.last")
            parte.edit_separator()
            self.al_escribir()
            self.programar_recolocar()
        elif parte.selection_present():
            parte.delete("sel.first", "sel.last")
            self.dibujar_pestanas()

    def seleccionar_todo_menu(self):
        # "Seleccionar todo" del menú, en el título o en el texto
        parte = self.parte_menu
        if isinstance(parte, tk.Text):
            self.seleccionar_todo()
        else:
            parte.selection_range(0, "end")
            parte.icursor("end")

    def copiar(self, widget, cortar=False):
        # Ctrl + C (o Ctrl + X con cortar=True): copia lo seleccionado al portapapeles de Windows
        if isinstance(widget, tk.Text):
            if not widget.tag_ranges("sel"):
                return "break"  # Nada seleccionado: nada que copiar
            seleccion = widget.get("sel.first", "sel.last")
        else:
            if not widget.selection_present():
                return "break"
            seleccion = widget.get()[widget.index("sel.first"):widget.index("sel.last")]
        if not escribir_portapapeles(seleccion, widget):
            return None
        if cortar:
            if isinstance(widget, tk.Text):
                widget.edit_separator()  # Para que Ctrl + Z deshaga el corte de una vez
                widget.delete("sel.first", "sel.last")
                widget.edit_separator()
                self.al_escribir()
                self.programar_recolocar()
            else:
                widget.delete("sel.first", "sel.last")
                self.dibujar_pestanas()
        return "break"  # Evita que el cursor del buscador se mueva

    def pegar_texto(self, widget):
        # Ctrl + V con texto: pega lo último copiado, leído directo del portapapeles de Windows
        texto = leer_portapapeles()
        if texto is None:
            return None
        if isinstance(widget, tk.Text):
            widget.edit_separator()
            if widget.tag_ranges("sel"):
                widget.mark_set("insert", "sel.first")
                widget.delete("sel.first", "sel.last")
            widget.insert("insert", texto)
            widget.edit_separator()
            widget.see("insert")
            self.al_escribir()
            self.programar_recolocar()
        else:
            if widget.selection_present():
                widget.icursor("sel.first")
                widget.delete("sel.first", "sel.last")
            widget.insert("insert", texto.replace("\r", "").replace("\n", " "))
            self.dibujar_pestanas()
        return "break"  # Evita que el cursor del buscador se mueva

    def pegar_imagen(self, evento=None):
        # Ctrl + V: si lo copiado es una imagen (ej: un pantallazo con Win + Shift + S), la pega en la nota
        try:
            copiado = ImageGrab.grabclipboard()
        except (OSError, NotImplementedError, ValueError, TypeError):
            return self.pegar_texto(self.texto)  # No se pudo revisar si hay imagen: se pega como texto
        if isinstance(copiado, list):
            for ruta in copiado:
                try:
                    copiado = Image.open(ruta)
                    copiado.load()
                    break
                except (OSError, ValueError):
                    continue
        if not isinstance(copiado, Image.Image):
            return self.pegar_texto(self.texto)  # Lo copiado no es una imagen: se pega como texto
        self.insertar_imagen(copiado)
        return "break"  # Evita que el cursor del buscador se mueva

    def insertar_desde_archivo(self):
        # ☰ → Insertar imagen: elige un archivo de imagen y lo pone en la nota
        ruta = filedialog.askopenfilename(parent=self.ventana, title="Insertar imagen", filetypes=TIPOS_IMAGEN)
        if not ruta:
            return
        try:
            imagen = Image.open(ruta)
            imagen.load()
        except (OSError, ValueError):
            messagebox.showerror("Error", "No se pudo abrir esa imagen.", parent=self.ventana)
            return
        self.insertar_imagen(imagen)

    def insertar_imagen(self, imagen):
        # Pone la imagen donde está el cursor, con un ancho que quepa en la nota (después se puede cambiar)
        if self.minimizada:
            self.restaurar(animar=False)
        imagen = preparar_imagen(imagen)
        self.texto.update_idletasks()
        disponible = max(60, self.texto.winfo_width() - 40)
        ancho = min(imagen.width, disponible)
        caja = self.texto.bbox("insert")
        x = caja[0] if caja else 12
        nueva = ImagenNota(self, imagen, ancho, self.texto.index("insert"), x, 0)
        self.imagenes.append(nueva)
        nueva.colocar()
        nueva.seleccionar()

    def cargar_imagenes(self, guardadas):
        # Quita las imágenes de la pestaña anterior y pone las de esta pestaña
        for imagen in list(self.imagenes):
            imagen.marco.destroy()
            self.texto.mark_unset(imagen.marca)
        self.imagenes = []
        for datos in guardadas:
            try:
                nueva = ImagenNota(self, texto_a_imagen(datos["png"]), int(datos["ancho"]),
                                   f"1.0+{int(datos['ancla'])}c", int(datos["x"]), int(datos["y"]),
                                   datos=datos["png"])
            except (KeyError, ValueError, TypeError, OSError):
                continue  # La arrastrada no se anima: sigue al mouse
            self.imagenes.append(nueva)
        self.programar_recolocar()

    def leer_imagenes(self):
        # Devuelve las imágenes de la pestaña abierta, listas para guardarse
        return [imagen.datos_para_guardar() for imagen in self.imagenes]

    def deseleccionar_imagenes(self):
        # Clic en el texto: ninguna imagen queda seleccionada
        for imagen in self.imagenes:
            imagen.deseleccionar()

    def programar_recolocar(self):
        # El texto se movió o cambió: reacomoda las imágenes una sola vez, cuando Tkinter termine de dibujar
        if self.imagenes and not self.recolocar_pendiente:
            self.recolocar_pendiente = self.ventana.after_idle(self.recolocar_imagenes)

    def recolocar_imagenes(self):
        # Pone cada imagen a la altura de su línea del texto
        self.recolocar_pendiente = None
        if not self.texto.winfo_exists():
            return
        for imagen in self.imagenes:
            if not imagen.arrastre:
                imagen.colocar()

    def y_de_marca(self, marca):
        # Devuelve a qué altura (en píxeles, dentro del texto) está la línea de esa marca
        arriba = self.texto.index("@0,0")
        linea = self.texto.dlineinfo(arriba)
        if not linea:
            return None
        distancia = self.texto.count(arriba, marca, "ypixels")
        if isinstance(distancia, tuple):
            distancia = distancia[0]
        return linea[1] + (distancia or 0)

    # -----------------------------------------------------------------
    # LINKS
    # -----------------------------------------------------------------

    def al_escribir(self, evento=None):
        # Se llama cada vez que sueltas una tecla (también al pegar con Ctrl + V)
        if self.links_pendiente:
            self.ventana.after_cancel(self.links_pendiente)
        self.links_pendiente = self.ventana.after(300, self.marcar_links)

    def marcar_links(self):
        # Busca los links en el texto y los pinta azules y subrayados
        self.links_pendiente = None
        if not self.texto.winfo_exists():
            return  # La nota se cerró mientras esperaba
        self.texto.tag_remove("link", "1.0", "end")
        self.texto.tag_remove("link_encima", "1.0", "end")
        contenido = self.leer_texto()

        for encontrado in PATRON_LINK.finditer(contenido):
            # Quita signos que suelen quedar pegados al final, como "." o ")"
            link = encontrado.group().rstrip(".,;:!?)")
            # "1.0+25c" significa: desde el inicio del texto, avanza 25 letras
            inicio = f"1.0+{encontrado.start()}c"
            fin = f"1.0+{encontrado.start() + len(link)}c"
            self.texto.tag_add("link", inicio, fin)

    def resaltar_link(self, evento):
        # El mouse entró a un link: lo subraya (solo ese) y pone la manito
        self.texto.config(cursor="hand2")
        posicion = self.texto.index(f"@{evento.x},{evento.y}")
        rango = self.texto.tag_prevrange("link", f"{posicion}+1c")
        if rango:
            self.texto.tag_add("link_encima", *rango)

    def quitar_resaltado(self, evento=None):
        # El mouse salió del link: le quita el subrayado
        self.texto.config(cursor="xterm")
        self.texto.tag_remove("link_encima", "1.0", "end")

    def abrir_link(self, evento):
        # Abre en el navegador el link donde hiciste clic
        posicion = self.texto.index(f"@{evento.x},{evento.y}")
        rango = self.texto.tag_prevrange("link", f"{posicion}+1c")
        if not rango:
            return
        link = self.texto.get(rango[0], rango[1])
        # Si empieza con "www." le falta el "https://" para que el navegador lo entienda
        if link.startswith("www."):
            link = "https://" + link
        webbrowser.open(link)
        return "break"  # Evita que el clic además mueva el cursor

    # -----------------------------------------------------------------
    # GUARDAR Y CARGAR
    # -----------------------------------------------------------------

    def guardar_en_archivo(self):
        # Guardar (en el menú ☰): guarda esta nota en un archivo .nota
        self.cerrar_colores()

        if not self.leer_titulo().strip():
            messagebox.showwarning("Notas-adhesivas", "Escribe un título antes de guardar la nota.",
                                   parent=self.ventana)
            if self.minimizada:
                self.restaurar()
            self.titulo.focus_force()
            return

        if not self.ruta or not os.path.isdir(os.path.dirname(self.ruta)):
            # Usa el título como nombre del archivo, quitando signos que Windows no acepta
            nombre = re.sub(r'[<>:"/\\|?*]', "", self.leer_titulo()).strip() or "nota"
            ruta = filedialog.asksaveasfilename(
                parent=self.ventana, title="Guardar nota", initialdir=self.app.carpeta_dialogo(),
                initialfile=nombre + EXTENSION, defaultextension=EXTENSION,
                filetypes=TIPOS_ARCHIVO)
            if not ruta:
                return
            self.ruta = ruta

        contenido = {
            "titulo": self.leer_titulo(),
            "texto": self.leer_texto(),
            "color": self.color,
            "fuente": self.fuente,
            "tamano": self.tamano,
            "estilos": self.leer_estilos(),
            "imagenes": self.leer_imagenes(),
        }
        try:
            with open(self.ruta, "w", encoding="utf-8") as f:
                json.dump(contenido, f, ensure_ascii=False, indent=2)
        except OSError:
            messagebox.showerror("Error", "No se pudo guardar la nota.", parent=self.ventana)
            self.ruta = None
            return

        self.app.recordar_carpeta(self.ruta)  # La próxima vez, Guardar y Abrir parten en esta carpeta
        self.guardar_estado_pestana()
        self.avisar("Guardado exitoso ✓")

    def abrir_rapido(self, evento=None):
        # Ctrl + F: lo mismo que ☰ → Abrir (elige un archivo .nota y lo abre)
        self.cerrar_colores()
        self.app.abrir_nota_guardada(self)
        return "break"  # Evita que el cursor del buscador se mueva

    def guardar_rapido(self, evento=None):
        # Ctrl + S: lo mismo que ☰ → Guardar
        self.guardar_en_archivo()
        return "break"  # Evita que el cursor del buscador se mueva

    def avisar(self, mensaje):
        # Muestra un mensaje cortito en la barra por 1,5 segundos
        if self.minimizada:
            return
        self.mostrar_etiqueta(mensaje)
        # Si había otro aviso esperando para borrarse, se cancela (así no corta a este antes de tiempo)
        if self.aviso_pendiente:
            self.ventana.after_cancel(self.aviso_pendiente)
        self.aviso_pendiente = self.ventana.after(1500, self.limpiar_aviso_barra)

    def limpiar_aviso_barra(self):
        # Quita el mensaje y vuelve a mostrar las pestañas (si la nota sigue abierta y no está minimizada)
        self.aviso_pendiente = None
        if self.etiqueta.winfo_exists() and not self.minimizada:
            self.mostrar_pestanas()

    def esta_vacia(self):
        # Devuelve True si la pestaña abierta no tiene título, texto ni imágenes
        return not self.leer_titulo().strip() and not self.leer_texto().strip() and not self.imagenes

    def todas_vacias(self):
        # Devuelve True si NINGUNA pestaña de la nota tiene título ni texto
        self.guardar_estado_pestana()
        return all(not p["titulo"].strip() and not p["texto"].strip() and not p.get("imagenes")
                   for p in self.pestanas)

    def tiene_contenido_sin_fijar(self):
        # Devuelve True si alguna pestaña SIN fijar tiene título o texto (eso se perdería al salir)
        self.guardar_estado_pestana()
        return any(not p.get("fijada") and (p["titulo"].strip() or p["texto"].strip() or p.get("imagenes"))
                   for p in self.pestanas)

    def cargar_contenido(self, guardado, ruta):
        # Pone en la pestaña abierta el título, texto, color y letra de una nota guardada
        # (la ruta es para que Guardar vuelva a guardar en el mismo archivo)
        cargada = pestana_nueva({**guardado, "ruta": ruta})
        cargada.pop("fijada")  # Si la pestaña abierta estaba fijada, sigue fijada
        self.pestanas[self.actual].update(cargada)
        self.cargar_pestana(self.actual)


# =====================================================================
# CLASE APP (el "jefe" de todas las notas)
#
#  Tiene la lista de notas y se encarga de lo que afecta a todas.
#  Está dividida en bloques:
#    Arrancar          -> __init__
#    Notas             -> posicion_nueva, nueva_nota, abrir_nota_guardada, mismo_archivo,
#                         ir_a_pestana_abierta
#    Atajo y avisos    -> escuchar_atajo, escuchar_otras_copias, revisar_avisos
#    Pestañas fijadas  -> cargar_fijadas, guardar_fijadas, revisar_fijadas, clave_pestana,
#                         sacar_imagenes, imagen_a_archivo, traer_imagenes, limpiar_imagenes
#    Configuración     -> cargar_configuracion, guardar_configuracion, leer_ultima_carpeta,
#                         carpeta_dialogo, recordar_carpeta, abrir_configuracion,
#                         aplicar_configuracion
#    Íconos ocultos    -> crear_icono_bandeja, mostrar_notas, alternar_notas, mostrar_todas,
#                         minimizar_nota, ocultar_todas
#    Animación         -> animar_nota, detener_animacion, paso_animacion
#    Manija            -> crear_manija, colocar_manija, texto_manija, actualizar_manija, quitar_manija
#    Abrir y cerrar    -> ventana_visible, confirmar_salir, salir, iniciar
#
#  Las notas solo se guardan cuando apretas Guardar (no hay guardado automático),
#  salvo las pestañas fijadas con 📌, que se guardan solas para volver a aparecer
# =====================================================================
class App:

    # -----------------------------------------------------------------
    # ARRANCAR
    # -----------------------------------------------------------------

    def __init__(self, servidor):
        self.raiz = tk.Tk()
        self.raiz.withdraw()
        self.notas = []
        self.avisos = queue.Queue()
        self.acciones = {
            "nueva_nota": self.nueva_nota,
            "mostrar_notas": self.mostrar_notas,
            "ocultar_notas": self.ocultar_todas,
            "alternar_notas": self.alternar_notas,
            "salir": self.confirmar_salir,
        }

        # Letras instaladas en el PC, ordenadas (las que empiezan con "@" son letras verticales: se omiten)
        self.fuentes = sorted({f for f in tkfont.families() if not f.startswith("@")}, key=str.lower)
        # Fuente de los íconos de la barra: la de Windows 11, la de Windows 10, o ninguna (usa símbolos)
        self.fuente_iconos = next((f for f in ("Segoe Fluent Icons", "Segoe MDL2 Assets")
                                   if f in self.fuentes), None)

        self.teclas = self.cargar_configuracion()
        self.ultima_carpeta = self.leer_ultima_carpeta()  # Donde parten Guardar y Abrir (None = Documentos\Notas)
        self.ventana_config = None
        self.manija = None
        self.punto_manija = None
        self.bajada_manija = None
        self.animaciones = {}
        self.animacion_notas = None
        self.hilo_atajo = None

        # Escucha el atajo de teclado y a otras copias de la app, cada uno en su propio "hilo"
        threading.Thread(target=self.escuchar_atajo, daemon=True).start()
        threading.Thread(target=self.escuchar_otras_copias, args=(servidor,), daemon=True).start()
        self.raiz.after(200, self.revisar_avisos)

        self.crear_icono_bandeja()

        # Vuelve a abrir las notas con pestañas fijadas; si no hay ninguna, parte con una nota vacía
        self.ultimo_guardado = None
        self.archivos_imagen = {}
        self.fijadas_cerradas = []
        fijadas = self.cargar_fijadas()
        # Si había más notas guardadas que el máximo (de una versión anterior de la app),
        # las que sobran se juntan como pestañas en la última nota (así no se pierde ninguna)
        if len(fijadas) > MAX_NOTAS:
            sobrantes = fijadas[MAX_NOTAS - 1:]
            juntas = {**sobrantes[0], "pestanas": [p for d in sobrantes for p in d["pestanas"]], "actual": 0}
            fijadas = fijadas[:MAX_NOTAS - 1] + [juntas]
        for datos in fijadas:
            self.notas.append(Nota(self, datos))
        # Si partió sola con Windows ("--inicio") y no hay fijadas, se queda junto al reloj
        if not self.notas and "--inicio" not in sys.argv:
            self.nueva_nota()
        self.raiz.after(2000, self.revisar_fijadas)

    # -----------------------------------------------------------------
    # NOTAS
    # -----------------------------------------------------------------

    def posicion_nueva(self):
        # Devuelve dónde poner una nota nueva: un poco corrida para que no tape a las otras
        desplazamiento = 30 * len(self.notas)
        return 150 + desplazamiento, 150 + desplazamiento

    def nueva_nota(self):
        # Crea una nota nueva vacía
        x, y = self.posicion_nueva()
        datos = {"x": x, "y": y}
        recuperadas = [p for estado in self.fijadas_cerradas for p in estado["pestanas"]]
        # No trae las que ya están abiertas en otra nota (ni las repetidas entre ellas)
        abiertas = set()
        for otra in self.notas:
            otra.guardar_estado_pestana()
            abiertas.update(self.clave_pestana(p) for p in otra.pestanas)
        sin_repetir = []
        for pestana in recuperadas:
            clave = self.clave_pestana(pestana)
            if clave not in abiertas:
                abiertas.add(clave)
                sin_repetir.append(pestana)
        recuperadas = sin_repetir
        self.fijadas_cerradas = []

        if len(self.notas) >= MAX_NOTAS:
            nota = self.notas[-1]
            nota.mostrar()
            if nota.minimizada:
                nota.restaurar()
            for pestana in recuperadas:
                nota.nueva_pestana(pestana)
            nota.nueva_pestana()
            nota.avisar(f"Máximo {MAX_NOTAS} notas: se abrió una pestaña")
            return

        if recuperadas:
            datos["pestanas"] = recuperadas + [pestana_nueva()]
            datos["actual"] = len(recuperadas)
        nota = Nota(self, datos)
        self.notas.append(nota)
        nota.titulo.focus_force()

    def abrir_nota_guardada(self, nota_actual):
        # Abrir (en el menú ☰): abre un archivo .nota
        # Si la pestaña abierta está vacía, lo carga ahí; si no, lo abre en una pestaña nueva
        ventana_padre = nota_actual.ventana
        ruta = filedialog.askopenfilename(parent=ventana_padre, title="Abrir nota guardada",
                                          initialdir=self.carpeta_dialogo(),
                                          filetypes=TIPOS_ARCHIVO)
        if not ruta:
            return
        try:
            with open(ruta, "r", encoding="utf-8") as f:
                guardado = json.load(f)
            if not isinstance(guardado, dict):
                raise ValueError
        except (OSError, ValueError):  # ValueError también cubre un JSON dañado
            messagebox.showerror("Error", "No se pudo abrir ese archivo.", parent=ventana_padre)
            return
        self.recordar_carpeta(ruta)  # La próxima vez, Guardar y Abrir parten en esta carpeta

        # Si ese archivo ya está abierto en alguna pestaña, lleva a esa pestaña (así no se duplica)
        if self.ir_a_pestana_abierta(ruta):
            return
        # Si está en una pestaña fijada de una nota cerrada, la trae de vuelta con una nota nueva
        if any(self.mismo_archivo(p.get("ruta"), ruta)
               for estado in self.fijadas_cerradas for p in estado["pestanas"]):
            self.nueva_nota()
            self.ir_a_pestana_abierta(ruta)
            return

        if nota_actual.esta_vacia():
            nota_actual.cargar_contenido(guardado, ruta)
            return

        # Si no, se abre en una pestaña nueva de la misma nota
        # (con la ruta, así Guardar vuelve a guardar en el mismo archivo)
        nota_actual.nueva_pestana({**guardado, "ruta": ruta, "fijada": False})

    def mismo_archivo(self, ruta_a, ruta_b):
        # Devuelve True si las dos rutas son el mismo archivo
        if not ruta_a or not ruta_b:
            return False
        normalizar = lambda r: os.path.normcase(os.path.abspath(r))
        return normalizar(ruta_a) == normalizar(ruta_b)

    def ir_a_pestana_abierta(self, ruta):
        # Busca una pestaña que ya tenga abierto ese archivo y la muestra
        for nota in self.notas:
            nota.guardar_estado_pestana()  # Para que la pestaña abierta tenga su ruta al día
            for numero, pestana in enumerate(nota.pestanas):
                if self.mismo_archivo(pestana.get("ruta"), ruta):
                    nota.mostrar()
                    if nota.minimizada:
                        nota.restaurar()
                    nota.cambiar_pestana(numero)
                    nota.ventana.focus_force()
                    nota.avisar("Ya estaba abierta")
                    return True
        return False

    # -----------------------------------------------------------------
    # ATAJO Y AVISOS
    # -----------------------------------------------------------------

    def escuchar_atajo(self):
        # Registra los atajos en Windows y espera a que los presiones
        MOD_ALT, MOD_CONTROL, MOD_NOREPEAT = 0x0001, 0x0002, 0x4000
        WM_HOTKEY = 0x0312
        CAMBIAR_ATAJOS = 0x8001  # Mensaje propio: "se cambiaron los atajos en Configuración"
        user32 = ctypes.windll.user32
        # Guarda el número de este hilo, para que Configuración le pueda avisar
        self.hilo_atajo = ctypes.windll.kernel32.GetCurrentThreadId()
        avisos_atajos = {1: "nueva_nota", 2: "alternar_notas"}

        def registrar():
            # Quita los atajos anteriores y registra los que están en self.teclas
            for numero, aviso in avisos_atajos.items():
                user32.UnregisterHotKey(None, numero)
                letra = self.teclas[aviso]
                if not user32.RegisterHotKey(None, numero, MOD_CONTROL | MOD_ALT | MOD_NOREPEAT, ord(letra)):
                    self.avisos.put(f"atajo_ocupado:{letra}")

        registrar()
        mensaje = ctypes.wintypes.MSG()
        # GetMessageW espera (sin gastar procesador) hasta que llegue un mensaje de Windows
        while user32.GetMessageW(ctypes.byref(mensaje), None, 0, 0) != 0:
            if mensaje.message == WM_HOTKEY and mensaje.wParam in avisos_atajos:
                # wParam dice cuál de los atajos se presionó
                self.avisos.put(avisos_atajos[mensaje.wParam])
            elif mensaje.message == CAMBIAR_ATAJOS:
                registrar()

    def escuchar_otras_copias(self, servidor):
        # Si abres el .exe otra vez, esa segunda copia avisa aquí y se cierra
        # Así nunca quedan dos apps abiertas al mismo tiempo
        while True:
            try:
                conexion, _ = servidor.accept()
            except OSError:
                return
            with conexion:
                # Si la conexión no envía nada en 2 segundos, se descarta (así este hilo nunca se queda pegado)
                conexion.settimeout(2)
                try:
                    if conexion.recv(32) == b"nueva_nota":
                        self.avisos.put("nueva_nota")
                except OSError:
                    pass

    def revisar_avisos(self):
        # Cada 0,2 segundos revisa si llegó algún aviso y lo atiende
        while not self.avisos.empty():
            aviso = self.avisos.get()
            if aviso in self.acciones:
                self.acciones[aviso]()
            elif aviso.startswith("atajo_ocupado:"):
                letra = aviso.split(":")[1]
                messagebox.showwarning("Notas-adhesivas",
                                       f"El atajo Ctrl + Alt + {letra} ya lo usa otro programa.",
                                       parent=self.ventana_visible())
        self.raiz.after(200, self.revisar_avisos)

    # -----------------------------------------------------------------
    # PESTAÑAS FIJADAS (se guardan solas en ARCHIVO_FIJADAS, agrupadas por nota)
    # -----------------------------------------------------------------

    def cargar_fijadas(self):
        # Lee las notas con pestañas fijadas; si no hay archivo (o está dañado), no hay ninguna
        try:
            with open(ARCHIVO_FIJADAS, "r", encoding="utf-8") as f:
                fijadas = json.load(f)
            notas = [d for d in fijadas if isinstance(d, dict) and d.get("pestanas")]
        except (OSError, ValueError, TypeError):
            return []
        self.traer_imagenes(notas)

        # Descarta las pestañas repetidas (la misma pestaña guardada dos veces abriría dos notas iguales)
        vistas = set()
        sin_repetir = []
        for nota in notas:
            pestanas = []
            for pestana in nota["pestanas"]:
                clave = self.clave_pestana(pestana)
                if clave not in vistas:
                    vistas.add(clave)
                    pestanas.append(pestana)
            if pestanas:
                nota["pestanas"] = pestanas
                nota["actual"] = min(nota.get("actual", 0), len(pestanas) - 1)
                sin_repetir.append(nota)
        return sin_repetir

    def clave_pestana(self, pestana):
        # Devuelve algo que identifica a una pestaña, para reconocer si está repetida
        # Si se guardó en un archivo, la identifica su archivo; si no, su título y su texto
        if pestana.get("ruta"):
            return ("archivo", os.path.normcase(os.path.abspath(pestana["ruta"])))
        return ("contenido", pestana.get("titulo", ""), pestana.get("texto", ""))

    def guardar_fijadas(self):
        # Escribe en el archivo las pestañas fijadas de cada nota (solo si algo cambió desde la última vez)
        # Incluye también las de notas cerradas con ✕, para que vuelvan al abrir la app
        abiertas = [nota.estado() for nota in self.notas if nota.tiene_fijadas()]
        livianas = self.sacar_imagenes(abiertas + self.fijadas_cerradas)
        contenido = json.dumps(livianas, ensure_ascii=False, indent=2)
        if contenido == self.ultimo_guardado:
            return
        try:
            os.makedirs(os.path.dirname(ARCHIVO_FIJADAS), exist_ok=True)
            with open(ARCHIVO_FIJADAS, "w", encoding="utf-8") as f:
                f.write(contenido)
            self.ultimo_guardado = contenido
        except OSError:
            return
        self.limpiar_imagenes(livianas)

    def sacar_imagenes(self, notas):
        # Devuelve una copia de las notas donde cada imagen, en vez de ir completa, dice en qué archivo está
        copia = []
        for nota in notas:
            pestanas = [{**p, "imagenes": [self.imagen_a_archivo(i) for i in p.get("imagenes", [])]}
                        for p in nota.get("pestanas", [])]
            copia.append({**nota, "pestanas": pestanas})
        return copia

    def imagen_a_archivo(self, imagen):
        # Guarda la imagen en CARPETA_IMAGENES (si todavía no está) y devuelve sus datos con el nombre del archivo
        datos = imagen.get("png")
        if datos is None:
            return imagen  # Ya viene con su archivo
        nombre = self.archivos_imagen.get(datos)
        if nombre is None:
            nombre = hashlib.sha1(datos.encode("ascii")).hexdigest()[:20] + ".png"
            self.archivos_imagen[datos] = nombre
        ruta = os.path.join(CARPETA_IMAGENES, nombre)
        if not os.path.exists(ruta):
            try:
                os.makedirs(CARPETA_IMAGENES, exist_ok=True)
                with open(ruta, "wb") as f:
                    f.write(base64.b64decode(datos))
            except OSError:
                return imagen  # No se pudo escribir el archivo: la imagen va completa (como antes)
        sin_datos = {clave: valor for clave, valor in imagen.items() if clave != "png"}
        return {**sin_datos, "archivo": nombre}

    def traer_imagenes(self, notas):
        # Al abrir la app: vuelve a poner cada imagen leyendo su archivo de CARPETA_IMAGENES
        for nota in notas:
            for pestana in nota["pestanas"]:
                if not isinstance(pestana, dict):
                    continue
                completas = []
                for imagen in pestana.get("imagenes", []):
                    if isinstance(imagen, dict) and "archivo" in imagen and "png" not in imagen:
                        try:
                            with open(os.path.join(CARPETA_IMAGENES, imagen["archivo"]), "rb") as f:
                                imagen = {**imagen, "png": base64.b64encode(f.read()).decode("ascii")}
                        except (OSError, TypeError):
                            continue  # Su archivo ya no está: esa imagen se pierde, el resto se carga
                    completas.append(imagen)
                pestana["imagenes"] = completas

    def limpiar_imagenes(self, notas):
        # Borra de CARPETA_IMAGENES las imágenes que ya no usa ninguna pestaña fijada
        usadas = {i["archivo"] for nota in notas for p in nota["pestanas"]
                  for i in p.get("imagenes", []) if "archivo" in i}
        try:
            sobrantes = [f for f in os.listdir(CARPETA_IMAGENES) if f.endswith(".png") and f not in usadas]
        except OSError:
            return
        for nombre in sobrantes:
            try:
                os.remove(os.path.join(CARPETA_IMAGENES, nombre))
            except OSError:
                pass

    def revisar_fijadas(self):
        # Cada 2 segundos guarda las pestañas fijadas (así nunca se pierde lo que escribes en ellas)
        self.guardar_fijadas()
        self.raiz.after(2000, self.revisar_fijadas)

    # -----------------------------------------------------------------
    # CONFIGURACIÓN (la ventana para cambiar los atajos de teclado)
    # -----------------------------------------------------------------

    def cargar_configuracion(self):
        # Lee los atajos guardados; si no hay archivo (o está dañado), usa los de por defecto
        teclas = {"nueva_nota": TECLA_RAPIDA, "alternar_notas": TECLA_OCULTAR}
        try:
            with open(ARCHIVO_CONFIG, "r", encoding="utf-8") as f:
                guardado = json.load(f)
            for aviso in teclas:
                if guardado.get(aviso) in TECLAS_PERMITIDAS:
                    teclas[aviso] = guardado[aviso]
        except (OSError, ValueError, AttributeError):
            pass  # Si no se pudo, lo vuelve a intentar en la próxima revisión
        return teclas

    def guardar_configuracion(self, avisar_error=True):
        # Guarda los atajos elegidos (y la última carpeta usada) para la próxima vez que se abra la app
        try:
            os.makedirs(os.path.dirname(ARCHIVO_CONFIG), exist_ok=True)
            with open(ARCHIVO_CONFIG, "w", encoding="utf-8") as f:
                json.dump({**self.teclas, "ultima_carpeta": self.ultima_carpeta}, f, indent=2, ensure_ascii=False)
        except OSError:
            if avisar_error:
                messagebox.showerror("Error", "No se pudo guardar la configuración.")

    def leer_ultima_carpeta(self):
        # Lee la última carpeta donde se abrió o guardó una nota (None si nunca se ha hecho)
        try:
            with open(ARCHIVO_CONFIG, "r", encoding="utf-8") as f:
                carpeta = json.load(f).get("ultima_carpeta")
            return carpeta if isinstance(carpeta, str) else None
        except (OSError, ValueError, AttributeError):
            return None

    def carpeta_dialogo(self):
        # Carpeta donde parten Guardar y Abrir: la última que usaste
        # La primera vez (o si esa carpeta ya no existe) es Documentos\Notas
        if self.ultima_carpeta and os.path.isdir(self.ultima_carpeta):
            return self.ultima_carpeta
        return carpeta_notas()

    def recordar_carpeta(self, ruta):
        # Anota la carpeta del archivo que se abrió o guardó, para que Guardar y Abrir partan ahí la próxima vez
        carpeta = os.path.dirname(os.path.abspath(ruta))
        if carpeta != self.ultima_carpeta:
            self.ultima_carpeta = carpeta
            self.guardar_configuracion(avisar_error=False)  # Si falla, no molesta: solo no se recuerda

    def abrir_configuracion(self, ventana_padre):
        # ☰ → Configuración: abre una ventana para elegir la letra de cada atajo
        if self.ventana_config and self.ventana_config.winfo_exists():
            self.ventana_config.lift()
            self.ventana_config.focus_force()
            return

        ventana = tk.Toplevel(self.raiz)
        self.ventana_config = ventana
        ventana.title("Configuración")
        ventana.resizable(False, False)
        ventana.attributes("-topmost", True)  # Encima de las notas
        ventana.config(padx=16, pady=12)
        ventana.geometry(f"+{ventana_padre.winfo_rootx() + 20}+{ventana_padre.winfo_rooty() + 40}")

        tk.Label(ventana, text="Atajos de teclado", font=("Segoe UI", 11, "bold")).grid(
            row=0, column=0, columnspan=3, sticky="w", pady=(0, 8))

        listas = {}
        filas = (("nueva_nota", "Nueva nota:"), ("alternar_notas", "Ocultar / mostrar notas:"))
        for fila, (aviso, texto) in enumerate(filas, start=1):
            tk.Label(ventana, text=texto, font=("Segoe UI", 10)).grid(row=fila, column=0, sticky="w", pady=3)
            tk.Label(ventana, text="Ctrl + Alt +", font=("Segoe UI", 10)).grid(row=fila, column=1, padx=(10, 4))
            lista = ttk.Combobox(ventana, values=TECLAS_PERMITIDAS, width=4, state="readonly")
            lista.config(postcommand=lambda l=lista: lista_encima(l))  # Su lista aparece encima de las notas
            lista.set(self.teclas[aviso])
            lista.grid(row=fila, column=2, sticky="w")
            listas[aviso] = lista

        botones = tk.Frame(ventana)
        botones.grid(row=3, column=0, columnspan=3, sticky="e", pady=(12, 0))

        def por_defecto():
            # Vuelve a poner N y B en las listas (se aplican al apretar Guardar)
            listas["nueva_nota"].set(TECLA_RAPIDA)
            listas["alternar_notas"].set(TECLA_OCULTAR)

        def guardar():
            nuevas = {aviso: lista.get() for aviso, lista in listas.items()}
            if nuevas["nueva_nota"] == nuevas["alternar_notas"]:
                messagebox.showerror("Configuración", "Los dos atajos no pueden usar la misma letra.",
                                     parent=ventana)
                return
            self.aplicar_configuracion(nuevas)
            ventana.destroy()

        ttk.Button(botones, text="Por defecto", command=por_defecto).pack(side="left", padx=(0, 16))
        ttk.Button(botones, text="Cancelar", command=ventana.destroy).pack(side="left", padx=(0, 6))
        ttk.Button(botones, text="Guardar", command=guardar).pack(side="left")
        ventana.bind("<Escape>", lambda e: ventana.destroy())
        ventana.focus_force()

    def aplicar_configuracion(self, nuevas):
        # Usa los atajos nuevos desde ya y los guarda para la próxima vez
        self.teclas.update(nuevas)
        self.guardar_configuracion()
        if self.hilo_atajo:
            # 0x8001 es el mensaje CAMBIAR_ATAJOS que espera escuchar_atajo
            ctypes.windll.user32.PostThreadMessageW(self.hilo_atajo, 0x8001, 0, 0)

    # -----------------------------------------------------------------
    # ÍCONOS OCULTOS (el ícono junto al reloj de Windows)
    # -----------------------------------------------------------------

    def crear_icono_bandeja(self):
        # Crea el ícono con su menú de clic derecho
        menu = pystray.Menu(
            # default=True: también se ejecuta al hacer doble clic en el ícono
            pystray.MenuItem("Mostrar notas", lambda: self.avisos.put("mostrar_notas"), default=True),
            pystray.MenuItem("Nueva nota", lambda: self.avisos.put("nueva_nota")),
            pystray.MenuItem("Ocultar notas", lambda: self.avisos.put("ocultar_notas")),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Salir", lambda: self.avisos.put("salir")),
        )
        self.icono = pystray.Icon("Notas-adhesivas", imagen_icono(), "Notas-adhesivas", menu)
        self.icono.run_detached()

    def mostrar_notas(self):
        # Trae al frente todas las notas (muestra las ocultas y abre las minimizadas)
        # Si no hay ninguna abierta, crea una nueva
        if not self.notas:
            self.nueva_nota()
            return
        for nota in self.notas:
            if nota.minimizada:
                nota.restaurar()
        self.mostrar_todas()

    def alternar_notas(self):
        # Ctrl + Alt + B: si hay alguna nota a la vista, oculta todas
        if any(not nota.oculta for nota in self.notas):
            self.ocultar_todas()
        else:
            self.mostrar_todas()

    def mostrar_todas(self):
        # Muestra todas las notas ocultas (salen de la manija y bajan a su lugar); la última queda lista para escribir
        # El punto se guarda antes, porque la manija desaparece apenas se muestra la última nota oculta
        punto = self.punto_manija
        for nota in self.notas:
            nota.mostrar(desde=punto)
        if self.notas:
            self.notas[-1].ventana.focus_force()

    def minimizar_nota(self, nota):
        # El botón — de una nota: solo esa nota sube a la manija (las demás se quedan donde están)
        self.crear_manija()
        nota.ocultar(hacia=self.punto_manija)
        self.actualizar_manija()

    def ocultar_todas(self):
        # Oculta todas las notas (sin borrar nada): se encogen y suben hasta la manija de arriba
        if not self.notas:
            return
        self.crear_manija()
        for nota in self.notas:
            if not nota.oculta:
                nota.ocultar(hacia=self.punto_manija)
        self.actualizar_manija()

    # -----------------------------------------------------------------
    # ANIMACIÓN DE LAS NOTAS (un solo reloj mueve todas las notas a la vez)
    # -----------------------------------------------------------------

    def animar_nota(self, nota, hasta, al_terminar=None):
        # Suma una nota a la animación: va desde donde está (nota.geom_actual) hasta "hasta" = (x, y, opacidad)
        self.animaciones[nota] = (nota.geom_actual, hasta, time.perf_counter(), al_terminar)
        if not self.animacion_notas:
            self.paso_animacion()

    def detener_animacion(self, nota):
        # Saca una nota de la animación (queda donde iba)
        self.animaciones.pop(nota, None)

    def paso_animacion(self):
        # Un cuadro de la animación: mueve TODAS las notas que se están animando, según el tiempo que pasó
        self.animacion_notas = None
        ahora = time.perf_counter()
        terminadas = []
        for nota, (desde, hasta, inicio, al_terminar) in list(self.animaciones.items()):
            if not nota.ventana.winfo_exists():
                self.animaciones.pop(nota, None)
                continue
            avance = min(1.0, (ahora - inicio) / DURACION_OCULTAR)
            curva = 1 - (1 - avance) ** 3
            nota.geom_actual = tuple(a + (b - a) * curva for a, b in zip(desde, hasta))
            x, y, alfa = nota.geom_actual
            nota.ventana.geometry(f"+{round(x)}+{round(y)}")
            nota.ventana.attributes("-alpha", alfa)
            if avance >= 1:
                terminadas.append((nota, al_terminar))
        for nota, al_terminar in terminadas:
            self.animaciones.pop(nota, None)
            if al_terminar:
                al_terminar()
        if self.animaciones:
            self.animacion_notas = self.raiz.after(10, self.paso_animacion)

    # -----------------------------------------------------------------
    # MANIJA (la barrita de arriba de la pantalla donde quedan las notas ocultas)
    # -----------------------------------------------------------------

    def crear_manija(self):
        # Crea la manija (si no existe): baja deslizándose desde el borde de arriba de la pantalla
        if self.manija:
            return
        izquierda, arriba, derecha, _ = area_de_trabajo(self.raiz, self.raiz.winfo_screenwidth() // 2, 0)
        self.manija_centro = (izquierda + derecha) // 2
        self.manija_arriba = arriba + 6

        self.manija = tk.Toplevel(self.raiz)
        self.manija.overrideredirect(True)
        self.manija.attributes("-topmost", True)
        barra = oscurecer(COLORES[0])
        self.etiqueta_manija = tk.Label(self.manija, text=self.texto_manija(len(self.notas)), bg=barra,
                                        fg=COLOR_TEXTO_BARRA, font=("Segoe UI", 10, "bold"),
                                        padx=16, pady=5, cursor="hand2")
        self.etiqueta_manija.pack()
        self.etiqueta_manija.bind("<Button-1>", lambda e: self.mostrar_todas())
        self.etiqueta_manija.bind("<Enter>", lambda e: self.etiqueta_manija.config(bg=COLORES[0]))
        self.etiqueta_manija.bind("<Leave>", lambda e: self.etiqueta_manija.config(bg=barra))

        self.manija.update_idletasks()
        inicio = arriba - self.manija.winfo_reqheight()
        self.colocar_manija(inicio)
        redondear_esquinas(self.manija)

        def bajar(numero, pasos=10):
            self.bajada_manija = None
            if not self.manija:
                return
            avance = 1 - (1 - numero / pasos) ** 3
            self.colocar_manija(round(inicio + (self.manija_arriba - inicio) * avance))
            if numero < pasos:
                self.bajada_manija = self.manija.after(15, bajar, numero + 1)

        bajar(1)

    def colocar_manija(self, y):
        # Pone la manija centrada a la altura "y", y anota su centro (adonde vuelan las notas)
        self.manija.update_idletasks()
        ancho, alto = self.manija.winfo_reqwidth(), self.manija.winfo_reqheight()
        self.manija.geometry(f"+{self.manija_centro - ancho // 2}+{y}")
        self.manija_y = y
        self.punto_manija = (self.manija_centro, self.manija_arriba + alto // 2)

    def texto_manija(self, cantidad):
        # "📝  1 nota" o "📝  3 notas"
        return f"📝  {cantidad} nota" + ("" if cantidad == 1 else "s")

    def actualizar_manija(self):
        # Pone en la manija cuántas notas hay ocultas; si ya no queda ninguna oculta, la quita
        if not self.manija:
            return
        ocultas = sum(1 for nota in self.notas if nota.oculta)
        if not ocultas:
            self.quitar_manija()
            return
        self.etiqueta_manija.config(text=self.texto_manija(ocultas))
        self.colocar_manija(self.manija_y)

    def quitar_manija(self):
        # Quita la manija de la pantalla
        if not self.manija:
            return
        if self.bajada_manija:
            self.manija.after_cancel(self.bajada_manija)
            self.bajada_manija = None
        self.manija.destroy()
        self.manija = None
        self.punto_manija = None

    # -----------------------------------------------------------------
    # ABRIR Y CERRAR
    # -----------------------------------------------------------------

    def ventana_visible(self):
        # Devuelve una nota a la vista, para que las preguntas aparezcan encima de ella
        # (si no, podrían quedar escondidas detrás de las notas, que siempre están encima)
        return next((nota.ventana for nota in self.notas if not nota.oculta), None)

    def confirmar_salir(self, ventana_padre=None):
        # "Salir" (del menú de la nota o del ícono): si alguna nota tiene contenido, pregunta antes de cerrar
        if any(nota.tiene_contenido_sin_fijar() for nota in self.notas):
            # Desde el ícono no llega una nota: se usa cualquiera que esté a la vista
            ventana_padre = ventana_padre or self.ventana_visible()
            if not messagebox.askyesno("Notas-adhesivas",
                                       "¿Salir de Notas-adhesivas?\nLo que no guardaste con Guardar (en el menú ☰) se perderá.",
                                       parent=ventana_padre):
                return
        self.salir()

    def salir(self):
        # Cierra el programa del todo (y quita el ícono de la barra de íconos ocultos)
        self.guardar_fijadas()
        self.icono.stop()
        self.raiz.destroy()

    def iniciar(self):
        # Deja el programa abierto, esperando clics y teclas
        self.raiz.mainloop()


# =====================================================================
#  PUNTO DE PARTIDA
#  Esto solo se ejecuta cuando abres este archivo directamente
# =====================================================================
if __name__ == "__main__":
    # Intenta "reservar" el puerto interno: si ya está ocupado, la app ya está abierta
    servidor = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    servidor.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
    try:
        servidor.bind(("127.0.0.1", PUERTO_INTERNO))  # 127.0.0.1 = solo este PC, nada de internet
        servidor.listen()
    except OSError:
        # Ya hay una copia abierta: le pide una nota nueva y esta copia se cierra
        try:
            with socket.create_connection(("127.0.0.1", PUERTO_INTERNO), timeout=2) as conexion:
                conexion.sendall(b"nueva_nota")
        except OSError:
            pass
        sys.exit()

    App(servidor).iniciar()
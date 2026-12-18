import base64
import ctypes
import ctypes.wintypes
import hashlib
import io
import json
import os
import queue
import re
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import webbrowser
from functools import lru_cache
from types import SimpleNamespace

import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter import font as tkfont

import pystray
from PIL import Image, ImageDraw, ImageGrab, ImageTk


COLORES = ["#fff475", "#ccff90", "#a7ffeb", "#aecbfa", "#f8bbd0", "#ffd180", "#e6c9a8",
           "#fff8b8", "#c5e1a5", "#cbf0f8", "#d7aefb", "#fdcfe8", "#ffab91", "#e8eaed",
           "#fdf6e3", "#fff1d6", "#ede7d3", "#fbe7c6", "#eef3e2", "#dcebf7", "#f3e8f5",
           "#2a2b30", "#1e2a3d", "#1f2e24", "#3a2530", "#2c2f4a", "#3a3020", "#402826",
           "#203038", "#2f2433", "#1e3330", "#383838", "#4a3424", "#183c4c", "#4a1f2e"]
COLORES_POR_FILA = 7
DIAMETRO_COLOR = 20
SEPARACION_COLORES = 5
DIAMETRO_PUNTO = 9
SUPERMUESTREO = 4

LUMINOSIDAD_OSCURO = 0.45

COLORES_PALETA = ("#e5534b", "#f4b400", "#3fa34d", "#4a86e8")

COLOR_FIJADA = "#d9534f"
COLOR_SIN_FIJAR = "#8a8a8a"
COLOR_TEXTO_BARRA = "#333333"
COLOR_CERRAR = "#e81123"
COLOR_LINK = "#1d4f91"
COLOR_SELECCION_IMAGEN = "#4a86e8"
COLOR_TITULO = "#222"
COLOR_AVISO = "#888"
COLOR_TEXTO_OSCURO = "#e8e8ec"
COLOR_LINK_OSCURO = "#8ab4f8"
COLOR_BOTON_FUERTE = "#ffffff"

COLOR_CARTEL = "#2b2b30"
COLOR_TEXTO_CARTEL = "#f3f3f3"

COLOR_MANIJA = "#2b2b30"
COLOR_MANIJA_ENCIMA = "#3c3c44"
COLOR_TEXTO_MANIJA = "#f0f0f2"


AVISO_TITULO = "Escribe un título..."
AVISO_TEXTO = "Escribe aquí…"
SIN_TITULO = "Sin título"

FUENTE_UI = "Segoe UI"
FUENTE_POR_DEFECTO = "Segoe UI"
TAMANO_POR_DEFECTO = 11
TAMANOS = [8, 9, 10, 11, 12, 14, 16, 18, 20, 24, 28, 32, 36]
TAMANO_MINIMO, TAMANO_MAXIMO = 6, 72

PREFIJO_LETRA = "letra|"

LARGO_NOMBRE_PESTANA = 14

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
    "abrir": ("\ue838", "📂"),
    "guardar": ("\ue74e", "💾"),
    "imagen": ("\ue91b", "🖼"),
    "configuracion": ("\ue713", "⚙"),
    "salir": ("\ue7e8", "⏻"),
    "deshacer": ("\ue7a7", "↶"),
    "rehacer": ("\ue7a6", "↷"),
    "cortar": ("\ue8c6", "✂"),
    "copiar": ("\ue8c8", "⧉"),
    "pegar": ("\ue77f", "📋"),
    "eliminar": ("\ue74d", "🗑"),
    "seleccionar": ("\ue8b3", "▣"),
}
FUENTES_ICONOS = ("Segoe Fluent Icons", "Segoe MDL2 Assets")

PATRON_LINK = re.compile(r"(https?://\S+|www\.\S+)")
SIGNOS_FINAL_LINK = ".,;:!?)"
PATRON_NOMBRE_INVALIDO = re.compile(r'[<>:"/\\|?*]')


MAX_NOTAS = 4

ANCHO_NOTA, ALTO_NOTA = 360, 240
ANCHO_MINIMO, ALTO_MINIMO = 180, 150
POSICION_INICIAL = 150
SEPARACION_NOTAS = 30

DURACION_OCULTAR = 0.22
PASOS_ENROLLAR = 12
PASOS_MANIJA = 10
MS_POR_PASO = 15
MS_ANIMACION_NOTAS = 10

ESPERA_AYUDA = 600
ESPERA_LINKS = 300
ESPERA_REDIBUJO = 50
DURACION_AVISO = 1500
PASOS_DESVANECER = 12
ESPERA_CERRAR_MENU = 100
ESPERA_LISTA_MANIJA = 250
INTERVALO_AVISOS = 200
INTERVALO_FIJADAS = 2000


TIPOS_IMAGEN = [("Imágenes", "*.png *.jpg *.jpeg *.gif *.bmp"), ("Todos los archivos", "*.*")]
IMAGEN_MAXIMA = 1600
ANCHO_IMAGEN_MINIMO, ANCHO_IMAGEN_MAXIMO = 40, 3000

_FILTROS = getattr(Image, "Resampling", Image)
FILTRO_RAPIDO = _FILTROS.BILINEAR
FILTRO_BUENO = _FILTROS.LANCZOS


EXTENSION = ".nota"
TIPOS_ARCHIVO = [("Nota adhesiva", "*.nota"), ("Todos los archivos", "*.*")]

CARPETA_DATOS = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "Notas-adhesivas")
ARCHIVO_CONFIG = os.path.join(CARPETA_DATOS, "config.json")
ARCHIVO_FIJADAS = os.path.join(CARPETA_DATOS, "fijadas.json")
CARPETA_IMAGENES = os.path.join(CARPETA_DATOS, "imagenes")

CARPETA_NOTAS = "Notas"
ARCHIVO_ICONO = "icono.ico"
NOMBRE_APP = "Notas-adhesivas"

VERSION = "1.6"
URL_ULTIMA_VERSION = "https://api.github.com/repos/Alonozxd/Notas-adhesivas/releases/latest"
ESPERA_ACTUALIZACION = 5000
REINTENTO_AVISO = 60000
PARAMETROS_INSTALADOR = ["/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"]


TECLA_RAPIDA = "N"
TECLA_OCULTAR = "B"
TECLAS_PERMITIDAS = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")

TECLAS_NAVEGACION = frozenset(("Left", "Right", "Up", "Down", "Home", "End", "Prior", "Next"))


HOST_INTERNO = "127.0.0.1"
PUERTO_INTERNO = 47231
MENSAJE_NUEVA_NOTA = b"nueva_nota"


CF_UNICODETEXT = 13
GMEM_MOVEABLE = 0x0002
MONITOR_DEFAULTTONEAREST = 2
DWMWA_WINDOW_CORNER_PREFERENCE = 33
DWMWCP_ROUND = 2
MOD_ALT, MOD_CONTROL, MOD_NOREPEAT = 0x0001, 0x0002, 0x4000
WM_HOTKEY = 0x0312
WM_CAMBIAR_ATAJOS = 0x8001
ESTADO_CONTROL, ESTADO_ALT = 0x4, 0x20000

GUID_DOCUMENTOS = (0xFDD39AD0, 0x238F, 0x46AF, (0xAD, 0xB4, 0x6C, 0x85, 0x48, 0x03, 0x69, 0xC7))


@lru_cache(maxsize=None)
def win32():
    try:
        user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
        shell32, ole32 = ctypes.windll.shell32, ctypes.windll.ole32
    except (AttributeError, OSError):
        return None
    try:
        dwmapi = ctypes.windll.dwmapi
    except OSError:
        dwmapi = None

    puntero, w = ctypes.c_void_p, ctypes.wintypes
    user32.OpenClipboard.argtypes = [puntero]
    user32.GetClipboardData.restype = puntero
    user32.SetClipboardData.argtypes = [w.UINT, puntero]
    user32.SetClipboardData.restype = puntero
    kernel32.GlobalAlloc.restype = puntero
    kernel32.GlobalLock.argtypes = [puntero]
    kernel32.GlobalLock.restype = puntero
    kernel32.GlobalUnlock.argtypes = [puntero]
    kernel32.GlobalFree.argtypes = [puntero]
    user32.MonitorFromPoint.argtypes = [w.POINT, w.DWORD]
    user32.MonitorFromPoint.restype = puntero
    user32.GetMonitorInfoW.argtypes = [puntero, ctypes.POINTER(InfoPantalla)]
    user32.GetParent.argtypes = [puntero]
    user32.GetParent.restype = puntero
    if dwmapi:
        dwmapi.DwmSetWindowAttribute.argtypes = [puntero, w.DWORD, puntero, w.DWORD]
    return SimpleNamespace(user32=user32, kernel32=kernel32, shell32=shell32, ole32=ole32, dwmapi=dwmapi)


def carpeta_documentos():
    w = win32()
    if w:
        a, b, c, d = GUID_DOCUMENTOS
        documentos = GUID(a, b, c, (ctypes.c_ubyte * 8)(*d))
        ruta = ctypes.c_wchar_p()
        try:
            if w.shell32.SHGetKnownFolderPath(ctypes.byref(documentos), 0, None, ctypes.byref(ruta)) == 0:
                try:
                    return ruta.value
                finally:
                    w.ole32.CoTaskMemFree(ruta)
        except OSError:
            pass
    return os.path.join(os.path.expanduser("~"), "Documents")


def carpeta_notas():
    documentos = carpeta_documentos()
    ruta = os.path.join(documentos, CARPETA_NOTAS)
    try:
        os.makedirs(ruta, exist_ok=True)
        return ruta
    except OSError:
        return documentos


def area_de_trabajo(ventana, x, y):
    w = win32()
    if w:
        try:
            pantalla = w.user32.MonitorFromPoint(ctypes.wintypes.POINT(x, y), MONITOR_DEFAULTTONEAREST)
            info = InfoPantalla(cbSize=ctypes.sizeof(InfoPantalla))
            if w.user32.GetMonitorInfoW(pantalla, ctypes.byref(info)):
                area = info.rcWork
                return area.left, area.top, area.right, area.bottom
        except OSError:
            pass
    return 0, 0, ventana.winfo_screenwidth(), ventana.winfo_screenheight()


def redondear_esquinas(ventana):
    w = win32()
    if not w or not w.dwmapi:
        return
    try:
        ventana.update_idletasks()
        hwnd = w.user32.GetParent(ventana.winfo_id())
        redondas = ctypes.c_int(DWMWCP_ROUND)
        w.dwmapi.DwmSetWindowAttribute(hwnd, DWMWA_WINDOW_CORNER_PREFERENCE,
                                       ctypes.byref(redondas), ctypes.sizeof(redondas))
    except (OSError, tk.TclError):
        pass


def ruta_recurso(nombre):
    carpeta = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(carpeta, nombre)


def lista_encima(lista):
    desplegable = lista.tk.call("ttk::combobox::PopdownWindow", lista)
    lista.tk.call("wm", "attributes", desplegable, "-topmost", 1)


def abrir_portapapeles(user32, hwnd):
    for _ in range(10):
        if user32.OpenClipboard(hwnd):
            return True
        time.sleep(0.02)
    return False


def leer_portapapeles():
    w = win32()
    if not w or not abrir_portapapeles(w.user32, None):
        return None
    try:
        datos = w.user32.GetClipboardData(CF_UNICODETEXT)
        if not datos:
            return None
        puntero = w.kernel32.GlobalLock(datos)
        if not puntero:
            return None
        try:
            return ctypes.wstring_at(puntero)
        finally:
            w.kernel32.GlobalUnlock(datos)
    finally:
        w.user32.CloseClipboard()


def escribir_portapapeles(texto, ventana):
    w = win32()
    if not w:
        return False
    datos = texto.encode("utf-16-le") + b"\0\0"
    memoria = w.kernel32.GlobalAlloc(GMEM_MOVEABLE, len(datos))
    if not memoria:
        return False
    puntero = w.kernel32.GlobalLock(memoria)
    if not puntero:
        w.kernel32.GlobalFree(memoria)
        return False
    ctypes.memmove(puntero, datos, len(datos))
    w.kernel32.GlobalUnlock(memoria)
    if not abrir_portapapeles(w.user32, ventana.winfo_id()):
        w.kernel32.GlobalFree(memoria)
        return False
    try:
        w.user32.EmptyClipboard()
        if not w.user32.SetClipboardData(CF_UNICODETEXT, memoria):
            w.kernel32.GlobalFree(memoria)
            return False
        return True
    finally:
        w.user32.CloseClipboard()


@lru_cache(maxsize=256)
def oscurecer(color_hex, factor=0.85):
    r, g, b = (int(int(color_hex[i:i + 2], 16) * factor) for i in (1, 3, 5))
    return f"#{r:02x}{g:02x}{b:02x}"


def a_rgb(color_hex):
    return tuple(int(color_hex[i:i + 2], 16) for i in (1, 3, 5))


@lru_cache(maxsize=256)
def mezclar(color_a, color_b, cuanto_b):
    r, g, b = (round(a + (b - a) * cuanto_b) for a, b in zip(a_rgb(color_a), a_rgb(color_b)))
    return f"#{r:02x}{g:02x}{b:02x}"


def aclarar(color_hex, cuanto):
    return mezclar(color_hex, "#ffffff", cuanto)


@lru_cache(maxsize=64)
def es_oscuro(color_hex):
    r, g, b = a_rgb(color_hex)
    return (0.299 * r + 0.587 * g + 0.114 * b) / 255 < LUMINOSIDAD_OSCURO


@lru_cache(maxsize=64)
def tema(color):
    if es_oscuro(color):
        return SimpleNamespace(
            oscuro=True,
            columna=oscurecer(color, 0.78),
            linea_columna=oscurecer(color, 0.55),
            linea_titulo=aclarar(color, 0.12),
            texto=COLOR_TEXTO_OSCURO,
            iconos=COLOR_TEXTO_OSCURO,
            gris="#8e8e96",
            seleccion=aclarar(color, 0.28),
            link=COLOR_LINK_OSCURO,
            encima_barra=aclarar(color, 0.12),
            tinta=COLOR_TEXTO_OSCURO,
            apagada=aclarar(color, 0.5),
            x_pestana="#b8b8c0",
            esquina=aclarar(color, 0.35),
            fondo_menu=aclarar(color, 0.07),
            borde_menu=aclarar(color, 0.25),
            linea_menu=aclarar(color, 0.18),
            encima_menu=aclarar(color, 0.2),
            desactivado="#5e5e66",
            franja=aclarar(color, 0.1),
            encima_franja=aclarar(color, 0.2),
            boton_fuerte=aclarar(color, 0.32),
            encima_boton_fuerte=aclarar(color, 0.42),
        )
    return SimpleNamespace(
        oscuro=False,
        columna=oscurecer(color, 0.9),
        linea_columna=oscurecer(color, 0.78),
        linea_titulo=oscurecer(color, 0.9),
        texto=COLOR_TITULO,
        iconos=COLOR_TEXTO_BARRA,
        gris=COLOR_AVISO,
        seleccion=oscurecer(color, 0.8),
        link=COLOR_LINK,
        encima_barra=oscurecer(color),
        tinta=oscurecer(color, 0.35),
        apagada=oscurecer(color, 0.5),
        x_pestana="#555",
        esquina=oscurecer(color, 0.7),
        fondo_menu=aclarar(color, 0.85),
        borde_menu=oscurecer(color),
        linea_menu=oscurecer(aclarar(color, 0.85), 0.88),
        encima_menu=color,
        desactivado="#b4b4b4",
        franja=oscurecer(color),
        encima_franja=oscurecer(color, 0.78),
        boton_fuerte=oscurecer(color, 0.42),
        encima_boton_fuerte=oscurecer(color, 0.34),
    )


@lru_cache(maxsize=128)
def imagen_circulo(color, diametro, marcado=False, resaltado=False):
    lado = diametro * SUPERMUESTREO
    imagen = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    dibujo = ImageDraw.Draw(imagen)
    oscuro = es_oscuro(color)
    borde = aclarar(color, 0.45) if oscuro else oscurecer(color, 0.75)
    grosor = SUPERMUESTREO * (2 if resaltado else 1)
    dibujo.ellipse((0, 0, lado - 1, lado - 1), fill=borde)
    dibujo.ellipse((grosor, grosor, lado - 1 - grosor, lado - 1 - grosor), fill=color)
    if marcado:
        puntos = [(lado * 0.28, lado * 0.52), (lado * 0.44, lado * 0.68), (lado * 0.74, lado * 0.36)]
        dibujo.line(puntos, fill="#ffffff" if oscuro else "#333333", width=round(lado * 0.1), joint="curve")
    return imagen.resize((diametro, diametro), FILTRO_BUENO)


def dentro_de(widget, contenedor):
    ruta, base = str(widget), str(contenedor)
    return ruta == base or ruta.startswith(base + ".")


def numero_version(texto):
    numeros = [int(n) for n in re.findall(r"\d+", texto)][:4]
    return tuple(numeros + [0] * (4 - len(numeros)))


def acortar(texto, largo):
    return texto if len(texto) <= largo else texto[:largo - 1] + "…"


def curva_suave(avance):
    return 1 - (1 - avance) ** 3


def texto_manija(cantidad):
    return f"{cantidad} nota" + ("" if cantidad == 1 else "s")


def nombre_de_archivo(titulo):
    return PATRON_NOMBRE_INVALIDO.sub("", titulo).strip() or "nota"


def nombre_letra(fuente, tamano):
    return f"{PREFIJO_LETRA}{fuente}|{int(tamano)}"


def letra_en_nombre(nombre):
    fuente, tamano = nombre[len(PREFIJO_LETRA):].rsplit("|", 1)
    return fuente, int(tamano)


def pestana_nueva(datos=None):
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


def pestana_tiene_contenido(pestana):
    return bool(pestana["titulo"].strip() or pestana["texto"].strip() or pestana.get("imagenes"))


def normalizar_ruta(ruta):
    return os.path.normcase(os.path.abspath(ruta))


def mismo_archivo(ruta_a, ruta_b):
    return bool(ruta_a and ruta_b) and normalizar_ruta(ruta_a) == normalizar_ruta(ruta_b)


def clave_pestana(pestana):
    if pestana.get("ruta"):
        return ("archivo", normalizar_ruta(pestana["ruta"]))
    return ("contenido", pestana.get("titulo", ""), pestana.get("texto", ""))


def leer_json(ruta):
    try:
        with open(ruta, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def escribir_seguro(ruta, contenido):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    temporal = ruta + ".tmp"
    with open(temporal, "w", encoding="utf-8") as f:
        f.write(contenido)
    os.replace(temporal, ruta)


def imagen_icono():
    try:
        return Image.open(ruta_recurso(ARCHIVO_ICONO))
    except OSError:
        imagen = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        dibujo = ImageDraw.Draw(imagen)
        dibujo.rounded_rectangle((6, 6, 58, 58), radius=8, fill=COLORES[0])
        dibujo.rectangle((6, 6, 58, 18), fill=oscurecer(COLORES[0]))
        return imagen


def abrir_imagen(ruta):
    imagen = Image.open(ruta)
    imagen.load()
    return imagen


def imagen_a_texto(imagen):
    buffer = io.BytesIO()
    imagen.save(buffer, "PNG")
    return base64.b64encode(buffer.getvalue()).decode("ascii")


def texto_a_imagen(datos):
    imagen = Image.open(io.BytesIO(base64.b64decode(datos)))
    imagen.load()
    return imagen


def preparar_imagen(imagen):
    if imagen.mode not in ("RGB", "RGBA"):
        imagen = imagen.convert("RGBA")
    imagen.thumbnail((IMAGEN_MAXIMA, IMAGEN_MAXIMA))
    return imagen


class GUID(ctypes.Structure):
    _fields_ = [("a", ctypes.c_uint32), ("b", ctypes.c_uint16), ("c", ctypes.c_uint16),
                ("d", ctypes.c_ubyte * 8)]


class InfoPantalla(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.wintypes.DWORD), ("rcMonitor", ctypes.wintypes.RECT),
                ("rcWork", ctypes.wintypes.RECT), ("dwFlags", ctypes.wintypes.DWORD)]


class Ayuda:
    def __init__(self, widget, texto):
        self.widget = widget
        self.texto = texto
        self.espera = None
        self.cartel = None
        widget.bind("<Enter>", self.programar, add="+")
        widget.bind("<Leave>", self.esconder, add="+")
        widget.bind("<ButtonPress>", self.esconder, add="+")
        widget.bind("<Destroy>", self.esconder, add="+")

    def programar(self, evento=None):
        self.esconder()
        self.espera = self.widget.after(ESPERA_AYUDA, self.mostrar)

    def mostrar(self):
        self.espera = None
        if not self.widget.winfo_exists() or not self.widget.winfo_viewable():
            return
        self.cartel = tk.Toplevel(self.widget)
        self.cartel.overrideredirect(True)
        self.cartel.attributes("-topmost", True)
        tk.Label(self.cartel, text=self.texto, bg=COLOR_CARTEL, fg=COLOR_TEXTO_CARTEL,
                 font=(FUENTE_UI, 9), padx=8, pady=3).pack()
        self.cartel.update_idletasks()
        x = self.widget.winfo_rootx() + self.widget.winfo_width() + 6
        y = self.widget.winfo_rooty() + (self.widget.winfo_height() - self.cartel.winfo_reqheight()) // 2
        self.cartel.geometry(f"+{x}+{y}")

    def esconder(self, evento=None):
        try:
            if self.espera:
                self.widget.after_cancel(self.espera)
            if self.cartel:
                self.cartel.destroy()
        except tk.TclError:
            pass
        self.espera = self.cartel = None


class MenuNota:
    def __init__(self, nota):
        self.nota = nota
        self.ventana = None
        self.origen = None
        self.foco = None

    def abierto(self):
        return self.ventana is not None

    def mostrar(self, x, y, opciones, origen=None, foco=None):
        self.nota.cerrar_colores()
        self.origen, self.foco = origen, foco
        t = tema(self.nota.color)
        self.ventana = tk.Toplevel(self.nota.ventana)
        self.ventana.overrideredirect(True)
        self.ventana.attributes("-topmost", True)
        self.ventana.config(bg=t.borde_menu, padx=1, pady=1)
        cuerpo = tk.Frame(self.ventana, bg=t.fondo_menu, pady=4)
        cuerpo.pack(fill="both", expand=True)

        for opcion in opciones:
            if opcion is None:
                tk.Frame(cuerpo, bg=t.linea_menu, height=1).pack(fill="x", padx=10, pady=4)
            else:
                self.crear_opcion(cuerpo, t, *opcion)

        self.ventana.bind("<Escape>", lambda e: self.cerrar(devolver_foco=True))
        self.ventana.bind("<FocusOut>", lambda e: self.nota.ventana.after(ESPERA_CERRAR_MENU, self.al_perder_foco))

        self.ventana.update_idletasks()
        ancho, alto = self.ventana.winfo_reqwidth(), self.ventana.winfo_reqheight()
        izquierda, arriba, derecha, abajo = area_de_trabajo(self.ventana, x, y)
        x = max(izquierda, min(x, derecha - ancho))
        if y + alto > abajo:
            y = max(arriba, y - alto)
        self.ventana.geometry(f"+{x}+{y}")
        redondear_esquinas(self.ventana)
        self.ventana.focus_force()

    def cerrar(self, devolver_foco=False):
        if not self.ventana:
            return
        self.ventana.destroy()
        self.ventana = self.origen = None
        if devolver_foco and self.foco is not None and self.foco.winfo_exists():
            self.foco.focus_force()

    def al_perder_foco(self):
        if not self.ventana:
            return
        try:
            enfocado = self.ventana.focus_get()
        except (KeyError, tk.TclError):
            enfocado = None
        if enfocado is None or not dentro_de(enfocado, self.ventana):
            self.cerrar()

    def clic_fuera(self, evento):
        if not self.ventana:
            return
        if dentro_de(evento.widget, self.ventana) or \
                (self.origen is not None and dentro_de(evento.widget, self.origen)):
            return
        self.cerrar()


    def crear_opcion(self, cuerpo, t, texto, icono, atajo, accion, activa=True):
        letra = t.texto if activa else t.desactivado
        fila = tk.Frame(cuerpo, bg=t.fondo_menu, cursor="hand2" if activa else "arrow")
        fila.pack(fill="x", padx=4)
        simbolo = tk.Label(fila, bg=t.fondo_menu, fg=letra, width=2, padx=6, pady=4,
                           **self.nota.icono(icono, 10))
        simbolo.pack(side="left")
        tecla = tk.Label(fila, text=atajo, bg=t.fondo_menu, fg=t.desactivado if not activa else t.gris,
                         font=(FUENTE_UI, 8), padx=10)
        tecla.pack(side="right")
        nombre = tk.Label(fila, text=texto, bg=t.fondo_menu, fg=letra, font=(FUENTE_UI, 9),
                          anchor="w", padx=2, pady=4)
        nombre.pack(side="left", fill="x", expand=True, padx=(0, 18))
        partes = (fila, simbolo, nombre, tecla)
        if not activa:
            return
        for parte in partes:
            parte.bind("<Enter>", lambda e: [p.config(bg=t.encima_menu) for p in partes])
            parte.bind("<Leave>", lambda e: [p.config(bg=t.fondo_menu) for p in partes])
            parte.bind("<ButtonRelease-1>", lambda e: self.elegir(accion))

    def elegir(self, accion):
        self.cerrar(devolver_foco=True)
        accion()


class PanelLetra:
    def __init__(self, nota, boton):
        self.nota = nota
        self.boton = boton
        self.ventana = None
        self.busqueda = self.lista = self.caja_tamano = None
        self.fuente = FUENTE_POR_DEFECTO
        self.tamano = TAMANO_POR_DEFECTO

    def alternar(self):
        if self.ventana:
            self.cerrar(devolver_foco=True)
        else:
            self.abrir()

    def abrir(self):
        self.nota.cerrar_colores()
        t = tema(self.nota.color)
        fondo, gris, letra = t.fondo_menu, t.gris, t.texto
        marcado = t.encima_menu
        self.ventana = tk.Toplevel(self.nota.ventana)
        self.ventana.overrideredirect(True)
        self.ventana.attributes("-topmost", True)
        self.ventana.config(bg=t.borde_menu, padx=1, pady=1)
        cuerpo = tk.Frame(self.ventana, bg=fondo, padx=8, pady=6)
        cuerpo.pack(fill="both", expand=True)

        tk.Label(cuerpo, text="LETRA", bg=fondo, fg=gris, font=(FUENTE_UI, 7, "bold")).pack(anchor="w")
        self.busqueda = tk.Entry(cuerpo, bd=0, highlightthickness=1, highlightbackground=t.linea_menu,
                                 highlightcolor=t.borde_menu, font=(FUENTE_UI, 9),
                                 bg=fondo, fg=letra, insertbackground=letra,
                                 selectbackground=t.seleccion, selectforeground=letra)
        self.busqueda.pack(fill="x", ipady=3, pady=(2, 4))
        self.lista = tk.Listbox(cuerpo, bd=0, highlightthickness=0, activestyle="none",
                                font=(FUENTE_UI, 9), exportselection=False, bg=fondo, fg=letra,
                                selectbackground=marcado, selectforeground=letra, height=8, width=28)
        self.lista.pack(fill="both", expand=True)

        tk.Frame(cuerpo, bg=t.linea_menu, height=1).pack(fill="x", pady=(6, 5))
        fila = tk.Frame(cuerpo, bg=fondo)
        fila.pack(fill="x")
        tk.Label(fila, text="TAMAÑO", bg=fondo, fg=gris, font=(FUENTE_UI, 7, "bold")).pack(side="left")
        mas = tk.Label(fila, text="+", bg=fondo, fg=letra, font=(FUENTE_UI, 11), width=2, cursor="hand2")
        mas.pack(side="right")
        self.caja_tamano = tk.Entry(fila, width=3, justify="center", bd=0, highlightthickness=1,
                                    highlightbackground=t.linea_menu, highlightcolor=t.borde_menu,
                                    font=(FUENTE_UI, 9), bg=fondo, fg=letra, insertbackground=letra)
        self.caja_tamano.pack(side="right", padx=2, ipady=2)
        menos = tk.Label(fila, text="−", bg=fondo, fg=letra, font=(FUENTE_UI, 11), width=2, cursor="hand2")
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
        self.ventana.bind("<FocusOut>", lambda e: self.nota.ventana.after(ESPERA_CERRAR_MENU, self.al_perder_foco))

        self.llenar(self.coincidencias(""))
        self.mostrar(self.fuente, self.tamano)

        self.ventana.update_idletasks()
        alto = self.ventana.winfo_reqheight()
        x = self.boton.winfo_rootx() + self.boton.winfo_width() + 4
        y = self.boton.winfo_rooty()
        y = max(0, min(y, self.ventana.winfo_screenheight() - alto - 48))
        self.ventana.geometry(f"+{x}+{y}")
        redondear_esquinas(self.ventana)
        self.busqueda.focus_force()

    def cerrar(self, devolver_foco=False):
        if not self.ventana:
            return
        self.ventana.destroy()
        self.ventana = None
        if devolver_foco:
            self.nota.devolver_foco()

    def mostrar(self, fuente, tamano):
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


    def llenar(self, opciones):
        self.lista.delete(0, "end")
        self.lista.insert("end", *opciones)
        if opciones:
            self.lista.selection_set(0)
            self.lista.see(0)

    def coincidencias(self, texto):
        texto = texto.strip().lower()
        fuentes = self.nota.app.fuentes
        if not texto:
            return fuentes
        empiezan, contienen = [], []
        for fuente in fuentes:
            minuscula = fuente.lower()
            if minuscula.startswith(texto):
                empiezan.append(fuente)
            elif texto in minuscula:
                contienen.append(fuente)
        return empiezan + contienen

    def al_escribir(self, evento):
        if evento.keysym in ("Up", "Down", "Return", "Escape"):
            return
        escrito = self.busqueda.get()
        self.llenar(self.coincidencias(escrito))
        if not escrito.strip():
            self.mostrar(self.fuente, self.tamano)

    def mover(self, paso):
        actual = self.lista.curselection()
        numero = (actual[0] + paso) if actual else 0
        numero = max(0, min(numero, self.lista.size() - 1))
        self.lista.selection_clear(0, "end")
        self.lista.selection_set(numero)
        self.lista.see(numero)
        return "break"

    def confirmar(self):
        seleccion = self.lista.curselection()
        if seleccion:
            self.elegir_fuente(self.lista.get(seleccion[0]))
        self.cerrar(devolver_foco=True)

    def elegir_con_clic(self, evento):
        numero = self.lista.nearest(evento.y)
        if numero >= 0:
            self.elegir_fuente(self.lista.get(numero))

    def elegir_fuente(self, fuente):
        self.fuente = fuente
        self.nota.elegir_fuente(fuente)
        self.volver_al_panel()


    def cambiar_tamano(self, paso):
        if paso > 0:
            nuevo = next((n for n in TAMANOS if n > self.tamano), min(TAMANO_MAXIMO, self.tamano + 4))
        else:
            nuevo = next((n for n in reversed(TAMANOS) if n < self.tamano), max(TAMANO_MINIMO, self.tamano - 1))
        self.aplicar_tamano(nuevo)

    def tamano_escrito(self, evento=None):
        escrito = self.caja_tamano.get().strip()
        if escrito.isdigit() and TAMANO_MINIMO <= int(escrito) <= TAMANO_MAXIMO:
            self.aplicar_tamano(int(escrito), enfocar=self.caja_tamano)
        else:
            self.mostrar(self.fuente, self.tamano)
        return "break"

    def aplicar_tamano(self, tamano, enfocar=None):
        self.tamano = tamano
        self.nota.elegir_tamano(tamano)
        self.volver_al_panel(enfocar)


    def volver_al_panel(self, enfocar=None):
        if self.ventana:
            self.mostrar(self.fuente, self.tamano)
            (enfocar or self.busqueda).focus_force()

    def al_perder_foco(self):
        if not self.ventana:
            return
        try:
            enfocado = self.ventana.focus_get()
        except (KeyError, tk.TclError):
            enfocado = None
        if enfocado is None or not dentro_de(enfocado, self.ventana):
            self.cerrar()


class ImagenNota:
    contador = 0


    def __init__(self, nota, imagen, ancho, ancla, x, dy, datos=None):
        self.nota = nota
        self.texto = nota.texto
        self.original = imagen
        self.datos = datos or imagen_a_texto(imagen)
        self.ancho = ancho
        self.x, self.dy = x, dy
        self.arrastre = None
        self.tamano_inicio = None
        self.seleccionada = False
        self.foto = None

        ImagenNota.contador += 1
        self.marca = f"imagen{ImagenNota.contador}"
        self.texto.mark_set(self.marca, ancla)
        self.texto.mark_gravity(self.marca, "left")

        self.marco = tk.Frame(self.texto, bd=0, highlightthickness=2, cursor="fleur")
        self.etiqueta = tk.Label(self.marco, bd=0, cursor="fleur")
        self.etiqueta.pack()
        self.esquina = tk.Label(self.marco, text="◢", font=(FUENTE_UI, 10), bg="white", fg="#555",
                                padx=1, pady=0, cursor="size_nw_se")
        self.cerrar = tk.Label(self.marco, text="✕", font=(FUENTE_UI, 8, "bold"), bg=COLOR_CERRAR,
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
        borde = COLOR_SELECCION_IMAGEN if self.seleccionada else self.nota.color
        self.marco.config(bg=self.nota.color, highlightbackground=borde, highlightcolor=borde)

    def dibujar(self, rapido=False):
        alto = max(1, round(self.ancho * self.original.height / self.original.width))
        filtro = FILTRO_RAPIDO if rapido else FILTRO_BUENO
        self.foto = ImageTk.PhotoImage(self.original.resize((self.ancho, alto), filtro), master=self.texto)
        self.etiqueta.config(image=self.foto)

    def colocar(self):
        y = self.nota.y_de_marca(self.marca)
        if y is None:
            self.marco.place_forget()
        else:
            self.marco.place(x=self.x, y=y + self.dy, bordermode="outside")

    def datos_para_guardar(self):
        return {"png": self.datos, "ancla": self.nota.posicion(self.marca),
                "x": self.x, "y": self.dy, "ancho": self.ancho}


    def seleccionar(self):
        for otra in self.nota.imagenes:
            if otra is not self:
                otra.deseleccionar()
        self.seleccionada = True
        self.colores()
        self.esquina.place(relx=1, rely=1, anchor="se")
        self.cerrar.place(relx=1, y=0, anchor="ne")
        self.marco.lift()
        self.marco.focus_set()

    def deseleccionar(self):
        if not self.seleccionada:
            return
        self.seleccionada = False
        self.colores()
        self.esquina.place_forget()
        self.cerrar.place_forget()


    def empezar_mover(self, evento):
        self.seleccionar()
        self.arrastre = (evento.x_root, evento.y_root, self.marco.winfo_x(), self.marco.winfo_y())

    def mover(self, evento):
        if not self.arrastre:
            return
        x0, y0, x_inicio, y_inicio = self.arrastre
        limite = max(0, self.texto.winfo_width() - 30)
        self.x = max(0, min(x_inicio + evento.x_root - x0, limite))
        self.marco.place(x=self.x, y=y_inicio + evento.y_root - y0, bordermode="outside")

    def soltar(self, evento):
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
        self.texto.yview_scroll(int(-evento.delta / 120), "units")


    def empezar_tamano(self, evento):
        self.tamano_inicio = (evento.x_root, self.ancho)

    def cambiar_tamano(self, evento):
        if not self.tamano_inicio:
            return
        x0, ancho_inicio = self.tamano_inicio
        nuevo = max(ANCHO_IMAGEN_MINIMO, min(ancho_inicio + evento.x_root - x0, ANCHO_IMAGEN_MAXIMO))
        if abs(nuevo - self.ancho) >= 2:
            self.ancho = nuevo
            self.dibujar(rapido=True)

    def soltar_tamano(self, evento):
        self.tamano_inicio = None
        self.dibujar()


    def quitar(self):
        self.marco.destroy()
        self.texto.mark_unset(self.marca)

    def borrar(self):
        self.quitar()
        if self in self.nota.imagenes:
            self.nota.imagenes.remove(self)
        self.nota.texto.focus_force()
        return "break"


class Nota:
    PENDIENTES = ("aviso_pendiente", "links_pendiente", "redibujo_pendiente", "recolocar_pendiente",
                  "escrito_pendiente", "animacion", "animacion_alto")


    def __init__(self, app, datos):
        self.app = app

        if datos.get("pestanas"):
            self.pestanas = [pestana_nueva(p) for p in datos["pestanas"]]
            self.actual = min(datos.get("actual", 0), len(self.pestanas) - 1)
        else:
            self.pestanas = [pestana_nueva(datos)]
            self.actual = 0
        inicial = self.pestanas[self.actual]

        self.color = inicial["color"]
        self.ruta = inicial["ruta"]
        self.fuente = inicial["fuente"]
        self.tamano = inicial["tamano"]

        self.minimizada = False
        self.oculta = False
        self.maximizada = False
        self.antes_maximizar = None
        self.menu_colores = None
        self.fotos_colores = []
        self.hay_aviso = False
        self.hay_aviso_texto = False
        self.franja = None
        self.pregunta = None
        self.cartel_aviso = None
        self.cerradas = None
        self.geom_actual = None
        self.imagenes = []
        self.marcos_pestanas = []
        self.arrastre = None
        self.parte_menu = None

        self.donde_escribe = None
        self.letra_escribir = None

        for nombre in self.PENDIENTES:
            setattr(self, nombre, None)

        self.dx = self.dy = 0
        self.inicio_redimensionar = None

        self.ancho = datos.get("ancho", ANCHO_NOTA)
        self.alto = datos.get("alto", ALTO_NOTA)
        self.x = datos.get("x", 100)
        self.y = datos.get("y", 100)

        self.ventana = tk.Toplevel(app.raiz)
        self.ventana.overrideredirect(True)
        self.ventana.attributes("-topmost", True)
        self.ventana.geometry(f"{self.ancho}x{self.alto}+{self.x}+{self.y}")

        self.columna = tk.Frame(self.ventana)
        self.columna.pack(side="left", fill="y")
        self.linea_columna = tk.Frame(self.ventana, width=1)
        self.linea_columna.pack(side="left", fill="y")
        self.menu = MenuNota(self)
        self.btn_menu = self.crear_boton("menu", self.abrir_menu_archivo, padre=self.columna)
        self.btn_menu.pack(side="top", fill="x")
        self.btn_color = tk.Canvas(self.columna, width=30, height=30, bd=0, highlightthickness=0, cursor="hand2")
        for color, (x, y) in zip(COLORES_PALETA, ((6, 6), (15, 6), (6, 15), (15, 15))):
            self.btn_color.create_oval(x, y, x + 8, y + 8, fill=color, outline=oscurecer(color, 0.7))
        self.btn_color.bind("<Button-1>", lambda e: self.abrir_colores())
        self.btn_color.bind("<Enter>", lambda e: self.btn_color.config(bg=self.color))
        self.btn_color.bind("<Leave>", lambda e: self.btn_color.config(bg=tema(self.color).columna))
        self.btn_color.pack(side="top", pady=1)
        self.btn_fijar = self.crear_boton("fijar", self.alternar_fijar, padre=self.columna)
        self.btn_fijar.pack(side="top", fill="x")
        self.btn_letra = self.crear_boton("letra", lambda: self.panel_letra.alternar(), padre=self.columna)
        self.btn_letra.pack(side="top", fill="x")
        self.panel_letra = PanelLetra(self, self.btn_letra)
        self.zona_mover = tk.Frame(self.columna, cursor="fleur")
        self.zona_mover.pack(side="top", fill="both", expand=True)
        Ayuda(self.btn_menu, "Menú: abrir, guardar, imagen…")
        Ayuda(self.btn_color, "Color de la pestaña")
        self.ayuda_fijar = Ayuda(self.btn_fijar, "Fijar pestaña")
        Ayuda(self.btn_letra, "Letra y tamaño")

        self.barra = tk.Frame(self.ventana, height=28)
        self.barra.pack(fill="x")
        self.btn_borrar = self.crear_boton("cerrar", self.borrar, en_papel=True)
        self.btn_borrar.bind("<Enter>", lambda e: self.btn_borrar.config(bg=COLOR_CERRAR, fg="white"))
        self.btn_borrar.bind("<Leave>", lambda e: self.btn_borrar.config(bg=self.color, fg=tema(self.color).iconos))
        self.btn_borrar.pack(side="right")
        self.btn_minimizar = self.crear_boton("minimizar", self.alternar_minimizar, en_papel=True)
        self.btn_minimizar.pack(side="right")

        self.zona = tk.Frame(self.barra)
        self.zona.pack(side="left", fill="both", expand=True)
        self.btn_pestana = self.crear_boton("agregar", lambda: self.nueva_pestana(), padre=self.zona, en_papel=True)
        self.marco_pestanas = tk.Frame(self.zona)
        self.etiqueta = tk.Label(self.zona, text="", anchor="w", font=(FUENTE_UI, 10, "bold"))
        self.fuente_pestana = tkfont.Font(family=FUENTE_UI, size=9)
        self.fuente_abierta = tkfont.Font(family=FUENTE_UI, size=9, weight="bold")

        self.titulo = tk.Entry(self.ventana, bd=0, font=(FUENTE_UI, 12, "bold"), highlightthickness=0)
        self.linea = tk.Frame(self.ventana, height=1)
        self.texto = tk.Text(self.ventana, wrap="word", bd=0, font=(FUENTE_UI, 11),
                             padx=12, pady=8, undo=True, highlightthickness=0,
                             exportselection=False,
                             yscrollcommand=lambda *a: self.programar_recolocar())
        self.texto.mark_set("inicio_escrito", "1.0")
        self.texto.mark_gravity("inicio_escrito", "left")
        self.texto.tag_config("link", foreground=COLOR_LINK)
        self.texto.tag_config("link_encima", underline=True)
        self.texto.tag_config("aviso", foreground=COLOR_AVISO)

        self.esquina = tk.Label(self.ventana, text="◢", cursor="size_nw_se")

        self.mostrar_contenido()
        self.conectar_eventos()
        self.ventana.after_idle(redondear_esquinas, self.ventana)

        self.mostrar_pestanas()
        self.cargar_pestana(self.actual)
        if datos.get("maximizada"):
            self.maximizar()

    def conectar_eventos(self):
        self.titulo.bind("<FocusIn>", lambda e: (self.quitar_aviso(), self.al_enfocar("titulo")))
        self.titulo.bind("<FocusOut>", self.poner_aviso)
        self.titulo.bind("<Button-1>", lambda e: self.titulo.focus_force())
        self.titulo.bind("<Return>", lambda e: self.texto.focus_set())
        self.titulo.bind("<KeyRelease>", lambda e: self.programar_redibujo())
        self.titulo.bind("<<Paste>>", lambda e: self.pegar_texto(self.titulo))

        self.texto.bind("<KeyPress>", self.antes_de_escribir)
        self.texto.bind("<KeyRelease>", self.al_soltar_tecla)
        self.texto.bind("<<Paste>>", self.al_pegar)
        self.texto.bind("<Configure>", lambda e: self.programar_recolocar())
        self.texto.bind("<ButtonRelease-1>", lambda e: self.mostrar_letra_actual())
        self.texto.bind("<FocusIn>", lambda e: (self.quitar_aviso_texto(), self.al_enfocar("texto")))
        self.texto.bind("<FocusOut>", lambda e: self.poner_aviso_texto(revisar_foco=False))
        self.texto.bind("<Button-1>", lambda e: (self.texto.focus_force(), self.deseleccionar_imagenes()))
        self.texto.bind("<Control-a>", self.seleccionar_todo)
        self.texto.bind("<Control-A>", self.seleccionar_todo)
        self.texto.tag_bind("link", "<Enter>", self.resaltar_link)
        self.texto.tag_bind("link", "<Leave>", self.quitar_resaltado)
        self.texto.tag_bind("link", "<Button-1>", self.abrir_link)

        for parte in (self.titulo, self.texto):
            parte.bind("<<Copy>>", lambda e: self.copiar(e.widget))
            parte.bind("<<Cut>>", lambda e: self.copiar(e.widget, cortar=True))

        self.ventana.bind("<Control-s>", self.guardar_rapido)
        self.ventana.bind("<Control-S>", self.guardar_rapido)
        for parte in (self.ventana, self.titulo, self.texto):
            parte.bind("<Control-f>", self.abrir_rapido)
            parte.bind("<Control-F>", self.abrir_rapido)

        for parte in self.partes_agarre():
            parte.bind("<ButtonPress-1>", self.empezar_mover)
            parte.bind("<B1-Motion>", self.mover)
            parte.bind("<Double-Button-1>", lambda e: self.alternar_maximizar())
            parte.bind("<Button-3>", self.abrir_menu_barra)

        for parte in (self.titulo, self.texto):
            parte.bind("<Button-3>", self.abrir_menu_edicion)

        self.esquina.bind("<ButtonPress-1>", self.empezar_redimensionar)
        self.esquina.bind("<B1-Motion>", self.redimensionar)

    def partes_agarre(self):
        return (self.columna, self.zona_mover, self.barra, self.zona, self.marco_pestanas, self.etiqueta)

    def crear_boton(self, nombre, accion, padre=None, en_papel=False):
        if self.app.fuente_iconos:
            medidas = {"width": 0, "padx": 9, "pady": 4}
        else:
            medidas = {"width": 2, "padx": 6}
        boton = tk.Button(padre or self.barra, command=accion, bd=0, highlightthickness=0,
                          relief="flat", cursor="hand2", fg=COLOR_TEXTO_BARRA, **medidas,
                          **self.icono(nombre))
        if en_papel:
            boton.bind("<Enter>", lambda e: boton.config(bg=tema(self.color).encima_barra))
            boton.bind("<Leave>", lambda e: boton.config(bg=self.color))
        else:
            boton.bind("<Enter>", lambda e: boton.config(bg=self.color))
            boton.bind("<Leave>", lambda e: boton.config(bg=tema(self.color).columna))
        return boton

    def icono(self, nombre, tamano=9):
        glifo, respaldo = ICONOS[nombre]
        if self.app.fuente_iconos:
            return {"text": glifo, "font": (self.app.fuente_iconos, tamano)}
        return {"text": respaldo, "font": (FUENTE_UI, tamano + 1)}

    def widget_de_escritura(self):
        return {"titulo": self.titulo, "texto": self.texto}.get(self.donde_escribe)

    def devolver_foco(self):
        widget = self.widget_de_escritura()
        if widget is not None and widget.winfo_exists():
            widget.focus_force()

    def tiene_foco(self, widget):
        try:
            enfocado = self.ventana.focus_get()
        except (KeyError, tk.TclError):
            return False
        return enfocado is not None and str(enfocado) == str(widget)


    def abrir_menu_archivo(self):
        if self.menu.abierto() and self.menu.origen is self.btn_menu:
            self.menu.cerrar(devolver_foco=True)
            return
        if self.maximizada:
            maximizar = ("Volver al tamaño normal", "restaurar")
        else:
            maximizar = ("Maximizar", "maximizar")
        opciones = [
            ("Abrir", "abrir", "Ctrl+F", lambda: self.app.abrir_nota_guardada(self)),
            ("Guardar", "guardar", "Ctrl+S", self.guardar_en_archivo),
            None,
            ("Insertar imagen…", "imagen", "", self.insertar_desde_archivo),
            None,
            (*maximizar, "Doble clic en la barra", self.alternar_maximizar),
            ("Configuración", "configuracion", "", lambda: self.app.abrir_configuracion(self.ventana)),
        ]
        x = self.btn_menu.winfo_rootx() + self.btn_menu.winfo_width()
        y = self.btn_menu.winfo_rooty()
        self.menu.mostrar(x, y, opciones, origen=self.btn_menu, foco=self.widget_de_escritura())

    def abrir_menu_barra(self, evento):
        tecla = self.app.teclas["nueva_nota"]
        opciones = [
            ("Nueva nota", "agregar", f"Ctrl+Alt+{tecla}", self.app.nueva_nota),
            None,
            ("Salir", "salir", "", lambda: self.app.confirmar_salir(self.ventana)),
        ]
        self.menu.mostrar(evento.x_root, evento.y_root, opciones)
        return "break"

    def abrir_menu_edicion(self, evento):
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

        se_puede_deshacer = se_puede_rehacer = False
        if es_texto:
            try:
                se_puede_deshacer = bool(int(parte.edit("canundo")))
                se_puede_rehacer = bool(int(parte.edit("canredo")))
            except tk.TclError:
                se_puede_deshacer = se_puede_rehacer = True

        def lanzar(evento_virtual):
            return lambda: parte.event_generate(evento_virtual)

        opciones = [
            ("Deshacer", "deshacer", "Ctrl+Z", lanzar("<<Undo>>"), se_puede_deshacer),
            ("Rehacer", "rehacer", "Ctrl+Y", lanzar("<<Redo>>"), se_puede_rehacer),
            None,
            ("Cortar", "cortar", "Ctrl+X", lanzar("<<Cut>>"), hay_seleccion),
            ("Copiar", "copiar", "Ctrl+C", lanzar("<<Copy>>"), hay_seleccion),
            ("Pegar", "pegar", "Ctrl+V", lanzar("<<Paste>>")),
            ("Eliminar", "eliminar", "Supr", self.eliminar_seleccion, hay_seleccion),
            None,
            ("Seleccionar todo", "seleccionar", "Ctrl+A", self.seleccionar_todo_menu),
        ]
        self.menu.mostrar(evento.x_root, evento.y_root, opciones, foco=parte)
        return "break"


    def nueva_pestana(self, datos=None):
        self.guardar_estado_pestana()
        self.pestanas.append(pestana_nueva(datos))
        self.cargar_pestana(len(self.pestanas) - 1)
        if not datos:
            self.titulo.focus_force()

    def cambiar_pestana(self, numero):
        if numero != self.actual:
            self.guardar_estado_pestana()
            self.cargar_pestana(numero)

    def cargar_pestana(self, numero):
        self.cerrar_colores()
        self.actual = numero
        pestana = self.pestanas[numero]

        self.titulo.delete(0, "end")
        self.titulo.config(fg=COLOR_TITULO)
        self.hay_aviso = False
        self.titulo.insert(0, pestana["titulo"])
        self.poner_aviso()

        self.hay_aviso_texto = False
        self.texto.delete("1.0", "end")
        self.texto.insert("1.0", pestana["texto"])
        self.texto.edit_reset()
        self.marcar_links()

        self.color = pestana["color"]
        self.ruta = pestana["ruta"]
        self.fuente = pestana.get("fuente", FUENTE_POR_DEFECTO)
        self.tamano = pestana.get("tamano", TAMANO_POR_DEFECTO)
        self.aplicar_fuente()
        self.aplicar_estilos(pestana.get("estilos", []))
        self.letra_escribir = tuple(pestana.get("letra_escribir") or (self.fuente, self.tamano))
        self.cargar_imagenes(pestana.get("imagenes", []))
        self.poner_aviso_texto()
        self.mostrar_letra_actual()
        self.aplicar_color()

        if self.minimizada:
            self.mostrar_etiqueta(self.leer_titulo() or SIN_TITULO)

    def guardar_estado_pestana(self):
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
        self.guardar_estado_pestana()
        pestana = self.pestanas[numero]
        if not pestana.get("fijada") and pestana_tiene_contenido(pestana):
            nombre = acortar(pestana["titulo"].strip() or SIN_TITULO, 24)
            self.preguntar(f"¿Cerrar «{nombre}»? Lo que no guardaste se perderá",
                           lambda: self.quitar_pestana(pestana))
            return
        self.quitar_pestana(pestana)

    def quitar_pestana(self, pestana):
        numero = next((i for i, p in enumerate(self.pestanas) if p is pestana), None)
        if numero is None:
            return
        self.guardar_estado_pestana()
        era_fijada = pestana.get("fijada")
        if era_fijada:
            self.guardar_cerrada(pestana)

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
        self.ventana.update_idletasks()
        ancho_centro = self.zona.winfo_width()
        if ancho_centro <= 1:
            fijos = self.columna.winfo_reqwidth() + self.btn_borrar.winfo_reqwidth() \
                + self.btn_minimizar.winfo_reqwidth()
            ancho_centro = self.ancho - fijos
        disponible = ancho_centro - self.btn_pestana.winfo_reqwidth() - 2

        self.dibujar_pestanas_con_largo(LARGO_NOMBRE_PESTANA)
        self.marco_pestanas.update_idletasks()
        ocupado = self.marco_pestanas.winfo_reqwidth()
        if ocupado <= disponible:
            return

        nombres = [(self.nombre_pestana(n), self.fuente_pestana_de(n)) for n in range(len(self.pestanas))]

        def ancho_textos(largo):
            return sum(letra.measure(acortar(nombre, largo)) for nombre, letra in nombres)

        extra = ocupado - ancho_textos(LARGO_NOMBRE_PESTANA)
        largo = LARGO_NOMBRE_PESTANA - 1
        while largo > 2 and ancho_textos(largo) + extra > disponible:
            largo -= 1
        self.dibujar_pestanas_con_largo(largo)

    def nombre_pestana(self, numero):
        titulo = self.leer_titulo() if numero == self.actual else self.pestanas[numero]["titulo"]
        return titulo.strip() or SIN_TITULO

    def fuente_pestana_de(self, numero):
        return self.fuente_abierta if numero == self.actual else self.fuente_pestana

    def dibujar_pestanas_con_largo(self, largo):
        if self.animacion:
            self.ventana.after_cancel(self.animacion)
            self.animacion = None
        self.arrastre = None
        self.marco_pestanas.pack_propagate(True)
        for hijo in self.marco_pestanas.winfo_children():
            hijo.destroy()
        self.marcos_pestanas = []

        t = tema(self.color)
        fondo = self.color
        for numero, pestana in enumerate(self.pestanas):
            abierta = numero == self.actual

            marco = tk.Frame(self.marco_pestanas, bg=fondo)
            marco.pack(side="left", fill="y", padx=(0, 1))
            self.marcos_pestanas.append(marco)
            tk.Frame(marco, bg=fondo, height=3).pack(side="top", fill="x")
            tk.Frame(marco, bg=t.tinta if abierta else fondo, height=2).pack(side="bottom", fill="x", padx=4)
            fila = tk.Frame(marco, bg=fondo)
            fila.pack(side="top", expand=True)
            partes_nombre = []
            if pestana.get("fijada"):
                pin = tk.Label(fila, bg=fondo, fg=COLOR_FIJADA, padx=0, cursor="hand2", **self.icono("fijada", 7))
                pin.pack(side="left", padx=(4, 0))
                partes_nombre.append(pin)
            nombre = tk.Label(fila, text=acortar(self.nombre_pestana(numero), largo), bg=fondo,
                              fg=t.tinta if abierta else t.apagada, font=self.fuente_pestana_de(numero),
                              padx=4, cursor="hand2")
            nombre.pack(side="left")
            partes_nombre.append(nombre)
            cerrar = tk.Label(fila, bg=fondo, padx=3, cursor="hand2", **self.icono("cerrar", 7))
            cerrar.config(fg=t.x_pestana if abierta else fondo)
            cerrar.pack(side="left")
            for parte in partes_nombre:
                parte.bind("<ButtonPress-1>", lambda e, n=numero: self.empezar_arrastre(e, n))
                parte.bind("<B1-Motion>", self.arrastrar_pestana)
                parte.bind("<ButtonRelease-1>", self.soltar_pestana)
            cerrar.bind("<Button-1>", lambda e, n=numero: self.cerrar_pestana(n))
            if not abierta:
                for parte in (marco, fila, cerrar, *partes_nombre):
                    parte.bind("<Enter>", lambda e, c=cerrar: c.config(fg=t.x_pestana), add="+")
                    parte.bind("<Leave>", lambda e, m=marco, c=cerrar: self.al_salir_pestana(e, m, c), add="+")

    def al_salir_pestana(self, evento, marco, cerrar):
        debajo = self.ventana.winfo_containing(evento.x_root, evento.y_root)
        if debajo is None or not dentro_de(debajo, marco):
            cerrar.config(fg=cerrar.cget("bg"))

    def mostrar_pestanas(self):
        self.etiqueta.pack_forget()
        self.btn_pestana.pack(side="right")
        self.marco_pestanas.pack(side="left", fill="both", expand=True)

    def mostrar_etiqueta(self, texto):
        self.marco_pestanas.pack_forget()
        self.btn_pestana.pack_forget()
        self.etiqueta.config(text=texto)
        self.etiqueta.pack(side="left", fill="x", expand=True)


    def empezar_arrastre(self, evento, numero):
        if self.arrastre:
            return
        self.arrastre = {"desde": numero, "inicio": evento.x_root, "movida": False,
                         "orden": list(range(len(self.pestanas)))}

    def arrastrar_pestana(self, evento):
        a = self.arrastre
        if not a or a.get("soltando"):
            return
        if not a["movida"]:
            if abs(evento.x_root - a["inicio"]) < 8:
                return
            a["movida"] = True
            evento.widget.config(cursor="sb_h_double_arrow")
            self.soltar_de_la_fila(a)

        desde = a["desde"]
        x = evento.x_root - self.marco_pestanas.winfo_rootx() - a["agarre"]
        x = max(0, min(x, a["total"] - a["anchos"][desde]))
        a["x"][desde] = x
        self.marcos_pestanas[desde].place_configure(x=round(x))

        centro = x + a["anchos"][desde] / 2
        otras = [n for n in a["orden"] if n != desde]
        mitad = a["anchos"][desde] / 2
        lugar, mejor, inicio = 0, float("inf"), 0
        for posible in range(len(otras) + 1):
            distancia = abs(inicio + mitad - centro)
            if distancia < mejor:
                lugar, mejor = posible, distancia
            if posible < len(otras):
                inicio += a["anchos"][otras[posible]] + 1
        nuevo = otras[:lugar] + [desde] + otras[lugar:]
        if nuevo != a["orden"]:
            a["orden"] = nuevo
            self.iniciar_animacion()

    def soltar_de_la_fila(self, a):
        self.marco_pestanas.update_idletasks()
        a["anchos"] = [m.winfo_width() for m in self.marcos_pestanas]
        a["x"] = [m.winfo_x() for m in self.marcos_pestanas]
        a["total"] = self.marco_pestanas.winfo_width()
        a["agarre"] = a["inicio"] - self.marcos_pestanas[a["desde"]].winfo_rootx()
        alto = self.marco_pestanas.winfo_height()
        self.marco_pestanas.config(width=a["total"], height=alto)
        self.marco_pestanas.pack_propagate(False)
        for numero, marco in enumerate(self.marcos_pestanas):
            marco.pack_forget()
            marco.place(x=a["x"][numero], y=0, height=alto)
        self.marcos_pestanas[a["desde"]].lift()

    def destinos(self, a):
        destinos, x = {}, 0
        for n in a["orden"]:
            destinos[n] = x
            x += a["anchos"][n] + 1
        return destinos

    def iniciar_animacion(self):
        if not self.animacion:
            self.animar_pestanas()

    def animar_pestanas(self):
        self.animacion = None
        a = self.arrastre
        if not a or not self.marco_pestanas.winfo_exists():
            return
        falta = False
        for n, destino in self.destinos(a).items():
            if n == a["desde"] and not a.get("soltando"):
                continue
            if abs(destino - a["x"][n]) < 1:
                a["x"][n] = destino
            else:
                a["x"][n] += (destino - a["x"][n]) * 0.35
                falta = True
            self.marcos_pestanas[n].place_configure(x=round(a["x"][n]))
        if falta:
            self.animacion = self.ventana.after(MS_POR_PASO, self.animar_pestanas)
        elif a.get("soltando"):
            self.terminar_arrastre()

    def soltar_pestana(self, evento):
        a = self.arrastre
        if not a or a.get("soltando"):
            return
        if not a["movida"]:
            self.arrastre = None
            self.cambiar_pestana(a["desde"])
            return
        a["soltando"] = True
        self.iniciar_animacion()

    def terminar_arrastre(self):
        a, self.arrastre = self.arrastre, None
        abierta = self.pestanas[self.actual]
        self.pestanas = [self.pestanas[n] for n in a["orden"]]
        self.actual = next(i for i, p in enumerate(self.pestanas) if p is abierta)
        self.dibujar_pestanas()
        self.app.guardar_fijadas()


    def aplicar_color(self):
        color = self.color
        t = tema(color)
        self.ventana.config(bg=color)
        self.titulo.config(bg=color, fg=t.gris if self.hay_aviso else t.texto, insertbackground=t.texto,
                           selectbackground=t.seleccion, selectforeground=t.texto)
        self.texto.config(bg=color, fg=t.texto, insertbackground=t.texto,
                          selectbackground=t.seleccion, selectforeground=t.texto,
                          inactiveselectbackground=t.seleccion)
        self.texto.tag_config("link", foreground=t.link)
        self.texto.tag_config("aviso", foreground=t.gris)
        self.linea.config(bg=t.linea_titulo)
        for imagen in self.imagenes:
            imagen.colores()
        self.esquina.config(bg=color, fg=t.esquina)
        for parte in (self.columna, self.zona_mover, self.btn_color):
            parte.config(bg=t.columna)
        self.linea_columna.config(bg=t.linea_columna)
        for boton in (self.btn_menu, self.btn_fijar, self.btn_letra):
            boton.config(bg=t.columna, fg=t.iconos, activebackground=color, activeforeground=t.iconos)
        for parte in (self.barra, self.zona, self.marco_pestanas):
            parte.config(bg=color)
        self.etiqueta.config(bg=color, fg=t.iconos)
        for boton in (self.btn_pestana, self.btn_minimizar, self.btn_borrar):
            boton.config(bg=color, fg=t.iconos, activebackground=t.encima_barra, activeforeground=t.iconos)
        self.btn_borrar.config(activebackground=COLOR_CERRAR, activeforeground="white")
        if self.pestanas[self.actual].get("fijada"):
            self.btn_fijar.config(fg=COLOR_FIJADA, activeforeground=COLOR_FIJADA, **self.icono("fijada"))
            self.ayuda_fijar.texto = "Dejar de fijar la pestaña"
        else:
            self.btn_fijar.config(fg=COLOR_SIN_FIJAR, activeforeground=COLOR_SIN_FIJAR, **self.icono("fijar"))
            self.ayuda_fijar.texto = "Fijar pestaña (vuelve al abrir la app)"
        if self.pregunta:
            self.dibujar_pregunta(enfocar=False)
        self.dibujar_pestanas()

    def abrir_colores(self):
        if self.menu_colores:
            self.cerrar_colores()
            return
        self.cerrar_colores()

        t = tema(self.color)
        self.menu_colores = tk.Toplevel(self.ventana)
        self.menu_colores.overrideredirect(True)
        self.menu_colores.attributes("-topmost", True)
        self.menu_colores.config(bg=t.borde_menu, padx=1, pady=1)

        margen, separacion = 8, SEPARACION_COLORES
        paso = DIAMETRO_COLOR + separacion
        columnas = min(len(COLORES), COLORES_POR_FILA)
        filas = -(-len(COLORES) // COLORES_POR_FILA)
        claros = sum(1 for color in COLORES if not es_oscuro(color))
        fila_oscuros = -(-claros // COLORES_POR_FILA)
        hay_linea = 0 < fila_oscuros < filas
        espacio_linea = separacion + 1 if hay_linea else 0
        ancho = 2 * margen + columnas * paso - separacion
        lienzo = tk.Canvas(self.menu_colores, bg=t.fondo_menu, highlightthickness=0, bd=0, cursor="hand2",
                           width=ancho, height=2 * margen + filas * paso - separacion + espacio_linea)
        lienzo.pack()
        if hay_linea:
            y_linea = margen + fila_oscuros * paso - separacion + (separacion + espacio_linea) // 2
            lienzo.create_line(margen, y_linea, ancho - margen, y_linea, fill=t.linea_menu)

        self.fotos_colores = []
        for numero, color in enumerate(COLORES):
            fila, columna = divmod(numero, COLORES_POR_FILA)
            marcado = color == self.color
            normal = ImageTk.PhotoImage(imagen_circulo(color, DIAMETRO_COLOR, marcado), master=lienzo)
            encima = ImageTk.PhotoImage(imagen_circulo(color, DIAMETRO_COLOR, marcado, resaltado=True),
                                        master=lienzo)
            self.fotos_colores += [normal, encima]
            y = margen + fila * paso + (espacio_linea if hay_linea and fila >= fila_oscuros else 0)
            circulo = lienzo.create_image(margen + columna * paso, y, image=normal, anchor="nw")
            lienzo.tag_bind(circulo, "<Button-1>", lambda e, c=color: self.elegir_color(c))
            lienzo.tag_bind(circulo, "<Enter>", lambda e, i=circulo, f=encima: lienzo.itemconfig(i, image=f))
            lienzo.tag_bind(circulo, "<Leave>", lambda e, i=circulo, f=normal: lienzo.itemconfig(i, image=f))

        self.menu_colores.update_idletasks()
        ancho_menu, alto_menu = self.menu_colores.winfo_reqwidth(), self.menu_colores.winfo_reqheight()
        x = self.btn_color.winfo_rootx() + self.btn_color.winfo_width() + 4
        y = self.btn_color.winfo_rooty()
        izquierda, arriba, derecha, abajo = area_de_trabajo(self.menu_colores, x, y)
        x = max(izquierda, min(x, derecha - ancho_menu))
        y = max(arriba, min(y, abajo - alto_menu))
        self.menu_colores.geometry(f"+{x}+{y}")
        redondear_esquinas(self.menu_colores)

        self.menu_colores.bind("<FocusOut>", lambda e: self.cerrar_colores())
        self.menu_colores.bind("<Escape>", lambda e: self.cerrar_colores())
        self.menu_colores.focus_force()

    def elegir_color(self, color):
        self.color = color
        self.pestanas[self.actual]["color"] = color
        self.aplicar_color()
        self.cerrar_colores()

    def cerrar_colores(self):
        if self.menu_colores:
            self.menu_colores.destroy()
            self.menu_colores = None
            self.fotos_colores = []
        self.panel_letra.cerrar()
        self.menu.cerrar()


    def aplicar_fuente(self):
        self.titulo.config(font=(self.fuente, self.tamano + 1, "bold"))
        self.texto.config(font=(self.fuente, self.tamano))
        self.panel_letra.mostrar(self.fuente, self.tamano)

    def elegir_fuente(self, fuente):
        self.cambiar_letra(fuente=fuente)

    def elegir_tamano(self, tamano):
        self.cambiar_letra(tamano=int(tamano))

    def cambiar_letra(self, fuente=None, tamano=None):
        if self.donde_escribe == "texto":
            if self.texto.tag_ranges("sel"):
                for inicio, fin, f, t in self.partes("sel.first", "sel.last"):
                    self.poner_letra(inicio, fin, fuente or f, tamano or t)
            f, t = self.letra_escribir
            self.letra_escribir = (fuente or f, tamano or t)
            self.texto.focus_force()
        else:
            if self.donde_escribe == "titulo":
                self.fijar_letra_del_texto()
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
        for nombre in self.texto.tag_names(indice):
            if nombre.startswith(PREFIJO_LETRA):
                return letra_en_nombre(nombre)
        return self.fuente, self.tamano

    def mostrar_letra_actual(self):
        if self.donde_escribe == "texto":
            if self.texto.tag_ranges("sel"):
                fuente, tamano = self.letra_en("sel.first")
            else:
                fuente, tamano = self.letra_escribir
        else:
            fuente, tamano = self.fuente, self.tamano
        self.panel_letra.mostrar(fuente, tamano)

    def nombres_letra(self):
        return [nombre for nombre in self.texto.tag_names() if nombre.startswith(PREFIJO_LETRA)]

    def poner_letra(self, inicio, fin, fuente, tamano):
        for nombre in self.nombres_letra():
            self.texto.tag_remove(nombre, inicio, fin)
        if (fuente, tamano) != (self.fuente, self.tamano):
            nombre = nombre_letra(fuente, tamano)
            self.texto.tag_config(nombre, font=(fuente, tamano))
            self.texto.tag_add(nombre, inicio, fin)

    def partes(self, inicio, fin):
        a, b = self.posicion(inicio), self.posicion(fin)
        cortes = {a, b}
        for nombre in self.nombres_letra():
            for borde in self.texto.tag_ranges(nombre):
                lugar = self.posicion(borde)
                if a < lugar < b:
                    cortes.add(lugar)
        cortes = sorted(cortes)
        return [(f"1.0+{x}c", f"1.0+{y}c", *self.letra_en(f"1.0+{x}c"))
                for x, y in zip(cortes, cortes[1:])]

    def posicion(self, indice):
        cuenta = self.texto.count("1.0", indice, "chars")
        if isinstance(cuenta, tuple):
            cuenta = cuenta[0]
        return cuenta or 0

    def fijar_letra_del_texto(self):
        if self.hay_aviso_texto:
            return
        for inicio, fin, fuente, tamano in self.partes("1.0", "end-1c"):
            nombre = nombre_letra(fuente, tamano)
            self.texto.tag_config(nombre, font=(fuente, tamano))
            self.texto.tag_add(nombre, inicio, fin)

    def antes_de_escribir(self, evento):
        if evento.keysym in TECLAS_NAVEGACION:
            return
        control = evento.state & ESTADO_CONTROL and not evento.state & ESTADO_ALT
        if control and evento.keysym.lower() != "v":
            return
        self.quitar_aviso_texto()
        if self.escrito_pendiente is None:
            seleccion = self.texto.tag_ranges("sel")
            if seleccion and self.texto.compare(seleccion[0], "<=", "insert") \
                    and self.texto.compare("insert", "<=", seleccion[1]):
                self.texto.mark_set("inicio_escrito", seleccion[0])
            else:
                self.texto.mark_set("inicio_escrito", "insert")
            self.escrito_pendiente = self.ventana.after_idle(self.dar_letra_a_lo_escrito)

    def dar_letra_a_lo_escrito(self):
        self.escrito_pendiente = None
        if not self.texto.winfo_exists() or self.texto.compare("inicio_escrito", ">=", "insert"):
            return
        fuente, tamano = self.letra_escribir
        self.poner_letra("inicio_escrito", "insert", fuente, tamano)
        self.mostrar_letra_actual()

    def leer_estilos(self):
        estilos = []
        if self.hay_aviso_texto:
            return estilos
        for nombre in self.nombres_letra():
            fuente, tamano = letra_en_nombre(nombre)
            rangos = self.texto.tag_ranges(nombre)
            for inicio, fin in zip(rangos[0::2], rangos[1::2]):
                estilos.append([self.posicion(inicio), self.posicion(fin), fuente, tamano])
        return estilos

    def aplicar_estilos(self, estilos):
        for estilo in estilos:
            try:
                inicio, fin, fuente, tamano = estilo
                nombre = nombre_letra(fuente, tamano)
                self.texto.tag_config(nombre, font=(fuente, int(tamano)))
                self.texto.tag_add(nombre, f"1.0+{int(inicio)}c", f"1.0+{int(fin)}c")
            except (ValueError, TypeError, tk.TclError):
                continue

    def al_enfocar(self, lugar):
        self.donde_escribe = lugar
        self.mostrar_letra_actual()

    def seleccionar_todo(self, evento=None):
        self.texto.tag_add("sel", "1.0", "end-1c")
        self.texto.mark_set("insert", "end-1c")
        self.mostrar_letra_actual()
        return "break"


    def poner_aviso(self, evento=None):
        if not self.titulo.get():
            self.titulo.insert(0, AVISO_TITULO)
            self.titulo.config(fg=tema(self.color).gris)
            self.hay_aviso = True

    def quitar_aviso(self, evento=None):
        if self.hay_aviso:
            self.titulo.delete(0, "end")
            self.titulo.config(fg=tema(self.color).texto)
            self.hay_aviso = False

    def poner_aviso_texto(self, revisar_foco=True):
        if self.hay_aviso_texto or self.imagenes or self.texto.get("1.0", "end-1c"):
            return
        if revisar_foco and self.tiene_foco(self.texto):
            return
        self.sin_deshacer(lambda: self.texto.insert("1.0", AVISO_TEXTO, ("aviso",)))
        self.hay_aviso_texto = True

    def quitar_aviso_texto(self, evento=None):
        if not self.hay_aviso_texto:
            return
        self.hay_aviso_texto = False
        rango = self.texto.tag_ranges("aviso")
        if rango:
            self.sin_deshacer(lambda: self.texto.delete(rango[0], rango[-1]))

    def sin_deshacer(self, accion):
        self.texto.config(undo=False)
        try:
            accion()
        finally:
            self.texto.config(undo=True)

    def leer_titulo(self):
        return "" if self.hay_aviso else self.titulo.get()

    def leer_texto(self):
        return "" if self.hay_aviso_texto else self.texto.get("1.0", "end-1c")

    def al_soltar_tecla(self, evento=None):
        self.al_escribir()
        self.programar_recolocar()
        self.mostrar_letra_actual()

    def esta_vacia(self):
        return not self.leer_titulo().strip() and not self.leer_texto().strip() and not self.imagenes

    def todas_vacias(self):
        self.guardar_estado_pestana()
        return not any(pestana_tiene_contenido(p) for p in self.pestanas)

    def tiene_contenido_sin_fijar(self):
        self.guardar_estado_pestana()
        return any(not p.get("fijada") and pestana_tiene_contenido(p) for p in self.pestanas)


    def alternar_minimizar(self):
        if self.minimizada:
            self.restaurar(animar=False)
        self.app.minimizar_nota(self)

    def minimizar(self, animar=True):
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
        if not self.minimizada:
            return
        for parte in (self.titulo, self.linea, self.texto):
            parte.pack_forget()
        self.esquina.place_forget()
        self.mostrar_etiqueta(self.leer_titulo() or SIN_TITULO)

    def restaurar(self, animar=True):
        self.mostrar_contenido()
        self.mostrar_pestanas()
        self.minimizada = False
        if animar:
            self.animar_alto(self.alto)
        else:
            self.detener_animacion_alto()
            self.ventana.geometry(f"{self.ancho}x{self.alto}")

    def animar_alto(self, hasta, al_terminar=None):
        self.detener_animacion_alto()
        desde = self.ventana.winfo_height()

        def paso(numero):
            self.animacion_alto = None
            if not self.ventana.winfo_exists():
                return
            alto = round(desde + (hasta - desde) * curva_suave(numero / PASOS_ENROLLAR))
            self.ventana.geometry(f"{self.ancho}x{alto}")
            if numero < PASOS_ENROLLAR:
                self.animacion_alto = self.ventana.after(MS_POR_PASO, paso, numero + 1)
            elif al_terminar:
                al_terminar()

        paso(1)

    def detener_animacion_alto(self):
        if self.animacion_alto:
            self.ventana.after_cancel(self.animacion_alto)
            self.animacion_alto = None

    def mostrar_contenido(self):
        self.titulo.pack(fill="x", padx=12, pady=(8, 0))
        self.linea.pack(fill="x", padx=12, pady=(3, 0))
        self.texto.pack(fill="both", expand=True)
        self.esquina.place(relx=1, rely=1, anchor="se")


    def alternar_maximizar(self):
        if self.maximizada:
            self.volver_tamano()
        else:
            self.maximizar()

    def maximizar(self):
        if self.minimizada:
            self.restaurar(animar=False)
        self.cerrar_colores()
        self.antes_maximizar = (self.x, self.y, self.ancho, self.alto)
        izquierda, arriba, derecha, abajo = area_de_trabajo(self.ventana, self.x + self.ancho // 2, self.y + 10)
        self.x, self.y = izquierda, arriba
        self.ancho, self.alto = derecha - izquierda, abajo - arriba
        self.ventana.geometry(f"{self.ancho}x{self.alto}+{self.x}+{self.y}")
        self.maximizada = True
        self.programar_redibujo()

    def volver_tamano(self):
        if self.minimizada:
            self.restaurar(animar=False)
        self.cerrar_colores()
        self.x, self.y, self.ancho, self.alto = self.antes_maximizar
        self.ventana.geometry(f"{self.ancho}x{self.alto}+{self.x}+{self.y}")
        self.dejar_de_maximizar()
        self.programar_redibujo()

    def dejar_de_maximizar(self):
        self.maximizada = False


    def ocultar(self, hacia=None):
        self.cerrar_colores()
        self.detener_animacion_alto()
        self.quitar_cartel_aviso()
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
        self.ventana.withdraw()
        self.ventana.geometry(f"+{self.x}+{self.y}")
        self.ventana.attributes("-alpha", 1.0)

    def mostrar(self, desde=None):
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
        alto = self.barra.winfo_reqheight() if self.minimizada else self.alto
        return self.ancho, alto


    def alternar_fijar(self):
        pestana = self.pestanas[self.actual]
        pestana["fijada"] = not pestana.get("fijada")
        self.aplicar_color()
        self.app.guardar_fijadas()
        self.avisar("Pestaña fijada 📌" if pestana["fijada"] else "Pestaña sin fijar")

    def tiene_fijadas(self):
        return any(p.get("fijada") for p in self.pestanas)

    def estado(self):
        self.guardar_estado_pestana()
        fijadas = [p for p in self.pestanas if p.get("fijada")]
        abierta = self.pestanas[self.actual]
        actual = next((i for i, p in enumerate(fijadas) if p is abierta), 0)
        x, y, ancho, alto = (self.antes_maximizar if self.maximizada
                             else (self.x, self.y, self.ancho, self.alto))
        return {"pestanas": fijadas, "actual": actual, "x": x, "y": y, "ancho": ancho, "alto": alto,
                "minimizada": self.minimizada, "maximizada": self.maximizada}

    def guardar_cerrada(self, pestana):
        if not any(grupo is self.cerradas for grupo in self.app.fijadas_cerradas):
            self.cerradas = {**self.estado(), "pestanas": [], "actual": 0,
                             "minimizada": False, "maximizada": False}
            self.app.fijadas_cerradas.append(self.cerradas)
        self.cerradas["pestanas"].append(pestana)


    def empezar_mover(self, evento):
        self.cerrar_colores()
        self.dx = evento.x_root - self.x
        self.dy = evento.y_root - self.y

    def mover(self, evento):
        if self.maximizada:
            _, _, self.ancho, self.alto = self.antes_maximizar
            self.dx = min(self.dx, self.ancho - 60)
            self.ventana.geometry(f"{self.ancho}x{self.tamano_visible()[1]}")
            self.dejar_de_maximizar()
            self.programar_redibujo()
        self.x = evento.x_root - self.dx
        self.y = evento.y_root - self.dy
        self.ventana.geometry(f"+{self.x}+{self.y}")
        self.colocar_cartel_aviso()


    def empezar_redimensionar(self, evento):
        self.inicio_redimensionar = (evento.x_root, evento.y_root, self.ancho, self.alto)

    def redimensionar(self, evento):
        if not self.inicio_redimensionar:
            return
        x0, y0, ancho0, alto0 = self.inicio_redimensionar
        self.ancho = max(ANCHO_MINIMO, ancho0 + evento.x_root - x0)
        self.alto = max(ALTO_MINIMO, alto0 + evento.y_root - y0)
        self.dejar_de_maximizar()
        self.ventana.geometry(f"{self.ancho}x{self.alto}")
        self.programar_redibujo()

    def programar_redibujo(self, espera=ESPERA_REDIBUJO):
        if self.redibujo_pendiente:
            self.ventana.after_cancel(self.redibujo_pendiente)
        self.redibujo_pendiente = self.ventana.after(espera, self.redibujar_pestanas)

    def redibujar_pestanas(self):
        self.redibujo_pendiente = None
        if self.ventana.winfo_exists():
            self.dibujar_pestanas()


    def borrar(self):
        self.cerrar_colores()
        if self.tiene_contenido_sin_fijar():
            self.preguntar("¿Cerrar la nota? Lo que no guardaste se perderá", self.confirmar_borrar)
        elif self.tiene_fijadas():
            self.preguntar("¿Cerrar la nota? Sus pestañas fijadas 📌 volverán al abrir la app",
                           self.confirmar_borrar)
        else:
            self.confirmar_borrar()

    def confirmar_borrar(self):
        if self.tiene_fijadas():
            estado = self.estado()
            if any(grupo is self.cerradas for grupo in self.app.fijadas_cerradas):
                self.cerradas.update({**estado, "pestanas": estado["pestanas"] + self.cerradas["pestanas"]})
            else:
                self.app.fijadas_cerradas.append(estado)
        self.cerrar_nota()

    def cerrar_nota(self):
        if self not in self.app.notas:
            return
        self.cerrar_colores()
        for nombre in self.PENDIENTES:
            pendiente = getattr(self, nombre)
            if pendiente:
                self.ventana.after_cancel(pendiente)
                setattr(self, nombre, None)
        self.app.detener_animacion(self)
        self.app.notas.remove(self)
        self.ventana.destroy()
        self.franja = self.pregunta = self.cartel_aviso = None
        self.app.guardar_fijadas()
        self.app.actualizar_manija()


    def preguntar(self, pregunta, al_aceptar, texto_aceptar="Cerrar", texto_cancelar="Cancelar"):
        if self.minimizada:
            self.restaurar(animar=False)
        self.cerrar_colores()
        self.pregunta = (pregunta, al_aceptar, texto_aceptar, texto_cancelar)
        self.dibujar_pregunta()

    def dibujar_pregunta(self, enfocar=True):
        if self.franja:
            self.franja.destroy()
        pregunta, _, texto_aceptar, texto_cancelar = self.pregunta
        t = tema(self.color)
        self.franja = tk.Frame(self.ventana, bg=t.franja, padx=10, pady=7, takefocus=1)
        self.franja.pack(side="bottom", fill="x", before=self.titulo)

        def boton(texto, fondo, letra, encima, accion):
            b = tk.Label(self.franja, text=texto, bg=fondo, fg=letra, font=(FUENTE_UI, 9, "bold"),
                         padx=12, pady=3, cursor="hand2")
            b.pack(side="right", padx=(6, 0))
            b.bind("<Button-1>", lambda e: accion())
            b.bind("<Enter>", lambda e: b.config(bg=encima))
            b.bind("<Leave>", lambda e: b.config(bg=fondo))

        boton(texto_aceptar, t.boton_fuerte, COLOR_BOTON_FUERTE, t.encima_boton_fuerte, self.aceptar_pregunta)
        boton(texto_cancelar, t.franja, t.texto, t.encima_franja, self.cerrar_pregunta)
        ancho_texto = max(80, self.ancho - self.columna.winfo_reqwidth() - 170)
        tk.Label(self.franja, text=pregunta, bg=t.franja, fg=t.texto, font=(FUENTE_UI, 9),
                 anchor="w", justify="left", wraplength=ancho_texto).pack(side="left", fill="x", expand=True)

        self.franja.bind("<Escape>", lambda e: self.cerrar_pregunta())
        self.franja.bind("<Return>", lambda e: self.aceptar_pregunta())
        self.franja.bind("<KP_Enter>", lambda e: self.aceptar_pregunta())
        if enfocar:
            self.franja.focus_force()

    def aceptar_pregunta(self):
        if not self.pregunta:
            return "break"
        accion = self.pregunta[1]
        self.cerrar_pregunta(devolver_foco=False)
        accion()
        return "break"

    def cerrar_pregunta(self, devolver_foco=True):
        if self.franja:
            self.franja.destroy()
        self.franja = self.pregunta = None
        if devolver_foco:
            self.devolver_foco()
        return "break"


    def despues_de_editar(self, widget):
        if isinstance(widget, tk.Text):
            self.al_escribir()
            self.programar_recolocar()
        else:
            self.dibujar_pestanas()

    def eliminar_seleccion(self):
        parte = self.parte_menu
        if isinstance(parte, tk.Text):
            if not parte.tag_ranges("sel"):
                return
            parte.edit_separator()
            parte.delete("sel.first", "sel.last")
            parte.edit_separator()
        elif parte.selection_present():
            parte.delete("sel.first", "sel.last")
        else:
            return
        self.despues_de_editar(parte)

    def seleccionar_todo_menu(self):
        parte = self.parte_menu
        if isinstance(parte, tk.Text):
            self.seleccionar_todo()
        else:
            parte.selection_range(0, "end")
            parte.icursor("end")

    def copiar(self, widget, cortar=False):
        if isinstance(widget, tk.Text):
            if not widget.tag_ranges("sel"):
                return "break"
            seleccion = widget.get("sel.first", "sel.last")
        else:
            if not widget.selection_present():
                return "break"
            seleccion = widget.get()[widget.index("sel.first"):widget.index("sel.last")]
        if not escribir_portapapeles(seleccion, widget):
            return None
        if cortar:
            if isinstance(widget, tk.Text):
                widget.edit_separator()
                widget.delete("sel.first", "sel.last")
                widget.edit_separator()
            else:
                widget.delete("sel.first", "sel.last")
            self.despues_de_editar(widget)
        return "break"

    def pegar_texto(self, widget):
        texto = leer_portapapeles()
        if isinstance(widget, tk.Text):
            self.quitar_aviso_texto()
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
        else:
            if widget.selection_present():
                widget.icursor("sel.first")
                widget.delete("sel.first", "sel.last")
            widget.insert("insert", texto.replace("\r", "").replace("\n", " "))
        self.despues_de_editar(widget)
        return "break"

    def al_pegar(self, evento):
        self.antes_de_escribir(evento)
        return self.pegar_imagen()


    def pegar_imagen(self, evento=None):
        try:
            copiado = ImageGrab.grabclipboard()
        except (OSError, NotImplementedError, ValueError, TypeError):
            return self.pegar_texto(self.texto)
        if isinstance(copiado, list):
            for ruta in copiado:
                try:
                    copiado = abrir_imagen(ruta)
                    break
                except (OSError, ValueError):
                    continue
        if not isinstance(copiado, Image.Image):
            return self.pegar_texto(self.texto)
        self.insertar_imagen(copiado)
        return "break"

    def insertar_desde_archivo(self):
        ruta = filedialog.askopenfilename(parent=self.ventana, title="Insertar imagen", filetypes=TIPOS_IMAGEN)
        if not ruta:
            return
        try:
            imagen = abrir_imagen(ruta)
        except (OSError, ValueError):
            messagebox.showerror("Error", "No se pudo abrir esa imagen.", parent=self.ventana)
            return
        self.insertar_imagen(imagen)

    def insertar_imagen(self, imagen):
        if self.minimizada:
            self.restaurar(animar=False)
        self.quitar_aviso_texto()
        imagen = preparar_imagen(imagen)
        self.texto.update_idletasks()
        ancho = min(imagen.width, max(60, self.texto.winfo_width() - 40))
        caja = self.texto.bbox("insert")
        x = caja[0] if caja else 12
        nueva = ImagenNota(self, imagen, ancho, self.texto.index("insert"), x, 0)
        self.imagenes.append(nueva)
        nueva.colocar()
        nueva.seleccionar()

    def cargar_imagenes(self, guardadas):
        for imagen in self.imagenes:
            imagen.quitar()
        self.imagenes = []
        for datos in guardadas:
            try:
                nueva = ImagenNota(self, texto_a_imagen(datos["png"]), int(datos["ancho"]),
                                   f"1.0+{int(datos['ancla'])}c", int(datos["x"]), int(datos["y"]),
                                   datos=datos["png"])
            except (KeyError, ValueError, TypeError, OSError):
                continue
            self.imagenes.append(nueva)
        self.programar_recolocar()

    def leer_imagenes(self):
        return [imagen.datos_para_guardar() for imagen in self.imagenes]

    def deseleccionar_imagenes(self):
        for imagen in self.imagenes:
            imagen.deseleccionar()

    def programar_recolocar(self):
        if self.imagenes and not self.recolocar_pendiente:
            self.recolocar_pendiente = self.ventana.after_idle(self.recolocar_imagenes)

    def recolocar_imagenes(self):
        self.recolocar_pendiente = None
        if not self.texto.winfo_exists():
            return
        for imagen in self.imagenes:
            if not imagen.arrastre:
                imagen.colocar()

    def y_de_marca(self, marca):
        arriba = self.texto.index("@0,0")
        linea = self.texto.dlineinfo(arriba)
        if not linea:
            return None
        distancia = self.texto.count(arriba, marca, "ypixels")
        if isinstance(distancia, tuple):
            distancia = distancia[0]
        return linea[1] + (distancia or 0)


    def al_escribir(self, evento=None):
        if self.links_pendiente:
            self.ventana.after_cancel(self.links_pendiente)
        self.links_pendiente = self.ventana.after(ESPERA_LINKS, self.marcar_links)

    def marcar_links(self):
        self.links_pendiente = None
        if not self.texto.winfo_exists():
            return
        self.texto.tag_remove("link", "1.0", "end")
        self.texto.tag_remove("link_encima", "1.0", "end")
        for encontrado in PATRON_LINK.finditer(self.leer_texto()):
            link = encontrado.group().rstrip(SIGNOS_FINAL_LINK)
            inicio = encontrado.start()
            self.texto.tag_add("link", f"1.0+{inicio}c", f"1.0+{inicio + len(link)}c")

    def rango_link(self, evento):
        posicion = self.texto.index(f"@{evento.x},{evento.y}")
        return self.texto.tag_prevrange("link", f"{posicion}+1c") or None

    def resaltar_link(self, evento):
        self.texto.config(cursor="hand2")
        rango = self.rango_link(evento)
        if rango:
            self.texto.tag_add("link_encima", *rango)

    def quitar_resaltado(self, evento=None):
        self.texto.config(cursor="xterm")
        self.texto.tag_remove("link_encima", "1.0", "end")

    def abrir_link(self, evento):
        rango = self.rango_link(evento)
        if not rango:
            return None
        link = self.texto.get(*rango)
        if link.startswith("www."):
            link = "https://" + link
        webbrowser.open(link)
        return "break"


    def guardar_en_archivo(self):
        self.cerrar_colores()

        titulo = self.leer_titulo()
        if not titulo.strip():
            messagebox.showwarning(NOMBRE_APP, "Escribe un título antes de guardar la nota.", parent=self.ventana)
            if self.minimizada:
                self.restaurar()
            self.titulo.focus_force()
            return

        if not self.ruta or not os.path.isdir(os.path.dirname(self.ruta)):
            ruta = filedialog.asksaveasfilename(
                parent=self.ventana, title="Guardar nota", initialdir=self.app.carpeta_dialogo(),
                initialfile=nombre_de_archivo(titulo) + EXTENSION, defaultextension=EXTENSION,
                filetypes=TIPOS_ARCHIVO)
            if not ruta:
                return
            self.ruta = ruta

        contenido = {
            "titulo": titulo,
            "texto": self.leer_texto(),
            "color": self.color,
            "fuente": self.fuente,
            "tamano": self.tamano,
            "estilos": self.leer_estilos(),
            "imagenes": self.leer_imagenes(),
        }
        try:
            escribir_seguro(self.ruta, json.dumps(contenido, ensure_ascii=False, indent=2))
        except OSError:
            messagebox.showerror("Error", "No se pudo guardar la nota.", parent=self.ventana)
            self.ruta = None
            return

        self.app.recordar_carpeta(self.ruta)
        self.guardar_estado_pestana()
        self.avisar("Guardado")

    def abrir_rapido(self, evento=None):
        self.cerrar_colores()
        self.app.abrir_nota_guardada(self)
        return "break"

    def guardar_rapido(self, evento=None):
        self.guardar_en_archivo()
        return "break"

    def cargar_contenido(self, guardado, ruta):
        cargada = pestana_nueva({**guardado, "ruta": ruta})
        cargada.pop("fijada")
        self.pestanas[self.actual].update(cargada)
        self.cargar_pestana(self.actual)


    def avisar(self, mensaje):
        if self.minimizada or self.oculta:
            return
        self.quitar_cartel_aviso()
        self.cartel_aviso = tk.Toplevel(self.ventana)
        self.cartel_aviso.overrideredirect(True)
        self.cartel_aviso.attributes("-topmost", True)
        self.cartel_aviso.config(bg=COLOR_CARTEL)
        tk.Label(self.cartel_aviso, text=f"✓  {mensaje}", bg=COLOR_CARTEL, fg=COLOR_TEXTO_CARTEL,
                 font=(FUENTE_UI, 9), padx=14, pady=6).pack()
        self.colocar_cartel_aviso()
        redondear_esquinas(self.cartel_aviso)
        self.aviso_pendiente = self.ventana.after(DURACION_AVISO, self.desvanecer_aviso, 1)

    def colocar_cartel_aviso(self):
        if not self.cartel_aviso:
            return
        self.cartel_aviso.update_idletasks()
        ancho, alto = self.tamano_visible()
        x = self.x + (ancho - self.cartel_aviso.winfo_reqwidth()) // 2
        y = self.y + alto - self.cartel_aviso.winfo_reqheight() - 18
        self.cartel_aviso.geometry(f"+{x}+{y}")

    def desvanecer_aviso(self, paso):
        self.aviso_pendiente = None
        if not self.cartel_aviso:
            return
        if paso >= PASOS_DESVANECER:
            self.quitar_cartel_aviso()
            return
        self.cartel_aviso.attributes("-alpha", 1 - paso / PASOS_DESVANECER)
        self.aviso_pendiente = self.ventana.after(MS_POR_PASO * 2, self.desvanecer_aviso, paso + 1)

    def quitar_cartel_aviso(self):
        if self.aviso_pendiente:
            self.ventana.after_cancel(self.aviso_pendiente)
            self.aviso_pendiente = None
        if self.cartel_aviso:
            self.cartel_aviso.destroy()
            self.cartel_aviso = None


class App:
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
            "actualizacion": self.ofrecer_actualizacion,
            "actualizacion_lista": self.instalar_actualizacion,
            "actualizacion_fallo": self.fallo_actualizacion,
        }

        self.fuentes = sorted({f for f in tkfont.families() if not f.startswith("@")}, key=str.lower)
        fuentes_instaladas = set(self.fuentes)
        self.fuente_iconos = next((f for f in FUENTES_ICONOS if f in fuentes_instaladas), None)

        self.teclas, self.ultima_carpeta = self.cargar_configuracion()
        self.ventana_config = None

        self.manija = None
        self.cuerpo_manija = None
        self.fotos_manija = []
        self.punto_manija = None
        self.manija_centro = self.manija_arriba = self.manija_y = 0
        self.bajada_manija = None
        self.lista_manija = None
        self.fotos_lista = []
        self.revision_lista = None
        self.animaciones = {}
        self.animacion_notas = None

        self.ultimo_guardado = None
        self.archivos_imagen = {}
        self.imagenes_escritas = set()
        self.fijadas_cerradas = []

        self.actualizacion = None
        self.instalador = None
        self.descargando = False

        self.hilo_atajo = None
        threading.Thread(target=self.escuchar_atajo, daemon=True).start()
        threading.Thread(target=self.escuchar_otras_copias, args=(servidor,), daemon=True).start()
        self.raiz.after(INTERVALO_AVISOS, self.revisar_avisos)

        self.raiz.bind_all("<ButtonPress>", self.clic_global, add="+")

        self.crear_icono_bandeja()

        fijadas = self.cargar_fijadas()
        if len(fijadas) > MAX_NOTAS:
            sobrantes = fijadas[MAX_NOTAS - 1:]
            juntas = {**sobrantes[0], "pestanas": [p for d in sobrantes for p in d["pestanas"]], "actual": 0}
            fijadas = fijadas[:MAX_NOTAS - 1] + [juntas]
        for datos in fijadas:
            self.notas.append(Nota(self, datos))
        if not self.notas and "--inicio" not in sys.argv:
            self.nueva_nota()
        self.raiz.after(INTERVALO_FIJADAS, self.revisar_fijadas)
        if getattr(sys, "frozen", False):
            self.raiz.after(ESPERA_ACTUALIZACION, self.buscar_actualizacion)

    def clic_global(self, evento):
        for nota in self.notas:
            nota.menu.clic_fuera(evento)


    def posicion_nueva(self):
        posicion = POSICION_INICIAL + SEPARACION_NOTAS * len(self.notas)
        return posicion, posicion

    def nueva_nota(self):
        x, y = self.posicion_nueva()
        datos = {"x": x, "y": y}

        abiertas = set()
        for otra in self.notas:
            otra.guardar_estado_pestana()
            abiertas.update(clave_pestana(p) for p in otra.pestanas)
        recuperadas = []
        for pestana in (p for estado in self.fijadas_cerradas for p in estado["pestanas"]):
            clave = clave_pestana(pestana)
            if clave not in abiertas:
                abiertas.add(clave)
                recuperadas.append(pestana)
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
        ventana_padre = nota_actual.ventana
        ruta = filedialog.askopenfilename(parent=ventana_padre, title="Abrir nota guardada",
                                          initialdir=self.carpeta_dialogo(), filetypes=TIPOS_ARCHIVO)
        if not ruta:
            return
        guardado = leer_json(ruta)
        if not isinstance(guardado, dict):
            messagebox.showerror("Error", "No se pudo abrir ese archivo.", parent=ventana_padre)
            return
        self.recordar_carpeta(ruta)

        if self.ir_a_pestana_abierta(ruta):
            return
        if any(mismo_archivo(p.get("ruta"), ruta)
               for estado in self.fijadas_cerradas for p in estado["pestanas"]):
            self.nueva_nota()
            self.ir_a_pestana_abierta(ruta)
            return

        if nota_actual.esta_vacia():
            nota_actual.cargar_contenido(guardado, ruta)
        else:
            nota_actual.nueva_pestana({**guardado, "ruta": ruta, "fijada": False})

    def ir_a_pestana_abierta(self, ruta):
        for nota in self.notas:
            nota.guardar_estado_pestana()
            for numero, pestana in enumerate(nota.pestanas):
                if mismo_archivo(pestana.get("ruta"), ruta):
                    nota.mostrar()
                    if nota.minimizada:
                        nota.restaurar()
                    nota.cambiar_pestana(numero)
                    nota.ventana.focus_force()
                    nota.avisar("Ya estaba abierta")
                    return True
        return False


    def escuchar_atajo(self):
        w = win32()
        if not w:
            return
        user32 = w.user32
        self.hilo_atajo = w.kernel32.GetCurrentThreadId()
        avisos_atajos = {1: "nueva_nota", 2: "alternar_notas"}

        def registrar():
            for numero, aviso in avisos_atajos.items():
                user32.UnregisterHotKey(None, numero)
                letra = self.teclas[aviso]
                if not user32.RegisterHotKey(None, numero, MOD_CONTROL | MOD_ALT | MOD_NOREPEAT, ord(letra)):
                    self.avisos.put(f"atajo_ocupado:{letra}")

        registrar()
        mensaje = ctypes.wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(mensaje), None, 0, 0) > 0:
            if mensaje.message == WM_HOTKEY and mensaje.wParam in avisos_atajos:
                self.avisos.put(avisos_atajos[mensaje.wParam])
            elif mensaje.message == WM_CAMBIAR_ATAJOS:
                registrar()

    def escuchar_otras_copias(self, servidor):
        while True:
            try:
                conexion, _ = servidor.accept()
            except OSError:
                return
            with conexion:
                conexion.settimeout(2)
                try:
                    if conexion.recv(32) == MENSAJE_NUEVA_NOTA:
                        self.avisos.put("nueva_nota")
                except OSError:
                    pass

    def revisar_avisos(self):
        while True:
            try:
                aviso = self.avisos.get_nowait()
            except queue.Empty:
                break
            if aviso in self.acciones:
                self.acciones[aviso]()
            elif aviso.startswith("atajo_ocupado:"):
                letra = aviso.split(":", 1)[1]
                messagebox.showwarning(NOMBRE_APP, f"El atajo Ctrl + Alt + {letra} ya lo usa otro programa.",
                                       parent=self.ventana_visible())
        self.raiz.after(INTERVALO_AVISOS, self.revisar_avisos)


    def cargar_fijadas(self):
        fijadas = leer_json(ARCHIVO_FIJADAS)
        if not isinstance(fijadas, list):
            return []
        notas = [d for d in fijadas if isinstance(d, dict) and d.get("pestanas")]
        self.traer_imagenes(notas)

        vistas = set()
        sin_repetir = []
        for nota in notas:
            pestanas = []
            for pestana in nota["pestanas"]:
                if not isinstance(pestana, dict):
                    continue
                clave = clave_pestana(pestana)
                if clave not in vistas:
                    vistas.add(clave)
                    pestanas.append(pestana)
            if pestanas:
                nota["pestanas"] = pestanas
                nota["actual"] = min(nota.get("actual", 0), len(pestanas) - 1)
                sin_repetir.append(nota)
        return sin_repetir

    def guardar_fijadas(self):
        abiertas = [nota.estado() for nota in self.notas if nota.tiene_fijadas()]
        livianas = self.sacar_imagenes(abiertas + self.fijadas_cerradas)
        contenido = json.dumps(livianas, ensure_ascii=False, indent=2)
        if contenido == self.ultimo_guardado:
            return
        try:
            escribir_seguro(ARCHIVO_FIJADAS, contenido)
        except OSError:
            return
        self.ultimo_guardado = contenido
        self.limpiar_imagenes(livianas)

    def revisar_fijadas(self):
        self.guardar_fijadas()
        self.raiz.after(INTERVALO_FIJADAS, self.revisar_fijadas)

    def sacar_imagenes(self, notas):
        return [{**nota, "pestanas": [{**p, "imagenes": [self.imagen_a_archivo(i) for i in p.get("imagenes", [])]}
                                      for p in nota.get("pestanas", [])]}
                for nota in notas]

    def imagen_a_archivo(self, imagen):
        datos = imagen.get("png")
        if datos is None:
            return imagen
        nombre = self.archivos_imagen.get(datos)
        if nombre is None:
            nombre = hashlib.sha1(datos.encode("ascii")).hexdigest()[:20] + ".png"
            self.archivos_imagen[datos] = nombre
        if nombre not in self.imagenes_escritas:
            ruta = os.path.join(CARPETA_IMAGENES, nombre)
            if not os.path.exists(ruta):
                try:
                    os.makedirs(CARPETA_IMAGENES, exist_ok=True)
                    with open(ruta, "wb") as f:
                        f.write(base64.b64decode(datos))
                except OSError:
                    return imagen
            self.imagenes_escritas.add(nombre)
        sin_datos = {clave: valor for clave, valor in imagen.items() if clave != "png"}
        return {**sin_datos, "archivo": nombre}

    def traer_imagenes(self, notas):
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
                            continue
                    completas.append(imagen)
                pestana["imagenes"] = completas

    def limpiar_imagenes(self, notas):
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
            self.imagenes_escritas.discard(nombre)


    def cargar_configuracion(self):
        teclas = {"nueva_nota": TECLA_RAPIDA, "alternar_notas": TECLA_OCULTAR}
        guardado = leer_json(ARCHIVO_CONFIG)
        if not isinstance(guardado, dict):
            return teclas, None
        for aviso in teclas:
            if guardado.get(aviso) in TECLAS_PERMITIDAS:
                teclas[aviso] = guardado[aviso]
        carpeta = guardado.get("ultima_carpeta")
        return teclas, carpeta if isinstance(carpeta, str) else None

    def guardar_configuracion(self, avisar_error=True):
        try:
            escribir_seguro(ARCHIVO_CONFIG, json.dumps({**self.teclas, "ultima_carpeta": self.ultima_carpeta},
                                                       indent=2, ensure_ascii=False))
        except OSError:
            if avisar_error:
                messagebox.showerror("Error", "No se pudo guardar la configuración.", parent=self.ventana_visible())

    def carpeta_dialogo(self):
        if self.ultima_carpeta and os.path.isdir(self.ultima_carpeta):
            return self.ultima_carpeta
        return carpeta_notas()

    def recordar_carpeta(self, ruta):
        carpeta = os.path.dirname(os.path.abspath(ruta))
        if carpeta != self.ultima_carpeta:
            self.ultima_carpeta = carpeta
            self.guardar_configuracion(avisar_error=False)

    def abrir_configuracion(self, ventana_padre):
        if self.ventana_config and self.ventana_config.winfo_exists():
            self.ventana_config.lift()
            self.ventana_config.focus_force()
            return

        ventana = tk.Toplevel(self.raiz)
        self.ventana_config = ventana
        ventana.title("Configuración")
        ventana.resizable(False, False)
        ventana.attributes("-topmost", True)
        ventana.config(padx=16, pady=12)
        ventana.geometry(f"+{ventana_padre.winfo_rootx() + 20}+{ventana_padre.winfo_rooty() + 40}")

        tk.Label(ventana, text="Atajos de teclado", font=(FUENTE_UI, 11, "bold")).grid(
            row=0, column=0, columnspan=3, sticky="w", pady=(0, 8))

        listas = {}
        filas = (("nueva_nota", "Nueva nota:"), ("alternar_notas", "Ocultar / mostrar notas:"))
        for fila, (aviso, texto) in enumerate(filas, start=1):
            tk.Label(ventana, text=texto, font=(FUENTE_UI, 10)).grid(row=fila, column=0, sticky="w", pady=3)
            tk.Label(ventana, text="Ctrl + Alt +", font=(FUENTE_UI, 10)).grid(row=fila, column=1, padx=(10, 4))
            lista = ttk.Combobox(ventana, values=TECLAS_PERMITIDAS, width=4, state="readonly")
            lista.config(postcommand=lambda l=lista: lista_encima(l))
            lista.set(self.teclas[aviso])
            lista.grid(row=fila, column=2, sticky="w")
            listas[aviso] = lista

        botones = tk.Frame(ventana)
        botones.grid(row=3, column=0, columnspan=3, sticky="e", pady=(12, 0))

        def por_defecto():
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
        self.teclas.update(nuevas)
        self.guardar_configuracion()
        w = win32()
        if w and self.hilo_atajo:
            w.user32.PostThreadMessageW(self.hilo_atajo, WM_CAMBIAR_ATAJOS, 0, 0)


    def crear_icono_bandeja(self):
        def avisar(aviso):
            return lambda: self.avisos.put(aviso)

        menu = pystray.Menu(
            pystray.MenuItem("Mostrar notas", avisar("mostrar_notas"), default=True),
            pystray.MenuItem("Nueva nota", avisar("nueva_nota")),
            pystray.MenuItem("Ocultar notas", avisar("ocultar_notas")),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Salir", avisar("salir")),
        )
        self.icono = pystray.Icon(NOMBRE_APP, imagen_icono(), NOMBRE_APP, menu)
        self.icono.run_detached()

    def mostrar_notas(self):
        if not self.notas:
            self.nueva_nota()
            return
        for nota in self.notas:
            if nota.minimizada:
                nota.restaurar()
        self.mostrar_todas()

    def alternar_notas(self):
        if any(not nota.oculta for nota in self.notas):
            self.ocultar_todas()
        else:
            self.mostrar_todas()

    def mostrar_todas(self):
        punto = self.punto_manija
        for nota in self.notas:
            nota.mostrar(desde=punto)
        if self.notas:
            self.notas[-1].ventana.focus_force()

    def minimizar_nota(self, nota):
        self.crear_manija()
        nota.ocultar(hacia=self.punto_manija)
        self.actualizar_manija()

    def ocultar_todas(self):
        if not self.notas:
            return
        self.crear_manija()
        for nota in self.notas:
            if not nota.oculta:
                nota.ocultar(hacia=self.punto_manija)
        self.actualizar_manija()


    def animar_nota(self, nota, hasta, al_terminar=None):
        self.animaciones[nota] = (nota.geom_actual, hasta, time.perf_counter(), al_terminar)
        if not self.animacion_notas:
            self.paso_animacion()

    def detener_animacion(self, nota):
        self.animaciones.pop(nota, None)

    def paso_animacion(self):
        self.animacion_notas = None
        ahora = time.perf_counter()
        terminadas = []
        for nota, (desde, hasta, inicio, al_terminar) in list(self.animaciones.items()):
            if not nota.ventana.winfo_exists():
                self.animaciones.pop(nota, None)
                continue
            avance = min(1.0, (ahora - inicio) / DURACION_OCULTAR)
            curva = curva_suave(avance)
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
            self.animacion_notas = self.raiz.after(MS_ANIMACION_NOTAS, self.paso_animacion)


    def crear_manija(self):
        if self.manija:
            return
        izquierda, arriba, derecha, _ = area_de_trabajo(self.raiz, self.raiz.winfo_screenwidth() // 2, 0)
        self.manija_centro = (izquierda + derecha) // 2
        self.manija_arriba = arriba + 6

        self.manija = tk.Toplevel(self.raiz)
        self.manija.overrideredirect(True)
        self.manija.attributes("-topmost", True)
        self.manija.config(bg=COLOR_MANIJA, cursor="hand2")
        self.cuerpo_manija = tk.Frame(self.manija, bg=COLOR_MANIJA, padx=14, pady=5)
        self.cuerpo_manija.pack()
        self.llenar_manija(self.notas)
        self.manija.bind("<Button-1>", lambda e: self.mostrar_todas())
        self.manija.bind("<Enter>", lambda e: (self.pintar_manija(True), self.mostrar_lista_manija()))
        self.manija.bind("<Leave>", lambda e: self.programar_revision_lista())

        self.manija.update_idletasks()
        inicio = arriba - self.manija.winfo_reqheight()
        self.colocar_manija(inicio)
        redondear_esquinas(self.manija)

        def bajar(numero):
            self.bajada_manija = None
            if not self.manija:
                return
            self.colocar_manija(round(inicio + (self.manija_arriba - inicio) * curva_suave(numero / PASOS_MANIJA)))
            if numero < PASOS_MANIJA:
                self.bajada_manija = self.manija.after(MS_POR_PASO, bajar, numero + 1)

        bajar(1)

    def llenar_manija(self, notas):
        for hijo in self.cuerpo_manija.winfo_children():
            hijo.destroy()
        fondo = self.cuerpo_manija.cget("bg")
        self.fotos_manija = []
        for nota in notas:
            foto = ImageTk.PhotoImage(imagen_circulo(nota.color, DIAMETRO_PUNTO), master=self.manija)
            self.fotos_manija.append(foto)
            tk.Label(self.cuerpo_manija, image=foto, bg=fondo, bd=0).pack(side="left", padx=(0, 3))
        tk.Label(self.cuerpo_manija, text=texto_manija(len(notas)), bg=fondo, fg=COLOR_TEXTO_MANIJA,
                 font=(FUENTE_UI, 10, "bold"), padx=0).pack(side="left", padx=(6, 0))

    def pintar_manija(self, encima):
        if not self.manija:
            return
        fondo = COLOR_MANIJA_ENCIMA if encima else COLOR_MANIJA
        for parte in (self.manija, self.cuerpo_manija, *self.cuerpo_manija.winfo_children()):
            parte.config(bg=fondo)

    def colocar_manija(self, y):
        self.manija.update_idletasks()
        ancho, alto = self.manija.winfo_reqwidth(), self.manija.winfo_reqheight()
        self.manija.geometry(f"+{self.manija_centro - ancho // 2}+{y}")
        self.manija_y = y
        self.punto_manija = (self.manija_centro, self.manija_arriba + alto // 2)

    def actualizar_manija(self):
        if not self.manija:
            return
        ocultas = [nota for nota in self.notas if nota.oculta]
        if not ocultas:
            self.quitar_manija()
            return
        self.llenar_manija(ocultas)
        self.colocar_manija(self.manija_y)
        if self.lista_manija:
            self.quitar_lista_manija()
            self.mostrar_lista_manija()

    def quitar_manija(self):
        if not self.manija:
            return
        self.quitar_lista_manija()
        if self.revision_lista:
            self.raiz.after_cancel(self.revision_lista)
            self.revision_lista = None
        if self.bajada_manija:
            self.manija.after_cancel(self.bajada_manija)
            self.bajada_manija = None
        self.manija.destroy()
        self.manija = self.cuerpo_manija = self.punto_manija = None
        self.fotos_manija = []


    def mostrar_lista_manija(self):
        if self.lista_manija or not self.manija:
            return
        ocultas = [nota for nota in self.notas if nota.oculta]
        if not ocultas:
            return
        self.lista_manija = tk.Toplevel(self.raiz)
        self.lista_manija.overrideredirect(True)
        self.lista_manija.attributes("-topmost", True)
        self.lista_manija.config(bg=COLOR_MANIJA, padx=4, pady=4)
        self.fotos_lista = []
        for nota in ocultas:
            fila = tk.Frame(self.lista_manija, bg=COLOR_MANIJA, cursor="hand2")
            fila.pack(fill="x")
            foto = ImageTk.PhotoImage(imagen_circulo(nota.color, DIAMETRO_PUNTO), master=self.lista_manija)
            self.fotos_lista.append(foto)
            punto = tk.Label(fila, image=foto, bg=COLOR_MANIJA, padx=8)
            punto.pack(side="left")
            nombre = tk.Label(fila, text=acortar(nota.nombre_pestana(nota.actual), 30), bg=COLOR_MANIJA,
                              fg=COLOR_TEXTO_MANIJA, font=(FUENTE_UI, 9), anchor="w", padx=0, pady=5)
            nombre.pack(side="left", fill="x", expand=True, padx=(0, 14))
            partes = (fila, punto, nombre)
            for parte in partes:
                parte.bind("<Enter>", lambda e, p=partes: [x.config(bg=COLOR_MANIJA_ENCIMA) for x in p])
                parte.bind("<Leave>", lambda e, p=partes: [x.config(bg=COLOR_MANIJA) for x in p])
                parte.bind("<Button-1>", lambda e, n=nota: self.mostrar_una(n))
        self.lista_manija.bind("<Leave>", lambda e: self.programar_revision_lista())

        self.lista_manija.update_idletasks()
        ancho = self.lista_manija.winfo_reqwidth()
        y = self.manija_y + self.manija.winfo_reqheight() + 4
        self.lista_manija.geometry(f"+{self.manija_centro - ancho // 2}+{y}")
        redondear_esquinas(self.lista_manija)

    def programar_revision_lista(self):
        if self.revision_lista:
            self.raiz.after_cancel(self.revision_lista)
        self.revision_lista = self.raiz.after(ESPERA_LISTA_MANIJA, self.revisar_lista_manija)

    def revisar_lista_manija(self):
        self.revision_lista = None
        if not self.manija:
            return
        debajo = self.raiz.winfo_containing(*self.raiz.winfo_pointerxy())
        if debajo is not None and (dentro_de(debajo, self.manija) or
                                   (self.lista_manija and dentro_de(debajo, self.lista_manija))):
            return
        self.quitar_lista_manija()
        self.pintar_manija(False)

    def quitar_lista_manija(self):
        if self.lista_manija:
            self.lista_manija.destroy()
            self.lista_manija = None
            self.fotos_lista = []

    def mostrar_una(self, nota):
        self.quitar_lista_manija()
        nota.mostrar(desde=self.punto_manija)
        nota.ventana.focus_force()


    def buscar_actualizacion(self):
        threading.Thread(target=self.consultar_github, daemon=True).start()

    def consultar_github(self):
        pedido = urllib.request.Request(URL_ULTIMA_VERSION, headers={
            "User-Agent": NOMBRE_APP, "Accept": "application/vnd.github+json"})
        try:
            with urllib.request.urlopen(pedido, timeout=10) as respuesta:
                datos = json.load(respuesta)
        except (OSError, ValueError):
            return
        if not isinstance(datos, dict):
            return
        version = str(datos.get("tag_name", "")).lstrip("vV")
        if numero_version(version) <= numero_version(VERSION):
            return
        instalador = next((a.get("browser_download_url") for a in datos.get("assets", [])
                           if isinstance(a, dict) and str(a.get("name", "")).lower().endswith(".exe")), None)
        if not instalador:
            return
        self.actualizacion = (version, instalador)
        self.avisos.put("actualizacion")

    def ofrecer_actualizacion(self):
        nota = next((n for n in self.notas if not n.oculta), None)
        if nota is None:
            self.raiz.after(REINTENTO_AVISO, self.ofrecer_actualizacion)
            return
        version = self.actualizacion[0]
        pregunta = f"Hay una versión nueva ({version}). ¿Actualizar ahora?"
        if any(n.tiene_contenido_sin_fijar() for n in self.notas):
            pregunta += " Lo que no guardaste se perderá"
        nota.preguntar(pregunta, self.descargar_actualizacion,
                       texto_aceptar="Actualizar", texto_cancelar="Después")

    def descargar_actualizacion(self):
        if self.descargando:
            return
        self.descargando = True
        version, enlace = self.actualizacion
        nota = next((n for n in self.notas if not n.oculta), None)
        if nota:
            nota.avisar("Descargando la actualización…")
        ruta = os.path.join(tempfile.gettempdir(), f"Instalar-{NOMBRE_APP}-{version}.exe")

        def descargar():
            try:
                pedido = urllib.request.Request(enlace, headers={"User-Agent": NOMBRE_APP})
                with urllib.request.urlopen(pedido, timeout=60) as respuesta, open(ruta, "wb") as archivo:
                    while True:
                        bloque = respuesta.read(64 * 1024)
                        if not bloque:
                            break
                        archivo.write(bloque)
                self.instalador = ruta
                self.avisos.put("actualizacion_lista")
            except OSError:
                self.avisos.put("actualizacion_fallo")

        threading.Thread(target=descargar, daemon=True).start()

    def instalar_actualizacion(self):
        try:
            subprocess.Popen([self.instalador, *PARAMETROS_INSTALADOR])
        except OSError:
            self.fallo_actualizacion()
            return
        self.salir()

    def fallo_actualizacion(self):
        self.descargando = False
        messagebox.showerror(NOMBRE_APP, "No se pudo descargar la actualización. "
                                         "Se intentará de nuevo la próxima vez que abras la app.",
                             parent=self.ventana_visible())


    def ventana_visible(self):
        return next((nota.ventana for nota in self.notas if not nota.oculta), None)

    def confirmar_salir(self, ventana_padre=None):
        if any(nota.tiene_contenido_sin_fijar() for nota in self.notas):
            if not messagebox.askyesno(NOMBRE_APP,
                                       "¿Salir de Notas-adhesivas?\n"
                                       "Lo que no guardaste con Guardar (en el menú ☰) se perderá.",
                                       parent=ventana_padre or self.ventana_visible()):
                return
        self.salir()

    def salir(self):
        self.guardar_fijadas()
        self.icono.stop()
        self.raiz.destroy()

    def iniciar(self):
        self.raiz.mainloop()


def reservar_puerto():
    servidor = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
        servidor.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
    try:
        servidor.bind((HOST_INTERNO, PUERTO_INTERNO))
        servidor.listen()
        return servidor
    except OSError:
        servidor.close()
        return None


def avisar_a_la_copia_abierta():
    try:
        with socket.create_connection((HOST_INTERNO, PUERTO_INTERNO), timeout=2) as conexion:
            conexion.sendall(MENSAJE_NUEVA_NOTA)
    except OSError:
        pass


def main():
    servidor = reservar_puerto()
    if servidor is None:
        avisar_a_la_copia_abierta()
        sys.exit()
    App(servidor).iniciar()


if __name__ == "__main__":
    main()

# Notas-adhesivas

Notas adhesivas (post-its) para el escritorio de Windows, que quedan siempre a la vista mientras trabajas o estudias.

Es un proyecto de código abierto: cualquiera puede descargarlo, usarlo, revisar cómo está hecho y modificarlo a su gusto.

---

## ¿Qué es?

Notas-adhesivas es una app para tener notas pegadas en el escritorio, como los post-its de papel en la pantalla del computador. Cada nota queda siempre encima de las demás ventanas, así que lo que necesitas recordar (links, tareas, apuntes, una lista de compras) está a la vista sin tener que buscarlo ni cambiar de ventana.

Cada nota puede tener varias pestañas, su propio color, título y tipo de letra, e incluso pantallazos pegados.

## ¿En qué te ayuda?

- Tienes lo importante siempre a la vista: las notas no se esconden detrás de otras ventanas.
- Ordenas tus temas sin llenar la pantalla: una nota puede tener varias pestañas, con colores distintos.
- No pierdes lo que anotaste: las pestañas fijadas con 📌 se guardan solas y vuelven a aparecer cada vez que abres la app.
- No te distrae: con `Ctrl + Alt + B` todas las notas se esconden en una barrita arriba de la pantalla, y con el mismo atajo vuelven.
- Es liviana y privada: no usa internet, no necesita cuenta y todo queda guardado en tu PC.

## Funciones

- Notas siempre encima de las otras ventanas.
- Pestañas que se ordenan arrastrándolas.
- 14 colores para las notas.
- Tipo y tamaño de letra distintos en cada parte del texto, como en Word.
- Pantallazos e imágenes que se pegan con `Ctrl + V` y se mueven o agrandan libremente.
- Links que se abren con un clic.
- Minimizar con animación: la nota sube a una manija arriba de la pantalla.
- Guardar y abrir notas como archivos `.nota` (`Ctrl + S` y `Ctrl + F`). Parten en `Documentos\Notas` y después recuerdan la última carpeta que usaste.
- Atajos desde cualquier programa: `Ctrl + Alt + N` crea una nota y `Ctrl + Alt + B` oculta o muestra todas.
- Menú de clic derecho para copiar, cortar, pegar y deshacer.
- Inicia junto con Windows (se puede desactivar al instalar).

## Cómo se usa

La nota tiene una columna a la izquierda con las herramientas, y arriba las pestañas.

| Botón | Qué hace |
|---|---|
| ☰ | Menú: abrir, guardar, insertar imagen, maximizar y configuración |
| Paleta de colores | Cambia el color de la pestaña abierta |
| 📌 | Fija la pestaña para que vuelva a aparecer al abrir la app |
| Aa | Cambia el tipo y el tamaño de letra |
| + | Crea una pestaña nueva |
| — | Minimiza la nota a la manija de arriba |
| ✕ | Cierra la nota |
| ◢ | Arrástrala para cambiar el tamaño de la nota |

Para mover la nota, agárrala desde la parte vacía de la columna o desde el espacio libre de la barra de arriba. Con doble clic en esas partes la nota se maximiza.

Al dejar el mouse quieto sobre un botón aparece un cartelito que explica qué hace.

## Descarga e instalación

1 Entra a [Releases](https://github.com/Alonozxd/Notas-adhesivas/releases) y descarga el instalador de la última versión.

2 Ábrelo y sigue los pasos. No necesita permisos de administrador.

3 Si Windows muestra "Windows protegió su PC", elige Más información → Ejecutar de todas formas. Aparece porque la app no tiene firma digital, que tiene un costo anual.

## Código abierto: descárgalo y modifícalo

Todo el código está en este repositorio, en el archivo `notas_adhesivas_windows.py`. Puedes descargarlo, revisarlo, cambiar lo que quieras y crear tu propia versión.

Para probarlo desde el código:

1 Instala [Python 3](https://www.python.org).

2 Instala lo que usa la app:
```
pip install pystray pillow
```

3 Ejecútalo:
```
python notas_adhesivas_windows.py
```

Para convertirlo en un programa `.exe` (necesitas `icono.ico` y `version_info.txt` en la misma carpeta):
```
pip install pyinstaller
python -m PyInstaller --noconfirm --windowed --name Notas-adhesivas --icon icono.ico --add-data "icono.ico;." --version-file version_info.txt notas_adhesivas_windows.py
```

Y para crear el instalador, abre `Notas-adhesivas.iss` con [Inno Setup](https://jrsoftware.org/isinfo.php) y aprieta F9.

Si haces una mejora, puedes proponerla con un Pull Request o contar tu idea en [Issues](https://github.com/Alonozxd/Notas-adhesivas/issues).

## Hecho con ayuda de inteligencia artificial

Este proyecto lo desarrollé con ayuda de inteligencia artificial (Claude, de Anthropic). Yo decidí qué hacer y cómo debía verse y funcionar la app. La IA me ayudó a ordenar el código y a probar que todo funcionara bien, sobre todo cuando aparecían errores que no podía arreglar por mi cuenta.

El código está comentado en español, paso a paso, para que cualquiera que esté aprendiendo pueda entender cómo funciona.

## Con qué está hecha

| Herramienta | Para qué se usa |
|---|---|
| [Python 3](https://www.python.org) | Lenguaje en el que está escrita la app |
| Tkinter | Las ventanas, botones y el texto de las notas (viene con Python) |
| [pystray](https://pypi.org/project/pystray/) | El ícono junto al reloj de Windows |
| [Pillow](https://pypi.org/project/pillow/) | Las imágenes y pantallazos de las notas |
| ctypes | Hablar con Windows: atajos de teclado, portapapeles y tamaño de la pantalla |
| [PyInstaller](https://pyinstaller.org) | Convertir el código en un programa `.exe` |
| [Inno Setup](https://jrsoftware.org/isinfo.php) | Crear el instalador |

## Privacidad

- No se conecta a internet. Solo abre tu navegador cuando haces clic en un link de una nota.
- Para saber si ya está abierta usa una conexión interna de tu PC (`127.0.0.1`) que nunca sale a internet.
- Todo se guarda en tu PC: las pestañas fijadas y la configuración en `%APPDATA%\Notas-adhesivas`, y las notas que guardas en archivos `.nota` donde tú elijas.

## Cómo funciona

### Crear una nota
![Crear una nota](gifts/crear-nota.gif)

### Cambiar el color
![Cambiar el color](gifts/cambiar-color.gif)

### Ocultar y mostrar las notas
![Ocultar y mostrar las notas](gifts/ocultar-y-mostrar.gif)

### Actualización automática
![Actualización automática](gifts/actualizacion.gif)

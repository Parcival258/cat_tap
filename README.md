# Gato Teclado

Mascota de escritorio transparente para Windows inspirada en **LittleOne (小只)**: un gato que teclea contigo a dos manos o sostiene su mouse mientras escribes, se duerme si te alejas, ronronea/cierra los ojos feliz si le acaricias la cabeza y te vigila el cursor.

## Cómo ejecutarlo

Haz doble clic en `Iniciar Gato.bat` o ejecuta desde PowerShell:

```powershell
.\.venv\Scripts\python.exe main.py
```

## Funciones incluidas

- **Tecleo con 2 patas o mouse + teclado**: si no estás usando el mouse, usa ambas patas sobre el teclado; en cuanto mueves el mouse, su pata izquierda vuelve a sostenerlo (y gira su ruedita cuando haces scroll).
- **Se duerme y sueña despierto**: tras ~10s de silencio se queda pensando; tras ~25s cierra los ojos, baja la cola y saca burbujas `Z`; al volver a teclear se sacude despierto.
- **Acarícialo**: mantén presionado clic izquierdo sobre su cabeza (sin arrastrar) para que cierre los ojos feliz y saque corazones.
- **Pupilas reactivas**: sus pupilas se dilatan redondas cuando acercas el cursor al gato.
- **Atajos globales**:
  - `Ctrl + Alt + L`: Bloquear / atravesar clics (Modo fantasma).
  - `Ctrl + Alt + P`: Modo privacidad (oculta la tecla exacta al escribir contraseñas o compartir pantalla).

## Controles y personalización (clic derecho)

- **Mover**: Arrastra al gato con clic izquierdo.
- **Menú**: Clic derecho sobre el gato o el ícono de la bandeja:
  - **Pelaje del gato (13 estilos)**: Negro, Tuxedo, Naranja Atigrado, Café Atigrado, Calicó, Siamés, Blanco, Gris Azulado, Gris y Blanco, Naranja y Blanco, Carey (*Tortoiseshell*), Crema y Plateado (*Silver*).
  - **Tema del teclado**: Clásico Blanco/Naranja, Negro/Rojo Gamer, Pastel Rosa/Menta, Morado Synthwave.
  - **Accesorio**: Ninguno, Audífonos gamer, Gorrito tejido, Corbatín rojo, Lentes dorados.
  - **Tamaño y Opacidad**: 75%–160% y 50%–100%.
  - **Sensibilidad del mouse**, **Sonido (Teclado iPhone iOS reciente / Mecánico suave)**, **Tecla flotante**, **Fondo verde para OBS/Stream**.

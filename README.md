# Neurona Artificial — ESP32

**Control Ambiental para Espacios de Silencio y Descanso**

Este proyecto vigila la luz y el ruido de un lugar tranquilo (como una biblioteca, una sala de estudio o una habitación). Utiliza una placa electrónica (**ESP32**) que lee un sensor de luz y un micrófono, evalúa si el ambiente sigue en calma o si hay demasiado ruido y luz al mismo tiempo, y avisa mediante luces, una sirena, una pequeña pantalla y una aplicación en el computador.

> **Importante:** El sistema está pensado para evitar falsas alarmas por ruidos cortos (como una tos) o cambios rápidos de luz. Solo activa la alerta cuando la molestia se mantiene durante un instante.

| Dato | Detalle |
| ----- | ----- |
| **Curso** | Programación II · Universidad Tecnológica de Pereira |
| **Profesor** | Juan Pablo Tabares Cardona |
| **Equipo** | Kevin Pachón Bastidas · Yuli Estefania Chachinoy Jimenez |
| **Objetivo** | Control Ambiental para Espacios de Silencio y Descanso |
| **Manual de usuario** | [Ver Manual de Usuario (PDF)](docs/manual_usuario.pdf) |

![Monitoreo en Vivo — Estado de Alerta](docs/monitoreo_alerta.jpeg)

## Contenido

1. [¿Qué es y qué problema resuelve?](#1-qué-es-y-qué-problema-resuelve)
2. [Puesta en marcha rápida](#2-puesta-en-marcha-rápida)
3. [¿Cómo se comunica el equipo con el computador?](#3-cómo-se-comunica-el-equipo-con-el-computador)
4. [Componentes y conexiones del circuito](#4-componentes-y-conexiones-del-circuito)
5. [¿Cómo funciona paso a paso?](#5-cómo-funciona-paso-a-paso)
6. [Mensajes por internet (MQTT) y cable (USB)](#6-mensajes-por-internet-mqtt-y-cable-usb)
7. [La aplicación del computador](#7-la-aplicación-del-computador)
8. [¿Qué hace cada archivo del proyecto?](#8-qué-hace-cada-archivo-del-proyecto)
9. [Instalación paso a paso](#9-instalación-paso-a-paso)
10. [Solución de problemas comunes](#10-solución-de-problemas-comunes)
11. [Limitaciones y mejoras futuras](#11-limitaciones-y-mejoras-futuras)

## 1. ¿Qué es y qué problema resuelve?

En espacios donde se necesita concentración o descanso, a veces el ruido y la iluminación aumentan poco a poco sin que nadie lo note hasta que el ambiente deja de ser cómodo.

Este sistema se encarga de vigilar esas dos condiciones al mismo tiempo y está dividido en dos partes:

| Parte | ¿Qué hace? |
| ----- | ----- |
| **El dispositivo (ESP32)** | Mide la luz y el sonido del lugar, aprende cuál es el nivel normal al encenderse, muestra los datos en su pantalla LCD y enciende luces y una alarma si el ambiente se vuelve ruidoso e iluminado. |
| **La aplicación del computador** | Muestra en tiempo real qué tanta luz y ruido hay, dibuja gráficas fáciles de leer, guarda un registro de las alertas y permite ajustar la sensibilidad del equipo a distancia. |

**¿Qué se puede hacer con este prototipo?**

* **Funciona solo:** Aunque el computador esté apagado o no haya internet, el dispositivo sigue vigilando el lugar y avisando con sus luces, pantalla y sirena.
* **Dos formas de conexión:** Se puede conectar al computador por cable **USB** (sin necesitar Wi-Fi) o de forma inalámbrica por internet (**MQTT**).
* **Modo Simulador:** Si no tienes el dispositivo físico a la mano, la aplicación trae un simulador integrado para probar cómo funciona todo desde el computador.

## 2. Puesta en marcha rápida

Necesitas un computador con **Windows** y tener instalado **Python** (al instalarlo, recuerda marcar la casilla **«Add python.exe to PATH»**).

1. Enciende el dispositivo ESP32 (conectándolo por cable USB al computador o a un cargador). Al encender, déjalo unos segundos en silencio y con la luz normal del lugar para que aprenda el ambiente base.
2. Descarga este proyecto y haz doble clic en el archivo **`iniciar.bat`**.
   * La primera vez tardará unos minutos mientras prepara todo automáticamente.
3. Cuando se abra la ventana del programa, mira el panel izquierdo en la sección **Conexión Circuito**:
   * Si lo tienes conectado por cable, elige **USB**, selecciona el puerto (por ejemplo `COM3`) y pulsa **Conectar**.
   * Si lo vas a usar por internet, elige **MQTT** y pulsa **Conectar**.
4. Si no tienes el circuito conectado, haz clic en **Simulador y LCD** en el menú izquierdo para probarlo de forma virtual.

## 3. ¿Cómo se comunica el equipo con el computador?

El dispositivo ESP32 es el encargado de medir los sensores y decidir si hay alerta o no. El computador recibe esa información y la muestra en pantalla.

```text
+-----------------------------------+        Por cable USB (local)          +-------------------------------------+
|        DISPOSITIVO ESP32          |  <=================================>  |     APLICACIÓN EN EL COMPUTADOR     |
|     (Sensores, luces y LCD)       |                                       |                                     |
|                                   |       Por internet Wi-Fi (MQTT)       |  • Muestra porcentajes y gráficas   |
|  • Mide luz y sonido              |  <=================================>  |  • Permite cambiar la sensibilidad  |
|  • Decide si hay alerta           |          (broker.hivemq.com)          |  • Guarda historial de alertas      |
|  • Enciende sirena y luces        |                                       |  • Incluye simulador sin hardware   |
+-----------------------------------+                                       +-------------------------------------+
```

* **Por cable USB:** Es la opción más directa y rápida. No necesita Wi-Fi ni internet.
* **Por internet (MQTT):** El dispositivo envía los datos a un servidor gratuito en internet (`broker.hivemq.com`) y la aplicación los lee desde ahí. Así puedes ver lo que pasa en la habitación desde otro computador.

## 4. Componentes y conexiones del circuito

### Piezas utilizadas

| Componente | ¿Para qué sirve? |
| ----- | ----- |
| **Placa ESP32** | Es el «cerebro» del circuito; lee los sensores, hace los cálculos y se conecta al Wi-Fi. |
| **Sensor de luz (LDR)** | Una pequeña pieza que cambia su señal según cuánta luz recibe. |
| **Micrófono** | Capta el nivel de ruido del ambiente. |
| **Pantalla LCD 1602 (I2C)** | Pantalla pequeña de dos renglones que muestra los porcentajes de luz, ruido y si todo está `NORMAL` o en `ALERTA!`. *(Opcional: el sistema funciona incluso si no está conectada)*. |
| **Botón pulsador** | Sirve para decirle al equipo que vuelva a aprender el nivel normal de luz y ruido del lugar. |
| **Luz LED verde y LED roja** | La luz verde brilla más cuando hay ruido; la luz roja brilla según la luz del lugar y se queda encendida fija si hay alerta. |
| **Dos bocinas pequeñas (buzzers)** | Emiten un sonido de sirena alternando dos tonos (uno agudo y otro grave) cuando se activa una alerta. |

### Esquemático de conexiones

![Diagrama esquemático de conexiones](docs/esquematico.jpg)

| Pieza del circuito | Pin de la ESP32 |
| ----- | ----- |
| **Pantalla LCD (cables SDA / SCL)** | `GPIO 21` / `GPIO 22` |
| **Sensor de luz (LDR)** | `GPIO 34` |
| **Micrófono** | `GPIO 35` |
| **Botón de recalibrar** | `GPIO 4` |
| **Luz LED verde / Luz LED roja** | `GPIO 18` / `GPIO 19` |
| **Bocina tono agudo / Bocina tono grave** | `GPIO 23` / `GPIO 25` |

> *Nota: Todos estos números de pines y ajustes se pueden cambiar fácilmente en el archivo `config.py`.*

### Montaje físico en protoboard

| Circuito encendido (estado NORMAL) | Vista general de conexiones |
| :---: | :---: |
| ![Circuito encendido en estado NORMAL](docs/circuito_encendido.jpeg) | ![Vista general del montaje en protoboard](docs/circuito_montaje.jpeg) |

## 5. ¿Cómo funciona paso a paso?

1. **Arranque y aprendizaje inicial (Calibración):**
   Al encenderse, el equipo busca si hay una pantalla LCD conectada. Luego, durante un par de segundos, mide el ruido de fondo y la luz normal de la habitación para tomarlos como punto de partida. *(Por eso es importante mantener el lugar en calma justo al encenderlo)*.

2. **Medición constante:**
   El sensor de luz toma varias lecturas seguidas y las suaviza para evitar saltos bruscos. El micrófono mide las variaciones de sonido en pequeñas pausas de tiempo. Con esto, ambos valores se convierten en una escala del **0% al 100%** (llamados $x_1$ para la luz y $x_2$ para el sonido).

3. **Cálculo de la neurona artificial:**
   El programa combina la luz y el sonido multiplicándolos por su importancia (pesos) y restando un margen de tolerancia (sesgo):

   $$
   z = (x_1 \times \text{Peso Luz}) + (x_2 \times \text{Peso Sonido}) + \text{Sesgo}
   $$

   * Si el resultado $z$ es menor que $0$, el ambiente está **NORMAL**.
   * Si $z$ llega a $0$ o más, significa que la combinación de luz y ruido superó el límite.

4. **Protección contra falsas alarmas:**
   Para que un aplauso aislado o una sombra rápida no disparen la sirena, el equipo exige que la molestia se repita **2 veces seguidas** (`M. ON = 2`) antes de encender la alerta, y que el ambiente vuelva a estar tranquilo **5 veces seguidas** (`M. OFF = 5`) antes de apagarla.

5. **Respuestas visuales y sonoras:**
   * **En estado NORMAL:** La pantalla LCD muestra los porcentajes y la palabra `NORMAL`, las bocinas están en silencio y las luces LED brillan suavemente según el ruido y la luz.
   * **En estado ¡ALERTA!:** La pantalla muestra `ALERTA!`, el LED rojo se enciende al máximo y las dos bocinas suenan alternando tonos como una sirena.

6. **Botón de reinicio ambiental:**
   Si las condiciones del lugar cambian (por ejemplo, se abre una cortina y ahora esa será la luz normal), basta con presionar el botón físico del circuito para que el equipo apague las alarmas y vuelva a aprender el nuevo ambiente.

## 6. Mensajes por internet (MQTT) y cable (USB)

El dispositivo envía sus mediciones al computador **4 veces por segundo** (cada 250 milisegundos).

### Por internet (MQTT)

En el archivo `config.py` de la ESP32 se configuran el nombre y clave del Wi-Fi (`WIFI_SSID` y `WIFI_PASS`), el servidor (`broker.hivemq.com`) y un nombre identificador o prefijo (`neurona_esp32_01`).

| Canal (Tópico) | ¿Quién lo envía? | ¿Qué información lleva? |
| ----- | ----- | ----- |
| `neurona_esp32_01/datos` | ESP32 a Computador | Los valores actuales de luz, sonido, resultado $z$ y si hay alerta (`1`) o no (`0`). |
| `neurona_esp32_01/cmd` | Computador a ESP32 | Órdenes como `RECALIBRAR` o los nuevos valores de sensibilidad. |
| `neurona_esp32_01/estado` | ESP32 a Computador | Avisos de confirmación (`ONLINE`, `RECALIBRADO`, `PARAMS:OK`). |

### Por cable USB

Funciona de la misma manera sin necesidad de configurar Wi-Fi: la ESP32 envía líneas de texto con los datos y recibe las órdenes directamente por el cable.

## 7. La aplicación del computador

La ventana del programa tiene un **menú a la izquierda** que siempre está disponible y **4 pantallas principales**:

* **Panel izquierdo (siempre visible):**
  * **Menú de navegación** para cambiar entre las 4 pantallas.
  * **Parámetros de activación:** Casillas para cambiar qué tanto importa la luz (`Peso luz`), qué tanto importa el sonido (`Peso son.`), la tolerancia (`Sesgo`) y cuántas veces debe repetirse una molestia para encender o apagar la alarma (`M. ON` y `M. OFF`). Al pulsar **Aplicar**, los cambios se guardan y se envían al circuito.
  * **Conexión Circuito:** Permite elegir entre **USB** o **MQTT**, conectarse o desconectarse, y pulsar **Recalibrar Circuito** a distancia.
* **1. Inicio:** Explica de forma resumida qué hace el sistema y sus componentes principales.
* **2. Monitoreo en Vivo:**
  * Muestra **4 tarjetas grandes** con el porcentaje de luz, porcentaje de sonido, el valor $z$ y el estado actual (`NORMAL` en verde o `¡ALERTA!` en rojo).
  * Incluye una **gráfica en movimiento** que dibuja en tiempo real cómo suben y bajan la luz, el sonido y el nivel de activación respecto a la línea roja de alerta.
* **3. Simulador y LCD:** Permite mover barras deslizantes para simular luz y sonido, probar botones rápidos (*Oscuridad*, *Ambiente Normal*, *Disparar Alerta*) o activar un modo automático, mostrando en pantalla una copia exacta de la pantalla LCD, las luces LED y el estado de la sirena.
* **4. Historial de Alertas:** Guarda una tabla con la hora exacta cada vez que el sistema entra en alerta o vuelve a la normalidad, junto con los niveles de luz y sonido de ese momento.

### Capturas de la aplicación

| Pantalla de Inicio | Monitoreo en Vivo (NORMAL) |
| :---: | :---: |
| ![Pantalla de Inicio](docs/pantalla_inicio.jpeg) | ![Monitoreo en Vivo en estado NORMAL](docs/pantalla_monitoreo.jpeg) |
| **Simulador y LCD** | **Historial de Alertas** |
| ![Simulador y LCD](docs/pantalla_simulador.jpeg) | ![Historial de Alertas](docs/Historial.jpeg) |

## 8. ¿Qué hace cada archivo del proyecto?

```text
├── iniciar.bat               # Archivo para abrir la aplicación con doble clic en Windows
├── config.py                 # Guarda los ajustes (pesos, sesgo, servidor MQTT) en el computador
├── neuron.py                 # Hace el cálculo matemático de la neurona y evita falsas alarmas
├── serial_manager.py         # Se encarga de hablar con la ESP32 por el cable USB
├── mqtt_manager.py           # Se encarga de hablar con la ESP32 por internet (MQTT)
├── ui/                       # Carpeta con todas las pantallas de la aplicación del computador
│   ├── dashboard.py          # Archivo principal que abre la ventana y une todas las pantallas
│   ├── sidebar.py            # El menú lateral izquierdo con los botones y ajustes
│   ├── kpis.py               # Las 4 tarjetas de porcentajes y estado en tiempo real
│   ├── chart.py              # La gráfica animada de líneas
│   ├── controls_hw.py        # El simulador y el dibujo de la pantalla LCD virtual
│   ├── view_welcome.py       # La pantalla de Inicio
│   ├── view_history.py       # La tabla del Historial de Alertas
│   └── theme.py              # Los colores oscuros de la aplicación
├── firmware/                 # Archivos que van guardados dentro de la placa ESP32
│   ├── main.py               # El programa principal que arranca todo y repite el ciclo
│   ├── config.py             # Los pines conectados, ajustes de la neurona y clave del Wi-Fi
│   ├── sensors.py            # Lee el sensor de luz y el micrófono, los calibra y limpia el ruido
│   ├── neuron.py             # La misma lógica de decisión que usa el computador
│   ├── actuators.py          # Controla el brillo de las luces LED, la sirena y la pantalla LCD
│   ├── Lcd.py                # Controlador para poder escribir texto en la pantalla LCD
│   └── mqtt_esp32.py         # Conecta la ESP32 al Wi-Fi y envía/recibe los mensajes MQTT
└── docs/                     # Manual de usuario en PDF, esquemático, capturas y fotos del circuito
```

## 9. Instalación paso a paso

### 9.1 En el computador (Windows)

**Forma fácil:** Haz doble clic sobre **`iniciar.bat`**. El programa creará su propio espacio de trabajo (`.venv`), instalará lo necesario (`flet`, `flet-charts`, `pyserial`, `paho-mqtt`) y abrirá la ventana.

**Forma manual (usando la terminal PowerShell en la carpeta del proyecto):**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install flet flet-charts pyserial paho-mqtt
.\.venv\Scripts\python.exe ui\dashboard.py
```

**¿Cómo cambiar el servidor MQTT sin editar archivos?**
Si en el `config.py` del computador tienes configurada la variable de entorno:

```python
import os
MQTT_BROKER = os.environ.get("NEURONA_BROKER", "broker.hivemq.com")
```

Puedes probar otro servidor directamente desde PowerShell escribiendo:

```powershell
$env:NEURONA_BROKER="broker.emqx.io"; .\.venv\Scripts\python.exe ui\dashboard.py
```

### 9.2 En la placa ESP32

1. Instala **MicroPython** en la ESP32 (puedes hacerlo fácilmente con el programa gratuito **Thonny**).
2. Abre el archivo `config.py` del firmware y escribe el nombre de tu red Wi-Fi (`WIFI_SSID`) y su contraseña (`WIFI_PASS`). *(Debe ser una red Wi-Fi normal de 2.4 GHz)*.
3. Copia dentro de la ESP32 los archivos `.py`: `main.py`, `config.py`, `sensors.py`, `neuron.py`, `actuators.py`, `Lcd.py` y `mqtt_esp32.py`.
4. Reinicia la placa. Si le falta la librería de internet (`umqtt.simple`), la ESP32 la descargará sola apenas se conecte al Wi-Fi.

## 10. Solución de problemas comunes

| ¿Qué ocurre? | ¿Por qué pasa? | ¿Cómo solucionarlo? |
| ----- | ----- | ----- |
| **No aparece ningún puerto COM en USB** | Falta instalar el controlador del cable USB o el cable solo sirve para cargar | Instala el controlador de la placa (CP2102 o CH340), prueba con otro cable USB y pulsa el botón de actualizar puertos. |
| **Sale error al intentar conectar por USB** | Otro programa (como Thonny) está usando el cable al mismo tiempo | Cierra Thonny o desconecta su consola antes de pulsar **Conectar** en la aplicación. |
| **Dice conectado al servidor MQTT, pero no llegan datos** | El nombre del servidor o del prefijo no coincide en ambos lados, o la ESP32 no tiene Wi-Fi | Revisa que `MQTT_BROKER` y `MQTT_PREFIJO` coincidan en `config.py` y en la aplicación. Ten en cuenta que algunas redes de universidades bloquean este servicio; prueba compartiendo datos desde un celular. |
| **La pantalla LCD prende pero no se ven letras** | El contraste está muy bajo o un cable está flojo | Gira suavemente el tornillo azul que está detrás de la pantalla LCD y revisa los cables en los pines `21` y `22`. |
| **La alarma suena todo el tiempo o casi nunca** | Cambió la luz o el ruido normal del lugar después de encender el equipo | Presiona el botón físico de la protoboard o haz clic en **Recalibrar Circuito** en la aplicación para que vuelva a tomar las medidas base. |

## 11. Limitaciones y mejoras futuras

* **Guardar el historial en archivo:** Actualmente la tabla de alertas guarda los últimos 30 eventos mientras el programa está abierto; más adelante se puede agregar un botón para exportar esa tabla a Excel (CSV).
* **Mayor privacidad en internet:** El sistema usa un servidor público gratuito para las pruebas; para instalarlo de forma permanente en una biblioteca o empresa, conviene usar un servidor privado con contraseña.
* **Aprendizaje automático:** Hoy los pesos de luz y sonido se ajustan manualmente desde el panel izquierdo; en una versión futura el sistema podría aprender automáticamente los horarios más ruidosos del día.

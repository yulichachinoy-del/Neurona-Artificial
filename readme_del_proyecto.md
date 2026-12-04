# Neurona Artificial — ESP32

**Control Ambiental para Espacios de Silencio y Descanso con monitoreo en tiempo real por USB y MQTT**

Este proyecto implementa un sistema embebido basado en una neurona artificial (perceptrón) ejecutada en una **ESP32** con MicroPython, diseñado para **detectar cuando el nivel combinado de ruido e iluminación rompe las condiciones de calma** en espacios de silencio y descanso (como bibliotecas, salas de estudio o habitaciones). A partir de un sensor de luz (**LDR**) y un **micrófono ambiental**, la neurona calcula un nivel de activación $z$, controla indicadores locales (LEDs PWM, sirena de doble tono y pantalla **LCD 1602 I2C**), registra los eventos y envía alertas en tiempo real a un panel central desarrollado en **Python + Flet** mediante **USB Serial** o **MQTT**.

| Dato | Detalle | 
| ----- | ----- | 
| **Curso** | Programación II · Universidad Tecnológica de Pereira | 
| **Profesor** | Juan Pablo Tabares Cardona | 
| **Integrante** | Kevin Pachón Bastidas - Yuli Estefania ChAchinoy Jimenez|
| **Enfoque del proyecto**  Control Ambiental para Espacios de Silencio y Descanso |
| **Hardware** | ESP32 física (MicroPython) | 
| **Manual de usuario** | `docs/manual_usuario.pdf` | 

## Contenido

 1. [Descripción general y alcance del proyecto](#1-descripción-general-y-alcance-del-proyecto)

 2. [Puesta en marcha rápida](#2-puesta-en-marcha-rápida)

 3. [Arquitectura del sistema](#3-arquitectura-del-sistema)

 4. [Hardware y diagrama de conexiones](#4-hardware-y-diagrama-de-conexiones)

 5. [Funcionamiento del sistema](#5-funcionamiento-del-sistema)

 6. [Comunicación (USB Serial y MQTT)](#6-comunicación-usb-serial-y-mqtt)

 7. [La aplicación de escritorio](#7-la-aplicación-de-escritorio)

 8. [Organización del código fuente](#8-organización-del-código-fuente)

 9. [Instalación detallada](#9-instalación-detallada)

10. [Solución de problemas](#10-solución-de-problemas)

11. [Limitaciones y trabajo futuro](#11-limitaciones-y-trabajo-futuro)

## 1. Descripción general y alcance del proyecto

### Objetivo principal
**Control Ambiental para Espacios de Silencio y Descanso (bibliotecas, salas de estudio o habitaciones):** Detectar cuando el nivel combinado de ruido e iluminación rompe las condiciones de calma, registrando eventos y enviando alertas a un panel central por MQTT.

Para lograrlo, el sistema combina un modelo matemático de neurona artificial (con pesos ajustables, sesgo e histéresis por muestras) ejecutado directamente en la ESP32, evitando falsas alarmas por ruidos breves o cambios momentáneos de luz.

El sistema se compone de dos partes principales:

| Parte | Qué hace | 
| ----- | ----- | 
| **Dispositivo embebido (ESP32 + MicroPython)** | Calibra el entorno de calma al encender, lee el LDR y el micrófono con filtrado digital, evalúa la neurona artificial, controla los LEDs, la sirena de doble tono y la pantalla LCD 1602, y transmite telemetría mientras escucha comandos remotos. | 
| **Panel central de escritorio (Python + Flet)** | Muestra los niveles ambientales y la activación en tiempo real (KPIs y gráfica dinámica), permite ajustar los pesos, el sesgo y las muestras de histéresis en vivo, recalibra el circuito a distancia, registra el historial de alertas e incluye un simulador independiente. | 

### Alcance del prototipo

* **Operación autónoma:** La ESP32 calcula la activación $z$ y dispara las alertas físicas por sí sola, incluso si no está conectada al computador ni a internet.

* **Doble canal de comunicación:** Soporta conexión inalámbrica por **MQTT** hacia el panel central, o conexión local por cable **USB (Serial)** sin necesidad de Wi-Fi.

* **Modo Simulación Independiente:** La aplicación cuenta con una vista de simulador con controles deslizantes, escenarios predefinidos y un generador sinusoidal automático para probar el comportamiento de la neurona y la pantalla LCD virtual sin tener la ESP32 conectada.

## 2. Puesta en marcha rápida

Requiere **Windows** y **Python 3.10 o superior**. Al instalar Python, asegúrese de marcar la casilla **«Add python.exe to PATH»**.

1. Conecte la **ESP32** al computador mediante el cable USB (o asegúrese de que esté encendida y conectada a Wi-Fi si usará MQTT).

2. Descargue este repositorio y haga doble clic en **`iniciar.bat`** en la raíz del proyecto.

   * La primera vez creará automáticamente el entorno virtual `.venv` e instalará las librerías (`flet`, `flet-charts`, `pyserial` y `paho-mqtt`).

3. En la barra lateral izquierda de la aplicación, elija **USB** (seleccione el puerto `COM` y pulse **Conectar**) o **MQTT** (verifique el broker y prefijo, y pulse **Conectar**).

4. Si no tiene el hardware conectado, abra la pestaña **Simulador y LCD** para probar el sistema de forma local.

## 3. Arquitectura del sistema

La ESP32 actúa como **única fuente de verdad** para las lecturas físicas y el estado de alerta. La aplicación de escritorio recibe la telemetría en hilos secundarios (`SerialManager` y `MqttManager`) y actualiza la interfaz gráfica de forma segura mediante `threading.Lock` y `page.run_task`.

```
+-----------------------------------+        USB Serial (115200 bps)        +-------------------------------------+
|        DISPOSITIVO ESP32          |  <=================================>  |     APLICACIÓN DE ESCRITORIO        |
|           (MicroPython)           |                                       |           (Python + Flet)           |
|                                   |       Wi-Fi + MQTT (Puerto 1883)      |                                     |
|  Sensores: LDR (x1), Mic (x2),    |  <=================================>  |  Gestores: SerialManager / MqttMgr  |
|            Pulsador recalibración |          (broker.hivemq.com)          |  Modelo:   Neurona + config.py      |
|  Lógica:   Neurona (w1, w2, b)    |                                       |  Vistas:   Inicio, Monitoreo,       |
|  Salidas:  LCD 1602, LEDs, Sirena |                                       |            Simulador/LCD, Historial |
+-----------------------------------+                                       +-------------------------------------+

```

### Decisiones de diseño

| Decisión | Justificación | 
| ----- | ----- | 
| **Lógica de la neurona compartida (`neuron.py`)** | Tanto la ESP32 como el simulador de escritorio usan la misma ecuación e histéresis, garantizando resultados idénticos. | 
| **Comunicación en hilos independientes** | La lectura serial y el cliente MQTT corren en hilos `daemon` para no congelar la interfaz gráfica de Flet. | 
| **Persistencia de parámetros en `config.py`** | Al modificar pesos, sesgo o muestras desde la app, los cambios se guardan tanto en el `config.py` del PC como en la memoria flash de la ESP32. | 
| **Autodetección I2C para la LCD** | Al arrancar, el firmware escanea los pines SDA/SCL (e intenta el orden invertido si no responde) para evitar fallos por dirección o cableado. | 
| **Variable de entorno `NEURONA_BROKER`** | Permite cambiar el broker MQTT desde la terminal sin modificar el código fuente. | 

## 4. Hardware y diagrama de conexiones

### Lista de componentes

| Componente | Función | 
| ----- | ----- | 
| **ESP32 DevKit** | Microcontrolador principal con Wi-Fi, ADC de 12 bits, I2C y PWM | 
| **Pantalla LCD 1602 + módulo I2C** | Muestra en vivo el porcentaje de luz, sonido, valor $z$ y estado (`NORMAL` / `ALERTA!`) | 
| **Sensor de luz (LDR) + resistencia** | Divisor de voltaje analógico para medir la intensidad luminosa ($x_1$) | 
| **Módulo micrófono ambiental** | Mide la variación de presión sonora en el ambiente ($x_2$) | 
| **Pulsador táctil** | Permite recalibrar la línea base de luz y ruido directamente desde la protoboard | 
| **LED Verde + resistencia** | Indicador PWM cuya intensidad refleja el nivel de sonido ($x_2$) | 
| **LED Rojo + resistencia** | Indicador PWM que refleja el nivel de luz ($x_1^2$) y queda fijo al 100% en alerta | 
| **2 Buzzers pasivos** | Sirena de doble tono (agudo a 2 kHz y grave a 1 kHz) que alternan en estado de alerta | 

### Tabla de conexiones (Pinout ESP32)

| Componente | Pin del componente | Pin de la ESP32 | Modo / Detalle | 
| ----- | ----- | ----- | ----- | 
| **LCD 1602 (I2C)** | `SDA` / `SCL` | `GPIO 21` / `GPIO 22` | I2C a 100 kHz | 
| **Sensor LDR** | Señal analógica | `GPIO 34` | ADC 12 bits (`ATTN_11DB`, 0–3.3 V) | 
| **Micrófono** | Señal analógica | `GPIO 35` | ADC 12 bits (`ATTN_11DB`, 0–3.3 V) | 
| **Pulsador** | Un extremo (otro a GND) | `GPIO 4` | Entrada digital con `PULL_UP` interna | 
| **LED Verde** | Ánodo (vía resistencia) | `GPIO 18` | Salida PWM (1 kHz) | 
| **LED Rojo** | Ánodo (vía resistencia) | `GPIO 19` | Salida PWM (1 kHz) | 
| **Buzzer Agudo** | `+` | `GPIO 23` | Salida PWM (2 kHz) | 
| **Buzzer Grave** | `+` | `GPIO 25` | Salida PWM (1 kHz) | 

> **Nota:** Las imágenes del circuito físico montado en protoboard y el diagrama esquemático se encuentran en la carpeta `docs/`.

## 5. Funcionamiento del sistema

### 5.1 Calibración y filtrado de sensores (`sensors.py`)

Al encender la ESP32 (o al presionar el pulsador / botón **Recalibrar Circuito**), el sistema toma referencias del entorno en silencio y luz ambiente:

* **Luz (LDR):** Cada lectura aplica una **media recortada** de 32 muestras (descartando el 20% más bajo y el 20% más alto) para eliminar picos del ADC. La referencia ambiente se obtiene con la mediana de 10 lecturas y se suaviza exponencialmente ($\alpha = 0.35$).

* **Sonido (Micrófono):** Calcula primero el centro DC real del micrófono (100 muestras) y luego evalúa el ruido mediante la **Desviación Media Absoluta (MAD)** en ventanas de 40 ms. El ruido base se fija en el **percentil 80** de 50 lecturas en silencio.

* **Normalización:** Ambas señales se restan de su línea base (con una zona muerta de 10 unidades ADC para mantener `0%` limpio en reposo) y se normalizan al rango $[0.0, 1.0]$ obteniendo $x_1$ (luz) y $x_2$ (sonido).

### 5.2 Modelo matemático de la neurona (`neuron.py`)

Con las entradas normalizadas $x_1$ y $x_2$, la neurona calcula el potencial de activación $z$:

$$
z = (w_1 \cdot x_1) + (w_2 \cdot x_2) + b
$$

Por defecto:

* $w_1$ (`PESO_LUZ`) $= 5.0$

* $w_2$ (`PESO_SONIDO`) $= 5.0$

* $b$ (`SESGO`) $= -6.0$

**Activación e histéresis por muestras:**

* El umbral de decisión está en $z = 0$.

* Para pasar a **¡ALERTA!**, se requieren `MUESTRAS_ON = 2` evaluaciones consecutivas con $z \ge 0$.

* Para regresar a **NORMAL**, se requieren `MUESTRAS_OFF = 5` evaluaciones consecutivas con $z < 0$.

* Esto evita falsas alarmas por ruidos breves o parpadeos de luz.

### 5.3 Actuadores (`actuators.py`)

* **LED Verde:** Brillo proporcional al sonido ($x_2 \times 1023$).

* **LED Rojo:** En estado normal, brillo proporcional a $x_1^2 \times 1023$ (curva cuadrática para mayor sensibilidad visual); en alerta, encendido fijo al máximo (`1023`).

* **Sirena de doble tono:** En alerta, alterna cada `200 ms` entre el buzzer agudo (2 kHz) y el buzzer grave (1 kHz).

* **Pantalla LCD 1602:** Se refresca cada `300 ms` mostrando en la línea 1 `Luz:XX% Son:YY%` y en la línea 2 `Z:+/-X.X NORMAL` o `ALERTA!`.

## 6. Comunicación (USB Serial y MQTT)

El firmware atiende simultáneamente comandos por USB (`uselect.poll` no bloqueante) y por MQTT, enviando telemetría cada **250 ms**.

### Canal USB Serial (115200 baudios)

* **ESP32 → PC:** `DATA:<x1>,<x2>,<z>,<alerta>` (ejemplo: `DATA:0.300,0.250,-3.250,0`).

* **PC → ESP32:**

  * `RECALIBRAR`: Reinicia la calibración de sensores y el estado de la neurona.

  * `PARAMS:<w1>,<w2>,<b>,<m_on>,<m_off>`: Actualiza y guarda los parámetros en la ESP32.

### Canal MQTT

* **Broker por defecto:** `broker.hivemq.com` (puerto `1883`).

* **Prefijo por defecto:** `neurona_esp32_01`.

| Tópico | Dirección | Formato / Ejemplo | Descripción | 
| ----- | ----- | ----- | ----- | 
| `<prefijo>/datos` | ESP32 → App | `{"x1": 0.3, "x2": 0.25, "z": -3.25, "alerta": 0}` | Telemetría en vivo cada 250 ms | 
| `<prefijo>/cmd` | App → ESP32 | `RECALIBRAR` o `PARAMS:5.0,5.0,-6.0,2,5` | Comandos de control y configuración | 
| `<prefijo>/estado` | ESP32 → App | `ONLINE`, `RECALIBRADO`, `PARAMS:OK`, `PARAMS:ERROR ...` | Confirmaciones de estado y comandos | 

## 7. La aplicación de escritorio

La interfaz gráfica está organizada en una **barra lateral persistente** y **4 vistas principales**:

* **Barra lateral (`Sidebar`):** Navegación entre vistas, edición en vivo de parámetros (`Peso luz`, `Peso son.`, `Sesgo`, `M. ON`, `M. OFF`) con botones **Aplicar** y **Restablecer**, selector de modo de conexión (**USB** / **MQTT**), botón **Conectar / Desconectar** y **Recalibrar Circuito**.

* **Inicio:** Presentación general del sistema y resumen de sus módulos.

* **Monitoreo en Vivo:**

  * **4 tarjetas KPI:** Nivel de luz ($x_1$), nivel de sonido ($x_2$), activación ($z$) con contador de muestras ON/OFF y estado del sistema (`NORMAL` / `¡ALERTA!`).

  * **Gráfica de tendencia en tiempo real:** Muestra las curvas de $w_1 \cdot x_1$, $w_2 \cdot x_2$, la línea de sesgo ($b$), el umbral ($z = 0$) y la activación $z$, junto con la ecuación evaluada en vivo.

* **Simulador y LCD:** Permite mover sliders de luz y sonido, probar 3 escenarios rápidos (*Oscuridad*, *Ambiente Normal*, *Disparar Alerta*) o activar el **Generador Dinámico** sinusoidal, visualizando una réplica en vivo de la pantalla LCD 1602, los LEDs y la sirena.

* **Historial de Alertas:** Tabla cronológica (hasta 30 eventos recientes) que registra cada transición entre `NORMAL` y `¡ALERTA ACTIVA!` con hora exacta, $x_1$, $x_2$ y $z$, con opción para limpiar el registro.

## 8. Organización del código fuente

```
├── iniciar.bat                 # Lanzador en Windows (crea .venv, instala dependencias y ejecuta la app)
├── config.py                   # Configuración compartida (pines, parámetros de neurona, Wi-Fi y MQTT)
├── neuron.py                   # Clase Neurona: cálculo de z e histéresis por muestras
├── serial_manager.py           # Gestión de comunicación USB Serial en hilo secundario
├── mqtt_manager.py             # Gestión de comunicación MQTT (paho-mqtt) en hilo secundario
├── ui/                         # Interfaz gráfica de escritorio (Python + Flet)
│   ├── dashboard.py            # Punto de entrada de la app y coordinación de estado/vistas
│   ├── theme.py                # Paleta de colores del tema oscuro
│   ├── sidebar.py              # Menú lateral, parámetros de neurona y panel de conexión
│   ├── kpis.py                 # Tarjetas de indicadores en tiempo real
│   ├── chart.py                # Gráfica interactiva de aportes ponderados y activación Z
│   ├── controls_hw.py          # Simulador de sensores y réplica virtual de LCD 1602 / LEDs
│   ├── view_welcome.py         # Vista de bienvenida
│   └── view_history.py         # Tabla de historial de eventos y alertas
├── firmware/ (archivos ESP32)  # Código MicroPython cargado en la ESP32
│   ├── main.py                 # Bucle principal, comandos USB/MQTT y telemetría
│   ├── config.py               # Pines, parámetros de calibración, neurona y credenciales Wi-Fi/MQTT
│   ├── sensors.py              # Lectura ADC, calibración y filtrado de LDR y micrófono
│   ├── neuron.py               # Modelo de la neurona artificial
│   ├── actuators.py            # Control PWM de LEDs, sirena de doble tono y refresco LCD
│   ├── Lcd.py                  # Driver I2C (modo 4 bits) para pantalla LCD 1602
│   └── mqtt_esp32.py           # Conexión Wi-Fi, cliente umqtt.simple y reconexión automática
└── docs/                       # Manual de usuario (PDF), fotos del circuito y capturas

```

## 9. Instalación detallada

### 9.1 Aplicación de escritorio (Windows)

**Opción recomendada:** Haga doble clic en `iniciar.bat`.

**Opción manual (PowerShell desde la raíz del proyecto):**

```
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install flet flet-charts pyserial paho-mqtt
.\.venv\Scripts\python.exe ui\dashboard.py

```

**Cambiar el broker MQTT sin editar código:**
Si en `config.py` tiene configurada la lectura por variable de entorno:

```
import os
MQTT_BROKER = os.environ.get("NEURONA_BROKER", "broker.hivemq.com")

```

Puede probar otro broker al vuelo desde PowerShell:

```
$env:NEURONA_BROKER="broker.emqx.io"; .\.venv\Scripts\python.exe ui\dashboard.py

```

### 9.2 Carga del firmware en la ESP32 física

1. Instale **MicroPython** en la ESP32 (por ejemplo, usando **Thonny**).

2. Edite las credenciales `WIFI_SSID` y `WIFI_PASS` en el archivo `config.py` del firmware (red Wi-Fi de 2.4 GHz).

3. Suba a la memoria de la ESP32 los archivos: `main.py`, `config.py`, `sensors.py`, `neuron.py`, `actuators.py`, `Lcd.py` y `mqtt_esp32.py`.

4. Reinicie la ESP32. Si no tiene instalada la librería `umqtt.simple`, el firmware intentará instalarla automáticamente mediante `mip` al conectarse al Wi-Fi.

## 10. Solución de problemas

| Síntoma | Causa probable | Solución | 
| ----- | ----- | ----- | 
| **No aparece ningún puerto COM** | Falta el driver USB-Serial (CP2102 o CH340) o el cable es solo de carga | Instale el driver correspondiente, use un cable de datos y pulse el botón de refrescar puertos. | 
| **Error al abrir puerto COM** | Thonny u otro monitor serial tiene ocupado el puerto | Cierre Thonny o desconecte el monitor serial antes de conectar desde la aplicación. | 
| **MQTT no conecta o se desconecta** | Red sin acceso al puerto `1883` (común en redes universitarias) o credenciales Wi-Fi incorrectas | Verifique `WIFI_SSID` / `WIFI_PASS` (2.4 GHz) o pruebe compartiendo datos desde un celular. | 
| **La pantalla LCD no muestra texto** | Contraste desajustado o cables SDA/SCL sueltos | Gire el potenciómetro azul trasero del módulo I2C y verifique las conexiones en `GPIO 21` y `GPIO 22`. | 
| **La alerta se queda fija o muy sensible** | El entorno cambió desde el encendido (más luz o ruido) | Presione el botón físico en `GPIO 4` o pulse **Recalibrar Circuito** en la aplicación. | 

## 11. Limitaciones y trabajo futuro

* **Persistencia del historial:** Actualmente el historial de alertas almacena los últimos 30 eventos en memoria mientras la aplicación está abierta; en una versión futura se puede exportar a CSV o guardar en SQLite.

* **Seguridad MQTT:** El prototipo usa un broker público sin cifrado TLS ni autenticación. Para un entorno de producción se recomienda un broker privado con usuario, contraseña y TLS.

* **Entrenamiento adaptativo:** Actualmente los pesos ($w_1, w_2$) y el sesgo ($b$) se ajustan manualmente; como trabajo futuro se podría incorporar aprendizaje supervisado desde la interfaz para ajustar los parámetros automáticamente.
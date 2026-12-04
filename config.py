# ---------- PANTALLA LCD (I2C) ----------
PIN_SDA = 21
PIN_SCL = 22

# ---------- SENSORES ----------
PIN_MICROFONO = 35
PIN_LDR = 34
PIN_BOTON = 4

LUZ_MUESTRAS = 32
LUZ_SUAVIZADO = 0.35
LUZ_MARGEN = 150
DEPURAR = True
MIC_MAXIMO = 350
VENTANA_MIC_MS = 40
MUESTRAS_CALIBRACION = 50

# ---------- SALIDAS ----------
PIN_LED_VERDE = 18
PIN_LED_ROJO = 19
PIN_BUZZER_AGUDO = 23
PIN_BUZZER_GRAVE = 25

ALARMA_MS = 200
LCD_MS = 300

# ---------- NEURONA ----------
PESO_LUZ = 5.0
PESO_SONIDO = 5.0
SESGO = -6.0
MUESTRAS_ON = 2
MUESTRAS_OFF = 5

# ---------- WIFI & MQTT ----------
WIFI_SSID = "nombre_de_red"
WIFI_PASS = "contraseña_de_red"

MQTT_HABILITADO = True
MQTT_BROKER = "broker.hivemq.com"
MQTT_PORT = 1883
MQTT_PREFIJO = "id_de_esp32"

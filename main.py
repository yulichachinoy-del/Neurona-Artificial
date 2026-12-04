import sys
import time
import os
try:
    import uselect
except ImportError:
    import select as uselect
from machine import I2C, Pin
import config
from sensors import Sensores
from neuron import Neurona
from actuators import Actuadores
from Lcd import LCD
from mqtt_esp32 import MqttESP32

def escanear(sda, scl):
    i2c = I2C(0, sda=Pin(sda), scl=Pin(scl), freq=100000)
    return i2c, i2c.scan()

def aplicar_parametros_config(datos):
    if len(datos) != 5:
        raise ValueError("Se esperaban cinco parametros")
    valores = {
        "PESO_LUZ": float(datos[0]),
        "PESO_SONIDO": float(datos[1]),
        "SESGO": float(datos[2]),
        "MUESTRAS_ON": int(datos[3]),
        "MUESTRAS_OFF": int(datos[4]),
    }
    if valores["MUESTRAS_ON"] < 1 or valores["MUESTRAS_OFF"] < 1:
        raise ValueError("Las muestras deben ser mayores que cero")

    error_guardado = None
    try:
        with open("config.py", "r") as archivo:
            lineas = archivo.readlines()
        encontrados = 0
        for i, linea in enumerate(lineas):
            for nombre, valor in valores.items():
                if linea.startswith(nombre + " ="):
                    lineas[i] = "%s = %s\n" % (nombre, valor)
                    encontrados += 1
                    break
        if encontrados != len(valores):
            raise ValueError("Faltan parametros en config.py")
        with open("config.tmp", "w") as archivo:
            for linea in lineas:
                archivo.write(linea)
        try:
            os.remove("config.py")
        except OSError:
            pass
        os.rename("config.tmp", "config.py")
    except Exception as error:
        error_guardado = str(error)

    for nombre, valor in valores.items():
        setattr(config, nombre, valor)
    return error_guardado


def main():
    print("Arrancando en 2 s...")
    time.sleep(2)

    i2c, dispositivos = escanear(config.PIN_SDA, config.PIN_SCL)
    if not dispositivos:
        i2c, dispositivos = escanear(config.PIN_SCL, config.PIN_SDA)
    direccion = dispositivos[0] if dispositivos else None

    lcd = LCD(i2c, direccion)
    sensores = Sensores()
    neurona = Neurona()
    actuadores = Actuadores(lcd)
    actuadores.probar()

    alerta_anterior = False

    def recalibrar(subtitulo="Silencio, por favor"):
        nonlocal alerta_anterior
        actuadores.apagar_todo()
        lcd.escribir("Calibrando...", subtitulo)
        sensores.calibrar()
        neurona.reiniciar()
        alerta_anterior = False
        lcd.escribir("Sistema listo", "")
        time.sleep_ms(400)

    def procesar_comando(comando):
        if comando == "RECALIBRAR":
            recalibrar()
            mqtt.publicar_estado("RECALIBRADO")
        elif comando.startswith("PARAMS:"):
            try:
                err = aplicar_parametros_config(comando[7:].split(","))
                neurona.reiniciar()
                resp = ("PARAMS:OK:VOLATILE " + err) if err else "PARAMS:OK"
                print(resp)
                mqtt.publicar_estado(resp)
            except Exception as error:
                resp = "PARAMS:ERROR " + str(error)
                print(resp)
                mqtt.publicar_estado(resp)

    mqtt = MqttESP32(on_comando=procesar_comando)
    recalibrar()

    if config.MQTT_HABILITADO:
        lcd.escribir("Conectando WiFi", config.WIFI_SSID[:16])
        mqtt.conectar()
        lcd.escribir("Sistema listo", "MQTT OK" if mqtt.conectado else "Modo USB")
        time.sleep_ms(600)

    poll_usb = uselect.poll()
    poll_usb.register(sys.stdin, uselect.POLLIN)

    ultima_telemetria = time.ticks_ms()

    while True:
        if poll_usb.poll(0):
            comando = sys.stdin.readline().strip()
            if comando:
                procesar_comando(comando)

        mqtt.revisar()

        if sensores.boton_pulsado():
            recalibrar("Espere...")
            while sensores.boton_pulsado():
                time.sleep_ms(50)

        x1, x2, luz, ruido = sensores.leer_entradas()
        z, alerta = neurona.calcular(x1, x2)
        actuadores.actualizar(x1, x2, z, alerta)

        ahora = time.ticks_ms()
        if time.ticks_diff(ahora, ultima_telemetria) >= 250:
            ultima_telemetria = ahora
            print("DATA:%.3f,%.3f,%.3f,%d" % (x1, x2, z, 1 if alerta else 0))
            mqtt.publicar_datos(x1, x2, z, alerta)

        if alerta != alerta_anterior:
            alerta_anterior = alerta
            print("Alerta:", alerta, "| Z:", z)

        time.sleep_ms(10)

main()
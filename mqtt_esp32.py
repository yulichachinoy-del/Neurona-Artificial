import time
import json
import network
import machine
import ubinascii
import config


class MqttESP32:
    def __init__(self, on_comando):
        self.on_comando = on_comando
        self.wlan = network.WLAN(network.STA_IF)
        self.client = None
        self.conectado = False
        self._ultimo_intento = -10000
        self._recibio = False

        prefijo = config.MQTT_PREFIJO.strip("/")
        self.topic_datos = (prefijo + "/datos").encode()
        self.topic_cmd = (prefijo + "/cmd").encode()
        self.topic_estado = (prefijo + "/estado").encode()

        uid = ubinascii.hexlify(machine.unique_id()).decode()
        self.client_id = ("esp32_neurona_" + uid + "_" + str(time.ticks_ms() % 1000)).encode()

    def _cargar_mqtt_client(self):
        try:
            from umqtt.simple import MQTTClient
            return MQTTClient
        except ImportError:
            print("Instalando umqtt.simple...")
            import mip
            mip.install("umqtt.simple")
            from umqtt.simple import MQTTClient
            return MQTTClient

    def conectar(self):
        if not config.MQTT_HABILITADO:
            return False
        if not self.wlan.isconnected() and not self.conectar_wifi():
            return False

        try:
            MQTTClient = self._cargar_mqtt_client()
            self.client = MQTTClient(
                self.client_id,
                config.MQTT_BROKER,
                port=config.MQTT_PORT,
                keepalive=60,
            )
            self.client.set_callback(self._on_msg)
            self.client.connect()
            self.client.subscribe(self.topic_cmd)
            self.conectado = True
            self.publicar_estado("ONLINE")
            print("MQTT conectado a", config.MQTT_BROKER, "| Escuchando:", self.topic_cmd.decode())
            return True
        except Exception as e:
            print("Error MQTT:", e)
            self.conectado = False
            self.client = None
            return False

    def _on_msg(self, topic, msg):
        self._recibio = True
        try:
            comando = msg.decode().strip()
            print("[MQTT RX]", topic.decode(), "->", comando)
            if comando and self.on_comando:
                self.on_comando(comando)
        except Exception as e:
            print("Error procesando comando MQTT:", e)

    def revisar(self):
        if not config.MQTT_HABILITADO:
            return

        if not self.conectado:
            ahora = time.ticks_ms()
            if time.ticks_diff(ahora, self._ultimo_intento) >= 5000:
                self._ultimo_intento = ahora
                if self.wlan.isconnected():
                    self.conectar()
                else:
                    try:
                        self.wlan.active(True)
                        self.wlan.connect(config.WIFI_SSID, config.WIFI_PASS)
                    except Exception as e:
                        print("Error reconectando Wi-Fi:", e)
            return

        try:
            for _ in range(5):
                self._recibio = False
                self.client.check_msg()
                if not self._recibio:
                    break
        except Exception as e:
            print("Error check_msg MQTT:", e)
            self.conectado = False

    def publicar_datos(self, x1, x2, z, alerta):
        if not self.conectado or not self.client:
            return
        try:
            payload = json.dumps({
                "x1": round(x1, 3),
                "x2": round(x2, 3),
                "z": round(z, 3),
                "alerta": 1 if alerta else 0,
            })
            self.client.publish(self.topic_datos, payload.encode())
        except Exception as e:
            print("Error publicando datos MQTT:", e)
            self.conectado = False

    def publicar_estado(self, texto):
        if not self.conectado or not self.client:
            return
        try:
            self.client.publish(self.topic_estado, str(texto).encode())
        except Exception as e:
            print("Error publicando estado MQTT:", e)
            self.conectado = False

    def conectar_wifi(self, timeout_s=12):
        self.wlan.active(True)
        if self.wlan.isconnected():
            return True

        print("Conectando Wi-Fi a:", config.WIFI_SSID)
        self.wlan.connect(config.WIFI_SSID, config.WIFI_PASS)
        inicio = time.ticks_ms()
        while not self.wlan.isconnected():
            if time.ticks_diff(time.ticks_ms(), inicio) > timeout_s * 1000:
                print("Wi-Fi sin conexion (continuando en modo local/USB).")
                return False
            time.sleep_ms(250)

        time.sleep(1)  # Espera a que el router entregue DNS
        print("Wi-Fi conectado. IP:", self.wlan.ifconfig()[0])
        return True

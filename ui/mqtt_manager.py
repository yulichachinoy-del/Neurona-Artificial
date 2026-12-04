import json
import threading
import uuid

try:
    import paho.mqtt.client as mqtt
    HAS_MQTT = True
except ImportError:
    HAS_MQTT = False


class MqttManager:
    def __init__(self, on_data_received, on_status_change):
        self.on_data_received = on_data_received
        self.on_status_change = on_status_change
        self.client = None
        self.conectado = False
        self.ultimo_error_parametros = ""
        self._topic_datos = ""
        self._topic_cmd = ""
        self._topic_estado = ""
        self._broker = ""
        self._recibio_datos = False

    def conectar(self, broker: str, prefijo: str, puerto: int = 1883) -> bool:
        self.desconectar()
        if not HAS_MQTT:
            self.on_status_change(False, "Falta instalar paho-mqtt")
            return False

        broker = (broker or "").strip()
        prefijo = (prefijo or "").strip("/")
        if not broker or not prefijo:
            self.on_status_change(False, "Completa broker y prefijo")
            return False

        self._broker = broker
        self._topic_datos = f"{prefijo}/datos"
        self._topic_cmd = f"{prefijo}/cmd"
        self._topic_estado = f"{prefijo}/estado"
        self._recibio_datos = False
        self.on_status_change(False, f"Conectando a {broker}...")

        threading.Thread(target=self._conectar_bg, args=(broker, puerto), daemon=True).start()
        return True

    def _conectar_bg(self, broker: str, puerto: int):
        try:
            cid = f"dashboard_neurona_{uuid.uuid4().hex[:8]}"
            if hasattr(mqtt, "CallbackAPIVersion"):
                client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION1, client_id=cid)
            else:
                client = mqtt.Client(client_id=cid)

            client.on_connect = self._on_connect
            client.on_disconnect = self._on_disconnect
            client.on_message = self._on_message
            client.connect(broker, puerto, keepalive=30)
            self.client = client
            client.loop_start()
        except Exception as e:
            self.conectado = False
            self.on_status_change(False, f"Error MQTT: {e}")

    def desconectar(self):
        self.conectado = False
        if self.client:
            try:
                self.client.loop_stop()
                self.client.disconnect()
            except Exception:
                pass
            self.client = None
        self.on_status_change(False, "Desconectado")

    def _on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            self.conectado = True
            client.subscribe([(self._topic_datos, 0), (self._topic_estado, 0)])
            self.on_status_change(True, f"MQTT ({self._broker}): esperando señal")
        else:
            self.conectado = False
            self.on_status_change(False, f"Broker rechazó (código {rc})")

    def _on_disconnect(self, client, userdata, rc):
        if self.conectado:
            self.conectado = False
            self.on_status_change(False, "MQTT desconectado")

    def _on_message(self, client, userdata, msg):
        texto = msg.payload.decode("utf-8", errors="ignore").strip()
        if msg.topic == self._topic_estado:
            if texto.startswith("PARAMS:ERROR"):
                self.ultimo_error_parametros = texto
            elif texto.startswith("PARAMS:OK"):
                self.ultimo_error_parametros = ""
            return

        datos = self._parsear_datos(texto)
        if datos:
            self.on_data_received(*datos)
            if not self._recibio_datos:
                self._recibio_datos = True
                self.on_status_change(True, f"MQTT ({self._broker}): señal recibida")
        elif msg.topic == self._topic_datos:
            self.on_status_change(True, f"MQTT conectado; datos inválidos en {msg.topic}")

    @staticmethod
    def _parsear_datos(texto: str):
        try:
            if texto.startswith("{"):
                obj = json.loads(texto)
                return (
                    max(0.0, min(1.0, float(obj["x1"]))),
                    max(0.0, min(1.0, float(obj["x2"]))),
                    float(obj["z"]),
                    bool(int(obj["alerta"])),
                )
            if texto.startswith("DATA:"):
                x1, x2, z, alerta = texto[5:].split(",")[:4]
                return (
                    max(0.0, min(1.0, float(x1))),
                    max(0.0, min(1.0, float(x2))),
                    float(z),
                    bool(int(alerta)),
                )
        except (ValueError, KeyError, TypeError):
            return None
        return None

    def _publicar_cmd(self, cmd: str) -> bool:
        if not (self.conectado and self.client):
            return False
        try:
            info = self.client.publish(self._topic_cmd, cmd)
            return info.rc == mqtt.MQTT_ERR_SUCCESS
        except Exception as e:
            self.ultimo_error_parametros = str(e)
            return False

    def enviar_recalibrar(self) -> bool:
        return self._publicar_cmd("RECALIBRAR")

    def enviar_parametros(self, parametros: dict) -> bool:
        self.ultimo_error_parametros = ""
        cmd = (
            f"PARAMS:{parametros['peso_luz']},{parametros['peso_sonido']},"
            f"{parametros['sesgo']},{parametros['muestras_on']},{parametros['muestras_off']}"
        )
        return self._publicar_cmd(cmd)

    def enviar_parametros_y_recalibrar(self, parametros: dict) -> bool:
        return self.enviar_parametros(parametros) and self.enviar_recalibrar()
import threading
import time

try:
    import serial
    import serial.tools.list_ports
    HAS_SERIAL = True
except ImportError:
    HAS_SERIAL = False


class SerialManager:
    def __init__(self, on_data_received, on_status_change):
        self.on_data_received = on_data_received
        self.on_status_change = on_status_change
        self.ser = None
        self.conectado = False
        self.ultimo_error_parametros = ""
        self._running = False
        self._lock = threading.Lock()

    def listar_puertos(self) -> list[str]:
        if not HAS_SERIAL:
            return []
        return [p.device for p in serial.tools.list_ports.comports()]

    def conectar(self, puerto: str, baudrate: int = 115200) -> bool:
        self.desconectar()
        if not HAS_SERIAL:
            self.on_status_change(False, "Falta instalar pyserial")
            return False
        if not puerto:
            self.on_status_change(False, "Selecciona un puerto")
            return False

        try:
            ser = serial.Serial(
                port=puerto,
                baudrate=baudrate,
                timeout=0.2,
                dsrdtr=False,
                rtscts=False,
            )
            ser.dtr = False
            ser.rts = False
            time.sleep(0.2)
            ser.reset_input_buffer()

            self.ser = ser
            self.conectado = True
            self._running = True
            threading.Thread(target=self._leer_loop, daemon=True).start()
            self.on_status_change(True, f"Conectado ({puerto})")
            return True
        except Exception as e:
            self.conectado = False
            self.on_status_change(False, f"Error: {e}")
            return False

    def desconectar(self):
        self._running = False
        self.conectado = False
        with self._lock:
            if self.ser and self.ser.is_open:
                try:
                    self.ser.close()
                except Exception:
                    pass
            self.ser = None
        self.on_status_change(False, "Desconectado")

    def _enviar_comando(self, texto: str) -> bool:
        with self._lock:
            if not (self.conectado and self.ser and self.ser.is_open):
                return False
            try:
                self.ser.write(f"{texto}\n".encode("utf-8"))
                self.ser.flush()
                return True
            except Exception as e:
                self.ultimo_error_parametros = str(e)
                return False

    def enviar_recalibrar(self) -> bool:
        return self._enviar_comando("RECALIBRAR")

    def enviar_parametros(self, parametros: dict) -> bool:
        self.ultimo_error_parametros = ""
        cmd = (
            f"PARAMS:{parametros['peso_luz']},{parametros['peso_sonido']},"
            f"{parametros['sesgo']},{parametros['muestras_on']},{parametros['muestras_off']}"
        )
        return self._enviar_comando(cmd)

    def enviar_parametros_y_recalibrar(self, parametros: dict) -> bool:
        return self.enviar_parametros(parametros) and self.enviar_recalibrar()

    def _leer_loop(self):
        while self._running and self.ser and self.ser.is_open:
            try:
                if self.ser.in_waiting > 256:
                    self.ser.reset_input_buffer()
                linea = self.ser.readline().decode("utf-8", errors="ignore").strip()
                datos = self._parsear_linea(linea)
                if datos:
                    self.on_data_received(*datos)
            except Exception:
                self.desconectar()
                break

    @staticmethod
    def _parsear_linea(linea: str):
        if not linea.startswith("DATA:"):
            return None
        try:
            x1, x2, z, alerta = linea[5:].split(",")[:4]
            return (
                max(0.0, min(1.0, float(x1))),
                max(0.0, min(1.0, float(x2))),
                float(z),
                bool(int(alerta)),
            )
        except ValueError:
            return None
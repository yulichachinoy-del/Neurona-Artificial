import math
import re
import sys
import threading
import time
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import flet as ft
import config
from neuron import Neurona
from serial_manager import SerialManager
from mqtt_manager import MqttManager
from ui.chart import TrendChartSection
from ui.controls_hw import ControlsAndHardwareSection
from ui.kpis import KPISection
from ui.sidebar import Sidebar
from ui.theme import Theme
from ui.view_history import HistoryView
from ui.view_welcome import WelcomeView


MAPA_CONFIG = {
    "peso_luz": "PESO_LUZ",
    "peso_sonido": "PESO_SONIDO",
    "sesgo": "SESGO",
    "muestras_on": "MUESTRAS_ON",
    "muestras_off": "MUESTRAS_OFF",
}


def leer_parametros_config() -> dict:
    return {clave: getattr(config, attr) for clave, attr in MAPA_CONFIG.items()}


def guardar_parametros_config(parametros: dict):
    ruta = ROOT_DIR / "config.py"
    contenido = ruta.read_text(encoding="utf-8")
    for clave, attr in MAPA_CONFIG.items():
        contenido, cambios = re.subn(rf"(?m)^{attr}\s*=.*$", f"{attr} = {parametros[clave]}", contenido, count=1)
        if cambios != 1:
            raise ValueError(f"No se encontró {attr} en config.py")
    temporal = ruta.with_suffix(".py.tmp")
    temporal.write_text(contenido, encoding="utf-8")
    temporal.replace(ruta)
    for clave, attr in MAPA_CONFIG.items():
        setattr(config, attr, parametros[clave])


def main(page: ft.Page):
    icono = Path(__file__).parent / "assets" / "icono.ico"
    if icono.exists():
        page.window.icon = str(icono)

    page.title = "Neurona Artificial — ESP32"
    page.bgcolor = Theme.FONDO
    page.theme_mode = ft.ThemeMode.DARK
    page.window.width = 1366
    page.window.height = 768
    page.window.min_width = 1100
    page.window.min_height = 700
    page.window.maximized = True
    page.padding = 10

    neurona_vivo = Neurona()
    neurona_sim = Neurona()
    lock_ui = threading.Lock()
    estado = {
        "vista_actual": "inicio",
        "modo_conexion": "usb",
        "x1": 0.30,
        "x2": 0.25,
        "alerta": False,
        "auto_sim": False,
        "sim_x1": 0.30,
        "sim_x2": 0.25,
    }

    # --- Componentes UI ---
    kpis = KPISection()
    grafica = TrendChartSection(max_puntos=30)
    vista_historial = HistoryView()
    controles_hw = ControlsAndHardwareSection(
        on_valores_cambiados=lambda x1, x2: None if estado["auto_sim"] else actualizar_simulacion(x1, x2),
        on_toggle_auto=lambda e: toggle_auto_sim(e),
    )

    badge_icono = ft.Icon(ft.Icons.USB, size=16, color=Theme.AZUL)
    badge_texto = ft.Text("Modo Local / En Espera", size=11, color=Theme.TEXTO, weight=ft.FontWeight.BOLD)
    badge_fuente = ft.Container(
        content=ft.Row([badge_icono, badge_texto], spacing=6),
        bgcolor=Theme.PANEL,
        padding=ft.Padding(12, 6, 12, 6),
        border_radius=20,
        border=ft.Border.all(1, Theme.BORDE),
    )

    def _actualizar_badge(texto: str, color: str, icono=ft.Icons.USB):
        badge_texto.value = texto
        badge_icono.color = color
        badge_icono.name = icono

    async def _refrescar_async():
        try:
            page.update()
        except Exception:
            pass

    def _refrescar_seguro():
        try:
            page.run_task(_refrescar_async)
        except Exception:
            pass

    # --- Actualización En Vivo y Simulador ---
    def actualizar_en_vivo(x1: float, x2: float, z_externo=None, alerta_externa=None, refrescar_ui: bool = True):
        with lock_ui:
            estado["x1"], estado["x2"] = x1, x2
            alerta_previa = estado["alerta"]

            if z_externo is not None and alerta_externa is not None:
                z, alerta = z_externo, alerta_externa
            else:
                z, alerta = neurona_vivo.calcular(x1, x2)

            estado["alerta"] = alerta
            if alerta != alerta_previa:
                vista_historial.registrar_evento(alerta, x1, x2, z)

            z_norm = max(0.0, min(100.0, (z + 6.0) * 10.0))
            kpis.actualizar(x1, x2, z, z_norm, alerta, neurona_vivo.contador_on, neurona_vivo.contador_off)
            grafica.agregar_punto(x1, x2, z)

            if estado["vista_actual"] != "simulador":
                controles_hw.actualizar_hardware(x1, x2, z, alerta)

        if refrescar_ui and estado["vista_actual"] == "monitoreo":
            _refrescar_seguro()

    def actualizar_simulacion(x1: float, x2: float, refrescar_ui: bool = True):
        with lock_ui:
            estado["sim_x1"], estado["sim_x2"] = x1, x2
            z, alerta = neurona_sim.calcular(x1, x2)
            controles_hw.actualizar_hardware(x1, x2, z, alerta)

        if refrescar_ui and estado["vista_actual"] == "simulador":
            _refrescar_seguro()

    # --- Gestión de Conexiones (USB y MQTT) ---
    def on_datos_remotos(origen: str, x1, x2, z, alerta):
        if estado["modo_conexion"] != origen:
            return
        if estado["vista_actual"] != "simulador":
            controles_hw.sincronizar_sliders(x1, x2)
        actualizar_en_vivo(x1, x2, z_externo=z, alerta_externa=alerta, refrescar_ui=True)

    def on_estado_conexion(origen: str, conectado: bool, mensaje: str):
        if estado["modo_conexion"] != origen:
            return
        barra_lateral.actualizar_estado_conexion(conectado, mensaje)
        icono = ft.Icons.WIFI if origen == "mqtt" else ft.Icons.USB
        if estado["vista_actual"] == "simulador":
            _actualizar_badge("Modo Simulación Independiente", Theme.AZUL, ft.Icons.TUNE)
        elif conectado:
            _actualizar_badge(f"Circuito: {mensaje}", Theme.VERDE, icono)
        else:
            _actualizar_badge(mensaje or "Modo Local / En Espera", Theme.AZUL, icono)
        _refrescar_seguro()

    serial_mgr = SerialManager(
        on_data_received=lambda x1, x2, z, a: on_datos_remotos("usb", x1, x2, z, a),
        on_status_change=lambda c, m: on_estado_conexion("usb", c, m),
    )
    mqtt_mgr = MqttManager(
        on_data_received=lambda x1, x2, z, a: on_datos_remotos("mqtt", x1, x2, z, a),
        on_status_change=lambda c, m: on_estado_conexion("mqtt", c, m),
    )

    def transporte_activo():
        return mqtt_mgr if estado["modo_conexion"] == "mqtt" else serial_mgr

    def cambiar_modo_conexion(modo: str):
        estado["modo_conexion"] = modo
        mgr = transporte_activo()
        msg = "Conectado" if mgr.conectado else "Desconectado"
        on_estado_conexion(modo, mgr.conectado, msg)

    def toggle_conexion_serial(puerto: str):
        if serial_mgr.conectado:
            serial_mgr.desconectar()
        else:
            if mqtt_mgr.conectado:
                mqtt_mgr.desconectar()
            serial_mgr.conectar(puerto)

    def toggle_conexion_mqtt(broker: str, prefijo: str):
        if mqtt_mgr.conectado:
            mqtt_mgr.desconectar()
        else:
            if serial_mgr.conectado:
                serial_mgr.desconectar()
            mqtt_mgr.conectar(broker, prefijo, getattr(config, "MQTT_PORT", 1883))

    def refrescar_puertos(e=None):
        barra_lateral.actualizar_puertos(serial_mgr.listar_puertos())
        page.update()

    def on_recalibrar_circuito(e):
        mgr = transporte_activo()
        if not mgr.conectado:
            msg = "Conecta el ESP32 por USB o MQTT para recalibrar."
        elif mgr.enviar_parametros_y_recalibrar(leer_parametros_config()):
            msg = "Parámetros enviados y recalibración iniciada."
        else:
            detalle = mgr.ultimo_error_parametros
            msg = f"Error al recalibrar: {detalle}" if detalle else "Error: no se pudo enviar el comando."
        page.overlay.append(ft.SnackBar(content=ft.Text(msg, color=Theme.TEXTO), bgcolor=Theme.PANEL_SEC, open=True))
        page.update()

    def aplicar_parametros_activacion(parametros: dict) -> str:
        guardar_parametros_config(parametros)
        grafica.actualizar_parametros()
        neurona_vivo.reiniciar()
        neurona_sim.reiniciar()
        actualizar_simulacion(estado["sim_x1"], estado["sim_x2"], refrescar_ui=False)

        mgr = transporte_activo()
        if not mgr.conectado:
            actualizar_en_vivo(estado["x1"], estado["x2"], refrescar_ui=False)
            page.update()
            return "Guardados localmente. Conecta por USB o MQTT para sincronizar."

        ok = mgr.enviar_parametros(parametros)
        page.update()
        if ok:
            return "Guardados y enviados al ESP32."
        detalle = mgr.ultimo_error_parametros
        return f"Error al enviar: {detalle}" if detalle else "Error: no se pudieron enviar al ESP32."

    def toggle_auto_sim(e):
        estado["auto_sim"] = e.control.value
        controles_hw.set_modo_auto(estado["auto_sim"])
        page.update()

    def auto_sim_worker():
        t = 0.0
        while True:
            if estado["auto_sim"] and estado["vista_actual"] == "simulador":
                t += 0.15
                luz = max(0.0, min(1.0, 0.50 + 0.35 * math.sin(t * 0.6)))
                son = max(0.0, min(1.0, 0.45 + 0.30 * math.cos(t * 0.9)))
                controles_hw.sincronizar_sliders(luz, son)
                actualizar_simulacion(luz, son, refrescar_ui=True)
                time.sleep(0.5)
            else:
                time.sleep(0.2)

    threading.Thread(target=auto_sim_worker, daemon=True).start()

    # --- Navegación y Layout ---
    encabezado = ft.Row(
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        controls=[
            ft.Column(
                spacing=2,
                controls=[
                    ft.Text("NEURONA ARTIFICIAL — ESP32", size=22, weight=ft.FontWeight.BOLD, color=Theme.TEXTO),
                    ft.Text("Monitoreo sensorial por USB y MQTT", size=12, color=Theme.TEXTO_SEC),
                ],
            ),
            badge_fuente,
        ],
    )

    vista_bienvenida = WelcomeView()
    vistas = {
        "inicio": [vista_bienvenida],
        "monitoreo": [encabezado, kpis, grafica],
        "simulador": [encabezado, controles_hw],
        "historial": [encabezado, vista_historial],
    }

    dashboard = ft.Column(expand=True, spacing=16, scroll=ft.ScrollMode.AUTO, controls=vistas["inicio"])

    def cambiar_vista(vista: str):
        estado["vista_actual"] = vista
        mgr = transporte_activo()
        icono = ft.Icons.WIFI if estado["modo_conexion"] == "mqtt" else ft.Icons.USB
        if vista == "simulador":
            _actualizar_badge("Modo Simulación Independiente", Theme.AZUL, ft.Icons.TUNE)
            controles_hw.sincronizar_sliders(estado["sim_x1"], estado["sim_x2"])
            actualizar_simulacion(estado["sim_x1"], estado["sim_x2"], refrescar_ui=False)
        elif mgr.conectado:
            _actualizar_badge("Circuito: Conectado", Theme.VERDE, icono)
        else:
            _actualizar_badge("Modo Local / En Espera", Theme.AZUL, icono)

        dashboard.controls = vistas.get(vista, vistas["inicio"])
        page.update()

    barra_lateral = Sidebar(
        on_navegar=cambiar_vista,
        on_conectar_serial=toggle_conexion_serial,
        on_conectar_mqtt=toggle_conexion_mqtt,
        on_cambiar_modo=cambiar_modo_conexion,
        on_refrescar_puertos=refrescar_puertos,
        on_recalibrar_circuito=on_recalibrar_circuito,
        on_aplicar_parametros=aplicar_parametros_activacion,
        parametros_iniciales=leer_parametros_config(),
    )

    barra_lateral.actualizar_puertos(serial_mgr.listar_puertos())
    actualizar_en_vivo(estado["x1"], estado["x2"], refrescar_ui=False)
    actualizar_simulacion(estado["sim_x1"], estado["sim_x2"], refrescar_ui=False)

    page.add(
        ft.Row(
            expand=True,
            spacing=10,
            controls=[barra_lateral, ft.Container(expand=True, padding=10, content=dashboard)],
        )
    )


if __name__ == "__main__":
    ft.run(main)
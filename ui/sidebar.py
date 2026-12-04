import flet as ft
import config
from ui.theme import Theme


class Sidebar(ft.Container):
    ITEMS_NAV = [
        ("inicio", ft.Icons.HOME_ROUNDED, "Inicio"),
        ("monitoreo", ft.Icons.DASHBOARD_ROUNDED, "Monitoreo en Vivo"),
        ("simulador", ft.Icons.DEVELOPER_BOARD_ROUNDED, "Simulador y LCD"),
        ("historial", ft.Icons.HISTORY_ROUNDED, "Historial de Alertas"),
    ]

    CAMPOS_DEF = [
        ("peso_luz", "Peso luz", float, 5.0),
        ("peso_sonido", "Peso son.", float, 5.0),
        ("sesgo", "Sesgo (Bias)", float, -6.0),
        ("muestras_on", "M. ON", int, 2),
        ("muestras_off", "M. OFF", int, 5),
    ]

    def __init__(
        self,
        on_navegar,
        on_conectar_serial,
        on_conectar_mqtt,
        on_cambiar_modo,
        on_refrescar_puertos,
        on_recalibrar_circuito=None,
        on_aplicar_parametros=None,
        parametros_iniciales=None,
    ):
        self.on_navegar = on_navegar
        self.on_conectar_serial = on_conectar_serial
        self.on_conectar_mqtt = on_conectar_mqtt
        self.on_cambiar_modo = on_cambiar_modo
        self.on_aplicar_parametros = on_aplicar_parametros
        self.vista_activa = "inicio"
        self.modo_conexion = "usb"

        # --- Navegación ---
        self.botones_nav = {
            vid: self._crear_item_nav(vid, icono, texto, activo=(vid == "inicio"))
            for vid, icono, texto in self.ITEMS_NAV
        }

        # --- Parámetros (Pesos, Bias, Muestras) ---
        iniciales = parametros_iniciales or {}
        self.campos = {
            clave: ft.TextField(
                label=etiqueta,
                value=str(iniciales.get(clave, defecto)),
                expand=True,
                dense=True,
                keyboard_type=ft.KeyboardType.NUMBER,
                border_color=Theme.BORDE,
                focused_border_color=Theme.AZUL,
                text_size=12,
                content_padding=ft.Padding.symmetric(horizontal=10, vertical=8),
            )
            for clave, etiqueta, _, defecto in self.CAMPOS_DEF
        }
        self.mensaje_parametros = ft.Text("", size=11, color=Theme.TEXTO_SEC)

        # --- Selector de modo (USB / MQTT) ---
        self.tab_usb = self._crear_tab_modo("usb", "USB", activo=True)
        self.tab_mqtt = self._crear_tab_modo("mqtt", "MQTT", activo=False)

        # Panel USB
        self.dropdown_puertos = ft.Dropdown(
            hint_text="Puerto COM",
            text_size=13,
            height=44,
            expand=True,
            border=ft.OutlineInputBorder(border_radius=8, side=ft.BorderSide(color=Theme.BORDE)),
            content_padding=ft.Padding.symmetric(horizontal=12, vertical=8),
            options=[],
        )
        self.btn_refrescar = ft.IconButton(
            icon=ft.Icons.REFRESH_ROUNDED,
            icon_color=Theme.TEXTO_SEC,
            icon_size=20,
            tooltip="Actualizar puertos COM",
            on_click=lambda e: on_refrescar_puertos(e) if callable(on_refrescar_puertos) else None,
        )
        self.panel_usb = ft.Row(
            spacing=6,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[self.dropdown_puertos, self.btn_refrescar],
        )

        # Panel MQTT
        self.txt_broker = ft.TextField(
            label="Broker",
            value=getattr(config, "MQTT_BROKER", "broker.hivemq.com"),
            dense=True,
            text_size=12,
            border_color=Theme.BORDE,
            focused_border_color=Theme.AZUL,
            content_padding=ft.Padding.symmetric(horizontal=10, vertical=8),
        )
        self.txt_prefijo = ft.TextField(
            label="Prefijo tópico",
            value=getattr(config, "MQTT_PREFIJO", "neurona_esp32_01"),
            dense=True,
            text_size=12,
            border_color=Theme.BORDE,
            focused_border_color=Theme.AZUL,
            content_padding=ft.Padding.symmetric(horizontal=10, vertical=8),
        )
        self.panel_mqtt = ft.Column(
            visible=False,
            spacing=8,
            controls=[self.txt_broker, self.txt_prefijo],
        )

        self.texto_btn_conectar = ft.Text("Conectar", size=14, weight=ft.FontWeight.W_600, color="#0F172A")
        self.btn_conectar = ft.Button(
            content=self.texto_btn_conectar,
            height=40,
            width=float("inf"),
            bgcolor=Theme.AZUL,
            style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=20)),
            on_click=self._handle_conectar_click,
        )

        self.btn_recalibrar = ft.OutlinedButton(
            content=ft.Row(
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=6,
                controls=[
                    ft.Icon(ft.Icons.TUNE_ROUNDED, size=16, color=Theme.TEXTO),
                    ft.Text("Recalibrar Circuito", size=12, color=Theme.TEXTO),
                ],
            ),
            height=36,
            width=float("inf"),
            on_click=on_recalibrar_circuito,
        )

        self.indicador_punto = ft.Container(width=10, height=10, border_radius=5, bgcolor=Theme.TEXTO_SEC)
        self.texto_estado = ft.Text("Desconectado", size=12, color=Theme.TEXTO_SEC, expand=True)

        super().__init__(
            width=280,
            bgcolor=Theme.PANEL,
            border=ft.Border.all(1, Theme.BORDE),
            border_radius=16,
            padding=18,
            content=ft.Column(
                expand=True,
                scroll=ft.ScrollMode.AUTO,
                spacing=12,
                controls=[
                    ft.Row(
                        spacing=10,
                        controls=[
                            ft.Icon(ft.Icons.PSYCHOLOGY_ROUNDED, color=Theme.AZUL, size=28),
                            ft.Text("Neurona ESP32", size=18, weight=ft.FontWeight.BOLD, color=Theme.TEXTO),
                        ],
                    ),
                    ft.Column(spacing=6, controls=list(self.botones_nav.values())),

                    ft.Divider(color=Theme.BORDE, height=1),
                    ft.Text("PARÁMETROS DE ACTIVACIÓN", size=11, weight=ft.FontWeight.BOLD, color=Theme.TEXTO_SEC),
                    ft.Row(spacing=8, controls=[self.campos["peso_luz"], self.campos["peso_sonido"]]),
                    self.campos["sesgo"],
                    ft.Row(spacing=8, controls=[self.campos["muestras_on"], self.campos["muestras_off"]]),
                    ft.Row(
                        spacing=6,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.FilledButton("Aplicar", icon=ft.Icons.SAVE_OUTLINED, expand=True, on_click=lambda e: self._aplicar()),
                            ft.IconButton(icon=ft.Icons.RESTART_ALT, icon_color=Theme.TEXTO_SEC, tooltip="Restablecer iniciales", on_click=lambda e: self._restablecer()),
                        ],
                    ),
                    self.mensaje_parametros,

                    ft.Divider(color=Theme.BORDE, height=1),
                    ft.Text("CONEXIÓN CIRCUITO", size=11, weight=ft.FontWeight.BOLD, color=Theme.TEXTO_SEC),
                    ft.Row(spacing=6, controls=[self.tab_usb, self.tab_mqtt]),
                    self.panel_usb,
                    self.panel_mqtt,
                    self.btn_conectar,
                    self.btn_recalibrar,
                    ft.Row(spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[self.indicador_punto, self.texto_estado]),
                ],
            ),
        )

    @staticmethod
    def _safe_update(*controles):
        for ctrl in controles:
            try:
                ctrl.update()
            except Exception:
                pass

    def _crear_tab_modo(self, modo: str, texto: str, activo: bool) -> ft.Container:
        return ft.Container(
            expand=True,
            alignment=ft.Alignment(0, 0),
            padding=ft.Padding(0, 7, 0, 7),
            border_radius=10,
            bgcolor=Theme.AZUL if activo else Theme.FONDO,
            border=ft.Border.all(1, Theme.AZUL if activo else Theme.BORDE),
            ink=True,
            content=ft.Text(
                texto,
                size=12,
                weight=ft.FontWeight.BOLD,
                color="#0F172A" if activo else Theme.TEXTO_SEC,
            ),
            on_click=lambda e: self._seleccionar_modo(modo),
        )

    def _seleccionar_modo(self, modo: str):
        if self.modo_conexion == modo:
            return
        self.modo_conexion = modo
        es_usb = modo == "usb"
        self.panel_usb.visible = es_usb
        self.panel_mqtt.visible = not es_usb

        for tab, activo in ((self.tab_usb, es_usb), (self.tab_mqtt, not es_usb)):
            tab.bgcolor = Theme.AZUL if activo else Theme.FONDO
            tab.border = ft.Border.all(1, Theme.AZUL if activo else Theme.BORDE)
            tab.content.color = "#0F172A" if activo else Theme.TEXTO_SEC

        self._safe_update(self.tab_usb, self.tab_mqtt, self.panel_usb, self.panel_mqtt)
        if callable(self.on_cambiar_modo):
            self.on_cambiar_modo(modo)

    def _crear_item_nav(self, vista_id: str, icono, texto: str, activo: bool = False) -> ft.Container:
        color = Theme.TEXTO if activo else Theme.TEXTO_SEC
        return ft.Container(
            content=ft.Row(spacing=12, controls=[ft.Icon(icono, size=20, color=color), ft.Text(texto, size=14, weight=ft.FontWeight.W_500, color=color)]),
            padding=ft.Padding.symmetric(horizontal=14, vertical=10),
            border_radius=24,
            bgcolor=Theme.PANEL_SEC if activo else ft.Colors.TRANSPARENT,
            ink=True,
            on_click=lambda e: self.seleccionar(vista_id),
        )

    def seleccionar(self, vista_id: str):
        self.vista_activa = vista_id
        for vid, btn in self.botones_nav.items():
            activo = vid == vista_id
            color = Theme.TEXTO if activo else Theme.TEXTO_SEC
            btn.bgcolor = Theme.PANEL_SEC if activo else ft.Colors.TRANSPARENT
            btn.content.controls[0].color = color
            btn.content.controls[1].color = color
        self._safe_update(*self.botones_nav.values())
        if callable(self.on_navegar):
            self.on_navegar(vista_id)

    def _leer_parametros(self) -> dict:
        valores = {clave: tipo(self.campos[clave].value) for clave, _, tipo, _ in self.CAMPOS_DEF}
        if valores["muestras_on"] < 1 or valores["muestras_off"] < 1:
            raise ValueError
        return valores

    def _aplicar(self, parametros=None) -> bool:
        if not callable(self.on_aplicar_parametros):
            return False
        try:
            datos = parametros or self._leer_parametros()
            msg = self.on_aplicar_parametros(datos) or "Parámetros aplicados."
            color = Theme.ROJO if msg.startswith("Error:") else (Theme.AMARILLO if msg.startswith("Aviso:") else Theme.VERDE)
            ok = True
        except (TypeError, ValueError):
            msg, color, ok = "Usa números válidos y muestras ≥ 1.", Theme.ROJO, False
        except OSError:
            msg, color, ok = "No se pudo guardar config.py.", Theme.ROJO, False

        self.mensaje_parametros.value = msg
        self.mensaje_parametros.color = color
        self._safe_update(self.mensaje_parametros)
        return ok

    def _restablecer(self):
        valores = {clave: defecto for clave, _, _, defecto in self.CAMPOS_DEF}
        if self._aplicar(valores):
            for clave, valor in valores.items():
                self.campos[clave].value = str(valor)
            self._safe_update(*self.campos.values())

    def actualizar_puertos(self, puertos=None):
        lista = [str(p).split(" - ")[0].split(" ")[0].strip() for p in (puertos or []) if str(p).strip()]
        self.dropdown_puertos.options = [ft.dropdown.Option(key=p, text=p) for p in lista]
        if not lista:
            self.dropdown_puertos.value = None
        elif "COM6" in lista:
            self.dropdown_puertos.value = "COM6"
        elif self.dropdown_puertos.value not in lista:
            self.dropdown_puertos.value = lista[0]
        self._safe_update(self.dropdown_puertos)

    def _handle_conectar_click(self, e):
        if self.modo_conexion == "mqtt":
            if callable(self.on_conectar_mqtt):
                self.on_conectar_mqtt(self.txt_broker.value, self.txt_prefijo.value)
            return

        puerto = self.dropdown_puertos.value
        if not puerto:
            self.texto_estado.value = "Selecciona un puerto"
            self.texto_estado.color = Theme.ROJO
            self._safe_update(self.texto_estado)
            return
        if callable(self.on_conectar_serial):
            self.on_conectar_serial(puerto)

    def actualizar_estado_conexion(self, conectado: bool, mensaje: str = ""):
        self.texto_btn_conectar.value = "Desconectar" if conectado else "Conectar"
        self.texto_btn_conectar.color = "#450A0A" if conectado else "#0F172A"
        self.btn_conectar.bgcolor = Theme.ROJO if conectado else Theme.AZUL
        self.indicador_punto.bgcolor = Theme.VERDE if conectado else Theme.TEXTO_SEC
        self.texto_estado.value = mensaje or ("Conectado" if conectado else "Desconectado")
        self.texto_estado.color = Theme.VERDE if conectado else Theme.TEXTO_SEC
        self._safe_update(self.btn_conectar, self.indicador_punto, self.texto_estado)
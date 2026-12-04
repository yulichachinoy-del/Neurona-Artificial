from collections import deque
import math
import flet as ft
import flet_charts as fch
import config
from ui.theme import Theme


class TrendChartSection(ft.Container):
    def __init__(self, max_puntos: int = 20):
        super().__init__(
            height=400,
            bgcolor=Theme.PANEL,
            padding=20,
            border_radius=16,
            border=ft.Border.all(1, Theme.BORDE),
        )
        self.max_puntos = max_puntos
        self.rango = self._calcular_rango()

        self.historicos = {
            "w1x1": deque([0.0] * max_puntos, maxlen=max_puntos),
            "w2x2": deque([0.0] * max_puntos, maxlen=max_puntos),
            "z": deque([float(config.SESGO)] * max_puntos, maxlen=max_puntos),
        }

        self.series = {
            "w1x1": self._crear_serie(Theme.AMARILLO, self.historicos["w1x1"], grosor=2.5),
            "w2x2": self._crear_serie(Theme.AZUL, self.historicos["w2x2"], grosor=2.5),
            "z": self._crear_serie(Theme.MORADO, self.historicos["z"], grosor=3.2),
        }

        self.serie_umbral = fch.LineChartData(
            color=Theme.ROJO,
            stroke_width=1.5,
            curved=False,
            points=[
                fch.LineChartDataPoint(0, 0.0),
                fch.LineChartDataPoint(max_puntos - 1, 0.0),
            ],
        )

        self.serie_bias = fch.LineChartData(
            color="#FB923C",
            stroke_width=1.8,
            curved=False,
            points=self._linea_horizontal(float(config.SESGO)),
        )

        # Valores en vivo en la leyenda superior
        self.val_w1x1 = ft.Text("+0.00", size=12, weight=ft.FontWeight.BOLD, color=Theme.AMARILLO)
        self.val_w2x2 = ft.Text("+0.00", size=12, weight=ft.FontWeight.BOLD, color=Theme.AZUL)
        self.val_bias = ft.Text(f"{config.SESGO:+.1f}", size=12, weight=ft.FontWeight.BOLD, color="#FB923C")
        self.val_z = ft.Text(f"{config.SESGO:+.2f}", size=12, weight=ft.FontWeight.BOLD, color=Theme.MORADO)

        # Chips inferiores de parámetros activos + fórmula en vivo
        self.txt_w1 = ft.Text("", size=11, weight=ft.FontWeight.BOLD, color=Theme.AMARILLO)
        self.txt_w2 = ft.Text("", size=11, weight=ft.FontWeight.BOLD, color=Theme.AZUL)
        self.txt_b = ft.Text("", size=11, weight=ft.FontWeight.BOLD, color="#FB923C")
        self.txt_muestras = ft.Text("", size=11, weight=ft.FontWeight.BOLD, color=Theme.TEXTO)
        self.txt_formula = ft.Text("", size=12, font_family="Consolas", color=Theme.TEXTO)

        self.grafica = fch.LineChart(
            expand=True,
            min_x=0,
            max_x=max_puntos - 1,
            min_y=-self.rango,
            max_y=self.rango,
            interactive=True,
            data_series=[
                self.serie_umbral,
                self.serie_bias,
                self.series["w1x1"],
                self.series["w2x2"],
                self.series["z"],
            ],
        )

        # Fondo dividido exactamente en z = 0 (mitad superior alerta, mitad inferior normal)
        zona_fondo = ft.Column(
            expand=True,
            spacing=0,
            controls=[
                ft.Container(
                    expand=1,
                    bgcolor="#1E1525",
                    alignment=ft.Alignment(0.98, -0.85),
                    padding=ft.Padding(8, 4, 8, 4),
                    content=ft.Text("ALERTA (z ≥ 0)", size=10, weight=ft.FontWeight.BOLD, color="#F87171"),
                ),
                ft.Container(
                    expand=1,
                    bgcolor=Theme.FONDO,
                    alignment=ft.Alignment(0.98, 0.85),
                    padding=ft.Padding(8, 4, 8, 4),
                    content=ft.Text("NORMAL (z < 0)", size=10, weight=ft.FontWeight.BOLD, color=Theme.TEXTO_SEC),
                ),
            ],
        )

        grid_horizontal = ft.Column(
            expand=True,
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[
                ft.Container(height=1, bgcolor="#7F1D1D" if i == 2 else "#1E293B")
                for i in range(5)
            ],
        )

        grid_vertical = ft.Row(
            expand=True,
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[ft.Container(width=1, bgcolor="#1E293B") for _ in range(5)],
        )

        area_grafica = ft.Container(
            expand=True,
            border_radius=10,
            border=ft.Border.all(1, Theme.BORDE),
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            content=ft.Stack(
                expand=True,
                controls=[zona_fondo, grid_horizontal, grid_vertical, self.grafica],
            ),
        )

        # Eje Y con 5 marcas exactas (+R, +R/2, 0, -R/2, -R)
        self.lbl_eje_y = [
            ft.Text(
                "",
                size=11,
                weight=ft.FontWeight.BOLD if i == 2 else ft.FontWeight.NORMAL,
                color=Theme.ROJO if i == 2 else Theme.TEXTO_SEC,
            )
            for i in range(5)
        ]
        eje_y = ft.Column(
            width=42,
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            horizontal_alignment=ft.CrossAxisAlignment.END,
            controls=self.lbl_eje_y,
        )

        # Barra inferior de parámetros y ecuación evaluada en vivo
        barra_parametros = ft.Container(
            bgcolor=Theme.FONDO,
            padding=ft.Padding(12, 8, 12, 8),
            border_radius=10,
            border=ft.Border.all(1, Theme.PANEL_SEC),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Row(
                        spacing=14,
                        controls=[
                            self.txt_w1,
                            self.txt_w2,
                            self.txt_b,
                            self.txt_muestras,
                        ],
                    ),
                    self.txt_formula,
                ],
            ),
        )

        self.content = ft.Column(
            expand=True,
            spacing=12,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Column(
                            spacing=2,
                            controls=[
                                ft.Text("VARIACIÓN DE PARÁMETROS Y ACTIVACIÓN (Z)", size=13, weight=ft.FontWeight.BOLD, color=Theme.TEXTO),
                                ft.Text("Contribución ponderada de cada sensor y desplazamiento por sesgo (umbral en z = 0)", size=11, color=Theme.TEXTO_SEC),
                            ],
                        ),
                        ft.Row(
                            spacing=8,
                            controls=[
                                self._chip_leyenda(Theme.AMARILLO, "w1·x1", self.val_w1x1),
                                self._chip_leyenda(Theme.AZUL, "w2·x2", self.val_w2x2),
                                self._chip_leyenda("#FB923C", "Bias (b)", self.val_bias),
                                self._chip_leyenda(Theme.MORADO, "Z", self.val_z),
                            ],
                        ),
                    ],
                ),
                ft.Row(
                    expand=True,
                    spacing=8,
                    vertical_alignment=ft.CrossAxisAlignment.STRETCH,
                    controls=[eje_y, area_grafica],
                ),
                barra_parametros,
            ],
        )

        self._ultimo_x1 = 0.0
        self._ultimo_x2 = 0.0
        self._ultimo_z = float(config.SESGO)
        self.actualizar_parametros()

    def _calcular_rango(self, extra: float = 0.0) -> float:
        w1, w2, b = float(config.PESO_LUZ), float(config.PESO_SONIDO), float(config.SESGO)
        pico = max(abs(w1), abs(w2), abs(b), abs(w1 + w2 + b), abs(extra), 4.0)
        return float(max(6, math.ceil((pico + 1.0) / 2.0) * 2))

    def _linea_horizontal(self, valor: float) -> list:
        return [
            fch.LineChartDataPoint(0, valor),
            fch.LineChartDataPoint(self.max_puntos - 1, valor),
        ]

    @staticmethod
    def _puntos(datos) -> list:
        return [fch.LineChartDataPoint(i, val) for i, val in enumerate(datos)]

    def _crear_serie(self, color: str, datos, grosor: float = 2.5) -> fch.LineChartData:
        return fch.LineChartData(
            color=color,
            stroke_width=grosor,
            curved=False,
            points=self._puntos(datos),
        )

    @staticmethod
    def _chip_leyenda(color: str, etiqueta: str, valor_ctrl: ft.Text) -> ft.Container:
        return ft.Container(
            bgcolor=Theme.FONDO,
            padding=ft.Padding(10, 5, 10, 5),
            border_radius=8,
            border=ft.Border.all(1, Theme.PANEL_SEC),
            content=ft.Row(
                spacing=6,
                tight=True,
                controls=[
                    ft.Container(width=10, height=3, bgcolor=color, border_radius=2),
                    ft.Text(etiqueta, size=11, color=Theme.TEXTO_SEC),
                    valor_ctrl,
                ],
            ),
        )

    def _actualizar_escala(self, valor_extra: float = 0.0):
        nuevo_rango = self._calcular_rango(valor_extra)
        self.rango = nuevo_rango
        self.grafica.min_y = -nuevo_rango
        self.grafica.max_y = nuevo_rango
        marcas = (nuevo_rango, nuevo_rango / 2, 0.0, -nuevo_rango / 2, -nuevo_rango)
        for lbl, val in zip(self.lbl_eje_y, marcas):
            lbl.value = "0" if val == 0 else f"{val:+.0f}"

    def _actualizar_textos_formula(self):
        w1, w2, b = float(config.PESO_LUZ), float(config.PESO_SONIDO), float(config.SESGO)
        self.txt_w1.value = f"w1 (Luz): {w1:g}"
        self.txt_w2.value = f"w2 (Sonido): {w2:g}"
        self.txt_b.value = f"Bias (b): {b:+.1f}"
        self.txt_muestras.value = f"ON/OFF: {config.MUESTRAS_ON}/{config.MUESTRAS_OFF}"
        self.txt_formula.value = (
            f"z = ({w1:g}×{self._ultimo_x1:.2f}) + ({w2:g}×{self._ultimo_x2:.2f}) + ({b:+.1f}) = {self._ultimo_z:+.2f}"
        )

    def actualizar_parametros(self):
        b = float(config.SESGO)
        self._actualizar_escala(self._ultimo_z)
        self.serie_bias.points = self._linea_horizontal(b)
        self.val_bias.value = f"{b:+.1f}"
        self._actualizar_textos_formula()

    def agregar_punto(self, x1: float, x2: float, z: float):
        w1, w2, b = float(config.PESO_LUZ), float(config.PESO_SONIDO), float(config.SESGO)
        aporte_luz = w1 * x1
        aporte_sonido = w2 * x2

        self._ultimo_x1, self._ultimo_x2, self._ultimo_z = x1, x2, z
        self._actualizar_escala(max(abs(aporte_luz), abs(aporte_sonido), abs(z)))
        self.serie_bias.points = self._linea_horizontal(b)

        self.val_w1x1.value = f"{aporte_luz:+.2f}"
        self.val_w2x2.value = f"{aporte_sonido:+.2f}"
        self.val_bias.value = f"{b:+.1f}"
        self.val_z.value = f"{z:+.2f}"
        self._actualizar_textos_formula()

        for clave, valor in (("w1x1", aporte_luz), ("w2x2", aporte_sonido), ("z", z)):
            self.historicos[clave].append(valor)
            self.series[clave].points = self._puntos(self.historicos[clave])
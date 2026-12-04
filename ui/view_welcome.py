import flet as ft
from ui.theme import Theme


class WelcomeView(ft.Container):
    def __init__(self):
        super().__init__(expand=True, alignment=ft.Alignment(0, 0), padding=30)
        self.content = ft.Container(
            width=900,
            bgcolor=Theme.PANEL,
            padding=36,
            border_radius=20,
            border=ft.Border.all(1, Theme.BORDE),
            content=ft.Column(
                spacing=20,
                tight=True,
                controls=[
                    ft.Row(
                        spacing=14,
                        controls=[
                            ft.Container(
                                bgcolor=Theme.FONDO,
                                padding=14,
                                border_radius=14,
                                content=ft.Icon(ft.Icons.PSYCHOLOGY, color=Theme.AZUL, size=36),
                            ),
                            ft.Column(
                                spacing=2,
                                controls=[
                                    ft.Text("Neurona Artificial — ESP32", size=24, weight=ft.FontWeight.BOLD, color=Theme.TEXTO),
                                    ft.Text("Sistema Embebido de Percepción Sensorial", size=13, color=Theme.AZUL),
                                ],
                            ),
                        ],
                    ),
                    ft.Divider(color=Theme.BORDE),
                    ft.Text(
                        "Firmware en MicroPython que lee un sensor de luz y un micrófono, evalúa sus señales "
                        "con una neurona artificial y controla indicadores, una alarma y una pantalla LCD. "
                        "Funciona localmente por USB sin requerir Wi-Fi ni MQTT.",
                        size=15,
                        color=Theme.TEXTO,
                    ),
                    ft.Row(
                        spacing=12,
                        controls=[
                            self._chip(ft.Icons.LIGHT_MODE, "Sensor de Luz (LDR)", Theme.AMARILLO),
                            self._chip(ft.Icons.MIC, "Micrófono Ambiental", Theme.AZUL),
                            self._chip(ft.Icons.USB, "Comunicación Serial Local", Theme.VERDE),
                        ],
                    ),
                ],
            ),
        )

    @staticmethod
    def _chip(icono, texto: str, color: str) -> ft.Container:
        return ft.Container(
            bgcolor=Theme.FONDO,
            padding=ft.Padding(12, 8, 12, 8),
            border_radius=10,
            content=ft.Row(
                spacing=8,
                controls=[
                    ft.Icon(icono, size=16, color=color),
                    ft.Text(texto, size=12, color=Theme.TEXTO_SEC),
                ],
            ),
        )
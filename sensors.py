import time
from machine import Pin, ADC
import config


def crear_adc(pin):
    adc = ADC(Pin(pin))
    adc.atten(ADC.ATTN_11DB)  # Rango 0 a 3.3 V
    try:
        adc.width(ADC.WIDTH_12BIT)
    except AttributeError:
        pass
    return adc


class Sensores:
    def __init__(self):
        self.boton = Pin(config.PIN_BOTON, Pin.IN, Pin.PULL_UP)
        self.microfono = crear_adc(config.PIN_MICROFONO)
        self.ldr = crear_adc(config.PIN_LDR)

        self.mic_centro = 2048.0   # Punto medio DC del microfono
        self.ruido_base = 0
        self.ruido_suave = 0.0

        self.luz_suave = 0.0
        self.luz_ambiente = 0
        self.luz_min = 0
        self.luz_max = 4095

    def boton_pulsado(self):
        return self.boton.value() == 0

    def leer_luz(self):
        # Media recortada: descarta el 20% mas bajo y el 20% mas alto (quita picos del ADC)
        n = max(5, config.LUZ_MUESTRAS)
        muestras = [self.ldr.read() for _ in range(n)]
        muestras.sort()
        recorte = n // 5
        validas = muestras[recorte : n - recorte]
        return sum(validas) // len(validas)

    def leer_ruido(self):
        # Desviacion media absoluta (MAD): inmune a picos de una sola muestra
        inicio = time.ticks_ms()
        suma = 0
        suma_abs = 0
        n = 0
        centro = self.mic_centro

        while time.ticks_diff(time.ticks_ms(), inicio) < config.VENTANA_MIC_MS:
            valor = self.microfono.read()
            suma += valor
            suma_abs += abs(valor - centro)
            n += 1

        if n == 0:
            return 0

        # Ajusta lentamente el centro DC ante derivas de voltaje o temperatura
        media = suma / n
        self.mic_centro = centro * 0.90 + media * 0.10

        # Factor x4 para mantener escala compatible con MIC_MAXIMO
        return int((suma_abs / n) * 4)

    def calibrar(self):
        # 1. Calcular el centro DC real del microfono en reposo
        total_dc = 0
        for _ in range(100):
            total_dc += self.microfono.read()
            time.sleep_us(200)
        self.mic_centro = total_dc / 100.0

        # 2. Usar percentil 80 del silencio para evitar rebotes en reposo
        lecturas_ruido = [self.leer_ruido() for _ in range(config.MUESTRAS_CALIBRACION)]
        lecturas_ruido.sort()
        idx = min(len(lecturas_ruido) - 1, int(len(lecturas_ruido) * 0.80))
        self.ruido_base = lecturas_ruido[idx]
        self.ruido_suave = float(self.ruido_base)

        # 3. Mediana de 10 lecturas de luz para referencia estable
        lecturas_luz = [self.leer_luz() for _ in range(10)]
        lecturas_luz.sort()
        ambiente = lecturas_luz[len(lecturas_luz) // 2]

        self.luz_suave = float(ambiente)
        self.luz_ambiente = ambiente
        self.luz_min = ambiente
        self.luz_max = min(4095, ambiente + config.LUZ_MARGEN)

        print(
            "Calibrado. Centro mic:", int(self.mic_centro),
            "| Ruido base:", self.ruido_base,
            "| Luz ambiente:", ambiente,
        )

    def leer_entradas(self):
        # Luz suavizada
        lectura_luz = self.leer_luz()
        self.luz_suave = self.luz_suave * (1.0 - config.LUZ_SUAVIZADO) + lectura_luz * config.LUZ_SUAVIZADO
        luz = int(self.luz_suave)

        # Sonido suavizado (sube rapido ante sonidos reales y cae sin saltos)
        lectura_ruido = self.leer_ruido()
        alpha_ruido = 0.40 if lectura_ruido > self.ruido_suave else 0.25
        self.ruido_suave = self.ruido_suave * (1.0 - alpha_ruido) + lectura_ruido * alpha_ruido
        ruido = int(self.ruido_suave)

        if luz < self.luz_min:
            self.luz_min = luz
        if luz > self.luz_max:
            self.luz_max = luz

        # Zona muerta pequena (10 unidades ADC) para mantener 0% limpio en reposo
        diff_luz = luz - self.luz_ambiente
        if diff_luz < 10:
            diff_luz = 0
        x1 = min(1.0, diff_luz / max(1, config.LUZ_MARGEN))

        diff_ruido = ruido - self.ruido_base
        if diff_ruido < 10:
            diff_ruido = 0
        x2 = min(1.0, diff_ruido / max(1, config.MIC_MAXIMO))

        return x1, x2, luz, ruido
from datetime import datetime
from decimal import Decimal, InvalidOperation, getcontext
from pathlib import Path
import html
import json
import re
import sqlite3

from kivy.app import App
from kivy.clock import Clock
from kivy.core.clipboard import Clipboard
from kivy.core.image import Image as CoreImage
from kivy.core.text import LabelBase
from kivy.core.window import Window
from kivy.animation import Animation
from kivy.graphics import Color, Ellipse, Line, Rectangle, RoundedRectangle, Triangle
from kivy.metrics import dp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.image import Image
from kivy.uix.label import Label as KivyLabel
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

getcontext().prec = 28

# ─────────────────────────────────────────────────────────────────
#  TU INFORMACIÓN  (edita aquí; lo que dejes vacío no se muestra)
# ─────────────────────────────────────────────────────────────────
ASSET_DIR = Path(__file__).resolve().parent
APP_NAME = "Calculadora SB7"
APP_VERSION = "1.8"
BRAND = "SB7 Digital Solutions"
AUTHOR = ""                 # ej. "Tu nombre"
INFO_LINES = [              # ej. "WhatsApp: +57 300 000 0000"
    # "WhatsApp: +57 ...",
    # "Correo: ...@...",
    # "Web / Instagram: ...",
]
LOGO_FILE = ASSET_DIR / "logo.png"      # cambia el archivo para usar tu logo
ICON_FILE = ASSET_DIR / "icon.png"
GEAR_FILE = ASSET_DIR / "gear.png"

# ─────────────────────────────────────────────────────────────────
#  Fuentes por tema (si el archivo falta, usa la fuente normal)
# ─────────────────────────────────────────────────────────────────
FONT_FILES = {"pixel": "PressStart2P-Regular.ttf", "steam": "Cinzel.ttf"}
FONT_FAMILIES = {}
for _key, _file in FONT_FILES.items():
    _path = ASSET_DIR / "fonts" / _file
    if _path.exists():
        LabelBase.register(name=f"sb7_{_key}", fn_regular=str(_path), fn_bold=str(_path))
        FONT_FAMILIES[_key] = f"sb7_{_key}"

FONT_STATE = {"name": "Roboto", "scale": 1.0, "user": 1.0}

# Tamaño de letra elegido por el usuario (Menú → Tamaño de letra)
SIZES = {"Pequeño": 0.75, "Mediano": 0.88, "Grande": 1.0}
DEFAULT_SIZE = "Pequeño"

DEFAULT_STYLE = {
    "FONT": None, "FONT_SCALE": 1.0,
    "RADIUS": 14, "KEY_BORDER": None, "KEY_EDGE": 0,
    "PANEL_RADIUS": 14, "PANEL_BORDER": None, "PAD": 8,
    "RIVETS": False, "GEAR": False, "RIVET": (0.55, 0.38, 0.14, 1),
}


class Label(KivyLabel):
    """Label que usa la fuente y la escala del tema activo."""
    def __init__(self, **kwargs):
        kwargs.setdefault("font_name", FONT_STATE["name"])
        super().__init__(**kwargs)
        self.font_size = self.font_size * FONT_STATE["scale"]

# ─────────────────────────────────────────────────────────────────
#  Formato numérico (cámbialo a "." y "," para estilo colombiano)
# ─────────────────────────────────────────────────────────────────
THOUSANDS = ","
DECIMAL = "."

OPSET = {"+", "-", "×", "÷", "^"}
TOKEN_RE = re.compile(r"\d+(?:\.\d*)?|\.\d+|[+\-×÷^%]")
SPLIT_RE = re.compile(r"[+\-×÷^%]")
NUMBER_RE = re.compile(r"\d+(?:\.\d*)?|\.\d+")


# ─────────────────────────────────────────────────────────────────
#  Temas de color (cada tecla: (fondo, texto))
# ─────────────────────────────────────────────────────────────────
WHITE = (1, 1, 1, 1)
DEFAULT_THEME = "Grafito"

THEMES = {
    "Grafito": {   # oscuro, neutro, acento ámbar
        "BG": (0.07, 0.08, 0.10, 1), "PAPER": (0.11, 0.13, 0.16, 1),
        "INK": (0.93, 0.94, 0.96, 1), "OP_COLOR": (1.0, 0.69, 0.20, 1),
        "NOTE_COLOR": (0.45, 0.85, 0.78, 1), "DIM": (0.62, 0.66, 0.72, 1),
        "RULE": (0.35, 0.39, 0.45, 1), "ERR": (1.0, 0.47, 0.45, 1),
        "LIGHT": (0.93, 0.94, 0.96, 1), "POPUP_BG": (0.07, 0.08, 0.10, 1),
        "KEYS": {
            "num": ((0.17, 0.19, 0.23, 1), (0.93, 0.94, 0.96, 1)),
            "op": ((0.22, 0.25, 0.31, 1), (1.0, 0.69, 0.20, 1)),
            "clr": ((0.31, 0.35, 0.42, 1), (0.93, 0.94, 0.96, 1)),
            "eq": ((1.0, 0.69, 0.20, 1), (0.10, 0.08, 0.04, 1)),
            "hdr": ((0.20, 0.23, 0.28, 1), (0.93, 0.94, 0.96, 1)),
            "accent": ((0.13, 0.40, 0.38, 1), WHITE),
            "danger": ((0.75, 0.22, 0.25, 1), WHITE),
        },
    },
    "Papel": {     # claro, cálido, acento verde azulado y coral
        "BG": (0.70, 0.66, 0.58, 1), "PAPER": (1.0, 0.99, 0.96, 1), "KEY_BORDER": ((0.42, 0.37, 0.29, 1), 1.5),
        "INK": (0.16, 0.15, 0.13, 1), "OP_COLOR": (0.05, 0.43, 0.43, 1),
        "NOTE_COLOR": (0.65, 0.30, 0.08, 1), "DIM": (0.42, 0.40, 0.36, 1),
        "RULE": (0.70, 0.67, 0.60, 1), "ERR": (0.76, 0.14, 0.14, 1),
        "LIGHT": (0.96, 0.94, 0.90, 1), "POPUP_BG": (0.16, 0.14, 0.12, 1),
        "KEYS": {
            "num": ((1.0, 1.0, 1.0, 1), (0.16, 0.15, 0.13, 1)),
            "op": ((0.07, 0.45, 0.45, 1), WHITE),
            "clr": ((0.84, 0.80, 0.72, 1), (0.16, 0.15, 0.13, 1)),
            "eq": ((0.78, 0.30, 0.15, 1), WHITE),
            "hdr": ((0.82, 0.78, 0.70, 1), (0.16, 0.15, 0.13, 1)),
            "accent": ((0.16, 0.15, 0.13, 1), WHITE),
            "danger": ((0.70, 0.17, 0.17, 1), WHITE),
        },
    },
    "Océano": {    # oscuro azulado, acento cian
        "BG": (0.03, 0.07, 0.11, 1), "PAPER": (0.07, 0.14, 0.20, 1),
        "INK": (0.90, 0.96, 1.0, 1), "OP_COLOR": (0.30, 0.83, 0.87, 1),
        "NOTE_COLOR": (0.98, 0.76, 0.35, 1), "DIM": (0.58, 0.69, 0.78, 1),
        "RULE": (0.30, 0.42, 0.52, 1), "ERR": (1.0, 0.50, 0.48, 1),
        "LIGHT": (0.90, 0.96, 1.0, 1), "POPUP_BG": (0.03, 0.07, 0.11, 1),
        "KEYS": {
            "num": ((0.10, 0.19, 0.27, 1), (0.90, 0.96, 1.0, 1)),
            "op": ((0.12, 0.27, 0.37, 1), (0.30, 0.83, 0.87, 1)),
            "clr": ((0.22, 0.35, 0.46, 1), (0.90, 0.96, 1.0, 1)),
            "eq": ((0.30, 0.83, 0.87, 1), (0.02, 0.10, 0.14, 1)),
            "hdr": ((0.13, 0.25, 0.34, 1), (0.90, 0.96, 1.0, 1)),
            "accent": ((0.10, 0.45, 0.50, 1), WHITE),
            "danger": ((0.78, 0.25, 0.28, 1), WHITE),
        },
    },
    "Violeta": {   # el tema original
        "BG": (0.14, 0.11, 0.20, 1), "PAPER": (0.96, 0.95, 0.98, 1),
        "INK": (0.25, 0.15, 0.40, 1), "OP_COLOR": (0.42, 0.25, 0.63, 1),
        "NOTE_COLOR": (0.47, 0.34, 0.02, 1), "DIM": (0.40, 0.37, 0.48, 1),
        "RULE": (0.55, 0.50, 0.65, 1), "ERR": (0.72, 0.12, 0.20, 1),
        "LIGHT": (0.95, 0.93, 0.98, 1), "POPUP_BG": (0.10, 0.08, 0.15, 1),
        "KEYS": {
            "num": ((0.92, 0.88, 0.96, 1), (0.25, 0.15, 0.40, 1)),
            "op": ((0.42, 0.25, 0.63, 1), WHITE),
            "clr": ((0.78, 0.70, 0.90, 1), (0.25, 0.15, 0.40, 1)),
            "eq": ((0.92, 0.72, 0.25, 1), (0.25, 0.15, 0.40, 1)),
            "hdr": ((0.45, 0.35, 0.62, 1), WHITE),
            "accent": ((0.25, 0.15, 0.40, 1), WHITE),
            "danger": ((0.72, 0.20, 0.28, 1), WHITE),
        },
    },
}

THEMES.update({
    "Pixel": {     # años 80: neón sobre violeta (rosa, cian y amarillo)
        "BG": (0.07, 0.03, 0.16, 1), "PAPER": (0.10, 0.05, 0.22, 1),
        "INK": (0.45, 0.98, 1.0, 1), "OP_COLOR": (1.0, 0.35, 0.75, 1),
        "NOTE_COLOR": (1.0, 0.88, 0.30, 1), "DIM": (0.68, 0.58, 0.90, 1),
        "RULE": (0.35, 0.20, 0.58, 1), "ERR": (1.0, 0.45, 0.45, 1),
        "LIGHT": (0.96, 0.93, 1.0, 1), "POPUP_BG": (0.06, 0.02, 0.14, 1),
        "FONT": "pixel", "FONT_SCALE": 0.62,
        "RADIUS": 0, "PANEL_RADIUS": 0,
        "KEY_BORDER": ((0.0, 0.0, 0.0, 1), 2), "KEY_EDGE": 4,
        "PANEL_BORDER": ((1.0, 0.35, 0.75, 1), 3),
        "KEYS": {
            "num": ((0.22, 0.11, 0.44, 1), (0.88, 0.97, 1.0, 1)),
            "op": ((0.0, 0.62, 0.88, 1), (0.02, 0.02, 0.12, 1)),
            "clr": ((1.0, 0.45, 0.78, 1), (0.14, 0.0, 0.10, 1)),
            "eq": ((1.0, 0.86, 0.10, 1), (0.16, 0.05, 0.0, 1)),
            "hdr": ((0.38, 0.14, 0.64, 1), (1.0, 0.92, 1.0, 1)),
            "accent": ((0.0, 0.50, 0.50, 1), WHITE),
            "danger": ((0.86, 0.10, 0.36, 1), WHITE),
        },
    },
    "Steampunk": {  # latón, cobre y cuero; cinta de pergamino, remaches y engranaje
        "BG": (0.10, 0.07, 0.05, 1), "PAPER": (0.92, 0.84, 0.66, 1),
        "INK": (0.20, 0.12, 0.06, 1), "OP_COLOR": (0.60, 0.27, 0.08, 1),
        "NOTE_COLOR": (0.08, 0.38, 0.33, 1), "DIM": (0.38, 0.28, 0.18, 1),
        "RULE": (0.62, 0.50, 0.32, 1), "ERR": (0.70, 0.10, 0.08, 1),
        "LIGHT": (0.96, 0.90, 0.76, 1), "POPUP_BG": (0.14, 0.09, 0.06, 1),
        "FONT": "steam", "FONT_SCALE": 1.05,
        "RADIUS": 6, "PANEL_RADIUS": 10, "PAD": 16, "RIVETS": True, "GEAR": True,
        "KEY_BORDER": ((0.80, 0.60, 0.24, 1), 2),
        "PANEL_BORDER": ((0.80, 0.60, 0.24, 1), 3),
        "KEYS": {
            "num": ((0.24, 0.16, 0.11, 1), (0.96, 0.84, 0.50, 1)),
            "op": ((0.60, 0.29, 0.10, 1), (1.0, 0.95, 0.82, 1)),
            "clr": ((0.36, 0.31, 0.27, 1), (0.96, 0.90, 0.76, 1)),
            "eq": ((0.86, 0.66, 0.20, 1), (0.17, 0.10, 0.04, 1)),
            "hdr": ((0.32, 0.22, 0.14, 1), (0.96, 0.84, 0.50, 1)),
            "accent": ((0.10, 0.40, 0.35, 1), WHITE),
            "danger": ((0.62, 0.14, 0.11, 1), WHITE),
        },
    },
})


THEMES.update({
    "Claro": {     # limpio y luminoso, acento azul
        "BG": (0.92, 0.94, 0.97, 1), "PAPER": (1.0, 1.0, 1.0, 1),
        "INK": (0.10, 0.12, 0.16, 1), "OP_COLOR": (0.0, 0.40, 0.78, 1),
        "NOTE_COLOR": (0.55, 0.30, 0.0, 1), "DIM": (0.38, 0.42, 0.50, 1),
        "RULE": (0.74, 0.78, 0.85, 1), "ERR": (0.78, 0.12, 0.12, 1),
        "LIGHT": (0.95, 0.96, 0.98, 1), "POPUP_BG": (0.12, 0.14, 0.18, 1),
        "KEYS": {
            "num": ((1.0, 1.0, 1.0, 1), (0.10, 0.12, 0.16, 1)),
            "op": ((0.84, 0.90, 0.98, 1), (0.0, 0.34, 0.70, 1)),
            "clr": ((0.98, 0.76, 0.40, 1), (0.16, 0.10, 0.0, 1)),
            "eq": ((0.0, 0.45, 0.82, 1), WHITE),
            "hdr": ((0.80, 0.85, 0.93, 1), (0.10, 0.12, 0.16, 1)),
            "accent": ((0.0, 0.38, 0.72, 1), WHITE),
            "danger": ((0.78, 0.16, 0.16, 1), WHITE),
        },
    },
    "Casio": {     # cuerpo gris oscuro, pantalla LCD verdosa, AC naranja
        "BG": (0.17, 0.18, 0.21, 1), "PAPER": (0.80, 0.85, 0.77, 1),
        "INK": (0.08, 0.12, 0.08, 1), "OP_COLOR": (0.12, 0.30, 0.16, 1),
        "NOTE_COLOR": (0.38, 0.26, 0.02, 1), "DIM": (0.28, 0.34, 0.28, 1),
        "RULE": (0.58, 0.64, 0.56, 1), "ERR": (0.68, 0.08, 0.08, 1),
        "LIGHT": (0.92, 0.93, 0.92, 1), "POPUP_BG": (0.11, 0.12, 0.14, 1),
        "KEYS": {
            "num": ((0.11, 0.11, 0.12, 1), (0.95, 0.95, 0.95, 1)),
            "op": ((0.42, 0.43, 0.47, 1), WHITE),
            "clr": ((0.93, 0.64, 0.27, 1), (0.10, 0.07, 0.02, 1)),
            "eq": ((0.70, 0.71, 0.75, 1), (0.05, 0.05, 0.07, 1)),
            "hdr": ((0.74, 0.77, 0.84, 1), (0.10, 0.12, 0.18, 1)),
            "accent": ((0.0, 0.38, 0.60, 1), WHITE),
            "danger": ((0.72, 0.16, 0.16, 1), WHITE),
        },
    },
    "Contraste": { # máxima legibilidad: negro, blanco y amarillo
        "BG": (0.0, 0.0, 0.0, 1), "PAPER": (0.0, 0.0, 0.0, 1),
        "INK": (1.0, 1.0, 1.0, 1), "OP_COLOR": (1.0, 0.90, 0.0, 1),
        "NOTE_COLOR": (0.40, 0.90, 1.0, 1), "DIM": (0.82, 0.82, 0.82, 1),
        "RULE": (0.55, 0.55, 0.55, 1), "ERR": (1.0, 0.50, 0.50, 1),
        "LIGHT": (1.0, 1.0, 1.0, 1), "POPUP_BG": (0.0, 0.0, 0.0, 1),
        "KEY_BORDER": ((1.0, 1.0, 1.0, 1), 2), "PANEL_BORDER": ((1.0, 1.0, 1.0, 1), 2),
        "KEYS": {
            "num": ((0.10, 0.10, 0.10, 1), (1.0, 1.0, 1.0, 1)),
            "op": ((0.0, 0.0, 0.0, 1), (1.0, 0.90, 0.0, 1)),
            "clr": ((0.85, 0.85, 0.85, 1), (0.0, 0.0, 0.0, 1)),
            "eq": ((1.0, 0.90, 0.0, 1), (0.0, 0.0, 0.0, 1)),
            "hdr": ((0.22, 0.22, 0.22, 1), (1.0, 1.0, 1.0, 1)),
            "accent": ((0.0, 0.35, 0.75, 1), WHITE),
            "danger": ((0.80, 0.10, 0.10, 1), WHITE),
        },
    },
    "Científica": {  # calculadora científica: pantalla LCD azul-verdosa, teclas oscuras
        "BG": (0.07, 0.07, 0.09, 1), "PAPER": (0.82, 0.89, 0.88, 1),
        "INK": (0.05, 0.08, 0.09, 1), "OP_COLOR": (0.08, 0.28, 0.34, 1),
        "NOTE_COLOR": (0.38, 0.27, 0.0, 1), "DIM": (0.28, 0.36, 0.37, 1),
        "RULE": (0.60, 0.68, 0.67, 1), "ERR": (0.70, 0.08, 0.08, 1),
        "LIGHT": (0.94, 0.94, 0.95, 1), "POPUP_BG": (0.08, 0.08, 0.10, 1),
        "KEY_BORDER": ((0.03, 0.03, 0.04, 1), 1.5),
        "KEYS": {
            "num": ((0.14, 0.14, 0.16, 1), (0.96, 0.96, 0.97, 1)),
            "op": ((0.24, 0.24, 0.27, 1), (0.96, 0.96, 0.97, 1)),
            "clr": ((0.93, 0.55, 0.30, 1), (0.08, 0.05, 0.02, 1)),
            "eq": ((0.99, 0.78, 0.25, 1), (0.10, 0.07, 0.0, 1)),
            "hdr": ((0.30, 0.30, 0.33, 1), (0.96, 0.96, 0.97, 1)),
            "accent": ((0.42, 0.32, 0.80, 1), WHITE),
            "danger": ((0.78, 0.16, 0.16, 1), WHITE),
        },
    },
})

# ─────────────────────────────────────────────────────────────────
#  Motor de cálculo (Decimal: sin errores de punto flotante)
# ─────────────────────────────────────────────────────────────────
def parse(expression):
    """Devuelve [[operador, Decimal, es_porcentaje, texto], ...]."""
    tokens = TOKEN_RE.findall(expression)
    terms, op, sign, start = [], "", 1, 0
    if tokens and tokens[0] == "-":
        sign, start = -1, 1
    expecting_number = True
    for tok in tokens[start:]:
        if tok in OPSET:
            if expecting_number:
                raise ValueError("operador inesperado")
            op, expecting_number = tok, True
        elif tok == "%":
            if expecting_number or terms[-1][2]:
                raise ValueError("porcentaje inesperado")
            terms[-1][2] = True
        else:
            if not expecting_number:
                raise ValueError("número inesperado")
            text = tok if sign == 1 else "-" + tok
            terms.append([op, Decimal(tok) * sign, False, text])
            op, sign, expecting_number = "", 1, False
    if expecting_number:
        raise ValueError("expresión incompleta")
    return terms


def apply_powers(terms):
    """La potencia ^ se resuelve antes que × ÷ + −."""
    out = []
    for op, value, pct, text in terms:
        if op == "^" and out:
            exponent = value / 100 if pct else value
            base = out[-1]
            out[-1] = [base[0], base[1] ** exponent, base[2], base[3]]
        else:
            out.append([op, value, pct, text])
    return out


def evaluate(terms):
    """× y ÷ antes que + y −. 'A + B%' significa A + (B% de A)."""
    terms = apply_powers(terms)
    total, sign, current = Decimal(0), 1, None
    for op, value, pct, _ in terms:
        if op in ("", "+", "-"):
            if current is not None:
                total += sign * current
            if pct and op:
                value = total * value / 100
            elif pct:
                value = value / 100
            sign = -1 if op == "-" else 1
            current = value
        else:
            if pct:
                value = value / 100
            if op == "×":
                current *= value
            elif op == "mod":
                if value == 0:
                    raise ZeroDivisionError
                current = current % value
            else:
                if value == 0:
                    raise ZeroDivisionError
                current /= value
    if current is not None:
        total += sign * current
    return total


def division_remainder(terms):
    """(cociente, residuo) si la operación es una división entera simple, si no None."""
    if len(terms) == 2 and terms[1][0] == "÷" and not any(t[2] for t in terms):
        a, b = terms[0][1], terms[1][1]
        if a == a.to_integral_value() and b == b.to_integral_value() and a >= 0 and b > 0:
            return divmod(int(a), int(b))
    return None


def to_text(value):
    value = value.quantize(Decimal("1e-10"))
    text = format(value, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text


def pretty(text):
    sign = "-" if text.startswith("-") else ""
    whole, dot, frac = text.lstrip("-").partition(".")
    whole = f"{int(whole or 0):,}".replace(",", THOUSANDS)
    return sign + whole + (DECIMAL + frac if dot else "")


def show_expression(expression):
    out = []
    for i, tok in enumerate(TOKEN_RE.findall(expression)):
        if tok in OPSET and i > 0:
            out.append(f" {tok} ")
        elif tok in ("%", "-"):
            out.append(tok)
        else:
            out.append(pretty(tok))
    return "".join(out)


def clean_number(raw):
    """Convierte texto copiado ('$ 1.234,56', '1,234.56', '-3,5') en '1234.56'.
    Devuelve None si el texto no contiene exactamente un número."""
    groups = re.findall(r"[.,]?\d[\d.,]*", raw or "")
    if len(groups) != 1:
        return None
    negative = bool(re.search(r"[-\u2212]\s*\$?\s*\d", raw))
    text = groups[0].rstrip(".,")
    if text[:1] in (".", ","):
        text = "0" + text
    if "." in text and "," in text:
        decimal = "." if text.rfind(".") > text.rfind(",") else ","
        thousands = "," if decimal == "." else "."
        text = text.replace(thousands, "").replace(decimal, ".")
    else:
        for sep in (".", ","):
            if sep in text:
                parts = text.split(sep)
                if len(parts) > 2:
                    text = "".join(parts)                    # 1.234.567 -> miles
                elif len(parts[1]) == 3 and 1 <= len(parts[0]) <= 3 and parts[0] != "0":
                    text = "".join(parts)                    # 1.234 -> miles
                else:
                    text = parts[0] + "." + parts[1]         # 3,5 -> decimal
                break
    if not re.fullmatch(r"\d+(?:\.\d+)?", text):
        return None
    return ("-" if negative else "") + text




TOK = re.compile(r"\d+(?:\.\d*)?|\.\d+|mod|[+\-×÷%()]")


def calc(expr):
    """Evalúa una operación con paréntesis, %, mod, × ÷ antes que + −. Cierra paréntesis faltantes."""
    text = expr.replace(" ", "")
    toks = TOK.findall(text)
    if "".join(toks) != text:
        raise ValueError("símbolo no válido")
    pos = [0]

    def peek():
        return toks[pos[0]] if pos[0] < len(toks) else None

    def take():
        pos[0] += 1
        return toks[pos[0] - 1]

    def primary():
        t = peek()
        if t == "(":
            take()
            value = additive()
            if peek() == ")":
                take()
            return value, False
        if t is not None and (t[0].isdigit() or t[0] == "."):
            take()
            value = Decimal(t)
            if peek() == "%":
                take()
                return value, True            # número con %: se resuelve según el contexto
            return value, False
        raise ValueError("falta un número")

    def unary():
        if peek() in ("-", "+"):
            sign = take()
            value, pct = unary()
            return (-value if sign == "-" else value), pct
        return primary()

    def term():
        value, pct = unary()
        if peek() not in ("×", "÷", "mod"):
            return value, pct
        if pct:
            value = value / 100
        while peek() in ("×", "÷", "mod"):
            op = take()
            right, rpct = unary()
            if rpct:
                right = right / 100
            if op == "×":
                value = value * right
            else:
                if right == 0:
                    raise ZeroDivisionError
                value = value / right if op == "÷" else value % right
        return value, False

    def additive():
        value, pct = term()
        if pct:
            value = value / 100
        while peek() in ("+", "-"):
            op = take()
            right, rpct = term()
            if rpct:
                right = value * right / 100       # A + B%  =  A + (B% de A)
            value = value + right if op == "+" else value - right
        return value

    result = additive()
    if pos[0] != len(toks):
        raise ValueError("sobra algo")
    return result


def fmt_expr(expr):
    """Operación con miles y espacios: 12000+19% → 12,000 + 19%."""
    out = []
    for tok in TOK.findall(expr):
        if tok in ("+", "-", "×", "÷", "mod"):
            prev = out[-1].strip() if out else ""
            unary = tok == "-" and (not out or prev.endswith("(") or prev in ("+", "-", "×", "÷", "Mod"))
            out.append(tok if unary else f" {'Mod' if tok == 'mod' else tok} ")
        elif tok in ("(", ")", "%"):
            out.append(tok)
        else:
            out.append(pretty(tok))
    return "".join(out)


def group_digits(tok):
    """Agrupa miles SIN tocar los dígitos (conserva ceros a la izquierda y a la derecha)."""
    whole, dot, frac = tok.partition(".")
    parts = []
    while len(whole) > 3:
        parts.insert(0, whole[-3:])
        whole = whole[:-3]
    parts.insert(0, whole)
    return THOUSANDS.join(parts) + (DECIMAL + frac if dot else "")


def fmt_edit(expr, cur):
    """La operación formateada y partida en el cursor. Se formatea completa, no por mitades."""
    out, split = "", (0 if cur <= 0 else None)
    for m in TOK.finditer(expr):
        tok = m.group()
        if tok in ("+", "-", "×", "÷", "mod"):
            prev = out.strip()
            unary = tok == "-" and (not out or prev.endswith("(") or prev[-1:] in ("+", "-", "×", "÷")
                                    or prev.endswith("Mod"))
            piece = tok if unary else f" {'Mod' if tok == 'mod' else tok} "
        elif tok in ("(", ")", "%"):
            piece = tok
        else:
            piece = group_digits(tok)
        if split is None and m.start() < cur <= m.end():
            inner = cur - m.start()
            if inner >= len(tok):
                split = len(out) + len(piece)
            else:
                seen = idx = 0
                while idx < len(piece) and seen < inner:
                    if piece[idx] != THOUSANDS:
                        seen += 1
                    idx += 1
                split = len(out) + idx
        out += piece
    if split is None:
        split = len(out)
    return out[:split], out[split:]



# ─────────────────────────────────────────────────────────────────
#  Base de datos
# ─────────────────────────────────────────────────────────────────
class Database:
    def __init__(self, filename):
        self.connection = sqlite3.connect(str(filename))
        c = self.connection
        c.execute("""
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                expression TEXT NOT NULL, result TEXT NOT NULL,
                detail TEXT NOT NULL, created_at TEXT NOT NULL
            )
        """)
        c.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        c.execute("""
            CREATE TABLE IF NOT EXISTS tapes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL, data TEXT NOT NULL, updated_at TEXT NOT NULL
            )
        """)
        c.commit()

    @staticmethod
    def _now():
        return datetime.now().strftime("%d/%m/%Y %H:%M")

    # historial de operaciones
    def save_operation(self, expression, result, detail):
        self.connection.execute(
            "INSERT INTO history(expression,result,detail,created_at) VALUES(?,?,?,?)",
            (expression, result, detail, self._now()))
        self.connection.commit()

    def records(self):
        return self.connection.execute(
            "SELECT id,expression,result,detail,created_at FROM history ORDER BY id DESC"
        ).fetchall()

    def delete(self, record_id):
        self.connection.execute("DELETE FROM history WHERE id=?", (record_id,))
        self.connection.commit()

    def clear(self):
        self.connection.execute("DELETE FROM history")
        self.connection.commit()

    # ajustes
    def get_setting(self, key, default=None):
        row = self.connection.execute(
            "SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return row[0] if row else default

    def set_setting(self, key, value):
        self.connection.execute(
            "INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (key, value))
        self.connection.commit()

    # cintas guardadas
    def tapes(self):
        return self.connection.execute(
            "SELECT id, name, updated_at FROM tapes ORDER BY id DESC").fetchall()

    def load_tape(self, tape_id):
        return self.connection.execute(
            "SELECT name, data FROM tapes WHERE id=?", (tape_id,)).fetchone()

    def create_tape(self, name, data):
        cur = self.connection.execute(
            "INSERT INTO tapes(name,data,updated_at) VALUES(?,?,?)", (name, data, self._now()))
        self.connection.commit()
        return cur.lastrowid

    def save_tape(self, tape_id, name, data):
        self.connection.execute(
            "UPDATE tapes SET name=?, data=?, updated_at=? WHERE id=?",
            (name, data, self._now(), tape_id))
        self.connection.commit()

    def delete_tape(self, tape_id):
        self.connection.execute("DELETE FROM tapes WHERE id=?", (tape_id,))
        self.connection.commit()

    def close(self):
        self.connection.close()


# ─────────────────────────────────────────────────────────────────
#  Botón con retroalimentación al presionar
# ─────────────────────────────────────────────────────────────────
class TapRow(ButtonBehavior, BoxLayout):
    """Fila de la cinta que se puede tocar para editarla."""


class TapLabel(ButtonBehavior, Label):
    """Texto de la cinta que se puede tocar para editarlo."""


class KeyButton(Button):
    def __init__(self, bg_color, text_color=(1, 1, 1, 1), radius=14, border=None, edge=0,
                 **kwargs):
        kwargs.setdefault("font_size", "20sp")
        kwargs.setdefault("font_name", FONT_STATE["name"])
        super().__init__(**kwargs)
        self.font_size = self.font_size * FONT_STATE["scale"]
        self.background_normal = ""
        self.background_down = ""
        self.background_color = (0, 0, 0, 0)
        self.color = text_color
        self.base_color = bg_color
        self._radius = dp(radius)
        self._edge = dp(edge)
        self._border_width = dp(border[1]) if border else 0
        with self.canvas.before:
            self._tint = Color(*bg_color)
            self.shape = RoundedRectangle(pos=self.pos, size=self.size, radius=[self._radius])
            if edge:   # franja inferior más oscura: efecto de relieve pixel art
                r, g, b, a = bg_color
                self._edge_tint = Color(r * 0.55, g * 0.55, b * 0.55, a)
                self.edge_shape = Rectangle(pos=self.pos, size=(self.width, self._edge))
            if border:
                Color(*border[0])
                self.outline = Line(width=self._border_width, rectangle=(0, 0, 0, 0))
        self.bind(pos=self._update_shape, size=self._update_shape, state=self._on_state)

    def restyle(self, bg_color, text_color):
        self.base_color = bg_color
        self._tint.rgba = bg_color
        self.color = text_color
        if self._edge:
            r, g, b, a = bg_color
            self._edge_tint.rgba = (r * 0.55, g * 0.55, b * 0.55, a)

    def _update_shape(self, *_):
        x, y = self.pos
        w, h = self.size
        self.shape.pos = self.pos
        self.shape.size = self.size
        if self._edge:
            self.edge_shape.pos = self.pos
            self.edge_shape.size = (w, 0 if self.state == "down" else self._edge)
        if self._border_width:
            half = self._border_width / 2
            box = (x + half, y + half, w - 2 * half, h - 2 * half)
            if self._radius:
                self.outline.rounded_rectangle = box + (self._radius,)
            else:
                self.outline.rectangle = box

    def _on_state(self, _, state):
        r, g, b, a = self.base_color
        if state != "down":
            self._tint.rgba = self.base_color
        elif 0.299 * r + 0.587 * g + 0.114 * b < 0.4:
            self._tint.rgba = (r + (1 - r) * 0.22, g + (1 - g) * 0.22, b + (1 - b) * 0.22, a)
        else:
            self._tint.rgba = (r * 0.78, g * 0.78, b * 0.78, a)
        self._update_shape()


class IconButton(KeyButton):
    """Tecla con un dibujo (flechas y borrar) en vez de texto."""
    def __init__(self, bg_color, text_color, icon, **kwargs):
        super().__init__(bg_color, text_color=text_color, **kwargs)
        self.icon = icon
        with self.canvas.after:
            Color(*text_color)
            if icon == "back":
                self._outline = Line(points=[0] * 10, width=dp(1.0), close=True)
                self._cross = [Line(points=[0] * 4, width=dp(1.0)),
                               Line(points=[0] * 4, width=dp(1.0))]
            else:
                self._tri = Triangle(points=[0] * 6)
        self.bind(pos=self._draw_icon, size=self._draw_icon)

    def _draw_icon(self, *_):
        cx, cy = self.center_x, self.center_y
        s = min(self.width, self.height) * 0.22
        if self.icon == "back":
            w, h = s * 1.7, s * 0.95
            self._outline.points = [cx - w, cy, cx - w * 0.45, cy + h, cx + w, cy + h,
                                    cx + w, cy - h, cx - w * 0.45, cy - h]
            k, x2 = s * 0.45, cx + w * 0.25
            self._cross[0].points = [x2 - k, cy - k, x2 + k, cy + k]
            self._cross[1].points = [x2 - k, cy + k, x2 + k, cy - k]
        elif self.icon == "up":
            self._tri.points = [cx - s, cy - s * 0.6, cx + s, cy - s * 0.6, cx, cy + s * 0.8]
        elif self.icon == "down":
            self._tri.points = [cx - s, cy + s * 0.6, cx + s, cy + s * 0.6, cx, cy - s * 0.8]
        elif self.icon == "left":
            self._tri.points = [cx + s * 0.6, cy - s, cx + s * 0.6, cy + s, cx - s * 0.8, cy]
        else:
            self._tri.points = [cx - s * 0.6, cy - s, cx - s * 0.6, cy + s, cx + s * 0.8, cy]


# ─────────────────────────────────────────────────────────────────
#  App
# ─────────────────────────────────────────────────────────────────


# ─────────────────────────────────────────────────────────────────
#  App
# ─────────────────────────────────────────────────────────────────
class SB7Division(App):
    title = "Calculadora SB7"
    KEYMAP = {"*": "×", "x": "×", "/": "÷", ",": "."}

    # ── Construcción ───────────────────────────────────────────────
    KEY_H = 40
    CTRL_H = 32
    OPS = ("+", "-", "×", "÷", "mod")

    def build(self):
        Window.softinput_mode = "below_target"
        Window.bind(on_keyboard=self._on_keyboard)
        if ICON_FILE.exists():
            self.icon = str(ICON_FILE)
        data_dir = Path(self.user_data_dir)
        data_dir.mkdir(parents=True, exist_ok=True)
        self.database = Database(data_dir / "sb7_history.sqlite3")
        self.popups, self.undo_stack, self.redo_stack = [], [], []
        self.show_rules = True
        size = self.database.get_setting("size", DEFAULT_SIZE)
        self.size_name = size if size in SIZES else DEFAULT_SIZE
        name = self.database.get_setting("theme", DEFAULT_THEME)
        self._apply_theme(name if name in THEMES else DEFAULT_THEME)
        self._load_current_tape()
        self._reset_entry()
        return self._build_ui()

    # ── Sonido y toque largo ───────────────────────────────────────
    def _bind_key(self, button, token):
        """Toque = la tecla. En la tecla 00, mantener apretado escribe 000."""
        state = {"event": None, "long": False}

        def fire(_dt):
            state["long"], state["event"] = True, None
            self.press("000")

        def down(*_):
            state["long"] = False
            if token == "00":
                state["event"] = Clock.schedule_once(fire, 0.5)

        def up(*_):
            if state["event"] is not None:
                state["event"].cancel()
                state["event"] = None
            if state["long"]:
                state["long"] = False
                return
            self.press(token)

        button.bind(on_press=down, on_release=up)

    # ── Estado de la línea de operación ────────────────────────────
    def _calcs(self):
        return [ln for ln in self.sheet["lines"] if ln["kind"] == "calc"]

    def _default_name(self):
        return "Nueva cuenta " + datetime.now().strftime("%d/%m/%Y")

    def _reset_entry(self):
        self.expr, self.cur, self.hist, self.draft = "", 0, None, None
        calcs = self._calcs()
        self.last_result = calcs[-1]["result"] if calcs else ""

    def _set(self, expr, cur):
        self.expr, self.cur, self.hist = expr, cur, None

    def _insert(self, text):
        if len(self.expr) + len(text) > 60:
            self._flash("Operación muy larga", error=True)
            return False
        self._set(self.expr[:self.cur] + text + self.expr[self.cur:], self.cur + len(text))
        return True

    def _before(self):
        return self.expr[:self.cur]

    # ── Teclas ─────────────────────────────────────────────────────
    def press(self, key):
        self._flash_on = False
        if len(key) == 1 and key.isdigit() or key in ("00", "000"):
            self._key_digit(key)
        elif key == ".":
            self._key_dot()
        elif key in self.OPS:
            self._key_op(key)
        elif key == "%":
            self._key_percent()
        elif key == "(":
            self._key_open()
        elif key == ")":
            self._key_close()
        elif key == "+/-":
            self._key_negate()
        elif key == "=":
            self.equals()
        elif key == "DEL":
            self._key_delete()
        elif key == "AC":
            self.clear_all()
        elif key == "LEFT":
            self.cur -= 3 if self._before().endswith("mod") else (1 if self.cur else 0)
        elif key == "RIGHT":
            step = 3 if self.expr[self.cur:self.cur + 3] == "mod" else 1
            self.cur = min(len(self.expr), self.cur + step)
        elif key == "UP":
            self._history(-1)
        elif key == "DOWN":
            self._history(1)
        elif key in ("M+", "M-", "MC", "MR", "STO"):
            self._memory(key)
        elif key == "MENU":
            self.show_menu()
            return
        self._refresh_entry()

    def _key_digit(self, digit):
        before = self._before()
        if digit in ("00", "000"):
            digit = digit if before[-1:].isdigit() or before[-1:] == "." else "0"
        self._insert(("×" if before[-1:] in (")", "%") else "") + digit)

    def _key_dot(self):
        before, after = self._before(), self.expr[self.cur:]
        number = re.search(r"[\d.]*$", before).group() + re.match(r"[\d.]*", after).group()
        if "." in number:
            return
        prefix = "×" if before[-1:] in (")", "%") else ""
        self._insert(prefix + ("." if before[-1:].isdigit() else "0."))

    def _key_op(self, op):
        before = self._before()
        if not self.expr:
            if self.last_result:
                self._set(self.last_result, len(self.last_result))
                before = self._before()
            elif op == "-":
                self._insert("-")
                return
            else:
                self._flash("Escribe un número primero", error=True)
                return
        last = before[-1:]
        size = 3 if before.endswith("mod") else (1 if last and last in "+-×÷" else 0)
        if size:
            rest = before[:-size]
            if rest == "" or rest.endswith("("):
                return                              # era un signo negativo
            self._set(rest + op + self.expr[self.cur:], len(rest) + len(op))
        elif before == "" or last == "(":
            if op == "-":
                self._insert("-")
            else:
                self._flash("Escribe un número primero", error=True)
        else:
            self._insert(op)

    def _key_percent(self):
        if self._before()[-1:].isdigit() or self._before()[-1:] == ")":
            self._insert("%")
        else:
            self._flash("Escribe un número primero", error=True)

    def _key_open(self):
        self._insert(("×" if self._before()[-1:] in (")", "%") or self._before()[-1:].isdigit()
                      else "") + "(")

    def _key_close(self):
        before = self._before()
        if before.count("(") - before.count(")") <= 0:
            self._flash("No hay paréntesis abierto", error=True)
        elif before[-1:].isdigit() or before[-1:] in (")", "%"):
            self._insert(")")
        else:
            self._flash("Escribe un número antes de cerrar", error=True)

    def _key_negate(self):
        before, after = self._before(), self.expr[self.cur:]
        match = re.search(r"[\d.]+$", before)
        if not match:
            self._flash("Escribe un número primero", error=True)
            return
        start = match.start()
        tail = re.match(r"[\d.]*", after).group()
        number = before[start:] + tail
        rest = after[len(tail):]
        head = before[:start]
        if head == "-" or head.endswith("(-"):
            new = head[:-1] + number + rest
            cur = len(head) - 1 + len(number)
        elif head == "" or head.endswith("("):
            new, cur = head + "-" + number + rest, len(head) + 1 + len(number)
        else:
            new = head + "(-" + number + ")" + rest
            cur = len(head) + 3 + len(number)
        self._set(new, cur)

    def _key_delete(self):
        if self.cur:
            size = 3 if self._before().endswith("mod") else 1
            self._set(self.expr[:self.cur - size] + self.expr[self.cur:], self.cur - size)

    # ── Historial con ▲ ▼ ──────────────────────────────────────────
    def _history(self, direction):
        calcs = self._calcs()
        if not calcs:
            self._flash("La cuenta está vacía")
            return
        if self.hist is None:
            if direction > 0:
                return
            self.draft = (self.expr, self.cur)
            index = len(calcs) - 1
        else:
            index = self.hist + direction
        if index >= len(calcs):                     # ▼ pasado el último: vuelve al borrador
            expr, cur = self.draft or ("", 0)
            self.expr, self.cur, self.hist = expr, cur, None
            return
        index = max(0, index)
        self.expr, self.cur, self.hist = calcs[index]["expr"], len(calcs[index]["expr"]), index

    # ── Calcular y guardar en la cinta ─────────────────────────────
    def equals(self):
        expr = self.expr
        if not expr or re.fullmatch(r"-?[\d.]+", expr):
            return
        expr += ")" * (expr.count("(") - expr.count(")"))
        try:
            result = to_text(calc(expr))
        except ZeroDivisionError:
            self._flash("No se puede dividir entre 0", error=True, seconds=3)
            return
        except ArithmeticError:
            self._flash("Número demasiado grande", error=True, seconds=3)
            return
        except ValueError:
            self._flash("Operación incompleta", error=True, seconds=3)
            return
        self._push_undo()
        self.sheet["lines"].append(self._new_line("calc", expr=expr, result=result))
        self.expr, self.cur, self.hist, self.draft = "", 0, None, None
        self.last_result = result
        self._after_change(incremental=True)

    def clear_all(self):
        if self.expr:
            self._set("", 0)
            return
        if self.sheet["lines"]:
            self._push_undo()
            self.sheet["lines"].clear()
            self._reset_entry()
            self._after_change()
            self._flash("Cuenta borrada. Deshacer la recupera", seconds=3)

    def undo_last(self):
        if not self.undo_stack:
            self._flash("Nada que deshacer")
            return
        self.redo_stack.append(json.dumps(self._clean_sheet()))
        self._load_snapshot(self.undo_stack.pop())

    def _load_snapshot(self, snapshot):
        name = self.sheet["name"]
        self.sheet = json.loads(snapshot)
        self.sheet["name"] = name
        self._reset_entry()
        self._after_change()

    # ── Memoria ────────────────────────────────────────────────────
    def _current_value(self):
        for text in (self.expr + ")" * (self.expr.count("(") - self.expr.count(")")),
                     self.last_result):
            if not text:
                continue
            try:
                return calc(text)
            except (ValueError, ArithmeticError):
                continue
        return None

    def _memory(self, key):
        if key == "MC":
            self.database.set_setting("memory", "0")
            self._update_memory_label()
            self._flash("Memoria borrada")
            return
        if key == "MR":
            value = self._memory_value()
            if value == 0:
                self._flash("La memoria está vacía", error=True)
            else:
                self._insert(to_text(value))
            return
        current = self._current_value()
        if current is None:
            self._flash("No hay nada que guardar", error=True)
            return
        memory = self._memory_value()
        new = {"M+": memory + current, "M-": memory - current, "STO": current}[key]
        try:
            self.database.set_setting("memory", to_text(new))
        except ArithmeticError:
            self._flash("Número demasiado grande", error=True)
            return
        self._update_memory_label()
        self._flash(f"Memoria: {pretty(to_text(new))}")

    # ── Dibujo de la cinta ─────────────────────────────────────────
    def _render_tape(self, scroll=True, incremental=False):
        calcs = self._calcs()
        ids = [ln["id"] for ln in calcs]
        rendered = getattr(self, "_rendered", None)
        row = getattr(self, "entry_row", None)
        if (incremental and rendered is not None and row is not None and row.parent is self.tape
                and ids[:len(rendered)] == rendered):
            self.tape.remove_widget(row)
            if self.empty_hint.parent is not None:
                self.tape.remove_widget(self.empty_hint)
            new_lines = calcs[len(rendered):]
        else:
            self.tape.clear_widgets()
            self.tape.add_widget(Widget(size_hint_y=1))     # empuja las líneas hacia abajo
            if not calcs:
                self.tape.add_widget(self.empty_hint)
            new_lines = calcs
        for ln in new_lines:
            for widget in self._line_widgets(ln):
                self.tape.add_widget(widget)
        self._rendered = ids
        self.tape.add_widget(self._build_entry_row())
        self._refresh_entry()
        Clock.schedule_once(self._scroll_end, 0.05)

    def _line_widgets(self, ln):
        user = FONT_STATE["user"]
        expr = self._fit(TapLabel(text=fmt_expr(ln["expr"]), font_size="14sp", color=self.DIM,
                                  halign="right", valign="middle", shorten=True,
                                  shorten_from="left", size_hint_y=None, height=dp(22 * user)))
        result = self._fit(TapLabel(text=f"[b]= {pretty(ln['result'])}[/b]", markup=True,
                                    font_size="22sp", color=self.INK, halign="right",
                                    valign="middle", size_hint_y=None, height=dp(32 * user)))
        expr.bind(on_release=lambda *_, l=ln: self._recall(l))
        result.bind(on_release=lambda *_, l=ln: (self._insert(l["result"]), self._refresh_entry()))
        self._ruled(result)
        widgets = [expr, result]
        match = re.fullmatch(r"(\d+)÷(\d+)", ln["expr"])
        if match and int(match.group(2)) > 0:
            q, r = divmod(int(match.group(1)), int(match.group(2)))
            if r:
                widgets.insert(2, self._fit(Label(
                    text=f"Cociente {pretty(str(q))}   Residuo {pretty(str(r))}", font_size="13sp",
                    color=self.NOTE_COLOR, halign="right", valign="middle", size_hint_y=None,
                    height=dp(20 * user))))
        return widgets

    def _recall(self, ln):
        self._set(ln["expr"], len(ln["expr"]))
        self._refresh_entry()

    def _build_entry_row(self):
        """Memoria (si hay), línea que escribes y resultado previo: todas con letra grande."""
        user = FONT_STATE["user"]
        box = BoxLayout(orientation="vertical", size_hint_y=None)
        row = BoxLayout(size_hint_y=None, height=dp(44 * user))
        with row.canvas.before:
            Color(self.OP_COLOR[0], self.OP_COLOR[1], self.OP_COLOR[2], 0.16)
            tint = Rectangle(pos=row.pos, size=row.size)
        row.bind(pos=lambda w, *_: setattr(tint, "pos", w.pos),
                 size=lambda w, *_: setattr(tint, "size", w.size))
        self.entry_label = self._fit(Label(text="", markup=True, font_size="24sp", color=self.INK,
                                           halign="right", valign="middle", shorten=True,
                                           shorten_from="left"))
        row.add_widget(self.entry_label)
        self.preview = self._fit(Label(text="", markup=True, font_size="22sp", color=self.DIM,
                                       halign="right", valign="middle", size_hint_y=None,
                                       height=dp(32 * user)))
        box.add_widget(row)
        box.add_widget(self.preview)
        box.height = dp(44 * user) + dp(32 * user)
        self.entry_row = box
        return box

    def _update_memory_label(self):
        value = self._memory_value()
        label = getattr(self, "mem_label", None)
        if label is not None:
            label.text = f"[b]M  {pretty(to_text(value))}[/b]" if value != 0 else ""

    def _refresh_entry(self):
        label = getattr(self, "entry_label", None)
        if label is not None:
            color = "".join(f"{int(c * 255):02x}" for c in self.OP_COLOR[:3])
            left, right = fmt_edit(self.expr, self.cur)
            label.text = f"{left}[color={color}]|[/color]{right}"
            size = len(left) + len(right)
            label.font_size = f"{24 * FONT_STATE['scale'] * min(1.0, 20.0 / max(size, 1)):.1f}sp"
        self._update_status()

    def _update_status(self):
        if not hasattr(self, "preview"):
            return
        if not getattr(self, "_flash_on", False) and hasattr(self, "status"):
            self.status.text = ""
        text = ""
        if self.expr and not re.fullmatch(r"-?[\d.]+", self.expr):
            try:
                value = calc(self.expr + ")" * (self.expr.count("(") - self.expr.count(")")))
                text = "= " + pretty(to_text(value))
                match = re.fullmatch(r"(\d+)÷(\d+)", self.expr)
                if match and int(match.group(2)) > 0:
                    q, r = divmod(int(match.group(1)), int(match.group(2)))
                    if r:
                        text = f"= {pretty(str(q))}  Residuo {pretty(str(r))}"
            except (ValueError, ArithmeticError):
                text = ""
        self.preview.text = f"[b]{text}[/b]" if text else ""
        self.preview.font_size = f"{22 * FONT_STATE['scale'] * min(1.0, 22.0 / max(len(text), 1)):.1f}sp"

    # ── Menú y exportar ────────────────────────────────────────────
    def show_menu(self):
        scroll = ScrollView(do_scroll_x=False)
        inner = BoxLayout(orientation="vertical", spacing=dp(8), padding=dp(10), size_hint_y=None)
        inner.bind(minimum_height=inner.setter("height"))
        scroll.add_widget(inner)
        popup = self._popup("Menú", scroll, (0.8, 0.8))
        for text, action in (
            ("Cuentas guardadas", self.show_tapes),
            ("Copiar cuenta", self.copy_tape),
            ("Exportar TXT", lambda: self._export("txt", self.sheet_text())),
            ("Exportar HTML", lambda: self._export("html", self.sheet_html())),
            ("Tema de color", self.show_themes),
            ("Tamaño de letra", self.show_sizes),
            ("Acerca de SB7", self.menu_about),
        ):
            btn = self._btn("clr", text=text, font_size="16sp", size_hint_y=None, height=dp(52))
            btn.bind(on_release=lambda _, a=action: (popup.dismiss(), a()))
            inner.add_widget(btn)
        popup.open()

    def sheet_text(self):
        out = [f"{self.sheet['name']} - {datetime.now().strftime('%d/%m/%Y %H:%M')}",
               "=" * 32, ""]
        for ln in self._calcs():
            out.append(f"{fmt_expr(ln['expr']):>32}")
            out.append(f"{'= ' + pretty(ln['result']):>32}")
            out.append("-" * 32)
        return "\n".join(out) + "\n"

    def sheet_html(self):
        rows = "".join(
            f'<tr><td class="e">{html.escape(fmt_expr(ln["expr"]))}</td>'
            f'<td class="r">= {html.escape(pretty(ln["result"]))}</td></tr>'
            for ln in self._calcs())
        name = html.escape(self.sheet["name"])
        return ('<!DOCTYPE html><html lang="es"><head><meta charset="utf-8">'
                f"<title>{name}</title><style>body{{font-family:Arial,sans-serif;max-width:480px;"
                "margin:24px auto}table{width:100%;border-collapse:collapse}td{padding:6px;"
                "border-bottom:1px solid #ccc}.e{color:#666}.r{text-align:right;font-weight:bold}"
                f"</style></head><body><h2>{name}</h2><table>{rows}</table></body></html>")

    # ── Utilidades ─────────────────────────────────────────────────
    def _icon_btn(self, kind, icon, **kwargs):
        bg, fg = self.keys[kind]
        return IconButton(bg, fg, icon, radius=self.RADIUS, border=self.KEY_BORDER,
                          edge=self.KEY_EDGE, **kwargs)

    def _build_ui(self):
        root = BoxLayout(orientation="vertical", padding=dp(8), spacing=dp(5))

        # Nombre de la cinta (toca para cambiar de cinta)
        title = self._btn("hdr", text=self.sheet["name"], font_size="13sp", shorten=True,
                          halign="left", valign="middle", size_hint_y=None, height=dp(32))
        title.bind(size=lambda w, *_: setattr(w, "text_size", (w.width - dp(16), w.height)))
        title.bind(on_release=lambda *_: self.show_tapes())
        title.size_hint_y = 1
        bar = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(4))
        if LOGO_FILE.exists():
            bar.add_widget(Image(source=str(LOGO_FILE), size_hint=(None, 1),
                                width=dp(68), fit_mode="contain"))
        bar.add_widget(title)
        for text, action in (("Deshacer", self.undo_last), ("Rehacer", self.redo_last)):
            b = self._btn("hdr", text=text, font_size="12sp", size_hint_x=None, width=dp(70))
            b.bind(on_release=lambda _, a=action: a())
            bar.add_widget(b)
        root.add_widget(bar)

        # La cinta: las líneas nuevas entran por abajo y empujan a las anteriores hacia arriba
        self.board = BoxLayout(orientation="vertical", padding=dp(self.PAD), size_hint_y=1)
        self._paper(self.board, rivets=self.RIVETS, watermark=self.GEAR)
        self.tape_scroll = ScrollView(bar_width=dp(3), do_scroll_x=False)
        self.tape = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(0),
                              padding=[0, 0, dp(8), 0])
        self.tape.bind(minimum_height=self._fit_tape)
        self.tape_scroll.bind(height=self._fit_tape)
        self.tape_scroll.add_widget(self.tape)
        self.board.add_widget(self.tape_scroll)
        self.empty_hint = self._fit(Label(
            text="Escribe una operación y pulsa =\nQueda guardada en la cuenta.",
            font_size="13sp", color=self.DIM, halign="center", valign="middle",
            size_hint_y=None, height=dp(56)))
        root.add_widget(self.board)

        # Memoria (izquierda) y resultado en vivo / avisos (derecha)
        info = BoxLayout(size_hint_y=None, height=dp(30 * FONT_STATE["user"]))
        self.mem_label = self._fit(Label(text="", markup=True, font_size="22sp", color=self.OP_COLOR,
                                         halign="left", valign="middle", size_hint_x=0.58,
                                         shorten=True, shorten_from="right"))
        self.status = self._fit(Label(text="", font_size="12sp", color=self.DIM, halign="right",
                                      valign="middle", size_hint_x=0.42, shorten=True,
                                      shorten_from="right"))
        info.add_widget(self.mem_label)
        info.add_widget(self.status)
        root.add_widget(info)

        # Teclado: tres filas de control bajas y cinco filas de dígitos
        store = "X>M"
        control = [
            [("MENU", "MENU", "hdr"), ("M-", "M-", "mem"), ("M+", "M+", "mem"),
             (None, "DEL", "clr", "back"), ("AC", "AC", "clr")],
            [("MC", "MC", "mem"), (store, "STO", "mem"), ("MR", "MR", "mem"),
             (None, "UP", "hdr", "up"), ("Mod", "mod", "hdr")],
            [("(", "(", "hdr"), (")", ")", "hdr"), (None, "LEFT", "hdr", "left"),
             (None, "DOWN", "hdr", "down"), (None, "RIGHT", "hdr", "right")],
        ]
        digits = [
            [("7", "7", "num"), ("8", "8", "num"), ("9", "9", "num"), ("÷", "÷", "op")],
            [("4", "4", "num"), ("5", "5", "num"), ("6", "6", "num"), ("×", "×", "op")],
            [("1", "1", "num"), ("2", "2", "num"), ("3", "3", "num"), ("-", "-", "op")],
            [("0", "0", "num"), (".", ".", "num"), ("+/-", "+/-", "num"), ("+", "+", "op")],
            [("00", "00", "num"), ("%", "%", "op"), ("=", "=", "eq", None, 2)],
        ]
        keypad = BoxLayout(orientation="vertical", spacing=dp(4), size_hint_y=None,
                           height=dp(self.CTRL_H * len(control) + self.KEY_H * len(digits)
                                     + 4 * (len(control) + len(digits) - 1)))
        for specs, height, size in ([(r, self.CTRL_H, "15sp") for r in control]
                                    + [(r, self.KEY_H, "22sp") for r in digits]):
            row = BoxLayout(size_hint_y=None, height=dp(height), spacing=dp(4))
            for spec in specs:
                label, token, kind = spec[0], spec[1], spec[2]
                icon = spec[3] if len(spec) > 3 else None
                weight = spec[4] if len(spec) > 4 else 1
                if icon:
                    button = self._icon_btn(kind, icon, size_hint_x=weight)
                else:
                    button = self._btn(kind, text=label, font_size=size, size_hint_x=weight)
                self._bind_key(button, token)
                row.add_widget(button)
            keypad.add_widget(row)
        root.add_widget(keypad)

        self._render_tape()
        self._update_memory_label()
        return root

    def _fit_tape(self, *_):
        self.tape.height = max(self.tape.minimum_height, self.tape_scroll.height)

    @staticmethod
    def _fit(label):
        label.bind(size=lambda w, *_: setattr(w, "text_size", w.size))
        return label

    def _paper(self, widget, scale=1.0, rivets=False, watermark=False):
        radius = dp(self.PANEL_RADIUS * scale)
        border = self.PANEL_BORDER
        gear = line = None
        dots = []
        with widget.canvas.before:
            Color(*self.PAPER)
            rect = RoundedRectangle(pos=widget.pos, size=widget.size, radius=[radius])
            if watermark and GEAR_FILE.exists():
                Color(1, 1, 1, 1)
                gear = Rectangle(texture=CoreImage(str(GEAR_FILE)).texture,
                                 pos=widget.pos, size=(0, 0))
            if border:
                Color(*border[0])
                line = Line(width=dp(border[1]), rectangle=(0, 0, 0, 0))
            if rivets:
                for _ in range(4):
                    Color(*self.RIVET)
                    base = Ellipse(size=(0, 0))
                    Color(1, 0.9, 0.6, 0.55)
                    shine = Ellipse(size=(0, 0))
                    dots.append((base, shine))

        def update(*_):
            x, y = widget.pos
            w, h = widget.size
            rect.pos, rect.size = (x, y), (w, h)
            if gear is not None:
                side = min(w, h) * 0.95
                gear.size = (side, side)
                gear.pos = (x + (w - side) / 2, y + (h - side) / 2)
            if line is not None:
                half = dp(border[1]) / 2
                box = (x + half, y + half, w - 2 * half, h - 2 * half)
                if radius:
                    line.rounded_rectangle = box + (radius,)
                else:
                    line.rectangle = box
            if dots:
                d, inset = dp(8), dp(8)
                corners = ((x + inset, y + inset), (x + w - inset - d, y + inset),
                           (x + inset, y + h - inset - d), (x + w - inset - d, y + h - inset - d))
                for (base, shine), (cx, cy) in zip(dots, corners):
                    base.pos, base.size = (cx, cy), (d, d)
                    shine.pos, shine.size = (cx + d * 0.2, cy + d * 0.45), (d * 0.35, d * 0.35)

        widget.bind(pos=update, size=update)
        update()

    def _popup(self, title, body, size_hint, height=None):
        kwargs = {"size_hint": size_hint}
        if height:
            kwargs["height"] = height
        popup = Popup(title=title, content=body, background_color=self.POPUP_BG,
                      separator_color=self.OP_COLOR, title_font=FONT_STATE["name"],
                      title_size=f"{14 * FONT_STATE['scale']:.1f}sp", **kwargs)
        self.popups.append(popup)
        popup.bind(on_dismiss=lambda p: self.popups.remove(p) if p in self.popups else None)
        return popup

    def _message(self, title, text, height=200):
        body = BoxLayout(orientation="vertical", spacing=dp(10), padding=dp(10))
        body.add_widget(self._fit(Label(text=text, color=self.LIGHT,
                                        halign="center", valign="middle")))
        ok = self._btn("eq", text="Aceptar", font_size="16sp",
                       size_hint_y=None, height=dp(48))
        body.add_widget(ok)
        popup = self._popup(title, body, (0.85, None), height=dp(height))
        ok.bind(on_release=lambda *_: popup.dismiss())
        popup.open()

    def _confirm(self, title, text, yes_text, on_yes):
        body = BoxLayout(orientation="vertical", spacing=dp(10), padding=dp(10))
        body.add_widget(self._fit(Label(text=text, color=self.LIGHT,
                                        halign="center", valign="middle")))
        row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        no = self._btn("hdr", text="Cancelar", font_size="15sp")
        yes = self._btn("danger", text=yes_text, font_size="15sp")
        row.add_widget(no)
        row.add_widget(yes)
        body.add_widget(row)
        popup = self._popup(title, body, (0.85, None), height=dp(210))
        no.bind(on_release=lambda *_: popup.dismiss())
        yes.bind(on_release=lambda *_: (popup.dismiss(), on_yes()))
        popup.open()

    def _apply_theme(self, name):
        self.theme_name = name
        style = {**DEFAULT_STYLE, **THEMES[name]}
        for key, value in style.items():
            if key not in ("KEYS", "FONT", "FONT_SCALE"):
                setattr(self, key, value)
        self.keys = dict(style["KEYS"])
        self.keys["mem"] = (self.keys["hdr"][0], self._mem_color(self.keys["hdr"][0]))
        has_font = style["FONT"] in FONT_FAMILIES
        FONT_STATE["name"] = FONT_FAMILIES[style["FONT"]] if has_font else "Roboto"
        FONT_STATE["user"] = SIZES[self.size_name]
        FONT_STATE["scale"] = (style["FONT_SCALE"] if has_font else 1.0) * FONT_STATE["user"]
        Window.clearcolor = self.BG

    def _btn(self, kind, **kwargs):
        bg, fg = self.keys[kind]
        return KeyButton(bg, text_color=fg, radius=self.RADIUS, border=self.KEY_BORDER,
                         edge=self.KEY_EDGE, **kwargs)

    def _mem_color(self, background):
        def lum(c):
            f = lambda v: v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
            return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2])

        def contrast(a, b):
            hi, lo = sorted((lum(a), lum(b)), reverse=True)
            return (hi + 0.05) / (lo + 0.05)

        for color in (self.keys["eq"][0], self.OP_COLOR, self.keys["op"][1], self.keys["hdr"][1]):
            if contrast(color, background) >= 3.2:
                return color
        return self.keys["hdr"][1]

    def _on_keyboard(self, window, key, scancode, codepoint, modifier):
        if key == 27:  # Esc / botón atrás de Android
            if self.popups:
                self.popups[-1].dismiss()
                return True
            return False
        if self.popups:
            return False
        arrows = {276: "LEFT", 275: "RIGHT", 273: "UP", 274: "DOWN"}
        if key in arrows:
            self.press(arrows[key])
            return True
        if key in (13, 271):
            self.press("=")
            return True
        if key == 8:
            self.press("DEL")
            return True
        if codepoint:
            k = self.KEYMAP.get(codepoint, codepoint)
            if len(k) == 1 and (k in "0123456789" or k in ".+-×÷%()"):
                self.press(k)
                return True
        return False

    def show_themes(self):
        body = BoxLayout(orientation="vertical", spacing=dp(8), padding=dp(10))
        popup = self._popup("Tema de color", body, (0.8, None),
                            height=dp(80 + len(THEMES) * 60))
        for name, theme in THEMES.items():
            label = name + ("  (actual)" if name == self.theme_name else "")
            btn = KeyButton(theme["PAPER"], text_color=theme["OP_COLOR"], text=label,
                            font_size="17sp", size_hint_y=None, height=dp(52),
                            radius=theme.get("RADIUS", 14),
                            border=theme.get("PANEL_BORDER") or (theme["OP_COLOR"], 1.5))
            btn.bind(on_release=lambda _, n=name: (popup.dismiss(), self._set_theme(n)))
            body.add_widget(btn)
        popup.open()

    def _set_theme(self, name):
        if name == self.theme_name:
            return
        self.database.set_setting("theme", name)
        self._apply_theme(name)
        self._rebuild()

    def _rebuild(self):
        Window.remove_widget(self.root)
        self.root = self._build_ui()
        Window.add_widget(self.root)

    def show_sizes(self):
        body = BoxLayout(orientation="vertical", spacing=dp(8), padding=dp(10))
        popup = self._popup("Tamaño de letra", body, (0.8, None),
                            height=dp(80 + len(SIZES) * 60))
        for name, factor in SIZES.items():
            label = name + ("  (actual)" if name == self.size_name else "")
            btn = self._btn("clr", text=label, size_hint_y=None, height=dp(52))
            btn.font_size = btn.font_size * factor / FONT_STATE["user"] * 1.15
            btn.bind(on_release=lambda _, n=name: (popup.dismiss(), self._set_size(n)))
            body.add_widget(btn)
        popup.open()

    def _set_size(self, name):
        if name == self.size_name:
            return
        self.size_name = name
        self.database.set_setting("size", name)
        self._apply_theme(self.theme_name)
        self._rebuild()

    def menu_about(self):
        body = BoxLayout(orientation="vertical", spacing=dp(8), padding=dp(10))
        if LOGO_FILE.exists():
            body.add_widget(Image(source=str(LOGO_FILE), size_hint_y=None,
                                  height=dp(110), fit_mode="contain"))
        lines = [f"[b]{APP_NAME}[/b]  v{APP_VERSION}", BRAND]
        if AUTHOR:
            lines.append(f"Por {AUTHOR}")
        lines += [l for l in INFO_LINES if l]
        lines += ["", "Cada cuenta se guarda sola.", "Flechas izq/der: cursor. Arriba/abajo: cuenta."]
        body.add_widget(self._fit(Label(text="\n".join(lines), markup=True, color=self.LIGHT,
                                        halign="center", valign="middle", font_size="15sp")))
        ok = self._btn("eq", text="Aceptar", font_size="16sp", size_hint_y=None, height=dp(48))
        body.add_widget(ok)
        extra = len([l for l in INFO_LINES if l]) + (1 if AUTHOR else 0)
        popup = self._popup("Acerca de", body, (0.88, None), height=dp(400 + extra * 22))
        ok.bind(on_release=lambda *_: popup.dismiss())
        popup.open()

    @staticmethod
    def _empty_sheet(name):
        return {"name": name, "lines": [], "next_id": 1}

    def _load_current_tape(self):
        tid = self.database.get_setting("tape")
        row = self.database.load_tape(int(tid)) if tid and tid.isdigit() else None
        if row is None:
            tapes = self.database.tapes()
            if tapes:
                tid = tapes[0][0]
                row = self.database.load_tape(tid)
        if row is None:
            self.sheet = self._empty_sheet(self._default_name())
            self.tape_id = self.database.create_tape(self.sheet["name"], json.dumps(self.sheet))
        else:
            self.tape_id = int(tid)
            try:
                self.sheet = json.loads(row[1])
            except ValueError:
                self.sheet = self._empty_sheet(row[0])
            self.sheet["name"] = row[0]
        self.sheet.setdefault("lines", [])
        self.sheet.setdefault("next_id", 1)
        self.database.set_setting("tape", str(self.tape_id))
        self.sheet["lines"] = [l for l in self.sheet["lines"] if l.get("kind") == "calc"]

    def _clean_sheet(self):
        lines = [{k: v for k, v in ln.items() if not k.startswith("_")}
                 for ln in self.sheet["lines"]]
        return {"name": self.sheet["name"], "lines": lines, "next_id": self.sheet["next_id"]}

    def _save_sheet(self):
        self.database.save_tape(self.tape_id, self.sheet["name"], json.dumps(self._clean_sheet()))

    def _new_line(self, kind, **fields):
        line = {"id": self.sheet["next_id"], "kind": kind}
        self.sheet["next_id"] += 1
        line.update(fields)
        return line

    def _after_change(self, scroll=True, incremental=False):
        self._save_sheet()
        self._render_tape(scroll, incremental)

    # deshacer / rehacer

    def _push_undo(self):
        self.undo_stack.append(json.dumps(self._clean_sheet()))
        del self.undo_stack[:-100]
        self.redo_stack.clear()

    def redo_last(self):
        if not self.redo_stack:
            self._flash("Nada que rehacer")
            return
        self.undo_stack.append(json.dumps(self._clean_sheet()))
        self._load_snapshot(self.redo_stack.pop())
        self._flash("Rehecho")

    # bloques: un subtotal abierto continúa; un total cierra el cálculo

    def _input_style(self):
        return dict(font_name=FONT_STATE["name"],
                    font_size=f"{16 * FONT_STATE['scale']:.1f}sp", multiline=False,
                    size_hint_y=None, height=dp(48), padding=[dp(10), dp(12)],
                    background_color=(0.97, 0.96, 0.99, 1),
                    foreground_color=(0.10, 0.10, 0.12, 1))

    def _ask_text(self, title, hint, initial, on_ok):
        body = BoxLayout(orientation="vertical", spacing=dp(10), padding=dp(10))
        field = TextInput(text=initial, hint_text=hint, **self._input_style())
        body.add_widget(field)
        row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        cancel = self._btn("hdr", text="Cancelar", font_size="15sp")
        ok = self._btn("eq", text="Aceptar", font_size="15sp")
        row.add_widget(cancel)
        row.add_widget(ok)
        body.add_widget(row)
        popup = self._popup(title, body, (0.9, None), height=dp(190))

        def accept(*_):
            text = field.text.strip()[:40]
            if text:
                popup.dismiss()
                on_ok(text)

        ok.bind(on_release=accept)
        field.bind(on_text_validate=accept)
        cancel.bind(on_release=lambda *_: popup.dismiss())
        popup.open()
        Clock.schedule_once(lambda _dt: setattr(field, "focus", True), 0.25)

    def show_tapes(self):
        body = BoxLayout(orientation="vertical", spacing=dp(8), padding=dp(8))
        top = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
        new_btn = self._btn("eq", text="Nueva", font_size="14sp")
        rename_btn = self._btn("hdr", text="Renombrar", font_size="14sp")
        copy_btn = self._btn("hdr", text="Duplicar", font_size="14sp")
        for b in (new_btn, rename_btn, copy_btn):
            top.add_widget(b)
        body.add_widget(top)
        scroll = ScrollView()
        listing = BoxLayout(orientation="vertical", spacing=dp(6), size_hint_y=None)
        listing.bind(minimum_height=listing.setter("height"))
        for tape_id, name, updated in self.database.tapes():
            row = BoxLayout(size_hint_y=None, height=dp(56), spacing=dp(6))
            current = tape_id == self.tape_id
            open_btn = self._btn("eq" if current else "clr", text=f"{name}\n{updated}",
                                 font_size="14sp", shorten=True, halign="left", valign="middle")
            open_btn.bind(size=lambda w, *_: setattr(w, "text_size", (w.width - dp(16), w.height)))
            delete = self._btn("danger", text="X", font_size="14sp", size_hint_x=None, width=dp(48))
            open_btn.bind(on_release=lambda _, t=tape_id: (popup.dismiss(), self._switch_tape(t)))
            delete.bind(on_release=lambda _, t=tape_id, n=name: self._confirm(
                "Borrar cuenta", f"Se borrará «{n}».\nNo se puede deshacer.", "Borrar",
                lambda: (popup.dismiss(), self._delete_tape(t))))
            row.add_widget(open_btn)
            row.add_widget(delete)
            listing.add_widget(row)
        scroll.add_widget(listing)
        body.add_widget(scroll)
        close = self._btn("hdr", text="Cerrar", font_size="15sp", size_hint_y=None, height=dp(48))
        body.add_widget(close)
        popup = self._popup("Cuentas guardadas", body, (0.94, 0.82))
        new_btn.bind(on_release=lambda *_: (popup.dismiss(), self._ask_text(
            "Nueva cuenta", "Nombre", self._default_name(), self._create_tape)))
        rename_btn.bind(on_release=lambda *_: (popup.dismiss(), self._ask_text(
            "Renombrar cuenta", "Nombre", self.sheet["name"], self._rename_tape)))
        copy_btn.bind(on_release=lambda *_: (popup.dismiss(), self._ask_text(
            "Duplicar cuenta", "Nombre de la copia", self.sheet["name"] + " (copia)",
            self._duplicate_tape)))
        close.bind(on_release=lambda *_: popup.dismiss())
        popup.open()

    def _open_sheet(self, tape_id, sheet):
        self.tape_id = tape_id
        self.sheet = sheet
        self.sheet.setdefault("lines", [])
        self.sheet.setdefault("next_id", 1)
        self.database.set_setting("tape", str(tape_id))
        self.undo_stack.clear()
        self.redo_stack.clear()
        self.sheet["lines"] = [l for l in self.sheet["lines"] if l.get("kind") == "calc"]
        self._reset_entry()
        self._rebuild()

    def _switch_tape(self, tape_id):
        row = self.database.load_tape(tape_id)
        if row is None:
            return
        try:
            sheet = json.loads(row[1])
        except ValueError:
            sheet = self._empty_sheet(row[0])
        sheet["name"] = row[0]
        self._open_sheet(tape_id, sheet)

    def _create_tape(self, name):
        sheet = self._empty_sheet(name)
        self._open_sheet(self.database.create_tape(name, json.dumps(sheet)), sheet)

    def _rename_tape(self, name):
        self.sheet["name"] = name
        self._save_sheet()
        self._rebuild()

    def _duplicate_tape(self, name):
        sheet = self._clean_sheet()
        sheet["name"] = name
        self._open_sheet(self.database.create_tape(name, json.dumps(sheet)), sheet)
        self._flash("Copia creada")

    def _delete_tape(self, tape_id):
        self.database.delete_tape(tape_id)
        if tape_id == self.tape_id:
            tapes = self.database.tapes()
            if tapes:
                self._switch_tape(tapes[0][0])
            else:
                self._create_tape(self._default_name())

    def _export(self, extension, content):
        if not self.sheet["lines"]:
            self._message("Exportar", "No hay nada que exportar.", height=170)
            return
        try:
            from android.permissions import request_permissions, Permission
            request_permissions([Permission.WRITE_EXTERNAL_STORAGE])
        except Exception:
            pass
        safe = re.sub(r"[^\w\-]+", "_", self.sheet["name"]).strip("_") or "cinta"
        name = f"{safe}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{extension}"
        folders = []
        try:
            from android.storage import primary_external_storage_path
            folders.append(Path(primary_external_storage_path()) / "Download")
        except Exception:
            pass
        folders.append(Path(self.user_data_dir))
        for folder in folders:
            try:
                folder.mkdir(parents=True, exist_ok=True)
                path = folder / name
                path.write_text(content, encoding="utf-8")
                self._message("Cuenta exportada", f"Guardado en:\n{path}", height=230)
                return
            except OSError:
                continue
        self._message("No se pudo exportar",
                      "Revisa los permisos de almacenamiento de la app.", height=200)

    def copy_tape(self):
        if not self.sheet["lines"]:
            self._flash("La cuenta está vacía", error=True)
            return
        Clipboard.copy(self.sheet_text())
        self._flash("Cuenta copiada")

    def _memory_value(self):
        try:
            return Decimal(self.database.get_setting("memory", "0"))
        except InvalidOperation:
            return Decimal(0)

    def _ruled(self, widget, top=0):
        """Línea de guía bajo la fila; top=1 subtotal, top=2 total (línea doble arriba)."""
        if not (self.show_rules or top):
            return
        with widget.canvas.after:
            Color(self.RULE[0], self.RULE[1], self.RULE[2], 0.45)
            bottom = Line(points=[0, 0, 0, 0], width=1) if self.show_rules else None
            if top:
                Color(self.INK[0], self.INK[1], self.INK[2], 0.7)
                upper = Line(points=[0, 0, 0, 0], width=1.1)
                upper2 = Line(points=[0, 0, 0, 0], width=1.1) if top == 2 else None

        def update(w, *_):
            right, top_y = w.x + w.width, w.y + w.height      # (w.right/w.top llegan desactualizados)
            if bottom is not None:
                bottom.points = [w.x, w.y, right, w.y]
            if top:
                upper.points = [w.x, top_y, right, top_y]
                if upper2 is not None:
                    upper2.points = [w.x, top_y - dp(3), right, top_y - dp(3)]

        widget.bind(pos=update, size=update)

    def _flash(self, text, error=False, seconds=2.0):
        self.status.text = text
        self.status.color = self.ERR if error else self.DIM
        self._flash_on = True
        event = getattr(self, "_flash_event", None)
        if event is not None:
            event.cancel()
        self._flash_event = Clock.schedule_once(self._end_flash, seconds)

    def _end_flash(self, _dt):
        self._flash_on = False
        self._update_status()

    def _scroll_end(self, _dt):
        """La línea nueva queda abajo y las anteriores suben (con un pequeño deslizamiento)."""
        view = self.tape_scroll
        room = self.tape.height - view.height
        previous = getattr(self, "_prev_tape_h", None)
        self._prev_tape_h = self.tape.height
        grew = None if previous is None else self.tape.height - previous
        if room > 0 and grew and 0 < grew < view.height:
            view.scroll_y = min(1.0, grew / room)
            Animation(scroll_y=0, d=0.14, t="out_quad").start(view)
        else:
            view.scroll_y = 0

    def on_pause(self):
        return True

    def on_stop(self):
        self.database.close()


if __name__ == "__main__":
    SB7Division().run()


if __name__ == "__main__":
    SB7Division().run()


if __name__ == "__main__":
    SB7Division().run()

# console.py

import sys
import os

def _utf8_console() -> bool:
    """Verifica si la consola soporta UTF-8 para usar emojis."""
    enc = getattr(sys.stdout, "encoding", None) or ""
    return "UTF-8" in enc.upper()

# Diccionario centralizado de iconos
ICONS = {
    "ok": "✅" if _utf8_console() else "[OK]",
    "warn": "⚠️" if _utf8_console() else "[WARN]",
    "err": "❌" if _utf8_console() else "[ERR]",
    "info": "📊" if _utf8_console() else "[INFO]",
    "time": "⏱️" if _utf8_console() else "[TIME]",
    "rocket": "🚀" if _utf8_console() else ">>",
    "play": "▶️" if _utf8_console() else ">>",
    "test": "🧪" if _utf8_console() else "[TEST]",
    "plane": "✈️" if _utf8_console() else "[PREFLIGHT]",
    "search": "🔍" if _utf8_console() else "[LINT]",
    "paint": "🎨" if _utf8_console() else "[FORMAT]",
}

# --- NUEVO: Gestión de Colores con Detección Automática ---

# Detecta si la terminal soporta secuencias de escape de color ANSI
SUPPORTS_COLOR = (
    hasattr(sys.stdout, "isatty") and sys.stdout.isatty()
    and os.getenv("TERM") != "dumb"
)

# Diccionario de colores. Si no hay soporte, las cadenas estarán vacías.
COLORS = {
    "ok": "\033[92m" if SUPPORTS_COLOR else "",    # Verde brillante
    "warn": "\033[93m" if SUPPORTS_COLOR else "", # Amarillo brillante
    "err": "\033[91m" if SUPPORTS_COLOR else "",   # Rojo brillante
    "info": "\033[94m" if SUPPORTS_COLOR else "",  # Azul brillante
    "reset": "\033[0m" if SUPPORTS_COLOR else "",
}

# --- Funciones de Impresión Actualizadas con Colores ---

def print_ok(msg):
    """Imprime un mensaje de éxito en color verde."""
    print(f"{COLORS['ok']}{ICONS['ok']} {msg}{COLORS['reset']}")

def print_warn(msg):
    """Imprime un mensaje de advertencia en color amarillo."""
    print(f"{COLORS['warn']}{ICONS['warn']} {msg}{COLORS['reset']}")

def print_err(msg):
    """Imprime un mensaje de error en color rojo."""
    print(f"{COLORS['err']}{ICONS['err']} {msg}{COLORS['reset']}")

def print_info(msg):
    """Imprime un mensaje informativo en color azul."""
    print(f"{COLORS['info']}{ICONS['info']} {msg}{COLORS['reset']}")
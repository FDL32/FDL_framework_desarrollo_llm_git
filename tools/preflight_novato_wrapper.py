#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wrapper de preflight con mensajes pedagógicos (v5.2-alpha).
Uso:
  python tools/preflight_novato_wrapper.py --nivel novato
  python tools/preflight_novato_wrapper.py
"""

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"

def run_preflight():
    preflight_script = ROOT / "preflight.py"  # Cambiar TOOLS por ROOT
    if not preflight_script.exists():
        print(f"❌ No se encontró preflight.py en {preflight_script}")
        sys.exit(2)
    cmd = [sys.executable, str(preflight_script)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    return proc.returncode, proc.stdout, proc.stderr

def print_pedagogico(std_out: str):
    # Heurística mínima: si detecta G2, G7, G8… añade bloque didáctico
    tips = []
    if "[G2]" in std_out:
        tips.append("❌ Tu carpeta de código necesita `__init__.py`.\n🎓 ¿Por qué? Python usa ese archivo como 'etiqueta' del paquete.\n📖 Aprende más: LEARNING_CAPSULES.md → C2.")
    if "[G7]" in std_out:
        tips.append("❌ Falta proteger el punto de entrada con `if __name__ == \"__main__\":`.\n🎓 Evita ejecuciones accidentales al importar módulos.")
    if "[G8]" in std_out:
        tips.append("❌ Detectadas rutas absolutas.\n🎓 Usa `pathlib.Path` y rutas relativas a la raíz del proyecto.")
    if tips:
        print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        print("🎓 MODO NOVATO — Explicación en capas")
        print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        print("\n\n".join(tips))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--nivel", choices=["novato", "normal"], default="normal")
    args = ap.parse_args()

    code, out, err = run_preflight()
    print(out, end="")

    if args.nivel == "novato":
        print_pedagogico(out)

    if err:
        print(err, file=sys.stderr)

    sys.exit(code)

if __name__ == "__main__":
    main()
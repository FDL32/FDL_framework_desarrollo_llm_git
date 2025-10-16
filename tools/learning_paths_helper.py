#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Helper para proponer cápsulas de aprendizaje según nivel y progreso.
Uso:
  python tools/learning_paths_helper.py --nivel novato --primer-proyecto true --patches 2 --hitos 0
  python tools/learning_paths_helper.py --show-plan
"""
import argparse, sys, json
from pathlib import Path

try:
    import yaml  # type: ignore
except Exception:
    yaml = None

ROOT = Path(__file__).resolve().parents[1]
LP_FILE = ROOT / "LEARNING_PATHS.yml"
OUTPUT = ROOT / "output"
OUTPUT.mkdir(exist_ok=True)

def load_paths():
    if not LP_FILE.exists():
        return {}
    if yaml:
        return yaml.safe_load(LP_FILE.read_text(encoding="utf-8")) or {}
    # Fallback ultra simple si no hay PyYAML: intenta parsear como JSON si el usuario lo convierte.
    try:
        return json.loads(LP_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}

def pick_route(nivel: str, primer: bool, patches: int, hitos: int):
    data = load_paths()
    rutas = data.get("rutas", {}) if isinstance(data, dict) else {}
    # Reglas sencillas que emulan los disparadores
    if nivel == "novato" and primer:
        return "novato_absoluto", rutas.get("novato_absoluto", {}).get("orden", [])
    if nivel == "novato" and patches >= 3:
        return "novato_con_experiencia", rutas.get("novato_con_experiencia", {}).get("orden", [])
    return "intermedio", rutas.get("intermedio", {}).get("orden", [])

def main():
    ap = argparse.ArgumentParser(description="Helper de Learning Paths (v5.2)")
    ap.add_argument("--nivel", choices=["novato","intermedio","avanzado"], default="novato")
    ap.add_argument("--primer-proyecto", choices=["true","false"], default="true")
    ap.add_argument("--patches", type=int, default=0)
    ap.add_argument("--hitos", type=int, default=0)
    ap.add_argument("--show-plan", action="store_true")
    args = ap.parse_args()

    if args.show_plan:
        data = load_paths()
        print(json.dumps(data, indent=2, ensure_ascii=False))
        sys.exit(0)

    route, orden = pick_route(args.nivel, args.primer_proyecto == "true", args.patches, args.hitos)
    print(f"📚 Ruta sugerida: {route}")
    if orden:
        print("➡️  Próximas cápsulas: " + ", ".join(orden))
    else:
        print("ℹ️ No se encontraron cápsulas definidas en LEARNING_PATHS.yml")

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
project_tree_hash.py — v5.2
Calcula un hash (8 chars) del árbol de archivos, ignorando carpetas comunes.
Uso:
  python tools/project_tree_hash.py --base src
"""
from pathlib import Path
import argparse, hashlib

IGNORE_DIRS = {".git", "__pycache__", ".mypy_cache", ".pytest_cache", ".ruff_cache"}

def tree_hash(base: Path) -> str:
    h = hashlib.sha256()
    if not base.exists():
        return "00000000"
    for p in sorted(base.rglob("*")):
        if any(part in IGNORE_DIRS for part in p.parts):
            continue
        if p.is_file():
            h.update(str(p.relative_to(base)).encode())
            try:
                h.update(p.read_bytes())
            except Exception:
                # Si no se puede leer, al menos hasheamos la ruta
                h.update(b"<unreadable>")
    return h.hexdigest()[:8]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="src", help="Directorio base a hashear (por defecto: src)")
    args = ap.parse_args()
    base = Path(__file__).resolve().parents[1] / args.base
    print(tree_hash(base))

if __name__ == "__main__":
    main()
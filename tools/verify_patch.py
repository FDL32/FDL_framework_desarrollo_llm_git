
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
verify_patch_unificado.py — v5.2
Unifica:
  - PRE:  validar aplicabilidad antes de aplicar (spec JSON: file, expected_hash, lines [X,Y], expected_content)
  - POST: validar resultado después de aplicar (hash final y/o rango exacto)

Uso:
  # PRE (antes de aplicar)
  python tools/verify_patch_unificado.py pre --spec patch_spec.json

  # POST (después de aplicar)
  python tools/verify_patch_unificado.py post --expect-hash src/main.py a1b2c3d4
  python tools/verify_patch_unificado.py post --range-matches src/main.py --lines 7-10 --expect "texto\nexacto"
  python tools/verify_patch_unificado.py post --print-hash src/main.py
"""
from __future__ import annotations
from pathlib import Path
import argparse, json, hashlib, sys

# --------------------------
# Utilidades
# --------------------------
def sha256_8(p: Path) -> str:
    h = hashlib.sha256()
    h.update(p.read_bytes())
    return h.hexdigest()[:8]

def read_range(p: Path, x: int, y: int) -> str:
    lines = p.read_text(encoding="utf-8").splitlines()
    if x < 1 or y > len(lines) or x > y:
        raise ValueError("rango inválido")
    return "\n".join(lines[x-1:y])

def load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"❌ Error leyendo JSON '{path}': {e}")
        sys.exit(2)

# --------------------------
# PRE — validación de especificación
# --------------------------
def cmd_pre(spec_path: Path) -> int:
    spec = load_json(spec_path)
    # Campos mínimos
    file = spec.get("file")
    if not file:
        print("❌ spec: falta 'file'")
        return 2
    p = Path(file)
    if not p.exists():
        print(f"❌ No existe el archivo objetivo: {file}")
        return 2

    # Hash esperado opcional
    exp_hash = spec.get("expected_hash")
    if exp_hash:
        got = sha256_8(p)
        if got != exp_hash:
            print(f"❌ Hash no coincide (previo). esperado={exp_hash} obtenido={got}")
            return 1
        print(f"✅ Hash previo OK: {got}")

    # Rango de líneas opcional
    lines = spec.get("lines")
    if lines and isinstance(lines, list) and len(lines) == 2:
        try:
            x, y = int(lines[0]), int(lines[1])
            fragment = read_range(p, x, y)
        except Exception as e:
            print(f"❌ Rango inválido en spec.lines: {e}")
            return 2

        exp_content = spec.get("expected_content")
        if exp_content is not None:
            # Nota: expected_content debe venir con \n escapados si procede.
            if fragment == exp_content:
                print("✅ Fragmento previo X–Y coincide exactamente")
            else:
                print("❌ Fragmento previo X–Y NO coincide con expected_content")
                return 1
        else:
            # Solo lectura informativa
            print("ℹ️ Fragmento previo X–Y (solo lectura):")
            print(fragment)

    print("✅ PRE-verificación exitosa. Patch aplicable con alta probabilidad.")
    return 0

# --------------------------
# POST — validación de resultado
# --------------------------
def cmd_post(args) -> int:
    # Modo print-hash
    if args.print_hash:
        p = Path(args.print_hash)
        if not p.exists():
            print(f"❌ No existe: {p}")
            return 2
        print(sha256_8(p))
        return 0

    # Modo expect-hash
    if args.expect_hash:
        file, hx = args.expect_hash
        p = Path(file)
        if not p.exists():
            print(f"❌ No existe: {p}")
            return 2
        got = sha256_8(p)
        if got == hx:
            print(f"✅ Hash final OK ({got})")
            return 0
        else:
            print(f"❌ Hash final distinto. esperado={hx} obtenido={got}")
            return 1

    # Modo range-matches
    if args.range_matches:
        file = args.range_matches
        p = Path(file)
        if not p.exists():
            print(f"❌ No existe: {p}")
            return 2
        if not args.lines or "-" not in args.lines:
            print("❌ Debes indicar --lines X-Y")
            return 2
        x, y = map(int, args.lines.split("-", 1))
        try:
            text = read_range(p, x, y)
        except Exception as e:
            print(f"❌ Rango inválido: {e}")
            return 2
        if args.expect is None:
            print(text)
            return 0
        if text == args.expect:
            print("✅ Rango X–Y coincide exactamente con el esperado")
            return 0
        else:
            print("❌ Rango X–Y NO coincide con el esperado")
            return 1

    print("❌ No se indicó ninguna acción POST válida")
    return 2

# --------------------------
# CLI
# --------------------------
def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="verify_patch_unificado", description="Verificador PRE/POST de patches (v5.2)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    # pre
    pre_p = sub.add_parser("pre", help="Validación previa a aplicar el patch")
    pre_p.add_argument("--spec", required=True, help="Ruta al JSON con la especificación previa")
    pre_p.set_defaults(func=lambda a: cmd_pre(Path(a.spec)))

    # post
    post_p = sub.add_parser("post", help="Validación posterior a aplicar el patch")
    g = post_p.add_mutually_exclusive_group(required=True)
    g.add_argument("--expect-hash", nargs=2, metavar=("FILE", "HASH8"))
    g.add_argument("--range-matches", metavar="FILE")
    g.add_argument("--print-hash", metavar="FILE")
    post_p.add_argument("--lines", help="X-Y para range-matches")
    post_p.add_argument("--expect", help="Texto exacto esperado para el rango")
    post_p.set_defaults(func=lambda a: cmd_post(a))

    return ap

def main():
    ap = build_parser()
    args = ap.parse_args()
    rc = args.func(args)
    sys.exit(rc)

if __name__ == "__main__":
    main()
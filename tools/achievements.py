#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gestor simple de logros (v5.2).
Uso:
  python tools/achievements.py unlock --id first_preflight_pass --nombre "🎯 Primer Despegue" --desc "Tu primer preflight pasó sin errores"
  python tools/achievements.py progress --id three_milestones --nombre "🚀 Desarrollador Consistente" --progreso "2/3"
  python tools/achievements.py show
"""
import argparse, json
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
OUT.mkdir(exist_ok=True)
ACH = OUT / ".achievements.json"

def load():
    if ACH.exists():
        try:
            return json.loads(ACH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"logros_desbloqueados": [], "proximos_logros": []}

def _metrics(data: dict) -> dict:
    m = data.get("_metrics")
    if not isinstance(m, dict):
        m = {}
        data["_metrics"] = m
    return m

def _unlock_if_absent(data: dict, ach_id: str, nombre: str, desc: str):
    unlocked = data.get("logros_desbloqueados", [])
    if any(a.get("id") == ach_id for a in unlocked):
        return False
    from datetime import datetime
    unlocked.append({
        "id": ach_id,
        "nombre": nombre,
        "descripcion": desc,
        "fecha": datetime.utcnow().strftime("%Y-%m-%d")
    })
    data["logros_desbloqueados"] = unlocked
    return True

def cmd_event(args):
    data = load()
    m = _metrics(data)

    if args.name == "preflight-pass":
        count = int(m.get("preflight_pass_count", 0)) + 1
        m["preflight_pass_count"] = count

        # Umbral: 10 preflights exitosos → “veteran_developer”
        if count >= 10:
            changed = _unlock_if_absent(
                data,
                "veteran_developer",
                "🏅 Desarrollador Veterano",
                "Has completado 10 preflights exitosos"
            )
            if changed:
                print("🏅 Logro desbloqueado: Desarrollador Veterano (10 PASS)")

        save(data)
        print(f"📈 preflight_pass_count = {count}")
        return

    print(f"ℹ️ Evento no reconocido: {args.name}")

def cmd_unlock(args):
    data = load()
    data["logros_desbloqueados"].append({
        "id": args.id,
        "nombre": args.nombre,
        "descripcion": args.desc,
        "fecha": datetime.utcnow().strftime("%Y-%m-%d")
    })
    save(data)
    print(f"✅ Logro desbloqueado: {args.nombre}")

def cmd_progress(args):
    data = load()
    # Reemplaza si existe; si no, añade
    found = False
    for item in data["proximos_logros"]:
        if item.get("id") == args.id:
            item["nombre"] = args.nombre
            item["progreso"] = args.progreso
            found = True
            break
    if not found:
        data["proximos_logros"].append({
            "id": args.id,
            "nombre": args.nombre,
            "progreso": args.progreso
        })
    save(data)
    print(f"📝 Progreso actualizado: {args.nombre} → {args.progreso}")

def cmd_show(_):
    print(ACH.read_text(encoding="utf-8"))

def main():
    ap = argparse.ArgumentParser(description="Gestor de logros (v5.2)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    s1 = sub.add_parser("unlock")
    s1.add_argument("--id", required=True)
    s1.add_argument("--nombre", required=True)
    s1.add_argument("--desc", required=True)
    s1.set_defaults(func=cmd_unlock)

    s2 = sub.add_parser("progress")
    s2.add_argument("--id", required=True)
    s2.add_argument("--nombre", required=True)
    s2.add_argument("--progreso", required=True)
    s2.set_defaults(func=cmd_progress)

    s3 = sub.add_parser("show")
    s3.set_defaults(func=cmd_show)

    s4 = sub.add_parser("event", help="Disparar eventos para logros")
    s4.add_argument("name", choices=["preflight-pass"])
    s4.set_defaults(func=cmd_event)

    args = ap.parse_args()
    args.func(args)

if __name__ == "__main__":
    main()

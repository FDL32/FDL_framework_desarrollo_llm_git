#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
session_state_update.py — v5.2
Actualiza output/.session_state.json con:
- session_id (persistente si existe)
- last_sync (UTC ISO)
- project_hash (hash árbol src/)
- patches_applied (desde output/.patch_counter.json si existe)
- last_preflight (PASS/FAIL/WARN/UNKNOWN) desde output/.last_preflight.json
- current_milestone (best effort: plan.yml o PLAN.md)
"""
from pathlib import Path
import json, time, uuid, re, sys, subprocess

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output"
OUTPUT.mkdir(exist_ok=True)

def call_tree_hash() -> str:
    try:
        out = subprocess.check_output([sys.executable, str(ROOT / "tools" / "project_tree_hash.py"), "--base", "src"], text=True)
        return out.strip()[:8] or "00000000"
    except Exception:
        return "00000000"

def load_json(p: Path):
    if p.exists():
        try: return json.loads(p.read_text(encoding="utf-8"))
        except Exception: return None
    return None

def guess_milestone() -> str:
    plan_yml = ROOT / "plan.yml"
    plan_md = ROOT / "PLAN.md"
    if plan_yml.exists():
        try:
            # Heurística ligera para no depender de yaml
            text = plan_yml.read_text(encoding="utf-8", errors="ignore")
            m = re.search(r"id:\s*([A-Za-z0-9_-]+).+?\bestado:\s*(doing|pending)\b", text, re.S)
            if m: return m.group(1)
        except Exception:
            pass
    if plan_md.exists():
        try:
            text = plan_md.read_text(encoding="utf-8", errors="ignore")
            m = re.search(r"\[M(\d+)\].*?(Doing|Pending)", text, re.I)
            if m: return f"M{m.group(1)}"
        except Exception:
            pass
    return ""

def main():
    state_path = OUTPUT / ".session_state.json"
    last = load_json(state_path) or {}
    session_id = last.get("session_id") or str(uuid.uuid4())

    patch_counter = load_json(OUTPUT / ".patch_counter.json") or {}
    patches_applied = int(patch_counter.get("patches_since_last_ok", 0))

    last_pf = load_json(OUTPUT / ".last_preflight.json") or {}
    last_preflight = last_pf.get("result", "UNKNOWN")

    state = {
        "session_id": session_id,
        "last_sync": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "project_hash": call_tree_hash(),
        "patches_applied": patches_applied,
        "last_preflight": last_preflight if last_preflight in {"PASS","FAIL","WARN"} else "UNKNOWN",
        "current_milestone": guess_milestone(),
    }
    state_path.write_text(json.dumps(state, indent=2), encoding="utf-8")
    print(json.dumps(state, indent=2))

if __name__ == "__main__":
    main()

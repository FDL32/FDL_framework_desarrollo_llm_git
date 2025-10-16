#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Helper para G14 — modo híbrido con override_activo (v5.2).
Proporciona: should_pass_g14_override(plan_path='plan.yml') -> bool
CLI: python tools/g14_override_check.py
"""
from pathlib import Path
import sys
try:
    import yaml  # type: ignore
except Exception:
    yaml = None

def should_pass_g14_override(plan_path: str = "plan.yml") -> bool:
    p = Path(plan_path)
    if not p.exists() or yaml is None:
        return False
    try:
        data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
        hitos = data.get("hitos", [])
        return any(h.get("override_activo") for h in hitos if isinstance(h, dict))
    except Exception:
        return False

def main():
    ok = should_pass_g14_override()
    if ok:
        print("G14_OVERRIDE=PASS")
        sys.exit(0)
    print("G14_OVERRIDE=NO")
    sys.exit(1)

if __name__ == "__main__":
    main()

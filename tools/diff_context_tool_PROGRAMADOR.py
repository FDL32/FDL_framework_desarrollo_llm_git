#diff_context_tool.py
#!/usr/bin/env python3
"""
diff_context_tool.py - Genera contexto mínimo para resincronización del LLM

Uso: python tools/diff_context_tool.py <archivo> [--lines X-Y] [--json]
"""

import sys
import hashlib
from pathlib import Path
import json
from datetime import datetime
import argparse

def generate_context(file_path: Path, line_range: tuple[int, int] | None = None, json_mode: bool = False):
    """Genera un contexto enriquecido para que el LLM se resincronice."""
    
    if not file_path.exists():
        print(f"❌ ERROR: El archivo {file_path} no existe.", file=sys.stderr)
        sys.exit(1)
    
    try:
        content = file_path.read_text(encoding='utf-8', errors='ignore')
    except Exception as e:
        print(f"❌ ERROR: No se pudo leer el archivo {file_path}: {e}", file=sys.stderr)
        sys.exit(1)

    lines = content.splitlines()
    
    current_hash = hashlib.sha256(content.encode('utf-8')).hexdigest()
    
    if line_range:
        start, end = line_range
        start_ctx = max(1, start - 3)
        end_ctx = min(len(lines), end + 3)
    else:
        start_ctx, end_ctx = 1, len(lines)
    
    context_data = {
        "file": str(file_path.relative_to(Path.cwd())),
        "timestamp_utc": datetime.utcnow().isoformat() + "Z",
        "hash_sha256": current_hash[:16],
        "total_lines": len(lines),
        "line_range_shown": f"{start_ctx}-{end_ctx}",
        "content": {str(i): lines[i-1] for i in range(start_ctx, end_ctx + 1)}
    }
    
    if json_mode:
        print(json.dumps(context_data, indent=2, ensure_ascii=False))
    else:
        # Salida visual para el usuario y el LLM
        print("=" * 70)
        print(f"📄 CONTEXTO DE RESINCRONIZACIÓN: {file_path.name}")
        print("=" * 70)
        print(f"Hash actual (16 chars): {current_hash[:16]}")
        print(f"Líneas totales: {len(lines)}")
        print(f"Rango mostrado: {start_ctx}-{end_ctx}")
        print("-" * 70)
        
        for i in range(start_ctx - 1, end_ctx):
            line_num = i + 1
            line_content = lines[i]
            marker = ">>>" if line_range and line_range[0] <= line_num <= line_range[1] else "   "
            print(f"{marker} {line_num:4d} | {line_content}")
        
        print("=" * 70)
        print("\n💬 INSTRUCCIONES PARA EL LLM:")
        print("1. He actualizado mi versión del archivo. Este es el estado actual.")
        print("2. Por favor, regenera el parche anterior usando estos números de línea.")
        print("=" * 70)
    
    # Guardar archivo de auditoría en ambos modos
    output_dir = ROOT / "output"
    output_dir.mkdir(exist_ok=True)
    json_audit_file = output_dir / f".{file_path.name}.context-audit.json"
    try:
        json_audit_file.write_text(json.dumps(context_data, indent=2, ensure_ascii=False), encoding="utf-8")
        if not json_mode:
            print(f"\n✅ Contexto guardado para auditoría en: {json_audit_file}")
    except Exception:
        if not json_mode:
            print(f"\n⚠️ No se pudo guardar el archivo de auditoría en: {json_audit_file}", file=sys.stderr)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Genera contexto de resincronización para el LLM.")
    parser.add_argument("file", help="Ruta al archivo para analizar.")
    parser.add_argument("--lines", help="Rango de líneas de interés. Formato: '10-20'.")
    parser.add_argument("--json", action="store_true", help="Activa la salida en formato JSON.")
    args = parser.parse_args()

    line_range_arg = None
    if args.lines:
        try:
            start, end = map(int, args.lines.split("-"))
            line_range_arg = (start, end)
        except (ValueError, IndexError):
            print("❌ ERROR: Formato de --lines inválido. Usa: --lines 10-20", file=sys.stderr)
            sys.exit(1)
    
    generate_context(Path(args.file), line_range_arg, args.json)
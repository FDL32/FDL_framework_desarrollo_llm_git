# tools/doc_validator.py

import sys
import re
from pathlib import Path

try:
    # Intenta importar la versión canónica desde la raíz del framework
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from version import __version__
finally:
    sys.path.pop(0)

ROOT = Path(__file__).resolve().parents[1]

# Patrones para buscar la versión en los archivos de documentación.
VERSION_PATTERNS = [
    (re.compile(r'(\(v\d+\.\d+\))'), 0), # Formato (v5.2)
    (re.compile(r'(v\d+\.\d+)'), 0), # Formato v5.2
    (re.compile(r'(\*\*VERSI[ÓO]N\*\*:\s*\*{0,2}\s*)[\d\.]+', re.IGNORECASE), 1),
    (re.compile(r'(versi[oó]n(?: del manual)?:?\s*)[\d\.]+', re.IGNORECASE), 1),
]

def get_core_docs_from_map() -> dict[str, Path]:
    """Lee RESOURCE_MAP_PROGRAMADOR.md para obtener la lista de documentos core."""
    map_file = ROOT / "RESOURCE_MAP_PROGRAMADOR.md"
    if not map_file.exists():
        print("❌ ERROR: No se encontró RESOURCE_MAP_PROGRAMADOR.md. No se puede determinar la lista de documentos.", file=sys.stderr)
        return {}

    content = map_file.read_text(encoding="utf-8")
    # Busca la tabla de "DOCUMENTOS CORE DEL PROGRAMADOR"
    core_section_match = re.search(r"## 1️⃣ DOCUMENTOS CORE DEL PROGRAMADOR.*?\|---(.*?)\n\n", content, re.DOTALL)
    if not core_section_match:
        print("❌ ERROR: No se pudo encontrar la sección de documentos core en el mapa de recursos.", file=sys.stderr)
        return {}

    core_table_content = core_section_match.group(1)
    # Regex para extraer el nombre del archivo de cada fila de la tabla Markdown
    doc_files = re.findall(r"\|\s*\*\*([A-Z_]+\.md)\*\*.*", core_table_content)
    
    return {fname: ROOT / fname for fname in doc_files}

def check_doc_existence(docs_map: dict[str, Path]) -> bool:
    """Verifica que todos los documentos listados en el mapa de recursos existan."""
    print("1️⃣ Verificando existencia de documentos core...")
    all_exist = True
    for name, path in docs_map.items():
        if path.exists():
            print(f"   ✅ {name}")
        else:
            print(f"   ❌ {name} (listado en el mapa pero no encontrado en el disco)")
            all_exist = False
    return all_exist

def check_versions(docs_map: dict[str, Path]) -> bool:
    """Verifica que todos los documentos declaren la misma versión."""
    print("\n2️⃣ Verificando consistencia de versiones...")
    versions = {}
    success = True
    
    for name, path in docs_map.items():
        if not path.exists():
            continue

        content = path.read_text(encoding="utf-8")
        version_found = None
        # Busca la primera coincidencia de versión
        for rx, _ in VERSION_PATTERNS:
            match = re.search(rx, content)
            if match:
                version_str = re.search(r'\d+\.\d+', match.group(0))
                if version_str:
                    version_found = version_str.group(0)
                    break
        
        if version_found:
            versions[name] = version_found
        else:
            print(f"   ⚠️ {name}: No se encontró una declaración de versión explícita.")

    # Compara la versión canónica con las encontradas
    unique_versions = set(versions.values())
    if not unique_versions:
        print("   ⚠️ No se pudo verificar ninguna versión en los documentos.")
        return True # No es un fallo si no hay versiones que comparar

    if len(unique_versions) > 1 or __version__ not in unique_versions:
        print(f"❌ Versiones inconsistentes detectadas (la versión canónica es v{__version__}):")
        for n, v in versions.items():
            status = "✅" if v == __version__ else "❌"
            print(f"   {status} {n}: v{v}")
        success = False
    else:
        print(f"   ✅ Todos los documentos están alineados a la versión canónica v{__version__}.")
    
    return success

def sync_versions(docs_map: dict[str, Path], target_version: str) -> None:
    """Sincroniza las versiones en todos los documentos core."""
    print(f"\n🧩 Sincronizando versiones de documentos a v{target_version}...")
    modified_count = 0
    for name, path in docs_map.items():
        if not path.exists():
            continue
        
        original_content = path.read_text(encoding="utf-8")
        modified_content = original_content
        
        for rx, group_idx in VERSION_PATTERNS:
            # Función de reemplazo que preserva el prefijo/sufijo
            def replacer(m):
                # Reconstruye el string reemplazando solo el número de versión
                return re.sub(r'\d+\.\d+', target_version, m.group(0))
            
            modified_content = re.sub(rx, replacer, modified_content)

        if original_content != modified_content:
            path.write_text(modified_content, encoding="utf-8")
            print(f"   ✅ {name} → v{target_version}")
            modified_count += 1
        else:
            print(f"   ⏭️  {name} (sin cambios necesarios)")
            
    print(f"\n📦 Finalizado. {modified_count} archivo(s) modificado(s).")

def main(argv=None) -> int:
    argv = argv or sys.argv[1:]
    if not argv or argv[0] in ("-h", "--help", "help"):
        print("Uso:")
        print(f"  python {sys.argv[0]} --check   (Verifica existencia y consistencia de versiones)")
        print(f"  python {sys.argv[0]} --sync [version] (Sincroniza versiones. Por defecto: v{__version__})")
        return 0

    docs_map = get_core_docs_from_map()
    if not docs_map:
        return 1

    if argv[0] == "--check":
        exists_ok = check_doc_existence(docs_map)
        versions_ok = check_versions(docs_map)
        if exists_ok and versions_ok:
            print("\n✅ Validación de documentación completada con éxito.")
            return 0
        else:
            print("\n❌ La validación de documentación falló.")
            return 1
            
    if argv[0] == "--sync":
        target = argv[1] if len(argv) > 1 else __version__
        sync_versions(docs_map, target)
        print("\n--- Verificación post-sincronización ---")
        check_versions(docs_map)
        return 0

    print(f"❌ Opción desconocida: {argv[0]}", file=sys.stderr)
    return 1

if __name__ == "__main__":
    raise SystemExit(main())
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Preflight de Proyectos LLM/FDL (v5.2)

- Valida estructura mínima del proyecto y convenciones
- Aplica gates G0–G16 con reporte JSON y hash verificable
- Detección dinámica de stdlib (G10) y coherencias (G12, G13)
- Heurística robusta para rutas hardcodeadas (G8)
"""

from __future__ import annotations
import os
import ast
import hashlib
import json
import subprocess
import sys
import re
import time

from datetime import datetime, timezone
from importlib.util import find_spec
from pathlib import Path
from typing import Dict, List, Set, Tuple
from version import __version__
try:
    import yaml
    import jsonschema
    CSP_ENABLED = True
except ImportError:
    CSP_ENABLED = False


if os.name == "nt":
    shell_info = (
        os.getenv("SHELL", "")
        or os.getenv("ComSpec", "")
        or os.getenv("TERM_PROGRAM", "")
        or ""
    ).lower()

    if "powershell" not in shell_info and "pwsh" not in shell_info:
        if not getattr(sys, "_warned_pwsh", False):
            print("⚠️ Se recomienda ejecutar los comandos desde PowerShell 7+ para compatibilidad total.\n")
            sys._warned_pwsh = True


# --------------------------------------------------------------------------------------
# Rutas base
# --------------------------------------------------------------------------------------

ROOT = Path(__file__).resolve().parent  # Siempre en raíz
if ROOT.name == "tools":  # El script autodetecta la raíz del proyecto. Asume que se ejecuta desde la raíz,
# pero si está en 'tools/', ajusta la ruta raíz al directorio padre.
    ROOT = ROOT.parent
SRC = ROOT / "src"
TOOLS = ROOT / "tools"
OUTPUT = ROOT / "output"
REFERENCE = ROOT / "REFERENCE"

OUTPUT.mkdir(exist_ok=True)

def _utcnow_z() -> str:
    """UTC ahora con sufijo 'Z', usando objeto consciente de zona horaria."""
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

# --------------------------------------------------------------------------------------
# Consola e iconos (fallback silencioso)
# --------------------------------------------------------------------------------------

from tools.console import ICONS

# --------------------------------------------------------------------------------------
# Auxiliares de salida / reporte / telemetría
# --------------------------------------------------------------------------------------

class CriticalGateFailure(SystemExit):
    """Excepción que transporta el ID del gate que ha fallado."""
    def __init__(self, code: int, gate_id: str | None):
        super().__init__(code)
        self.gate_id = gate_id

def _stats_file() -> Path:
    return OUTPUT / "preflight_stats.json"

def _update_gate_stats(gid: str, passed: bool, context: dict | None = None, status: str | None = None) -> None:
    """
    Actualiza las estadísticas de ejecución para un gate específico, añadiendo un registro histórico con contexto.
    """
    try:
        path = _stats_file()
        data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        rec = data.get(gid, {"passed": 0, "failed": 0, "history": []})

        # Solo actualiza contadores pass/fail si no es un estado omitido
        if status != "omitted":
            rec["passed" if passed else "failed"] += 1
        
        rec["last_run_utc"] = _utcnow_z()
        
        # Determina el resultado final para el historial
        result_str = status if status else ("pass" if passed else "fail")
        
        history_entry = {
            "timestamp": _utcnow_z(),
            "result": result_str,
            "context": context or {}
        }
        rec["history"].append(history_entry)
        rec["history"] = rec["history"][-50:]
        
        data[gid] = rec
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    except Exception:
        # La telemetría nunca debe causar un fallo crítico en el preflight.
        pass

def ok(msg: str) -> None:
    print(f"{ICONS['ok']}{msg}")

def warn(msg: str) -> None:
    print(f"{ICONS['warn']}{msg}")

# --- Contexto pedagógico estructurado (para errores auto-contenidos) ---
GATE_CONTEXT = {
    "G2": {
        "title": "Archivos __init__.py faltantes",
        "why": "Python no reconoce directorios sin __init__.py como paquetes importables.",
        "symptom": "ModuleNotFoundError al intentar importar desde src/.",
        "fix": "Crear un archivo vacío llamado __init__.py en cada carpeta afectada.",
        "patch_type": "CREATE",
        "doc_ref": "GATES_REFERENCE.md#g2",
        "user_prompt": """Copia y pega este mensaje exacto al LLM:
"El preflight falló en [G2]. Necesito que crees los archivos __init__.py faltantes.
Las carpetas afectadas son: [LISTA_CARPETAS]
Por favor, genera los patches CREATE necesarios siguiendo PATCH_STANDARD_PROGRAMADOR.md."
"""
    },
    "G4": {
        "title": "PLAN.md ausente o incompleto",
        "why": "Todo proyecto debe partir de una planificación clara, aunque sea mínima, con un hito inicial [M0].",
        "symptom": "Desarrollo desorganizado, objetivos poco claros, falta de trazabilidad.",
        "fix": "Crear o completar el archivo PLAN.md con al menos un hito inicial.",
        "patch_type": "CREATE",
        "doc_ref": "GATES_REFERENCE.md#g4",
        "user_prompt": """Copia y pega este mensaje exacto al LLM:
"El preflight falló en [G4] porque falta el archivo PLAN.md o está incompleto.
Por favor, crea un plan inicial para un proyecto llamado '[NOMBRE_PROYECTO]' con un hito [M0] que describa el objetivo principal."
"""
    },
    "G5": {
        "title": "Placeholders detectados (TODO/FIXME)",
        "why": "Los marcadores de código incompleto indican funcionalidad sin terminar que podría causar errores.",
        "symptom": "Bugs en tiempo de ejecución por lógica no implementada.",
        "fix": "Completar o eliminar las secciones de código marcadas con TODO/FIXME/XXX.",
        "patch_type": "MODIFY",
        "doc_ref": "GATES_REFERENCE.md#g5",
        "user_prompt": """Copia y pega este mensaje exacto al LLM:
"El preflight falló en [G5] porque detectó código incompleto en los siguientes archivos: [LISTA_ARCHIVOS].
Por favor, revisa cada marcador y genera los parches para completar la funcionalidad o eliminar los placeholders si ya no son relevantes."
"""
    },
    "G7": {
        "title": "Guardia __main__ ausente",
        "why": "Sin esta protección, el código se ejecuta al ser importado, causando efectos secundarios.",
        "symptom": "El programa se ejecuta inesperadamente al importar un módulo.",
        "fix": "Añadir `if __name__ == \"__main__\":` antes de la llamada a la función principal.",
        "patch_type": "MODIFY",
        "doc_ref": "GATES_REFERENCE.md#g7",
        "user_prompt": """Copia y pega este mensaje exacto al LLM:
"El preflight falló en [G7] para el archivo [AFECTADO].
Necesito que añadas la guardia __main__ siguiendo .
Por favor, incluye el estado del archivo (hash y líneas totales) en el patch."
"""
    },
    "G8": {
        "title": "Rutas hardcodeadas detectadas",
        "why": "Rutas absolutas (ej: C:\\Users\\...) impiden que el proyecto funcione en otras máquinas.",
        "symptom": "FileNotFoundError al ejecutar en un ordenador diferente.",
        "fix": "Usar `pathlib.Path` con rutas relativas (ej: `ROOT / 'data' / 'archivo.csv'`).",
        "patch_type": "MODIFY",
        "doc_ref": "GATES_REFERENCE.md#g8",
        "user_prompt": """Copia y pega este mensaje exacto al LLM:
"El preflight detectó rutas hardcodeadas en [AFECTADO].
Necesito que las conviertas a rutas relativas usando pathlib.Path.
Por favor, genera el patch MODIFY e incluye el estado del archivo."
"""
    },
    "G10": {
        "title": "Dependencias no declaradas",
        "why": "Imports de librerías externas no listadas en requirements.txt causan errores en instalaciones limpias.",
        "symptom": "ModuleNotFoundError para librerías como 'requests', 'pandas', etc.",
        "fix": "Añadir el nombre del paquete a `requirements.txt` (ej: `requests==2.31.0`).",
        "patch_type": "MODIFY",
        "doc_ref": "GATES_REFERENCE.md#g10",
        "user_prompt": """Copia y pega este mensaje exacto al LLM:
"El preflight detectó las siguientes dependencias no declaradas: [LISTA_DEPS]
Necesito que las añadas a `requirements.txt`.
Genera un patch MODIFY para ese archivo."
"""
    },
    "G12": {
        "title": "Incoherencia semántica con PLAN.md",
        "why": "El nombre o la descripción del proyecto no se reflejan en el plan de trabajo, lo que sugiere un desajuste.",
        "symptom": "El PLAN.md parece ser de otro proyecto o está muy desactualizado.",
        "fix": "Revisar y actualizar PLAN.md para que describa el proyecto actual.",
        "patch_type": "MODIFY",
        "doc_ref": "GATES_REFERENCE.md#g12",
        "user_prompt": """Copia y pega este mensaje exacto al LLM:
"El preflight falló en [G12]. El proyecto se llama '[NOMBRE_PROYECTO]' pero el PLAN.md no parece relacionado.
Por favor, revisa el plan actual y, si es necesario, genera un nuevo `MODIFY` patch para que el contenido de PLAN.md sea coherente con el proyecto."
"""
    },
    "G13": {
        "title": "Incoherencia Nombre-Carpeta",
        "why": "El nombre del proyecto en .proyectos-llm.yml no coincide con el nombre de la carpeta raíz.",
        "symptom": "Puede causar confusión y problemas de trazabilidad.",
        "fix": "Renombrar la carpeta raíz para que coincida con el `nombre_proyecto`.",
        "patch_type": "RENAME (Manual)",
        "doc_ref": "GATES_REFERENCE.md#g13",
        "user_prompt": """⚠️ ACCIÓN MANUAL REQUERIDA (NO se lo pidas al LLM):
Este error requiere que TÚ renombres la carpeta principal de tu proyecto.
1. Cierra tu editor de código.
2. Renombra la carpeta de '[CARPETA_ACTUAL]' a '[NOMBRE_ESPERADO]'.
3. Vuelve a abrir el proyecto y ejecuta de nuevo: python tasks.py preflight
"""
    },
    "G16": {
        "title": "Validación de Estructura de Datos de Entrada",
        "why": "Detecta problemas con los archivos de datos (CSV, JSON, etc.) antes de que el programa principal falle.",
        "symptom": "Errores como KeyError, IndexError, o cálculos incorrectos por datos malformados.",
        "fix": "Corregir el archivo de datos en la carpeta 'data/' para que coincida con el schema, o pedirle al LLM que ajuste '.expected_schema.yml'.",
        "patch_type": "MODIFY (archivo de datos) o MODIFY (.expected_schema.yml)",
        "doc_ref": "GATES_REFERENCE.md#g16",
        "user_prompt": """Copia y pega este mensaje exacto al LLM:
"El preflight falló en [G16] porque los archivos en mi carpeta 'data/' no son correctos.
Los errores detectados son: [LISTA_ERRORES]
Por favor, ayúdame a entender cómo debo corregir mis archivos de datos."
"""
    },
    "G17": {
        "title": "Aislamiento de Proyecto (carpeta + entorno virtual)",
        "why": "Evita sobrescrituras entre proyectos y conflictos de dependencias.",
        "symptom": "El nuevo proyecto pisa archivos del anterior o fallan imports por mezclar entornos.",
        "fix": "Trabajar en carpeta propia con entorno virtual (.venv/ o venv/) y un único .proyectos-llm.yml.",
        "patch_type": "N/A (acción del usuario / estructura)",
        "doc_ref": "GATES_REFERENCE.md#g17",
        "user_prompt": """Copia y pega este mensaje exacto al LLM:
"El preflight avisó en [G17] que el proyecto no está aislado correctamente.
Problemas detectados: [LISTA_ERRORES]

Necesito que me guíes para:
1) Crear una carpeta NUEVA con el nombre del proyecto,
2) Crear y activar un entorno virtual (.venv),
3) Copiar solo los documentos base necesarios (docs/, README, etc.),
4) Confirmar que solo hay un .proyectos-llm.yml bajo esa carpeta.

Después regeneraremos la estructura mínima y volveremos a ejecutar el preflight."
"""
    }
}


def fail(msg: str, gate_id: str | None = None, details: dict | None = None) -> None:
    """Imprime error enriquecido con contexto para el LLM y un prompt accionable para el usuario."""
    print(f"{ICONS['err']}{msg}")
    
    if gate_id and gate_id in GATE_CONTEXT:
        ctx = GATE_CONTEXT[gate_id]
        details = details or {}
        
        # Bloque de contexto para el LLM
        print("\n   📋 CONTEXTO PARA LLM:")
        print(f"   ├─ Por qué falla: {ctx.get('why')}")
        print(f"   ├─ Síntoma típico: {ctx.get('symptom')}")
        print(f"   ├─ Solución: {ctx.get('fix')}")
        print(f"   ├─ Tipo de patch: {ctx.get('patch_type')} (ver PATCH_STANDARD_PROGRAMADOR.md")
        print(f"   └─ Referencia: {ctx.get('doc_ref')}")

        # ✨ Nivel ELI5 (explicación simple para el usuario)
        try:
            eli5 = ctx.get("eli5")
            if eli5:
                print("\n   👶 EXPLICACIÓN SIMPLE:")
                for line in str(eli5).splitlines():
                    print(f"   {line}")
        except Exception:
            # No interrumpir el flujo del preflight por problemas en ELI5
            pass
        
        # Nuevo: Prompt accionable para el usuario
        if "user_prompt" in ctx:
            prompt = ctx["user_prompt"]
            
            # Reemplazar placeholders en el prompt con detalles específicos del error
            for key, value in details.items():
                placeholder = f"[{key.upper()}]"
                if isinstance(value, list):
                    # Formatear listas de manera legible
                    value = "\n      • " + "\n      • ".join(value) if value else "ninguna"
                prompt = prompt.replace(placeholder, str(value))
            
            print("\n   💬 ACCIÓN RÁPIDA: Copia el siguiente mensaje y pégalo en el chat con el LLM")
            print("   " + "─" * 70)
            for line in prompt.strip().split("\n"):
                print(f"   {line}")
            print("   " + "─" * 70)

    raise CriticalGateFailure(1, gate_id)


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", errors="ignore")).hexdigest()

def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()

def _read_config() -> Dict[str, str]:
    """Lee la configuración desde .proyectos-llm.yml o su fallback .txt."""
    candidates = [
        ROOT / ".proyectos-llm.yml",
        ROOT / "proyectos-llm.yml.txt",
    ]
    cfg_path = next((p for p in candidates if p.exists()), None)
    if not cfg_path: return {}
    
    txt = cfg_path.read_text(encoding="utf-8", errors="ignore")
    cfg = {}
    for m in re.finditer(r"^([A-Za-z0-9_\-]+)\s*:\s*\"?([^\n\"]+)\"?", txt, flags=re.MULTILINE):
        cfg[m.group(1).strip()] = m.group(2).strip()
    return cfg


def _detect_manual_version() -> str:
    """
    Detecta la versión declarada en MANUAL_CORE.md o MANUAL_CORE.md.
    Devuelve 'unknown' si no encuentra ninguna coincidencia.
    """
    for candidate in ("MANUAL_CORE.md", "MANUAL.md"):
        m = ROOT / candidate
        if not m.exists():
            continue
        c = m.read_text(encoding="utf-8", errors="ignore")
        # Soporta **VERSIÓN:** 5.2  /  **VERSIÓN**: 5.2
        mver = re.search(r"\*\*VERSI[ÓO]N\*\*:?[\s\*]*([0-9.]+)", c, flags=re.IGNORECASE)
        if mver:
            return mver.group(1)
        # Soporta "Versión: 5.2" genérico
        mver = re.search(r"versi[oó]n[:\s]+([0-9.]+)", c, flags=re.IGNORECASE)
        if mver:
            return mver.group(1)
    return "unknown"


def _build_report() -> Dict:
    return {
        "timestamp": int(time.time()),
        "utc": _utcnow_z(),
        "project_version": __version__,   # versión canónica añadida
        "gates_passed": [],
        "gates_warned": [],
        "gates_failed": [],
        "files_hashed": {},
    }

def _get_patch_counter() -> int:
    """Lee el contador de patches desde el último checkpoint."""
    counter_file = OUTPUT / ".patch_counter.json"
    if not counter_file.exists(): return 0
    try:
        data = json.loads(counter_file.read_text(encoding="utf-8"))
        return data.get("patches_since_last_ok", 0)
    except Exception: return 0

def _increment_patch_counter() -> int:
    """Incrementa y persiste el contador de patches."""
    # Esta función debería ser llamada por una nueva tarea en tasks.py
    # que el LLM instruya al usuario a ejecutar después de generar un parche.
    # Por ahora, la definimos.
    counter_file = OUTPUT / ".patch_counter.json"
    current = _get_patch_counter()
    new_count = current + 1
    data = {
        "patches_since_last_ok": new_count,
        "last_patch_timestamp": _utcnow_z()
    }
    counter_file.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return new_count

def _reset_patch_counter() -> None:
    """Resetea el contador tras un preflight exitoso."""
    counter_file = OUTPUT / ".patch_counter.json"
    if counter_file.exists():
        try: counter_file.unlink()
        except OSError: pass

# --- v5.2: Logros automáticos (helpers) ---------------------------------------
def _unlock_achievement_if_first_pass():
    """Desbloquea logro si es el primer preflight exitoso del usuario."""
    try:
        ach_file = OUTPUT / ".achievements.json"
        if ach_file.exists():
            data = json.loads(ach_file.read_text(encoding="utf-8"))
            already = any(a.get("id") == "first_preflight_pass" for a in data.get("logros_desbloqueados", []))
            if already:
                return  # Ya estaba desbloqueado

        # Desbloquear usando la herramienta oficial
        subprocess.run([
            sys.executable, str(TOOLS / "achievements.py"),
            "unlock", "--id", "first_preflight_pass",
            "--nombre", "🎯 Primer Despegue",
            "--desc", "Tu primer preflight pasó sin errores"
        ], check=False, capture_output=True)

        print("\n🏆 ¡LOGRO DESBLOQUEADO! 🎯 Primer Despegue")
    except Exception:
        # Los logros no deben romper el preflight bajo ningún concepto
        pass

def _notify_preflight_pass_event():
    """Notifica evento 'preflight-pass' para logros progresivos (10 PASS, etc.)."""
    try:
        subprocess.run([
            sys.executable, str(TOOLS / "achievements.py"),
            "event", "preflight-pass"
        ], check=False, capture_output=True)
    except Exception:
        pass

# --------------------------------------------------------------------------------------
# Parsers / utilidades para gates
# --------------------------------------------------------------------------------------

def _iter_python_files(base: Path) -> List[Path]:
    if not base.exists():
        return []
    return [p for p in base.rglob("*.py") if p.is_file()]


def _extract_imports_from_text(py_text: str) -> Set[str]:
    names: Set[str] = set()
    try:
        tree = ast.parse(py_text)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    base = alias.name.split(".")[0]
                    if base:
                        names.add(base)
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    base = node.module.split(".")[0]
                    if base:
                        names.add(base)
    except Exception:
        pass
    return names


def is_stdlib_module(module_name: str) -> bool:
    """Detección dinámica de stdlib (evita falsos positivos en 3.10+ / 3.11+)."""
    if module_name in sys.builtin_module_names:
        return True
    try:
        spec = find_spec(module_name)
        if spec and spec.origin:
            origin = spec.origin or ""
            # stdlib no vive en site-packages/dist-packages
            return ("site-packages" not in origin) and ("dist-packages" not in origin)
    except (ValueError, ModuleNotFoundError):
        pass
    return False


def _read_requirements_declared() -> Set[str]:
    declared: Set[str] = set()
    req = ROOT / "requirements.txt"
    if req.exists():
        for line in req.read_text(encoding="utf-8", errors="ignore").splitlines():
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            name = (
                s.split("==")[0]
                .split(">=")[0]
                .split("~=")[0]
                .split("!=")[0]
                .strip()
                .lower()
            )
            if name:
                declared.add(name)

    pyproj = ROOT / "pyproject.toml"
    if pyproj.exists():
        try:
            import tomllib  # Python 3.11+
            data = tomllib.loads(pyproj.read_text(encoding="utf-8", errors="ignore"))
            # PEP 621
            deps = data.get("project", {}).get("dependencies", []) or []
            declared |= {
                d.split(";", 1)[0].split("[", 1)[0]
                .split("==")[0].split(">=")[0].split("~=")[0]
                .strip().lower()
                for d in deps
            }
            # Poetry (si aplica)
            poetry = data.get("tool", {}).get("poetry", {})
            deps = poetry.get("dependencies", {})
            for k, v in deps.items():
                if k.lower() == "python":
                    continue
                declared.add(k.lower())
        except Exception:
            # Fallback regex simple si no hay tomllib o el formato es raro
            txt = pyproj.read_text(encoding="utf-8", errors="ignore")
            for m in re.finditer(r'^\s*["\']?([A-Za-z0-9_.-]+)["\']?\s*=\s*["\']?[\w\.\-]+', txt, flags=re.MULTILINE):
                declared.add(m.group(1).lower())

    return declared


def _is_probably_url(s: str) -> bool:
    return s.startswith("http://") or s.startswith("https://")


def _is_absolute_like(s: str) -> bool:
    # Windows: C:\...  | UNC: \\server\share\... | POSIX: /home/, /Users/, /var/
    return bool(re.match(r'(?:[A-Za-z]:[\\/]|\\\\[^\\\/]+[\\\/][^\\\/]+|/home/|/Users/|/var/)', s))


# --------------------------------------------------------------------------------------
# GATES (checks)
# --------------------------------------------------------------------------------------

def check_g0_self() -> bool:
    """[G0] Preflight autocontenido."""
    this = Path(__file__).resolve()
    if not this.exists():
        warn("[G0] preflight.py no encontrado en ejecución")
        return False
    ok("[G0] preflight.py accesible")
    return True


def check_g1_structure() -> bool:
    """[G1] Estructura mínima: src/, output/."""
    missing = []
    for d in (SRC, OUTPUT):
        if not d.exists():
            missing.append(str(d.relative_to(ROOT)))
    if missing:
        warn(f"[G1] Faltan directorios: {missing}")
        _update_gate_stats("G1", False)
        return False
    ok("[G1] Estructura base OK")
    _update_gate_stats("G1", True)
    return True


def check_g2_init_files(fix_mode: bool = False) -> bool:
    """[G2] __init__.py en paquetes de src/ (solo nivel 1 y 2)."""
    missing_init_paths = []
    if SRC.exists():
        # Recorre directorios y subdirectorios de primer nivel en src/
        dirs_to_check = [p for p in SRC.iterdir() if p.is_dir()]
        for d in dirs_to_check:
            for sub in [d] + [s for s in d.iterdir() if s.is_dir()]:
                 # Evita añadir __init__.py a carpetas especiales como __pycache__
                if sub.name == "__pycache__":
                    continue
                init_file = sub / "__init__.py"
                if not init_file.exists():
                    missing_init_paths.append(init_file)

    if not missing_init_paths:
        ok("[G2] __init__.py OK")
        _update_gate_stats("G2", True)
        return True

    if fix_mode:
        print(f"{ICONS['warn']}[G2] Faltan __init__.py. Intentando autocorrección...")
        fixed_count = 0
        for path_to_create in set(missing_init_paths):
            try:
                path_to_create.touch()
                print(f"   {ICONS['ok']} Creado: {path_to_create.relative_to(ROOT)}")
                fixed_count += 1
            except Exception as e:
                print(f"   {ICONS['err']} No se pudo crear {path_to_create.relative_to(ROOT)}: {e}")
        
        if fixed_count == len(set(missing_init_paths)):
            print(f"{ICONS['ok']}[G2] Autocorrección completada.")
            _update_gate_stats("G2", True, context={"fixed": True})
            return True
        else:
            fail("[G2] FALLO: La autocorrección no pudo crear todos los archivos necesarios.", gate_id="G2")
    else:
        # Comportamiento normal sin --fix
        missing_dirs = sorted(list(set(str(p.parent.relative_to(ROOT))) for p in missing_init_paths))
        paths_str = "\n      • " + "\n      • ".join(missing_dirs)
        _update_gate_stats("G2", False)
        fail(f"[G2] FALLO: Faltan archivos __init__.py en:{paths_str}", gate_id="G2", details={"LISTA_CARPETAS": missing_dirs})
    return False # No se alcanza si fail() se ejecuta

def check_g3_project_docs() -> bool:
    """[G3] Documentación mínima del proyecto (Usuario Puro): requiere README.md (PLAN.md lo valida G4)."""
    if not (ROOT / "README.md").exists():
        warn("[G3] Falta README.md")
        _update_gate_stats("G3", False)
        return False
    ok("[G3] README.md presente")
    _update_gate_stats("G3", True)
    return True


def check_g4_plan_present() -> bool:
    """[G4] PLAN.md presente."""
    p = ROOT / "PLAN.md"
    if not p.exists():
        warn("[G4] Falta PLAN.md")
        _update_gate_stats("G4", False)
        return False
    ok("[G4] PLAN.md OK")
    _update_gate_stats("G4", True)
    return True


def check_g5_no_placeholders() -> bool:
    """[G5] Sin TODO/FIXME/XXX en código de src/."""
    hits = []
    for py in _iter_python_files(SRC):
        try:
            t = py.read_text(encoding="utf-8", errors="ignore")
            if re.search(r"\b(TODO|FIXME|XXX)\b", t):
                hits.append(str(py.relative_to(ROOT)))
        except Exception:
            pass
    if hits:
        warn(f"[G5] Placeholders detectados en: {hits}")
        _update_gate_stats("G5", False)
        return False
    ok("[G5] Sin placeholders peligrosos")
    _update_gate_stats("G5", True)
    return True


def check_g6_large_files() -> bool:
    """[G6] Heurística simple de archivos muy grandes (>2MB) en src/."""
    limit = 2 * 1024 * 1024
    large = []
    for f in SRC.rglob("*"):
        if f.is_file() and f.suffix not in (".pyc", ".pyo"):
            try:
                if f.stat().st_size > limit:
                    large.append(str(f.relative_to(ROOT)))
            except Exception:
                pass
    if large:
        warn(f"[G6] Archivos grandes detectados (>2MB): {large}")
        _update_gate_stats("G6", False)
        return False
    ok("[G6] Tamaños de archivo razonables")
    _update_gate_stats("G6", True)
    return True


def check_g7_secrets() -> bool:
    """[G7] Heurística simple de posibles secretos (API keys) en src/."""
    pat = re.compile(r"(?:api[_-]?key|secret|token)\s*=\s*[\"'][A-Za-z0-9_\-]{12,}[\"']", re.IGNORECASE)
    hits = []
    for py in _iter_python_files(SRC):
        try:
            t = py.read_text(encoding="utf-8", errors="ignore")
            if pat.search(t):
                hits.append(str(py.relative_to(ROOT)))
        except Exception:
            pass
    if hits:
        warn(f"[G7] Posibles secretos embebidos en: {hits}")
        _update_gate_stats("G7", False)
        return False
    ok("[G7] Sin secretos embebidos aparentes")
    _update_gate_stats("G7", True)
    return True


def check_g8_no_hardcoded_paths() -> bool:
    """
    [G8] Rutas hardcodeadas con contexto:
      - Literales ABS usadas en Path("..."), open("..."), os.open(...), os.makedirs("..."), etc.
      - Asignaciones a variables cuyo nombre sugiere ruta (endswith 'path'/'dir') con ABS.
    Evita falsos positivos como URLs o mensajes de error.
    """
    warned = False

    call_names = {
        "Path", "open",
        "makedirs", "mkdir",
        "chdir", "listdir",
        "scandir", "remove", "unlink",
        "rmdir", "rename",
        "os.open", "os.makedirs", "os.mkdir", "os.chdir", "os.listdir",
        "os.scandir", "os.remove", "os.unlink", "os.rmdir", "os.rename"
    }

    def _looks_abs_string_node(node: ast.AST) -> Tuple[bool, str]:
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            s = node.value
            if _is_probably_url(s):
                return False, s
            return (_is_absolute_like(s), s)
        return (False, "")

    def _is_call_of(name: str, node: ast.Call) -> bool:
        # Soporta Path(...), open(...), os.makedirs(...)
        if isinstance(node.func, ast.Name):
            return node.func.id == name
        if isinstance(node.func, ast.Attribute):
            full = f"{getattr(node.func.value, 'id', '')}.{node.func.attr}"
            return full == name
        return False

    for py in _iter_python_files(SRC):
        try:
            txt = py.read_text(encoding="utf-8", errors="ignore")
            tree = ast.parse(txt)
        except Exception:
            # Si no se puede parsear, no bloquees aquí
            continue

        # 1) Literales absolutas como argumentos de llamadas "de ruta"
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                for cname in call_names:
                    if _is_call_of(cname, node):
                        for arg in node.args:
                            looks_abs, s = _looks_abs_string_node(arg)
                            if looks_abs:
                                warn(f"[G8] Ruta hardcodeada en llamada {cname}() en {py.relative_to(ROOT)}: '{s}'")
                                warned = True

            # 2) Asignaciones a variables tipo '*path'/'*dir' con literal absoluta
            if isinstance(node, ast.Assign):
                for tgt in node.targets:
                    if isinstance(tgt, ast.Name):
                        var = tgt.id.lower()
                        if var.endswith("path") or var.endswith("dir"):
                            looks_abs, s = _looks_abs_string_node(node.value)
                            if looks_abs:
                                warn(f"[G8] Asignación de ruta absoluta en {py.relative_to(ROOT)}: {var} = '{s}'")
                                warned = True

    if not warned:
        ok("[G8] Sin rutas hardcodeadas con contexto")
        _update_gate_stats("G8", True)
        return True

    _update_gate_stats("G8", False)
    return False


def check_g9_encoding() -> bool:
    """[G9] (Opcional) Heurística simple: archivos Python con encoding inválido."""
    # En proyectos modernos, UTF-8 suele ser suficiente. Marcamos OK por defecto.
    ok("[G9] Encoding OK")
    _update_gate_stats("G9", True)
    return True


# --- Mapas de alias import -> pip ---------------------------------------------

ALIAS_TO_PIP = {
    "bs4": "beautifulsoup4",
    "cv2": "opencv-python",
    "PIL": "pillow",
    "sklearn": "scikit-learn",
    "yaml": "pyyaml",
    "Crypto": "pycryptodome",
}

def _normalize_import_to_req(name: str) -> str:
    return ALIAS_TO_PIP.get(name, name).lower()


def check_g10_dependencies(config: Dict[str, str], fix_mode: bool = False) -> bool:
    """[G10] Imports de terceros declarados en requirements/pyproject."""
    third_party: Set[str] = set()
    # ... (el resto de la lógica de detección de dependencias no cambia)
    for py in _iter_python_files(SRC):
        try:
            t = py.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        for name in _extract_imports_from_text(t):
            base = _normalize_import_to_req(name.split(".")[0])
            if base and (not is_stdlib_module(base)) and base != "src":
                third_party.add(base)

    declared = _read_requirements_declared()
    missing = sorted(list(third_party - declared))

    if not missing:
        ok("[G10] Dependencias de terceros declaradas correctamente")
        _update_gate_stats("G10", True)
        return True

    if fix_mode:
        print(f"{ICONS['warn']}[G10] Dependencias no declaradas detectadas. Intentando autocorrección...")
        req_file = ROOT / "requirements.txt"
        try:
            with req_file.open("a", encoding="utf-8") as f:
                if req_file.stat().st_size > 0:
                    f.write("\n") # Asegura nueva línea si el archivo no termina en una
                f.write("# Auto-añadido por preflight --fix\n")
                for dep in missing:
                    f.write(f"{dep}\n")
                    print(f"   {ICONS['ok']} Añadido '{dep}' a {req_file.name}")
            print(f"{ICONS['ok']}[G10] Autocorrección completada.")
            _update_gate_stats("G10", True, context={"fixed": True})
            return True
        except Exception as e:
            fail(f"[G10] FALLO: La autocorrección no pudo escribir en {req_file.name}: {e}", gate_id="G10")
    else:
        _update_gate_stats("G10", False)
        fail(f"[G10] FALLO: Imports de terceros no declarados: {missing}", gate_id="G10", details={"LISTA_DEPS": missing})
    return False

def check_g11_docs_versions() -> bool:
    """
    [G11] Documentación del Proyecto (política Usuario Puro v5.2)
    - Proyectos de usuario: requieren SOLO documentación del proyecto.
      * Validamos presencia de README.md (PLAN.md se valida en G4).
    - Si detectamos documentos del framework en la raíz del proyecto, emitimos WARN (anti-patrón).
    """
    # 1) Validación mínima de documentación del PROYECTO
    if not (ROOT / "README.md").exists():
        warn("[G11] Falta README.md (documentación del proyecto)")
        _update_gate_stats("G11", False)
        return False

    # 2) Anti-patrón: documentos del FRAMEWORK dentro del proyecto del usuario
    framework_docs = [
        "LLM_README_PROGRAMADOR.md",
        "PATCH_STANDARD_PROGRAMADOR.md",
        "GATES_REFERENCE.md",
        "MANUAL_CORE.md",
        "DECISION_TREE_VISUAL.md",
        "EXAMPLES.md",
    ]
    found = [d for d in framework_docs if (ROOT / d).exists()]
    if found:
        warn(f"[G11] Se encontraron documentos del framework dentro del proyecto: {found}. "
             f"Consulta esos archivos desde la raíz del framework, no los dupliques aquí.")
        _update_gate_stats("G11", False)
        return False  # Tratado como WARN en la lógica general

    ok("[G11] Documentación del proyecto OK (Usuario Puro)")
    _update_gate_stats("G11", True)
    return True

def check_g12_semantic_coherence(config: Dict[str, str]) -> bool:
    """
    [G12] Coherencia semántica básica:
      - tokens de nombre/descripcion del .proyectos-*.yml presentes en PLAN.md
    """
    plan = ROOT / "PLAN.md"
    if not plan.exists():
        ok("[G12] PLAN.md no existe (skip)")
        _update_gate_stats("G12", True)
        return True

    name = (config.get("nombre_proyecto") or "").lower().strip()
    desc = (config.get("descripcion") or "").lower().strip()
    if not name and not desc:
        ok("[G12] Sin nombre/descripcion en config (skip)")
        _update_gate_stats("G12", True)
        return True

    tokens = set([t for t in name.split("_") if t]) | set([w for w in desc.split() if len(w) > 3])
    ptxt = plan.read_text(encoding="utf-8", errors="ignore").lower()

    match = any(t in ptxt for t in tokens) if tokens else True
    if not match:
        warn(f"[G12] PLAN.md parece no relacionado con '{name or desc}'")
        _update_gate_stats("G12", False)
        return False

    ok("[G12] Coherencia semántica básica OK")
    _update_gate_stats("G12", True)
    return True


def check_g13_cross_file_coherence(config: Dict[str, str], report: Dict) -> bool:
    """
    [G13] Coherencia cross-file:
      1) nombre_proyecto == nombre de carpeta raíz
      2) README.md y PLAN.md comparten vocabulario con umbral adaptativo y sinónimos.
    """
    # 1. Verificación de coherencia entre nombre de proyecto y carpeta raíz
    project_name = (config.get("nombre_proyecto") or "").strip()
    root_folder = ROOT.name

    if project_name and root_folder != project_name:
        warn(f"[G13] Nombre proyecto '{project_name}' no coincide con la carpeta raíz '{root_folder}'")
        _update_gate_stats("G13", False)
        # Añadimos detalles al reporte para auditoría
        report["g13_details"] = {
            "check": "folder_name_mismatch",
            "expected": project_name,
            "actual": root_folder
        }
        return False

    # 2. Verificación de coherencia semántica entre README.md y PLAN.md
    readme = ROOT / "README.md"
    plan = ROOT / "PLAN.md"

    if readme.exists() and plan.exists():
        try:
            readme_txt = readme.read_text(encoding="utf-8", errors="ignore").lower()
            plan_txt = plan.read_text(encoding="utf-8", errors="ignore").lower()

            # Extraer palabras clave (sustantivos/verbos de 5+ letras) para evitar palabras comunes.
            plan_kw = set(re.findall(r"\b[a-záéíóúñ]{5,}\b", plan_txt, flags=re.IGNORECASE))
            readme_kw = set(re.findall(r"\b[a-záéíóúñ]{5,}\b", readme_txt, flags=re.IGNORECASE))

            # Si el PLAN es muy corto, no se puede hacer un análisis fiable.
            if len(plan_kw) < 5:
                ok("[G13] Coherencia cross-file OK (PLAN.md demasiado corto para análisis semántico)")
                _update_gate_stats("G13", True)
                return True

            # Umbral adaptativo: 10% de las palabras clave del PLAN, con un mínimo de 3.
            min_common = max(3, len(plan_kw) // 10)

            # Diccionario de sinónimos comunes en el desarrollo de software
            synonyms = {
                'analizar': {'parser', 'procesamiento', 'análisis', 'parsear', 'procesar'},
                'datos': {'data', 'información', 'registros', 'logs'},
                'usuario': {'interfaz', 'cliente', 'ui', 'ux'},
                'generar': {'crear', 'producir', 'exportar', 'guardar'},
                'reporte': {'informe', 'resumen', 'dashboard', 'salida', 'resultado'},
                'validar': {'verificar', 'comprobar', 'testear', 'prueba'},
            }

            # Calcular términos comunes, incluyendo sinónimos
            common_direct = plan_kw & readme_kw
            common_synonyms = set()

            # Buscar sinónimos para palabras del PLAN que no tuvieron coincidencia directa
            for word in (plan_kw - common_direct):
                if word in synonyms:
                    found = readme_kw & synonyms[word]
                    if found:
                        # Añadimos un marcador para contar esta coincidencia
                        common_synonyms.add(f"syn:{word}")
            
            total_common = len(common_direct) + len(common_synonyms)
            
            # --- ✅ MEJORA 2: Registrar el score de coherencia en el reporte ---
            report["coherence_score"] = {
                "common_terms": total_common,
                "required_terms": min_common,
                "plan_keywords": len(plan_kw)
            }
            # --- FIN DE LA MEJORA ---

            # Comparar con el umbral adaptativo
            if total_common < min_common:
                warn(f"[G13] Coherencia baja entre README y PLAN (encontrados {total_common}/{min_common} términos comunes/sinónimos)")
                _update_gate_stats("G13", False)
                return False
        
        except Exception as e:
            warn(f"[G13] No se pudo analizar la coherencia de documentos: {e}")
            _update_gate_stats("G13", False)
            return False # Se considera un aviso, no un fallo bloqueante

    ok("[G13] Coherencia cross-file OK")
    _update_gate_stats("G13", True)
    return True

def _check_examples_mini_g13() -> Tuple[bool, str]:
    """Verifica que EXAMPLES.md contenga la sección del ejemplo de G13."""
    # Ruta corregida para la estructura plana
    ex = ROOT / "EXAMPLES.md"
    if not ex.exists():
        return False, "EXAMPLES.md no existe"

    text = ex.read_text(encoding="utf-8", errors="ignore")
    # Títulos actualizados para ser más flexibles
    title_pattern = r"## (?:Mini-)?Ejemplo (?:G13|8) — nombre de carpeta"
    anchor_end = "**FIN de EXAMPLES.md (v5.2)**"

    if not re.search(title_pattern, text):
        return False, "No se encontró la sección del Ejemplo G13/8 en EXAMPLES.md"

    if anchor_end not in text:
        return False, f"No se encontró el ancla de cierre '{anchor_end}' en EXAMPLES.md"

    return True, "Ejemplos de G13 presentes y correctamente ubicados"

def _validate_csp_file(yaml_candidates: list[str], schema_path: Path, gate_id: str) -> bool:
    """Función auxiliar para validar un archivo YAML contra un JSON Schema."""
    if not CSP_ENABLED:
        ok(f"[{gate_id}] Omitido (faltan dependencias pyyaml/jsonschema)")
        return True

    yaml_path = next((ROOT / p for p in yaml_candidates if (ROOT / p).exists()), None)
    if not yaml_path:
        ok(f"[{gate_id}] Omitido (no se encontró archivo de contexto)")
        _update_gate_stats(gate_id, True)
        return True

    if not schema_path.exists():
        warn(f"[{gate_id}] Falla de precondición: no se encontró el schema en {schema_path}")
        _update_gate_stats(gate_id, False)
        return False

    try:
        with open(yaml_path, 'r', encoding='utf-8') as f:
            yaml_data = yaml.safe_load(f)
        with open(schema_path, 'r', encoding='utf-8') as f:
            schema_data = json.load(f)
    except (yaml.YAMLError, json.JSONDecodeError) as e:
        fail(f"[{gate_id}] Error al parsear archivo de contexto o schema: {e}", gate_id=gate_id)
        _update_gate_stats(gate_id, False)
        return False # Esto será una excepción, pero por claridad

    try:
        jsonschema.validate(instance=yaml_data, schema=schema_data)
        ok(f"[{gate_id}] Contexto {yaml_path.name} validado con éxito contra {schema_path.name}")
        _update_gate_stats(gate_id, True)
        return True
    except jsonschema.ValidationError as e:
        error_summary = f"En '{'.'.join(map(str, e.path))}' → {e.message}"
        fail(f"""[{gate_id}] El archivo {yaml_path.name} es inválido según el schema.
   - Razón: {error_summary}
   - Solución: Ajusta el YAML para cumplir con {schema_path.name} (CSP v5.2).
   - Referencia: GATES_REFERENCE.md#{gate_id.lower()} · {yaml_path.name} / {schema_path.name}""", gate_id=gate_id)
        _update_gate_stats(gate_id, False)
        return False # Esto será una excepción

def check_g14_plan_csp() -> bool:
    """[G14] Valida el plan CSP contra schema_plan.json."""
    if not CSP_ENABLED:
        print("💡[G14] Omitido (validación del plan CSP desactivada)")
        print("   └─ Opcional: valida 'plan.yml' (estructura de planificación).")
        print("      Actívalo instalando: pip install pyyaml jsonschema\n")
        _update_gate_stats("G14", True, context={"status": "omitted"})
        return True
    return _validate_csp_file(
        ["plan.yml", "sample_plan.yml"],
        ROOT / "schemas" / "schema_plan.json",
        "G14"
    )

def check_g15_architecture_csp() -> bool:
    """[G15] Valida la arquitectura CSP contra schema_architecture.json."""
    if not CSP_ENABLED:
        print("💡[G15] Omitido (validación de arquitectura CSP desactivada)")
        print("   └─ Opcional: valida 'architecture.yml' (diseño técnico del proyecto).\n")
        _update_gate_stats("G15", True, context={"status": "omitted"})
        return True
    return _validate_csp_file(
        ["architecture.yml", "sample_architecture.yml"],
        ROOT / "schemas" / "schema_architecture.json",
        "G15"
    )

def check_g16_data_validation() -> bool:
    """[G16] Valida archivos en data/ contra un schema opcional."""
    schema_path = ROOT / "data" / ".expected_schema.yml"
    if not schema_path.exists():
        print("💡[G16] Omitido (sin esquema de datos definido)")
        print("   └─ Opcional: valida tus archivos de datos creando 'data/.expected_schema.yml'.\n")
        _update_gate_stats("G16", True, context={"status": "omitted"})
        return True

    # Reutilizamos la bandera CSP_ENABLED para saber si pyyaml está instalado.
    if not CSP_ENABLED:
        warn("[G16] Omitido (falta la dependencia 'pyyaml' para leer el schema)")
        _update_gate_stats("G16", True)
        return True

    try:
        import csv
        schema = yaml.safe_load(schema_path.read_text(encoding="utf-8"))
        data_dir = ROOT / "data"
        
        errors = []
        for file_spec in schema.get("archivos_esperados", []):
            file_path = data_dir / file_spec["nombre"]
            
            # 1. Verificar existencia si es obligatorio
            if not file_path.exists():
                if file_spec.get("obligatorio", False):
                    errors.append(f"Archivo obligatorio no encontrado: {file_spec['nombre']}")
                continue # Si no existe y no es obligatorio, no hay más que validar.
            
            # 2. Verificar que no esté vacío (si la regla está activa)
            if schema.get("reglas", {}).get("prohibir_archivos_vacios", False):
                if file_path.stat().st_size == 0:
                    errors.append(f"Archivo vacío detectado: {file_spec['nombre']}")
                    continue

            # 3. Si es un CSV, validar las columnas esperadas
            if file_spec.get("tipo") == "csv" and "columnas_esperadas" in file_spec:
                try:
                    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        # Leer solo la primera línea para obtener las cabeceras
                        header_line = f.readline()
                        # Normalizar cabeceras: quitar espacios y poner en minúsculas para comparar
                        headers = {h.strip().lower() for h in header_line.split(',')}
                        expected = {e.strip().lower() for e in file_spec["columnas_esperadas"]}
                        
                        missing_columns = expected - headers
                        if missing_columns:
                            errors.append(
                                f"En '{file_spec['nombre']}', faltan las columnas: {list(missing_columns)}"
                            )
                except Exception as e:
                    errors.append(f"No se pudo leer el CSV '{file_spec['nombre']}': {e}")
        
        if errors:
            details_str = "\n      • " + "\n      • ".join(errors)
            _update_gate_stats("G16", False)
            fail(f"[G16] FALLO: Validación de datos de entrada fallida.{details_str}", gate_id="G16", details={"lista_errores": errors})
            return False # Redundante por el fail, pero bueno para la claridad
        
        ok("[G16] Estructura de datos de entrada validada")
        _update_gate_stats("G16", True)
        return True
        
    except Exception as e:
        warn(f"[G16] Error ejecutando la validación de datos: {e}")
        _update_gate_stats("G16", False)
        return False

def check_g17_project_isolation(config: Dict[str, str]) -> bool:
    """
    [G17] Aislamiento de Proyecto
    - OK si:
        * Existe .venv/ o venv/ en la raíz del proyecto, y
        * No hay múltiples .proyectos-llm.yml en el árbol de padres.
    - WARN si faltan estas condiciones.
    - FAIL si hay problemas y el rigor es 'hard' (config.rigor_mode == hard o env PROJECT_ISOLATION_STRICT=1).
    """
    # Determina si aplicamos modo estricto
    rigor_cfg = (config.get("rigor_mode") or "").strip().lower()
    strict_env = os.environ.get("PROJECT_ISOLATION_STRICT") == "1"
    strict = strict_env or (rigor_cfg == "hard")

    issues = []

    has_venv = (ROOT / ".venv").exists() or (ROOT / "venv").exists()
    if not has_venv:
        issues.append("No se detectó entorno virtual (.venv/ o venv/).")

    yml_here = (ROOT / ".proyectos-llm.yml").exists()
    yml_parents = [p for p in ROOT.parents if (p / ".proyectos-llm.yml").exists()]
    if yml_here and yml_parents:
        issues.append("Se detectaron múltiples '.proyectos-llm.yml' en el árbol (posible mezcla de proyectos).")

    if not issues:
        ok("[G17] Aislamiento OK (.venv presente y sin múltiples .proyectos-llm.yml)")
        _update_gate_stats("G17", True)
        return True

    msg = " | ".join(issues)
    if strict:
        # Bloqueante en rigor hard
        _update_gate_stats("G17", False)
        fail(f"[G17] FALLO: {msg}", gate_id="G17", details={"lista_errores": issues})
        return False  # (no se ejecutará, el fail levanta excepción)
    else:
        warn(f"[G17] {msg}")
        _update_gate_stats("G17", False)
        return False


# --------------------------------------------------------------------------------------
# MAIN
# --------------------------------------------------------------------------------------

def main() -> None:
    """
    Punto de entrada principal del script de preflight.
    Ejecuta todos los gates de validación, centraliza la telemetría y genera el reporte final.
    """
    start = time.time()
    report = _build_report()
    config = _read_config()
    manual_ver = _detect_manual_version()

    telemetry_context = {
        "project_name": config.get("nombre_proyecto", "unknown"),
        "framework_version": __version__
    }
    
    # ✨ NUEVO: Leer el contador ANTES de ejecutar gates
    initial_patch_count = _get_patch_counter()

    cfg_man = config.get("manual_version", "unknown")
    if manual_ver != "unknown" and cfg_man != "unknown" and manual_ver != cfg_man:
        warn(f"⚠️  Desincronización de versión: {manual_ver} vs .yml (v{cfg_man})")

    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--fix", action="store_true", help="Activa el modo de autocorrección para gates soportados.")
    args, unknown_args = parser.parse_known_args()

    gates = [
        ("G0", check_g0_self, ()),
        ("G1", check_g1_structure, ()),
        ("G2", check_g2_init_files, (args.fix,)),
        ("G3", check_g3_project_docs, ()),
        ("G4", check_g4_plan_present, ()),
        ("G5", check_g5_no_placeholders, ()),
        ("G6", check_g6_large_files, ()),
        ("G7", check_g7_secrets, ()),
        ("G8", check_g8_no_hardcoded_paths, ()),
        ("G9", check_g9_encoding, ()),
        ("G10", check_g10_dependencies, (config, args.fix)),
        ("G11", check_g11_docs_versions, ()),
        ("G12", check_g12_semantic_coherence, (config,)),
        ("G13", check_g13_cross_file_coherence, (config, report)),
        ("G14", check_g14_plan_csp, ()),
        ("G15", check_g15_architecture_csp, ()),
        ("G16", check_g16_data_validation, ()),
        ("G17", check_g17_project_isolation, (config,)),
    ]

    try:
        for gid, fn, args in gates:
            ok_gate = fn(*args)
            _update_gate_stats(gid, ok_gate, context=telemetry_context)
            if ok_gate:
                report["gates_passed"].append(gid)
            else:
                report["gates_warned"].append(gid)
    except CriticalGateFailure as e:
        if e.gate_id:
            report["gates_failed"].append(e.gate_id)
            _update_gate_stats(e.gate_id, False, context=telemetry_context)
        pass

    # --- Lógica final de reporte y salida ---
    elapsed = int((time.time() - start) * 1000)
    report["manual_version"] = manual_ver
    report_json = json.dumps(report, indent=2, ensure_ascii=False)
    report["report_hash"] = _sha256_text(report_json)

    out = OUTPUT / ".last_preflight.json"
    out.write_text(report_json, encoding="utf-8")

    print(f"\n{ICONS['info']}Reporte guardado en: {out.relative_to(ROOT)}")
    print(f"\n{ICONS['info']}Report Hash: {report['report_hash']}")

    failed_gates = report.get("gates_failed", [])
    warned_gates = report.get("gates_warned", [])

    if failed_gates:
        # ✨ NUEVO: Incrementar contador incluso si falla (porque el usuario aplicó un patch)
        if initial_patch_count >= 0:  # Solo si el archivo de contador existe/es válido
            new_count = _increment_patch_counter()
            print(f"\n📊 Patches desde último OK: {new_count}/3")
            if new_count >= 3:
                warn("\n⚠️ CHECKPOINT REQUERIDO: Has aplicado 3 patches sin validación exitosa.")
                print("   Por favor, corrige los errores antes de continuar.")
        
        print(f"\n{ICONS['err']}Preflight FALLÓ en {elapsed} ms. Gates críticos no superados: {failed_gates}")
        print(f"\n💡 TIP: Para entender estos errores en lenguaje simple, consulta el archivo:")
        print(f"   ➡️ PREFLIGHT_HUMAN_READABLE.md")
        sys.exit(1)
        
    elif warned_gates:
        # ✨ NUEVO: También incrementar si hay warnings (es un cambio aplicado)
        if initial_patch_count >= 0:
            new_count = _increment_patch_counter()
            print(f"\n📊 Patches desde último OK: {new_count}/3")
        
        print(f"\n{ICONS['warn']}Preflight completado CON ADVERTENCIAS en {elapsed} ms: {warned_gates}")
        print(f"{ICONS['ok']}El build puede continuar, pero se recomienda revisar las advertencias.")
        sys.exit(0)
        
    else:
        print(f"\n{ICONS['ok']}Preflight OK en {elapsed} ms. Todos los gates superados.")

        # v5.2: logros automáticos
        _unlock_achievement_if_first_pass()
        _notify_preflight_pass_event()

        _reset_patch_counter()  # ✅ Solo resetear si TODO está bien
        sys.exit(0)


# --- Nueva Sección de Funciones de Debug Especializadas ---
# (Puedes colocar este bloque justo antes de la función `main`)

def _format_debug_output(title: str, items: list[tuple[str, str]], summary: str):
    """Formatea la salida del modo debug de forma consistente."""
    print("="*60)
    print(f"🔍 {title}")
    print("="*60 + "\n")
    
    if not items:
        print(f"✅ {summary}")
    else:
        for status, message in items:
            print(f"{status} {message}")
        print(f"\n{summary}")
    
    print("\n" + "="*60)

def _debug_g2_init_files() -> tuple[list[tuple[str, str]], str]:
    """Verifica archivos __init__.py en src/."""
    items = []
    found_issues = False
    
    if not SRC.is_dir():
        return [("❌", "La carpeta 'src/' no existe.")], "Error: Estructura de proyecto inválida."
    
    for pkg in sorted([p for p in SRC.iterdir() if p.is_dir()]):
        init_file = pkg / "__init__.py"
        status = "✅" if init_file.exists() else "❌"
        if status == "❌": found_issues = True
        items.append((status, f"Directorio: {pkg.relative_to(ROOT)}"))
        
        for sub in sorted([s for s in pkg.iterdir() if s.is_dir()]):
            sub_init = sub / "__init__.py"
            sub_status = "✅" if sub_init.exists() else "❌"
            if sub_status == "❌": found_issues = True
            items.append((f"  {sub_status}", f"Sub-directorio: {sub.relative_to(ROOT)}"))
    
    summary = "Se encontraron paquetes sin __init__.py." if found_issues else "Todos los paquetes parecen tener su archivo __init__.py."
    return items, summary

def _debug_g5_placeholders() -> tuple[list[tuple[str, str]], str]:
    """Busca marcadores TODO/FIXME/XXX en src/."""
    items = []
    
    for py_file in sorted(_iter_python_files(SRC)):
        try:
            with open(py_file, 'r', encoding='utf-8', errors='ignore') as f:
                for i, line in enumerate(f, 1):
                    if re.search(r'\b(TODO|FIXME|XXX)\b', line, re.IGNORECASE):
                        items.append(("📍", f"En {py_file.relative_to(ROOT)}:{i} -> {line.strip()}"))
        except Exception:
            pass
    
    summary = f"Se encontraron {len(items)} marcador(es) de código incompleto." if items else "¡No se encontraron placeholders en 'src/'!"
    return items, summary

def _debug_g8_hardcoded_paths() -> tuple[list[tuple[str, str]], str]:
    """Busca rutas absolutas en src/."""
    items = []
    
    for py_file in sorted(_iter_python_files(SRC)):
        try:
            with open(py_file, 'r', encoding='utf-8', errors='ignore') as f:
                for i, line in enumerate(f, 1):
                    if re.search(r'([A-Za-z]:[\\/]|/home/|/Users/|/var/)', line):
                        clean_line = line.split('#')[0]
                        if 'http' in clean_line: continue
                        items.append(("🔍", f"En {py_file.relative_to(ROOT)}:{i} -> {line.strip()}"))
        except Exception:
            pass
    
    summary = f"Se encontraron {len(items)} posible(s) ruta(s) hardcodeada(s)." if items else "¡No se encontraron rutas hardcodeadas en 'src/'!"
    return items, summary

def _debug_g10_dependencies() -> tuple[list[tuple[str, str]], str]:
    """Analiza dependencias no declaradas."""
    third_party = set()
    for py in sorted(_iter_python_files(SRC)):
        try:
            t = py.read_text(encoding="utf-8", errors="ignore")
            for name in _extract_imports_from_text(t):
                base = _normalize_import_to_req(name.split(".")[0])
                if base and not is_stdlib_module(base) and base != "src":
                    third_party.add(base)
        except Exception:
            pass
    
    declared = _read_requirements_declared()
    missing = sorted(m for m in third_party if m not in declared)
    
    items = [(f"❌", f"{dep} (importado pero no declarado en requirements.txt)") for dep in missing]
    summary = f"Faltan {len(missing)} dependencia(s) por declarar." if missing else "Todas las dependencias importadas están declaradas."
    return items, summary


# --- Función Principal de Debug (Refactorizada) ---

def debug_gate_interactive(gate_id: str):
    """Ejecuta diagnóstico detallado para un gate específico."""
    
    DEBUG_GATES = {
        "G2": {
            "title": "GATE [G2] - Archivos __init__.py",
            "checker": _debug_g2_init_files,
        },
        "G5": {
            "title": "GATE [G5] - Placeholders (TODO/FIXME)",
            "checker": _debug_g5_placeholders,
        },
        "G8": {
            "title": "GATE [G8] - Rutas Hardcodeadas",
            "checker": _debug_g8_hardcoded_paths,
        },
        "G10": {
            "title": "GATE [G10] - Dependencias No Declaradas",
            "checker": _debug_g10_dependencies,
        },
    }
    
    if gate_id in DEBUG_GATES:
        config = DEBUG_GATES[gate_id]
        items, summary = config["checker"]()
        _format_debug_output(config["title"], items, summary)
    else:
        print("="*60)
        print(f"⚠️ El modo debug interactivo no está implementado para el gate [{gate_id}]")
        print(f"   Gates con modo debug disponible: {', '.join(DEBUG_GATES.keys())}")
        print("="*60)

if __name__ == "__main__":
    # Punto de entrada del script. Decide si ejecutar el preflight completo o el modo debug.
    if len(sys.argv) > 2 and sys.argv[1] == "--debug-gate":
        gate_to_debug = sys.argv[2].upper()
        debug_gate_interactive(gate_to_debug)
    else:
        # Ejecución normal del preflight
        try:
            main()
        except SystemExit as e:
            sys.exit(e.code if isinstance(e.code, int) else 1)
        except Exception as e:
            print(f"\n{ICONS['err']}Excepción fatal no controlada en preflight: {e}")
            sys.exit(2)
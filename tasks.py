# tasks.py v5.2 
import sys
import re
import json
import subprocess
from pathlib import Path
from datetime import datetime, timezone
from version import __version__
import textwrap
import shutil

# --- Configuración de Rutas y Consola ---
ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
OUTPUT = ROOT / "output"
REQUIRED_FILES = ("tasks.py", "preflight.py")
REQUIRED_DIRS = ("tools",)

# --- CONFIGURACIÓN GLOBAL DE ENTORNO (Windows-first) ---
DEFAULT_OS = "windows"  # posibles: "windows", "linux", "mac"

if DEFAULT_OS == "windows":
    LAUNCHER_EXT = ".bat"
    VENV_ACTIVATE_CMD = r".venv\Scripts\activate"
else:
    LAUNCHER_EXT = ".sh"
    VENV_ACTIVATE_CMD = "source .venv/bin/activate"

def _utcnow_z() -> str:
    """UTC actual con zona horaria explícita y sufijo 'Z'."""
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

# --- [PORTABILIDAD WINDOWS v5.2] ------------------------------------------
try:
    import yaml  # PyYAML (opcional: solo para leer .proyectos-LLM.yml)
except Exception:
    yaml = None

TEMPLATES_DIR = ROOT / "tools" / "templates"
BUILD_DIR = ROOT / "build"

try:
    sys.path.insert(0, str(ROOT / "tools"))
    from console import ICONS, print_ok, print_warn, print_err, print_info
except (ImportError, ModuleNotFoundError):
    # Fallback sin colores (✅ CORREGIDO: Diccionario completo)
    ICONS = {
        "play": "▶️", "test": "🧪", "plane": "✈️", "debug": "🐞", 
        "rocket": "🚀", "search": "🔍", "paint": "🎨"
    }
    def print_ok(m): print(f"✅ {m}")
    def print_warn(m): print(f"⚠️ {m}")
    def print_err(m): print(f"❌ {m}")
    def print_info(m): print(f"ℹ️ {m}")
finally:
    if str(ROOT / "tools") in sys.path: sys.path.pop(0)

def _get_framework_root_default() -> Path:
    """Raíz por defecto: carpeta real donde reside este tasks.py (no el cwd)."""
    return Path(__file__).resolve().parent

def _validate_framework_root(root: Path) -> tuple[bool, list[str]]:
    """Verifica que en 'root' existan los artefactos mínimos del framework."""
    errors = []
    for fname in REQUIRED_FILES:
        if not (root / fname).exists():
            errors.append(f"Falta archivo requerido: {fname}")
    for dname in REQUIRED_DIRS:
        if not (root / dname).exists():
            errors.append(f"Falta carpeta requerida: {dname}/")
    return (len(errors) == 0, errors)

def _prompt_for_root(missing_msg: str, suggested: Path | None) -> Path | None:
    """Pide al usuario que indique la raíz del framework cuando la detección falla."""
    if not sys.stdin.isatty():
        print("⚠️ Entorno no interactivo, no se puede solicitar ruta. Cambiando a modo MANUAL.")
        return None

    print("\n" + missing_msg)
    if suggested:
        print(f"Sugerido (detecto por __file__): {suggested}")

    try:
        user_input = input("📁 Indica la ruta ABSOLUTA de la raíz del framework o deja vacío para cancelar: ").strip()
    except EOFError:
        user_input = ""

    if not user_input:
        return None

    p = Path(user_input).expanduser().resolve()
    ok, errors = _validate_framework_root(p)
    if not ok:
        print("❌ La ruta indicada no es válida:")
        for e in errors:
            print("   - " + e)
        return None
    return p

def _copy_framework_tools(src_root: Path, dst: Path) -> None:
    """Copia tasks.py, preflight.py, tools/ y asegura version.py en el proyecto dst."""
    tools_src = src_root / "tools"
    tools_dst = dst / "tools"
    tools_dst.mkdir(parents=True, exist_ok=True)

    # Copiar la carpeta tools/
    if tools_src.exists():
        for p in tools_src.rglob("*"):
            rel = p.relative_to(tools_src)
            target = tools_dst / rel
            if p.is_dir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(p, target)

    # Copiar archivos requeridos (tasks.py, preflight.py)
    for fname in REQUIRED_FILES:
        shutil.copy2(src_root / fname, dst / fname)

    # Copiar version.py si existe en la raíz del framework; si no, crear uno por defecto en destino
    src_version = src_root / "version.py"
    dst_version = dst / "version.py"
    if src_version.exists():
        shutil.copy2(src_version, dst_version)
    else:
        # Crear versión por defecto para evitar ModuleNotFoundError
        dst_version.write_text('__version__ = "5.2"\n', encoding="utf-8")

def _init_scaffold(base_dir: Path) -> None:
    """Crea estructura mínima de proyecto."""
    for d in ("src", "data", "output", "docs"):
        (base_dir / d).mkdir(parents=True, exist_ok=True)
    (base_dir / "src" / "__init__.py").touch(exist_ok=True)
    yml = base_dir / ".proyectos-llm.yml"
    if not yml.exists():
        yml.write_text(f"nombre: {base_dir.name}\nversion: 0.1.0\n", encoding="utf-8")

def _ensure_default_templates(templates_root: Path) -> None:
    """Garantiza la existencia de plantillas mínimas si no vienen con el framework."""
    templates_root.mkdir(parents=True, exist_ok=True)

    # --- launcher.bat.j2 (sin indentación en el contenido) ---
    launcher_tpl = templates_root / "launcher.bat.j2"
    if not launcher_tpl.exists():
        launcher_tpl.write_text(r"""@echo off
REM ============================================================================
REM Lanzador Portable del Proyecto LLM/FDL
REM Generado por fallback (FDL). Puedes personalizar esta plantilla.
REM ============================================================================
setlocal
cd /d "%~dp0"
set PROJECT_ROOT=%cd%

echo.
echo 🚀 Iniciando entorno de trabajo para <nombre_proyecto> ...
echo 📂 Carpeta actual: %PROJECT_ROOT%
echo.

REM --- Activar entorno virtual si existe ---
if exist "%PROJECT_ROOT%\.venv\Scripts\activate.bat" (
    call "%PROJECT_ROOT%\.venv\Scripts\activate.bat"
) else (
    echo ⚠️  No se encontró el entorno virtual (.venv). Se intentará continuar de todas formas.
)

REM --- Ejecutar el programa principal ---
if exist "%PROJECT_ROOT%\src\main.py" (
    echo ▶️ Ejecutando src\main.py ...
    python "%PROJECT_ROOT%\src\main.py"
) else (
    echo ❌ No se encontró src\main.py. Verifica la estructura del proyecto.
    pause
    exit /b 1
)

echo.
echo ✅ Ejecución finalizada.
pause
endlocal
""", encoding="utf-8")

    # --- pyInstaller_project.spec.j2 (bien alineado a nivel de función) ---
    spec_tpl = templates_root / "pyInstaller_project.spec.j2"
    if not spec_tpl.exists():
        spec_tpl.write_text(r"""# PyInstaller SPEC para <nombre_proyecto> (FDL fallback)
# - Incluye src/main.py como entrypoint
# - Empaqueta el XSD (si existe) junto al ejecutable en runtime
# - Añade hiddenimports típicos (tkinter, lxml.etree)

import sys
import os
from pathlib import Path
from PyInstaller.utils.hooks import collect_submodules

project_root = Path(__file__).resolve().parent.parent  # .../tools/templates -> raíz
main_script = project_root / "src" / "main.py"

# Datos (XSD). Si no existe, no rompe el build.
xsd_src = project_root / "src" / "pain.008.001.02.xsd"
datas = []
if xsd_src.exists():
    # Copiar al mismo directorio de ejecución (.)
    datas.append((str(xsd_src), "."))

hiddenimports = ["tkinter", "lxml.etree"] + collect_submodules("tkinter")

block_cipher = None

a = Analysis(
    [str(main_script)],
    pathex=[str(project_root)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    noarchive=False
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="<nombre_proyecto>",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,   # Si prefieres sin consola, cambia a False
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    name="<nombre_proyecto>"
)
""", encoding="utf-8")


def create_project(
    project_name: str, 
    mode: str = "auto", 
    user_root: str | None = None, 
    create_venv: bool = False,
    create_csp: bool = False
) -> None:
    """Crea la carpeta del proyecto y gestiona la copia de herramientas."""
    base_dir = Path.cwd() / project_name
    if base_dir.exists():
        print(f"❌ La carpeta '{project_name}' ya existe. Elige otro nombre.", file=sys.stderr)
        sys.exit(1)
    base_dir.mkdir(parents=True)
    _init_scaffold(base_dir)

    # --- Creación del entorno virtual si se solicita ---
    if create_venv:
        print_info(f"Creando entorno virtual en ./{project_name}/.venv/ ...")
        try:
            subprocess.run([sys.executable, "-m", "venv", str(base_dir / ".venv")], check=True, capture_output=True)
            print_ok("Entorno virtual creado correctamente.")
        except subprocess.CalledProcessError as e:
            print_err(f"Fallo al crear el entorno virtual: {e.stderr.decode('utf-8', 'ignore') if getattr(e, 'stderr', None) else str(e)}")
            sys.exit(1)
        except FileNotFoundError:
            print_err("Error: comando 'python -m venv' no encontrado. ¿Está Python instalado correctamente?")
            sys.exit(1)

    # --- Copia de artefactos CSP si se solicita ---
    if create_csp:
        print_info("Configurando proyecto para Modo Estructurado (CSP)...")
        src_root = Path(user_root).resolve() if user_root else _get_framework_root_default()

        # 1) Copiar carpeta schemas/ completa si existe en la raíz del framework
        src_schemas = src_root / "schemas"
        dst_schemas = base_dir / "schemas"
        if src_schemas.exists() and src_schemas.is_dir():
            try:
                shutil.copytree(src_schemas, dst_schemas)
                print_ok("Carpeta 'schemas/' con los esquemas de validación copiada.")
            except FileExistsError:
                print_warn("La carpeta destino 'schemas/' ya existe; se omite la copia completa.")
        else:
            # 2) Si no hay carpeta, intentar copiar archivos sueltos schema_*.json desde la raíz
            copied_any = False
            dst_schemas.mkdir(parents=True, exist_ok=True)
            for schema_file in ("schema_plan.json", "schema_architecture.json"):
                src_schema = src_root / schema_file
                if src_schema.exists():
                    shutil.copy2(src_schema, dst_schemas / schema_file)
                    copied_any = True
                    print_ok(f"Esquema '{schema_file}' copiado a 'schemas/'.")
            if not copied_any:
                print_warn("No se encontró 'schemas/' ni archivos 'schema_*.json' en la raíz del framework.")

        # 3) Copiar plantillas de ejemplo si existen (renombradas a archivos destino)
        samples = [("sample_plan.yml", "plan.yml"), ("sample_architecture.yml", "architecture.yml")]
        for sample_name, out_name in samples:
            src_sample = src_root / sample_name
            if src_sample.exists():
                shutil.copy2(src_sample, base_dir / out_name)
                print_ok(f"Plantilla '{sample_name}' copiada como '{out_name}'.")
            else:
                print_warn(f"No se encontró la plantilla opcional '{sample_name}' en la raíz del framework.")

        print_warn("Para activar la validación CSP (G14/G15) instala: pip install pyyaml jsonschema")

    if mode == "manual":
        msg = textwrap.dedent(f"""
        🧩 MODO MANUAL ACTIVADO
        Copia ahora, manualmente, los siguientes elementos a: {project_name}/
          • tasks.py
          • preflight.py
          • carpeta tools/
        Luego ejecuta:
          cd {project_name}
          python tasks.py preflight
        """).strip("\n")
        print(msg)
        return

    src_root = Path(user_root).resolve() if user_root else _get_framework_root_default()
    ok, errors = _validate_framework_root(src_root)
    if not ok:
        print(f"⚠️ No se hallaron todos los artefactos del framework en la ruta detectada:\n   {src_root}")
        for e in errors:
            print(f"   - {e}")
        candidate = _prompt_for_root("No se pudo verificar la raíz del framework.", suggested=_get_framework_root_default())
        if candidate is None:
            print(textwrap.dedent(f"""
            🔁 Cambiando a MODO MANUAL
            Copia manualmente a: {project_name}/
              • tasks.py, preflight.py, carpeta tools/
            Luego ejecuta:
              cd {project_name}
              python tasks.py preflight
            Sugerencia: en entornos no interactivos usa --root /ruta/a/la/raiz
            """).strip("\n"))
            return
        src_root = candidate

    print(f"⚙️ MODO AUTO: copiando herramientas desde {src_root} ...")
    _copy_framework_tools(src_root, base_dir)
    print(textwrap.dedent(f"""
    ✅ Proyecto creado: {project_name}
    Pasos siguientes:
      cd {project_name}
      python tasks.py preflight
    """).strip("\n"))

# --- ✅ CORRECCIÓN: Añadida la función auxiliar que faltaba ---
def _read_last_preflight():
    """Devuelve el dict del último preflight si existe; si no, None."""
    p = ROOT / "output" / ".last_preflight.json"
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None

def _read_project_name() -> str:
    """
    Lee 'nombre_proyecto' de .proyectos-LLM.yml; si falta, usa el nombre de la carpeta raíz.
    """
    yml_candidates = [ROOT / ".proyectos-LLM.yml", ROOT / ".proyectos-llm.yml", ROOT / "proyectos-llm.yml.txt"]
    yml_path = next((p for p in yml_candidates if p.exists()), None)
    if yaml and yml_path:
        try:
            data = yaml.safe_load(yml_path.read_text(encoding="utf-8")) or {}
            name = data.get("nombre_proyecto") or data.get("project_name")
            if isinstance(name, str) and name.strip():
                return name.strip()
        except Exception:
            pass
    return ROOT.name  # fallback


def _render_template_jinja_like(template_text: str, variables: dict) -> str:
    """
    Render mínimo: reemplaza tokens <nombre_proyecto> sin Jinja2.
    """
    out = template_text
    for k, v in variables.items():
        out = out.replace(f"<{k}>", str(v))
    return out


def run():
    """Ejecuta el script principal del proyecto (src/main.py)."""
    main_script = SRC / 'main.py'
    print_info(f"{ICONS.get('play', '▶️')} Ejecutando {main_script.relative_to(ROOT)}...")
    if main_script.exists():
        subprocess.run([sys.executable, str(main_script)], check=False)
    else:
        print_err(f"Error: No se encontró el script principal en {main_script}"); sys.exit(1)

def test():
    """Ejecuta las pruebas con pytest."""
    print_info(f"{ICONS.get('test', '🧪')} Ejecutando pruebas (pytest)...")
    subprocess.run([sys.executable, "-m", "pytest"], check=False)

def preflight():
    """Ejecuta el validador de calidad del proyecto."""
    print_info(f"{ICONS.get('plane', '✈️')} Ejecutando preflight...")

    # --- Detectar modo pedagógico (--nivel novato|normal) ---
    extra_args = sys.argv[2:] if len(sys.argv) > 2 else []
    if "--fix" in extra_args:
        print_warn("   MODO AUTOCORRECCIÓN ACTIVADO (--fix)")

    nivel = None
    if "--nivel" in extra_args:
        try:
            i = extra_args.index("--nivel")
            nivel = extra_args[i + 1] if i + 1 < len(extra_args) else None
        except Exception:
            nivel = None

    # --- Script a invocar según el modo ---
    if nivel is not None:
        # wrapper pedagógico (no sustituye al preflight real)
        wrapper = ROOT / "tools" / "preflight_novato_wrapper.py"
        if not wrapper.exists():
            print_err(f"Error: No se encontró el wrapper pedagógico en {wrapper}")
            sys.exit(1)
        command = [sys.executable, str(wrapper), "--nivel", nivel]
    else:
        # preflight “clásico”
        pre_script = ROOT / "preflight.py"
        if not pre_script.exists():
            print_err(f"Error: No se encontró el script de validación en {pre_script}")
            sys.exit(1)
        command = [sys.executable, str(pre_script)]
        if extra_args:
            command.extend(extra_args)
            if any(arg != "--fix" for arg in extra_args):
                 print_info(f"   (Modo especial activado con argumentos: {' '.join(extra_args)})")

    # --- ✅ MEJORA: Leer el estado del contador ANTES de la ejecución ---
    counter_file = ROOT / "output" / ".patch_counter.json"
    initial_count = 0
    if counter_file.exists():
        try:
            data = json.loads(counter_file.read_text(encoding="utf-8"))
            initial_count = data.get("patches_since_last_ok", 0)
        except Exception:
            pass

    # --- Ejecutar ---
    result = subprocess.run(command)

    # --- ✅ MEJORA: Lógica de reporte del contador POST-ejecución (solo en modo clásico sin args) ---
    # Nota: si veníamos por wrapper (nivel!=None) no forzamos este bloque “bonito”.
    if nivel is None and not extra_args:
        final_count = 0
        if counter_file.exists():
            try:
                data = json.loads(counter_file.read_text(encoding="utf-8"))
                final_count = data.get("patches_since_last_ok", 0)
            except Exception:
                pass

        if final_count == 0 and initial_count > 0:
            print_ok(f"\n📊 Contador de patches ({initial_count}) reseteado tras un preflight exitoso.")
        elif final_count > 0:
            print_info(f"\n📊 Patches aplicados desde el último preflight OK: {final_count}/3")
            if final_count >= 3:
                print_warn("   ⚠️ LÍMITE ALCANZADO: Se requiere un checkpoint de calidad antes de añadir más cambios.")

        if result.returncode != 0:
            print_err("\nPREFLIGHT FALLÓ.")
        else:
            if not (final_count == 0 and initial_count > 0):
                print_ok("\nPreflight completado con éxito.")

def setup():
    """Instala las dependencias desde requirements.txt."""
    print_info(f"{ICONS.get('rocket', '🚀')} Instalando dependencias...")
    req_path = ROOT / "requirements.txt"
    if req_path.exists():
        try:
            subprocess.run([sys.executable, "-m", "pip", "install", "-r", str(req_path)], check=True)
            print_ok("Dependencias instaladas.")
        except subprocess.CalledProcessError:
            print_err("Error al instalar las dependencias."); sys.exit(1)
    else:
        print_warn("No se encontró requirements.txt. Saltando instalación.")

def lint():
    """Ejecuta el linter de código (ruff)."""
    print_info(f"{ICONS.get('search', '🔍')} Ejecutando linter (ruff)...")
    try: subprocess.run([sys.executable, "-m", "ruff", "check", str(SRC)], check=False)
    except FileNotFoundError: print_warn("Comando 'ruff' no encontrado. (pip install ruff)")

def fmt():
    """Formatea el código del proyecto (ruff format)."""
    print_info(f"{ICONS.get('paint', '🎨')} Formateando código (ruff)...")
    try: subprocess.run([sys.executable, "-m", "ruff", "format", str(SRC)], check=False)
    except FileNotFoundError: print_warn("Comando 'ruff' no encontrado. (pip install ruff)")

def debug():
    """Genera un reporte completo del estado del proyecto para el LLM."""
    print(f"\n{ICONS.get('debug', '🐞')} REPORTE DE DIAGNÓSTICO - v{__version__}")
    print("=" * 60)
    
    candidates = [
        ROOT / ".proyectos-LLM.yml",
        ROOT / ".proyectos-llm.yml",
        ROOT / "proyectos-llm.yml.txt",
    ]
    yml_path = next((p for p in candidates if p.exists()), None)
    if yml_path:
        content = yml_path.read_text(encoding="utf-8", errors="ignore")
        nombre = (re.search(r'nombre_proyecto:\s*"?([^"\n]+)"?', content) or [None, 'N/A'])[1]
        print_info(f"Proyecto: {nombre}")
    else:
        print_warn("Archivo de configuración (.proyectos-llm.yml) NO ENCONTRADO.")

    report = _read_last_preflight()
    if report:
        ts = datetime.fromtimestamp(report["timestamp"]).strftime("%Y-%m-%d %H:%M:%S")
        print_info(f"Último preflight: {ts}")
        failed = report.get("gates_failed", [])
        if failed:
            print_err(f"   - Gates FALLIDOS: {', '.join(failed)}")
        else:
            print_ok("   - Resultado: Todos los gates pasaron.")
    else:
        print_warn("No se han encontrado reportes de preflight.")

    if (ROOT / ".git").exists():
        try:
            status = subprocess.run(
                ["git", "status", "--porcelain"], capture_output=True, text=True
            ).stdout
            if status:
                print_warn("   - Estado Git: Hay cambios pendientes de commit.")
            else:
                print_ok("   - Estado Git: Repositorio limpio.")
        except Exception:
            print_warn("   - No se pudo verificar el estado de Git.")
    
    print("\n" + "=" * 60)
    print_info("Sugerencia: Pega este reporte completo al LLM cuando pidas ayuda.")

def status_page():
    """Genera output/status.html con el estado visual del proyecto."""
    OUTPUT.mkdir(parents=True, exist_ok=True)

    project_name = ROOT.name
    # Intentar leer nombre_proyecto desde .proyectos-LLM.yml
    try:
        import yaml
        yml_candidates = [
            ROOT / ".proyectos-LLM.yml",
            ROOT / ".proyectos-llm.yml",
            ROOT / "proyectos-llm.yml.txt",
        ]
        yml_path = next((p for p in yml_candidates if p.exists()), None)
        if yml_path:
            data = yaml.safe_load(yml_path.read_text(encoding="utf-8")) or {}
            project_name = data.get("nombre_proyecto") or data.get("project_name") or project_name
    except Exception:
        pass

    # Último preflight
    last_preflight = "N/A"
    preflight_ok = False
    report_path = OUTPUT / ".last_preflight.json"
    if report_path.exists():
        try:
            data = json.loads(report_path.read_text(encoding="utf-8"))
            ts = datetime.fromtimestamp(data.get("timestamp", 0)).strftime("%Y-%m-%d %H:%M:%S")
            gates_failed = data.get("gates_failed", [])
            preflight_ok = not gates_failed
            last_preflight = f"{'PASS' if preflight_ok else 'FAIL'} — {ts}"
        except Exception:
            last_preflight = "ERROR leyendo reporte"

    # Contador de patches
    patch_counter = 0
    counter_path = OUTPUT / ".patch_counter.json"
    if counter_path.exists():
        try:
            cdata = json.loads(counter_path.read_text(encoding="utf-8"))
            patch_counter = int(cdata.get("patches_since_last_ok", 0))
        except Exception:
            patch_counter = 0

    # Milestone actual (primera línea con [ ] en PLAN.md)
    milestone = "N/D"
    plan_path = ROOT / "PLAN.md"
    if plan_path.exists():
        try:
            for line in plan_path.read_text(encoding="utf-8").splitlines():
                if "- [ ]" in line or "- [x]" in line.lower():
                    milestone = line.strip()
                    break
        except Exception:
            pass

    # HTML generado
    html = f"""<!DOCTYPE html>
<html lang='es'>
<head>
<meta charset='utf-8'/>
<title>Estado del Proyecto — {project_name}</title>
<style>
body {{font-family: Inter, Arial; margin:24px; color:#0f172a;}}
.card {{max-width:900px;margin:0 auto;padding:24px;border:1px solid #e2e8f0;
       border-radius:16px;box-shadow:0 4px 14px rgba(0,0,0,.08);}}
h1 {{margin:0;font-size:26px;}}
.kpi {{font-size:28px;font-weight:700;}}
.bar-wrap{{height:10px;background:#e2e8f0;border-radius:999px;overflow:hidden;}}
.bar{{height:100%;width:{min(patch_counter*33,100)}%;background:{'#16a34a' if patch_counter==0 else '#f59e0b'};}}
.chip{{padding:3px 10px;border-radius:999px;font-weight:600;font-size:12px;display:inline-block;}}
.chip.pass{{background:#dcfce7;color:#166534;}}
.chip.fail{{background:#fee2e2;color:#991b1b;}}
</style>
</head>
<body>
<div class='card'>
<h1>{project_name}</h1>
<p><b>Último preflight:</b> {last_preflight} 
<span class='chip {"pass" if preflight_ok else "fail"}'>{'PASS' if preflight_ok else 'FAIL'}</span></p>
<p><b>Parches desde último PASS:</b> {patch_counter}/3</p>
<div class='bar-wrap'><div class='bar'></div></div>
<p><b>Hito actual:</b> {milestone}</p>
<p style='color:#94a3b8;font-size:12px;'>Framework Desarrollador LLM (FDL)v{__version__}</p>
</div>
</body>
</html>"""

    out = OUTPUT / "status.html"
    out.write_text(html, encoding="utf-8")
    print_ok(f"Página de estado generada: {out}")

def patch_applied():
    """Registra que el usuario aplicó un patch manualmente."""
    counter_file = ROOT / "output" / ".patch_counter.json"
    current = 0
    if counter_file.exists():
        try:
            data = json.loads(counter_file.read_text(encoding="utf-8"))
            current = data.get("patches_since_last_ok", 0)
        except Exception: pass
    
    new_count = current + 1
    data = {
        "patches_since_last_ok": new_count,
        "last_patch_timestamp": _utcnow_z()
    }
    counter_file.write_text(json.dumps(data, indent=2), encoding="utf-8")
    
    print_ok(f"✅ Patch registrado. Total de patches desde el último preflight OK: {new_count}/3")
    
    if new_count >= 3:
        print_warn("\n⚠️ LÍMITE ALCANZADO: Checkpoint de calidad requerido.")
        print("   Ejecuta: python tasks.py preflight")

def sync_status():
    """Genera un estado de sesión (anchor point) en output/.session_state.json."""
    script = ROOT / "tools" / "session_state_update.py" 
    if not script.exists():
        print_err(f"Error: No se encontró la utilidad en {script}")
        print_info("Crea el archivo con el contenido propuesto (v5.2 alpha) y vuelve a intentarlo.")
        sys.exit(1)
    subprocess.run([sys.executable, str(script)], check=False)

def diff_context():
    """Ejecuta la herramienta de contexto de resincronización."""
    print_info(f"{ICONS.get('search', '🔍')} Generando contexto de resincronización...")
    script_path = ROOT / "tools" / "diff_context_tool.py"
    
    if not script_path.exists():
        print_err(f"Error: La herramienta 'diff_context_tool.py' no se encontró en 'tools/'")
        sys.exit(1)
        
    # Pasamos los argumentos adicionales (nombre de archivo, --lines) al script
    command_args = sys.argv[2:]
    if not command_args:
        print_err("Error: Debes especificar el archivo. Uso: python tasks.py diff-context <archivo>")
        sys.exit(1)

    subprocess.run([sys.executable, str(script_path)] + command_args, check=False)

def generate_launcher():
    """Genera <nombre_proyecto><ext> en la raíz usando tools/templates/launcher.bat.j2 (Windows-first)."""
    project = _read_project_name()
    tpl = (TEMPLATES_DIR / "launcher.bat.j2")  # Plantilla Windows; en Linux/Mac se puede agregar .sh si se desea

    if not tpl.exists():
        print_warn(f"No se encontró la plantilla: {tpl}. Generando fallback…")
        _ensure_default_templates(TEMPLATES_DIR)

    if not tpl.exists():
        print_err(f"No se pudo crear la plantilla: {tpl}")
        sys.exit(1)

    content = tpl.read_text(encoding="utf-8")
    rendered = _render_template_jinja_like(content, {"nombre_proyecto": project})

    out_launcher = ROOT / f"{project}{LAUNCHER_EXT}"
    out_launcher.write_text(rendered, encoding="utf-8")
    print_ok(f"Lanzador generado (Windows-first): {out_launcher}")

def generate_spec():
    """Genera build/<nombre_proyecto>.spec desde tools/templates/pyInstaller_project.spec.j2 (con fallback)."""
    project = _read_project_name()
    tpl = (TEMPLATES_DIR / "pyInstaller_project.spec.j2")

    if not tpl.exists():
        print_warn(f"No se encontró la plantilla: {tpl}. Generando fallback…")
        _ensure_default_templates(TEMPLATES_DIR)

    if not tpl.exists():
        print_err(f"No se pudo crear la plantilla: {tpl}")
        sys.exit(1)

    content = tpl.read_text(encoding="utf-8")
    rendered = _render_template_jinja_like(content, {"nombre_proyecto": project})

    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    out_spec = BUILD_DIR / f"{project}.spec"
    out_spec.write_text(rendered, encoding="utf-8")
    print_ok(f"SPEC generado: {out_spec}")


def build_exe():
    """Compila dist/<nombre_proyecto>.exe usando pyInstaller y el SPEC generado."""
    project = _read_project_name()
    spec_path = BUILD_DIR / f"{project}.spec"
    if not spec_path.exists():
        print_info("SPEC no existe, generándolo...")
        generate_spec()

    # Verificar pyInstaller
    try:
        subprocess.run([sys.executable, "-m", "PyInstaller", "--version"],
                    check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except Exception:
        print_err("PyInstaller no está instalado. Ejecuta: pip install pyinstaller")
        sys.exit(1)

    print_info(f"Ejecutando pyInstaller con: {spec_path}")
    rc = subprocess.call([sys.executable, "-m", "PyInstaller", str(spec_path)])
    if rc != 0:
        print_err("Falló pyInstaller"); sys.exit(rc)
    print_ok(f"Ejecutable generado en dist/{project}.exe")

def verify_artifact():
    """Verifica integridad documental del framework (docs/ ↔ plan.yml) usando verify_artifact.py.
    
    Uso básico:
      python tasks.py verify-artifact
    Flags pass-through:
      --target docs --plan plan.yml --from-plan --strict --json --print-manifest --report manifest.json
    """
    script = ROOT / "verify_artifact.py"
    if not script.exists():
        print_err(f"No se encontró el verificador: {script}")
        print_info("Asegúrate de haber creado/actualizado verify_artifact.py (v5.2+).")
        sys.exit(1)

    # Passthrough de argumentos adicionales
    extra = sys.argv[2:] if len(sys.argv) > 2 else []
    # Defaults razonables si el usuario no especifica target/plan
    has_target = any(arg == "--target" or arg.startswith("--target=") for arg in extra)
    has_plan = any(arg == "--plan" or arg.startswith("--plan=") for arg in extra)

    cmd = [sys.executable, str(script)]
    if not has_target:
        cmd += ["--target", "docs"]
    if not has_plan:
        cmd += ["--plan", "plan.yml"]
    cmd += extra

    print_info(f"{ICONS.get('search', '🔍')} Verificando artefactos…")
    rc = subprocess.call(cmd)
    if rc == 0:
        print_ok("Verificación de artefactos completada.")
    else:
        print_warn(f"Verificador finalizó con código {rc}.")

def finalize():
    """Crea backup y limpia artefactos de desarrollo para distribución."""
    import shutil
    import zipfile
    from datetime import datetime

    # Flags simples
    extra = sys.argv[2:] if len(sys.argv) > 2 else []
    assume_yes = "--yes" in extra
    keep_docs = "--keep-docs" in extra
    keep_git = "--keep-git" in extra

    project = _read_project_name()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    backups_dir = OUTPUT / "backups"
    backups_dir.mkdir(parents=True, exist_ok=True)

    # 1) Backup ZIP completo
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_zip = backups_dir / f"{project}_final_backup_{ts}.zip"
    print_info(f"Creando backup: {backup_zip}")
    with zipfile.ZipFile(backup_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in ROOT.rglob("*"):
            # Evitar incluir archivos de lock temporales del propio zip
            if p.is_file() and not str(p).startswith(str(backup_zip)):
                zf.write(p, p.relative_to(ROOT))
    print_ok("Backup completado.")

    # 2) Plan de limpieza
    would_remove = [
        "tools", "preflight.py", "verify_artifact.py",
        "build", "output", ".pytest_cache", "__pycache__",
        "tests", "schemas", "plan.yml", "architecture.yml",
    ]

    # Opcionales según flags
    if not keep_docs:
        would_remove += ["docs"]
    if not keep_git:
        would_remove += [".git"]

    # Siempre intentamos mantener el backup recién creado
    # y dist/ (con el .exe) + el launcher .bat
    # Nota: no añadimos dist ni el .bat a la lista de borrado.

    # 3) Confirmación
    print_info("Elementos que se eliminarán del proyecto:")
    for item in would_remove:
        print(f"   - {item}")
    print("   - tasks.py (al final del proceso)")

    if not assume_yes:
        resp = input("\n¿Continuar? (yes/no) ").strip().lower()
        if resp not in ("y", "yes", "s", "si", "sí"):
            print_warn("Limpieza cancelada por el usuario.")
            return

    # 4) Generar un cleanup.bat que borra y luego se autoelimina
    cleanup_bat = ROOT / "_cleanup_finalize.bat"
    lines = [
        "@echo off",
        "setlocal",
        "cd /d \"%~dp0\"",
        "",
        "echo Iniciando limpieza de artefactos de desarrollo...",
        "REM Espera breve para liberar posibles locks",
        "ping 127.0.0.1 -n 2 > nul",
        "",
    ]

    # Para cada ítem, genera el comando correcto
    for item in would_remove:
        # No borrar el backup recién creado
        if item == "output":
            # Borra output/ salvo backups/
            lines += [
                "if exist output (",
                "  for /d %%D in (output\\*) do (",
                "    if /I not \"%%~nxD\"==\"backups\" (",
                "      rmdir /s /q \"%%D\"",
                "    )",
                "  )",
                "  for %%F in (output\\*) do (",
                "    del /q \"%%F\"",
                "  )",
                ")"
            ]
        elif item in (".pytest_cache", "__pycache__", ".git", "tools", "build", "tests", "schemas", "docs"):
            lines.append(f"if exist \"{item}\" rmdir /s /q \"{item}\"")
        else:
            lines.append(f"if exist \"{item}\" del /q \"{item}\"")

    # Borrar tasks.py (al final)
    lines += [
        "REM Borrar tasks.py al final",
        "if exist \"tasks.py\" del /q \"tasks.py\"",
        "",
        "echo Limpieza completada.",
        "endlocal",
        "REM Auto-borrado del propio .bat",
        "del \"%~f0\"",
    ]

    cleanup_bat.write_text("\n".join(lines), encoding="utf-8")
    print_info(f"Ejecutando limpieza con {cleanup_bat.name} ...")

    # 5) Ejecutar el .bat y salir
    # Nota: usamos 'cmd /c' para que continúe incluso si este proceso termina
    try:
        subprocess.Popen(["cmd", "/c", str(cleanup_bat)], cwd=str(ROOT))
        print_ok("Proceso de limpieza lanzado. (Este archivo se eliminará en breve)")
    except Exception as e:
        print_err(f"No se pudo ejecutar el limpiador: {e}")
        print_warn(f"Puedes ejecutarlo manualmente: {cleanup_bat}")

    # 5) Ejecutar el .bat y salir
    # Nota: usamos 'cmd /c' para que continúe incluso si este proceso termina
    try:
        subprocess.Popen(["cmd", "/c", str(cleanup_bat)], cwd=str(ROOT))
        print_ok("Proceso de limpieza lanzado. (Este archivo se eliminará en breve)")
    except Exception as e:
        print_err(f"No se pudo ejecutar el limpiador: {e}")
        print_warn(f"Puedes ejecutarlo manualmente: {cleanup_bat}")

def validate_docs():
    """Ejecuta el validador de consistencia de la documentación del framework."""
    script = ROOT / "tools" / "doc_validator.py"
    if not script.exists():
        print_err(f"No se encontró el validador de documentos en: {script}")
        sys.exit(1)
    
    # Pasar todos los argumentos después de 'validate-docs' al script
    extra_args = sys.argv[2:] if len(sys.argv) > 2 else ["--check"]
    
    print_info(f"{ICONS.get('search', '🔍')} Ejecutando validador de documentación...")
    rc = subprocess.call([sys.executable, str(script)] + extra_args)
    
    if rc == 0:
        print_ok("La validación de documentos se completó con éxito.")
    else:
        print_warn(f"El validador de documentos finalizó con código de error {rc}.")

# --- Mapeo y ejecución de comandos ---
COMMANDS = {
    "run": (run, "Ejecuta el programa principal."),
    "preflight": (preflight, "Valida la calidad y estructura del proyecto."),
    "test": (test, "Ejecuta las pruebas automáticas."),
    "setup": (setup, "Instala o actualiza las dependencias."),
    "lint": (lint, "Revisa el estilo del código."),
    "fmt": (fmt, "Formatea el código automáticamente."),
    "debug": (debug, "Genera un reporte de diagnóstico para el LLM."),
    "diff-context": (diff_context, "Genera contexto de resincronización. Uso: ... diff-context <archivo> [--lines X-Y]"),
    "patch-applied": (patch_applied, "Registra que un parche ha sido aplicado."),
    "sync-status": (sync_status, "Genera anchor de estado en output/.session_state.json."),
    "generate-launcher": (generate_launcher, "Genera <nombre_proyecto>.bat en la raíz del proyecto."),
    "generate-spec": (generate_spec, "Genera build/<nombre_proyecto>.spec (pyInstaller)."),
    "build-exe": (build_exe, "Compila dist/<nombre_proyecto>.exe usando pyInstaller."),
    "status-page": (status_page, "Genera output/status.html con el estado visual del proyecto."),
    "verify-artifact": (verify_artifact, "Verifica la integridad documental (docs ↔ plan.yml)."),
     "validate-docs": (validate_docs, "Valida la consistencia de la documentación del framework (--check, --sync)."),
    "finalize": (finalize, "Backup y limpieza de artefactos de desarrollo para distribución."),
}

def print_help(parser):
    """Imprime el mensaje de ayuda mejorado."""
    print("="*60); print(f"🚀 Panel de Control - Framework desarrollo LLM (FDL) v{__version__}"); print("="*60)
    parser.print_help()
    print("\n💡 Consejo: Si algo falla, ejecuta 'python tasks.py debug' y pega la salida al LLM.")
    print("="*60)

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=f"Panel de Control - FDL v{__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True, help="Comando a ejecutar")

    # Registrar comandos simples
    for cmd, (_, doc) in COMMANDS.items():
        subparsers.add_parser(cmd, help=doc)

    # === FDL v5.2 :: ARGPARSE SUBCOMMAND 'new' (con --auto/--manual y --root) ===
    new_parser = subparsers.add_parser("new", help="Crear un nuevo proyecto (copia automática o manual de herramientas)")
    mx = new_parser.add_mutually_exclusive_group()
    mx.add_argument("--auto", action="store_true", help="Copiar herramientas automáticamente (por defecto)")
    mx.add_argument("--manual", action="store_true", help="El usuario copiará herramientas manualmente")
    new_parser.add_argument("--root", help="Ruta explícita a la raíz del framework (CI/no interactivo)")
    new_parser.add_argument("--venv", action="store_true", help="Crear automáticamente un entorno virtual (.venv/).")
    new_parser.add_argument("--csp", action="store_true", help="Configurar Modo Estructurado: copia schemas/ (o schema_*.json) y genera plan.yml/architecture.yml si hay plantillas.")
    new_parser.add_argument("project_name", help="Nombre de la carpeta/proyecto a crear")

    # === /FDL ARGPARSE 'new' ===

    args, unknown = parser.parse_known_args()

    # --- Dispatch ---
    if args.command == "new":
        mode = "manual" if getattr(args, "manual", False) else "auto"
        create_project(
            args.project_name, 
            mode, 
            getattr(args, "root", None), 
            getattr(args, "venv", False),
            getattr(args, "csp", False)
        )
    elif args.command in COMMANDS:
        # Re-inyectar argumentos desconocidos para comandos como 'preflight'
        sys.argv = [sys.argv[0], args.command] + unknown
        func, _ = COMMANDS[args.command]
        func()
    else:
        print_help(parser)
# 🚀 Guía de Inicio Rápido — Framework Desarrollo LLM (FDL v5.2)

> **Versión:** 5.2  
> **Propósito:** Guía de inicio para configurar tu entorno, crear tu primer proyecto y entender el ciclo de trabajo con el LLM Programador.

---

## 1️⃣ Configuración del Entorno

### Requisitos Previos
* **Python 3.10+** instalado y accesible desde la terminal (`python --version`).
* **Git** (recomendado para control de versiones).
* El repositorio del **Framework FDL** clonado o descargado en tu máquina.

---

### 💻 Entorno Recomendado (Windows-first)

El framework FDL v5.2 está **optimizado para Windows 10/11** con soporte PowerShell 7+.

| Herramienta | Recomendación | Propósito |
|--------------|----------------|------------|
| 🧩 **VS Code** | [Descargar Visual Studio Code](https://code.visualstudio.com/) | Editor principal |
| 🧠 **PowerShell 7+ (pwsh)** | [Instalar PowerShell](https://learn.microsoft.com/en-us/powershell/scripting/install/installing-powershell) | Shell recomendada para comandos `tasks.py` |
| 🧱 **Windows Terminal** | [Instalar desde Microsoft Store](https://aka.ms/terminal) | Terminal moderna y tabulada |
| 🔍 **Ruff + YAML** | Extensiones VSCode | Linter y soporte para `plan.yml`, `architecture.yml` |

> ⚠️ **Importante:**  
> Evita usar `cmd.exe` o Git Bash para las tareas del framework.  
> PowerShell 7+ es la terminal oficialmente soportada.

---

### Configuración Sugerida (`.vscode/settings.json`)

Crea una carpeta `.vscode` en la raíz de tu proyecto y dentro un archivo `settings.json` con este contenido:

```json
{
  "python.formatting.provider": "none",
  "[python]": {
    "editor.defaultFormatter": "charliermarsh.ruff",
    "editor.formatOnSave": true
  },
  "files.exclude": {
    "**/__pycache__": true,
    "**/.pytest_cache": true,
    "**/.venv": true
  }
}
```

---

## 2️⃣ Tu Primer Proyecto: Flujo Guiado por la FSM

El framework te guía a través de una Máquina de Estados Finitos (FSM).  
Tu rol es ejecutar los comandos que el LLM te proporcione en orden.

### Paso 1: Crear el Proyecto (Comando `new`)

Desde la carpeta raíz del framework, ejecuta:

```bash
python tasks.py new mi_primer_proyecto --venv
```

Crea una carpeta `mi_primer_proyecto/`, copia las herramientas del framework y prepara un entorno virtual `.venv/`.

> 💡 Si el proyecto requiere estructura compleja (varias APIs, DB, o reportes), el LLM te recomendará usar:
> ```bash
> python tasks.py new mi_proyecto --venv --csp
> ```
> para activar el **Modo Estructurado (CSP)**.

---

### Paso 2: Iniciar la Interacción (Estados [S0] a [S3])
1. **Carga los Documentos:** entra en `mi_primer_proyecto/` y sube la documentación base al LLM.  
2. **Indica tu intención:** “Quiero iniciar un proyecto nuevo.”  
3. **Responde las 3 preguntas clave:** nombre, descripción y funcionalidad.  
4. **Confirma el scaffold:** el LLM mostrará la estructura propuesta (`[S2] SCAFFOLD_PREVIEW`).  
5. **Aplica los parches:** copia el contenido CREATE o MODIFY entregado y créalo localmente.

---

### Paso 3: La Primera Validación (Estado [S4])

Después de aplicar los parches, ejecuta:

```bash
python tasks.py preflight
```

Valida toda la estructura y dependencias.

- ✅ **Preflight OK:** el proyecto es válido y completo.  
- ❌ **Preflight FAIL:** copia el error (ej: `[G10]`) y pégalo al LLM para obtener el parche.

---

## 3️⃣ El Ciclo de Desarrollo Diario

1. Pides un cambio → “Agrega una función que lea el CSV.”  
2. El LLM entrega un patch MODIFY.  
3. Aplicas el parche y registras:
   ```bash
   python tasks.py patch-applied
   ```
4. Validamos juntos con:
   ```bash
   python tasks.py preflight
   ```

> 🔁 Este ciclo (patch → registro → preflight) se repite en todos los hitos del plan.

---

## 4️⃣ Comandos de Referencia Rápida

| Comando | Descripción |
|----------|--------------|
| `python tasks.py new <nombre> --venv` | Crea un proyecto nuevo con entorno virtual |
| `python tasks.py new <nombre> --venv --csp` | Crea un proyecto estructurado con esquemas CSP |
| `python tasks.py preflight` | Valida la calidad e integridad del proyecto |
| `python tasks.py preflight --fix` | Intenta autocorregir errores comunes |
| `python tasks.py patch-applied` | Registra que has aplicado un parche |
| `python tasks.py diff-context <archivo>` | Genera contexto para resincronización |
| `python tasks.py debug` | Genera reporte de diagnóstico completo |
| `python tasks.py generate-launcher` | Crea el archivo `.bat` para ejecutar el proyecto |
| `python tasks.py build-exe` | Empaqueta el proyecto como `.exe` (PyInstaller) |

---

## 5️⃣ Errores Comunes de Preflight (Gates)

| Gate | Problema Común | Solución Rápida |
|------|-----------------|----------------|
| [G2] | Falta `__init__.py` en una carpeta de `src/` | `python tasks.py preflight --fix` |
| [G8] | Ruta absoluta en el código (ej: `C:\...`) | Usa `pathlib` para rutas relativas |
| [G10] | Librería importada no declarada en `requirements.txt` | `python tasks.py preflight --fix` |
| [G13] | Nombre en `.proyectos-llm.yml` no coincide con carpeta | Renómbrala manualmente |
| [G14] | Faltan esquemas CSP (`schemas/`) | Usa `--csp` en `new` o copia desde raíz |
| [G15] | YAML inválido (`plan.yml` / `architecture.yml`) | Revisa indentación o usa `yamllint` |

---

## 6️⃣ Portabilidad y Entorno Windows-first

El framework detecta tu sistema operativo y adapta los comandos automáticamente:

| Sistema | Shell Recomendado | Activación de venv | Lanzador | Empaquetado |
|----------|------------------|--------------------|-----------|-------------|
| 🪟 Windows | PowerShell 7+ | `.\.venv\Scripts\Activate.ps1` | `.bat` | `pyInstaller` |
| 🐧 Linux/macOS | Bash/zsh | `source .venv/bin/activate` | `.sh` | `pyInstaller` |

> 🔗 Para detalles completos, consulta:  
> **[`PORTABILITY_GUIDE_WIN.md`](./PORTABILITY_GUIDE_WIN.md)**

---

## 7️⃣ Recursos de Referencia

| Documento | Propósito |
|------------|------------|
| `PORTABILITY_GUIDE_WIN.md` | Guía oficial de orquestación Windows-first |
| `LLM_README_PROGRAMADOR.md` | FSM, estados y comportamiento del LLM |
| `PATCH_STANDARD_PROGRAMADOR.md` | Estructura de parches |
| `COMMON_FIXES.md` | Soluciones rápidas a errores de preflight |
| `PROJECT_ISOLATION_PROTOCOL.md` | Aislamiento entre proyectos |
| `DECISION_TREE_VISUAL.md` | Árbol de decisión de la FSM |
| `QUICK_REF_PROGRAMADOR.md` | Hoja de referencia rápida (cheatsheet) |

---

**✅ Listo:**  
Si todo está configurado, ya puedes crear tu primer proyecto con:
```bash
python tasks.py new mi_proyecto --venv
```
y seguir el flujo FSM completo con soporte PowerShell nativo.

# Framework Desarrollo LLM (FDL) v5.2

Motor de validación y automatización para desarrollo asistido por IA mediante *vibe coding*.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)

---

## 🎯 ¿Qué es FDL?

Un sistema que convierte el desarrollo con LLMs en un proceso **predecible, auditable y automatizado**:

- ✅ **Validación automática** con `preflight` (17 gates de calidad)
- 🔄 **Ciclo estructurado** de patches atómicos
- 📊 **Control de progreso** con contador de cambios
- 🛡️ **Detección de errores** antes de que rompan el código

---

## 🚀 Instalación Rápida
```bash
# 1. Clonar el repositorio
git clone https://github.com/tu-usuario/FDL_Framework_desarrollo_llm_git.git
cd FDL_Framework_desarrollo_llm_git

# 2. Crear entorno virtual (recomendado)
python -m venv .venv
.\.venv\Scripts\Activate.ps1  # Windows PowerShell
# source .venv/bin/activate    # Linux/macOS

# 3. Instalar dependencias opcionales (para CSP)
pip install pyyaml jsonschema

# 4. Primera validación
python tasks.py preflight
```

**Resultado esperado:**
```
✅ [G0] preflight.py accesible
✅ [G1] Estructura base OK
✅ Preflight OK
```

---

## 📚 Documentación Completa

👉 **[Manual Interactivo (GPT Oficial)](https://chatgpt.com/g/g-68ed65b674108191aedbae2b0003ff9f-framework-desarrollo-llm-fdl)**

El GPT incluye:
- 📘 Guías paso a paso
- 🐛 Resolución de errores (G0–G17)
- 💡 Ejemplos de patches
- 🏗️ Modo estructurado (CSP)
- 📦 Empaquetado Windows (`.bat`, `.exe`)

> Para comandos básicos en este repo, lee `quickstart.md`.

---

## 🛠️ Comandos Esenciales

| Comando | Descripción |
|---------|-------------|
| `python tasks.py preflight` | Valida calidad e integridad del proyecto |
| `python tasks.py run` | Ejecuta el programa principal |
| `python tasks.py debug` | Genera reporte de diagnóstico |
| `python tasks.py patch-applied` | Registra que aplicaste un cambio |

Ver lista completa: `python tasks.py --help`

---

## 🧰 Estructura del Motor
```
FDL_Framework_desarrollo_llm_git/
├── tasks.py              # Panel de control (CLI)
├── preflight.py          # Motor de validación (G0–G17)
├── version.py            # Versión canónica ⚠️ CRÍTICO
├── tools/                # Herramientas auxiliares
│   ├── console.py
│   ├── diff_context_tool.py
│   ├── achievements.py
│   └── ...
└── schemas/              # Validadores CSP (solo si usas CSP)
    ├── schema_plan.json
    └── schema_architecture.json
```

### ⚠️ Archivos Obligatorios

| Archivo | Sin él, falla | Solución |
|---------|---------------|----------|
| `version.py` | ❌ `preflight.py` | Crear con: `__version__ = "5.2"` |
| `tools/` | ❌ Comandos de `tasks.py` | Copiar carpeta completa |
| `schemas/` | ❌ Gates G14/G15 (solo CSP) | Copiar si usas modo estructurado |

---

## 🔄 Flujo de Trabajo Típico
```mermaid
flowchart TD
    A["1. Usuario describe una tarea"] --> B["2. LLM consulta su manual GPT"]
    B --> C["3. LLM genera un parche de código"]
    C --> D["4. Usuario aplica el parche y ejecuta preflight"]
    D --> E{"5. ¿Preflight OK?"}
    E -->|Sí| F["Hito completado"]
    E -->|No| G["Usuario revisa errores y corrige"]
    G --> C
```

---

## 🐛 Soporte

- **Errores de validación (Gates):** Copia el mensaje completo y pégalo en el [GPT](https://chatgpt.com/g/g-68ed65b674108191aedbae2b0003ff9f-framework-desarrollo-llm-fdl)
- **Bugs del motor:** Abre un issue en tu repositorio
- **Vulnerabilidades:** Ver `SECURITY.md`

---

## 📄 Licencia

MIT License — Ver `LICENSE`

---

© 2025 Felix Diaz Lopez — Framework Desarrollo LLM (FDL) v5.2

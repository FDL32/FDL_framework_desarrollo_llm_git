# 🚀 Guía de Inicio Rápido — Framework FDL v5.2

> Comandos básicos para crear y validar tu primer proyecto.  
> Para explicaciones detalladas, usa el [GPT oficial](https://chatgpt.com/g/g-68ed65b674108191aedbae2b0003ff9f-framework-desarrollo-llm-fdl).

---

## 1️⃣ Requisitos Previos

- **Python 3.10+** instalado
- **PowerShell 7+** (Windows) o Bash (Linux/macOS)
- El repositorio FDL clonado

---

## 2️⃣ Crear Proyecto Nuevo

### 🟢 Proyecto Simple (recomendado para empezar)
```bash
# Desde la carpeta raíz del framework
python tasks.py new mi_proyecto
cd mi_proyecto
```

**Crea automáticamente:**
- Carpeta del proyecto
- Estructura base: `src/`, `data/`, `output/`
- Copia de: `tasks.py`, `preflight.py`, `version.py`, `tools/`

---

### 🟡 Proyecto Estructurado (CSP)
Para proyectos con múltiples módulos:

```bash
python tasks.py new mi_proyecto --csp
cd mi_proyecto
```

**Añade además:**
- Carpeta `schemas/` (valida `plan.yml` y `architecture.yml`)
- Activa Gates G14 y G15

> 💡 Usa `--csp` si tu proyecto tiene >3 módulos o arquitectura definida.

---

## 3️⃣ Verificar Instalación
```bash
cd mi_proyecto
python tasks.py preflight
```

**Salida esperada:**
```
✅ [G0] preflight.py accesible
✅ [G1] Estructura base OK
⚠️ [G3] Falta README.md (normal)
```

**Errores comunes:**
- `ModuleNotFoundError: No module named 'version'` → Falta `version.py`
- `FileNotFoundError: schemas/` → Solo relevante si usaste `--csp`

---

## 4️⃣ Ciclo de Trabajo Básico
```bash
# 1) Aplica un patch del LLM
# 2) Registra el cambio
python tasks.py patch-applied
# 3) Valida
python tasks.py preflight
```

---

## 5️⃣ Comandos de Uso Diario

| Comando | Cuándo usarlo |
|---------|---------------|
| `python tasks.py preflight` | Después de cada cambio |
| `python tasks.py run` | Ejecutar el programa |
| `python tasks.py debug` | Si algo no funciona |
| `python tasks.py diff-context <archivo> --lines X-Y` | Si un patch falla por desincronización |

---

## 6️⃣ Estructura del Proyecto
```
mi_proyecto/
├── src/                  # Código fuente
│   ├── __init__.py
│   └── main.py
├── data/                 # Datos de entrada
├── output/               # Resultados (logs, reportes)
├── tasks.py              # CLI del framework
├── preflight.py          # Validador
├── version.py            # Versión
├── tools/                # Herramientas auxiliares
└── README.md             # Documentación del proyecto
```

---

## 🆘 Ayuda

**¿Primer proyecto?** Usa el [GPT oficial](https://chatgpt.com/g/g-68ed65b674108191aedbae2b0003ff9f-framework-desarrollo-llm-fdl) para guía paso a paso.  
**¿Error específico?** Copia el mensaje completo (incluyendo el contexto del gate) y pégalo en el GPT.

---

© 2025 — Framework Desarrollo LLM (FDL) v5.2

# Framework Desarrollo LLM (FDL) v5.2 — Motor del Sistema

## 🚀 ¿Qué es esto?

Este repositorio contiene el **motor del Framework Desarrollo LLM (FDL)**, un sistema modular que permite crear y validar software asistido por modelos de lenguaje de gran escala (LLMs) mediante el enfoque de *vibe coding*.

Su propósito es transformar el desarrollo en un proceso **predecible, auditable y automatizado**, con control de calidad integrado a través del comando `preflight`.

---

## ⚙️ Arquitectura General

FDL separa claramente dos componentes:

| Rol | Descripción |
|:---|:---|
| 🧩 **Motor** | Este repositorio: código, tareas, validaciones y automatización. |
| 🧠 **Manual del Piloto (GPT)** | Interfaz conversacional que explica y guía el uso del motor. |

👉 Accede al asistente oficial aquí:  
**[Framework Desarrollo LLM (FDL) — GPT Oficial](https://chatgpt.com/g/g-68ed65b674108191aedbae2b0003ff9f-framework-desarrollo-llm-fdl)**

---

## 🧰 Panel de Control (`tasks.py`)

El archivo `tasks.py` es la herramienta principal para operar el framework desde tu terminal:

| Comando | Descripción |
|:---|:---|
| `python tasks.py preflight` | ✅ **Valida** la estructura y calidad del proyecto. |
| `python tasks.py run` | Ejecuta el programa principal (`src/main.py`). |
| `python tasks.py test` | Ejecuta las pruebas automáticas. |
| `python tasks.py lint` | Revisa el estilo del código. |
| `python tasks.py fmt` | Formatea el código automáticamente. |
| `python tasks.py debug` | Genera un reporte de diagnóstico completo. |

---

## 🔄 Flujo de Trabajo Principal (v5.2)

```mermaid
graph TD
    A[1. Usuario describe una tarea] --> B[2. LLM consulta su manual (GPT)];
    B --> C[3. LLM genera un parche de código];
    C --> D[4. Usuario aplica el parche y ejecuta `preflight`];
    D --> E{5. ¿Preflight OK?};
    E -->|✅ SÍ| F[🎉 Hito completado];
    E -->|❌ NO| G[6. Usuario revisa errores y corrige];
    G --> C;
```

El ciclo se repite hasta completar todos los hitos del proyecto con validación continua.

---

## 🔐 Seguridad y Licencia

- Consulta [`SECURITY.md`](SECURITY.md) para saber cómo reportar vulnerabilidades.  
- La licencia del proyecto se define en el archivo `LICENSE`.

---

## 🧠 Créditos y Filosofía

**FDL (Framework Desarrollo LLM)** es una metodología de desarrollo basada en IA conversacional, creada para hacer del *prompt engineering* un proceso estructurado, reproducible y auditable.

---

© 2025 — Framework Desarrollo LLM (FDL) v5.2

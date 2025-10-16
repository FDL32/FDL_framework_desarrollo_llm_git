# Proyectos fdl - Framework desarrollo con LLM v5.2

## ¿Qué es esto?

Este repositorio contiene un sistema de protocolos y herramientas para crear software mediante "vibe coding" con LLMs, transformando el desarrollo en un proceso de ingeniería predecible y robusto.

---

## 🏛️ La Arquitectura del Conocimiento (v5.2)

Este framework está diseñado para dos perfiles principales. **Encuentra tu rol a continuación para saber por dónde empezar.**

### 👨‍💻 1.Para el Usuario Final (Rol Programador)

**Tu objetivo:** Crear aplicaciones de software describiendo tus ideas en lenguaje natural, con la asistencia de una IA que sigue reglas de calidad profesional.

Si este eres tú, tu viaje comienza aquí:
- **➡️ GUÍA DE INICIO RÁPIDO (`quickstart.md`)**: Tu manual para crear tu primer proyecto en minutos. **(Empieza aquí)**.
- **`PREFLIGHT_HUMAN_READABLE.md`**: Para entender los errores de validación en un lenguaje simple.
- `LLM_README_PROGRAMADOR.md`: (Como referencia) El manual de operaciones que usa la IA para ayudarte.

---
### 📚 Índice de Recursos
Para ver **todos** los documentos, herramientas y schemas disponibles:
→ lee [`RESOURCE_MAP_PROGRAMADOR.md`](RESOURCE_MAP_PROGRAMADOR.md).

### ✨ Novedades en v5.2: Un Framework Más Inteligente

La versión 5.2 introduce mejoras clave para hacer la interacción más eficiente y robusta:
- **Checkpoints Proactivos:** La IA ahora anticipa operaciones de riesgo y sugiere puntos de validación para prevenir errores.
- **Recuperación Inteligente:** Un nuevo sistema de `diff-context` permite resincronizar archivos de forma rápida y precisa si surgen discrepancias.
- **Tracker de Progreso:** La IA te mantiene informado del estado del proyecto y los hitos en cada paso.

### 🏛️ 2.Para el Arquitecto del Framework

**Tu objetivo:** Auditar, mantener y evolucionar la estructura, los protocolos y la coherencia de este framework.

Si este eres tú, tus documentos clave son:
- **➡️ MANUAL CORE (`MANUAL_CORE.md`)**: La "constitución" del framework, con su filosofía y gobernanza.
- `GATES_REFERENCE.md`: La enciclopedia técnica de todas las reglas de validación (`preflight`).
- `LLM_README_ARQUITECTO.md`: (Como referencia) El manual que usa la IA en modo auditoría para asegurar la integridad del sistema.

#### 3. Guías de Soporte (Para Todos)

| Documento | Propósito Principal |
|:---|:---|
| **`COMMON_FIXES.md`** | Una "chuleta" que mapea errores comunes del `preflight` a soluciones rápidas. |
| **`PREFLIGHT_HUMAN_READABLE.md`** | Traduce los errores técnicos del `preflight` a un lenguaje humano y comprensible. |

---

## 📟 Panel de Control (`tasks.py`)

El archivo `tasks.py` es tu navaja suiza para interactuar con el proyecto. Úsalo siempre desde tu terminal con `python tasks.py [comando]`.

| Comando | Descripción Breve |
|:---|:---|
| `preflight` | **(El más importante)** Valida la calidad y estructura de tu proyecto. |
| `run` | Ejecuta el programa principal (`src/main.py`). |
| `test` | Ejecuta las pruebas automáticas. |
| `setup` | Instala las dependencias de `requirements.txt`. |
| `debug` | Genera un reporte de diagnóstico completo para la IA si algo va muy mal. |
| `lint` | Revisa el estilo del código en busca de errores. |
| `fmt` | Formatea el código automáticamente para mantenerlo ordenado. |

---

## 🔄 Flujo de Trabajo Principal (v5.2)

El ciclo de desarrollo se ha simplificado para ser un bucle de retroalimentación rápido y eficiente.

```mermaid
graph TD
    A[1. Usuario describe una tarea] --> B[2. LLM consulta su LLM_README.md];
    B --> C[3. LLM genera un parche de código];
    C --> D[4. Usuario aplica el parche y ejecuta `preflight`];
    D --> E{5. ¿Preflight OK?};
    E -->|✅ SÍ| F[🎉 Hito Completado, volver a A];
    E -->|❌ NO| G[6. Usuario copia y pega el error];
    G --> H[7. LLM consulta COMMON_FIXES.md];
    H --> C;
    ```
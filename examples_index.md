# 🗺️ ÍNDICE DE EJEMPLOS (v5.2)

**PROPÓSITO:** Servir como un índice de acceso rápido para que el LLM o un desarrollador encuentre el patrón de interacción correcto para una situación específica.
**AUDIENCIA:** LLM en rol de Programador, desarrolladores del framework.

---

## ¿Cómo Usar Este Índice?
1.  Identifica tu situación actual en la columna "Tu Situación".
2.  Consulta el patrón clave para entender la lógica de la interacción.
3.  Si necesitas la versión ultra-resumida, ve a `EXAMPLES_ATOMIC.md`.
4.  Si necesitas el diálogo completo y detallado, consulta el `EXAMPLES.md` original.

---

## Tabla de Casos de Uso

| Tu Situación | Patrón Clave de Interacción | Ejemplo Detallado |
|:---|:---|:---|
| 🆕 **Iniciar un proyecto desde cero** | `Usuario inicia` → `LLM pide 3 datos` → `LLM genera scaffolding` → `LLM pide preflight` | `EXAMPLES.md#ejemplo-0` |
| ✅ **El `preflight` ha pasado con éxito** | `Usuario pega preflight OK` → `LLM confirma y propone siguiente hito de PLAN.md` | `EXAMPLES.md#ejemplo-1` |
| ❌ **El `preflight` ha fallado** | `Usuario pega error` → `LLM aplica Debugger Asistido y genera parche mínimo` | `EXAMPLES.md#ejemplo-2` |
| 💥 **Un parche no se aplica (desincronización)** | `Usuario reporta fallo de línea` → `LLM pide 'cat -n archivo.py'` → `LLM regenera patch` | `EXAMPLES.md#ejemplo-6` |
| 📚 **El `preflight` falla con "Contexto para LLM"** | `Usuario pega error con contexto` → `LLM confirma lectura del contexto y genera parche` | `EXAMPLES.md#ejemplo-9` |
| 🤔 **El usuario pregunta "¿qué hacemos ahora?"** | `LLM aplica Protocolo de Re-anclaje` → `LLM resume estado y propone siguiente paso` | `EXAMPLES.md#ejemplo-5` |
| 🔧 **Nombre de carpeta ≠ nombre de proyecto** | `Usuario pega error G13` → `LLM instruye al usuario para renombrar la carpeta manualmente` | `EXAMPLES.md#ejemplo-8` |
| 🏗️ **Se necesita una refactorización compleja** | `LLM propone plan multi-patch` → `Maneja desincronización con 'cat -n'` | `EXAMPLES.md#ejemplo-7` |

---
**FIN de EXAMPLES_INDEX.md (v5.2)**
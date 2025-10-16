# ⚡ quick_ref_programador.md

**Propósito:** Hoja de referencia rápida ("Cheatsheet") para el uso diario. Para el tutorial completo, ver `quickstart.md`.

> 🪟 **Entorno Predeterminado:** Windows 10/11 + PowerShell 7+

---

### 1. Los 5 Comandos Esenciales

```bash
# 1. Iniciar un proyecto nuevo
python tasks.py new mi_proyecto --venv

# 2. Validar la integridad del proyecto
python tasks.py preflight

# 3. Registrar que un parche fue aplicado
python tasks.py patch-applied

# 4. Resincronizar si un parche falla
python tasks.py diff-context src/main.py --lines 10-20

# 5. Obtener un reporte de diagnóstico
python tasks.py debug
```

---

### 2. El Ciclo de Trabajo Obligatorio

1. Analizar la petición →  
2. Entregar un Patch atómico →  
3. Validar con `preflight`.

---

### 3. Anatomía de un Patch MODIFY

```code
🔄 MODIFY
Archivo: src/main.py
Justificación: Añadir la guardia de ejecución principal para evitar ejecuciones accidentales al importar.
---
# --- Código a reemplazar (ej: líneas 5-6) ---
def mi_funcion_principal():
    print("Hola, mundo")

mi_funcion_principal()
# --- Nuevo código ---
def mi_funcion_principal():
    print("Hola, mundo")

if __name__ == "__main__":
    mi_funcion_principal()
```

---

### 4. Top 3 Errores de Preflight

| Gate | Problema | Solución Rápida |
|------|-----------|-----------------|
| [G2] | Falta `__init__.py` | `python tasks.py preflight --fix` (o crearlo vacío) |
| [G8] | Ruta "hardcodeada" | Usar `from pathlib import Path` y rutas relativas |
| [G10] | Dependencia no declarada | `python tasks.py preflight --fix` (o añadirla a `requirements.txt`) |

---

### 5. Navegación FSM (Comandos de Chat)

| Comando | Descripción |
|----------|--------------|
| `estado` | Muestra el estado actual de la FSM (mi estado interno). |
| `listo` | Confirma que has completado una acción que te pedí. |
| `confirmo scaffold` | Aprueba la estructura de archivos propuesta para un nuevo proyecto. |
| `cancela` | Reinicia la FSM al estado inicial `[S0] ROUTING`. |

---

🧪 **Validación:**

Una vez creado el archivo, debemos registrar el cambio y asegurar que la integridad del framework se mantiene.

➡️ **Acción Requerida:**

1. Crea el archivo `QUICK_REF_PROGRAMADOR.md` en la raíz del framework con este contenido.
2. Registra la acción ejecutando:
   ```bash
   python tasks.py patch-applied
   ```
3. Ejecuta una validación final:
   ```bash
   python tasks.py preflight
   ```

**FIN de quick_ref_programador.md**

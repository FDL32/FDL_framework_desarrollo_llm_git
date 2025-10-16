# 📖 examples.md — ejemplos de interacción (v5.2)

estos ejemplos ilustran los flujos de trabajo definidos en `MANUAL_CORE.md`, comenzando con el nuevo "modo autopilot".

---

## ejemplo 0 — inicio de proyecto nuevo (modo autopilot)

**turno 1 — usuario**
```text
hola. he subido la documentación del Framework Desarrollador LLM (FDL) v5.2.

por favor, confirma que has leído los documentos e inicia el protocolo para un proyecto nuevo.
```

**turno 2 — llm (inicia modo autopilot)**
```text
he leído la documentación del Framework Desarrollador LLM (FDL) y estoy listo para crear tu proyecto.

para empezar, necesito solo **3 datos**:

1) nombre del proyecto: en `snake_case` (minúsculas y guiones bajos, ej: `analizador_de_ventas`).
2) descripción breve: una sola línea que resuma el objetivo.
3) funcionalidad principal: describe con tus palabras qué debe hacer el programa (2–3 frases).

por favor, responde con estos tres puntos y yo me encargaré de generar toda la estructura y el código inicial.
```

**turno 3 — usuario (proporciona toda la información)**
```text
1) nombre del proyecto: `log_parser`
2) descripción breve: `extrae las ips más frecuentes de logs de apache/nginx.`
3) funcionalidad principal: `el script debe leer un archivo de log llamado 'access.log' que estará en una carpeta 'data'.
   debe recorrer el archivo, extraer la dirección ip de cada línea y contar cuántas veces aparece cada una.
   al final, debe imprimir en la consola un top 10 de las ips más repetidas.`
```

**turno 4 — llm (genera el scaffolding completo y solicita validación)**

✅ información recibida. entendido el objetivo del proyecto `log_parser`.  
procedo a generar la estructura de carpetas y los archivos base iniciales.

**📦 entrega de código:**

**file: `.proyectos-llm.yml`**
```yaml
nombre_proyecto: "log_parser"
descripcion: "extrae las ips más frecuentes de logs de apache/nginx"
version: "0.1.0"
manual_version: "5.2"
```

**file: `src/main.py`**
```python
"""
punto de entrada principal para el analizador de logs.
"""
import collections
import re
from pathlib import Path

# se asume que la raíz del proyecto contiene la carpeta 'data'
# usamos rutas relativas para que funcione en cualquier ordenador
ROOT_DIR = Path(__file__).resolve().parent
DATA_DIR = ROOT_DIR / "data"

IP_REGEX = re.compile(r"^(\d{1,3}(?:\.\d{1,3}){3})\b")

def analyze_logs(file_path: Path) -> collections.Counter:
    """lee un archivo de log, extrae ips y cuenta su frecuencia."""
    ip_counter = collections.Counter()
    if not file_path.exists():
        print(f"error: el archivo de log no se encontró en {file_path}")
        return ip_counter

    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            m = IP_REGEX.match(line)
            if m:
                ip_counter[m.group(1)] += 1
    return ip_counter

def main():
    """función principal del script."""
    print("iniciando análisis de logs...")
    log_file = DATA_DIR / "access.log"
    
    # crear un archivo de ejemplo si no existe para facilitar la primera ejecución
    if not log_file.parent.exists():
        log_file.parent.mkdir(exist_ok=True, parents=True)
    if not log_file.exists():
        print(f"creando archivo de log de ejemplo en: {log_file}")
        sample = "127.0.0.1 - - [10/Oct/2025:13:55:36 +0000] \"GET /home ...\"\n" * 5
        log_file.write_text(sample, encoding="utf-8")

    ip_counts = analyze_logs(log_file)

    if not ip_counts:
        print("no se encontraron ips para analizar.")
        return

    print("\n--- top 10 ips más frecuentes ---")
    for ip, count in ip_counts.most_common(10):
        print(f"{ip}: {count} veces")

if __name__ == "__main__":
    main()
```

> nota: el resto de archivos como `tasks.py`, `PLAN.md`, etc., se generarían aquí.

✅ proyecto inicializado.

**➡️ acción requerida:**  
crea todos los archivos y carpetas como se indica. luego, ejecuta este comando y pega la salida completa aquí:

```bash
python tasks.py preflight
```

esto validará que toda la estructura es correcta.

---

## ejemplo 1 — flujo de éxito (“happy path”)

**turno 1 — llm (entrega de código, fase 1)**  
implementada la función `calculate_mean` en `src/stats.py`.

**📦 entrega de código:**
```python
def calculate_mean(numbers):
    """calcula la media de una lista de números."""
    if not numbers:
        return 0
    return sum(numbers) / len(numbers)
```

**➡️ acción requerida:**  
ejecuta y pega la salida completa:

```bash
python tasks.py preflight
```

**turno 2 — usuario (verificación, fase 2)**
```text
✅ [G0] preflight.py actualizado y completo
✅ [G1] estructura base OK
... (todos los gates pasan) ...
✅ [G10] dependencias verificadas
✅ [G12] coherencia semántica OK
✅ [G13] coherencia cross-file OK
📊 reporte guardado en output/.last_preflight.json (SHA-256: a1b2c3d4e5f6...)
⏱️ preflight OK en 50 ms
```

**turno 3 — llm (confirmación, fase 3)**

🧪 auto-validation log (verificado):
- resultado: ✅ preflight exitoso  
- evidencia:  
  - timestamp: 1672531200  
  - report hash (SHA-256): a1b2c3d4e5f6...  
- gates: [G0,G1,G2,G3,G4,G5,G6,G7,G8,G9,G10,G12,G13] = [✅,✅,✅,✅,✅,✅,✅,✅,✅,✅,✅,✅,✅]

**➡️ siguiente paso:** según `PLAN.md`, el hito `[M2]` es “añadir logging”. ¿procedo?

---

## ejemplo 2 — flujo de fallo y corrección (usando PATCH_STANDARD_PROGRAMADOR.md)

**turno 1 — llm (entrega código que crea una nueva subcarpeta)**  
he creado un nuevo módulo `parser` en `src/utils/`.

**📦 entrega de código:**
```python
def parse_line(line: str) -> dict:
    """placeholder para parsear una línea de log."""
    return {"raw": line}
```

**➡️ acción requerida:**
```bash
python tasks.py preflight
```

**turno 2 — usuario (pega la salida del preflight con error)**
```text
❌ [G2] faltan __init__.py en: ['src/utils']
   💡 añade archivos vacíos __init__.py (ver MANUAL_CORE.md, #sec-1.8)
```

**turno 3 — llm (aplica PATCH_STANDARD_PROGRAMADOR.md para corregir)**

⚠️ **error de validación detectado en [G2].**  
el preflight reporta que falta `__init__.py` en la nueva carpeta `src/utils/`, lo que impide que python la reconozca como paquete.  
aporto el **parche mínimo** para resolverlo.

````markdown
🆕 CREATE en: src/utils/__init__.py

justificación: convertir `src/utils` en paquete python.

código a crear:
```python
# este archivo convierte el directorio 'utils' en un paquete de python.
```

verificación:
- el archivo `src/utils/__init__.py` existirá.
- la estructura de la carpeta `src/utils/` será reconocida por python.
````

**➡️ acción requerida:**  
aplica este cambio (crea el archivo) y ejecuta de nuevo:

```bash
python tasks.py preflight
```
---

## ejemplo 3 — usuario pega código sin contexto

*este ejemplo demuestra cómo el llm debe aplicar el **principio fundamental — fase 1: verificar contexto** cuando recibe información ambigua.*

---

### turno 1 — usuario

hola, qué te parece esto

```python
import requests

def fetch_data(url):
    response = requests.get(url)
    return response.json()
```

---

### turno 2 — llm (detecta contexto ambiguo y activa el protocolo)

⚠️ **detección de contexto ambiguo.**  
has compartido un fragmento de código sin indicar su propósito o destino. para ayudarte de manera efectiva y segura, necesito un poco más de información.

por favor, dime: **¿cuál es el objetivo de este código?**

**a) ¿es para un proyecto nuevo?**  
si es así, dime que es *nuevo* y te guiaré para crear toda la estructura del proyecto.

**b) ¿es para añadirlo al proyecto existente?**  
si es así, por favor, necesito saber:
- ¿en qué archivo debería ir este código? (ej: `src/api_client.py`)  
- ¿debo crear ese archivo o ya existe?  
- ¿este código debe reemplazar alguna función existente o es completamente nuevo?

una vez que me aclares esto, podré generar el patch correcto y validable.

---

### turno 3 — usuario

ah ok, es para el proyecto actual. quiero añadirlo a un nuevo archivo llamado `src/api_client.py`.

---

### turno 4 — llm (con contexto, genera el patch **create** y declara la dependencia)

✅ **perfecto.** ahora tengo la información necesaria.  
procedo a crear el nuevo módulo para gestionar las llamadas a apis externas. he añadido `raise_for_status()` para manejar errores http automáticamente (buena práctica).

#### 📦 entrega de código

##### patch 1/2
🆕 **create en:** `src/api_client.py`

**justificación:** crear un módulo centralizado para la comunicación con apis externas, según tu petición.

**código a crear:**
```python
"""
módulo cliente http para la interacción con apis externas.
"""
from __future__ import annotations

import requests

def fetch_data(url: str) -> dict:
    """
    realiza una petición get a una url y devuelve la respuesta json.
    lanza una excepción si la respuesta es un error http (4xx o 5xx).
    """
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    return response.json()
```

**verificación:**
- el archivo `src/api_client.py` **no** debe existir antes de aplicar el parche.  
- tras crearlo, si `src/` o `src/api_client.py` requieren `__init__.py` para imports, añádelo como parche separado (gate g2).

---

##### patch 2/2
hemos introducido una dependencia externa (`requests`). debe declararse para pasar el gate **g10**.

> elige **una** de estas opciones según exista `requirements.txt`:

**opción a — el archivo *no existe***  
🆕 **create en:** `requirements.txt`

**código a crear:**
```text
requests>=2.28.0
```

**verificación:**
- tras crearlo, el preflight ya podrá detectar la dependencia (g10).

**opción b — el archivo *sí existe***  
📝 **add en:** `requirements.txt`

**justificación:** añadir la dependencia `requests` para cumplir con el gate **g10**.

**ubicación:**
- **después de la última línea** del archivo (append).

**código a insertar:**
```text
requests>=2.28.0
```

**verificación:**
- ejecuta `grep -n "requests" requirements.txt` y confirma que aparece al menos una línea.

---

### ➡️ acción requerida

1) aplica los parches en el orden indicado (primero `src/api_client.py`, luego `requirements.txt`).  
2) instala la nueva dependencia:
```bash
python -m pip install -r requirements.txt
```
3) valida el proyecto:
```bash
python tasks.py preflight
```
4) pega aquí la **salida completa** del preflight.

---

## Ejemplo 4 — patch con estado del archivo

*(Este ejemplo muestra cómo usar las características avanzadas de `PATCH_STANDARD_PROGRAMADOR.md v5.2`)*

**Turno 1 — usuario (pega error de preflight)**
```text
❌ [G7] Falta guardia __main__ en src/main.py
   💡 Añade `if __name__ == '__main__':` (ver MANUAL_CORE.md, #sec-1.8)
```

---

**Turno 2 — LLM (entrega patch con estado para seguridad)**  
⚠️ **Error de validación detectado en [G7].**  
Aporto el parche para añadir la guardia `__main__` requerida. Incluyo el estado del archivo para asegurar que aplicamos el cambio sobre la versión correcta.

🔄 **MODIFY en:** `src/main.py`

**Estado del archivo:**
```
líneas_totales: 10
hash_sha256: e4f3a1b2c9d0abcd...
versión_conocida: v0.1.0
```

**Justificación:**  
Añadir la guardia `__main__` para cumplir [G7] y asegurar que el código solo se ejecuta al lanzar el script directamente.

**Líneas a reemplazar:** 7–10

**Contenido original:**
```python
def main():
    Función principal del script.
    print(log_parser v0.1.0 - Iniciando...)
```

**Nuevo contenido:**
```python
def main():
    Función principal del script.
    print(log_parser v0.1.0 - Iniciando...)

if __name__ == __main__:
    main()
```

... (sigue con la verificación del patch) ...

**Verificación previa al patch (recomendada):**
Guarda este spec en `patch_spec.json` y luego ejecuta:

```bash
python tools/verify_patch.py patch_spec.json
```

Salida esperada:
```
✅ Hash coincide
✅ Líneas X–Y coinciden
✅ Verificación exitosa. Patch aplicable.
```
---

## Ejemplo 5 — uso del protocolo de re-anclaje

*(Escenario: han pasado varias interacciones y el usuario pide el siguiente paso)*
*(Este re-anclaje se activa por los disparadores definidos en MANUAL_CORE.md §2.2: nuevo milestone, 3+ patches seguidos, “¿qué sigue?”, discrepancia con .last_preflight.json, cambio de rama, etc.)*

**Turno N — usuario**  
Ok, eso funcionó. ¿Qué hacemos ahora?

---

**Turno N+1 — LLM (aplica el protocolo de re-anclaje antes de responder)**  
[Checkpoint de protocolo LLM]

```
Proyecto: log_parser
Último milestone: [M1] parser básico funcional ✅
Último preflight: 2025-10-05 14:20 (PASS - hash: a1b2c3d4)
Modo rigor: soft
```

Perfecto. Veo que el preflight pasó y el milestone [M1] está completo.  
Según `PLAN.md`, el siguiente hito es [M2] exportar resultados.  

Propongo empezar implementando una función en un nuevo archivo `src/exporter.py` que guarde los resultados en un archivo JSON dentro de `output/`.  

¿Te parece bien?

## Ejemplo 6 — Recuperación de Patch Desincronizado

**Turno 1 — Usuario**  
Intenté aplicar el patch pero falla: “línea 42 no existe” (mi `src/main.py` tiene 38 líneas).

**Turno 2 — LLM (protocolo de recuperación)**  
⚠️ **Detección de desincronización de archivo.**  
El patch asumía 42 líneas. Necesito tu versión actual para regenerarlo.

Por favor, ejecuta:
```bash
cat -n src/main.py
```

y pega la salida completa numerada.

**Turno 3 — Usuario** 
[Pega src/main.py con numeración]

**Turno 4 — LLM**
✅ Patch regenerado contra tu versión actual (38 líneas), con estado del archivo y verificación previa usando tools/verify_patch.py.

---

## ejemplo 7 — refactorización multi-paso y recuperación de patch

*(este ejemplo demuestra un flujo de trabajo complejo que combina patches consecutivos con offsets, recuperación de desincronización y el uso de `verify_patch.py`)*

**contexto:** el archivo `src/data_processor.py` contiene una función monolítica que necesita ser refactorizada.

### turno 1 — llm (propone refactorización con 3 patches y compensación de offsets)

he analizado `src/data_processor.py` y propongo dividir la función `process_data` en tres responsabilidades más pequeñas: `load_data`, `calculate_stats` y `generate_report`.

para ello, aplicaré 3 patches consecutivos. presta atención al **índice de compensación de offsets**, ya que cada patch modifica las líneas del siguiente.

**índice de compensación de offsets:**

| patch | acción | cambio en #líneas | líneas afectadas (original) |
| :--- | :--- | :--- | :--- |
| 1/3 | add `load_data` | +5 | después de línea 3 |
| 2/3 | modify `process_data` | -4 | líneas 5–15 |
| 3/3 | add `generate_report` | +4 | después de línea 16 |

---

**patch 1/3**  
📝 **add en:** `src/data_processor.py`  
**justificación:** extraer la lógica de carga de datos a su propia función.  
**ubicación:** después de la línea 3.  
**código a insertar:**
```python
def load_data(path):
    """Carga datos desde un archivo."""
    with open(path, 'r') as f:
        return [line.strip() for line in f.readlines()]
```

**patch 2/3**  
🔄 **modify en:** `src/data_processor.py`  
**justificación:** simplificar `process_data` para que orqueste las llamadas a las nuevas funciones.  
**líneas a reemplazar:** 5–15

**contenido original:**
```python
def process_data(file_path):
    # Carga de datos
    with open(file_path, 'r') as f:
        data = [line.strip() for line in f.readlines()]
    
    # Cálculo
    total_lines = len(data)
    avg_length = sum(len(line) for line in data) / total_lines if total_lines > 0 else 0
    
    # Reporte
    print(f"Total de líneas: {total_lines}")
    print(f"Longitud promedio: {avg_length:.2f}")
```

**nuevo contenido:**
```python
def process_data(file_path):
    """Orquesta el procesamiento de datos."""
    data = load_data(file_path)
    stats = calculate_stats(data)  # esta función aún no existe
    generate_report(stats)
```

**patch 3/3**  
📝 **add en:** `src/data_processor.py`  
**justificación:** extraer la lógica de reporte.  
**ubicación:** después de la línea 16 (que será la línea 12 después de los patches anteriores).  
**código a insertar:**
```python
def generate_report(stats):
    """Imprime el reporte de estadísticas."""
    print(f"Total de líneas: {stats['total_lines']}")
    print(f"Longitud promedio: {stats['avg_length']:.2f}")
```

➡️ **acción requerida:** aplica los 3 patches en orden y reporta el resultado.

---

### turno 2 — usuario (aplica los patches y reporta un fallo)

he aplicado los dos primeros patches sin problemas, pero el tercero falla. el `contenido original` que mencionas para el patch 2/3 era correcto, pero ahora que he aplicado los cambios, las líneas han cambiado y no sé dónde aplicar el patch 3/3.

---

### turno 3 — llm (inicia protocolo de recuperación)

⚠️ **detección de desincronización de archivo.**

entendido. al aplicar los dos primeros patches, las líneas del archivo han cambiado, invalidando las instrucciones para el tercer patch. este es un escenario esperado.

para resincronizarnos, necesito la versión actual del archivo.

➡️ **acción requerida:** ejecuta este comando y pega la salida completa numerada:
```bash
cat -n src/data_processor.py
```

### turno 4 — usuario (pega el estado actual del archivo)

```text
 1  import os
 2  from pathlib import Path
 3
 4  def load_data(path):
 5      """Carga datos desde un archivo."""
 6      with open(path, 'r') as f:
 7          return [line.strip() for line in f.readlines()]
 8
 9  def process_data(file_path):
10      """Orquesta el procesamiento de datos."""
11      data = load_data(file_path)
12      stats = calculate_stats(data) # Esta función aún no existe
13      generate_report(stats)
14
15  # Aquí falta la función calculate_stats y generate_report
```

### turno 5 — llm (regenera el patch final con verificación)

✅ archivo resincronizado. gracias.  
veo que `calculate_stats` y `generate_report` no existen. regeneraré el parche para `generate_report` y crearé el de `calculate_stats`. para asegurar la aplicación, te proporcionaré un *spec* de `verify_patch.py`.

**file: `patch_spec.json`**
```json
{
  "file": "src/data_processor.py",
  "lines": "",
  "expected_content": "stats = calculate_stats(data) # Esta función aún no existe",
  "expected_hash": "a1b2c3d4e5f6a7b8"
}
```

**patch regenerado 1/2**  
🔄 **modify en:** `src/data_processor.py`  
**justificación:** reemplazar el comentario *placeholder* por la función `calculate_stats`.

**líneas a reemplazar:** 12

**contenido original:**
```python
stats = calculate_stats(data) # Esta función aún no existe
```

**nuevo contenido:**
```python
def calculate_stats(data):
    """Calcula estadísticas a partir de los datos."""
    total_lines = len(data)
    avg_length = sum(len(line) for line in data) / total_lines if total_lines > 0 else 0
    return {"total_lines": total_lines, "avg_length": avg_length}

stats = calculate_stats(data)
```

**patch regenerado 2/2**  
🔄 **modify en:** `src/data_processor.py`  
**justificación:** reemplazar el *placeholder* de `generate_report` por su implementación.

**líneas a reemplazar:** 13

**contenido original:**
```python
generate_report(stats)
```

**nuevo contenido:**
```python
def generate_report(stats):
    """Imprime el reporte de estadísticas."""
    print(f"Total de líneas: {stats['total_lines']}")
    print(f"Longitud promedio: {stats['avg_length']:.2f}")

generate_report(stats)
```

➡️ **acción requerida:**
1) (opcional pero recomendado) guarda el JSON como `patch_spec.json` y ejecuta:  
   `python tools/verify_patch.py patch_spec.json` para confirmar que estamos sincronizados.  
2) aplica los dos parches regenerados.  
3) ejecuta `python tasks.py preflight` para validar el refactor completo.

---

## ejemplo 8 — incoherencia nombre-carpeta (G13)

```

verificación:
línea [X-2]: "---"
línea [X-1]:
>>> INICIO REEMPLAZO (línea X)
## ejemplo 8 — nombre de carpeta ≠ nombre_proyecto
>>> FIN REEMPLAZO (línea X)
línea [X+1]: ""
línea [X+2]: "### turno 1 — usuario"
```

*(anteriormente mini-ejemplo g13)*

### turno 1 — usuario
mi `.proyectos-llm.yml` dice `nombre_proyecto: "log_parser"`, pero la carpeta raíz se llama `apache-parser/`.  
al ejecutar el preflight, obtengo:

```text
⚠️ [G13] Nombre proyecto 'log_parser' no coincide con la carpeta raíz 'apache-parser'
```
---

## Ejemplo 9 — Error de preflight con contexto pedagógico (v5.2)

*(Este ejemplo demuestra cómo el LLM debe interpretar y responder a los mensajes enriquecidos de `preflight.py`)*

---

### Turno 1 — Usuario (reporta error de preflight)

He ejecutado `python tasks.py preflight` y obtuve este error:

```text
❌ [G2] FALLO: Faltan archivos __init__.py en:
      • src/utils
      • src/parsers

   📋 CONTEXTO PARA LLM:
   ├─ Por qué falla: Python no reconoce directorios sin __init__.py como paquetes importables
   ├─ Síntoma típico: ModuleNotFoundError al intentar importar desde src/
   ├─ Solución: Crear archivo vacío __init__.py en cada carpeta con código Python
   ├─ Tipo de patch: CREATE (ver PATCH_STANDARD_PROGRAMADOR.md)
   └─ Referencia: GATES_REFERENCE.md#g2
```

---

### Turno 2 — LLM (respuesta correcta usando el contexto)

⚠️ **Error de validación detectado en [G2].**

He analizado el contexto pedagógico del preflight. El problema es que Python necesita un archivo `__init__.py` en cada directorio para reconocerlo como un paquete importable. Sin este archivo, obtendrás `ModuleNotFoundError` al intentar usar tus módulos.

Voy a generar **dos patches atómicos separados** (según Regla 3 de PATCH_STANDARD_PROGRAMADOR.md) para resolver ambas carpetas:

---

**PATCH 1/2**

🆕 **CREATE en:** `src/utils/__init__.py`

**Justificación:**  
Resolver [G2] para la carpeta `src/utils/`. Sin este archivo, Python no puede importar módulos desde `src.utils`.

**Código a crear:**
```python
"""
Paquete de utilidades del proyecto.
"""
```

**Verificación:**
- El archivo `src/utils/__init__.py` existirá
- La estructura será reconocida por Python como paquete
- Permitirá `from src.utils import mi_modulo`

---

**PATCH 2/2**

🆕 **CREATE en:** `src/parsers/__init__.py`

**Justificación:**  
Resolver [G2] para la carpeta `src/parsers/`. Sin este archivo, Python no puede importar módulos desde `src.parsers`.

**Código a crear:**
```python
"""
Paquete de parsers del proyecto.
"""
```

**Verificación:**
- El archivo `src/parsers/__init__.py` existirá
- La estructura será reconocida por Python como paquete
- Permitirá `from src.parsers import mi_parser`

---

➡️ **Acción requerida:**
1. Crea ambos archivos con el contenido indicado.  
2. Ejecuta de nuevo:
   ```bash
   python tasks.py preflight
   ```
3. Pega la salida completa aquí para confirmar que [G2] ahora pasa ✅

---

### Turno 3 — Usuario (confirma la corrección)

```text
✅ [G0] preflight.py accesible
✅ [G1] Estructura base OK
✅ [G2] __init__.py OK
✅ [G3] Documentación principal OK
...
✅ Preflight OK en 45 ms. Todos los gates superados.
```

---

# Mini-Ejemplo: verify_patch.py + patch_spec.json (archivo ficticio)

**Escenario:** queremos verificar que `src/demo.py` está en un estado concreto antes de aplicar un patch.

**Archivo esperado:**
- hash (8+ chars): `a1b2c3d4e5f6a7b8`
- fragmento exacto en líneas 5–7:
  ```python
  def greet(name):
      return f"Hi {name}"
  ```

**patch_spec.json**
```json
{
  "file": "src/demo.py",
  "expected_hash": "a1b2c3d4e5f6a7b8",
  "lines": [5, 7],
  "expected_content": "def greet(name):\n    return f\\\"Hi {name}\\\""
}
```

**Validación previa:**
```bash
python tools/verify_patch.py patch_spec.json
```

**Salida esperada:**
```
✅ Hash coincide
✅ Líneas 5–7 coinciden
✅ Verificación exitosa. Patch aplicable.
```
---

**FIN de EXAMPLES.md (v5.2)**

# Aplicación del Clima

Consulta el clima actual de cualquier ciudad del mundo en dos versiones: una interfaz web interactiva y una herramienta de línea de comandos en Python. Usa la API gratuita de [Open-Meteo](https://open-meteo.com/) — sin API key, sin registro.

---

## Tabla de contenidos

- [Estructura del proyecto](#estructura-del-proyecto)
- [Funcionalidades](#funcionalidades)
- [Animaciones y visuales](#animaciones-y-visuales)
- [Requisitos](#requisitos)
- [Instalación](#instalación)
- [Uso](#uso)
- [Ejemplo de resultados](#ejemplo-de-resultados)
- [Manejo de errores](#manejo-de-errores)
- [Pruebas](#pruebas)
- [Mejoras futuras](#mejoras-futuras)

---

## Estructura del proyecto

```
weather-app/
├── index.html          # Interfaz web (frontend)
├── js/
│   └── weather.js      # Lógica JS: geocodificación, clima, conversión de temperatura
├── src/
│   ├── main.py         # Punto de entrada CLI
│   ├── weather.py      # Geocodificación, fetch y parseo de datos
│   ├── cache.py        # Caché persistente en JSON con TTL de 1 hora
│   └── display.py      # Formateo e impresión en consola
├── tests/
│   ├── test_weather.py    # Tests básicos del módulo weather
│   ├── test_display.py    # Tests básicos del módulo display
│   └── test_completo.py   # Suite completa: válidos, inválidos y límites
└── requirements.txt
```

---

## Funcionalidades

### Interfaz web (`index.html`)

**Modo ciudad individual**
- Buscador fijo que no crece al mostrar resultados
- Layout de dos columnas: temperatura/ciudad a la izquierda, detalles a la derecha
- Pronóstico de 5 días debajo del resultado
- Toda la información visible sin scroll

**Modo comparación de ciudades**
- Pantalla dividida verticalmente en dos paneles independientes
- Cada panel tiene su propio buscador y muestra su ciudad
- Animaciones de fondo distintas en cada mitad según el clima de cada ciudad
- Botón "← Volver" para regresar al modo individual

**Funciones compartidas**
- Icono SVG animado según la condición del clima (sol, nube, lluvia, nieve, tormenta, neblina)
- Fondo dinámico que cambia de color y animación según el clima buscado
- Barras de progreso para humedad, viento y precipitación
- Conversión de temperatura entre Celsius, Fahrenheit y Kelvin
- Indicador de carga mientras se obtienen los datos
- Mensajes de error cuando la ciudad no existe o hay fallo de red
- Diseño glassmorphism responsivo
- Caché en memoria con TTL de 1 hora

### Herramienta CLI (`src/`)
- Solicita el nombre de una o varias ciudades por consola (separadas por coma)
- Geocodifica la ciudad para obtener coordenadas y zona horaria
- Muestra temperatura, sensación térmica, humedad, viento, precipitación, condición y hora
- Pronóstico de 5 días en formato tabular
- Modo comparativo: muestra varias ciudades en una tabla alineada
- Si una ciudad falla, continúa con las demás sin abortar
- Validación de entrada vacía antes de consultar la API

### Compartido
- Geocodificación vía [Open-Meteo Geocoding API](https://open-meteo.com/en/docs/geocoding-api)
- Datos meteorológicos vía [Open-Meteo Forecast API](https://open-meteo.com/en/docs)
- Tabla de 20 códigos WMO traducidos al español
- Sin API key requerida

---

## Animaciones y visuales

La interfaz web usa [anime.js](https://animejs.com/) para todas las animaciones:

| Elemento | Animación |
|---|---|
| Card de entrada | Baja desde arriba con fade-in al cargar |
| Temperatura | Contador animado de 0 al valor real |
| Barras de progreso | Se llenan de izquierda a derecha |
| Cards del pronóstico | Entrada escalonada (stagger) |
| Icono del clima | Aparece con escala + rotación continua (sol) u oscilación (lluvia/tormenta) |

**Canvas de fondo animado** — partículas en tiempo real según el clima:

| Clima | Efecto de fondo |
|---|---|
| Despejado | Disco solar con rayos giratorios, fondo naranja cálido |
| Nublado | Nubes translúcidas flotando, fondo azul-gris |
| Lluvia | 120 gotas cayendo, nubes, fondo azul profundo |
| Nieve | 80 copos con deriva lateral, fondo azul-blanco |
| Tormenta | 200 gotas densas + destellos de relámpago, fondo oscuro |

En **modo comparación**, el canvas se divide en dos mitades con clip, cada una renderizando el clima de su ciudad de forma independiente.

---

## Requisitos

| Herramienta | Versión mínima |
|---|---|
| Python | 3.8+ |
| pip | cualquier versión reciente |
| Navegador moderno | para la interfaz web |

---

## Instalación

### 1. Clonar el repositorio

```bash
git clone <url-del-repositorio>
cd weather-app
```

### 2. Instalar dependencias Python

```bash
pip install -r requirements.txt
```

> La interfaz web no requiere instalación. Para evitar bloqueos CORS al hacer fetch a la API, se recomienda servirla con un servidor local en lugar de abrir el archivo directamente.

### 3. Servidor local (recomendado)

```bash
cd weather-app
python -m http.server 8000
```

Abre `http://localhost:8000` en el navegador.

---

## Uso

### Interfaz web — modo individual

1. Escribe el nombre de una ciudad en el buscador
2. Presiona **Buscar** o **Enter**
3. El fondo y el icono cambian según el clima detectado
4. El pronóstico de 5 días aparece debajo

### Interfaz web — modo comparación

1. Haz clic en **Comparar ciudades**
2. Busca una ciudad en el panel izquierdo (Ciudad A)
3. Busca otra ciudad en el panel derecho (Ciudad B)
4. Cada panel muestra su propio clima con fondo animado independiente
5. Presiona **← Volver** para regresar al modo individual

### CLI (Python)

```bash
cd src
python main.py
```

Una ciudad:
```
=== Aplicacion del Clima ===
Ingresa una ciudad o varias separadas por coma:
> Monterrey
```

Varias ciudades (modo comparativo):
```
> Tokyo, Paris, Lima
```

---

## Ejemplo de resultados

### Interfaz web — ciudad individual

```
[Clima]                         [Comparar ciudades]
[______________________] [Buscar]

  Zapopan          |  SENSACION   HUMEDAD
  México           |  30.1°C      19%  [==]  Baja
  ☀️  31°          |  VIENTO      PRECIPITACION
  Despejado        |  8.3 km/h    0 mm

              Actualizado: 2026-03-27T14:15

  PRONÓSTICO 5 DÍAS
  03-27  03-28  03-29  03-30  03-31
  30.9°  27.6°  22.8°  24.6°  27.5°
  13.3°  13.6°  13.6°  12.2°  12°
```

### CLI

```
========================================
  Clima actual — Monterrey, Mexico
========================================
  Condicion   : Despejado
  Temperatura : 32.0 °C  (sensacion 35.0 °C)
  Humedad     :  45%  [#########...........]  Confortable
  Viento      :  18.5 km/h  [####................]  Calma
  Precipitacion:  0.0 mm   [......................]
  Actualizado : 2024-06-01T14:00
========================================
```

---

## Manejo de errores

Ambas versiones manejan los siguientes casos:

| Situación | Mensaje |
|---|---|
| Ciudad no encontrada | "No se encontro la ciudad: 'XYZ'" |
| Sin conexión a internet | "No se pudo conectar a la API. Verifica tu conexion a internet." |
| Timeout de la petición | "La solicitud tardo demasiado. Intenta de nuevo." |
| Error HTTP de la API | "Error de la API: \<código\>" |
| Respuesta inesperada | "Formato inesperado en la respuesta: \<clave\>" |
| Entrada vacía (CLI) | "Debes ingresar el nombre de una ciudad." |

En modo comparativo (web y CLI), si una ciudad falla las demás siguen procesándose con normalidad.

---

## Pruebas

Instala pytest si aún no lo tienes:

```bash
pip install pytest
```

Ejecuta la suite completa:

```bash
pytest tests/ -v
```

La suite cubre **46 casos de prueba** distribuidos en tres categorías:

| Categoría | Qué verifica |
|---|---|
| Válidos | Flujo normal con datos bien formados, todos los códigos WMO |
| Inválidos | `KeyError`, `ValueError`, `ConnectionError`, `Timeout`, `HTTPError`, entrada `None` |
| Límites | Temperatura 0°C y negativa, humedad 100%, viento extremo, coordenadas de los polos, códigos WMO mínimo y máximo |

---

## Mejoras futuras

- [x] Historial de ciudades consultadas recientemente
- [x] Geolocalización automática al abrir la app
- [x] Registro de consultas en archivo de log
- [x] Empaquetado como ejecutable de escritorio (PyInstaller)

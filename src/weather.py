import requests

from cache import get_from_cache, save_to_cache

BASE_URL = "https://api.open-meteo.com/v1/forecast"
GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"

WMO_CODES = {
    0: "Despejado",
    1: "Principalmente despejado",
    2: "Parcialmente nublado",
    3: "Nublado",
    45: "Neblina",
    48: "Neblina con escarcha",
    51: "Llovizna ligera",
    53: "Llovizna moderada",
    55: "Llovizna intensa",
    61: "Lluvia ligera",
    63: "Lluvia moderada",
    65: "Lluvia intensa",
    71: "Nieve ligera",
    73: "Nieve moderada",
    75: "Nieve intensa",
    80: "Chubascos ligeros",
    81: "Chubascos moderados",
    82: "Chubascos intensos",
    95: "Tormenta eléctrica",
    99: "Tormenta con granizo",
}


def buscar_ciudad(nombre: str) -> dict:
    """
    Busca una ciudad por nombre y devuelve sus coordenadas y zona horaria.

    Consulta la Geocoding API de Open-Meteo con el nombre proporcionado y
    devuelve el primer resultado. La búsqueda se realiza en español y con
    un timeout de 10 segundos.

    Parameters
    ----------
    nombre : str
        Nombre de la ciudad a buscar (ej. ``"Guadalajara"``, ``"Ciudad de Mexico"``).
        Acepta nombres con acentos, espacios y caracteres especiales.

    Returns
    -------
    dict
        Diccionario con los datos de ubicación de la ciudad encontrada:

        - ``nombre`` (str): Nombre oficial de la ciudad según la API.
        - ``pais`` (str): País donde se ubica. Cadena vacía si no está disponible.
        - ``lat`` (float): Latitud en grados decimales.
        - ``lon`` (float): Longitud en grados decimales.
        - ``timezone`` (str): Zona horaria IANA (ej. ``"America/Mexico_City"``).
          Valor ``"auto"`` si la API no la devuelve.

    Raises
    ------
    ValueError
        Si la API no retorna ningún resultado para el nombre dado.
    requests.exceptions.ConnectionError
        Si no hay conexión a internet o el servidor no es alcanzable.
    requests.exceptions.Timeout
        Si la API no responde dentro de los 10 segundos de espera.
    requests.exceptions.HTTPError
        Si la API devuelve un código de error HTTP (4xx o 5xx).

    Example
    -------
    >>> ciudad = buscar_ciudad("Monterrey")
    >>> print(ciudad["nombre"])    # "Monterrey"
    >>> print(ciudad["pais"])      # "Mexico"
    >>> print(ciudad["lat"])       # 25.6714
    >>> print(ciudad["lon"])       # -100.309

    Notes
    -----
    Solo se usa el primer resultado devuelto por la API. Si existen varias
    ciudades con el mismo nombre, se retorna la de mayor relevancia según
    Open-Meteo (generalmente la más poblada).

    Los resultados se almacenan en caché durante ``CACHE_TTL`` segundos
    (1 hora). Llamadas repetidas con el mismo nombre no realizan peticiones
    de red mientras el caché sea válido.
    """
    cache_key = f"city_{nombre.strip().lower()}"
    cached = get_from_cache(cache_key)
    if cached is not None:
        return cached

    response = requests.get(
        GEOCODING_URL,
        params={"name": nombre, "count": 1, "language": "es"},
        timeout=10,
    )
    response.raise_for_status()
    resultados = response.json().get("results")

    if not resultados:
        raise ValueError(f"No se encontro la ciudad: '{nombre}'")

    ciudad = resultados[0]
    result = {
        "nombre": ciudad["name"],
        "pais": ciudad.get("country", ""),
        "lat": ciudad["latitude"],
        "lon": ciudad["longitude"],
        "timezone": ciudad.get("timezone", "auto"),
    }
    save_to_cache(cache_key, result)
    return result


def get_weather(lat: float, lon: float, timezone: str = "auto") -> dict:
    """
    Obtiene los datos meteorológicos actuales para una ubicación geográfica.

    Realiza una petición GET a la Forecast API de Open-Meteo usando las
    coordenadas proporcionadas. Solicita únicamente las seis variables del
    bloque ``current`` que la aplicación necesita: temperatura, humedad,
    sensación térmica, código de condición, viento y precipitación.
    No incluye parámetros de pronóstico (``hourly``/``daily``) para evitar
    cómputo innecesario en el servidor. El timeout es de 10 segundos.

    Parameters
    ----------
    lat : float
        Latitud de la ubicación en grados decimales.
        Rango válido: -90.0 (Polo Sur) a 90.0 (Polo Norte).
    lon : float
        Longitud de la ubicación en grados decimales.
        Rango válido: -180.0 a 180.0.
    timezone : str, optional
        Zona horaria en formato IANA (ej. ``"America/Mexico_City"``).
        Usa ``"auto"`` para que la API la detecte automáticamente
        según las coordenadas. Por defecto: ``"auto"``.

    Returns
    -------
    dict
        Respuesta JSON de la API convertida a diccionario. Contiene al
        menos la clave ``"current"`` con los siguientes campos:

        - ``temperature_2m`` (float): Temperatura del aire en °C.
        - ``apparent_temperature`` (float): Sensación térmica en °C.
        - ``relative_humidity_2m`` (int): Humedad relativa en %.
        - ``wind_speed_10m`` (float): Velocidad del viento en km/h.
        - ``precipitation`` (float): Precipitación acumulada en mm.
        - ``weather_code`` (int): Código WMO de la condición (ver ``WMO_CODES``).
        - ``time`` (str): Hora de la medición en formato ISO 8601.

    Raises
    ------
    requests.exceptions.ConnectionError
        Si no hay conexión a internet o el servidor no es alcanzable.
    requests.exceptions.Timeout
        Si la API no responde dentro de los 10 segundos de espera.
    requests.exceptions.HTTPError
        Si la API devuelve un código de error HTTP (4xx o 5xx).

    Example
    -------
    >>> # Coordenadas de Guadalajara, México
    >>> data = get_weather(20.6597, -103.3496, "America/Mexico_City")
    >>> current = data["current"]
    >>> print(current["temperature_2m"])   # ej. 28.5
    >>> print(current["weather_code"])     # ej. 1  →  "Principalmente despejado"

    Notes
    -----
    Esta función devuelve la respuesta cruda de la API. Para obtener un
    diccionario con claves en español listo para mostrar al usuario,
    pasa el resultado a :func:`parse_weather`.

    Los resultados se almacenan en caché durante ``CACHE_TTL`` segundos
    (1 hora) usando ``(lat, lon, timezone)`` como clave. Llamadas repetidas
    con las mismas coordenadas no realizan peticiones de red mientras el
    caché sea válido.
    """
    cache_key = f"weather_{lat}_{lon}_{timezone}"
    cached = get_from_cache(cache_key)
    if cached is not None:
        return cached

    params = {
        "latitude": lat,
        "longitude": lon,
        "current": [
            "temperature_2m",
            "relative_humidity_2m",
            "apparent_temperature",
            "weather_code",
            "wind_speed_10m",
            "precipitation",
        ],
        "timezone": timezone,
    }

    response = requests.get(BASE_URL, params=params, timeout=10)
    response.raise_for_status()
    data = response.json()
    save_to_cache(cache_key, data)
    return data


def parse_weather(data: dict) -> dict:
    """
    Extrae y estructura los datos relevantes del clima desde la respuesta de la API.

    Transforma la respuesta cruda de :func:`get_weather` en un diccionario
    con claves en español y unidades explícitas, listo para ser mostrado al
    usuario. El código de condición numérico (WMO) se convierte a texto
    usando la tabla ``WMO_CODES``.

    Parameters
    ----------
    data : dict
        Respuesta JSON de la Forecast API tal como la devuelve :func:`get_weather`.
        Debe contener la clave ``"current"`` con los campos:
        ``temperature_2m``, ``apparent_temperature``, ``relative_humidity_2m``,
        ``wind_speed_10m``, ``precipitation``, ``weather_code`` y ``time``.
        Si ``weather_code`` no está presente, se asume ``0`` (Despejado).

    Returns
    -------
    dict
        Diccionario con los datos del clima listos para mostrar:

        - ``temperatura`` (float): Temperatura del aire en °C.
        - ``sensacion_termica`` (float): Sensación térmica en °C.
        - ``humedad`` (int): Humedad relativa en %.
        - ``viento`` (float): Velocidad del viento en km/h.
        - ``precipitacion`` (float): Precipitación acumulada en mm.
        - ``condicion`` (str): Descripción legible del cielo (ej. ``"Lluvia ligera"``).
          Si el código WMO no está en ``WMO_CODES``, retorna ``"Desconocido"``.
        - ``hora`` (str): Hora de la medición en formato ISO 8601.

    Raises
    ------
    KeyError
        Si ``data`` no contiene la clave ``"current"``, o si alguno de los
        campos requeridos no está presente en ella.
    TypeError
        Si ``data`` es ``None`` u otro tipo no iterable.

    Example
    -------
    >>> raw = get_weather(20.6597, -103.3496, "America/Mexico_City")
    >>> clima = parse_weather(raw)
    >>> print(clima["temperatura"])      # ej. 28.5
    >>> print(clima["condicion"])        # ej. "Parcialmente nublado"
    >>> print(clima["humedad"])          # ej. 65

    Notes
    -----
    Para códigos WMO no registrados en ``WMO_CODES`` la condición se
    establece como ``"Desconocido"`` en lugar de lanzar un error, lo que
    garantiza que la app siga funcionando ante actualizaciones futuras
    del estándar meteorológico.
    """
    current = data["current"]
    code = current.get("weather_code", 0)

    return {
        "temperatura": current["temperature_2m"],
        "sensacion_termica": current["apparent_temperature"],
        "humedad": current["relative_humidity_2m"],
        "viento": current["wind_speed_10m"],
        "precipitacion": current["precipitation"],
        "condicion": WMO_CODES.get(code, "Desconocido"),
        "hora": current["time"],
    }


def get_forecast(lat: float, lon: float, timezone: str = "auto") -> dict:
    """
    Obtiene el pronóstico diario de 5 días desde la Forecast API de Open-Meteo.

    Solicita únicamente las variables diarias necesarias para mostrar un
    resumen por día: temperaturas máxima y mínima, condición del cielo,
    precipitación acumulada y viento máximo. El resultado se almacena en
    caché durante ``CACHE_TTL`` segundos usando ``(lat, lon, timezone)``
    como clave.

    Parameters
    ----------
    lat : float
        Latitud de la ubicación en grados decimales (-90.0 a 90.0).
    lon : float
        Longitud de la ubicación en grados decimales (-180.0 a 180.0).
    timezone : str, optional
        Zona horaria IANA. Usa ``"auto"`` para detección automática.
        Por defecto: ``"auto"``.

    Returns
    -------
    dict
        Respuesta JSON de la API con la clave ``"daily"`` que contiene
        listas paralelas de 5 elementos, una por día:

        - ``time`` (list[str]): Fechas en formato ``YYYY-MM-DD``.
        - ``temperature_2m_max`` (list[float]): Temperatura máxima en °C.
        - ``temperature_2m_min`` (list[float]): Temperatura mínima en °C.
        - ``weather_code`` (list[int]): Código WMO de la condición dominante.
        - ``precipitation_sum`` (list[float]): Precipitación total en mm.
        - ``wind_speed_10m_max`` (list[float]): Viento máximo en km/h.

    Raises
    ------
    requests.exceptions.ConnectionError
        Si no hay conexión a internet o el servidor no es alcanzable.
    requests.exceptions.Timeout
        Si la API no responde dentro de los 10 segundos de espera.
    requests.exceptions.HTTPError
        Si la API devuelve un código de error HTTP (4xx o 5xx).

    Example
    -------
    >>> raw = get_forecast(20.6597, -103.3496, "America/Mexico_City")
    >>> print(raw["daily"]["time"])          # ["2024-06-01", ..., "2024-06-05"]
    >>> print(raw["daily"]["temperature_2m_max"])  # [30.0, 28.5, ...]

    Notes
    -----
    El resultado crudo debe pasarse a :func:`parse_forecast` para obtener
    una lista de dicts con claves en español lista para mostrar.
    """
    cache_key = f"forecast_{lat}_{lon}_{timezone}"
    cached = get_from_cache(cache_key)
    if cached is not None:
        return cached

    params = {
        "latitude": lat,
        "longitude": lon,
        "daily": [
            "temperature_2m_max",
            "temperature_2m_min",
            "weather_code",
            "precipitation_sum",
            "wind_speed_10m_max",
        ],
        "timezone": timezone,
        "forecast_days": 5,
    }

    response = requests.get(BASE_URL, params=params, timeout=10)
    response.raise_for_status()
    data = response.json()
    save_to_cache(cache_key, data)
    return data


def parse_forecast(data: dict) -> list[dict]:
    """
    Transforma la respuesta cruda del pronóstico en una lista de dicts por día.

    Convierte las listas paralelas del bloque ``"daily"`` en una lista de
    diccionarios, uno por día, con claves en español. El código WMO numérico
    se traduce a texto usando ``WMO_CODES``.

    Parameters
    ----------
    data : dict
        Respuesta JSON de la API tal como la devuelve :func:`get_forecast`.
        Debe contener la clave ``"daily"`` con las sublistas:
        ``time``, ``temperature_2m_max``, ``temperature_2m_min``,
        ``weather_code``, ``precipitation_sum`` y ``wind_speed_10m_max``.

    Returns
    -------
    list[dict]
        Lista de 5 diccionarios, uno por día, cada uno con:

        - ``fecha`` (str): Fecha en formato ``YYYY-MM-DD``.
        - ``temp_max`` (float): Temperatura máxima del día en °C.
        - ``temp_min`` (float): Temperatura mínima del día en °C.
        - ``condicion`` (str): Descripción de la condición dominante.
        - ``precipitacion`` (float): Precipitación acumulada en mm.
        - ``viento_max`` (float): Velocidad máxima del viento en km/h.

    Raises
    ------
    KeyError
        Si ``data`` no contiene ``"daily"`` o faltan sublistas requeridas.
    TypeError
        Si ``data`` es ``None`` u otro tipo no iterable.

    Example
    -------
    >>> raw = get_forecast(20.6597, -103.3496, "America/Mexico_City")
    >>> dias = parse_forecast(raw)
    >>> for dia in dias:
    ...     print(dia["fecha"], dia["condicion"], dia["temp_max"])
    """
    daily = data["daily"]
    return [
        {
            "fecha":        daily["time"][i],
            "temp_max":     daily["temperature_2m_max"][i],
            "temp_min":     daily["temperature_2m_min"][i],
            "condicion":    WMO_CODES.get(daily["weather_code"][i], "Desconocido"),
            "precipitacion": daily["precipitation_sum"][i],
            "viento_max":   daily["wind_speed_10m_max"][i],
        }
        for i in range(len(daily["time"]))
    ]


def get_weather_multiple(nombres: list[str]) -> list[dict]:
    """
    Obtiene el clima actual de varias ciudades y devuelve resultados individuales.

    Procesa cada ciudad de forma independiente: si una falla (ciudad no
    encontrada, error de red, etc.) se registra el error y se continúa con
    las siguientes, sin abortar la consulta completa.

    Parameters
    ----------
    nombres : list[str]
        Lista de nombres de ciudades a consultar. Se ignoran entradas vacías
        o compuestas solo por espacios.

    Returns
    -------
    list[dict]
        Lista con un dict por ciudad, en el mismo orden que ``nombres``.
        Cada dict tiene siempre las claves:

        - ``ciudad`` (str): Nombre ingresado por el usuario.
        - ``ok`` (bool): ``True`` si la consulta fue exitosa.

        Si ``ok`` es ``True`` se añaden además:

        - ``nombre`` (str): Nombre oficial según la API.
        - ``pais`` (str): País de la ciudad.
        - ``datos`` (dict): Resultado de :func:`parse_weather` con
          temperatura, humedad, viento, condición, etc.

        Si ``ok`` es ``False`` se añade:

        - ``error`` (str): Descripción del fallo para mostrar al usuario.

    Example
    -------
    >>> resultados = get_weather_multiple(["Guadalajara", "Tokyo", "XYZ"])
    >>> for r in resultados:
    ...     if r["ok"]:
    ...         print(r["nombre"], r["datos"]["temperatura"])
    ...     else:
    ...         print(r["ciudad"], "->", r["error"])

    Notes
    -----
    Usa el caché de :func:`buscar_ciudad` y :func:`get_weather`, por lo que
    ciudades consultadas recientemente no generan peticiones de red adicionales.
    """
    resultados = []

    for nombre in nombres:
        nombre = nombre.strip()
        if not nombre:
            continue

        try:
            ciudad  = buscar_ciudad(nombre)
            raw     = get_weather(ciudad["lat"], ciudad["lon"], ciudad["timezone"])
            datos   = parse_weather(raw)
            resultados.append({
                "ciudad": nombre,
                "ok":     True,
                "nombre": f"{ciudad['nombre']}, {ciudad['pais']}",
                "pais":   ciudad["pais"],
                "datos":  datos,
            })
        except ValueError as e:
            resultados.append({"ciudad": nombre, "ok": False, "error": str(e)})
        except requests.exceptions.ConnectionError:
            resultados.append({"ciudad": nombre, "ok": False,
                                "error": "Sin conexion a internet."})
        except requests.exceptions.Timeout:
            resultados.append({"ciudad": nombre, "ok": False,
                                "error": "Tiempo de espera agotado."})
        except requests.exceptions.HTTPError as e:
            resultados.append({"ciudad": nombre, "ok": False,
                                "error": f"Error de API: {e}"})
        except KeyError as e:
            resultados.append({"ciudad": nombre, "ok": False,
                                "error": f"Respuesta inesperada: {e}"})

    return resultados

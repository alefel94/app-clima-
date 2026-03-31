"""
Módulo de caché persistente basado en archivo JSON.

Almacena resultados de la API del clima en el directorio home del usuario,
garantizando compatibilidad con Windows, macOS y Linux mediante pathlib.
El caché sobrevive reinicios del proceso y se invalida automáticamente
tras CACHE_TTL segundos.
"""

import json
import time
import pathlib

CACHE_TTL = 3600  # segundos (1 hora)

# pathlib.Path.home() resuelve correctamente en cada plataforma:
#   Windows → C:/Users/<usuario>/.weather_cache.json
#   macOS   → /Users/<usuario>/.weather_cache.json
#   Linux   → /home/<usuario>/.weather_cache.json
CACHE_FILE = pathlib.Path.home() / ".weather_cache.json"


def _load_cache() -> dict:
    """
    Lee el archivo de caché desde disco.

    Returns
    -------
    dict
        Contenido del caché. Retorna un dict vacío si el archivo no existe
        o si su contenido no es JSON válido.
    """
    if not CACHE_FILE.exists():
        return {}
    try:
        return json.loads(CACHE_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def _save_cache(cache: dict) -> None:
    """
    Escribe el dict de caché completo al archivo en disco.

    Falla silenciosamente si no hay permisos de escritura: el caché es
    una optimización opcional y nunca debe interrumpir el flujo principal.

    Parameters
    ----------
    cache : dict
        Estado completo del caché a persistir.
    """
    try:
        CACHE_FILE.write_text(
            json.dumps(cache, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except OSError:
        pass


def save_to_cache(key: str, data: object) -> None:
    """
    Guarda un valor en el caché persistente junto con el timestamp actual.

    Lee el archivo existente, añade o sobreescribe la clave y vuelve
    a escribir el archivo completo.

    Parameters
    ----------
    key : str
        Identificador único del registro (ej. ``"weather_20.6_-103.3_auto"``).
    data : object
        Valor a almacenar. Debe ser serializable a JSON (dict, list, str,
        int, float, bool o None).

    Example
    -------
    >>> save_to_cache("weather_20.0_-100.0_auto", {"temperatura": 28.5})
    """
    cache = _load_cache()
    cache[key] = {"data": data, "timestamp": time.time()}
    _save_cache(cache)


def get_from_cache(key: str) -> object | None:
    """
    Recupera un valor del caché si existe y no ha expirado.

    Parameters
    ----------
    key : str
        Identificador del registro a buscar.

    Returns
    -------
    object or None
        El valor almacenado si la clave existe y han pasado menos de
        ``CACHE_TTL`` segundos desde que se guardó.
        ``None`` si la clave no existe o el registro expiró.

    Example
    -------
    >>> resultado = get_from_cache("weather_20.0_-100.0_auto")
    >>> if resultado is not None:
    ...     print("Datos desde caché:", resultado)
    ... else:
    ...     print("Caché expirado o vacío, consultar API")

    Notes
    -----
    Un registro expirado permanece en el archivo hasta que sea sobreescrito
    por una nueva llamada a :func:`save_to_cache` con la misma clave.
    """
    cache = _load_cache()
    record = cache.get(key)
    if record is None:
        return None
    if time.time() - record["timestamp"] < CACHE_TTL:
        return record["data"]
    return None


def clear_cache() -> None:
    """
    Elimina todos los registros del archivo de caché.

    Útil para pruebas, depuración o cuando el usuario quiere forzar
    una actualización completa de los datos.

    Example
    -------
    >>> clear_cache()
    """
    _save_cache({})

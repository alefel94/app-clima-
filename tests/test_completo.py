"""
Casos de prueba completos para la aplicación del clima.
Cubre: casos válidos, inválidos y límites.
"""

import sys
import os
import pytest
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from weather import (parse_weather, buscar_ciudad, get_weather, WMO_CODES,
                     get_forecast, parse_forecast, get_weather_multiple)
from cache import CACHE_TTL, clear_cache
from display import mostrar_clima, mostrar_error, mostrar_pronostico, mostrar_comparativa


@pytest.fixture(autouse=True)
def limpiar_cache():
    """Limpia el caché antes y después de cada test para evitar interferencias."""
    clear_cache()
    yield
    clear_cache()


# ===========================================================
# Fixtures reutilizables
# ===========================================================

@pytest.fixture
def datos_clima_validos():
    return {
        "current": {
            "temperature_2m": 25.0,
            "apparent_temperature": 26.0,
            "relative_humidity_2m": 60,
            "wind_speed_10m": 10.5,
            "precipitation": 0.0,
            "weather_code": 0,
            "time": "2024-01-01T12:00",
        }
    }


@pytest.fixture
def resultado_ciudad_mock():
    return {
        "results": [
            {
                "name": "Guadalajara",
                "country": "Mexico",
                "latitude": 20.6597,
                "longitude": -103.3496,
                "timezone": "America/Mexico_City",
            }
        ]
    }


# ===========================================================
# CASOS VÁLIDOS — parse_weather
# ===========================================================

class TestParseWeatherValidos:

    def test_estructura_completa(self, datos_clima_validos):
        """Todos los campos requeridos están presentes en el resultado."""
        resultado = parse_weather(datos_clima_validos)
        campos = ["temperatura", "sensacion_termica", "humedad", "viento", "precipitacion", "condicion", "hora"]
        for campo in campos:
            assert campo in resultado, f"Falta el campo: {campo}"

    def test_valores_numericos_correctos(self, datos_clima_validos):
        resultado = parse_weather(datos_clima_validos)
        assert resultado["temperatura"] == 25.0
        assert resultado["sensacion_termica"] == 26.0
        assert resultado["humedad"] == 60
        assert resultado["viento"] == 10.5
        assert resultado["precipitacion"] == 0.0

    def test_condicion_despejado(self, datos_clima_validos):
        resultado = parse_weather(datos_clima_validos)
        assert resultado["condicion"] == "Despejado"

    def test_hora_preservada(self, datos_clima_validos):
        resultado = parse_weather(datos_clima_validos)
        assert resultado["hora"] == "2024-01-01T12:00"

    def test_temperatura_negativa(self):
        """Temperaturas bajo cero deben procesarse correctamente."""
        data = {
            "current": {
                "temperature_2m": -15.0,
                "apparent_temperature": -20.0,
                "relative_humidity_2m": 80,
                "wind_speed_10m": 30.0,
                "precipitation": 5.0,
                "weather_code": 75,
                "time": "2024-01-15T08:00",
            }
        }
        resultado = parse_weather(data)
        assert resultado["temperatura"] == -15.0
        assert resultado["sensacion_termica"] == -20.0
        assert resultado["condicion"] == "Nieve intensa"

    def test_precipitacion_con_lluvia(self):
        data = {
            "current": {
                "temperature_2m": 18.0,
                "apparent_temperature": 17.0,
                "relative_humidity_2m": 95,
                "wind_speed_10m": 20.0,
                "precipitation": 12.5,
                "weather_code": 65,
                "time": "2024-06-10T15:00",
            }
        }
        resultado = parse_weather(data)
        assert resultado["precipitacion"] == 12.5
        assert resultado["condicion"] == "Lluvia intensa"

    def test_todos_los_codigos_wmo_conocidos(self):
        """Cada código WMO válido debe retornar su descripción correspondiente."""
        for codigo, descripcion in WMO_CODES.items():
            data = {
                "current": {
                    "temperature_2m": 20.0,
                    "apparent_temperature": 20.0,
                    "relative_humidity_2m": 50,
                    "wind_speed_10m": 5.0,
                    "precipitation": 0.0,
                    "weather_code": codigo,
                    "time": "2024-01-01T12:00",
                }
            }
            resultado = parse_weather(data)
            assert resultado["condicion"] == descripcion, f"Fallo en código WMO {codigo}"


# ===========================================================
# CASOS INVÁLIDOS — parse_weather
# ===========================================================

class TestParseWeatherInvalidos:

    def test_codigo_wmo_desconocido(self):
        """Un código WMO no registrado debe retornar 'Desconocido'."""
        data = {
            "current": {
                "temperature_2m": 20.0,
                "apparent_temperature": 20.0,
                "relative_humidity_2m": 50,
                "wind_speed_10m": 5.0,
                "precipitation": 0.0,
                "weather_code": 999,
                "time": "2024-01-01T12:00",
            }
        }
        resultado = parse_weather(data)
        assert resultado["condicion"] == "Desconocido"

    def test_falta_clave_current(self):
        """Datos sin la clave 'current' deben lanzar KeyError."""
        with pytest.raises(KeyError):
            parse_weather({})

    def test_falta_campo_temperatura(self):
        """Falta 'temperature_2m' debe lanzar KeyError."""
        data = {
            "current": {
                "apparent_temperature": 20.0,
                "relative_humidity_2m": 50,
                "wind_speed_10m": 5.0,
                "precipitation": 0.0,
                "weather_code": 0,
                "time": "2024-01-01T12:00",
            }
        }
        with pytest.raises(KeyError):
            parse_weather(data)

    def test_datos_none(self):
        """Pasar None debe lanzar TypeError."""
        with pytest.raises((TypeError, AttributeError)):
            parse_weather(None)


# ===========================================================
# CASOS LÍMITE — parse_weather
# ===========================================================

class TestParseWeatherLimites:

    def test_temperatura_cero(self):
        """Exactamente 0 grados debe procesarse sin error."""
        data = {
            "current": {
                "temperature_2m": 0.0,
                "apparent_temperature": 0.0,
                "relative_humidity_2m": 0,
                "wind_speed_10m": 0.0,
                "precipitation": 0.0,
                "weather_code": 0,
                "time": "2024-01-01T00:00",
            }
        }
        resultado = parse_weather(data)
        assert resultado["temperatura"] == 0.0
        assert resultado["humedad"] == 0

    def test_humedad_maxima(self):
        """Humedad al 100% es válida."""
        data = {
            "current": {
                "temperature_2m": 25.0,
                "apparent_temperature": 27.0,
                "relative_humidity_2m": 100,
                "wind_speed_10m": 0.0,
                "precipitation": 0.0,
                "weather_code": 45,
                "time": "2024-01-01T06:00",
            }
        }
        resultado = parse_weather(data)
        assert resultado["humedad"] == 100
        assert resultado["condicion"] == "Neblina"

    def test_codigo_wmo_primer_valor(self):
        """Código WMO mínimo (0 = Despejado)."""
        data = {
            "current": {
                "temperature_2m": 30.0,
                "apparent_temperature": 32.0,
                "relative_humidity_2m": 20,
                "wind_speed_10m": 5.0,
                "precipitation": 0.0,
                "weather_code": 0,
                "time": "2024-07-01T14:00",
            }
        }
        resultado = parse_weather(data)
        assert resultado["condicion"] == "Despejado"

    def test_codigo_wmo_ultimo_valor(self):
        """Código WMO máximo registrado (99 = Tormenta con granizo)."""
        data = {
            "current": {
                "temperature_2m": 15.0,
                "apparent_temperature": 10.0,
                "relative_humidity_2m": 90,
                "wind_speed_10m": 80.0,
                "precipitation": 50.0,
                "weather_code": 99,
                "time": "2024-09-15T18:00",
            }
        }
        resultado = parse_weather(data)
        assert resultado["condicion"] == "Tormenta con granizo"

    def test_viento_muy_alto(self):
        """Velocidad de viento extrema debe procesarse sin error."""
        data = {
            "current": {
                "temperature_2m": 10.0,
                "apparent_temperature": -5.0,
                "relative_humidity_2m": 70,
                "wind_speed_10m": 200.0,
                "precipitation": 0.0,
                "weather_code": 3,
                "time": "2024-02-01T10:00",
            }
        }
        resultado = parse_weather(data)
        assert resultado["viento"] == 200.0

    def test_codigo_wmo_ausente_usa_default(self):
        """Si falta 'weather_code', debe usar 0 como default y retornar 'Despejado'."""
        data = {
            "current": {
                "temperature_2m": 22.0,
                "apparent_temperature": 22.0,
                "relative_humidity_2m": 55,
                "wind_speed_10m": 8.0,
                "precipitation": 0.0,
                "time": "2024-01-01T12:00",
                # weather_code omitido intencionalmente
            }
        }
        resultado = parse_weather(data)
        assert resultado["condicion"] == "Despejado"


# ===========================================================
# CASOS VÁLIDOS — buscar_ciudad (con mock HTTP)
# ===========================================================

class TestBuscarCiudadValidos:

    @patch("weather.requests.get")
    def test_ciudad_encontrada(self, mock_get, resultado_ciudad_mock):
        mock_response = MagicMock()
        mock_response.json.return_value = resultado_ciudad_mock
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        resultado = buscar_ciudad("Guadalajara")
        assert resultado["nombre"] == "Guadalajara"
        assert resultado["pais"] == "Mexico"
        assert resultado["lat"] == 20.6597
        assert resultado["lon"] == -103.3496
        assert resultado["timezone"] == "America/Mexico_City"

    @patch("weather.requests.get")
    def test_ciudad_sin_pais_usa_string_vacio(self, mock_get):
        """Si la API no retorna 'country', el campo debe ser cadena vacía."""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "results": [
                {
                    "name": "CiudadSinPais",
                    "latitude": 10.0,
                    "longitude": 20.0,
                }
            ]
        }
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        resultado = buscar_ciudad("CiudadSinPais")
        assert resultado["pais"] == ""
        assert resultado["timezone"] == "auto"

    @patch("weather.requests.get")
    def test_parametros_enviados_a_api(self, mock_get, resultado_ciudad_mock):
        """Verifica que se envíen los parámetros correctos a la API de geocodificación."""
        mock_response = MagicMock()
        mock_response.json.return_value = resultado_ciudad_mock
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        buscar_ciudad("Monterrey")
        llamada = mock_get.call_args
        params = llamada[1]["params"]
        assert params["name"] == "Monterrey"
        assert params["count"] == 1
        assert params["language"] == "es"


# ===========================================================
# CASOS INVÁLIDOS — buscar_ciudad (con mock HTTP)
# ===========================================================

class TestBuscarCiudadInvalidos:

    @patch("weather.requests.get")
    def test_ciudad_no_encontrada(self, mock_get):
        """API retorna lista vacía -> debe lanzar ValueError."""
        mock_response = MagicMock()
        mock_response.json.return_value = {"results": []}
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        with pytest.raises(ValueError, match="No se encontro la ciudad"):
            buscar_ciudad("XYZCiudadInexistente")

    @patch("weather.requests.get")
    def test_ciudad_resultados_none(self, mock_get):
        """API retorna None en 'results' -> debe lanzar ValueError."""
        mock_response = MagicMock()
        mock_response.json.return_value = {}
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        with pytest.raises(ValueError):
            buscar_ciudad("CiudadSinResultados")

    @patch("weather.requests.get")
    def test_error_de_conexion(self, mock_get):
        """Error de red debe propagarse como ConnectionError."""
        import requests as req
        mock_get.side_effect = req.exceptions.ConnectionError("Sin conexión")

        with pytest.raises(req.exceptions.ConnectionError):
            buscar_ciudad("Guadalajara")

    @patch("weather.requests.get")
    def test_timeout_de_conexion(self, mock_get):
        """Timeout debe propagarse correctamente."""
        import requests as req
        mock_get.side_effect = req.exceptions.Timeout("Tiempo de espera agotado")

        with pytest.raises(req.exceptions.Timeout):
            buscar_ciudad("Guadalajara")

    @patch("weather.requests.get")
    def test_error_http(self, mock_get):
        """Error HTTP (ej. 500) debe propagarse vía raise_for_status."""
        import requests as req
        mock_response = MagicMock()
        mock_response.raise_for_status.side_effect = req.exceptions.HTTPError("500 Server Error")
        mock_get.return_value = mock_response

        with pytest.raises(req.exceptions.HTTPError):
            buscar_ciudad("Guadalajara")


# ===========================================================
# CASOS LÍMITE — buscar_ciudad
# ===========================================================

class TestBuscarCiudadLimites:

    @patch("weather.requests.get")
    def test_nombre_ciudad_espacios(self, mock_get, resultado_ciudad_mock):
        """Ciudad con espacios en el nombre debe enviarse tal cual."""
        mock_response = MagicMock()
        mock_response.json.return_value = resultado_ciudad_mock
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        resultado = buscar_ciudad("Ciudad de Mexico")
        assert resultado is not None

    @patch("weather.requests.get")
    def test_nombre_ciudad_caracteres_especiales(self, mock_get, resultado_ciudad_mock):
        """Ciudad con acentos o ñ debe manejarse sin error."""
        mock_response = MagicMock()
        mock_response.json.return_value = resultado_ciudad_mock
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        resultado = buscar_ciudad("León")
        assert resultado is not None


# ===========================================================
# CASOS VÁLIDOS — get_weather (con mock HTTP)
# ===========================================================

class TestGetWeatherValidos:

    @patch("weather.requests.get")
    def test_respuesta_exitosa(self, mock_get):
        datos_api = {
            "current": {
                "temperature_2m": 28.0,
                "apparent_temperature": 30.0,
                "relative_humidity_2m": 65,
                "wind_speed_10m": 15.0,
                "precipitation": 0.0,
                "weather_code": 1,
                "time": "2024-06-01T14:00",
            }
        }
        mock_response = MagicMock()
        mock_response.json.return_value = datos_api
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        resultado = get_weather(20.6597, -103.3496, "America/Mexico_City")
        assert resultado["current"]["temperature_2m"] == 28.0

    @patch("weather.requests.get")
    def test_parametros_enviados_correctamente(self, mock_get):
        mock_response = MagicMock()
        mock_response.json.return_value = {"current": {}}
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        get_weather(19.4326, -99.1332, "America/Mexico_City")
        llamada = mock_get.call_args
        params = llamada[1]["params"]
        assert params["latitude"] == 19.4326
        assert params["longitude"] == -99.1332
        assert params["timezone"] == "America/Mexico_City"
        assert "temperature_2m" in params["current"]


# ===========================================================
# CASOS INVÁLIDOS — get_weather (con mock HTTP)
# ===========================================================

class TestGetWeatherInvalidos:

    @patch("weather.requests.get")
    def test_error_de_red(self, mock_get):
        import requests as req
        mock_get.side_effect = req.exceptions.ConnectionError()
        with pytest.raises(req.exceptions.ConnectionError):
            get_weather(20.0, -100.0)

    @patch("weather.requests.get")
    def test_timeout(self, mock_get):
        import requests as req
        mock_get.side_effect = req.exceptions.Timeout()
        with pytest.raises(req.exceptions.Timeout):
            get_weather(20.0, -100.0)


# ===========================================================
# CASOS LÍMITE — get_weather
# ===========================================================

class TestGetWeatherLimites:

    @patch("weather.requests.get")
    def test_coordenadas_cero(self, mock_get):
        """Coordenadas (0, 0) son válidas (Golfo de Guinea)."""
        mock_response = MagicMock()
        mock_response.json.return_value = {"current": {"temperature_2m": 27.0}}
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        resultado = get_weather(0.0, 0.0)
        assert resultado is not None

    @patch("weather.requests.get")
    def test_timezone_auto(self, mock_get):
        """El valor por defecto de timezone debe ser 'auto'."""
        mock_response = MagicMock()
        mock_response.json.return_value = {"current": {}}
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        get_weather(20.0, -100.0)
        params = mock_get.call_args[1]["params"]
        assert params["timezone"] == "auto"

    @patch("weather.requests.get")
    def test_coordenadas_extremas_polo_norte(self, mock_get):
        """Latitud 90 (Polo Norte) debe enviarse sin error."""
        mock_response = MagicMock()
        mock_response.json.return_value = {"current": {"temperature_2m": -40.0}}
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        resultado = get_weather(90.0, 0.0)
        assert resultado is not None

    @patch("weather.requests.get")
    def test_coordenadas_extremas_polo_sur(self, mock_get):
        """Latitud -90 (Polo Sur) debe enviarse sin error."""
        mock_response = MagicMock()
        mock_response.json.return_value = {"current": {"temperature_2m": -60.0}}
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        resultado = get_weather(-90.0, 180.0)
        assert resultado is not None


# ===========================================================
# CASOS VÁLIDOS — display (mostrar_clima / mostrar_error)
# ===========================================================

class TestDisplayValidos:

    def test_mostrar_clima_contiene_ciudad(self, capsys, datos_clima_validos):
        datos = parse_weather(datos_clima_validos)
        mostrar_clima(datos, "Guadalajara, Mexico")
        salida = capsys.readouterr().out
        assert "Guadalajara, Mexico" in salida

    def test_mostrar_clima_contiene_temperatura(self, capsys, datos_clima_validos):
        datos = parse_weather(datos_clima_validos)
        mostrar_clima(datos, "Guadalajara")
        salida = capsys.readouterr().out
        assert "25.0" in salida

    def test_mostrar_clima_contiene_condicion(self, capsys, datos_clima_validos):
        datos = parse_weather(datos_clima_validos)
        mostrar_clima(datos, "Guadalajara")
        salida = capsys.readouterr().out
        assert "Despejado" in salida

    def test_mostrar_clima_contiene_humedad(self, capsys, datos_clima_validos):
        datos = parse_weather(datos_clima_validos)
        mostrar_clima(datos, "Guadalajara")
        salida = capsys.readouterr().out
        assert "60" in salida

    def test_mostrar_clima_ciudad_por_defecto(self, capsys, datos_clima_validos):
        datos = parse_weather(datos_clima_validos)
        mostrar_clima(datos)  # sin pasar ciudad
        salida = capsys.readouterr().out
        assert "Zapopan, Jalisco" in salida

    def test_mostrar_error_formato(self, capsys):
        mostrar_error("Ciudad no encontrada")
        salida = capsys.readouterr().out
        assert "[ERROR]" in salida
        assert "Ciudad no encontrada" in salida


# ===========================================================
# CASOS INVÁLIDOS — display
# ===========================================================

class TestDisplayInvalidos:

    def test_mostrar_clima_falta_clave(self):
        """Diccionario incompleto debe lanzar KeyError."""
        with pytest.raises(KeyError):
            mostrar_clima({"temperatura": 25.0})  # faltan claves

    def test_mostrar_error_mensaje_vacio(self, capsys):
        """Error con mensaje vacío debe mostrar '[ERROR]' sin romper."""
        mostrar_error("")
        salida = capsys.readouterr().out
        assert "[ERROR]" in salida


# ===========================================================
# CASOS LÍMITE — display
# ===========================================================

class TestDisplayLimites:

    def test_mostrar_clima_temperatura_negativa(self, capsys):
        datos = {
            "temperatura": -30.0,
            "sensacion_termica": -40.0,
            "humedad": 85,
            "viento": 60.0,
            "precipitacion": 0.0,
            "condicion": "Nieve intensa",
            "hora": "2024-01-01T00:00",
        }
        mostrar_clima(datos, "Siberia")
        salida = capsys.readouterr().out
        assert "-30.0" in salida
        assert "Nieve intensa" in salida

    def test_mostrar_clima_nombre_ciudad_largo(self, capsys):
        datos = {
            "temperatura": 20.0,
            "sensacion_termica": 20.0,
            "humedad": 50,
            "viento": 5.0,
            "precipitacion": 0.0,
            "condicion": "Despejado",
            "hora": "2024-01-01T12:00",
        }
        ciudad_larga = "A" * 100
        mostrar_clima(datos, ciudad_larga)
        salida = capsys.readouterr().out
        assert ciudad_larga in salida

    def test_mostrar_error_mensaje_muy_largo(self, capsys):
        mensaje = "Error " * 100
        mostrar_error(mensaje)
        salida = capsys.readouterr().out
        assert "[ERROR]" in salida


# ===========================================================
# CACHÉ — get_weather y buscar_ciudad
# ===========================================================

class TestCacheGetWeather:

    @patch("weather.requests.get")
    def test_hit_no_llama_api(self, mock_get):
        """Segunda llamada con mismas coordenadas no debe contactar la API."""
        mock_response = MagicMock()
        mock_response.json.return_value = {"current": {"temperature_2m": 25.0}}
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        get_weather(20.0, -100.0)
        get_weather(20.0, -100.0)

        assert mock_get.call_count == 1

    @patch("weather.requests.get")
    def test_miss_llama_api(self, mock_get):
        """Coordenadas distintas deben generar peticiones independientes."""
        mock_response = MagicMock()
        mock_response.json.return_value = {"current": {"temperature_2m": 20.0}}
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        get_weather(20.0, -100.0)
        get_weather(19.0, -99.0)

        assert mock_get.call_count == 2

    @patch("weather.requests.get")
    def test_hit_retorna_mismos_datos(self, mock_get):
        """El caché debe devolver exactamente los mismos datos de la primera llamada."""
        datos = {"current": {"temperature_2m": 28.5, "weather_code": 1}}
        mock_response = MagicMock()
        mock_response.json.return_value = datos
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        primera = get_weather(20.0, -100.0)
        segunda = get_weather(20.0, -100.0)

        assert primera == segunda

    @patch("cache.time.time")
    @patch("weather.requests.get")
    def test_expiracion_vuelve_a_llamar_api(self, mock_get, mock_time):
        """Tras CACHE_TTL segundos el caché expira y se vuelve a llamar la API."""
        mock_response = MagicMock()
        mock_response.json.return_value = {"current": {"temperature_2m": 22.0}}
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        mock_time.return_value = 0
        get_weather(20.0, -100.0)

        mock_time.return_value = CACHE_TTL + 1
        get_weather(20.0, -100.0)

        assert mock_get.call_count == 2

    @patch("cache.time.time")
    @patch("weather.requests.get")
    def test_dentro_de_ttl_no_expira(self, mock_get, mock_time):
        """Antes de CACHE_TTL el caché sigue siendo válido."""
        mock_response = MagicMock()
        mock_response.json.return_value = {"current": {"temperature_2m": 22.0}}
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        mock_time.return_value = 0
        get_weather(20.0, -100.0)

        mock_time.return_value = CACHE_TTL - 1
        get_weather(20.0, -100.0)

        assert mock_get.call_count == 1


class TestCacheBuscarCiudad:

    @patch("weather.requests.get")
    def test_hit_ciudad_no_llama_api(self, mock_get, resultado_ciudad_mock):
        """Segunda búsqueda de la misma ciudad no debe contactar la API."""
        mock_response = MagicMock()
        mock_response.json.return_value = resultado_ciudad_mock
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        buscar_ciudad("Guadalajara")
        buscar_ciudad("Guadalajara")

        assert mock_get.call_count == 1

    @patch("weather.requests.get")
    def test_hit_ciudad_case_insensitive(self, mock_get, resultado_ciudad_mock):
        """El caché debe ser insensible a mayúsculas/minúsculas."""
        mock_response = MagicMock()
        mock_response.json.return_value = resultado_ciudad_mock
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        buscar_ciudad("guadalajara")
        buscar_ciudad("GUADALAJARA")

        assert mock_get.call_count == 1

    @patch("weather.requests.get")
    def test_ciudad_no_encontrada_no_se_cachea(self, mock_get):
        """Un ValueError (ciudad inexistente) no debe almacenarse en caché."""
        mock_response = MagicMock()
        mock_response.json.return_value = {"results": []}
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        with pytest.raises(ValueError):
            buscar_ciudad("XYZInexistente")
        with pytest.raises(ValueError):
            buscar_ciudad("XYZInexistente")

        assert mock_get.call_count == 2


# ===========================================================
# Fixture compartida para pronóstico
# ===========================================================

@pytest.fixture
def datos_forecast_mock():
    return {
        "daily": {
            "time":                ["2024-06-01", "2024-06-02", "2024-06-03", "2024-06-04", "2024-06-05"],
            "temperature_2m_max":  [30.0, 28.5, 27.0, 31.0, 29.0],
            "temperature_2m_min":  [18.0, 17.5, 16.0, 19.0, 17.0],
            "weather_code":        [0, 1, 61, 3, 80],
            "precipitation_sum":   [0.0, 0.0, 12.5, 0.5, 3.0],
            "wind_speed_10m_max":  [15.0, 20.0, 35.0, 10.0, 25.0],
        }
    }


# ===========================================================
# CASOS VÁLIDOS — parse_forecast
# ===========================================================

class TestParseForecastValidos:

    def test_retorna_lista_de_5_dias(self, datos_forecast_mock):
        resultado = parse_forecast(datos_forecast_mock)
        assert len(resultado) == 5

    def test_estructura_de_cada_dia(self, datos_forecast_mock):
        """Cada día debe tener exactamente los 6 campos requeridos."""
        campos = {"fecha", "temp_max", "temp_min", "condicion", "precipitacion", "viento_max"}
        for dia in parse_forecast(datos_forecast_mock):
            assert set(dia.keys()) == campos

    def test_valores_primer_dia(self, datos_forecast_mock):
        dias = parse_forecast(datos_forecast_mock)
        assert dias[0]["fecha"] == "2024-06-01"
        assert dias[0]["temp_max"] == 30.0
        assert dias[0]["temp_min"] == 18.0
        assert dias[0]["condicion"] == "Despejado"
        assert dias[0]["precipitacion"] == 0.0
        assert dias[0]["viento_max"] == 15.0

    def test_condicion_lluvia(self, datos_forecast_mock):
        """Código WMO 61 debe traducirse a 'Lluvia ligera'."""
        dias = parse_forecast(datos_forecast_mock)
        assert dias[2]["condicion"] == "Lluvia ligera"

    def test_condicion_chubascos(self, datos_forecast_mock):
        """Código WMO 80 debe traducirse a 'Chubascos ligeros'."""
        dias = parse_forecast(datos_forecast_mock)
        assert dias[4]["condicion"] == "Chubascos ligeros"

    def test_todos_los_codigos_wmo_en_pronostico(self):
        """Cada código WMO conocido debe traducirse correctamente en el pronóstico."""
        for codigo, descripcion in WMO_CODES.items():
            data = {
                "daily": {
                    "time": ["2024-01-01"],
                    "temperature_2m_max": [20.0],
                    "temperature_2m_min": [10.0],
                    "weather_code": [codigo],
                    "precipitation_sum": [0.0],
                    "wind_speed_10m_max": [5.0],
                }
            }
            dias = parse_forecast(data)
            assert dias[0]["condicion"] == descripcion


# ===========================================================
# CASOS INVÁLIDOS — parse_forecast
# ===========================================================

class TestParseForecastInvalidos:

    def test_codigo_wmo_desconocido(self):
        data = {
            "daily": {
                "time": ["2024-01-01"],
                "temperature_2m_max": [20.0],
                "temperature_2m_min": [10.0],
                "weather_code": [999],
                "precipitation_sum": [0.0],
                "wind_speed_10m_max": [5.0],
            }
        }
        dias = parse_forecast(data)
        assert dias[0]["condicion"] == "Desconocido"

    def test_falta_clave_daily(self):
        with pytest.raises(KeyError):
            parse_forecast({})

    def test_datos_none(self):
        with pytest.raises((TypeError, AttributeError)):
            parse_forecast(None)

    def test_falta_sublista_requerida(self):
        data = {
            "daily": {
                "time": ["2024-01-01"],
                # faltan el resto de sublistas
            }
        }
        with pytest.raises(KeyError):
            parse_forecast(data)


# ===========================================================
# CASOS LÍMITE — parse_forecast
# ===========================================================

class TestParseForecastLimites:

    def test_un_solo_dia(self):
        """parse_forecast debe funcionar con cualquier cantidad de días."""
        data = {
            "daily": {
                "time": ["2024-01-01"],
                "temperature_2m_max": [5.0],
                "temperature_2m_min": [-3.0],
                "weather_code": [75],
                "precipitation_sum": [20.0],
                "wind_speed_10m_max": [80.0],
            }
        }
        dias = parse_forecast(data)
        assert len(dias) == 1
        assert dias[0]["condicion"] == "Nieve intensa"

    def test_precipitacion_cero(self, datos_forecast_mock):
        dias = parse_forecast(datos_forecast_mock)
        assert dias[0]["precipitacion"] == 0.0

    def test_temp_max_igual_a_min(self):
        """Temperatura máxima igual a la mínima es válida."""
        data = {
            "daily": {
                "time": ["2024-07-01"],
                "temperature_2m_max": [35.0],
                "temperature_2m_min": [35.0],
                "weather_code": [0],
                "precipitation_sum": [0.0],
                "wind_speed_10m_max": [0.0],
            }
        }
        dias = parse_forecast(data)
        assert dias[0]["temp_max"] == dias[0]["temp_min"]


# ===========================================================
# CASOS VÁLIDOS — get_forecast (con mock HTTP)
# ===========================================================

class TestGetForecastValidos:

    @patch("weather.requests.get")
    def test_respuesta_exitosa(self, mock_get, datos_forecast_mock):
        mock_response = MagicMock()
        mock_response.json.return_value = datos_forecast_mock
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        resultado = get_forecast(20.6597, -103.3496, "America/Mexico_City")
        assert "daily" in resultado

    @patch("weather.requests.get")
    def test_parametros_enviados(self, mock_get, datos_forecast_mock):
        """Verifica que se soliciten exactamente los campos necesarios."""
        mock_response = MagicMock()
        mock_response.json.return_value = datos_forecast_mock
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        get_forecast(20.0, -100.0, "America/Mexico_City")
        params = mock_get.call_args[1]["params"]

        assert params["forecast_days"] == 5
        assert params["latitude"] == 20.0
        assert params["longitude"] == -100.0
        assert "temperature_2m_max" in params["daily"]
        assert "temperature_2m_min" in params["daily"]
        assert "weather_code" in params["daily"]
        assert "precipitation_sum" in params["daily"]
        assert "wind_speed_10m_max" in params["daily"]

    @patch("weather.requests.get")
    def test_cache_hit_no_llama_api(self, mock_get, datos_forecast_mock):
        """Segunda llamada con mismas coordenadas usa el caché."""
        mock_response = MagicMock()
        mock_response.json.return_value = datos_forecast_mock
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        get_forecast(20.0, -100.0)
        get_forecast(20.0, -100.0)

        assert mock_get.call_count == 1


# ===========================================================
# CASOS INVÁLIDOS — get_forecast (con mock HTTP)
# ===========================================================

class TestGetForecastInvalidos:

    @patch("weather.requests.get")
    def test_error_de_red(self, mock_get):
        import requests as req
        mock_get.side_effect = req.exceptions.ConnectionError()
        with pytest.raises(req.exceptions.ConnectionError):
            get_forecast(20.0, -100.0)

    @patch("weather.requests.get")
    def test_timeout(self, mock_get):
        import requests as req
        mock_get.side_effect = req.exceptions.Timeout()
        with pytest.raises(req.exceptions.Timeout):
            get_forecast(20.0, -100.0)

    @patch("weather.requests.get")
    def test_error_http(self, mock_get):
        import requests as req
        mock_response = MagicMock()
        mock_response.raise_for_status.side_effect = req.exceptions.HTTPError("404")
        mock_get.return_value = mock_response
        with pytest.raises(req.exceptions.HTTPError):
            get_forecast(20.0, -100.0)


# ===========================================================
# CASOS VÁLIDOS — mostrar_pronostico (display)
# ===========================================================

class TestMostrarPronosticoValidos:

    def test_contiene_nombre_ciudad(self, capsys, datos_forecast_mock):
        dias = parse_forecast(datos_forecast_mock)
        mostrar_pronostico(dias, "Guadalajara, Mexico")
        salida = capsys.readouterr().out
        assert "Guadalajara, Mexico" in salida

    def test_contiene_todas_las_fechas(self, capsys, datos_forecast_mock):
        dias = parse_forecast(datos_forecast_mock)
        mostrar_pronostico(dias, "Guadalajara")
        salida = capsys.readouterr().out
        for dia in dias:
            assert dia["fecha"] in salida

    def test_contiene_condiciones(self, capsys, datos_forecast_mock):
        dias = parse_forecast(datos_forecast_mock)
        mostrar_pronostico(dias, "Guadalajara")
        salida = capsys.readouterr().out
        assert "Despejado" in salida
        assert "Lluvia ligera" in salida

    def test_ciudad_por_defecto(self, capsys, datos_forecast_mock):
        dias = parse_forecast(datos_forecast_mock)
        mostrar_pronostico(dias)
        salida = capsys.readouterr().out
        assert "Zapopan, Jalisco" in salida

    def test_cinco_filas_de_datos(self, capsys, datos_forecast_mock):
        dias = parse_forecast(datos_forecast_mock)
        mostrar_pronostico(dias, "Guadalajara")
        salida = capsys.readouterr().out
        assert salida.count("2024-06-0") == 5


# ===========================================================
# CASOS INVÁLIDOS — mostrar_pronostico (display)
# ===========================================================

class TestMostrarPronosticoInvalidos:

    def test_lista_vacia_no_rompe(self, capsys):
        """Lista vacía debe imprimir encabezado sin filas, sin lanzar error."""
        mostrar_pronostico([], "Guadalajara")
        salida = capsys.readouterr().out
        assert "Pronostico" in salida

    def test_dia_con_clave_faltante(self):
        """Dict incompleto debe lanzar KeyError."""
        with pytest.raises(KeyError):
            mostrar_pronostico([{"fecha": "2024-01-01"}], "Ciudad")


# ===========================================================
# Fixture compartida para comparativa
# ===========================================================

@pytest.fixture
def resultado_ok():
    return {
        "ciudad": "Guadalajara",
        "ok": True,
        "nombre": "Guadalajara, Mexico",
        "pais": "Mexico",
        "datos": {
            "temperatura": 28.0,
            "sensacion_termica": 30.0,
            "humedad": 65,
            "viento": 15.0,
            "precipitacion": 0.0,
            "condicion": "Despejado",
            "hora": "2024-06-01T14:00",
        },
    }


@pytest.fixture
def resultado_error():
    return {
        "ciudad": "XYZInexistente",
        "ok": False,
        "error": "No se encontro la ciudad: 'XYZInexistente'",
    }


def _mock_buscar(nombre, datos_ciudad, datos_clima):
    """Helper: configura mocks de requests para buscar_ciudad y get_weather."""
    pass  # los tests usan patch directamente


# ===========================================================
# CASOS VÁLIDOS — get_weather_multiple
# ===========================================================

class TestGetWeatherMultipleValidos:

    @patch("weather.requests.get")
    def test_una_ciudad_exitosa(self, mock_get, resultado_ciudad_mock):
        raw_clima = {
            "current": {
                "temperature_2m": 28.0, "apparent_temperature": 30.0,
                "relative_humidity_2m": 65, "wind_speed_10m": 15.0,
                "precipitation": 0.0, "weather_code": 0, "time": "2024-06-01T14:00",
            }
        }
        mock_response = MagicMock()
        mock_response.raise_for_status.return_value = None
        mock_response.json.side_effect = [resultado_ciudad_mock, raw_clima]
        mock_get.return_value = mock_response

        resultados = get_weather_multiple(["Guadalajara"])
        assert len(resultados) == 1
        assert resultados[0]["ok"] is True
        assert resultados[0]["datos"]["temperatura"] == 28.0

    @patch("weather.requests.get")
    def test_multiples_ciudades_exitosas(self, mock_get, resultado_ciudad_mock):
        raw_clima = {
            "current": {
                "temperature_2m": 20.0, "apparent_temperature": 19.0,
                "relative_humidity_2m": 70, "wind_speed_10m": 10.0,
                "precipitation": 0.0, "weather_code": 1, "time": "2024-06-01T14:00",
            }
        }
        mock_response = MagicMock()
        mock_response.raise_for_status.return_value = None
        mock_response.json.side_effect = [
            resultado_ciudad_mock, raw_clima,
            resultado_ciudad_mock, raw_clima,
        ]
        mock_get.return_value = mock_response

        resultados = get_weather_multiple(["Guadalajara", "Monterrey"])
        assert len(resultados) == 2
        assert all(r["ok"] for r in resultados)

    @patch("weather.requests.get")
    def test_estructura_resultado_exitoso(self, mock_get, resultado_ciudad_mock):
        raw_clima = {
            "current": {
                "temperature_2m": 25.0, "apparent_temperature": 26.0,
                "relative_humidity_2m": 60, "wind_speed_10m": 12.0,
                "precipitation": 0.0, "weather_code": 0, "time": "2024-06-01T12:00",
            }
        }
        mock_response = MagicMock()
        mock_response.raise_for_status.return_value = None
        mock_response.json.side_effect = [resultado_ciudad_mock, raw_clima]
        mock_get.return_value = mock_response

        r = get_weather_multiple(["Guadalajara"])[0]
        assert "ciudad" in r
        assert "ok" in r
        assert "nombre" in r
        assert "datos" in r
        assert r["ok"] is True


# ===========================================================
# CASOS INVÁLIDOS — get_weather_multiple
# ===========================================================

class TestGetWeatherMultipleInvalidos:

    @patch("weather.requests.get")
    def test_ciudad_no_encontrada_registra_error(self, mock_get):
        """Ciudad inexistente produce ok=False sin detener las demás."""
        mock_response = MagicMock()
        mock_response.raise_for_status.return_value = None
        mock_response.json.return_value = {"results": []}
        mock_get.return_value = mock_response

        resultados = get_weather_multiple(["XYZNoExiste"])
        assert resultados[0]["ok"] is False
        assert "error" in resultados[0]

    @patch("weather.requests.get")
    def test_mezcla_exitosa_y_fallida(self, mock_get, resultado_ciudad_mock):
        """Una ciudad fallida no impide procesar las demás."""
        import requests as req
        raw_clima = {
            "current": {
                "temperature_2m": 20.0, "apparent_temperature": 19.0,
                "relative_humidity_2m": 70, "wind_speed_10m": 10.0,
                "precipitation": 0.0, "weather_code": 0, "time": "2024-06-01T14:00",
            }
        }
        mock_response_ok = MagicMock()
        mock_response_ok.raise_for_status.return_value = None
        mock_response_ok.json.side_effect = [resultado_ciudad_mock, raw_clima]

        mock_response_fail = MagicMock()
        mock_response_fail.raise_for_status.return_value = None
        mock_response_fail.json.return_value = {"results": []}

        mock_get.side_effect = [
            mock_response_fail,   # ciudad inválida → sin resultados
            mock_response_ok,     # geocoding ciudad válida
            mock_response_ok,     # clima ciudad válida
        ]

        resultados = get_weather_multiple(["NoExiste", "Guadalajara"])
        assert len(resultados) == 2
        assert resultados[0]["ok"] is False
        assert resultados[1]["ok"] is True

    @patch("weather.requests.get")
    def test_error_de_red_registra_error(self, mock_get):
        """ConnectionError en una ciudad se registra como ok=False."""
        import requests as req
        mock_get.side_effect = req.exceptions.ConnectionError()
        resultados = get_weather_multiple(["Guadalajara"])
        assert resultados[0]["ok"] is False
        assert "conexion" in resultados[0]["error"].lower()

    @patch("weather.requests.get")
    def test_timeout_registra_error(self, mock_get):
        import requests as req
        mock_get.side_effect = req.exceptions.Timeout()
        resultados = get_weather_multiple(["Guadalajara"])
        assert resultados[0]["ok"] is False
        assert "espera" in resultados[0]["error"].lower()


# ===========================================================
# CASOS LÍMITE — get_weather_multiple
# ===========================================================

class TestGetWeatherMultipleLimites:

    def test_lista_vacia_devuelve_lista_vacia(self):
        assert get_weather_multiple([]) == []

    def test_entradas_solo_espacios_se_ignoran(self):
        assert get_weather_multiple(["  ", "", "   "]) == []

    @patch("weather.requests.get")
    def test_una_sola_ciudad(self, mock_get, resultado_ciudad_mock):
        raw_clima = {
            "current": {
                "temperature_2m": 25.0, "apparent_temperature": 25.0,
                "relative_humidity_2m": 50, "wind_speed_10m": 5.0,
                "precipitation": 0.0, "weather_code": 0, "time": "2024-01-01T12:00",
            }
        }
        mock_response = MagicMock()
        mock_response.raise_for_status.return_value = None
        mock_response.json.side_effect = [resultado_ciudad_mock, raw_clima]
        mock_get.return_value = mock_response

        resultados = get_weather_multiple(["Guadalajara"])
        assert len(resultados) == 1


# ===========================================================
# CASOS VÁLIDOS — mostrar_comparativa (display)
# ===========================================================

class TestMostrarComparativaValidos:

    def test_contiene_nombre_ciudad(self, capsys, resultado_ok):
        mostrar_comparativa([resultado_ok])
        salida = capsys.readouterr().out
        assert "Guadalajara, Mexico" in salida

    def test_contiene_temperatura(self, capsys, resultado_ok):
        mostrar_comparativa([resultado_ok])
        salida = capsys.readouterr().out
        assert "28.0" in salida

    def test_contiene_condicion(self, capsys, resultado_ok):
        mostrar_comparativa([resultado_ok])
        salida = capsys.readouterr().out
        assert "Despejado" in salida

    def test_ciudad_fallida_muestra_error(self, capsys, resultado_error):
        mostrar_comparativa([resultado_error])
        salida = capsys.readouterr().out
        assert "[ERROR]" in salida
        assert "XYZInexistente" in salida

    def test_mezcla_exitosa_y_fallida(self, capsys, resultado_ok, resultado_error):
        mostrar_comparativa([resultado_ok, resultado_error])
        salida = capsys.readouterr().out
        assert "Guadalajara, Mexico" in salida
        assert "[ERROR]" in salida

    def test_multiples_ciudades_todas_presentes(self, capsys):
        resultados = [
            {
                "ciudad": c, "ok": True, "nombre": f"{c}, Pais", "pais": "Pais",
                "datos": {
                    "temperatura": 20.0, "sensacion_termica": 19.0, "humedad": 50,
                    "viento": 10.0, "precipitacion": 0.0, "condicion": "Despejado",
                    "hora": "2024-01-01T12:00",
                },
            }
            for c in ["CiudadA, Pais", "CiudadB, Pais", "CiudadC, Pais"]
        ]
        mostrar_comparativa(resultados)
        salida = capsys.readouterr().out
        for r in resultados:
            assert r["nombre"] in salida


# ===========================================================
# CASOS INVÁLIDOS — mostrar_comparativa (display)
# ===========================================================

class TestMostrarComparativaInvalidos:

    def test_lista_vacia_no_rompe(self, capsys):
        mostrar_comparativa([])
        salida = capsys.readouterr().out
        assert "Sin resultados" in salida

    def test_resultado_ok_sin_datos_lanza_key_error(self):
        r = {"ciudad": "A", "ok": True, "nombre": "A, B"}  # sin "datos"
        with pytest.raises(KeyError):
            mostrar_comparativa([r])

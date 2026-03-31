import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from weather import parse_weather, WMO_CODES


def test_parse_weather_estructura():
    datos_mock = {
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

    resultado = parse_weather(datos_mock)

    assert resultado["temperatura"] == 25.0
    assert resultado["humedad"] == 60
    assert resultado["condicion"] == "Despejado"
    assert resultado["viento"] == 10.5


def test_wmo_codigo_desconocido():
    datos_mock = {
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

    resultado = parse_weather(datos_mock)
    assert resultado["condicion"] == "Desconocido"

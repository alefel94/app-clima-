import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from display import mostrar_clima


def test_mostrar_clima_sin_error(capsys):
    datos = {
        "temperatura": 28.0,
        "sensacion_termica": 30.0,
        "humedad": 55,
        "viento": 12.0,
        "precipitacion": 0.0,
        "condicion": "Despejado",
        "hora": "2024-06-01T14:00",
    }

    mostrar_clima(datos)
    captured = capsys.readouterr()

    assert "Zapopan" in captured.out
    assert "28.0" in captured.out
    assert "Despejado" in captured.out

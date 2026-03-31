import logging
import pathlib
import requests
from weather import (buscar_ciudad, get_weather, parse_weather,
                     get_forecast, parse_forecast, get_weather_multiple)
from display import mostrar_clima, mostrar_pronostico, mostrar_comparativa, mostrar_error

# ── Configurar log ────────────────────────────────────────────
LOG_FILE = pathlib.Path.home() / "weather_queries.log"
logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    encoding="utf-8",
)

def log_ok(ciudad: str, detalle: str = "") -> None:
    logging.info(f"OK | {ciudad} | {detalle}")

def log_error(ciudad: str, motivo: str) -> None:
    logging.error(f"ERROR | {ciudad} | {motivo}")


def main():
    print("=== Aplicacion del Clima ===")
    print("Ingresa una ciudad o varias separadas por coma (ej: Tokyo, Paris, Lima):")
    entrada = input("> ").strip()

    if not entrada:
        mostrar_error("Debes ingresar al menos una ciudad.")
        log_error("(vacío)", "Entrada vacía")
        return

    nombres = [n.strip() for n in entrada.split(",") if n.strip()]

    if len(nombres) > 1:
        # ── Modo comparativo ──────────────────────────────────────
        print(f"Buscando clima para {len(nombres)} ciudades...")
        resultados = get_weather_multiple(nombres)
        mostrar_comparativa(resultados)
        for r in resultados:
            if r["ok"]:
                log_ok(r["ciudad"], f"{r['datos']['temperatura']}°C, {r['datos']['condicion']}")
            else:
                log_error(r["ciudad"], r["error"])
    else:
        # ── Modo individual con pronóstico ────────────────────────
        nombre = nombres[0]
        print(f"Buscando '{nombre}'...")
        try:
            ciudad = buscar_ciudad(nombre)
            nombre_completo = f"{ciudad['nombre']}, {ciudad['pais']}"
            print(f"Ciudad encontrada: {nombre_completo}")
            print("Obteniendo datos meteorologicos...")

            raw_actual = get_weather(ciudad["lat"], ciudad["lon"], ciudad["timezone"])
            datos = parse_weather(raw_actual)
            mostrar_clima(datos, nombre_completo)
            log_ok(nombre_completo, f"{datos['temperatura']}°C, {datos['condicion']}")

            raw_forecast = get_forecast(ciudad["lat"], ciudad["lon"], ciudad["timezone"])
            dias = parse_forecast(raw_forecast)
            mostrar_pronostico(dias, nombre_completo)

        except ValueError as e:
            mostrar_error(str(e))
            log_error(nombre, str(e))
        except requests.exceptions.ConnectionError:
            mostrar_error("No se pudo conectar a la API. Verifica tu conexion a internet.")
            log_error(nombre, "ConnectionError")
        except requests.exceptions.Timeout:
            mostrar_error("La solicitud tardo demasiado. Intenta de nuevo.")
            log_error(nombre, "Timeout")
        except requests.exceptions.HTTPError as e:
            mostrar_error(f"Error de la API: {e}")
            log_error(nombre, f"HTTPError: {e}")
        except KeyError as e:
            mostrar_error(f"Formato inesperado en la respuesta: {e}")
            log_error(nombre, f"KeyError: {e}")


if __name__ == "__main__":
    main()

def _barra(valor: float, maximo: float, ancho: int = 20) -> str:
    """Genera una barra de progreso proporcional al valor sobre el máximo."""
    relleno = int((valor / maximo) * ancho) if maximo > 0 else 0
    relleno = min(relleno, ancho)
    return f"[{'#' * relleno}{'.' * (ancho - relleno)}]"


def _nivel_humedad(humedad: int) -> str:
    if humedad < 30:
        return "Baja"
    if humedad < 60:
        return "Confortable"
    if humedad < 80:
        return "Alta"
    return "Muy alta"


def _nivel_viento(viento: float) -> str:
    if viento < 20:
        return "Calma"
    if viento < 40:
        return "Brisa"
    if viento < 70:
        return "Viento fuerte"
    return "Tormenta"


def mostrar_clima(datos: dict, ciudad: str = "Zapopan, Jalisco") -> None:
    """
    Muestra el clima actual en un formato visual con barras de contexto.

    Incluye barras proporcionales para humedad, viento y precipitación,
    e indicadores textuales de nivel para facilitar la interpretación
    sin necesidad de conocer los valores exactos de referencia.

    Parameters
    ----------
    datos : dict
        Resultado de ``parse_weather`` con las claves: ``condicion``,
        ``temperatura``, ``sensacion_termica``, ``humedad``, ``viento``,
        ``precipitacion`` y ``hora``.
    ciudad : str, optional
        Nombre de la ciudad para el encabezado.
    """
    ancho = 44
    print()
    print("=" * ancho)
    print(f"  Clima actual — {ciudad}")
    print("=" * ancho)

    # ── Temperatura ───────────────────────────────────────────
    print(f"  Condicion   : {datos['condicion']}")
    print(f"  Temperatura : {datos['temperatura']:.1f} °C  "
          f"(sensacion {datos['sensacion_termica']:.1f} °C)")

    # ── Humedad con barra y nivel ─────────────────────────────
    hum   = datos["humedad"]
    nivel = _nivel_humedad(hum)
    barra = _barra(hum, 100)
    print(f"  Humedad     : {hum:3}%  {barra}  {nivel}")

    # ── Viento con barra (ref. 100 km/h) y descriptor ────────
    viento    = datos["viento"]
    desc_viento = _nivel_viento(viento)
    barra_v   = _barra(viento, 100)
    print(f"  Viento      : {viento:5.1f} km/h  {barra_v}  {desc_viento}")

    # ── Precipitación con barra (ref. 50 mm) ─────────────────
    precip  = datos["precipitacion"]
    barra_p = _barra(precip, 50)
    print(f"  Precipitacion: {precip:4.1f} mm   {barra_p}")

    print(f"  Actualizado : {datos['hora']}")
    print("=" * ancho)
    print()


def mostrar_pronostico(dias: list, ciudad: str = "Zapopan, Jalisco") -> None:
    """
    Muestra el pronóstico de 5 días en un formato tabular claro.

    Parameters
    ----------
    dias : list[dict]
        Lista de dicts tal como la devuelve ``parse_forecast``. Cada dict
        debe tener las claves: ``fecha``, ``temp_max``, ``temp_min``,
        ``condicion``, ``precipitacion`` y ``viento_max``.
    ciudad : str, optional
        Nombre de la ciudad para el encabezado. Por defecto: ``"Zapopan, Jalisco"``.

    Example
    -------
    >>> dias = parse_forecast(get_forecast(20.66, -103.35, "America/Mexico_City"))
    >>> mostrar_pronostico(dias, "Guadalajara, Mexico")
    """
    ancho = 58
    print()
    print("=" * ancho)
    print(f"  Pronostico 5 dias — {ciudad}")
    print("=" * ancho)
    print(f"  {'Fecha':<12} {'Cond.':<22} {'Max':>5} {'Min':>5} {'Lluv':>6} {'Viento':>7}")
    print(f"  {'':<12} {'':<22} {'°C':>5} {'°C':>5} {'mm':>6} {'km/h':>7}")
    print("-" * ancho)
    for dia in dias:
        condicion = dia["condicion"][:21]
        print(
            f"  {dia['fecha']:<12}"
            f" {condicion:<22}"
            f" {dia['temp_max']:>4.1f}°"
            f" {dia['temp_min']:>4.1f}°"
            f" {dia['precipitacion']:>5.1f}"
            f" {dia['viento_max']:>6.1f}"
        )
    print("=" * ancho)
    print()


def mostrar_comparativa(resultados: list) -> None:
    """
    Muestra el clima de varias ciudades en una tabla comparativa alineada.

    Imprime una fila por ciudad exitosa y una línea de error para las que
    fallaron. Las columnas se ajustan al nombre más largo para mantener
    la alineación independientemente del número de ciudades.

    Parameters
    ----------
    resultados : list[dict]
        Lista tal como la devuelve :func:`get_weather_multiple`. Cada dict
        debe tener ``ciudad`` y ``ok``. Si ``ok`` es ``True``, también
        ``nombre`` y ``datos`` (con las claves de :func:`parse_weather`).
        Si ``ok`` es ``False``, también ``error``.

    Example
    -------
    >>> resultados = get_weather_multiple(["Guadalajara", "Tokyo"])
    >>> mostrar_comparativa(resultados)
    """
    if not resultados:
        print("\n  Sin resultados para mostrar.\n")
        return

    # Ancho dinámico basado en el nombre más largo
    max_nombre = max(
        (len(r["nombre"]) if r["ok"] else len(r["ciudad"]) for r in resultados),
        default=20,
    )
    col = max(max_nombre, 20)
    ancho = col + 58

    print()
    print("=" * ancho)
    print(f"  {'Comparativa de clima actual':^{ancho - 4}}")
    print("=" * ancho)
    print(
        f"  {'Ciudad':<{col}}"
        f"  {'Condicion':<22}"
        f"  {'Temp':>5}"
        f"  {'Sens':>5}"
        f"  {'Hum':>5}"
        f"  {'Viento':>7}"
        f"  {'Lluvia':>7}"
    )
    print(
        f"  {'':<{col}}"
        f"  {'':<22}"
        f"  {'°C':>5}"
        f"  {'°C':>5}"
        f"  {'%':>5}"
        f"  {'km/h':>7}"
        f"  {'mm':>7}"
    )
    print("-" * ancho)

    for r in resultados:
        if r["ok"]:
            d = r["datos"]
            condicion = d["condicion"][:21]
            print(
                f"  {r['nombre']:<{col}}"
                f"  {condicion:<22}"
                f"  {d['temperatura']:>4.1f}°"
                f"  {d['sensacion_termica']:>4.1f}°"
                f"  {d['humedad']:>4}%"
                f"  {d['viento']:>6.1f}"
                f"  {d['precipitacion']:>6.1f}"
            )
        else:
            etiqueta = r["ciudad"]
            print(f"  {etiqueta:<{col}}  [ERROR] {r['error']}")

    print("=" * ancho)
    print()


def mostrar_error(mensaje: str) -> None:
    """Muestra un mensaje de error al usuario."""
    print()
    print(f"[ERROR] {mensaje}")
    print()

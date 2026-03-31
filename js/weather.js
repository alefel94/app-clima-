// ─────────────────────────────────────────────────────────────────
// CONFIGURACIÓN
// ─────────────────────────────────────────────────────────────────
const GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search";
const WEATHER_URL   = "https://api.open-meteo.com/v1/forecast";

const WMO_DESCRIPTIONS = {
  0:  "Despejado",
  1:  "Principalmente despejado",
  2:  "Parcialmente nublado",
  3:  "Nublado",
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
};

// ─────────────────────────────────────────────────────────────────
// CACHÉ en memoria con TTL de 1 hora
// Equivalente a cache.py del backend Python.
// ─────────────────────────────────────────────────────────────────
const CACHE_TTL_MS = 60 * 60 * 1000; // 1 hora en milisegundos
const _cache = {};

function saveToCache(key, data) {
  _cache[key] = { data, timestamp: Date.now() };
}

function getFromCache(key) {
  const record = _cache[key];
  if (!record) return null;
  if (Date.now() - record.timestamp < CACHE_TTL_MS) return record.data;
  return null;
}

// ─────────────────────────────────────────────────────────────────
// PASO 1: Nombre de ciudad → coordenadas (con caché)
// ─────────────────────────────────────────────────────────────────
async function geocodeCity(city) {
  const cacheKey = `city_${city.trim().toLowerCase()}`;
  const cached   = getFromCache(cacheKey);
  if (cached) return cached;

  const url      = `${GEOCODING_URL}?name=${encodeURIComponent(city)}&count=1&language=es`;
  const response = await fetch(url);

  if (!response.ok) {
    throw new Error(`Error al buscar la ciudad: ${response.status} ${response.statusText}`);
  }

  const data = await response.json();

  if (!data.results || data.results.length === 0) {
    throw new Error(`No se encontró la ciudad: "${city}". Verifica el nombre e intenta de nuevo.`);
  }

  const result = data.results[0];
  const location = {
    name:     result.name,
    country:  result.country  ?? "Desconocido",
    lat:      result.latitude,
    lon:      result.longitude,
    timezone: result.timezone ?? "auto",
  };

  saveToCache(cacheKey, location);
  return location;
}

// ─────────────────────────────────────────────────────────────────
// PASO 2: Clima actual — incluye precipitación (con caché)
// ─────────────────────────────────────────────────────────────────
async function fetchWeatherData(lat, lon, timezone) {
  const cacheKey = `weather_${lat}_${lon}_${timezone}`;
  const cached   = getFromCache(cacheKey);
  if (cached) return cached;

  const params = new URLSearchParams({
    latitude:  lat,
    longitude: lon,
    timezone,
    current: [
      "temperature_2m",
      "apparent_temperature",
      "relative_humidity_2m",
      "wind_speed_10m",
      "weather_code",
      "precipitation",       // añadido: equivalente a Python get_weather
    ].join(","),
  });

  const response = await fetch(`${WEATHER_URL}?${params}`);
  if (!response.ok) {
    throw new Error(`Error al obtener el clima: ${response.status} ${response.statusText}`);
  }

  const data = await response.json();
  saveToCache(cacheKey, data);
  return data;
}

// ─────────────────────────────────────────────────────────────────
// PASO 3: Pronóstico 5 días (con caché)
// Equivalente a get_forecast() de Python.
// ─────────────────────────────────────────────────────────────────
async function fetchForecastData(lat, lon, timezone) {
  const cacheKey = `forecast_${lat}_${lon}_${timezone}`;
  const cached   = getFromCache(cacheKey);
  if (cached) return cached;

  const params = new URLSearchParams({
    latitude:     lat,
    longitude:    lon,
    timezone,
    forecast_days: 5,
    daily: [
      "temperature_2m_max",
      "temperature_2m_min",
      "weather_code",
      "precipitation_sum",
      "wind_speed_10m_max",
    ].join(","),
  });

  const response = await fetch(`${WEATHER_URL}?${params}`);
  if (!response.ok) {
    throw new Error(`Error al obtener el pronóstico: ${response.status} ${response.statusText}`);
  }

  const data = await response.json();
  saveToCache(cacheKey, data);
  return data;
}

// ─────────────────────────────────────────────────────────────────
// getWeather(city) — clima actual de una ciudad
// ─────────────────────────────────────────────────────────────────
async function getWeather(city) {
  if (!city || typeof city !== "string" || city.trim() === "") {
    return {
      success: false, data: null,
      error: { type: "INVALID_INPUT", message: "El nombre de la ciudad no puede estar vacío." },
    };
  }

  let location;
  try {
    location = await geocodeCity(city.trim());
  } catch (error) {
    const esRed = error instanceof TypeError;
    return {
      success: false, data: null,
      error: {
        type:    esRed ? "NETWORK_ERROR" : "CITY_NOT_FOUND",
        message: esRed
          ? "No se pudo conectar. Verifica tu conexión a internet."
          : `Ciudad no encontrada: "${city}". Verifica el nombre e intenta de nuevo.`,
      },
    };
  }

  let data;
  try {
    data = await fetchWeatherData(location.lat, location.lon, location.timezone);
  } catch (error) {
    const esRed = error instanceof TypeError;
    return {
      success: false, data: null,
      error: {
        type:    esRed ? "NETWORK_ERROR" : "API_ERROR",
        message: esRed
          ? "No se pudo conectar. Verifica tu conexión a internet."
          : `Error al obtener el clima: ${error.message}`,
      },
    };
  }

  const current     = data.current;
  const description = WMO_DESCRIPTIONS[current.weather_code] ?? "Condición desconocida";

  return {
    success: true,
    error:   null,
    data: {
      city:          location.name,
      country:       location.country,
      lat:           location.lat,
      lon:           location.lon,
      timezone:      location.timezone,
      temperature:   current.temperature_2m,
      description,
      feelsLike:     current.apparent_temperature,
      humidity:      current.relative_humidity_2m,
      windSpeed:     current.wind_speed_10m,
      precipitation: current.precipitation,
      weatherCode:   current.weather_code,
      time:          current.time,
    },
  };
}

// ─────────────────────────────────────────────────────────────────
// getForecast(city) — pronóstico 5 días
// Equivalente a get_forecast + parse_forecast de Python.
// ─────────────────────────────────────────────────────────────────
async function getForecast(city) {
  if (!city || typeof city !== "string" || city.trim() === "") {
    return { success: false, dias: null,
      error: { type: "INVALID_INPUT", message: "El nombre de la ciudad no puede estar vacío." } };
  }

  let location;
  try {
    location = await geocodeCity(city.trim());
  } catch (error) {
    const esRed = error instanceof TypeError;
    return {
      success: false, dias: null,
      error: {
        type:    esRed ? "NETWORK_ERROR" : "CITY_NOT_FOUND",
        message: esRed ? "Sin conexión a internet." : `Ciudad no encontrada: "${city}".`,
      },
    };
  }

  let data;
  try {
    data = await fetchForecastData(location.lat, location.lon, location.timezone);
  } catch (error) {
    const esRed = error instanceof TypeError;
    return {
      success: false, dias: null,
      error: {
        type:    esRed ? "NETWORK_ERROR" : "API_ERROR",
        message: esRed ? "Sin conexión a internet." : `Error al obtener el pronóstico: ${error.message}`,
      },
    };
  }

  // Parsear listas paralelas → lista de objetos (equivale a parse_forecast)
  const d    = data.daily;
  const dias = d.time.map((fecha, i) => ({
    fecha,
    tempMax:       d.temperature_2m_max[i],
    tempMin:       d.temperature_2m_min[i],
    condicion:     WMO_DESCRIPTIONS[d.weather_code[i]] ?? "Desconocido",
    precipitacion: d.precipitation_sum[i],
    vientoMax:     d.wind_speed_10m_max[i],
  }));

  return { success: true, error: null, dias };
}

// ─────────────────────────────────────────────────────────────────
// Conversión de temperatura: C / F / K
// ─────────────────────────────────────────────────────────────────
const ABSOLUTE_ZERO_CELSIUS = -273.15;
const SCALES = ["C", "F", "K"];

function convertTemperature(value, from, to) {
  if (typeof value !== "number" || isNaN(value)) {
    throw new TypeError("El valor debe ser un número válido.");
  }
  if (!SCALES.includes(from) || !SCALES.includes(to)) {
    throw new RangeError(`Escala inválida. Usa: ${SCALES.join(", ")}.`);
  }
  if (from === to) return value;

  const toCelsius   = { C: v => v, F: v => (v - 32) * 5 / 9, K: v => v - 273.15 };
  const fromCelsius = { C: v => v, F: v => v * 9 / 5 + 32,   K: v => v + 273.15  };

  return Math.round(fromCelsius[to](toCelsius[from](value)) * 100) / 100;
}

# 📚 On-boarding: bitcoin_bot

> Última actualización: 2025-11-10

---

## Descripción General

### ¿Qué hace este proyecto?
`bitcoin_bot` es un script CLI (single-file) en Python que consulta el precio spot de Bitcoin (BTC) desde CoinGecko y produce una salida JSON normalizada. Está pensado para ejecuciones ad-hoc o en cron, y permite opcionalmente guardar la salida a disco.

### Tipo de Proyecto
- **Categoría**: BOT / CLI
- **Propósito**: Obtener cotizaciones de BTC en varias monedas y exponer un JSON con campos estandarizados (precio, variación 24h, market cap, timestamp, etc.).

---

## 🛠️ Stack Tecnológico

- **Lenguaje**: Python 3.9+
- **Dependencias**: `requests`, `python-dotenv` (opcional), `pytest` para tests
- **Source de datos**: CoinGecko (por defecto)

Archivos clave:
- `bitcoin_bot.py` — script principal (CLI)
- `requirements.txt` — dependencias
- `README.md` — instrucciones rápidas de uso
- `tests/test_bitcoin_bot.py` — tests unitarios básicos

---

## 🏗️ Arquitectura y comportamiento

- Single-file CLI con funciones separadas:
  - `get_prices(currencies: List[str], source: str)` — consulta la API (CoinGecko), aplica caché en memoria y retries.
  - `format_output(raw: Dict[str, Any])` — normaliza la respuesta y construye el JSON final con `fecha`, `hora` y `prices`.
  - `save_json(data: Dict[str, Any], path: str)` — guarda JSON en disco.
  - `cli()` — parser de argumentos y orquestador.

- Comportamiento relevante:
  - Timeout por request: 10s
  - Retries: 2 reintentos exponenciales para errores transitorios (5xx, timeouts)
  - Cache en memoria TTL por defecto: 60s (puede cambiarse con `--cache-seconds`)
  - User-Agent personalizado para las peticiones
  - Salida JSON con campos mínimos por moneda: `symbol`, `moneda`, `precio`, `variacion_24h_pct`, `market_cap`, `volume_24h`, `last_updated`, `source`
  - Si una moneda falla, se incluye el objeto con `error` y campos `null` para mantener la salida consistente

---

## 📁 Estructura de Directorios

```
tp-calyx-ia/
├── bitcoin_bot.py
├── requirements.txt
├── README.md
├── ONBOARDING.md        # ESTE ARCHIVO
└── tests/
    └── test_bitcoin_bot.py
```

---

## ⚙️ Cómo ejecutar (Windows PowerShell)

1. Crear entorno virtual (opcional pero recomendado):

```powershell
python -m venv venv
venv\Scripts\Activate.ps1
```

2. Instalar dependencias:

```powershell
pip install -r requirements.txt
```

3. Ejemplos de uso:

```powershell
# Consultar USD y EUR y mostrar por stdout
python bitcoin_bot.py --currencies USD EUR

# Consultar ARS y guardar en archivo
python bitcoin_bot.py --currencies ARS --save

# Guardar en ruta específica
python bitcoin_bot.py --currencies USD ARS --save --outfile C:\temp\btc.json
```

Opciones relevantes:
- `--currencies` / `-c`: lista de códigos ISO (default `USD`)
- `--save`: guardar salida en archivo
- `--outfile`: ruta para el archivo de salida
- `--cache-seconds`: TTL de caché en memoria (default 60)
- `--source`: fuente de datos (solo `coingecko` implementada)
- `--no-print`: no imprimir JSON a stdout

---

## 🧪 Tests

Tests disponibles en `tests/test_bitcoin_bot.py` (pytest). Contienen pruebas unitarias básicas y mocks de la llamada a CoinGecko.

Ejecutar tests:

```powershell
pytest -q
```

Pruebas incluidas:
- `test_format_output_with_error` — valida salida cuando una moneda tiene error
- `test_get_prices_coingecko` — mockea la respuesta de CoinGecko y valida `get_prices`

---

## 📐 Convenciones y buenas prácticas usadas

- Nombres de constantes en UPPER_SNAKE_CASE (`TIMEOUT`, `CACHE_TTL`, etc.)
- Funciones en snake_case
- Manejo de errores: el script retorna códigos de salida distintos de 0 cuando falla la obtención o guardado
- Timestamps normalizados a ISO8601 con sufijo `Z` cuando es posible

---

## 🔧 Troubleshooting común

- Error de network / timeout: el script reintenta 2 veces antes de fallar; revisar conexión y límites de CoinGecko.
- Archivo no guardado: comprobar permisos de ruta y existencia del directorio destino.
- Requests bloqueadas por el API: añadir headers personalizados y respetar cache para reducir llamadas.

---

## 🎯 Siguientes pasos recomendados

1. Añadir logging estructurado (nivel INFO/DEBUG) para facilitar debugging en producción.
2. Añadir opción/fallback a CoinMarketCap (con `COINMARKETCAP_KEY` en .env) si se requiere alta disponibilidad.
3. Añadir cache persistente opcional (archivo o Redis) si el script se ejecuta frecuentemente.
4. Ampliar tests (casos de error 5xx, respuestas parciales, tiempos de espera largos).

---

Si querés, puedo también abrir un PR con estos cambios o modificar el `README.md` para enlazar a este on-boarding.

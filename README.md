## bitcoin_bot

CLI single-file script to fetch BTC spot prices from CoinGecko and output a
normalized JSON document. The script is lightweight and intended for ad-hoc
use, automation, or scheduled tasks (cron).

## Características

- Consulta el precio spot de BTC en una o varias monedas fiat.
- Normaliza la respuesta en una estructura JSON consistente.
- Timeout y reintentos para tolerar fallos transitorios en la API.
- Caché en memoria con TTL configurable para reducir llamadas repetidas.
- Opción para guardar la salida en archivo.

## Requisitos

- Python 3.9+
- Dependencias en `requirements.txt` (install más abajo)

## Instalación rápida

```powershell
# Crear y activar entorno virtual (Windows PowerShell)
python -m venv venv
venv\Scripts\Activate.ps1

# Instalar dependencias
pip install -r requirements.txt
```

## Uso

Ejemplos en PowerShell:

```powershell
# Consultar USD y EUR y mostrar por stdout
python bitcoin_bot.py --currencies USD EUR

# Consultar ARS y guardar en archivo
python bitcoin_bot.py --currencies ARS --save

# Guardar en ruta específica
python bitcoin_bot.py --currencies USD ARS --save --outfile C:\temp\btc.json
```

Flags relevantes:

- `--currencies` / `-c`: lista de códigos ISO (por ejemplo `USD ARS EUR`). Default: `USD`.
- `--save`: guarda la salida en un archivo JSON.
- `--outfile`: ruta para el archivo de salida (si no se indica, se genera un nombre con timestamp).
- `--cache-seconds`: TTL de la caché en memoria (default 60).
- `--source`: fuente de datos (actualmente solo `coingecko`).
- `--no-print`: no imprimir JSON por stdout (útil cuando solo se guarda el archivo).

## Salida

La salida JSON contiene al menos los campos `fecha`, `hora` y `prices`.
Cada entrada en `prices` incluye:

- `symbol`: "BTC"
- `moneda`: código de moneda (p.ej. "USD")
- `precio`: precio spot numérico
- `variacion_24h_pct`: cambio porcentual en 24 horas
- `market_cap`: capitalización de mercado (si está disponible)
- `volume_24h`: volumen en 24h (si está disponible)
- `last_updated`: timestamp ISO8601 UTC (si está disponible)
- `source`: proveedor de datos (`coingecko`)

Ejemplo (resumen):

```json
{
	"fecha": "2025-11-10",
	"hora": "10:27:00",
	"prices": [ { "symbol": "BTC", "moneda": "USD", "precio": 45231.12 } ]
}
```

## Tests

El proyecto incluye tests unitarios básicos en `tests/test_bitcoin_bot.py`.

Ejecutar tests:

```powershell
pytest -q
```

Los tests mockean las llamadas a la API para validar el parsing y la
normalización de la salida.

## Notas y recomendaciones

- Respeta la limitación de llamadas de CoinGecko. Usa la caché si se
	ejecuta el script con frecuencia.
- Si necesitás alta disponibilidad o más datos, considerar añadir
	soporte para CoinMarketCap con una API key (no implementado por
	defecto en este script).

---

Para detalles de implementación y on-boarding más completo, ver `ONBOARDING.md`.

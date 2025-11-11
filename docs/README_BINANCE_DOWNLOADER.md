# Descargador de Datos Históricos de Binance Futuros

Este repositorio contiene scripts de Python para descargar datos históricos de futuros (USDT-M) de Binance usando la librería `ccxt`.

## Scripts Disponibles

### 1. `download_binance_futures.py` - Descarga Completa (90 días)
Script principal para descargar **90 días** de datos históricos de ETH/USDT en timeframe de 1 minuto (1m).

**Características:**
- Descarga de 90 días de datos (aproximadamente 130,000 velas)
- Paginación automática con límite de 1000 velas por solicitud
- Manejo de rate limits de la API
- Reintentos automáticos en caso de errores de red
- Soporte para interrupciones por teclado (Ctrl+C)

**Uso:**
```bash
source venv/bin/activate
python3 download_binance_futures.py
```

**Salida:**
- Archivo CSV: `eth_usdt_1m_data.csv`
- ~130,000 filas (una vela de 1 minuto por fila)
- Tiempo estimado: 5-10 minutos

---

### 2. `download_binance_futures_demo.py` - Demostración (7 días)
Versión reducida para pruebas rápidas, descarga **7 días** de datos.

**Características:**
- Mismo código que la versión de 90 días
- Descarga rápida (~10,000 velas)
- Ideal para verificar que todo funciona correctamente

**Uso:**
```bash
source venv/bin/activate
python3 download_binance_futures_demo.py
```

**Salida:**
- Archivo CSV: `eth_usdt_1m_data_demo.csv`
- ~10,000 filas
- Tiempo estimado: 30 segundos a 1 minuto

---

## Formato del Archivo CSV

El archivo CSV contiene las siguientes columnas:

| Columna | Tipo | Descripción |
|---------|------|-------------|
| `timestamp` | int | Timestamp de Unix en milisegundos |
| `open` | float | Precio de apertura |
| `high` | float | Precio máximo |
| `low` | float | Precio mínimo |
| `close` | float | Precio de cierre |
| `volume` | float | Volumen total en USDT |

**Ejemplo:**
```
timestamp,open,high,low,close,volume
1761950880000,3857.49,3857.49,3856.32,3856.82,183.109
1761950940000,3856.83,3856.83,3855.0,3855.01,188.762
```

---

## Especificaciones Técnicas

### Paginación Implementada

La API de Binance tiene un límite de ~1500 velas por solicitud. El script implementa un bucle de paginación:

```python
while current_timestamp < end_timestamp_ms:
    candles = exchange.fetch_ohlcv(
        SYMBOL,
        TIMEFRAME,
        since=current_timestamp,
        limit=1000  # Límite seguro
    )
    # Procesar y guardar
    current_timestamp = candles[-1][0] + candle_interval_ms
    time.sleep(0.1)  # Rate limit
```

### Manejo de Rate Limits

- Usa `enableRateLimit=True` y `rateLimit=100ms` (100 milisegundos entre solicitudes)
- Reintentos automáticos si `RateLimitExceeded` o `NetworkError`
- Pausa de 10 segundos en caso de rate limit
- Pausa de 5 segundos en caso de error de red

### Parámetros Configurables

En los scripts puedes modificar:

```python
SYMBOL = 'ETH/USDT:USDT'  # Par a descargar
TIMEFRAME = '1m'           # Timeframe (1m, 5m, 1h, 1d, etc.)
DAYS_BACK = 90             # Número de días atrás
OUTPUT_FILE = '...'        # Ruta del archivo CSV
```

---

## Ejemplo de Uso en un Pipeline de Trading

```python
import pandas as pd

# Cargar datos descargados
df = pd.read_csv('eth_usdt_1m_data.csv')

# Convertir timestamp a datetime
df['datetime'] = pd.to_datetime(df['timestamp'], unit='ms', utc=True)

# Usar en análisis técnico
print(f"Período: {df['datetime'].min()} a {df['datetime'].max()}")
print(f"Total de velas: {len(df):,}")
print(f"Rango de precios: ${df['close'].min():.2f} - ${df['close'].max():.2f}")

# Crear indicadores
df['SMA_20'] = df['close'].rolling(window=20).mean()
df['RSI'] = ...  # Tu lógica de RSI
```

---

## Requisitos

### Librerías Python

```bash
pip install ccxt pandas
```

- **ccxt**: Librería para acceder a múltiples exchanges de criptomonedas
- **pandas**: Manipulación de datos

### Exchange

- **Binance Futuros (USDT-M)**: No requiere API key para descargar datos históricos públicos
- **Par**: ETH/USDT:USDT (forma correcta para CCXT)
- **Timeframe**: 1m (1 minuto)

---

## Estimaciones de Tiempo

| Período | Velas | Solicitudes API | Tiempo Estimado |
|---------|-------|---|---|
| 7 días | 10,080 | 11 | 30 seg - 1 min |
| 30 días | 43,200 | 44 | 2-3 min |
| 90 días | 129,600 | 130 | 5-10 min |
| 365 días | 525,600 | 526 | 20-30 min |

---

## Solución de Problemas

### Error: `binanceusdm markets not loaded`
**Solución:** Asegúrate de que `exchange.load_markets()` se ejecute antes de acceder a los símbolos.

### Error: `binanceusdm does not have market symbol ETH/USDT`
**Solución:** Usa `ETH/USDT:USDT` en lugar de `ETH/USDT`. El formato es específico de Binance Futuros.

### Error: `RateLimitExceeded`
**Solución:** El script reintenta automáticamente. Si persiste, incrementa el `rateLimit` (ej: 200ms).

### Error de Red
**Solución:** El script reintenta con pausa. Verifica tu conexión a Internet.

### Archivo CSV muy grande
**Solución:** Para análisis, puedes cargar en chunks:
```python
df = pd.read_csv('eth_usdt_1m_data.csv', chunksize=10000)
for chunk in df:
    # Procesar chunk
```

---

## Mejoras Futuras

- [ ] Soporte para múltiples símbolos en un solo script
- [ ] Compresión automática de archivos CSV
- [ ] Base de datos SQLite como alternativa a CSV
- [ ] Validación de integridad de datos
- [ ] Gráficos de progreso en tiempo real
- [ ] Soporte para más exchanges (Kraken, Bybit, etc.)

---

## Licencia

MIT License - Libre para uso personal y educativo.

---

## Autor

Desarrollado como parte de un pipeline de trading algorítmico para Binance Futuros.

**Última actualización:** Noviembre 2025

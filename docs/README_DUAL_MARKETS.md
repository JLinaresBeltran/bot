# Descargador Dual de Mercados - Binance Futuros + Spot

Script avanzado para descargar datos históricos de **ambos mercados** (Futuros y Spot) simultáneamente, permitiendo análisis de correlación entre ambos mercados.

## Descripción General

Este script descarga datos OHLCV de 1 minuto para ETH/USDT en:
- **Binance Futuros (USDT-M)**: `ETH/USDT:USDT`
- **Binance Spot**: `ETH/USDT`

Ambos descargas se ejecutan **secuencialmente** para evitar conflictos de rate limit, y cada una utiliza paginación automática.

---

## Scripts Disponibles

### 1. `download_binance_dual_markets.py` - Versión Completa (90 días)
Descarga **90 días** de datos en ambos mercados.

**Características:**
- Futuros: ~130,000 velas
- Spot: ~130,000 velas
- Paginación automática (1000 velas/solicitud)
- Manejo de rate limits
- Análisis comparativo final

**Uso:**
```bash
source venv/bin/activate
python3 download_binance_dual_markets.py
```

**Salida:**
- `eth_futures_1m_data.csv` (Futuros)
- `eth_spot_1m_data.csv` (Spot)
- Tiempo estimado: 15-20 minutos

---

### 2. `download_binance_dual_markets_demo.py` - Versión Demo (7 días)
Descarga **7 días** de datos para pruebas rápidas.

**Características:**
- Futuros: ~10,000 velas
- Spot: ~10,000 velas
- Misma lógica que versión completa
- Ejecución rápida

**Uso:**
```bash
source venv/bin/activate
python3 download_binance_dual_markets_demo.py
```

**Salida:**
- `eth_futures_1m_data_demo.csv` (Futuros)
- `eth_spot_1m_data_demo.csv` (Spot)
- Tiempo estimado: 2-3 minutos

---

## Formato de Datos

### Columnas en ambos CSV

| Columna | Tipo | Descripción |
|---------|------|-------------|
| `timestamp` | int | Timestamp de Unix en milisegundos |
| `open` | float | Precio de apertura |
| `high` | float | Precio máximo |
| `low` | float | Precio mínimo |
| `close` | float | Precio de cierre |
| `volume` | float | Volumen (en USDT para Futuros, en ETH para Spot) |

**Nota Importante:** El volumen tiene diferentes significados:
- **Futuros**: Volumen en USDT (monto transaccionado)
- **Spot**: Volumen en ETH (cantidad de monedas transaccionadas)

---

## Ejemplo de Resultado (Demostración 7 días)

```
================================================================================
RESUMEN FINAL - DESCARGAS COMPLETADAS
================================================================================

Futuros (ETH/USDT:USDT):
  Archivo: eth_futures_1m_data_demo.csv
  Total de velas: 9,781
  Precio mín: $3057.55
  Precio máx: $3912.99
  Precio promedio: $3571.82
  Volumen promedio: 3571.48 USDT

Spot (ETH/USDT):
  Archivo: eth_spot_1m_data_demo.csv
  Total de velas: 9,780
  Precio mín: $3059.46
  Precio máx: $3914.41
  Precio promedio: $3573.41
  Volumen promedio: 485.50 ETH

Análisis de Alineación:
  Ambos datasets tienen 9781 y 9780 velas respectivamente
  Diferencia de precios (cierre): $3.35
  Divergencia de precios (última vela): 0.0991%
```

---

## Arquitectura del Script

### Flujo de Ejecución

```
1. Inicializar ambos exchanges (binanceusdm y binance)
2. Cargar mercados disponibles
3. Calcular timestamps (inicio: hace N días, fin: ahora)
4. FUTUROS:
   - Validar símbolo ETH/USDT:USDT
   - Descargar con paginación (1000 velas/solicitud)
   - Procesar y guardar CSV
5. Esperar 3-5 segundos (respetar rate limit)
6. SPOT:
   - Validar símbolo ETH/USDT
   - Descargar con paginación (1000 velas/solicitud)
   - Procesar y guardar CSV
7. Comparar ambos datasets
8. Mostrar estadísticas finales
```

### Función Principal: `download_market_data()`

```python
def download_market_data(exchange_name, exchange_config, symbol, output_file, days_back):
    """
    Parámetros:
        exchange_name (str): "Binance Futuros" o "Binance Spot"
        exchange_config (dict): Configuración de ccxt
        symbol (str): Par a descargar
        output_file (str): Ruta del CSV
        days_back (int): Días atrás

    Retorna:
        bool: True si exitoso, False si falló
    """
```

---

## Paginación Implementada

```python
while current_timestamp < end_timestamp_ms:
    # Descargar hasta 1000 velas desde current_timestamp
    candles = exchange.fetch_ohlcv(
        symbol,
        TIMEFRAME,
        since=current_timestamp,
        limit=1000
    )

    if not candles:
        break  # No hay más datos

    # Procesar velas
    all_candles.extend(candles)

    # Avanzar timestamp para siguiente solicitud
    current_timestamp = candles[-1][0] + 60_000  # +1 minuto

    time.sleep(0.1)  # Respetar rate limit
```

---

## Manejo de Errores

### RateLimitExceeded
```python
except ccxt.RateLimitExceeded:
    print("Límite de rate excedido. Esperando 10 segundos...")
    time.sleep(10)
    # Reintentar con el mismo timestamp (sin avanzar)
```

### NetworkError
```python
except ccxt.NetworkError as e:
    print(f"Error de red: {e}. Esperando 5 segundos...")
    time.sleep(5)
    # Reintentar con el mismo timestamp
```

---

## Análisis Comparativo

El script genera un resumen comparativo final que incluye:

1. **Estadísticas por mercado:**
   - Total de velas descargadas
   - Rango de precios
   - Precio promedio
   - Volumen promedio

2. **Alineación entre mercados:**
   - Número de velas en cada dataset
   - Diferencia de precios (última vela)
   - Divergencia de precios (porcentaje)

**Ejemplo de interpretación:**
```
Diferencia de precios: $3.35
Divergencia: 0.0991%

→ Los precios están alineados (diferencia < 0.1%)
→ Ambos mercados siguen el mismo movimiento
```

---

## Uso en Análisis Cuantitativo

### Ejemplo: Sincronizar Futuros y Spot

```python
import pandas as pd

# Cargar ambos datasets
df_futures = pd.read_csv('eth_futures_1m_data.csv')
df_spot = pd.read_csv('eth_spot_1m_data.csv')

# Convertir timestamps a datetime
df_futures['datetime'] = pd.to_datetime(df_futures['timestamp'], unit='ms', utc=True)
df_spot['datetime'] = pd.to_datetime(df_spot['timestamp'], unit='ms', utc=True)

# Merge por timestamp
df_combined = pd.merge(
    df_futures[['timestamp', 'close', 'volume']].rename(columns={'close': 'futures_close', 'volume': 'futures_vol'}),
    df_spot[['timestamp', 'close', 'volume']].rename(columns={'close': 'spot_close', 'volume': 'spot_vol'}),
    on='timestamp'
)

# Calcular spread
df_combined['spread'] = df_combined['futures_close'] - df_combined['spot_close']
df_combined['spread_pct'] = (df_combined['spread'] / df_combined['spot_close']) * 100

print(df_combined[['timestamp', 'futures_close', 'spot_close', 'spread_pct']].head(10))
```

---

## Configuración Personalizada

### Modificar Período de Descarga

```python
DAYS_BACK = 30  # Para 30 días
DAYS_BACK = 180  # Para 6 meses
DAYS_BACK = 365  # Para 1 año
```

### Modificar Rate Limit

```python
exchange_config = {
    'enableRateLimit': True,
    'rateLimit': 200,  # 200ms entre solicitudes (más lento, más seguro)
}
```

---

## Estimaciones de Tiempo

| Período | Futuros | Spot | Total |
|---------|---------|------|-------|
| 7 días | 30 seg | 30 seg | ~1.5 min |
| 30 días | 2 min | 2 min | ~5 min |
| 90 días | 5 min | 5 min | ~15 min |
| 365 días | 20 min | 20 min | ~50 min |

---

## Solución de Problemas

### Error: `binanceusdm does not have market symbol ETH/USDT`
**Causa:** Símbolo incorrecto
**Solución:** Usar `ETH/USDT:USDT` para Futuros, `ETH/USDT` para Spot

### Error: `RateLimitExceeded` frecuente
**Causa:** Rate limit muy agresivo
**Solución:** Aumentar `rateLimit` a 200-300ms

### Archivos CSV vacíos
**Causa:** Sin datos disponibles para ese período
**Solución:** Reducir DAYS_BACK o cambiar el símbolo

### Descargas interrumpidas
**Solución:** Presionar Ctrl+C y reintentar. El script reinicia desde el principio.

---

## Casos de Uso

### 1. Análisis de Arbitraje (Futures vs Spot)
Detectar oportunidades de arbitraje entre futuros y spot.

### 2. Confirmación de Volumen
Validar movimientos de precios en futuros usando volumen de spot.

### 3. Análisis de Liquidez
Comparar patrones de volumen entre ambos mercados.

### 4. Backtesting Realista
Usar datos reales de ambos mercados en tus estrategias.

---

## Requisitos

```bash
pip install ccxt pandas
```

- **ccxt**: 4.0.0 o superior
- **pandas**: 1.0.0 o superior
- **Python**: 3.7 o superior

---

## Mejoras Futuras

- [ ] Descargar ambos mercados en paralelo (threads)
- [ ] Guardar en base de datos SQLite
- [ ] Compresión automática de archivos CSV
- [ ] Validación de integridad de datos
- [ ] Soporte para más symbols
- [ ] Visualización de correlación entre mercados

---

## Notas Importantes

1. **Timestamps alineados:** Ambos mercados tienen timestamps similares pero pueden variar ligeramente debido a diferencias en la API.

2. **Volumen:** El volumen tiene unidades diferentes (USDT vs ETH), no comparar directamente.

3. **Rate Limits:** Cada exchange tiene sus propios límites. El script respeta ambos.

4. **Datos Públicos:** No requiere API key para descargar datos históricos.

---

## Licencia

MIT License - Libre para uso personal y educativo.

---

**Última actualización:** Noviembre 2025

import ccxt
import pandas as pd
import datetime
import time
import sys

# ============================================================================
# DESCARGA DE DATOS HISTÓRICOS DE FUTUROS ETH/USDT DE BINANCE
# ============================================================================

print("=" * 80)
print("DESCARGADOR DE DATOS HISTÓRICOS - BINANCE FUTUROS ETH/USDT (1m)")
print("=" * 80)
print()

# ============================================================================
# 1. CONFIGURACIÓN INICIAL
# ============================================================================

# Par a descargar (formato Binance Futuros)
SYMBOL = 'ETH/USDT:USDT'
TIMEFRAME = '1m'
DAYS_BACK = 90

# Nombre del archivo de salida
OUTPUT_FILE = '/Users/jhonathan/scalpingBot/eth_usdt_1m_data.csv'

# Configurar el exchange (Binance Futuros)
print("1. Inicializando conexión con Binance Futuros...")
exchange = ccxt.binanceusdm(
    {
        'enableRateLimit': True,  # Respeta los límites de rata de la API
        'rateLimit': 100,          # Milisegundos entre solicitudes (evita ban)
    }
)

print(f"   Exchange: {exchange.name}")
print(f"   Par: {SYMBOL}")
print(f"   Timeframe: {TIMEFRAME}")
print(f"   Período: Últimos {DAYS_BACK} días")
print()

# Cargar los mercados disponibles
print("   Cargando mercados disponibles...")
try:
    exchange.load_markets()
    print("   ✓ Mercados cargados correctamente")
except Exception as e:
    print(f"   ✗ Error al cargar mercados: {e}")
    sys.exit(1)
print()

# ============================================================================
# 2. CALCULAR TIMESTAMP DE INICIO Y FIN
# ============================================================================

print("2. Calculando rango de fechas...")

# Fecha actual en UTC
now_utc = datetime.datetime.utcnow()

# Hace 90 días
start_date = now_utc - datetime.timedelta(days=DAYS_BACK)

# Convertir a timestamp en milisegundos (lo que CCXT usa)
start_timestamp_ms = int(start_date.timestamp() * 1000)
end_timestamp_ms = int(now_utc.timestamp() * 1000)

# Para información
start_date_str = start_date.strftime('%Y-%m-%d %H:%M:%S UTC')
end_date_str = now_utc.strftime('%Y-%m-%d %H:%M:%S UTC')

print(f"   Inicio: {start_date_str} ({start_timestamp_ms} ms)")
print(f"   Fin:    {end_date_str} ({end_timestamp_ms} ms)")
print()

# ============================================================================
# 3. DESCARGAR DATOS CON PAGINACIÓN
# ============================================================================

print("3. Descargando datos (con paginación)...")
print()

# Obtener información del mercado para validar el símbolo
try:
    market = exchange.market(SYMBOL)
    print(f"   ✓ Símbolo validado: {SYMBOL}")

    # Límite de velas por solicitud (generalmente 1000-1500 para Binance)
    max_candles = 1000
    if hasattr(exchange, 'limits') and exchange.limits and 'candles' in exchange.limits:
        if 'ohlcv' in exchange.limits['candles']:
            max_candles = exchange.limits['candles']['ohlcv'][1]

    print(f"   Límite de velas por solicitud: {max_candles}")
    print()
except Exception as e:
    print(f"   ✗ Error: No se puede acceder al símbolo {SYMBOL}")
    print(f"   Detalle: {e}")
    sys.exit(1)

# Almacenar todas las velas
all_candles = []
current_timestamp = start_timestamp_ms

# Calcular el intervalo de tiempo para una vela (1 minuto = 60,000 ms)
candle_interval_ms = 60 * 1000

# Número estimado de velas en 90 días
estimated_candles = (DAYS_BACK * 24 * 60)  # 90 días * 24 horas * 60 minutos
print(f"   Velas esperadas aproximadamente: {estimated_candles:,}")
print()

iteration = 0
total_candles_downloaded = 0

print("   Progreso:")
print("   " + "-" * 76)

try:
    while current_timestamp < end_timestamp_ms:
        iteration += 1

        # Descargar este "chunk" (lote) de velas
        try:
            # fetch_ohlcv retorna lista de listas: [timestamp, open, high, low, close, volume]
            candles = exchange.fetch_ohlcv(
                SYMBOL,
                TIMEFRAME,
                since=current_timestamp,
                limit=1000  # Binance permite hasta 1500, pero 1000 es más seguro
            )

            if not candles:
                # No hay más datos
                print(f"   Iteración {iteration}: No hay más datos. Fin de descarga.")
                break

            total_candles_downloaded += len(candles)

            # Mostrar progreso
            last_candle_time = datetime.datetime.utcfromtimestamp(candles[-1][0] / 1000)
            progress_pct = (current_timestamp - start_timestamp_ms) / (end_timestamp_ms - start_timestamp_ms) * 100

            print(f"   Iteración {iteration:3d}: {len(candles):4d} velas | "
                  f"Última: {last_candle_time.strftime('%Y-%m-%d %H:%M:%S')} | "
                  f"Total: {total_candles_downloaded:6d} | {progress_pct:5.1f}%")

            # Agregar estas velas a la lista principal
            all_candles.extend(candles)

            # Actualizar el timestamp para la siguiente solicitud
            # Usar el último timestamp de la vela actual + 1 minuto
            current_timestamp = candles[-1][0] + candle_interval_ms

            # Pequeña pausa para respetar rate limit
            time.sleep(0.1)

        except ccxt.RateLimitExceeded:
            print(f"   ⚠ Límite de rate excedido. Esperando 10 segundos...")
            time.sleep(10)
            # No avanzar el timestamp, reintentar con el mismo

        except ccxt.NetworkError as e:
            print(f"   ⚠ Error de red: {e}. Esperando 5 segundos...")
            time.sleep(5)
            # No avanzar el timestamp, reintentar con el mismo

        except Exception as e:
            print(f"   ✗ Error inesperado: {e}")
            raise

except KeyboardInterrupt:
    print()
    print("   Descarga interrumpida por el usuario.")
except Exception as e:
    print(f"   Error fatal: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("   " + "-" * 76)
print(f"   ✓ Descarga completada: {total_candles_downloaded:,} velas")
print()

# ============================================================================
# 4. PROCESAR Y GUARDAR EN CSV
# ============================================================================

print("4. Procesando datos y guardando en CSV...")

if not all_candles:
    print("   ✗ No se descargó ninguna vela.")
    sys.exit(1)

# Crear DataFrame desde la lista de listas
df = pd.DataFrame(
    all_candles,
    columns=['timestamp', 'open', 'high', 'low', 'close', 'volume']
)

# Convertir timestamp a datetime para mejor inspección
df['datetime'] = pd.to_datetime(df['timestamp'], unit='ms', utc=True)

# Conversiones de tipo
df['open'] = pd.to_numeric(df['open'])
df['high'] = pd.to_numeric(df['high'])
df['low'] = pd.to_numeric(df['low'])
df['close'] = pd.to_numeric(df['close'])
df['volume'] = pd.to_numeric(df['volume'])

# Eliminar duplicados (si los hay)
df = df.drop_duplicates(subset=['timestamp'], keep='first')

# Ordenar por timestamp
df = df.sort_values('timestamp').reset_index(drop=True)

# Mostrar información
print(f"   Total de filas: {len(df):,}")
print(f"   Fecha inicio: {df['datetime'].min()}")
print(f"   Fecha fin:    {df['datetime'].max()}")
print(f"   Rango de precios: ${df['close'].min():.2f} - ${df['close'].max():.2f}")
print()

# Guardar solo las columnas necesarias en el CSV
df_export = df[['timestamp', 'open', 'high', 'low', 'close', 'volume']].copy()

df_export.to_csv(OUTPUT_FILE, index=False)

print(f"   ✓ Datos guardados en: {OUTPUT_FILE}")
print()

# Mostrar primeras y últimas filas
print("5. Vista previa de los datos:")
print()
print("   Primeras 5 filas:")
print(df_export.head(5).to_string(index=False))
print()
print("   Últimas 5 filas:")
print(df_export.tail(5).to_string(index=False))
print()

# Estadísticas básicas
print("6. Estadísticas básicas:")
print()
print(df[['open', 'high', 'low', 'close', 'volume']].describe())
print()

# ============================================================================
# 7. RESUMEN FINAL
# ============================================================================

print("=" * 80)
print("DESCARGA COMPLETADA EXITOSAMENTE")
print("=" * 80)
print(f"Archivo guardado: {OUTPUT_FILE}")
print(f"Símbolo: {SYMBOL}")
print(f"Timeframe: {TIMEFRAME}")
print(f"Total de velas: {len(df_export):,}")
print(f"Período: {df['datetime'].min().strftime('%Y-%m-%d %H:%M:%S')} a {df['datetime'].max().strftime('%Y-%m-%d %H:%M:%S')} UTC")
print("=" * 80)

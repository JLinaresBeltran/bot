import ccxt
import pandas as pd
import datetime
import time
import sys

print("=" * 80)
print("DESCARGADOR DE DATOS - BINANCE SPOT ETH/USDT (90 DÍAS)")
print("=" * 80)
print()

TIMEFRAME = '1m'
DAYS_BACK = 90
SYMBOL = 'ETH/USDT'
OUTPUT_FILE = '/Users/jhonathan/scalpingBot/eth_spot_1m_data.csv'

exchange_config = {
    'enableRateLimit': True,
    'rateLimit': 100,
}

print(f"Configuración:")
print(f"  Período: Últimos {DAYS_BACK} días")
print(f"  Timeframe: {TIMEFRAME}")
print(f"  Símbolo: {SYMBOL}")
print()

print("Inicializando Binance Spot...")
exchange = ccxt.binance(exchange_config)
exchange.load_markets()
print(f"✓ Exchange: {exchange.name}")
print()

print("Calculando rango de fechas...")
from datetime import timezone
now_utc = datetime.datetime.now(timezone.utc).replace(tzinfo=None)
start_date = now_utc - datetime.timedelta(days=DAYS_BACK)

start_timestamp_ms = int(start_date.timestamp() * 1000)
end_timestamp_ms = int(now_utc.timestamp() * 1000)

start_date_str = start_date.strftime('%Y-%m-%d %H:%M:%S UTC')
end_date_str = now_utc.strftime('%Y-%m-%d %H:%M:%S UTC')

print(f"  Inicio: {start_date_str}")
print(f"  Fin:    {end_date_str}")
print()

print("Validando símbolo...")
try:
    market = exchange.market(SYMBOL)
    print(f"✓ Símbolo validado: {SYMBOL}")
except Exception as e:
    print(f"✗ Error: {e}")
    sys.exit(1)
print()

print("Descargando datos...")
all_candles = []
current_timestamp = start_timestamp_ms
candle_interval_ms = 60 * 1000

estimated_candles = (DAYS_BACK * 24 * 60)
print(f"  Velas esperadas: ~{estimated_candles:,}")
print()

iteration = 0
total_candles_downloaded = 0
print("Progreso:")
print("-" * 80)

try:
    while current_timestamp < end_timestamp_ms:
        iteration += 1

        try:
            candles = exchange.fetch_ohlcv(
                SYMBOL,
                TIMEFRAME,
                since=current_timestamp,
                limit=1000
            )

            if not candles:
                print(f"Iteración {iteration}: No hay más datos. Fin.")
                break

            total_candles_downloaded += len(candles)

            from datetime import datetime as dt
            last_candle_time = dt.utcfromtimestamp(candles[-1][0] / 1000)
            progress_pct = (current_timestamp - start_timestamp_ms) / (end_timestamp_ms - start_timestamp_ms) * 100

            print(f"Iteración {iteration:3d}: {len(candles):4d} velas | "
                  f"Última: {last_candle_time.strftime('%Y-%m-%d %H:%M:%S')} | "
                  f"Total: {total_candles_downloaded:6d} | {progress_pct:5.1f}%")

            all_candles.extend(candles)
            current_timestamp = candles[-1][0] + candle_interval_ms
            time.sleep(0.1)

        except ccxt.RateLimitExceeded:
            print(f"⚠ Rate limit excedido. Esperando 10 segundos...")
            time.sleep(10)
        except ccxt.NetworkError as e:
            print(f"⚠ Error de red: {e}. Esperando 5 segundos...")
            time.sleep(5)
        except Exception as e:
            print(f"✗ Error: {e}")
            raise

except KeyboardInterrupt:
    print()
    print("Interrumpido por el usuario.")
    sys.exit(1)

print("-" * 80)
print(f"✓ Descarga completada: {total_candles_downloaded:,} velas")
print()

if not all_candles:
    print("✗ No se descargó ninguna vela.")
    sys.exit(1)

print("Procesando y guardando CSV...")
df = pd.DataFrame(
    all_candles,
    columns=['timestamp', 'open', 'high', 'low', 'close', 'volume']
)

df['datetime'] = pd.to_datetime(df['timestamp'], unit='ms', utc=True)
df['open'] = pd.to_numeric(df['open'])
df['high'] = pd.to_numeric(df['high'])
df['low'] = pd.to_numeric(df['low'])
df['close'] = pd.to_numeric(df['close'])
df['volume'] = pd.to_numeric(df['volume'])

df = df.drop_duplicates(subset=['timestamp'], keep='first')
df = df.sort_values('timestamp').reset_index(drop=True)

print(f"  Total de filas: {len(df):,}")
print(f"  Fecha inicio: {df['datetime'].min()}")
print(f"  Fecha fin:    {df['datetime'].max()}")
print(f"  Rango de precios: ${df['close'].min():.2f} - ${df['close'].max():.2f}")
print()

df_export = df[['timestamp', 'open', 'high', 'low', 'close', 'volume']].copy()
df_export.to_csv(OUTPUT_FILE, index=False)

print(f"✓ Guardado en: {OUTPUT_FILE}")
print()
print("=" * 80)
print("DESCARGA COMPLETADA")
print("=" * 80)
print(f"Archivo: {OUTPUT_FILE}")
print(f"Total de velas: {len(df_export):,}")
print(f"Período: {df['datetime'].min().strftime('%Y-%m-%d %H:%M:%S')} a {df['datetime'].max().strftime('%Y-%m-%d %H:%M:%S')} UTC")
print("=" * 80)

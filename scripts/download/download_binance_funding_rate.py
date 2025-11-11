import pandas as pd
import numpy as np
import ccxt
import time
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

# ============================================================================
# DESCARGAR TASA DE FINANCIACIÓN (FUNDING RATE) DE BINANCE
# ============================================================================

print("=" * 80)
print("DESCARGANDO TASA DE FINANCIACIÓN (FUNDING RATE) - ETH/USDT PERPETUO")
print("=" * 80)
print()

# ============================================================================
# 1. INICIALIZAR CCXT Y CONECTAR A BINANCE PERPETUOS
# ============================================================================

print("=" * 80)
print("1. CONECTANDO A BINANCE PERPETUOS (CCXT)")
print("=" * 80)
print()

print("1.1 Inicializando cliente CCXT (binanceusdm)...")
try:
    exchange = ccxt.binanceusdm({
        'enableRateLimit': True,
        'rateLimit': 100  # 100ms de espera entre requests
    })
    print(f"   ✓ Conexión exitosa")
    print(f"   Exchange: {exchange.name}")
except Exception as e:
    print(f"   ✗ Error: {e}")
    exit(1)

print()

# ============================================================================
# 2. CARGAR DATOS DE PRECIOS 30M COMO REFERENCIA
# ============================================================================

print("=" * 80)
print("2. CARGANDO DATOS DE PRECIOS 30M (PARA ALINEACIÓN DE TIMESTAMPS)")
print("=" * 80)
print()

futures_file = '/Users/jhonathan/scalpingBot/eth_futures_30m_data_7y.csv'

print(f"2.1 Cargando {futures_file}...")
try:
    df_prices = pd.read_csv(futures_file)
    df_prices['timestamp'] = pd.to_datetime(df_prices['timestamp'], unit='ms')
    df_prices = df_prices.set_index('timestamp')
    print(f"   ✓ Cargado: {len(df_prices)} filas")
    print(f"   Período: {df_prices.index[0]} a {df_prices.index[-1]}")
except Exception as e:
    print(f"   ✗ Error: {e}")
    exit(1)

print()

# ============================================================================
# 3. DESCARGAR FUNDING RATE HISTÓRICO
# ============================================================================

print("=" * 80)
print("3. DESCARGANDO FUNDING RATE HISTÓRICO")
print("=" * 80)
print()

symbol = 'ETH/USDT:USDT'  # Formato CCXT para perpetuos de Binance

print(f"3.1 Símbolo: {symbol}")
print(f"   Descargando funding rates desde {df_prices.index[0]} a {df_prices.index[-1]}...")
print()

all_funding_rates = []

# Calcular el timestamp de inicio y fin en milisegundos
start_timestamp = int(df_prices.index[0].timestamp() * 1000)
end_timestamp = int(df_prices.index[-1].timestamp() * 1000)

print(f"   Start timestamp: {start_timestamp} ({datetime.fromtimestamp(start_timestamp/1000)})")
print(f"   End timestamp:   {end_timestamp} ({datetime.fromtimestamp(end_timestamp/1000)})")
print()

# Descargar datos en lotes (Binance puede tener límites)
# El funding rate en Binance generalmente se registra cada 8 horas
current_timestamp = start_timestamp
batch_size = 100  # Pedir 100 registros por vez (aproximadamente 33 días)

print(f"3.2 Descargando en lotes de {batch_size} registros...")
print()

try:
    while current_timestamp < end_timestamp:
        print(f"   Descargando desde {datetime.fromtimestamp(current_timestamp/1000)}...", end=" ", flush=True)

        try:
            # Descargar funding rates
            # fetchFundingRateHistory retorna una lista de dicts con: timestamp, fundingRate, fundingTimestamp
            funding_rates = exchange.fetchFundingRateHistory(
                symbol=symbol,
                since=current_timestamp,
                limit=batch_size
            )

            if not funding_rates:
                print("(fin de datos)")
                break

            print(f"({len(funding_rates)} registros)")

            # Agregar a la lista
            all_funding_rates.extend(funding_rates)

            # Avanzar el timestamp
            if funding_rates:
                current_timestamp = funding_rates[-1]['timestamp'] + 1

            # Respetar rate limit
            time.sleep(0.2)

        except ccxt.RateLimitExceeded:
            print("(RateLimitExceeded - esperando 10s)")
            time.sleep(10)
        except ccxt.NetworkError as e:
            print(f"(NetworkError - esperando 5s)")
            time.sleep(5)
        except Exception as e:
            print(f"(Error: {e})")
            break

except KeyboardInterrupt:
    print("\nDescarga interrumpida por el usuario")

print()
print(f"✓ Descargados {len(all_funding_rates)} registros de funding rate")
print()

# ============================================================================
# 4. PROCESAR FUNDING RATES A DATAFRAME
# ============================================================================

print("=" * 80)
print("4. PROCESANDO FUNDING RATES")
print("=" * 80)
print()

if not all_funding_rates:
    print("✗ No se descargaron datos de funding rate. Abortando.")
    exit(1)

print(f"4.1 Convirtiendo a DataFrame...")

# Crear DataFrame
df_funding = pd.DataFrame([
    {
        'timestamp': fr['timestamp'],
        'funding_rate': fr['fundingRate']
    }
    for fr in all_funding_rates
])

# Convertir timestamps
df_funding['timestamp'] = pd.to_datetime(df_funding['timestamp'], unit='ms')
df_funding = df_funding.set_index('timestamp')

# Eliminar duplicados
df_funding = df_funding[~df_funding.index.duplicated(keep='first')]

# Ordenar por timestamp
df_funding = df_funding.sort_index()

print(f"   ✓ DataFrame creado: {len(df_funding)} registros únicos")
print(f"   Período: {df_funding.index[0]} a {df_funding.index[-1]}")
print()

print(f"4.2 Estadísticas del Funding Rate:")
print(f"   Mean:     {df_funding['funding_rate'].mean():.6f}")
print(f"   Std:      {df_funding['funding_rate'].std():.6f}")
print(f"   Min:      {df_funding['funding_rate'].min():.6f}")
print(f"   Max:      {df_funding['funding_rate'].max():.6f}")
print()

# ============================================================================
# 5. ALINEAR CON DATOS DE PRECIOS 30M
# ============================================================================

print("=" * 80)
print("5. ALINEANDO FUNDING RATES CON VELAS 30M")
print("=" * 80)
print()

print(f"5.1 Reindexing funding rate a velas 30M...")

# Reindex: para cada timestamp de 30M, buscar el funding rate más cercano anterior
# Usar 'ffill' (forward fill) para llenar vacíos con el valor anterior
df_prices_aligned = df_prices.copy()
df_prices_aligned['funding_rate'] = np.nan

# Alinear los índices
# Para cada índice en df_prices, buscar el funding rate correspondiente
for idx in df_prices.index:
    # Buscar el funding rate más cercano o anterior a este timestamp
    mask = df_funding.index <= idx
    if mask.any():
        closest_fr = df_funding.index[mask].max()
        df_prices_aligned.loc[idx, 'funding_rate'] = df_funding.loc[closest_fr, 'funding_rate']

print(f"   Antes de llenar NaNs: {df_prices_aligned['funding_rate'].isna().sum()} valores NaN")

# Forward fill para las primeras velas si hay NaNs
df_prices_aligned['funding_rate'] = df_prices_aligned['funding_rate'].fillna(method='ffill')

print(f"   Después de forward fill: {df_prices_aligned['funding_rate'].isna().sum()} valores NaN")
print()

# Si aún hay NaNs, backward fill
if df_prices_aligned['funding_rate'].isna().sum() > 0:
    df_prices_aligned['funding_rate'] = df_prices_aligned['funding_rate'].fillna(method='bfill')
    print(f"   Después de backward fill: {df_prices_aligned['funding_rate'].isna().sum()} valores NaN")
    print()

print(f"5.2 Estadísticas de funding_rate alineado:")
print(f"   Mean:     {df_prices_aligned['funding_rate'].mean():.6f}")
print(f"   Std:      {df_prices_aligned['funding_rate'].std():.6f}")
print(f"   Min:      {df_prices_aligned['funding_rate'].min():.6f}")
print(f"   Max:      {df_prices_aligned['funding_rate'].max():.6f}")
print()

# ============================================================================
# 6. GUARDAR DATASET CON FUNDING RATE
# ============================================================================

print("=" * 80)
print("6. GUARDANDO DATASET CON FUNDING RATE")
print("=" * 80)
print()

# Resetear índice para guardar como CSV
df_output = df_prices_aligned.reset_index()

# Convertir timestamp a milisegundos para consistencia con el formato original
df_output['timestamp'] = (df_output['timestamp'].astype(np.int64) // 10**6).astype(int)

# Seleccionar columnas en orden
columns_order = ['timestamp', 'open', 'high', 'low', 'close', 'volume', 'funding_rate']
df_output = df_output[columns_order]

# Guardar
output_file = '/Users/jhonathan/scalpingBot/eth_futures_30m_with_funding_rate.csv'
df_output.to_csv(output_file, index=False)

print(f"✓ Dataset guardado: {output_file}")
print(f"  - Filas: {len(df_output)}")
print(f"  - Columnas: {list(df_output.columns)}")
print(f"  - Tamaño: {df_output.memory_usage(deep=True).sum() / (1024**2):.2f} MB")
print()

# ============================================================================
# 7. VALIDACIÓN Y REPORTE
# ============================================================================

print("=" * 80)
print("7. VALIDACIÓN Y REPORTE")
print("=" * 80)
print()

print("7.1 Información del Dataset Final:")
print(f"   Período: {df_output['timestamp'].min()} ({datetime.fromtimestamp(df_output['timestamp'].min()/1000)})")
print(f"            a {df_output['timestamp'].max()} ({datetime.fromtimestamp(df_output['timestamp'].max()/1000)})")
print(f"   Filas: {len(df_output)}")
print()

print("7.2 Cobertura de Funding Rate:")
non_nan_count = df_output['funding_rate'].notna().sum()
nan_count = df_output['funding_rate'].isna().sum()
print(f"   Registros con funding_rate: {non_nan_count} ({non_nan_count/len(df_output)*100:.2f}%)")
print(f"   Registros con NaN: {nan_count} ({nan_count/len(df_output)*100:.2f}%)")
print()

print("7.3 Distribución de Funding Rate:")
print(df_output['funding_rate'].describe())
print()

print("=" * 80)
print("SCRIPT COMPLETADO EXITOSAMENTE")
print("=" * 80)
print()
print("Próximos pasos:")
print("  1. Usar eth_futures_30m_with_funding_rate.csv como nueva fuente de datos")
print("  2. Crear nuevo pipeline ML que incluya funding_rate como feature")
print("  3. Investigar la correlación entre funding_rate y retornos del mercado")
print("=" * 80)

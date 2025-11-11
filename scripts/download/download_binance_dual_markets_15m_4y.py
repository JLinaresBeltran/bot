import ccxt
import pandas as pd
import datetime
import time
import sys

# ============================================================================
# DESCARGA DUAL DE DATOS - BINANCE FUTUROS + BINANCE SPOT (15M, 4 AÑOS)
# ============================================================================

print("=" * 80)
print("DESCARGADOR DUAL - BINANCE FUTUROS + BINANCE SPOT (15M, 4 AÑOS)")
print("=" * 80)
print()

# ============================================================================
# CONFIGURACIÓN GLOBAL
# ============================================================================

TIMEFRAME = '15m'  # Cambiar de 1m a 15m
DAYS_BACK = 1460   # ~4 años para obtener ~140,000 velas

# Configuración para Futuros
FUTURES_SYMBOL = 'ETH/USDT:USDT'
FUTURES_OUTPUT_FILE = '/Users/jhonathan/scalpingBot/eth_futures_15m_data_4y.csv'

# Configuración para Spot
SPOT_SYMBOL = 'ETH/USDT'
SPOT_OUTPUT_FILE = '/Users/jhonathan/scalpingBot/eth_spot_15m_data_4y.csv'

print("Configuración:")
print(f"  Período: Últimos {DAYS_BACK} días (~4 años)")
print(f"  Timeframe: {TIMEFRAME}")
print(f"  Velas esperadas: ~{DAYS_BACK * 24 * 4:,} (4 velas/hora * 24h * {DAYS_BACK} días)")
print()

# ============================================================================
# FUNCIÓN AUXILIAR PARA DESCARGAR DATOS
# ============================================================================

def download_market_data(exchange_name, exchange_config, symbol, output_file, days_back):
    """
    Función genérica para descargar datos de cualquier mercado.

    Args:
        exchange_name (str): Nombre del exchange (ej. "Binance Futuros")
        exchange_config (dict): Configuración para ccxt
        symbol (str): Par a descargar (ej. "ETH/USDT:USDT")
        output_file (str): Ruta del archivo CSV de salida
        days_back (int): Número de días atrás a descargar

    Returns:
        bool: True si fue exitoso, False si falló
    """

    print("=" * 80)
    print(f"DESCARGANDO DATOS: {exchange_name}")
    print("=" * 80)
    print()

    # 1. Inicializar exchange
    print("1. Inicializando conexión...")
    try:
        if exchange_name == "Binance Futuros":
            exchange = ccxt.binanceusdm(exchange_config)
        elif exchange_name == "Binance Spot":
            exchange = ccxt.binance(exchange_config)
        else:
            raise ValueError(f"Exchange desconocido: {exchange_name}")

        print(f"   ✓ Exchange: {exchange.name}")
        print(f"   ✓ Par: {symbol}")
        print(f"   ✓ Timeframe: {TIMEFRAME}")
        print()
    except Exception as e:
        print(f"   ✗ Error al inicializar exchange: {e}")
        return False

    # Cargar mercados
    print("   Cargando mercados disponibles...")
    try:
        exchange.load_markets()
        print("   ✓ Mercados cargados correctamente")
    except Exception as e:
        print(f"   ✗ Error al cargar mercados: {e}")
        return False
    print()

    # 2. Calcular timestamp de inicio y fin
    print("2. Calculando rango de fechas...")
    from datetime import timezone
    now_utc = datetime.datetime.now(timezone.utc).replace(tzinfo=None)
    start_date = now_utc - datetime.timedelta(days=days_back)

    start_timestamp_ms = int(start_date.timestamp() * 1000)
    end_timestamp_ms = int(now_utc.timestamp() * 1000)

    start_date_str = start_date.strftime('%Y-%m-%d %H:%M:%S UTC')
    end_date_str = now_utc.strftime('%Y-%m-%d %H:%M:%S UTC')

    print(f"   Inicio: {start_date_str}")
    print(f"   Fin:    {end_date_str}")
    print()

    # 3. Validar símbolo
    print("3. Validando símbolo...")
    try:
        market = exchange.market(symbol)
        print(f"   ✓ Símbolo validado: {symbol}")
        print()
    except Exception as e:
        print(f"   ✗ Error: Símbolo {symbol} no disponible")
        print(f"   Detalle: {e}")
        return False

    # 4. Descargar datos con paginación
    print("4. Descargando datos (con paginación)...")
    print()

    all_candles = []
    current_timestamp = start_timestamp_ms
    candle_interval_ms = 15 * 60 * 1000  # 15 minutos en milisegundos

    estimated_candles = (days_back * 24 * 4)  # 4 velas de 15m por hora
    print(f"   Velas esperadas aproximadamente: {estimated_candles:,}")
    print()

    iteration = 0
    total_candles_downloaded = 0

    print("   Progreso:")
    print("   " + "-" * 76)

    try:
        while current_timestamp < end_timestamp_ms:
            iteration += 1

            try:
                # Descargar chunk de velas
                candles = exchange.fetch_ohlcv(
                    symbol,
                    TIMEFRAME,
                    since=current_timestamp,
                    limit=1000
                )

                if not candles:
                    print(f"   Iteración {iteration}: No hay más datos. Fin de descarga.")
                    break

                total_candles_downloaded += len(candles)

                # Mostrar progreso
                from datetime import datetime as dt
                last_candle_time = dt.utcfromtimestamp(candles[-1][0] / 1000)
                progress_pct = (current_timestamp - start_timestamp_ms) / (end_timestamp_ms - start_timestamp_ms) * 100

                print(f"   Iteración {iteration:3d}: {len(candles):4d} velas | "
                      f"Última: {last_candle_time.strftime('%Y-%m-%d %H:%M:%S')} | "
                      f"Total: {total_candles_downloaded:6d} | {progress_pct:5.1f}%")

                # Agregar velas
                all_candles.extend(candles)

                # Actualizar timestamp
                current_timestamp = candles[-1][0] + candle_interval_ms

                # Respetar rate limit
                time.sleep(0.1)

            except ccxt.RateLimitExceeded:
                print(f"   ⚠ Límite de rate excedido. Esperando 10 segundos...")
                time.sleep(10)

            except ccxt.NetworkError as e:
                print(f"   ⚠ Error de red: {e}. Esperando 5 segundos...")
                time.sleep(5)

            except Exception as e:
                print(f"   ✗ Error inesperado: {e}")
                raise

    except KeyboardInterrupt:
        print()
        print("   Descarga interrumpida por el usuario.")
        return False
    except Exception as e:
        print(f"   Error fatal: {e}")
        import traceback
        traceback.print_exc()
        return False

    print("   " + "-" * 76)
    print(f"   ✓ Descarga completada: {total_candles_downloaded:,} velas")
    print()

    # 5. Procesar y guardar en CSV
    print("5. Procesando datos y guardando en CSV...")

    if not all_candles:
        print("   ✗ No se descargó ninguna vela.")
        return False

    # Crear DataFrame
    df = pd.DataFrame(
        all_candles,
        columns=['timestamp', 'open', 'high', 'low', 'close', 'volume']
    )

    # Convertir timestamp a datetime para inspección
    df['datetime'] = pd.to_datetime(df['timestamp'], unit='ms', utc=True)

    # Conversiones de tipo
    df['open'] = pd.to_numeric(df['open'])
    df['high'] = pd.to_numeric(df['high'])
    df['low'] = pd.to_numeric(df['low'])
    df['close'] = pd.to_numeric(df['close'])
    df['volume'] = pd.to_numeric(df['volume'])

    # Eliminar duplicados
    df = df.drop_duplicates(subset=['timestamp'], keep='first')

    # Ordenar por timestamp
    df = df.sort_values('timestamp').reset_index(drop=True)

    # Información
    print(f"   Total de filas: {len(df):,}")
    print(f"   Fecha inicio: {df['datetime'].min()}")
    print(f"   Fecha fin:    {df['datetime'].max()}")
    print(f"   Rango de precios: ${df['close'].min():.2f} - ${df['close'].max():.2f}")
    print(f"   Volumen promedio: {df['volume'].mean():.2f}")
    print()

    # Guardar CSV
    df_export = df[['timestamp', 'open', 'high', 'low', 'close', 'volume']].copy()
    df_export.to_csv(output_file, index=False)

    print(f"   ✓ Datos guardados en: {output_file}")
    print()

    # Vista previa
    print("6. Vista previa de los datos:")
    print()
    print("   Primeras 3 filas:")
    print(df_export.head(3).to_string(index=False))
    print()
    print("   Últimas 3 filas:")
    print(df_export.tail(3).to_string(index=False))
    print()

    # Estadísticas
    print("7. Estadísticas básicas:")
    print()
    print(df[['open', 'high', 'low', 'close', 'volume']].describe().to_string())
    print()

    print("=" * 80)
    print(f"✓ {exchange_name} - COMPLETADO EXITOSAMENTE")
    print("=" * 80)
    print(f"Archivo: {output_file}")
    print(f"Total de velas: {len(df_export):,}")
    print(f"Período: {df['datetime'].min().strftime('%Y-%m-%d %H:%M:%S')} a {df['datetime'].max().strftime('%Y-%m-%d %H:%M:%S')} UTC")
    print("=" * 80)
    print()

    return True

# ============================================================================
# CONFIGURACIÓN DE EXCHANGES
# ============================================================================

exchange_config = {
    'enableRateLimit': True,
    'rateLimit': 100,
}

# ============================================================================
# EJECUCIÓN PRINCIPAL
# ============================================================================

print()
print("INICIANDO DESCARGAS SECUENCIALES (15M, 4 AÑOS)...")
print()

# Descargar Futuros
futures_success = download_market_data(
    exchange_name="Binance Futuros",
    exchange_config=exchange_config,
    symbol=FUTURES_SYMBOL,
    output_file=FUTURES_OUTPUT_FILE,
    days_back=DAYS_BACK
)

if not futures_success:
    print("✗ Error al descargar datos de Futuros. Abortando.")
    sys.exit(1)

# Pequeña pausa entre descargas
print("Esperando 5 segundos antes de descargar Spot...")
time.sleep(5)
print()

# Descargar Spot
spot_success = download_market_data(
    exchange_name="Binance Spot",
    exchange_config=exchange_config,
    symbol=SPOT_SYMBOL,
    output_file=SPOT_OUTPUT_FILE,
    days_back=DAYS_BACK
)

if not spot_success:
    print("✗ Error al descargar datos de Spot.")
    sys.exit(1)

# ============================================================================
# RESUMEN FINAL
# ============================================================================

print()
print("=" * 80)
print("RESUMEN FINAL - DESCARGAS COMPLETADAS")
print("=" * 80)
print()

# Cargar ambos archivos para comparación
df_futures = pd.read_csv(FUTURES_OUTPUT_FILE)
df_spot = pd.read_csv(SPOT_OUTPUT_FILE)

print("Estadísticas Comparativas:")
print()
print(f"Futuros (ETH/USDT:USDT):")
print(f"  Archivo: {FUTURES_OUTPUT_FILE}")
print(f"  Total de velas: {len(df_futures):,}")
print(f"  Precio mín: ${df_futures['close'].min():.2f}")
print(f"  Precio máx: ${df_futures['close'].max():.2f}")
print(f"  Precio promedio: ${df_futures['close'].mean():.2f}")
print(f"  Volumen promedio: {df_futures['volume'].mean():.2f}")
print()

print(f"Spot (ETH/USDT):")
print(f"  Archivo: {SPOT_OUTPUT_FILE}")
print(f"  Total de velas: {len(df_spot):,}")
print(f"  Precio mín: ${df_spot['close'].min():.2f}")
print(f"  Precio máx: ${df_spot['close'].max():.2f}")
print(f"  Precio promedio: ${df_spot['close'].mean():.2f}")
print(f"  Volumen promedio: {df_spot['volume'].mean():.2f}")
print()

# Análisis de correlación
print("Análisis de Alineación:")
print(f"  Futuros tiene {len(df_futures)} velas | Spot tiene {len(df_spot)} velas")
if len(df_futures) > 0 and len(df_spot) > 0:
    print(f"  Diferencia de velas: {abs(len(df_futures) - len(df_spot))} velas")
    print(f"  Diferencia de precios (última vela): ${abs(df_futures['close'].iloc[-1] - df_spot['close'].iloc[-1]):.2f}")
    if df_spot['close'].iloc[-1] != 0:
        print(f"  Divergencia de precios (última vela): {abs(df_futures['close'].iloc[-1] - df_spot['close'].iloc[-1]) / df_spot['close'].iloc[-1] * 100:.4f}%")
print()

print("=" * 80)
print("AMBAS DESCARGAS COMPLETADAS EXITOSAMENTE")
print("=" * 80)
print()
print("Próximos pasos:")
print("  1. Usar eth_futures_15m_data_4y.csv para análisis de futuros")
print("  2. Usar eth_spot_15m_data_4y.csv para confirmar con volumen spot")
print("  3. Modificar ml_trading_pipeline.py para usar timeframe 15m")
print("  4. Ejecutar el pipeline con estos nuevos datos")
print()

import pandas as pd
import numpy as np
import pandas_ta as ta
import vectorbt as vbt
import warnings
warnings.filterwarnings('ignore')

print("=" * 80)
print("CONSTRUCCIÓN DEL DATASET PARA EL FILTRO DE RÉGIMEN (MODELO A)")
print("=" * 80)
print()

# ============================================================================
# PARTE 1: CARGAR DATOS DE 30M Y SEÑALES OOS
# ============================================================================

print("=" * 80)
print("PARTE 1: CARGANDO DATOS Y SEÑALES OOS")
print("=" * 80)
print()

# Cargar datos de futures 30M
futures_file = '/Users/jhonathan/scalpingBot/eth_futures_30m_data_7y.csv'
oos_signals_file = '/Users/jhonathan/scalpingBot/oos_signals_30m.csv'

print("1.1 Cargando datos de Futuros 30M...")
df = pd.read_csv(futures_file)
df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
df = df.set_index('timestamp')
print(f"   ✓ Futuros cargados: {len(df)} filas")
print(f"   Rango: {df.index[0]} a {df.index[-1]}")
print()

# Cargar predicciones OOS
print("1.2 Cargando predicciones OOS...")
oos_signals = pd.read_csv(oos_signals_file)
oos_signals['timestamp'] = pd.to_datetime(oos_signals['timestamp_ms'], unit='ms')
oos_signals = oos_signals.set_index('timestamp')[['oos_signal']]
print(f"   ✓ Señales OOS cargadas: {len(oos_signals)} filas")
print()

# Alinear por timestamp
print("1.3 Alineando datos por timestamp (inner join)...")
df = df.join(oos_signals, how='inner')
print(f"   ✓ Datos alineados: {len(df)} filas comunes")
print()

# Renombrar columnas
df = df.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Volume'})

# ============================================================================
# PARTE 2: GENERAR RETORNOS DEL BOT DE SEÑAL (GROUND TRUTH)
# ============================================================================

print("=" * 80)
print("PARTE 2: GENERANDO RETORNOS DEL BOT DE SEÑAL")
print("=" * 80)
print()

print("2.1 Preparando señales para backtesting...")
# Convertir señales OOS: 1=compra, 0=venta
entries = (df['oos_signal'] == 1).values
exits = (df['oos_signal'] == 0).values
close_prices = df['Close'].values

print(f"   - Señales de compra (1): {entries.sum()}")
print(f"   - Señales de venta (0): {exits.sum()}")
print()

print("2.2 Ejecutando backtest con vectorbt...")
try:
    portfolio = vbt.Portfolio.from_signals(
        close=close_prices,
        entries=entries,
        exits=exits,
        init_cash=10000,
        freq='30T',
        fees=0.0006  # 0.06% comisión (2x Binance taker)
    )

    print(f"   ✓ Backtest completado")

    # Extraer retornos diarios
    signal_bot_returns = portfolio.returns()
    print(f"   - Retornos generados: {len(signal_bot_returns)} velas")

    # Crear columna de retornos en el DataFrame
    df['signal_bot_returns'] = signal_bot_returns.values

    # Mostrar estadísticas de retornos
    print(f"   Estadísticas de retornos del bot:")
    print(f"      Media: {df['signal_bot_returns'].mean():.6f}")
    print(f"      Std Dev: {df['signal_bot_returns'].std():.6f}")
    print(f"      Min: {df['signal_bot_returns'].min():.6f}")
    print(f"      Max: {df['signal_bot_returns'].max():.6f}")
    print()

except Exception as e:
    print(f"   ✗ Error en backtesting: {e}")
    print()

# ============================================================================
# PARTE 3: CREAR TARGET - REGIME_TARGET (y_filter)
# ============================================================================

print("=" * 80)
print("PARTE 3: CREANDO REGIME_TARGET (Y)")
print("=" * 80)
print()

# Parámetros para rolling profit factor
ROLLING_WINDOW = 2016  # ~3 meses de velas de 30M (2016 velas)
PF_THRESHOLD = 1.2

print(f"3.1 Calculando Profit Factor rolling...")
print(f"    - Ventana: {ROLLING_WINDOW} períodos (~3 meses)")
print(f"    - Threshold: {PF_THRESHOLD}")
print()

# Función para calcular Profit Factor
def calculate_profit_factor(returns):
    """
    Calcula Profit Factor: Suma de retornos positivos / Valor absoluto de suma de retornos negativos
    Si no hay retornos negativos, retorna infinito (favorable)
    Si no hay retornos positivos, retorna 0 (desfavorable)
    """
    positive_sum = returns[returns > 0].sum()
    negative_sum = returns[returns < 0].sum()

    if negative_sum == 0:
        if positive_sum > 0:
            return np.inf
        else:
            return 1.0  # Ni ganancias ni pérdidas

    if positive_sum == 0:
        return 0

    return positive_sum / abs(negative_sum)

# Calcular rolling profit factor
rolling_pf = df['signal_bot_returns'].rolling(window=ROLLING_WINDOW).apply(calculate_profit_factor, raw=False)
df['rolling_pf'] = rolling_pf

print(f"3.2 Rolling Profit Factor calculado")
print(f"    Estadísticas:")
print(f"      Mean: {df['rolling_pf'].mean():.4f}")
print(f"      Std Dev: {df['rolling_pf'].std():.4f}")
print(f"      Min: {df['rolling_pf'].min():.4f}")
print(f"      Max: {df['rolling_pf'].max():.4f}")
print(f"      Inf count: {(df['rolling_pf'] == np.inf).sum()}")
print()

# Crear target: 1 si rolling_pf > 1.2, 0 en caso contrario
print(f"3.3 Etiquetando regímenes...")
# Reemplazar infinitos por un valor grande (ej., 2.0) para que se consideren como "Favorable"
df['rolling_pf_clean'] = df['rolling_pf'].replace(np.inf, 2.0)
df['regime_target'] = (df['rolling_pf_clean'] > PF_THRESHOLD).astype(int)

print(f"    ✓ regime_target creado")
print(f"    Distribución inicial (con NaNs):")
print(df['regime_target'].value_counts(dropna=False))
print()

# ============================================================================
# PARTE 4: GENERAR REGIME_FEATURES (X_filter)
# ============================================================================

print("=" * 80)
print("PARTE 4: GENERANDO REGIME_FEATURES (X)")
print("=" * 80)
print()

print("4.1 Generando indicadores técnicos para medir el carácter del mercado...")

# ADX (Average Directional Index) - mide la fuerza de la tendencia
print("   - Calculando ADX_14...")
adx_result = ta.adx(df['High'], df['Low'], df['Close'], length=14)
df['ADX_14'] = adx_result['ADX_14']

# ATR normalizado - mide volatilidad porcentual
print("   - Calculando ATR_14...")
atr = ta.atr(df['High'], df['Low'], df['Close'], length=14)
df['ATR_14n'] = (atr / df['Close']) * 100  # Normalizado por precio de cierre

# CHOP (Choppiness Index) - mide si el mercado está en rango o en tendencia
print("   - Calculando CHOP_14...")
chop_result = ta.chop(df['High'], df['Low'], df['Close'], length=14)
df['CHOP_14'] = chop_result

print(f"   ✓ Indicadores calculados")
print()

# ============================================================================
# PARTE 5: LIMPIAR DATOS Y ENSAMBLAR DATASET FINAL
# ============================================================================

print("=" * 80)
print("PARTE 5: LIMPIEZA Y ENSAMBLAJE FINAL")
print("=" * 80)
print()

# Seleccionar las columnas finales
regime_features = ['ADX_14', 'ATR_14n', 'CHOP_14']
regime_features_df = df[regime_features].copy()
regime_target_df = df['regime_target'].copy()

print(f"5.1 Antes de limpiar NaNs:")
print(f"    - Filas totales: {len(regime_features_df)}")
print(f"    - NaNs en features: {regime_features_df.isna().sum().sum()}")
print(f"    - NaNs en target: {regime_target_df.isna().sum()}")
print()

# Crear DataFrame final
final_df = pd.DataFrame({
    'timestamp': df.index,
    'ADX_14': regime_features_df['ADX_14'],
    'ATR_14n': regime_features_df['ATR_14n'],
    'CHOP_14': regime_features_df['CHOP_14'],
    'regime_target': regime_target_df,
    'rolling_pf': df['rolling_pf_clean']
})

# Limpiar NaNs
print(f"5.2 Limpiando NaNs...")
final_df_clean = final_df.dropna()

print(f"    ✓ Filas después de eliminar NaNs: {len(final_df_clean)}")
print(f"    Rango: {final_df_clean['timestamp'].min()} a {final_df_clean['timestamp'].max()}")
print()

# ============================================================================
# PARTE 6: REPORTE FINAL
# ============================================================================

print("=" * 80)
print("PARTE 6: REPORTE FINAL")
print("=" * 80)
print()

print(f"6.1 Distribución del regime_target (Y):")
target_dist = final_df_clean['regime_target'].value_counts(normalize=True).sort_index()
for label, pct in target_dist.items():
    label_name = "FAVORABLE (Operar)" if label == 1 else "DESFAVORABLE (No operar)"
    print(f"    {label_name}: {int((1-pct)*100)}% de los períodos")

print()

# Estadísticas de features
print(f"6.2 Estadísticas de X_filter (Features):")
print()
for col in regime_features:
    print(f"    {col}:")
    print(f"      Mean: {final_df_clean[col].mean():.4f}")
    print(f"      Std:  {final_df_clean[col].std():.4f}")
    print(f"      Min:  {final_df_clean[col].min():.4f}")
    print(f"      Max:  {final_df_clean[col].max():.4f}")
    print()

# Guardar dataset final
output_file = '/Users/jhonathan/scalpingBot/regime_filter_dataset.csv'
final_df_clean.to_csv(output_file, index=False)
print(f"6.3 Dataset final guardado: {output_file}")
print(f"    - Filas: {len(final_df_clean)}")
print(f"    - Columnas: {list(final_df_clean.columns)}")
print()

# Resumen de los períodos favorables vs desfavorables
print(f"6.4 Análisis de regímenes:")
favorable_indices = final_df_clean[final_df_clean['regime_target'] == 1].index
desfavorable_indices = final_df_clean[final_df_clean['regime_target'] == 0].index

if len(favorable_indices) > 0:
    favorable_pf = final_df_clean.loc[favorable_indices, 'rolling_pf'].mean()
    print(f"    Regímenes FAVORABLES (target=1):")
    print(f"      - Cantidad: {len(favorable_indices)}")
    print(f"      - % del dataset: {(len(favorable_indices)/len(final_df_clean))*100:.2f}%")
    print(f"      - Rolling PF promedio: {favorable_pf:.4f}")
    print()

if len(desfavorable_indices) > 0:
    desfavorable_pf = final_df_clean.loc[desfavorable_indices, 'rolling_pf'].mean()
    print(f"    Regímenes DESFAVORABLES (target=0):")
    print(f"      - Cantidad: {len(desfavorable_indices)}")
    print(f"      - % del dataset: {(len(desfavorable_indices)/len(final_df_clean))*100:.2f}%")
    print(f"      - Rolling PF promedio: {desfavorable_pf:.4f}")
    print()

print()
print("=" * 80)
print("SCRIPT COMPLETADO EXITOSAMENTE")
print("=" * 80)
print()
print("RESUMEN:")
print("  - Ground Truth: Retornos del Bot de Señal (oos_signals_30m.csv)")
print("  - Target (Y): regime_target (rolling PF > 1.2 threshold)")
print("  - Features (X): ADX_14 (fuerza tendencia), ATR_14n (volatilidad %), CHOP_14 (rango vs tendencia)")
print("  - Dataset Final: regime_filter_dataset.csv")
print("=" * 80)

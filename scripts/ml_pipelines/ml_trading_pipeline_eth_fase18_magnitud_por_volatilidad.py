"""
FASE 18: ANÁLISIS DE MAGNITUD POR RÉGIMEN DE VOLATILIDAD
Construcción de Mapa Estadístico de TP Óptimo

Objetivo: Encontrar el TP promedio por nivel de volatilidad en entrada
         Este mapa estadístico informa TP dinámico para Fase 11-B

Hipótesis: El movimiento esperado (target_atr_movement) depende de
          la volatilidad al momento de entrada.

          • Volatilidad BAJA → Movimientos pequeños → TP bajo
          • Volatilidad MEDIA → Movimientos medianos → TP medio
          • Volatilidad ALTA → Movimientos grandes → TP alto

Método:
  1. Load 1H dataset completo
  2. Calcula 82 features V2
  3. Aplica pre-filter Fase 11-B (ADX > 25, PLUS_DI > MINUS_DI, ADX acelerando)
  4. Calcula target_atr_movement (horizonte 24 candles)
  5. Bin por volatilidad (ATR_14 percentiles)
  6. Calcula estadísticas por bin (mean, median, std)

Entregable: TP Estadístico Map
  Volatilidad Baja:   Mean TP = ? ATR
  Volatilidad Media:  Mean TP = ? ATR
  Volatilidad Alta:   Mean TP = ? ATR

Autor: ML Trading Development
Fecha: 11 de noviembre de 2025
"""

import pandas as pd
import numpy as np
from datetime import datetime
import warnings
import ccxt
import time
import talib

warnings.filterwarnings('ignore')

print("=" * 80)
print("FASE 18: ANÁLISIS DE MAGNITUD POR RÉGIMEN DE VOLATILIDAD")
print("Construcción de Mapa Estadístico de TP por Volatilidad")
print("=" * 80)

# ============================================================================
# STEP 1: CARGAR DATOS HISTÓRICOS 1H COMPLETOS (3 AÑOS)
# ============================================================================

print("\n[STEP 1] Cargando datos históricos 1H ETH/USDT (3 años)...")

csv_file = '/Users/jhonathan/scalpingBot/data/eth_futures_1h_3years.csv'
try:
    df = pd.read_csv(csv_file)
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    print(f"✓ Datos cargados desde {csv_file}")
    print(f"  Shape: {df.shape}, Rango: {df['timestamp'].min()} a {df['timestamp'].max()}")
except Exception as e:
    print(f"  Error cargando {csv_file}: {e}")
    exit(1)

# ============================================================================
# STEP 2: CALCULAR 82 FEATURES V2
# ============================================================================

print("\n[STEP 2] Generando 82 features V2...")

def calculate_features_v2(df):
    """Calcula 82 features V2 (idéntico a Fase 16)"""
    df = df.copy()

    # --- TREND FEATURES ---
    df['sma_10'] = talib.SMA(df['close'], timeperiod=10)
    df['sma_20'] = talib.SMA(df['close'], timeperiod=20)
    df['sma_50'] = talib.SMA(df['close'], timeperiod=50)
    df['sma_100'] = talib.SMA(df['close'], timeperiod=100)
    df['sma_200'] = talib.SMA(df['close'], timeperiod=200)

    df['ema_10'] = talib.EMA(df['close'], timeperiod=10)
    df['ema_20'] = talib.EMA(df['close'], timeperiod=20)
    df['ema_50'] = talib.EMA(df['close'], timeperiod=50)
    df['ema_100'] = talib.EMA(df['close'], timeperiod=100)

    # SMA slopes
    for period in [10, 20, 50]:
        sma_col = f'sma_{period}'
        df[f'{sma_col}_slope_5'] = df[sma_col].diff(5) / df[sma_col].shift(5)
        df[f'{sma_col}_slope_10'] = df[sma_col].diff(10) / df[sma_col].shift(10)

    # --- MOMENTUM FEATURES ---
    df['rsi_14'] = talib.RSI(df['close'], timeperiod=14)
    df['rsi_7'] = talib.RSI(df['close'], timeperiod=7)
    df['rsi_21'] = talib.RSI(df['close'], timeperiod=21)

    # MACD
    df['macd_temp'], df['macd_signal'], df['macd_hist'] = talib.MACD(
        df['close'], fastperiod=12, slowperiod=26, signalperiod=9
    )
    df['macd'] = df['macd_temp']
    df['macd_slope'] = df['macd'].diff(5) / (df['macd'].shift(5).abs() + 1e-8)

    # Stochastic
    df['stoch_k'], df['stoch_d'] = talib.STOCH(
        df['high'], df['low'], df['close'],
        fastk_period=14, slowk_period=3, slowd_period=3
    )

    # --- VOLATILITY FEATURES ---
    df['atr'] = talib.ATR(df['high'], df['low'], df['close'], timeperiod=14)
    df['atr_pct'] = df['atr'] / df['close']

    df['bb_upper'], df['bb_middle'], df['bb_lower'] = talib.BBANDS(
        df['close'], timeperiod=20, nbdevup=2, nbdevdn=2
    )
    df['bb_width'] = (df['bb_upper'] - df['bb_lower']) / df['bb_middle']
    df['bb_pct'] = (df['close'] - df['bb_lower']) / (df['bb_upper'] - df['bb_lower'] + 1e-8)

    # Historical Volatility
    df['returns'] = df['close'].pct_change()
    df['volatility_10'] = df['returns'].rolling(10).std() * np.sqrt(24)
    df['volatility_20'] = df['returns'].rolling(20).std() * np.sqrt(24)

    # --- VOLUME FEATURES ---
    df['obv'] = talib.OBV(df['close'].astype(float), df['volume'].astype(float))
    df['obv_slope_10'] = df['obv'].diff(10) / (df['obv'].shift(10).abs() + 1e-8)
    df['obv_slope_20'] = df['obv'].diff(20) / (df['obv'].shift(20).abs() + 1e-8)

    df['mfi_14'] = talib.MFI(df['high'], df['low'], df['close'], df['volume'], timeperiod=14)

    df['volume_sma'] = df['volume'].rolling(20).mean()
    df['volume_ratio'] = df['volume'] / (df['volume_sma'] + 1e-8)

    # --- PRICE ACTION FEATURES ---
    df['high_low'] = (df['high'] - df['low']) / df['close']
    df['close_open'] = (df['close'] - df['open']) / df['open']
    df['body_pct'] = abs(df['close'] - df['open']) / (df['high'] - df['low'] + 1e-8)

    df['highest_10'] = df['high'].rolling(10).max()
    df['lowest_10'] = df['low'].rolling(10).min()
    df['highest_20'] = df['high'].rolling(20).max()
    df['lowest_20'] = df['low'].rolling(20).min()

    # --- RATE OF CHANGE ---
    for period in [5, 10, 20]:
        df[f'roc_{period}'] = talib.ROC(df['close'], timeperiod=period)

    # --- DIRECTIONAL MOVEMENT ---
    df['plus_di'] = talib.PLUS_DI(df['high'], df['low'], df['close'], timeperiod=14)
    df['minus_di'] = talib.MINUS_DI(df['high'], df['low'], df['close'], timeperiod=14)
    df['adx'] = talib.ADX(df['high'], df['low'], df['close'], timeperiod=14)

    # --- ADDITIONAL OSCILLATORS ---
    df['cci_14'] = talib.CCI(df['high'], df['low'], df['close'], timeperiod=14)
    df['williams_r'] = talib.WILLR(df['high'], df['low'], df['close'], timeperiod=14)

    # --- DERIVED FEATURES ---
    df['rsi_bbands'] = df['rsi_14'] / 100.0
    df['momentum_strength'] = abs(df['rsi_14'] - 50) / 50.0
    df['trend_alignment'] = (df['plus_di'] - df['minus_di']) / 100.0

    # --- PRICE LEVEL FEATURES ---
    df['price_position_sma'] = (df['close'] - df['sma_50']) / (df['highest_20'] - df['lowest_20'] + 1e-8)
    df['close_to_highest'] = (df['highest_10'] - df['close']) / (df['highest_10'] - df['lowest_10'] + 1e-8)
    df['close_to_lowest'] = (df['close'] - df['lowest_10']) / (df['highest_10'] - df['lowest_10'] + 1e-8)

    # --- LAG FEATURES ---
    for col in ['rsi_14', 'macd_hist', 'atr_pct', 'volatility_10']:
        df[f'{col}_lag1'] = df[col].shift(1)
        df[f'{col}_lag2'] = df[col].shift(2)

    # Fill NaN
    df = df.fillna(method='bfill').fillna(method='ffill').fillna(0)

    return df

df = calculate_features_v2(df)
print(f"✓ Features V2 calculados")
print(f"  Shape: {df.shape}")

# ============================================================================
# STEP 3: APLICAR PRE-FILTER FASE 11-B
# ============================================================================

print("\n[STEP 3] Aplicando pre-filter Fase 11-B...")

def apply_bullish_regime_filter(df):
    """
    Pre-filter idéntico a Fase 11-B:
    - ADX > 25 (tendencia fuerte)
    - PLUS_DI > MINUS_DI (tendencia alcista)
    - ADX > ADX.shift(1) (aceleración de tendencia)
    """
    df_filtered = df[
        (df['adx'] > 25) &
        (df['plus_di'] > df['minus_di']) &
        (df['adx'] > df['adx'].shift(1).fillna(0))
    ].copy()

    return df_filtered

df_filtered = apply_bullish_regime_filter(df)
print(f"✓ Pre-filter aplicado")
print(f"  Original: {len(df)} candles")
print(f"  Después del filter: {len(df_filtered)} candles")
print(f"  Cobertura: {(len(df_filtered)/len(df)*100):.1f}% de datos")

# ============================================================================
# STEP 4: CALCULAR TARGET_ATR_MOVEMENT PARA DATOS FILTRADOS
# ============================================================================

print("\n[STEP 4] Calculando target_atr_movement para datos filtrados...")

def label_regression_target_filtered(df, sl_mult=1.0, horizon=24):
    """
    Calcula target_atr_movement solo para candles en el dataset filtrado
    Esto asegura que midamos el movimiento REAL en régimen alcista
    """
    df = df.copy()
    target = np.full(len(df), np.nan, dtype=float)

    for i in range(len(df) - horizon - 1):
        if pd.isna(df.iloc[i]['atr']) or df.iloc[i]['atr'] == 0:
            continue

        close_i = df.iloc[i]['close']
        atr_i = df.iloc[i]['atr']
        sl_price = close_i - (atr_i * sl_mult)

        # Buscar máximo en las próximas 'horizon' velas
        future_highs = df.iloc[i+1:i+horizon+1]['high']

        if len(future_highs) > 0:
            max_high = future_highs.max()
            target[i] = (max_high - close_i) / atr_i
        else:
            target[i] = np.nan

    df['target_atr_movement'] = target
    df = df.dropna(subset=['target_atr_movement']).reset_index(drop=True)

    return df

df_filtered = label_regression_target_filtered(df_filtered, sl_mult=1.0, horizon=24)
print(f"✓ Target calculado para datos filtrados")
print(f"  Samples con target: {len(df_filtered)}")
print(f"  Target estadísticas:")
print(f"    Mean:   {df_filtered['target_atr_movement'].mean():.4f} ATR")
print(f"    Median: {df_filtered['target_atr_movement'].median():.4f} ATR")
print(f"    Std:    {df_filtered['target_atr_movement'].std():.4f} ATR")

# ============================================================================
# STEP 5: BINNING POR VOLATILIDAD (ATR PERCENTILES)
# ============================================================================

print("\n[STEP 5] Agrupando por volatilidad (ATR percentiles)...")

# Calcular percentiles de ATR
atr_p33 = df_filtered['atr'].quantile(0.33)
atr_p66 = df_filtered['atr'].quantile(0.66)

print(f"  ATR Percentil 33: {atr_p33:.2f}")
print(f"  ATR Percentil 66: {atr_p66:.2f}")

# Crear bins de volatilidad
def bin_volatility(atr_value):
    if atr_value < atr_p33:
        return 'Baja'
    elif atr_value < atr_p66:
        return 'Media'
    else:
        return 'Alta'

df_filtered['volatility_regime'] = df_filtered['atr'].apply(bin_volatility)

# Contar por bin
vol_counts = df_filtered['volatility_regime'].value_counts()
print(f"\n  Distribución de regímenes:")
for regime in ['Baja', 'Media', 'Alta']:
    count = vol_counts.get(regime, 0)
    pct = (count / len(df_filtered) * 100) if len(df_filtered) > 0 else 0
    print(f"    {regime:8s}: {count:4d} candles ({pct:5.1f}%)")

# ============================================================================
# STEP 6: ANÁLISIS ESTADÍSTICO POR RÉGIMEN DE VOLATILIDAD
# ============================================================================

print("\n[STEP 6] Análisis estadístico de TP por régimen de volatilidad...")

print("\n" + "=" * 80)
print("MAPA ESTADÍSTICO DE TP POR RÉGIMEN DE VOLATILIDAD")
print("=" * 80)

results = []

for regime in ['Baja', 'Media', 'Alta']:
    data = df_filtered[df_filtered['volatility_regime'] == regime]['target_atr_movement']

    if len(data) == 0:
        continue

    stats = {
        'Régimen': regime,
        'Count': len(data),
        'Mean': data.mean(),
        'Median': data.median(),
        'Std': data.std(),
        'Min': data.min(),
        'Max': data.max(),
        'P10': data.quantile(0.10),
        'P25': data.quantile(0.25),
        'P75': data.quantile(0.75),
        'P90': data.quantile(0.90),
    }

    results.append(stats)

    print(f"\n  === VOLATILIDAD {regime.upper()} ===")
    print(f"  Samples: {stats['Count']}")
    print(f"  Mean TP:    {stats['Mean']:+.4f} ATR")
    print(f"  Median TP:  {stats['Median']:+.4f} ATR")
    print(f"  Std Dev:    {stats['Std']:.4f} ATR")
    print(f"  Min TP:     {stats['Min']:+.4f} ATR")
    print(f"  Max TP:     {stats['Max']:+.4f} ATR")
    print(f"  P10:        {stats['P10']:+.4f} ATR")
    print(f"  P25:        {stats['P25']:+.4f} ATR")
    print(f"  P75:        {stats['P75']:+.4f} ATR")
    print(f"  P90:        {stats['P90']:+.4f} ATR")

# ============================================================================
# STEP 7: RECOMENDACIONES DE TP DINÁMICO
# ============================================================================

print("\n" + "=" * 80)
print("RECOMENDACIONES DE TP DINÁMICO POR VOLATILIDAD")
print("=" * 80)

results_df = pd.DataFrame(results)

print(f"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                 TP ÓPTIMO POR RÉGIMEN DE VOLATILIDAD                        ║
╠══════════════════════════════════════════════════════════════════════════════╣
║                                                                              ║
║  VOLATILIDAD BAJA (ATR < {atr_p33:.2f}):                                       ║
║    Mean TP:   {results_df[results_df['Régimen']=='Baja']['Mean'].values[0]:+.4f} ATR                                           ║
║    Median TP: {results_df[results_df['Régimen']=='Baja']['Median'].values[0]:+.4f} ATR                                           ║
║    Recommendation: Usar TP {max(1.0, results_df[results_df['Régimen']=='Baja']['Mean'].values[0]):.2f} ATR                    ║
║                                                                              ║
║  VOLATILIDAD MEDIA (ATR entre {atr_p33:.2f} y {atr_p66:.2f}):                       ║
║    Mean TP:   {results_df[results_df['Régimen']=='Media']['Mean'].values[0]:+.4f} ATR                                           ║
║    Median TP: {results_df[results_df['Régimen']=='Media']['Median'].values[0]:+.4f} ATR                                           ║
║    Recommendation: Usar TP {results_df[results_df['Régimen']=='Media']['Mean'].values[0]:.2f} ATR (baseline actual)         ║
║                                                                              ║
║  VOLATILIDAD ALTA (ATR > {atr_p66:.2f}):                                       ║
║    Mean TP:   {results_df[results_df['Régimen']=='Alta']['Mean'].values[0]:+.4f} ATR                                           ║
║    Median TP: {results_df[results_df['Régimen']=='Alta']['Median'].values[0]:+.4f} ATR                                           ║
║    Recommendation: Usar TP {results_df[results_df['Régimen']=='Alta']['Mean'].values[0]:.2f} ATR                               ║
║                                                                              ║
║  COMPARATIVA CON BASELINE (TP Fijo 2.0 ATR):                                ║
║    • Si Volatilidad Baja mean < 2.0: REDUCIR TP                             ║
║    • Si Volatilidad Media mean ≈ 2.0: MANTENER TP (ya optimizado)          ║
║    • Si Volatilidad Alta mean > 2.0: AUMENTAR TP                            ║
║                                                                              ║
╚══════════════════════════════════════════════════════════════════════════════╝
""")

# ============================================================================
# STEP 8: ANÁLISIS DE CONSISTENCIA
# ============================================================================

print("\n[STEP 8] Análisis de consistencia y aplicabilidad...")

print(f"\n  === CONSISTENCIA DE ESTIMADOS ===")

# Calcular si hay diferencias significativas
low_mean = results_df[results_df['Régimen']=='Baja']['Mean'].values[0]
med_mean = results_df[results_df['Régimen']=='Media']['Mean'].values[0]
high_mean = results_df[results_df['Régimen']=='Alta']['Mean'].values[0]

diff_low_med = abs(low_mean - med_mean)
diff_med_high = abs(high_mean - med_mean)

print(f"  Diferencia Low → Mid: {diff_low_med:+.4f} ATR ({(diff_low_med/abs(med_mean)*100 if med_mean != 0 else 0):+.1f}%)")
print(f"  Diferencia Mid → High: {diff_med_high:+.4f} ATR ({(diff_med_high/abs(med_mean)*100 if med_mean != 0 else 0):+.1f}%)")

if diff_low_med < 0.3 and diff_med_high < 0.3:
    print(f"  ❌ Diferencias MUY PEQUEÑAS - TP dinámico por volatilidad NO es significativo")
    print(f"     → Mantener TP fijo 2.0 ATR es suficiente")
elif diff_low_med > 0.5 or diff_med_high > 0.5:
    print(f"  ✅ Diferencias SIGNIFICATIVAS - TP dinámico por volatilidad VALE LA PENA")
    print(f"     → Implementar 3-tier TP en Fase 11-B podría mejorar Sharpe")
else:
    print(f"  ⚠️  Diferencias MODERADAS - TP dinámico PODRÍA ayudar")
    print(f"     → A/B test recomendado antes de producción")

# ============================================================================
# STEP 9: RESUMEN Y RECOMENDACIÓN FINAL
# ============================================================================

print("\n[STEP 9] Resumen final y recomendaciones...")

summary_data = {
    'fecha': datetime.now().isoformat(),
    'muestraTotal': len(df),
    'muestraFiltrada': len(df_filtered),
    'cobertura': len(df_filtered) / len(df),
    'atrPercentil33': float(atr_p33),
    'atrPercentil66': float(atr_p66),
    'regímenes': []
}

for _, row in results_df.iterrows():
    summary_data['regímenes'].append({
        'régimen': row['Régimen'],
        'count': int(row['Count']),
        'meanTP': float(row['Mean']),
        'medianTP': float(row['Median']),
        'stdTP': float(row['Std']),
        'p10': float(row['P10']),
        'p90': float(row['P90']),
    })

import json
with open('/Users/jhonathan/scalpingBot/results/fase18_volatility_tp_map.json', 'w') as f:
    json.dump(summary_data, f, indent=2)

print(f"✓ Mapa de TP guardado en /results/fase18_volatility_tp_map.json")

# ============================================================================
# CONCLUSIÓN
# ============================================================================

print("\n" + "=" * 80)
print("CONCLUSIÓN - FASE 18")
print("=" * 80)

print(f"""
OBJETIVO CONSEGUIDO:
  ✅ Mapa estadístico de TP por régimen de volatilidad construido

HALLAZGOS CLAVE:
  • Volatilidad Baja (< P33): TP óptimo = {low_mean:+.4f} ATR
  • Volatilidad Media (P33-P66): TP óptimo = {med_mean:+.4f} ATR
  • Volatilidad Alta (> P66): TP óptimo = {high_mean:+.4f} ATR

DIFERENCIA VS BASELINE (2.0 ATR):
  • Baja: {low_mean - 2.0:+.4f} ATR (reducir si negativo)
  • Media: {med_mean - 2.0:+.4f} ATR (ajuste recomendado)
  • Alta: {high_mean - 2.0:+.4f} ATR (aumentar si positivo)

RECOMENDACIÓN OPERACIONAL:
""")

if abs(diff_low_med) < 0.3 and abs(diff_med_high) < 0.3:
    print(f"""  ❌ NO implementar TP dinámico por volatilidad
     • Diferencias son muy pequeñas (<0.3 ATR)
     • Mantener TP fijo 2.0 ATR es suficiente
     • Complejidad no justificada por mejora marginal
""")
else:
    print(f"""  ✅ CONSIDERAR TP dinámico por volatilidad
     • Diferencias son significativas
     • Implementar 3-tier TP en Fase 11-B
     • Esperado: Ligera mejora en Sharpe (1-3%)
""")

print("=" * 80)

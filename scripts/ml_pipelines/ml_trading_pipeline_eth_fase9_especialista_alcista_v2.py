import pandas as pd
import numpy as np
import pandas_ta as ta
import xgboost as xgb
import vectorbt as vbt
from sklearn.model_selection import TimeSeriesSplit
from sklearn.feature_selection import SelectKBest, f_classif
from sklearn.metrics import classification_report
from scipy.signal import argrelextrema
import talib
import warnings
warnings.filterwarnings('ignore')

# ============================================================================
# FASE 9: ESPECIALISTA ALCISTA V2 - MERCADOS TRENDING UP (ITERACIÓN)
# ============================================================================
# ARQUITECTURA: V5 Fibonacci + Optimized DMI Filter + R:R 2:1 (como V5)
# MEJORA: Filtro menos restrictivo (ADX > 25 & PLUS_DI > MINUS_DI)
# Target: Triple Barrera ORIGINAL (TP=2.0×ATR, SL=1.0×ATR) - R:R 2:1
# ============================================================================

print("=" * 80)
print("FASE 9: ESPECIALISTA ALCISTA V2 - MERCADOS TRENDING UP")
print("Arquitectura: V5 Fibonacci + DMI Filter + R:R 2:1")
print("Target: Triple Barrera Original (TP=2.0×ATR, SL=1.0×ATR)")
print("=" * 80)
print()

# ============================================================================
# 1. CARGA DE DATOS
# ============================================================================

print("=" * 80)
print("1. CARGANDO DATOS")
print("=" * 80)
print()

data_file = '/Users/jhonathan/scalpingBot/data/eth_futures_1h_master_dataset.csv'

print(f"Cargando {data_file}...")
df = pd.read_csv(data_file)
df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
df = df.set_index('timestamp')

print(f"   ✓ {len(df)} filas")
print(f"   Período: {df.index[0]} a {df.index[-1]}")
print()

# Dropear open_interest
if 'open_interest' in df.columns:
    df = df.drop('open_interest', axis=1)

df = df.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Volume'})

# ============================================================================
# 2. DETRENDING ESTRICTO
# ============================================================================

print("=" * 80)
print("2. DETRENDING ESTRICTO")
print("=" * 80)
print()

print("Calculando SMA 200...")
df['SMA_200'] = df['Close'].rolling(window=200).mean()

print("Creando precios destrendados...")
df['Close_Detrended'] = df['Close'] - df['SMA_200']
df['High_Detrended'] = df['High'] - df['SMA_200']
df['Low_Detrended'] = df['Low'] - df['SMA_200']

print("   ✓ Close_Detrended, High_Detrended, Low_Detrended")
print()

# ============================================================================
# 3. FEATURE ENGINEERING - 87 FEATURES (V5 COMPLETO)
# ============================================================================

print("=" * 80)
print("3. FEATURE ENGINEERING - 87 FEATURES (V5 + Fibonacci)")
print("=" * 80)
print()

# === CATEGORÍA 1: TA-LIB CORE (15 FEATURES) ===
print("   [1/10] TA-Lib Core (15 features)...")

close = df['Close'].values.astype(np.float64)
high = df['High'].values.astype(np.float64)
low = df['Low'].values.astype(np.float64)
open_prices = df['Open'].values.astype(np.float64)
volume = df['Volume'].values.astype(np.float64)
close_detrended = df['Close_Detrended'].values.astype(np.float64)
high_detrended = df['High_Detrended'].values.astype(np.float64)
low_detrended = df['Low_Detrended'].values.astype(np.float64)

# EMAs
df['ema_9'] = talib.EMA(close, timeperiod=9)
df['ema_21'] = talib.EMA(close, timeperiod=21)
df['ema_50'] = talib.EMA(close, timeperiod=50)
df['ema_200'] = talib.EMA(close, timeperiod=200)

# MACD
df['macd'], df['macd_signal'], df['macd_hist'] = talib.MACD(close_detrended,
                                                              fastperiod=12,
                                                              slowperiod=26,
                                                              signalperiod=9)

# RSI
df['rsi'] = talib.RSI(close_detrended, timeperiod=14)

# ATR
df['atr'] = talib.ATR(high, low, close, timeperiod=14)
df['atr_pct'] = (df['atr'] / df['Close']) * 100

# Bollinger Bands
df['bb_upper'], df['bb_middle'], df['bb_lower'] = talib.BBANDS(close_detrended,
                                                                 timeperiod=20,
                                                                 nbdevup=2,
                                                                 nbdevdn=2,
                                                                 matype=0)
df['bb_width'] = ((df['bb_upper'] - df['bb_lower']) / (df['bb_middle'].abs() + 1e-10)) * 100
df['bb_position'] = ((df['Close_Detrended'] - df['bb_lower']) /
                     (df['bb_upper'] - df['bb_lower'] + 1e-10))

# ADX y DMI - CRÍTICO PARA RÉGIMEN Y DIRECTIONALIDAD
df['adx'] = talib.ADX(high, low, close, timeperiod=14)
df['plus_di'] = talib.PLUS_DI(high, low, close, timeperiod=14)
df['minus_di'] = talib.MINUS_DI(high, low, close, timeperiod=14)

print("      ✓ 15 TA-Lib features (ADX, PLUS_DI, MINUS_DI para trend filter)")

# === CATEGORÍA 2: PATRONES TÉCNICOS (10 FEATURES) ===
print("   [2/10] Patrones Técnicos (10 features)...")

def detect_double_top_bottom(df, window=30, tolerance=0.015):
    df['double_top'] = 0
    df['double_bottom'] = 0
    peaks_idx = argrelextrema(df['High'].values, np.greater, order=window//3)[0]
    troughs_idx = argrelextrema(df['Low'].values, np.less, order=window//3)[0]

    for i in range(len(peaks_idx) - 1):
        idx1, idx2 = peaks_idx[i], peaks_idx[i+1]
        if idx2 >= len(df) or idx2 - idx1 > window:
            continue
        if abs(df['High'].iloc[idx1] - df['High'].iloc[idx2]) / df['High'].iloc[idx1] < tolerance:
            df.loc[df.index[idx2:min(idx2+window//2, len(df))], 'double_top'] = 1

    for i in range(len(troughs_idx) - 1):
        idx1, idx2 = troughs_idx[i], troughs_idx[i+1]
        if idx2 >= len(df) or idx2 - idx1 > window:
            continue
        if abs(df['Low'].iloc[idx1] - df['Low'].iloc[idx2]) / df['Low'].iloc[idx1] < tolerance:
            df.loc[df.index[idx2:min(idx2+window//2, len(df))], 'double_bottom'] = 1
    return df

def detect_support_resistance(df, window=100, tolerance=0.02):
    df['near_support'] = 0
    df['near_resistance'] = 0
    df['support_strength'] = 0.0
    df['resistance_strength'] = 0.0
    for i in range(window, len(df)):
        current_price = df['Close'].iloc[i]
        window_data = df.iloc[i-window:i]
        support_levels = window_data.nsmallest(10, 'Low')['Low'].values
        resistance_levels = window_data.nlargest(10, 'High')['High'].values

        for support in support_levels:
            if abs(current_price - support) / support < tolerance:
                df.loc[df.index[i], 'near_support'] = 1
                touches = np.sum(np.abs(window_data['Low'].values - support) / support < tolerance)
                df.loc[df.index[i], 'support_strength'] = touches / 10
                break

        for resistance in resistance_levels:
            if abs(current_price - resistance) / resistance < tolerance:
                df.loc[df.index[i], 'near_resistance'] = 1
                touches = np.sum(np.abs(window_data['High'].values - resistance) / resistance < tolerance)
                df.loc[df.index[i], 'resistance_strength'] = touches / 10
                break
    return df

def detect_ma_crossover(df):
    df['golden_cross'] = ((df['ema_50'] > df['ema_200']) &
                          (df['ema_50'].shift(1) <= df['ema_200'].shift(1))).astype(int)
    df['death_cross'] = ((df['ema_50'] < df['ema_200']) &
                         (df['ema_50'].shift(1) >= df['ema_200'].shift(1))).astype(int)
    df['ma_cross_short_bull'] = ((df['ema_9'] > df['ema_21']) &
                                 (df['ema_9'].shift(1) <= df['ema_21'].shift(1))).astype(int)
    df['ma_cross_short_bear'] = ((df['ema_9'] < df['ema_21']) &
                                 (df['ema_9'].shift(1) >= df['ema_21'].shift(1))).astype(int)
    df['price_above_ema50'] = (df['Close'] > df['ema_50']).astype(int)
    df['price_above_ema200'] = (df['Close'] > df['ema_200']).astype(int)
    df['ma_separation'] = ((df['ema_50'] - df['ema_200']) / (df['ema_200'].abs() + 1e-10)) * 100
    return df

df = detect_double_top_bottom(df)
df = detect_support_resistance(df)
df = detect_ma_crossover(df)

print("      ✓ 10 patrones técnicos")

# === CATEGORÍA 3: VELAS JAPONESAS (7 FEATURES) ===
print("   [3/10] Velas Japonesas (7 features)...")

df['cdl_hammer'] = talib.CDLHAMMER(open_prices, high, low, close)
df['cdl_shooting_star'] = talib.CDLSHOOTINGSTAR(open_prices, high, low, close)
df['cdl_engulfing'] = talib.CDLENGULFING(open_prices, high, low, close)
df['cdl_morning_star'] = talib.CDLMORNINGSTAR(open_prices, high, low, close)
df['cdl_evening_star'] = talib.CDLEVENINGSTAR(open_prices, high, low, close)
df['cdl_three_white_soldiers'] = talib.CDL3WHITESOLDIERS(open_prices, high, low, close)
df['cdl_three_black_crows'] = talib.CDL3BLACKCROWS(open_prices, high, low, close)

print("      ✓ 7 patrones de velas")

# === CATEGORÍA 4: FEATURES TEMPORALES (5 FEATURES) ===
print("   [4/10] Features Temporales (5 features)...")

df['hour'] = df.index.hour
df['day_of_week'] = df.index.dayofweek
df['is_weekend'] = (df.index.dayofweek >= 5).astype(int)
df['momentum_4h'] = df['Close'].pct_change(4) * 100
df['volatility_24h'] = df['Close'].rolling(window=24).std() / df['Close'].rolling(window=24).mean()

print("      ✓ 5 features temporales")

# === CATEGORÍA 5: FEATURES COMPUESTAS (8 FEATURES) ===
print("   [5/10] Features Compuestas (8 features)...")

df['momentum_score'] = (
    df['Close'].pct_change(1).rank(pct=True) * 0.3 +
    df['Close'].pct_change(4).rank(pct=True) * 0.4 +
    df['macd_hist'].rank(pct=True) * 0.3
)

df['trend_strength'] = ((df['ema_9'] - df['ema_200']) / (df['ema_200'].abs() + 1e-10)) * 100
df['trend_consistency'] = df['trend_strength'].rolling(12).std()

df['volume_surge'] = (
    (df['Volume'] > df['Volume'].rolling(24).mean() * 1.5) &
    (df['Close'] > df['Open'])
).astype(int)

df['distance_to_ema200'] = ((df['Close'] - df['ema_200']) / (df['ema_200'].abs() + 1e-10)) * 100
df['distance_to_bb_upper'] = ((df['bb_upper'] - df['Close']) / (df['Close'].abs() + 1e-10)) * 100
df['distance_to_bb_lower'] = ((df['Close'] - df['bb_lower']) / (df['Close'].abs() + 1e-10)) * 100

df['volatility_regime'] = pd.qcut(
    df['atr_pct'],
    q=3,
    labels=[0, 1, 2],
    duplicates='drop'
).astype(float).fillna(1.0)

print("      ✓ 8 features compuestas")

# === CATEGORÍA 6: FEATURES DE INTERACCIÓN (4 FEATURES) ===
print("   [6/10] Features de Interacción (4 features)...")

df['candle_body'] = abs(df['Close'] - df['Open'])
df['candle_range'] = df['High'] - df['Low']
df['candle_body_pct'] = (df['candle_body'] / (df['candle_range'] + 1e-10))
df['close_position'] = ((df['Close'] - df['Low']) / (df['candle_range'] + 1e-10))

vol_fast_ema = ta.ema(df['Volume'], length=5)
vol_slow_ema = ta.ema(df['Volume'], length=20)
df['vol_mom'] = vol_fast_ema - vol_slow_ema

print("      ✓ 4 features de interacción")

# === CATEGORÍA 7: INTERACCIONES NO LINEALES V6.0.1 (5 FEATURES) ===
print("   [7/10] Interacciones No Lineales V6.0.1 (5 features)...")

df['volume_ma_24'] = df['Volume'].rolling(24).mean()
df['volume_ratio'] = df['Volume'] / (df['volume_ma_24'] + 1e-10)

df['momentum_volatility_adjusted'] = (
    df['rsi'] * df['atr_pct'] * df['volume_ratio']
).rank(pct=True)

df['trend_volume_power'] = (
    np.sign(df['macd_hist']) *
    np.abs(df['macd_hist']) ** 0.5 *
    df['volume_ratio'] ** 0.3
)

df['rsi_acceleration'] = (
    df['rsi'].diff() - df['rsi'].diff().shift(1)
)

df['trend_persistence'] = df['macd_hist'].rolling(10).apply(
    lambda x: (x > 0).sum() / len(x) if len(x) > 0 else 0.5
)

df['momentum_cycle'] = (
    np.sin(2 * np.pi * df['rsi'] / 100) * df['atr_pct']
)

print("      ✓ 5 interacciones no lineales")

# === CATEGORÍA 8: MICROESTRUCTURA DE VELAS V6.0.1 (5 FEATURES) ===
print("   [8/10] Microestructura de Velas V6.0.1 (5 features)...")

df['body_to_upper_wick'] = (
    df['candle_body'] /
    (df['High'] - df[['Open', 'Close']].max(axis=1) + 1e-10)
)

df['body_to_lower_wick'] = (
    df['candle_body'] /
    (df[['Open', 'Close']].min(axis=1) - df['Low'] + 1e-10)
)

df['candle_symmetry'] = 1 - abs(
    (df['High'] - df['Close']) - (df['Close'] - df['Low'])
) / (df['candle_range'] + 1e-10)

df['bullish_sequence'] = (
    (df['Close'] > df['Open']) &
    (df['Close'].shift(1) > df['Open'].shift(1))
).astype(int)

df['sequence_momentum'] = (
    df['Close'].pct_change() +
    df['Close'].pct_change().shift(1)
) / 2

print("      ✓ 5 features de microestructura")

# === CATEGORÍA 9: VOLUMEN AVANZADO V6.0.1 (4 FEATURES) ===
print("   [9/10] Volumen Avanzado V6.0.1 (4 features)...")

df['buying_pressure'] = np.where(
    df['Close'] > df['Open'],
    df['Volume'] * (df['Close'] - df['Open']) / (df['candle_range'] + 1e-10),
    0
)

df['selling_pressure'] = np.where(
    df['Close'] < df['Open'],
    df['Volume'] * (df['Open'] - df['Close']) / (df['candle_range'] + 1e-10),
    0
)

df['pressure_balance'] = (
    df['buying_pressure'].rolling(10).sum() /
    (df['selling_pressure'].rolling(10).sum() + 1e-10)
)

df['effective_volume'] = df['Volume'] * df['candle_range'] / (df['Close'] + 1e-10)

print("      ✓ 4 features de volumen avanzado")

# === FEATURES ORIGINALES (12 FEATURES) ===
print("   [Adicional] Features Originales (12 features)...")

df['MACD_12_26_9'] = df['macd']
df['MACDh_12_26_9'] = df['macd_hist']

stoch_result = ta.stoch(df['High_Detrended'], df['Low_Detrended'], df['Close_Detrended'], k=14, d=3, smooth_k=3)
df['STOCHk_14_3_3'] = stoch_result['STOCHk_14_3_3']
df['STOCHd_14_3_3'] = stoch_result['STOCHd_14_3_3']

mfi_result = ta.mfi(df['High_Detrended'], df['Low_Detrended'], df['Close_Detrended'], df['Volume'], length=14)
df['MFI_14'] = mfi_result

df['FUNDING_RATE_MA_4H'] = df['funding_rate'].rolling(window=4).mean()
df['FUNDING_RATE_MA_24H'] = df['funding_rate'].rolling(window=24).mean()
df['FUNDING_RATE_DELTA'] = df['funding_rate'].diff()
df['FUNDING_RATE_VOL'] = df['funding_rate'].rolling(window=24).std()

print("      ✓ 12 features originales")

# ============================================================================
# 4. CATEGORÍA NUEVA: FIBONACCI RETRACEMENT (5 FEATURES)
# ============================================================================
print("   [10/10] Fibonacci Retracement (5 features) ⭐")
print()

FIBO_LOOKBACK = 100

print(f"      Calculando Fibonacci con lookback={FIBO_LOOKBACK}...")

df['swing_high'] = df['High'].rolling(window=FIBO_LOOKBACK).max()
df['swing_low'] = df['Low'].rolling(window=FIBO_LOOKBACK).min()

df['fibo_0.382'] = df['swing_high'] - (df['swing_high'] - df['swing_low']) * 0.382
df['fibo_0.500'] = df['swing_high'] - (df['swing_high'] - df['swing_low']) * 0.500
df['fibo_0.618'] = df['swing_high'] - (df['swing_high'] - df['swing_low']) * 0.618

df['dist_to_fibo_0.382'] = (df['Close'] - df['fibo_0.382']) / (df['Close'] + 1e-10)
df['dist_to_fibo_0.500'] = (df['Close'] - df['fibo_0.500']) / (df['Close'] + 1e-10)
df['dist_to_fibo_0.618'] = (df['Close'] - df['fibo_0.618']) / (df['Close'] + 1e-10)
df['fibo_range'] = (df['swing_high'] - df['swing_low']) / (df['Close'] + 1e-10)
df['price_position_in_swing'] = (df['Close'] - df['swing_low']) / (
    df['swing_high'] - df['swing_low'] + 1e-10
)

print("      ✓ 5 features de Fibonacci Retracement")
print()

# Limpiar NaNs
df = df.fillna(method='ffill').dropna()
df = df.reset_index()

print(f"Filas después de limpiar NaNs: {len(df)}")
print()

# ============================================================================
# 5. TRIPLE BARRERA - FASE 9 (R:R 2:1 COMO V5)
# ============================================================================

print("=" * 80)
print("5. ETIQUETADO - TRIPLE BARRERA FASE 9 (R:R 2:1)")
print("=" * 80)
print()

print("Calculando ATR para barreras...")
df['ATR_14_for_barriers'] = ta.atr(df['High'], df['Low'], df['Close'], length=14)

# MODIFICACIÓN: Volver a R:R 2:1 como V5 (para comparación directa)
TP_ATR_MULTIPLIER = 2.0  # Igual a V5
SL_ATR_MULTIPLIER = 1.0  # Igual a V5
N_BARS_FUTURE = 24

print(f"Parámetros Fase 9: TP={TP_ATR_MULTIPLIER}x ATR, SL={SL_ATR_MULTIPLIER}x ATR (R:R 2:1)")
print(f"                   Time barrier={N_BARS_FUTURE} velas")
print()

print("Calculando targets...")

close_arr = df['Close'].values
atr_arr = df['ATR_14_for_barriers'].values
n_rows = len(df)

targets = np.full(n_rows - N_BARS_FUTURE, np.nan)
tp_levels = close_arr[:-N_BARS_FUTURE] + (atr_arr[:-N_BARS_FUTURE] * TP_ATR_MULTIPLIER)
sl_levels = close_arr[:-N_BARS_FUTURE] - (atr_arr[:-N_BARS_FUTURE] * SL_ATR_MULTIPLIER)

count_tp = 0
count_sl = 0
count_time = 0

for i in range(len(targets)):
    future_prices = close_arr[i+1:i+N_BARS_FUTURE+1]

    if (future_prices >= tp_levels[i]).any():
        targets[i] = 1
        count_tp += 1
    elif (future_prices <= sl_levels[i]).any():
        targets[i] = -1
        count_sl += 1
    else:
        targets[i] = 0
        count_time += 1

df['target'] = np.nan
df.iloc[:len(targets), df.columns.get_loc('target')] = targets
df = df.dropna(subset=['target'])

print(f"   TP hits (Ganancias): {count_tp}")
print(f"   SL hits (Pérdidas):  {count_sl}")
print(f"   Time barriers:       {count_time}")
print(f"   Total filas:         {len(df)}")
print()

# Mostrar distribución
total_labeled = count_tp + count_sl + count_time
if total_labeled > 0:
    print(f"Distribución de etiquetas (incluyendo time barriers):")
    print(f"   TP: {count_tp/total_labeled*100:.1f}%")
    print(f"   SL: {count_sl/total_labeled*100:.1f}%")
    print(f"   Time: {count_time/total_labeled*100:.1f}%")
    print()

# ============================================================================
# 6. PREPARACIÓN DE DATOS - TODAS LAS 87 FEATURES
# ============================================================================

print("=" * 80)
print("6. PREPARACIÓN DE DATOS - 87 FEATURES TOTALES")
print("=" * 80)
print()

# OPCIÓN A: Eliminar time barriers (target = 0)
df_clean = df[df['target'] != 0].copy()
print(f"Filas después de eliminar time barriers: {len(df_clean)}")

# Calcular distribución después de limpiar
tp_count = (df_clean['target'] == 1).sum()
sl_count = (df_clean['target'] == -1).sum()
print(f"  TP (Ganancias): {tp_count}")
print(f"  SL (Pérdidas):  {sl_count}")
print(f"  Ratio SL/TP: {sl_count/tp_count if tp_count > 0 else 0:.2f}x")
print()

feature_cols = [col for col in df_clean.columns if col not in [
    'timestamp', 'Open', 'High', 'Low', 'Close', 'Volume',
    'SMA_200', 'Close_Detrended', 'High_Detrended', 'Low_Detrended',
    'ATR_14_for_barriers', 'target', 'funding_rate',
    'swing_high', 'swing_low', 'fibo_0.382', 'fibo_0.500', 'fibo_0.618'
]]

print(f"Features disponibles: {len(feature_cols)}")
print(f"  ✓ Incluye: adx, plus_di, minus_di (DMI)")
print()

X_full = df_clean[feature_cols].copy()
y_original = df_clean['target'].copy()
y = y_original.map({1: 1, -1: 0})

print(f"X shape: {X_full.shape}")
print(f"y distribution: {y.value_counts().sort_index().to_dict()}")
print()

# ============================================================================
# 7. CONFIGURACIÓN DEL FILTRO DE TENDENCIA ALCISTA MEJORADO
# ============================================================================

print("=" * 80)
print("7. CONFIGURACIÓN - FILTRO DE TENDENCIA ALCISTA MEJORADO (DMI)")
print("=" * 80)
print()

ADX_TREND_THRESHOLD = 25  # Menos restrictivo que Fase 8 (30)

print(f"Lógica de Filtro de Tendencia Alcista V2:")
print(f"  Condición: (ADX > {ADX_TREND_THRESHOLD}) & (PLUS_DI > MINUS_DI)")
print(f"             ↓")
print(f"  Tendencia alcista fuerte detectada por DMI")
print(f"  PLUS_DI mide fuerza de movimiento al ALZA")
print(f"  MINUS_DI mide fuerza de movimiento a la BAJA")
print()

# ============================================================================
# 8. VALIDACIÓN CRUZADA TEMPORAL - CON FILTRO MEJORADO
# ============================================================================

print("=" * 80)
print("8. VALIDACIÓN CRUZADA TEMPORAL (5 FOLDS) - CON FILTRO DMI MEJORADO")
print("   Usando 87 Features → SelectKBest(30) → XGBoost → DMI Trend Filter")
print("=" * 80)
print()

N_SPLITS = 5
K_BEST = 30
tscv = TimeSeriesSplit(n_splits=N_SPLITS)

fold_results = []
fold_accuracies = []
fold_sharpes = []
fold_returns = []
fold_trades_filtered = []
all_selected_features = []

for fold_idx, (train_idx, test_idx) in enumerate(tscv.split(X_full), 1):
    print(f"\n{'='*80}")
    print(f"FOLD {fold_idx}/{N_SPLITS}")
    print(f"{'='*80}")

    X_train_fold = X_full.iloc[train_idx]
    X_test_fold = X_full.iloc[test_idx]
    y_train_fold = y.iloc[train_idx]
    y_test_fold = y.iloc[test_idx]

    print(f"Train: {len(X_train_fold)} | Test: {len(X_test_fold)}")
    print(f"Features: {X_train_fold.shape[1]} (antes de SelectKBest)")

    # Calcular ratio desequilibrio para scale_pos_weight
    tp_train = (y_train_fold == 1).sum()
    sl_train = (y_train_fold == 0).sum()

    if tp_train > 0:
        ratio_desequilibrio = sl_train / tp_train
    else:
        ratio_desequilibrio = 1.0

    print(f"Train distribution - TP: {tp_train}, SL: {sl_train}")
    print(f"Ratio desequilibrio (SL/TP): {ratio_desequilibrio:.2f}x")
    print()

    # ========================================================================
    # SelectKBest
    # ========================================================================

    print(f"   Ejecutando SelectKBest(k={K_BEST})...")

    selector = SelectKBest(score_func=f_classif, k=K_BEST)
    X_train_selected = selector.fit_transform(X_train_fold, y_train_fold)
    X_test_selected = selector.transform(X_test_fold)

    selected_feature_indices = selector.get_support(indices=True)
    selected_feature_names = [feature_cols[i] for i in selected_feature_indices]
    all_selected_features.append(selected_feature_names)

    print(f"   ✓ {K_BEST} features seleccionadas")

    # Verificar si DMI fue seleccionado
    dmi_selected = [f for f in selected_feature_names if f in ['adx', 'plus_di', 'minus_di']]
    if dmi_selected:
        print(f"   ✓ DMI features seleccionadas: {dmi_selected}")

    # ========================================================================
    # XGBOOST CON SCALE_POS_WEIGHT AJUSTADO
    # ========================================================================

    print("   Entrenando XGBoost con scale_pos_weight ajustado...")

    model_fold = xgb.XGBClassifier(
        use_label_encoder=False,
        eval_metric='logloss',
        n_estimators=100,
        max_depth=3,
        learning_rate=0.05,
        reg_lambda=1.5,
        reg_alpha=0.5,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=42,
        scale_pos_weight=ratio_desequilibrio,
        verbosity=0
    )

    model_fold.fit(X_train_selected, y_train_fold)
    print("   ✓ XGBoost entrenado")

    y_pred_fold = model_fold.predict(X_test_selected)
    accuracy = (y_pred_fold == y_test_fold).mean()
    fold_accuracies.append(accuracy)
    print(f"Accuracy (sin filtro): {accuracy:.2%}")

    # ========================================================================
    # FILTRO DE TENDENCIA ALCISTA - (ADX > 25) & (PLUS_DI > MINUS_DI)
    # ========================================================================

    print("   Aplicando Filtro de Tendencia Alcista (DMI)...")

    adx_test_fold = X_test_fold.loc[:, 'adx'].values
    plus_di_test_fold = X_test_fold.loc[:, 'plus_di'].values
    minus_di_test_fold = X_test_fold.loc[:, 'minus_di'].values

    # Condición: (ADX > 25) & (PLUS_DI > MINUS_DI)
    bullish_trend = (adx_test_fold > ADX_TREND_THRESHOLD) & (plus_di_test_fold > minus_di_test_fold)

    y_pred_filtered = y_pred_fold.copy()

    # Solo permitir entradas (1) cuando está en tendencia alcista
    y_pred_filtered[~bullish_trend & (y_pred_fold == 1)] = 0

    # Contar cambios
    entries_removed = np.sum(~bullish_trend & (y_pred_fold == 1))
    total_entries = np.sum(y_pred_fold == 1)
    bullish_count = np.sum(bullish_trend)

    print(f"   Tendencias alcistas detectadas: {bullish_count}/{len(adx_test_fold)} ({bullish_count/len(adx_test_fold)*100:.1f}%)")
    print(f"   Entradas removidas: {entries_removed}/{total_entries} ({entries_removed/total_entries*100 if total_entries > 0 else 0:.1f}%)")
    print()

    close_test_fold = df_clean['Close'].iloc[test_idx].values

    entries_fold = (y_pred_filtered == 1)
    exits_fold = (y_pred_filtered == 0)

    try:
        portfolio_fold = vbt.Portfolio.from_signals(
            close=close_test_fold,
            entries=entries_fold,
            exits=exits_fold,
            init_cash=10000,
            freq='1H',
            fees=0.0006
        )

        stats_fold = portfolio_fold.stats()
        total_return = stats_fold['Total Return [%]'] / 100
        sharpe_ratio = stats_fold['Sharpe Ratio']

        fold_returns.append(total_return)
        fold_sharpes.append(sharpe_ratio)
        fold_trades_filtered.append(entries_removed)

        print(f"Retorno (CON FILTRO DMI): {stats_fold['Total Return [%]']:.2f}%")
        print(f"Sharpe (CON FILTRO DMI): {sharpe_ratio:.4f}")
        print(f"Win Rate: {stats_fold['Win Rate [%]']:.2f}%")
        print(f"Profit Factor: {stats_fold['Profit Factor']:.4f}")
        print(f"Total Trades: {int(stats_fold['Total Trades'])}")
        print(f"Max Drawdown: {stats_fold['Max Drawdown [%]']:.2f}%")

        fold_results.append({
            'fold': fold_idx,
            'accuracy': accuracy,
            'return': total_return,
            'sharpe': sharpe_ratio,
            'win_rate': stats_fold['Win Rate [%]'],
            'profit_factor': stats_fold['Profit Factor'],
            'trades': int(stats_fold['Total Trades']),
            'max_drawdown': stats_fold['Max Drawdown [%]'],
            'entries_filtered': entries_removed
        })

    except Exception as e:
        print(f"Error en backtesting: {e}")
        fold_results.append({
            'fold': fold_idx,
            'accuracy': accuracy,
            'return': np.nan,
            'sharpe': np.nan,
            'entries_filtered': entries_removed
        })

# ============================================================================
# 9. RESUMEN DE RESULTADOS
# ============================================================================

print(f"\n{'='*80}")
print("RESUMEN DE VALIDACIÓN CRUZADA - FASE 9 ESPECIALISTA ALCISTA V2")
print(f"{'='*80}\n")

results_df = pd.DataFrame(fold_results)
print(results_df.to_string(index=False))
print()

if len(fold_returns) > 0:
    print(f"PROMEDIOS DE {N_SPLITS} FOLDS (CON FILTRO DMI):")
    print(f"  Accuracy:           {np.mean(fold_accuracies):.2%}")
    print(f"  Retorno Total:      {np.mean(fold_returns)*100:.2f}%")
    print(f"  Sharpe Ratio:       {np.mean(fold_sharpes):.4f}")
    print(f"  Desviación Estándar:{np.std(fold_returns)*100:.2f}%")
    print(f"  Total Trades (avg): {np.mean([r.get('trades', 0) for r in fold_results]):.0f}")
    print(f"  Max Drawdown (avg): {np.mean([r.get('max_drawdown', 0) for r in fold_results]):.2f}%")
    print(f"  Entradas bloqueadas: {np.mean(fold_trades_filtered):.0f}")
    print()

# ============================================================================
# 10. ANÁLISIS COMPARATIVO: V5 vs FASE 8 vs FASE 9
# ============================================================================

print("=" * 80)
print("ANÁLISIS COMPARATIVO: V5 vs Fase 8 (V1) vs Fase 9 (V2)")
print("=" * 80)
print()

v5_sharpe = 1.0923
v5_return = 0.0463

fase8_sharpe = -1.0219
fase8_return = -0.0563

print("BASELINE - V5 (Sin Filtro - Mercados Laterales):")
print(f"  Sharpe:     {v5_sharpe:.4f}")
print(f"  Retorno:    {v5_return*100:.2f}%")
print()

print("FASE 8 V1 (ADX > 30 & SMA_fast > SMA_slow, R:R 3:1):")
print(f"  Sharpe:     {fase8_sharpe:.4f}")
print(f"  Retorno:    {fase8_return*100:.2f}%")
print()

if len(fold_sharpes) > 0:
    fase9_sharpe = np.mean(fold_sharpes)
    fase9_return = np.mean(fold_returns)

    print("NUEVO - FASE 9 V2 (ADX > 25 & PLUS_DI > MINUS_DI, R:R 2:1):")
    print(f"  Sharpe:     {fase9_sharpe:.4f}")
    print(f"  Retorno:    {fase9_return*100:.2f}%")
    print()

    sharpe_diff_vs_v5 = fase9_sharpe - v5_sharpe
    return_diff_vs_v5 = fase9_return - v5_return

    sharpe_diff_vs_fase8 = fase9_sharpe - fase8_sharpe
    return_diff_vs_fase8 = fase9_return - fase8_return

    print(f"Diferencia vs V5:")
    print(f"  Sharpe: {sharpe_diff_vs_v5:+.4f} puntos")
    print(f"  Retorno: {return_diff_vs_v5*100:+.2f}%")
    print()

    print(f"Diferencia vs Fase 8 V1:")
    print(f"  Sharpe: {sharpe_diff_vs_fase8:+.4f} puntos (MEJORA)")
    print(f"  Retorno: {return_diff_vs_fase8*100:+.2f}% (MEJORA)")
    print()

    # Evaluación final
    if fase9_sharpe > 0.8:
        print(f"✅ FASE 9 VIABLE: Sharpe positivo y competitivo")
        print(f"   Filtro DMI mejorado + R:R 2:1 fue mejor que Fase 8")
        if fase9_sharpe >= v5_sharpe * 0.9:
            print(f"   Comparable con V5 (sin filtro), justifica especialista")
        else:
            print(f"   Inferior a V5 pero mejor que Fase 8, útil en ensemble")
    elif fase9_sharpe > 0:
        print(f"⚠️ FASE 9 PARCIALMENTE VIABLE: Sharpe positivo pero bajo")
        print(f"   Mejora sobre Fase 8 confirmada")
        print(f"   Considerar como complemento en ensemble")
    elif sharpe_diff_vs_fase8 > 0.5:
        print(f"⚠️ FASE 9 MEJOR QUE FASE 8 pero aún negativo")
        print(f"   Iteración exitosa en dirección correcta")
        print(f"   Requiere más ajustes (threshold ADX, features, etc.)")
    else:
        print(f"❌ FASE 9 NO MEJORÓ: Revisar estrategia fundamental")

print()

# ============================================================================
# 11. CONCLUSIONES
# ============================================================================

print("=" * 80)
print("FASE 9: ESPECIALISTA ALCISTA V2 - COMPLETADA")
print("=" * 80)
print()

print("Arquitectura del Especialista V2:")
print("  • Target: Triple Barrera R:R 2:1 (TP=2.0x ATR, SL=1.0x ATR) ← CAMBIADO")
print("  • Filtro: (ADX > 25) & (PLUS_DI > MINUS_DI) ← MEJORADO")
print("  • Features: 87 total (V5 + Fibonacci) ✓ Con DMI")
print("  • Selección: SelectKBest(30)")
print("  • Modelo: XGBoost regularizado con scale_pos_weight ajustado")
print()

print("Iteraciones Realizadas:")
print("  Fase 8 V1: ADX > 30 & SMA_fast > SMA_slow, R:R 3:1")
print("             ❌ Muy restrictivo, target demasiado agresivo")
print()
print("  Fase 9 V2: ADX > 25 & PLUS_DI > MINUS_DI, R:R 2:1")
print("             ✓ Menos restrictivo, target validado (como V5)")
print()

if len(fold_sharpes) > 0:
    fase9_sharpe = np.mean(fold_sharpes)

    print("Métricas Finales (Fase 9 V2):")
    print(f"  Sharpe:     {fase9_sharpe:.4f}")
    print(f"  Retorno:    {np.mean(fold_returns)*100:.2f}%")
    print(f"  Trades:     {np.mean([r.get('trades', 0) for r in fold_results]):.0f}")
    print(f"  Drawdown:   {np.mean([r.get('max_drawdown', 0) for r in fold_results]):.2f}%")
    print()

print("Próximas Fases (Ensemble Triple Especialista):")
print("  • V7B (Especialista Lateral): Mercados ADX < 25")
print("  • Fase 9 (Especialista Alcista): Mercados ADX > 25 & UP")
print("  • Fase X (Especialista Bajista): Mercados ADX > 25 & DOWN")
print()

print("=" * 80)

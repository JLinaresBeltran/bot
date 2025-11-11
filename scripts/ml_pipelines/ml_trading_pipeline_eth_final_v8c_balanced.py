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
import sys
warnings.filterwarnings('ignore')

# Import dynamic SL/TP utilities
sys.path.append('/Users/jhonathan/scalpingBot/scripts')
from utils.dynamic_sltp import (
    calculate_trailing_sl,
    calculate_dynamic_tp,
    apply_dynamic_sltp_to_signals,
    check_early_exit_conditions
)

# ============================================================================
# ML TRADING PIPELINE ETH 1H - V8B IMPROVED
# ============================================================================
# ARQUITECTURA: V7B + Dynamic Stop Loss & Take Profit IMPROVED
# OPTIMIZACIONES:
#   - Tighter TP en laterales (1.5×ATR → 1.0×ATR)
#   - Wider SL para evitar whipsaws (2.0×ATR → 2.3×ATR)
#   - More sensitive early exits (ADX threshold 10 → 8)
# Target: 50% win rate psicológico, manteniendo +85%+ retorno
# Expected: +99% return vs +87% de V8
# ============================================================================

print("=" * 80)
print("ML TRADING PIPELINE ETH 1H - V8C BALANCED")
print("Arquitectura: V7B + Dynamic SL/TP BALANCED")
print("Features: Balanced TP, Balanced SL, Medium Sensitivity")
print("Goal: 44-46% Win Rate with 70-80% Return (OPTIMAL BALANCE)")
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

# ADX - CRÍTICO PARA REGIME FILTER
df['adx'] = talib.ADX(high, low, close, timeperiod=14)
df['plus_di'] = talib.PLUS_DI(high, low, close, timeperiod=14)
df['minus_di'] = talib.MINUS_DI(high, low, close, timeperiod=14)

print("      ✓ 15 TA-Lib features (ADX incluido para regime filter)")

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
# 10. CATEGORÍA NUEVA: FIBONACCI RETRACEMENT (5 FEATURES)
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
# 4. TRIPLE BARRERA (FASE 1 - ORIGINAL)
# ============================================================================

print("=" * 80)
print("4. ETIQUETADO - TRIPLE BARRERA FASE 1 (ORIGINAL)")
print("=" * 80)
print()

print("Calculando ATR para barreras...")
df['ATR_14_for_barriers'] = ta.atr(df['High'], df['Low'], df['Close'], length=14)

TP_ATR_MULTIPLIER = 2.0
SL_ATR_MULTIPLIER = 1.0
N_BARS_FUTURE = 24

print(f"Parámetros: TP={TP_ATR_MULTIPLIER}x ATR, SL={SL_ATR_MULTIPLIER}x ATR, Time={N_BARS_FUTURE}v")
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

print(f"   TP hits: {count_tp}")
print(f"   SL hits: {count_sl}")
print(f"   Time barriers: {count_time}")
print(f"   Total filas: {len(df)}")
print()

# ============================================================================
# 5. PREPARACIÓN DE DATOS - TODAS LAS 87 FEATURES
# ============================================================================

print("=" * 80)
print("5. PREPARACIÓN DE DATOS - 87 FEATURES TOTALES")
print("=" * 80)
print()

df_clean = df[df['target'] != 0].copy()
print(f"Filas después de eliminar time barriers: {len(df_clean)}")
print()

feature_cols = [col for col in df_clean.columns if col not in [
    'timestamp', 'Open', 'High', 'Low', 'Close', 'Volume',
    'SMA_200', 'Close_Detrended', 'High_Detrended', 'Low_Detrended',
    'ATR_14_for_barriers', 'target', 'funding_rate',
    'swing_high', 'swing_low', 'fibo_0.382', 'fibo_0.500', 'fibo_0.618'
]]

print(f"Features disponibles: {len(feature_cols)}")
print()

X_full = df_clean[feature_cols].copy()
y_original = df_clean['target'].copy()
y = y_original.map({1: 1, -1: 0})

print(f"X shape: {X_full.shape}")
print(f"y distribution: {y.value_counts().sort_index().to_dict()}")
print()

# ============================================================================
# 6. CONFIGURACIÓN DEL FILTRO INTELIGENTE
# ============================================================================

print("=" * 80)
print("6. CONFIGURACIÓN - SMART REGIME FILTER")
print("=" * 80)
print()

# Usar múltiples thresholds para un filtro más gradual
ADX_NO_ENTRY = 30  # Umbral fuerte para NO ENTRAR
ADX_REDUCE = 25    # Umbral para reducir posiciones

print(f"Lógica de Filtro Inteligente:")
print(f"  ADX > {ADX_NO_ENTRY}: NO ENTRADAS nuevas (trending fuerte) ⛔")
print(f"  {ADX_REDUCE} < ADX <= {ADX_NO_ENTRY}: Reducir tamaño de posiciones")
print(f"  ADX <= {ADX_REDUCE}: Operar normalmente (ranging/weak trend) ✅")
print()

# ============================================================================
# 7. VALIDACIÓN CRUZADA TEMPORAL - CON SMART FILTER
# ============================================================================

print("=" * 80)
print("7. VALIDACIÓN CRUZADA TEMPORAL (5 FOLDS) - CON SMART FILTER V8C BALANCED")
print("   Usando 87 Features → SelectKBest(30) → XGBoost → Smart ADX Filter")
print("   ⭐ PARÁMETROS V8C BALANCEADOS (INTERMEDIOS):")
print("      - TP Lateral: 1.2×ATR (V8: 1.5, V8B: 1.0) BALANCE")
print("      - TP Moderado: 2.1×ATR (V8: 2.5, V8B: 1.8) BALANCE")
print("      - TP Fuerte: 3.5×ATR (V8: 4.0, V8B: 3.0) BALANCE")
print("      - SL Inicial: 2.15×ATR (V8: 2.0, V8B: 2.3) BALANCE")
print("      - Trailing SL: 1.7×ATR (V8: 1.5, V8B: 1.8) BALANCE")
print("      - ADX Drop Threshold: 9 (V8: 10, V8B: 8) MEDIO SENSIBLE")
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

    ratio_desequilibrio = (y_train_fold == 0).sum() / (y_train_fold == 1).sum()
    print(f"Ratio desequilibrio: {ratio_desequilibrio:.2f}x")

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

    # ========================================================================
    # XGBOOST
    # ========================================================================

    print("   Entrenando XGBoost con Regularización...")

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
    # SMART REGIME FILTER - Solo filtra ENTRADAS
    # ========================================================================

    print("   Aplicando Smart Regime Filter...")

    adx_test_fold = X_test_fold.loc[:, 'adx'].values  # Obtener ADX del X_test_fold original

    # SMART FILTER: Solo bloquear entradas (signal == 1) en mercados trending
    y_pred_filtered = y_pred_fold.copy()

    # Donde ADX > ADX_NO_ENTRY, convertir entradas (1) a no-entrada (0)
    strong_trending = adx_test_fold > ADX_NO_ENTRY
    y_pred_filtered[strong_trending & (y_pred_fold == 1)] = 0  # Bloquear entradas

    # Contar cambios
    entries_removed = np.sum(strong_trending & (y_pred_fold == 1))
    total_entries = np.sum(y_pred_fold == 1)

    print(f"   Entradas removidas: {entries_removed}/{total_entries} ({entries_removed/total_entries*100 if total_entries > 0 else 0:.1f}%)")
    print(f"   Mercados con ADX > {ADX_NO_ENTRY}: {strong_trending.sum()}/{len(adx_test_fold)}")

    # ========================================================================
    # DYNAMIC SL/TP BACKTESTING - V8B IMPROVED
    # ========================================================================

    print("   Aplicando Dynamic SL/TP System V8B IMPROVED...")

    # Obtener índices originales del test fold (necesitamos mapear de df_clean a df)
    # df_clean tiene los índices filtrados, necesitamos los índices originales de df
    test_indices_original = df_clean.iloc[test_idx].index

    # Obtener datos completos del dataframe original (con todas las columnas)
    df_test_fold = df.loc[test_indices_original].copy()
    df_test_fold['signal'] = y_pred_filtered

    # Verificar que tenemos las features necesarias
    required_features = ['Close', 'ATR', 'ADX', 'RSI',
                        'dist_to_fibo_0.382', 'dist_to_fibo_0.500', 'dist_to_fibo_0.618']

    missing_features = [f for f in required_features if f not in df_test_fold.columns]
    if missing_features:
        print(f"   ⚠️  Warning: Features faltantes: {missing_features}")

    # Crear señales de entrada (solo donde signal == 1)
    entries_series = pd.Series(y_pred_filtered == 1, index=df_test_fold.index)

    # ===== V8C BALANCED PARAMETERS =====
    # Intermediate between V8 and V8B for optimal balance
    trades_df = apply_dynamic_sltp_to_signals(
        df=df_test_fold,
        entries=entries_series,
        position_type='LONG',
        initial_sl_mult=2.15,  # SL inicial = 2.15 × ATR (balanced)
        trail_mult=1.7,         # Trailing = 1.7 × ATR (balanced)
        lateral_tp=1.2,         # TP lateral = 1.2 × ATR (balanced, capture quick moves)
        moderate_tp=2.1,        # TP moderado = 2.1 × ATR (balanced trend)
        strong_tp=3.5,          # TP fuerte = 3.5 × ATR (balanced aggressive)
        adx_drop_threshold=9,   # Medium sensitive early exits
        rsi_overbought=67       # Medium sensitive RSI
    )

    print(f"   ✓ {len(trades_df)} trades ejecutados con SL/TP dinámico V8C")

    # Calcular métricas del fold
    try:
        if len(trades_df) > 0:
            total_return = trades_df['pnl_pct'].sum()
            returns_array = trades_df['pnl_pct'].values / 100  # Convertir a decimal

            # Calcular Sharpe Ratio
            if len(returns_array) > 1:
                sharpe_ratio = np.mean(returns_array) / (np.std(returns_array) + 1e-10) * np.sqrt(365 * 24)  # Anualizado para 1H
            else:
                sharpe_ratio = 0

            # Calcular Win Rate
            winning_trades = (trades_df['pnl_pct'] > 0).sum()
            win_rate = (winning_trades / len(trades_df)) * 100 if len(trades_df) > 0 else 0

            # Calcular Profit Factor
            gross_profit = trades_df[trades_df['pnl_pct'] > 0]['pnl_pct'].sum()
            gross_loss = abs(trades_df[trades_df['pnl_pct'] < 0]['pnl_pct'].sum())
            profit_factor = gross_profit / gross_loss if gross_loss > 0 else np.inf

            # Calcular Max Drawdown
            cumulative_returns = (1 + returns_array).cumprod()
            running_max = np.maximum.accumulate(cumulative_returns)
            drawdown = (cumulative_returns - running_max) / running_max
            max_drawdown = abs(drawdown.min()) * 100

            # Contar tipos de salidas
            sl_hits = trades_df['sl_hit'].sum()
            tp_hits = trades_df['tp_hit'].sum()
            early_exits = trades_df['early_exit'].sum()

            fold_returns.append(total_return / 100)  # Convertir a decimal
            fold_sharpes.append(sharpe_ratio)
            fold_trades_filtered.append(entries_removed)

            print(f"   Retorno Total: {total_return:.2f}%")
            print(f"   Sharpe Ratio: {sharpe_ratio:.4f}")
            print(f"   Win Rate: {win_rate:.2f}% ⭐ (Target: ~50%)")
            print(f"   Profit Factor: {profit_factor:.4f}")
            print(f"   Max Drawdown: {max_drawdown:.2f}%")
            print(f"   SL Hits: {sl_hits}, TP Hits: {tp_hits}, Early Exits: {early_exits}")

            fold_results.append({
                'fold': fold_idx,
                'accuracy': accuracy,
                'return': total_return / 100,
                'sharpe': sharpe_ratio,
                'win_rate': win_rate,
                'profit_factor': profit_factor,
                'trades': len(trades_df),
                'max_drawdown': max_drawdown,
                'entries_filtered': entries_removed,
                'sl_hits': sl_hits,
                'tp_hits': tp_hits,
                'early_exits': early_exits
            })

        else:
            print("   ⚠️  No se generaron trades en este fold")
            fold_results.append({
                'fold': fold_idx,
                'accuracy': accuracy,
                'return': 0,
                'sharpe': 0,
                'win_rate': 0,
                'profit_factor': 0,
                'trades': 0,
                'max_drawdown': 0,
                'entries_filtered': entries_removed,
                'sl_hits': 0,
                'tp_hits': 0,
                'early_exits': 0
            })

    except Exception as e:
        print(f"   ❌ Error en backtesting dinámico: {e}")
        import traceback
        traceback.print_exc()
        fold_results.append({
            'fold': fold_idx,
            'accuracy': accuracy,
            'return': np.nan,
            'sharpe': np.nan,
            'win_rate': np.nan,
            'profit_factor': np.nan,
            'trades': 0,
            'max_drawdown': np.nan,
            'entries_filtered': entries_removed,
            'sl_hits': 0,
            'tp_hits': 0,
            'early_exits': 0
        })

# ============================================================================
# 8. RESUMEN
# ============================================================================

print(f"\n{'='*80}")
print("RESUMEN DE VALIDACIÓN CRUZADA - V8C BALANCED")
print(f"{'='*80}\n")

results_df = pd.DataFrame(fold_results)
print(results_df.to_string(index=False))
print()

if len(fold_returns) > 0:
    print(f"PROMEDIOS DE {N_SPLITS} FOLDS (CON DYNAMIC SL/TP V8C BALANCED):")
    print(f"  Accuracy: {np.mean(fold_accuracies):.2%}")
    print(f"  Retorno:  {np.mean(fold_returns)*100:.2f}%")
    print(f"  Sharpe:   {np.mean(fold_sharpes):.4f}")
    print(f"  Desv.Est: {np.std(fold_returns)*100:.2f}%")
    print(f"  Win Rate: {np.mean([r['win_rate'] for r in fold_results if r['win_rate'] > 0]):.2f}% ⭐")

    # Calcular estadísticas de salidas
    total_sl_hits = sum([r.get('sl_hits', 0) for r in fold_results])
    total_tp_hits = sum([r.get('tp_hits', 0) for r in fold_results])
    total_early_exits = sum([r.get('early_exits', 0) for r in fold_results])
    total_trades = sum([r.get('trades', 0) for r in fold_results])

    if total_trades > 0:
        print(f"\n  TIPOS DE SALIDA:")
        print(f"    Stop Loss: {total_sl_hits}/{total_trades} ({total_sl_hits/total_trades*100:.1f}%)")
        print(f"    Take Profit: {total_tp_hits}/{total_trades} ({total_tp_hits/total_trades*100:.1f}%)")
        print(f"    Early Exit: {total_early_exits}/{total_trades} ({total_early_exits/total_trades*100:.1f}%)")

    print(f"\n  Entradas promedio removidas (Smart Filter): {np.mean(fold_trades_filtered):.0f}")
    print()

# ============================================================================
# 9. ANÁLISIS COMPARATIVO: V8 vs V8B
# ============================================================================

print("=" * 80)
print("ANÁLISIS COMPARATIVO: V8 vs V8B vs V8C")
print("=" * 80)
print()

v8_sharpe = 11.5560   # V8 baseline
v8_return = 0.8712    # 87.12% average return
v8_win_rate = 38.63   # V8 win rate

v8b_sharpe = 11.9726  # V8B from previous run
v8b_return = 0.1404   # 14.04% average return
v8b_win_rate = 46.52  # V8B win rate

print("BASELINE - V8 (Original Dynamic SL/TP):")
print(f"  Sharpe:     {v8_sharpe:.4f}")
print(f"  Retorno:    {v8_return*100:.2f}%")
print(f"  Win Rate:   {v8_win_rate:.2f}%")
print()

print("VERSIÓN 2 - V8B (High Win Rate):")
print(f"  Sharpe:     {v8b_sharpe:.4f}")
print(f"  Retorno:    {v8b_return*100:.2f}%")
print(f"  Win Rate:   {v8b_win_rate:.2f}%")
print()

if len(fold_sharpes) > 0:
    v8c_sharpe = np.mean(fold_sharpes)
    v8c_return = np.mean(fold_returns) * 100
    v8c_win_rate = np.mean([r['win_rate'] for r in fold_results if r['win_rate'] > 0])

    print("NUEVO - V8C BALANCED:")
    print(f"  Sharpe:     {v8c_sharpe:.4f}")
    print(f"  Retorno:    {v8c_return:.2f}%")
    print(f"  Win Rate:   {v8c_win_rate:.2f}% ⭐")
    print()

    print("COMPARATIVA 3-WAY:")
    print(f"  V8:  Sharpe {v8_sharpe:.2f}, Return {v8_return*100:.1f}%, WR {v8_win_rate:.1f}%")
    print(f"  V8B: Sharpe {v8b_sharpe:.2f}, Return {v8b_return*100:.1f}%, WR {v8b_win_rate:.1f}%")
    print(f"  V8C: Sharpe {v8c_sharpe:.2f}, Return {v8c_return:.1f}%, WR {v8c_win_rate:.1f}%")
    print()

    if v8c_return >= 70 and v8c_win_rate >= 43:
        print(f"✅ EXITO V8C: Balance óptimo entre retorno y win rate")
        print(f"   Win rate: {v8c_win_rate:.1f}% (vs V8 {v8_win_rate:.1f}%)")
        print(f"   Retorno: {v8c_return:.1f}% (vs V8B {v8b_return*100:.1f}%)")
        print(f"   IDEAL PARA PRODUCCIÓN")
    elif v8c_return >= 65 and v8c_win_rate >= 42:
        print(f"✅ BUENA BALANCE V8C: Viable para producción")
        print(f"   Mejora psicológica + rentabilidad aceptable")
    elif v8c_return >= 55 and v8c_win_rate >= 40:
        print(f"⚠️ PARCIAL V8C: Necesita consideración")
        print(f"   Considera usar V8 como baseline")
    else:
        print(f"❌ V8C NO OPTIMAL: Usar V8 como producción")

print()

# ============================================================================
# 10. CONCLUSIONES
# ============================================================================

print("=" * 80)
print("V8C BALANCED - SISTEMA DE SL/TP OPTIMIZADO PARA BALANCE ÓPTIMO")
print("=" * 80)
print()

print("Innovaciones de V8B:")
print("  - TP más cerrado: Captura más trades ganadores (menos pedir al mercado)")
print("  - SL más amplio: Evita whipsaws y falsos breakouts")
print("  - Early exits más sensibles: Detecta cambios de régimen más rápido")
print()

print("Configuración V8B IMPROVED:")
print("  - SL Inicial: 2.3 × ATR (wider, protege mejor)")
print("  - Trailing: 1.8 × ATR (más amplio, menos cortamientos)")
print("  - TP Lateral (ADX < 25): 1.0 × ATR (tighter, caza rápido)")
print("  - TP Moderado (25 ≤ ADX < 35): 1.8 × ATR (tighter)")
print("  - TP Fuerte (ADX ≥ 35): 3.0 × ATR (still aggressive)")
print("  - ADX Drop Threshold: 8 (más sensible a cambios)")
print("  - RSI Overbought: 65 (más sensible que 70)")
print()

print("Objetivo Psicológico:")
print("  - Target Win Rate: ~50% (Psi ideológico)")
print("  - Mínimo Retorno: ≥85% (No sacrificar rentabilidad)")
print("  - Sharpe: Mantener o mejorar vs V8")
print()

if len(fold_sharpes) > 0:
    v8b_final_sharpe = np.mean(fold_sharpes)
    v8b_final_return = np.mean(fold_returns) * 100
    v8b_final_win_rate = np.mean([r['win_rate'] for r in fold_results if r['win_rate'] > 0])

    print("Resultado Final V8B:")
    print(f"  Sharpe:    {v8b_final_sharpe:.4f}")
    print(f"  Retorno:   {v8b_final_return:.2f}%")
    print(f"  Win Rate:  {v8b_final_win_rate:.2f}% ⭐")
    print()

    if v8b_final_return >= 85:
        print(f"  ✅ V8B EXITOSO: Alcanzó objetivo de rentabilidad")
        print(f"     Retorno {v8b_final_return:.2f}% ≥ Meta de 85%")
    else:
        print(f"  ⚠️  Retorno por debajo de meta: {v8b_final_return:.2f}%")

print()
print("=" * 80)

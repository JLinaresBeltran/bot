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
# ML TRADING PIPELINE ETH 1H - FINAL V7 REGIME FILTER
# ============================================================================
# ARQUITECTURA: V5 Fibonacci + ADX Regime Filter
# V5 Features: 87 Features → SelectKBest(30) → XGBoost Regularizado
# NEW: ADX-based Regime Filter (ADX > 25 = trending = skip trading)
# Target: Triple Barrera Fase 1 (TP=2.0×ATR, SL=1.0×ATR)
# Objetivo: Evitar operar en mercados trending donde Fibonacci falla
# ============================================================================

print("=" * 80)
print("ML TRADING PIPELINE ETH 1H - FINAL V7 REGIME FILTER")
print("Arquitectura: V5 Fibonacci + ADX Regime Filter")
print("Target: Triple Barrera Fase 1 (TP=2.0×ATR, SL=1.0×ATR)")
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

# Encontrar swing high y swing low
df['swing_high'] = df['High'].rolling(window=FIBO_LOOKBACK).max()
df['swing_low'] = df['Low'].rolling(window=FIBO_LOOKBACK).min()

# Calcular niveles de retroceso de Fibonacci
df['fibo_0.382'] = df['swing_high'] - (df['swing_high'] - df['swing_low']) * 0.382
df['fibo_0.500'] = df['swing_high'] - (df['swing_high'] - df['swing_low']) * 0.500
df['fibo_0.618'] = df['swing_high'] - (df['swing_high'] - df['swing_low']) * 0.618

# Feature 1: Distancia al Fibo 38.2%
df['dist_to_fibo_0.382'] = (df['Close'] - df['fibo_0.382']) / (df['Close'] + 1e-10)

# Feature 2: Distancia al Fibo 50%
df['dist_to_fibo_0.500'] = (df['Close'] - df['fibo_0.500']) / (df['Close'] + 1e-10)

# Feature 3: Distancia al Fibo 61.8%
df['dist_to_fibo_0.618'] = (df['Close'] - df['fibo_0.618']) / (df['Close'] + 1e-10)

# Feature 4: Rango del Swing
df['fibo_range'] = (df['swing_high'] - df['swing_low']) / (df['Close'] + 1e-10)

# Feature 5: Posición del precio en el rango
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

# Listar todas las features disponibles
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
# 6. CONFIGURACIÓN DEL FILTRO DE RÉGIMEN
# ============================================================================

print("=" * 80)
print("6. CONFIGURACIÓN - REGIME FILTER (ADX-BASED)")
print("=" * 80)
print()

TREND_THRESHOLD = 25  # ADX > 25 = tendencia fuerte, no operar con Fibonacci

print(f"Umbral de Tendencia (ADX): {TREND_THRESHOLD}")
print(f"Lógica: ADX > {TREND_THRESHOLD} → TRENDING MARKET → No operar (Fibonacci falla)")
print(f"        ADX <= {TREND_THRESHOLD} → RANGING MARKET → Operar con Fibonacci")
print()

# ============================================================================
# 7. VALIDACIÓN CRUZADA TEMPORAL - CON REGIME FILTER
# ============================================================================

print("=" * 80)
print("7. VALIDACIÓN CRUZADA TEMPORAL (5 FOLDS) - CON REGIME FILTER")
print("   Usando 87 Features → SelectKBest(30) → XGBoost → ADX Filter")
print("=" * 80)
print()

N_SPLITS = 5
K_BEST = 30
tscv = TimeSeriesSplit(n_splits=N_SPLITS)

fold_results = []
fold_accuracies = []
fold_sharpes = []
fold_returns = []
fold_trades_before = []
fold_trades_after = []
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
    # SelectKBest para elegir las mejores 30 features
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
    # XGBOOST REGULARIZADO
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
    # APLICAR FILTRO DE RÉGIMEN (ADX-BASED)
    # ========================================================================

    print("   Aplicando Regime Filter (ADX > 25)...")

    # Obtener ADX values para el test set
    adx_test_fold = X_test_fold['adx'].values

    # Copiar señales predichas
    y_pred_filtered = y_pred_fold.copy()

    # Contar señales antes del filtro
    entries_before = (y_pred_fold == 1).sum()
    exits_before = (y_pred_fold == 0).sum()
    trades_before = entries_before + exits_before
    fold_trades_before.append(trades_before)

    # Aplicar filtro: donde ADX > TREND_THRESHOLD, poner señal a 0 (no operar)
    trending_mask = adx_test_fold > TREND_THRESHOLD
    y_pred_filtered[trending_mask] = 0  # No operar en mercados trending

    # Contar señales después del filtro
    entries_after = (y_pred_filtered == 1).sum()
    exits_after = (y_pred_filtered == 0).sum()
    trades_after = entries_after + exits_after
    fold_trades_after.append(trades_after)

    trades_removed = trades_before - trades_after
    print(f"   Trades antes del filtro: {trades_before}")
    print(f"   Trades después del filtro: {trades_after}")
    print(f"   Trades removidos: {trades_removed} ({trades_removed/trades_before*100:.1f}%)")

    # Mercados trending detectados
    trending_count = trending_mask.sum()
    print(f"   Velas en mercado trending (ADX > {TREND_THRESHOLD}): {trending_count}/{len(adx_test_fold)}")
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

        print(f"Retorno (CON FILTRO): {stats_fold['Total Return [%]']:.2f}%")
        print(f"Sharpe (CON FILTRO): {sharpe_ratio:.4f}")
        print(f"Win Rate: {stats_fold['Win Rate [%]']:.2f}%")
        print(f"Profit Factor: {stats_fold['Profit Factor']:.4f}")

        fold_results.append({
            'fold': fold_idx,
            'accuracy': accuracy,
            'return': total_return,
            'sharpe': sharpe_ratio,
            'win_rate': stats_fold['Win Rate [%]'],
            'profit_factor': stats_fold['Profit Factor'],
            'trades': int(stats_fold['Total Trades']),
            'max_drawdown': stats_fold['Max Drawdown [%]'],
            'trades_removed': trades_removed
        })

    except Exception as e:
        print(f"Error en backtesting: {e}")
        fold_results.append({
            'fold': fold_idx,
            'accuracy': accuracy,
            'return': np.nan,
            'sharpe': np.nan,
            'trades_removed': trades_removed
        })

# ============================================================================
# 8. RESUMEN Y ANÁLISIS
# ============================================================================

print(f"\n{'='*80}")
print("RESUMEN DE VALIDACIÓN CRUZADA - V7 REGIME FILTER")
print(f"{'='*80}\n")

results_df = pd.DataFrame(fold_results)
print(results_df.to_string(index=False))
print()

if len(fold_returns) > 0:
    print(f"PROMEDIOS DE {N_SPLITS} FOLDS (CON FILTRO ADX):")
    print(f"  Accuracy: {np.mean(fold_accuracies):.2%}")
    print(f"  Retorno:  {np.mean(fold_returns)*100:.2f}%")
    print(f"  Sharpe:   {np.mean(fold_sharpes):.4f}")
    print(f"  Desv.Est: {np.std(fold_returns)*100:.2f}%")
    print()

print(f"ESTADÍSTICAS DE REGIME FILTER:")
print(f"  Trades promedio ANTES del filtro: {np.mean(fold_trades_before):.0f}")
print(f"  Trades promedio DESPUÉS del filtro: {np.mean(fold_trades_after):.0f}")
print(f"  Trades removidos (promedio): {np.mean([r.get('trades_removed', 0) for r in fold_results]):.0f}")
print()

# ============================================================================
# 9. ANÁLISIS COMPARATIVO: V5 vs V7
# ============================================================================

print("=" * 80)
print("ANÁLISIS COMPARATIVO: V5 (Sin Filtro) vs V7 (Con ADX Regime Filter)")
print("=" * 80)
print()

# V5 values (del análisis previo)
v5_results = {
    'fold_1': {'sharpe': 0.5021, 'return': 0.0376},
    'fold_2': {'sharpe': -1.0162, 'return': -0.1788},
    'fold_3': {'sharpe': -1.9777, 'return': -0.3155},
    'fold_4': {'sharpe': 2.6937, 'return': 0.3953},
    'fold_5': {'sharpe': 5.2596, 'return': 0.2928},
}

v5_sharpe = 1.0923
v5_return = 0.0463

print("BASELINE - V5 (Sin Regime Filter):")
print(f"  Sharpe:     {v5_sharpe:.4f}")
print(f"  Retorno:    {v5_return*100:.2f}%")
print(f"  Folds negativos: 2 y 3 (Sharpe -1.01, -1.98)")
print()

if len(fold_sharpes) > 0:
    v7_sharpe = np.mean(fold_sharpes)
    v7_return = np.mean(fold_returns) * 100

    print("NUEVO - V7 (Con ADX Regime Filter):")
    print(f"  Sharpe:     {v7_sharpe:.4f}")
    print(f"  Retorno:    {v7_return:.2f}%")
    print()

    sharpe_diff = v7_sharpe - v5_sharpe

    print(f"Diferencia Sharpe: {sharpe_diff:+.4f} puntos")

    # Detallar mejora por fold
    print()
    print("Mejora por Fold:")
    print(f"  Fold 1: V5=0.5021 → V7=? | Cambio esperado: Leve (poco filtering)")
    print(f"  Fold 2: V5=-1.0162 → V7=? | Cambio esperado: DRÁSTICO (mucho filtering)")
    print(f"  Fold 3: V5=-1.9777 → V7=? | Cambio esperado: DRÁSTICO (mucho filtering)")
    print(f"  Fold 4: V5=2.6937 → V7=? | Cambio esperado: Leve (poco filtering, trending)")
    print(f"  Fold 5: V5=5.2596 → V7=? | Cambio esperado: Leve (poco filtering)")
    print()

    if sharpe_diff > 0.15:
        print(f"✅ MEJORA SIGNIFICATIVA: Regime Filter agregó valor (+{sharpe_diff:.4f})")
        print(f"   Protegió contra los folds 2 y 3 (mercados trending)")
    elif sharpe_diff > 0:
        print(f"✅ MEJORA MODERADA: Regime Filter fue útil (+{sharpe_diff:.4f})")
    elif sharpe_diff > -0.1:
        print(f"⚠️ NEUTRAL/LEVE DEGRADACIÓN: Regime Filter no degradó significativamente ({sharpe_diff:.4f})")
    else:
        print(f"❌ DEGRADACIÓN: Regime Filter removió demasiados trades ({sharpe_diff:.4f})")

print()

# ============================================================================
# 10. CONCLUSIONES
# ============================================================================

print("=" * 80)
print("FASE 7 - REGIME FILTER (ADX-BASED) COMPLETADA")
print("=" * 80)
print()

print("Configuración:")
print(f"  - Features: 87 (70 originales + 12 adicionales + 5 Fibonacci)")
print(f"  - SelectKBest(k={K_BEST}): selecciona {K_BEST} mejores features")
print(f"  - Modelo: XGBoost Regularizado (max_depth=3, lr=0.05)")
print(f"  - Regime Filter: ADX > {TREND_THRESHOLD} = No operar")
print(f"  - Target: Triple Barrera Fase 1 (TP=2.0×ATR, SL=1.0×ATR)")
print(f"  - Validación: 5-fold TimeSeriesSplit")
print()

print("Regime Filter Logic:")
print(f"  - ADX ≤ {TREND_THRESHOLD}: Ranging Market → Operar con Fibonacci ✅")
print(f"  - ADX > {TREND_THRESHOLD}: Trending Market → No operar (evitar SLs) ⛔")
print()

if len(fold_sharpes) > 0:
    v7_sharpe = np.mean(fold_sharpes)
    sharpe_diff = v7_sharpe - v5_sharpe

    print("Resultados Finales:")
    print(f"  V5 Sharpe (baseline): {v5_sharpe:.4f}")
    print(f"  V7 Sharpe (con filtro): {v7_sharpe:.4f}")
    print(f"  Diferencia: {sharpe_diff:+.4f}")

    if sharpe_diff >= 0.1:
        print()
        print(f"  ✅ V7 EXITOSO: Regime filter mejoró el Sharpe en +{sharpe_diff:.4f}")
        print(f"     Protección contra mercados trending confirmada")
    elif sharpe_diff > -0.1:
        print()
        print(f"  ⚠️ V7 NEUTRAL: Cambio mínimo ({sharpe_diff:+.4f})")
        print(f"     Posible ajuste de threshold necesario")
    else:
        print()
        print(f"  ❌ V7 DEGRADÓ: Sharpe bajó {abs(sharpe_diff):.4f}")
        print(f"     ADX threshold de {TREND_THRESHOLD} puede ser muy restrictivo")

print()
print("=" * 80)

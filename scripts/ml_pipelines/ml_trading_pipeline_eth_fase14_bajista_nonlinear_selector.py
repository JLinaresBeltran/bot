import pandas as pd
import numpy as np
import pandas_ta as ta
import xgboost as xgb
import vectorbt as vbt
from sklearn.model_selection import TimeSeriesSplit
from sklearn.feature_selection import SelectKBest, f_classif, mutual_info_classif
from sklearn.metrics import classification_report
from scipy.signal import argrelextrema
from scipy.stats import linregress
import talib
import warnings
warnings.filterwarnings('ignore')

# ============================================================================
# FASE 14: ESPECIALISTA BAJISTA - NON-LINEAR FEATURE SELECTION (MUTUAL INFO)
# ============================================================================
# ARQUITECTURA: V2 Base + Features V13-Bearish (mismo que Fase 13)
# MEJORA: Cambiar SelectKBest de f_classif (lineal) a mutual_info_classif (no-lineal)
# Filter: (ADX > 25) & (MINUS_DI > PLUS_DI) & (ADX > ADX.shift(1))
# Target: Triple Barrera SHORT (TP: Close - 2.0×ATR, SL: Close + 1.0×ATR) - R:R 2:1
# ============================================================================

print("=" * 80)
print("FASE 14: ESPECIALISTA BAJISTA - NON-LINEAR FEATURE SELECTION")
print("Arquitectura: V2 Base + Features V13-Bearish")
print("Selector: mutual_info_classif (no-lineal) vs f_classif (lineal)")
print("Pre-Filtro: DOWN TREND + ADX Acceleration (evita whipsaws)")
print("Target: Triple Barrera SHORT (TP: Close - 2.0×ATR, SL: Close + 1.0×ATR)")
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
# 3. FEATURE ENGINEERING - V2 BASE (82) + V13-BEARISH FEATURES
# ============================================================================

print("=" * 80)
print("3. FEATURE ENGINEERING - V2 BASE + V13-BEARISH CURATED")
print("=" * 80)
print()

# === CATEGORÍA 1: TA-LIB CORE (15 FEATURES) ===
print("   [1/9] TA-Lib Core (15 features)...")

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

# ADX y DMI
df['adx'] = talib.ADX(high, low, close, timeperiod=14)
df['plus_di'] = talib.PLUS_DI(high, low, close, timeperiod=14)
df['minus_di'] = talib.MINUS_DI(high, low, close, timeperiod=14)

print("      ✓ 15 TA-Lib features (incluyendo ADX, PLUS_DI, MINUS_DI)")

# === CATEGORÍA 2: PATRONES TÉCNICOS (10 FEATURES) - ELIMINANDO ALCISTAS ===
print("   [2/9] Patrones Técnicos (10 features, bearish-oriented)...")

def detect_double_bottom_only(df, window=30, tolerance=0.015):
    """Solo detecta double bottom (no double top para shorting)"""
    df['double_bottom'] = 0
    troughs_idx = argrelextrema(df['Low'].values, np.less, order=window//3)[0]

    for i in range(len(troughs_idx) - 1):
        idx1, idx2 = troughs_idx[i], troughs_idx[i+1]
        if idx2 >= len(df) or idx2 - idx1 > window:
            continue
        if abs(df['Low'].iloc[idx1] - df['Low'].iloc[idx2]) / df['Low'].iloc[idx1] < tolerance:
            df.loc[df.index[idx2:min(idx2+window//2, len(df))], 'double_bottom'] = 1

detect_double_bottom_only(df)

def detect_support_resistance(df, window=20):
    df['support'] = 0
    df['resistance'] = 0
    for i in range(window, len(df) - window):
        window_low = df['Low'].iloc[i-window:i+window].min()
        window_high = df['High'].iloc[i-window:i+window].max()
        if df['Low'].iloc[i] == window_low:
            df.loc[df.index[i], 'support'] = 1
        if df['High'].iloc[i] == window_high:
            df.loc[df.index[i], 'resistance'] = 1

detect_support_resistance(df)

# Patrones técnicos para bajista
df['ma_crossover_bearish'] = np.where(df['ema_9'] < df['ema_21'], 1, 0)  # Bullish crossover inverted
df['price_below_ma'] = np.where(df['Close'] < df['ema_50'], 1, 0)  # Price below 50EMA
df['volume_surge'] = np.where(df['Volume'] > df['Volume'].rolling(20).mean() * 1.5, 1, 0)
df['volatility_regime'] = np.where(df['atr_pct'] > df['atr_pct'].rolling(20).mean(), 1, 0)
df['momentum_strength'] = np.where(df['macd'] < df['macd_signal'], 1, 0)  # Bearish momentum

print("      ✓ 10 patrones técnicos (orientados a bajista)")

# === CATEGORÍA 3: VELAS JAPONESAS (7 FEATURES) - CON ENGULFING BAJISTA ===
print("   [3/9] Velas Japonesas (7 features, bearish-oriented)...")

def detect_bearish_candlestick_patterns(df):
    df['inverted_hammer'] = 0  # Lower wick = potential reversal down
    df['bearish_engulfing'] = 0

    for i in range(1, len(df)):
        body = abs(df['Close'].iloc[i] - df['Open'].iloc[i])
        wick_up = df['High'].iloc[i] - max(df['Close'].iloc[i], df['Open'].iloc[i])
        wick_down = min(df['Close'].iloc[i], df['Open'].iloc[i]) - df['Low'].iloc[i]
        range_candle = df['High'].iloc[i] - df['Low'].iloc[i]

        # Inverted hammer: wick down > body
        if wick_down > body * 2 and wick_up < body * 0.5:
            df.loc[df.index[i], 'inverted_hammer'] = 1

        # Bearish engulfing
        if i > 0:
            prev_body = abs(df['Close'].iloc[i-1] - df['Open'].iloc[i-1])
            # Current candle opens ABOVE previous close, closes BELOW previous open
            if (df['Open'].iloc[i] > df['Close'].iloc[i-1] and
                df['Close'].iloc[i] < df['Open'].iloc[i-1] and
                body > prev_body and df['Close'].iloc[i] < df['Open'].iloc[i]):
                df.loc[df.index[i], 'bearish_engulfing'] = 1

    return df

detect_bearish_candlestick_patterns(df)

df['upper_wick_ratio'] = (df['High'] - np.maximum(df['Close'], df['Open'])) / (df['High'] - df['Low'] + 1e-10)
df['lower_wick_ratio'] = (np.minimum(df['Close'], df['Open']) - df['Low']) / (df['High'] - df['Low'] + 1e-10)
df['candle_body'] = abs(df['Close'] - df['Open']) / (df['High'] - df['Low'] + 1e-10)

print("      ✓ 7 velas japonesas (orientadas a bajista)")

# === CATEGORÍA 4: FEATURES TEMPORALES (5 FEATURES) ===
print("   [4/9] Features Temporales (5 features)...")

df['hour'] = df.index.hour
df['day_of_week'] = df.index.dayofweek
df['is_weekend'] = df['day_of_week'].isin([5, 6]).astype(int)
df['volatility_24h'] = df['atr_pct'].rolling(24).std()
df['price_range_norm'] = (df['High'] - df['Low']) / df['Close']

print("      ✓ 5 features temporales")

# === CATEGORÍA 5: FEATURES COMPUESTAS (8 FEATURES) ===
print("   [5/9] Features Compuestas (8 features)...")

df['momentum_score'] = df['macd'] / (abs(df['macd_signal']) + 1e-10)
df['trend_strength'] = (df['plus_di'] - df['minus_di']) / (df['adx'] + 1e-10)
df['volatility_adjusted_rsi'] = df['rsi'] / (df['atr_pct'] + 1e-10)
df['momentum_confirmation'] = np.where((df['macd'] < 0) & (df['macd'] < df['macd_signal']), 1, 0)
df['bb_squeeze'] = np.where(df['bb_width'] < 10, 1, 0)
df['rsi_extremes'] = np.where((df['rsi'] < 30) | (df['rsi'] > 70), 1, 0)
df['adx_strong'] = np.where(df['adx'] > 30, 1, 0)
df['trend_direction'] = np.where(df['plus_di'] > df['minus_di'], 1, -1)

print("      ✓ 8 features compuestas")

# === CATEGORÍA 6: FEATURES DE INTERACCIÓN (4 FEATURES) ===
print("   [6/9] Features de Interacción (4 features)...")

df['candle_body_range'] = (abs(df['Close'] - df['Open']) / (df['High'] - df['Low'] + 1e-10))
df['candle_position'] = (df['Close'] - df['Low']) / (df['High'] - df['Low'] + 1e-10)
df['ma_distance'] = (df['Close'] - df['ema_21']) / df['atr']
df['price_volatility_interaction'] = (df['Close'] - df['SMA_200']) / (df['atr_pct'] + 1e-10)

print("      ✓ 4 features de interacción")

# === CATEGORÍA 7: INTERACCIONES NO LINEALES (5 FEATURES) ===
print("   [7/9] Interacciones No Lineales (5 features)...")

df['momentum_vol_adjusted'] = df['macd'] / (df['atr_pct'] + 1e-10)
df['trend_power'] = df['adx'] * np.abs(df['plus_di'] - df['minus_di']) / 100
df['rsi_momentum'] = df['rsi'] * df['momentum_strength']
df['volatility_signal'] = np.where(df['atr_pct'] > df['atr_pct'].rolling(50).mean(), 1, -1)
df['volume_weighted_momentum'] = df['macd_hist'] * (df['Volume'] / df['Volume'].rolling(20).mean())

print("      ✓ 5 interacciones no lineales")

# === CATEGORÍA 8: MICROESTRUCTURA DE VELAS (5 FEATURES) ===
print("   [8/9] Microestructura de Velas (5 features)...")

df['wick_ratio'] = (df['High'] - df['Low']) / (abs(df['Close'] - df['Open']) + 1e-10)
df['candle_symmetry'] = 1 - np.abs((df['High'] - df['Close']) - (df['Open'] - df['Low'])) / (df['High'] - df['Low'] + 1e-10)
df['close_position'] = (df['Close'] - df['Low']) / (df['High'] - df['Low'] + 1e-10)
df['open_position'] = (df['Open'] - df['Low']) / (df['High'] - df['Low'] + 1e-10)
df['sequence_reversal'] = np.where((df['Open'] > df['Close'].shift(1)) & (df['Close'] < df['Open']), 1, 0)

print("      ✓ 5 features de microestructura")

# === CATEGORÍA 9: VOLUMEN AVANZADO + FEATURES ORIGINALES + V13-BEARISH (16+4 = 20) ===
print("   [9/9] Volumen Avanzado + Features Originales + V13-BEARISH Curadas (20 features)...")

df['buying_pressure'] = np.where(
    df['Close'] > df['Open'],
    df['Volume'] * (df['Close'] - df['Open']) / (df['High'] - df['Low'] + 1e-10),
    0
)

df['selling_pressure'] = np.where(
    df['Close'] < df['Open'],
    df['Volume'] * (df['Open'] - df['Close']) / (df['High'] - df['Low'] + 1e-10),
    0
)

df['pressure_balance'] = (
    df['buying_pressure'].rolling(10).sum() /
    (df['selling_pressure'].rolling(10).sum() + 1e-10)
)

df['effective_volume'] = df['Volume'] * (df['High'] - df['Low']) / (df['Close'] + 1e-10)

# Features Originales (4)
df['MACD_12_26_9'] = df['macd']
df['MACDh_12_26_9'] = df['macd_hist']

stoch_result = ta.stoch(df['High_Detrended'], df['Low_Detrended'], df['Close_Detrended'], k=14, d=3, smooth_k=3)
df['STOCHk_14_3_3'] = stoch_result['STOCHk_14_3_3']
df['STOCHd_14_3_3'] = stoch_result['STOCHd_14_3_3']

mfi_result = ta.mfi(df['High_Detrended'], df['Low_Detrended'], df['Close_Detrended'], df['Volume'], length=14)
df['MFI_14'] = mfi_result

df['FUNDING_RATE_MA_4H'] = 0
df['FUNDING_RATE_MA_24H'] = 0
df['FUNDING_RATE_DELTA'] = 0
df['FUNDING_RATE_VOL'] = 0

# ============================================================================
# V13-BEARISH CURATED FEATURES (4 nuevas características específicas para bajista)
# ============================================================================
print("      ✓ 16 features de volumen avanzado")
print("      [V13-BEARISH] Agregando features curadas para bajista...")

# Feature 1: Distancia desde EMA 100
df['dist_from_EMA_100'] = df['Close'] - ta.ema(df['Close'], 100)

# Feature 2: Distancia desde EMA 50
df['dist_from_EMA_50'] = df['Close'] - ta.ema(df['Close'], 50)

# Feature 3: RSI is bearish (< 40)
df['RSI_is_bearish'] = (df['rsi'] < 40).astype(int)

# Feature 4: OBV slope (pendiente de OBV últimos 10 períodos)
obv_values = ta.obv(df['Close'], df['Volume'])
obv_slope = []
for i in range(len(df)):
    if i >= 10:
        x = np.arange(10)
        y = obv_values.iloc[i-10:i].values
        if len(y) == 10:
            slope, _, _, _, _ = linregress(x, y)
            obv_slope.append(slope)
        else:
            obv_slope.append(0)
    else:
        obv_slope.append(0)

df['OBV_slope_10'] = obv_slope

# Feature 5: Bearish Engulfing (ya calculado en velas, pero reforzado)
df['is_bearish_engulfing'] = df['bearish_engulfing']

print("      ✓ 5 features V13-BEARISH curadas (EMA distances, RSI bearish, OBV slope, engulfing)")

print()
print(f"   ✅ TOTAL: 82 FEATURES V2 + 5 FEATURES V13-BEARISH = 87 FEATURES CURADAS")
print()

# Limpiar NaNs
df = df.fillna(method='ffill').dropna()
df = df.reset_index()

print(f"Filas después de limpiar NaNs: {len(df)}")
print()

# ============================================================================
# 4. ETIQUETADO - TRIPLE BARRERA SHORT (R:R 2:1)
# ============================================================================

print("=" * 80)
print("4. ETIQUETADO - TRIPLE BARRERA FASE 13 (SHORT - R:R 2:1)")
print("=" * 80)
print()

print("Calculando ATR para barreras...")
df['ATR_14_for_barriers'] = ta.atr(df['High'], df['Low'], df['Close'], length=14)

TP_ATR_MULTIPLIER = 2.0  # TP a 2.0x ATR (SHORT: abajo)
SL_ATR_MULTIPLIER = 1.0  # SL a 1.0x ATR (SHORT: arriba)
N_BARS_FUTURE = 24

print(f"Parámetros Fase 13: TP={TP_ATR_MULTIPLIER}x ATR, SL={SL_ATR_MULTIPLIER}x ATR (R:R 2:1)")
print(f"                   Time barrier={N_BARS_FUTURE} velas")
print()

print("Calculando targets...")

close_arr = df['Close'].values
atr_arr = df['ATR_14_for_barriers'].values
n_rows = len(df)

targets = np.full(n_rows - N_BARS_FUTURE, np.nan)

# SHORT logic:
# TP (profit): Close - (2.0 * ATR) - abajo
# SL (loss):   Close + (1.0 * ATR) - arriba
tp_levels = close_arr[:-N_BARS_FUTURE] - (atr_arr[:-N_BARS_FUTURE] * TP_ATR_MULTIPLIER)
sl_levels = close_arr[:-N_BARS_FUTURE] + (atr_arr[:-N_BARS_FUTURE] * SL_ATR_MULTIPLIER)

count_tp = 0
count_sl = 0
count_time = 0

for i in range(len(targets)):
    future_prices = close_arr[i+1:i+N_BARS_FUTURE+1]

    # SHORT: TP hit if price goes DOWN to tp_level, SL hit if goes UP to sl_level
    if (future_prices <= tp_levels[i]).any():
        targets[i] = 1
        count_tp += 1
    elif (future_prices >= sl_levels[i]).any():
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

# ============================================================================
# 5. PRE-FILTRADO CON ADX ACCELERATION (ANTI-WHIPSAW)
# ============================================================================

print("=" * 80)
print("5. PRE-FILTRADO CON ADX ACCELERATION (ANTI-WHIPSAW)")
print("=" * 80)
print()

ADX_THRESHOLD = 25

# Calcular ADX anterior para detección de aceleración
df['adx_prev'] = df['adx'].shift(1)

print(f"Condición de Pre-Filtro:")
print(f"  (ADX > {ADX_THRESHOLD}) & (MINUS_DI > PLUS_DI) & (ADX > ADX.shift(1))")
print(f"  ↓")
print(f"  Detecta tendencias bajistas EN FORTALECIMIENTO (no agotamiento)")
print()

# Crear máscara booleana para condición bajista CON aceleración
bearish_regime_mask = (
    (df['adx'] > ADX_THRESHOLD) &
    (df['minus_di'] > df['plus_di']) &
    (df['adx'] > df['adx_prev'])
)

total_rows = len(df)
bearish_rows = bearish_regime_mask.sum()
neutral_rows = total_rows - bearish_rows

print(f"Filas totales:                    {total_rows}")
print(f"Filas con DOWN TREND (base):      ~{int(total_rows * 0.22)} (estimado 22%)")
print(f"Filas con DOWN TREND + ACELERACIÓN: {bearish_rows} ({bearish_rows/total_rows*100:.1f}%)")
print(f"Filas filtradas por aceleración:  {neutral_rows} ({neutral_rows/total_rows*100:.1f}%)")
print()

# PRE-FILTRAR: Solo usar filas en DOWN TREND con aceleración
df_bearish = df[bearish_regime_mask].copy()

print(f"Dataset después de pre-filtrar: {len(df_bearish)} filas")
print()

# Eliminar time barriers
df_clean = df_bearish[df_bearish['target'] != 0].copy()

print(f"Filas después de eliminar time barriers: {len(df_clean)}")

tp_count = (df_clean['target'] == 1).sum()
sl_count = (df_clean['target'] == -1).sum()
print(f"  TP (Ganancias): {tp_count}")
print(f"  SL (Pérdidas):  {sl_count}")
if tp_count > 0:
    print(f"  Ratio SL/TP: {sl_count/tp_count:.2f}x")
print()

# ============================================================================
# 6. PREPARACIÓN DE DATOS - 87 FEATURES (V2 + V13-BEARISH)
# ============================================================================

print("=" * 80)
print("6. PREPARACIÓN DE DATOS - 87 FEATURES (V2 + V13-BEARISH CURADAS)")
print("=" * 80)
print()

# Listar features a EXCLUIR
fibonacci_features_to_exclude = [
    'dist_to_fibo_0.382', 'dist_to_fibo_0.500', 'dist_to_fibo_0.618',
    'fibo_range', 'price_position_in_swing'
]

non_feature_cols = [
    'timestamp', 'Open', 'High', 'Low', 'Close', 'Volume',
    'SMA_200', 'Close_Detrended', 'High_Detrended', 'Low_Detrended',
    'ATR_14_for_barriers', 'target', 'funding_rate',
    'swing_high', 'swing_low', 'adx_prev', 'index'
]

all_exclusions = non_feature_cols + fibonacci_features_to_exclude

feature_cols = [col for col in df_clean.columns if col not in all_exclusions]

print(f"Features seleccionadas: {len(feature_cols)}")
print(f"  ✓ Excluidas: {len(fibonacci_features_to_exclude)} Fibonacci features")
print(f"  ✓ Excluidas: Columnas no-predictivas")
print(f"  ✓ Incluidas: 5 Features V13-BEARISH (EMA distances, RSI bearish, OBV slope, engulfing)")
print()

X_full = df_clean[feature_cols].copy()
y_original = df_clean['target'].copy()
y = y_original.map({1: 1, -1: 0})

print(f"X shape: {X_full.shape}")
print(f"y distribution: {y.value_counts().sort_index().to_dict()}")
print()

# ============================================================================
# 7. VALIDACIÓN CRUZADA TEMPORAL - CON PRE-FILTRO ANTI-WHIPSAW + V13-BEARISH
# ============================================================================

print("=" * 80)
print("7. VALIDACIÓN CRUZADA TEMPORAL (5 FOLDS) - NON-LINEAR SELECTION")
print("   Usando 87 Features (V2 + V13-BEARISH) → SelectKBest(mutual_info, 30) → XGBoost")
print("   Training/Testing SOLO en DOWN TREND con aceleración ADX")
print("=" * 80)
print()

N_SPLITS = 5
K_BEST = 30
tscv = TimeSeriesSplit(n_splits=N_SPLITS)

fold_results = []
fold_accuracies = []
fold_sharpes = []
fold_returns = []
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

    print(f"   Ejecutando SelectKBest(k={K_BEST}, score_func=mutual_info_classif)...")

    selector = SelectKBest(score_func=mutual_info_classif, k=K_BEST)
    X_train_selected = selector.fit_transform(X_train_fold, y_train_fold)
    X_test_selected = selector.transform(X_test_fold)

    selected_feature_indices = selector.get_support(indices=True)
    selected_feature_names = [feature_cols[i] for i in selected_feature_indices]
    all_selected_features.append(selected_feature_names)

    print(f"   ✓ {K_BEST} features seleccionadas")

    # ========================================================================
    # XGBOOST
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
    print(f"Accuracy: {accuracy:.2%}")

    close_test_fold = df_clean['Close'].iloc[test_idx].values

    entries_fold = (y_pred_fold == 1)
    exits_fold = (y_pred_fold == 0)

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

        print(f"Retorno: {stats_fold['Total Return [%]']:.2f}%")
        print(f"Sharpe: {sharpe_ratio:.4f}")
        print(f"Win Rate: {stats_fold['Win Rate [%]']:.2f}%")
        print(f"Profit Factor: {stats_fold['Profit Factor']:.4f}")
        print(f"Total Trades: {stats_fold['Total Trades']}")
        print(f"Max Drawdown: {stats_fold['Max Drawdown [%]']:.2f}%")

        fold_results.append({
            'fold': fold_idx,
            'accuracy': accuracy,
            'return': stats_fold['Total Return [%]'],
            'sharpe': sharpe_ratio,
            'win_rate': stats_fold['Win Rate [%]'],
            'profit_factor': stats_fold['Profit Factor'],
            'trades': stats_fold['Total Trades'],
            'max_drawdown': stats_fold['Max Drawdown [%]']
        })

    except Exception as e:
        print(f"   Error en vectorbt: {e}")
        fold_results.append({
            'fold': fold_idx,
            'accuracy': accuracy,
            'return': 0,
            'sharpe': 0,
            'win_rate': 0,
            'profit_factor': 0,
            'trades': 0,
            'max_drawdown': 0
        })

print()

# ============================================================================
# 8. RESUMEN DE RESULTADOS
# ============================================================================

print("=" * 80)
print("RESUMEN DE VALIDACIÓN CRUZADA - FASE 14 NON-LINEAR FEATURE SELECTION")
print("=" * 80)
print()

results_df = pd.DataFrame(fold_results)
print(results_df.to_string(index=False))
print()

avg_accuracy = results_df['accuracy'].mean()
avg_return = results_df['return'].mean()
avg_sharpe = results_df['sharpe'].mean()
avg_win_rate = results_df['win_rate'].mean()
avg_profit_factor = results_df['profit_factor'].mean()
avg_trades = results_df['trades'].mean()
avg_drawdown = results_df['max_drawdown'].mean()
std_return = results_df['return'].std()

print("PROMEDIOS DE 5 FOLDS (V13-BEARISH CURADO):")
print(f"  Accuracy:           {avg_accuracy:.2%}")
print(f"  Retorno Total:      {avg_return:.2f}%")
print(f"  Sharpe Ratio:       {avg_sharpe:.4f}")
print(f"  Desviación Estándar:{std_return:.2f}%")
print(f"  Total Trades (avg): {avg_trades:.0f}")
print(f"  Max Drawdown (avg): {avg_drawdown:.2f}%")
print()

print("=" * 80)
print("COMPARATIVA: FASE 13 (LINEAR f_classif) vs FASE 14 (NON-LINEAR mutual_info)")
print("=" * 80)
print()

print(f"FASE 13 (SelectKBest con f_classif - LINEAL):")
print(f"  Sharpe:     -3.9926 ❌")
print(f"  Retorno:    -8.96% ❌")
print(f"  Win Rate:   32.72% ❌")
print(f"  Drawdown:   -24.17% ❌")
print()

print(f"FASE 14 (SelectKBest con mutual_info_classif - NO-LINEAL):")
print(f"  Sharpe:     {avg_sharpe:.4f} {'✅' if avg_sharpe > 0 else '❌'}")
print(f"  Retorno:    {avg_return:.2f}% {'✅' if avg_return > 0 else '❌'}")
print(f"  Win Rate:   {avg_win_rate:.2f}% {'✅' if avg_win_rate > 50 else '❌'}")
print(f"  Drawdown:   {avg_drawdown:.2f}% {'✅' if avg_drawdown > -15 else '⚠️'}")
print()

improvement_sharpe = avg_sharpe - (-3.9926)
improvement_return = avg_return - (-8.96)

print(f"MEJORA vs FASE 13:")
print(f"  Sharpe: {improvement_sharpe:+.4f} ({improvement_sharpe/(-3.9926)*100:+.1f}%)")
print(f"  Retorno: {improvement_return:+.2f}% ({improvement_return/(-8.96)*100:+.1f}%)")
print()

print("=" * 80)
print("FASE 14: ESPECIALISTA BAJISTA - NON-LINEAR FEATURE SELECTION - COMPLETADA")
print("=" * 80)
print()

print("Arquitectura Fase 14 (Non-Linear Selection):")
print("  • Features Base: 82 V2 (sin Fibonacci)")
print("  • Features V13-BEARISH: 5 nuevas (EMA distances, RSI bearish, OBV slope, engulfing)")
print("  • Total Features: 87")
print("  • Selector: mutual_info_classif (NON-LINEAR vs f_classif lineal)")
print("  • Filtro BASE: (ADX > 25) & (MINUS_DI > PLUS_DI)")
print("  • Filtro ANTI-WHIPSAW: (ADX > ADX.shift(1))")
print("  • Target: Triple Barrera SHORT (TP: Close - 2.0x ATR, SL: Close + 1.0x ATR)")
print()

print("Hipótesis Probada:")
print("  FASE 13: SelectKBest con f_classif (LINEAL)")
print("  FASE 14: SelectKBest con mutual_info_classif (NON-LINEAL)")
print("  Objetivo: Detectar relaciones no-lineales entre features V13 y target bajista")
print()

print("Features V13-BEARISH Curadas:")
print("  1. dist_from_EMA_100: Detección de precios lejos de MA de largo plazo")
print("  2. dist_from_EMA_50: Distancia desde EMA 50 (trend tracking)")
print("  3. RSI_is_bearish: RSI < 40 (momentum bajista)")
print("  4. OBV_slope_10: Pendiente de OBV (detección de aceleración bajista)")
print("  5. is_bearish_engulfing: Patrones de vela bajista explícito")
print()

print("Métricas Finales (Fase 14 - Non-Linear Selection):")
print(f"  Sharpe:     {avg_sharpe:.4f}")
print(f"  Retorno:    {avg_return:.2f}%")
print(f"  Win Rate:   {avg_win_rate:.2f}%")
print(f"  Drawdown:   {avg_drawdown:.2f}%")
print(f"  Trades:     {avg_trades:.0f}")
print()

print("=" * 80)

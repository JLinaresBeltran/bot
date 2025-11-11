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
# ML TRADING PIPELINE ETH 1H - FINAL V4
# ============================================================================
# ARQUITECTURA: 70 Features + SelectKBest(30) + XGBoost Regularizado
# OPTIMIZACIÓN: Multi-Threshold Confidence Filter (Meta-Labeling)
# Objetivo: Encontrar umbral óptimo (0.55, 0.58, 0.60, 0.62)
# ============================================================================

print("=" * 80)
print("ML TRADING PIPELINE ETH 1H - FINAL V4")
print("Arquitectura: 70 Features → SelectKBest(30) → XGBoost Regularizado")
print("Target: Triple Barrera Fase 1 (TP=2.0×ATR, SL=1.0×ATR)")
print("Optimización: Multi-Threshold Confidence Filter (0.55, 0.58, 0.60, 0.62)")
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
# 3. FEATURE ENGINEERING - 70 FEATURES TOTALES
# ============================================================================

print("=" * 80)
print("3. FEATURE ENGINEERING - 70 FEATURES AVANZADAS")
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

# ADX
df['adx'] = talib.ADX(high, low, close, timeperiod=14)
df['plus_di'] = talib.PLUS_DI(high, low, close, timeperiod=14)
df['minus_di'] = talib.MINUS_DI(high, low, close, timeperiod=14)

print("      ✓ 15 TA-Lib features")

# === CATEGORÍA 2: PATRONES TÉCNICOS (10 FEATURES) ===
print("   [2/9] Patrones Técnicos (10 features)...")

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
print("   [3/9] Velas Japonesas (7 features)...")

df['cdl_hammer'] = talib.CDLHAMMER(open_prices, high, low, close)
df['cdl_shooting_star'] = talib.CDLSHOOTINGSTAR(open_prices, high, low, close)
df['cdl_engulfing'] = talib.CDLENGULFING(open_prices, high, low, close)
df['cdl_morning_star'] = talib.CDLMORNINGSTAR(open_prices, high, low, close)
df['cdl_evening_star'] = talib.CDLEVENINGSTAR(open_prices, high, low, close)
df['cdl_three_white_soldiers'] = talib.CDL3WHITESOLDIERS(open_prices, high, low, close)
df['cdl_three_black_crows'] = talib.CDL3BLACKCROWS(open_prices, high, low, close)

print("      ✓ 7 patrones de velas")

# === CATEGORÍA 4: FEATURES TEMPORALES (5 FEATURES) ===
print("   [4/9] Features Temporales (5 features)...")

df['hour'] = df.index.hour
df['day_of_week'] = df.index.dayofweek
df['is_weekend'] = (df.index.dayofweek >= 5).astype(int)
df['momentum_4h'] = df['Close'].pct_change(4) * 100
df['volatility_24h'] = df['Close'].rolling(window=24).std() / df['Close'].rolling(window=24).mean()

print("      ✓ 5 features temporales")

# === CATEGORÍA 5: FEATURES COMPUESTAS (8 FEATURES) ===
print("   [5/9] Features Compuestas (8 features)...")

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
print("   [6/9] Features de Interacción (4 features)...")

df['candle_body'] = abs(df['Close'] - df['Open'])
df['candle_range'] = df['High'] - df['Low']
df['candle_body_pct'] = (df['candle_body'] / (df['candle_range'] + 1e-10))
df['close_position'] = ((df['Close'] - df['Low']) / (df['candle_range'] + 1e-10))

vol_fast_ema = ta.ema(df['Volume'], length=5)
vol_slow_ema = ta.ema(df['Volume'], length=20)
df['vol_mom'] = vol_fast_ema - vol_slow_ema

print("      ✓ 4 features de interacción")

# === CATEGORÍA 7: INTERACCIONES NO LINEALES V6.0.1 (5 FEATURES) ===
print("   [7/9] Interacciones No Lineales V6.0.1 (5 features)...")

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
print("   [8/9] Microestructura de Velas V6.0.1 (5 features)...")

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
print("   [9/9] Volumen Avanzado V6.0.1 (4 features)...")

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
# 5. PREPARACIÓN DE DATOS - 70+ FEATURES PARA SELECTKBEST
# ============================================================================

print("=" * 80)
print("5. PREPARACIÓN DE DATOS - 70+ FEATURES (SelectKBest dentro de folds)")
print("=" * 80)
print()

df_clean = df[df['target'] != 0].copy()
print(f"Filas después de eliminar time barriers: {len(df_clean)}")
print()

# Todas las features disponibles (70+ total)
all_feature_cols = [
    # TA-Lib Core (15)
    'ema_9', 'ema_21', 'ema_50', 'ema_200',
    'macd', 'macd_signal', 'macd_hist',
    'rsi', 'atr', 'atr_pct',
    'bb_upper', 'bb_middle', 'bb_lower', 'bb_width', 'bb_position',
    'adx', 'plus_di', 'minus_di',

    # Patrones Técnicos (10)
    'double_top', 'double_bottom',
    'near_support', 'near_resistance', 'support_strength', 'resistance_strength',
    'golden_cross', 'death_cross', 'ma_cross_short_bull', 'ma_cross_short_bear',
    'price_above_ema50', 'price_above_ema200', 'ma_separation',

    # Velas Japonesas (7)
    'cdl_hammer', 'cdl_shooting_star', 'cdl_engulfing',
    'cdl_morning_star', 'cdl_evening_star',
    'cdl_three_white_soldiers', 'cdl_three_black_crows',

    # Features Temporales (5)
    'hour', 'day_of_week', 'is_weekend',
    'momentum_4h', 'volatility_24h',

    # Features Compuestas (8)
    'momentum_score', 'trend_strength', 'trend_consistency',
    'volume_surge', 'distance_to_ema200', 'distance_to_bb_upper',
    'distance_to_bb_lower', 'volatility_regime',

    # Features de Interacción (3)
    'candle_body_pct', 'close_position', 'vol_mom',

    # Interacciones No Lineales V6.0.1 (5)
    'momentum_volatility_adjusted', 'trend_volume_power',
    'rsi_acceleration', 'trend_persistence', 'momentum_cycle',

    # Microestructura V6.0.1 (5)
    'body_to_upper_wick', 'body_to_lower_wick', 'candle_symmetry',
    'bullish_sequence', 'sequence_momentum',

    # Volumen Avanzado V6.0.1 (4)
    'buying_pressure', 'selling_pressure', 'pressure_balance', 'effective_volume',

    # Features Originales (12)
    'RSI_14', 'MACD_12_26_9', 'MACDh_12_26_9',
    'STOCHk_14_3_3', 'STOCHd_14_3_3', 'MFI_14', 'vol_mom',
    'funding_rate', 'FUNDING_RATE_MA_4H', 'FUNDING_RATE_MA_24H',
    'FUNDING_RATE_DELTA', 'FUNDING_RATE_VOL'
]

# Filtrar features que existen y no están duplicadas
available_features = [f for f in all_feature_cols if f in df_clean.columns]
available_features = list(dict.fromkeys(available_features))  # Eliminar duplicados

X = df_clean[available_features].copy()
y_original = df_clean['target'].copy()
y = y_original.map({1: 1, -1: 0})

print(f"X shape: {X.shape}")
print(f"Features totales: {len(available_features)}")
print()
print(f"y distribution: {y.value_counts().sort_index().to_dict()}")
print()

# ============================================================================
# 6. VALIDACIÓN CRUZADA TEMPORAL - SELECTKBEST + CONFIDENCE FILTER
# ============================================================================

print("=" * 80)
print("6. VALIDACIÓN CRUZADA TEMPORAL (5 FOLDS)")
print("   SelectKBest(k=30) + Confidence Filter (0.65)")
print("=" * 80)
print()

N_SPLITS = 5
tscv = TimeSeriesSplit(n_splits=N_SPLITS)

# Umbrales a optimizar
CONFIDENCE_THRESHOLDS = [0.55, 0.58, 0.60, 0.62]

# Diccionario para almacenar resultados por umbral
threshold_results = {t: [] for t in CONFIDENCE_THRESHOLDS}
threshold_accuracies = {t: [] for t in CONFIDENCE_THRESHOLDS}
threshold_sharpes = {t: [] for t in CONFIDENCE_THRESHOLDS}
threshold_returns = {t: [] for t in CONFIDENCE_THRESHOLDS}

# Legacy para compatibilidad
fold_results = []
fold_accuracies = []
fold_sharpes = []
fold_returns = []

for fold_idx, (train_idx, test_idx) in enumerate(tscv.split(X), 1):
    print(f"\n{'='*80}")
    print(f"FOLD {fold_idx}/{N_SPLITS}")
    print(f"{'='*80}")

    X_train_fold = X.iloc[train_idx]
    X_test_fold = X.iloc[test_idx]
    y_train_fold = y.iloc[train_idx]
    y_test_fold = y.iloc[test_idx]

    print(f"Train: {len(X_train_fold)} | Test: {len(X_test_fold)}")

    # === SELECTKBEST DENTRO DEL FOLD ===
    print("   Aplicando SelectKBest(k=30, f_classif)...")

    selector = SelectKBest(f_classif, k=30)
    X_train_selected = selector.fit_transform(X_train_fold, y_train_fold)
    X_test_selected = selector.transform(X_test_fold)

    features_selected = X_train_fold.columns[selector.get_support()].tolist()

    print(f"   ✓ Seleccionadas {len(features_selected)} features de {len(available_features)}")
    print(f"     Top 5: {features_selected[:5]}")

    ratio_desequilibrio = (y_train_fold == 0).sum() / (y_train_fold == 1).sum()
    print(f"Ratio desequilibrio: {ratio_desequilibrio:.2f}x")

    # ========================================================================
    # XGBOOST REGULARIZADO CON SELECTKBEST(30)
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

    # ========================================================================
    # BUCLE DE OPTIMIZACIÓN - MÚLTIPLES UMBRALES DE CONFIANZA
    # ========================================================================

    print("   Obteniendo probabilidades (predict_proba)...")

    # 1. Obtén las probabilidades una sola vez
    y_pred_proba = model_fold.predict_proba(X_test_selected)

    # 2. Extrae las probabilidades de cada clase
    prob_sl = y_pred_proba[:, 0]  # Probabilidad de SL (Clase 0)
    prob_tp = y_pred_proba[:, 1]  # Probabilidad de TP (Clase 1)

    close_test_fold = df_clean['Close'].iloc[test_idx].values

    print(f"   Probando {len(CONFIDENCE_THRESHOLDS)} umbrales: {CONFIDENCE_THRESHOLDS}")
    print()

    # Para cada umbral, ejecuta el backtest
    for threshold_idx, CONFIDENCE_THRESHOLD in enumerate(CONFIDENCE_THRESHOLDS, 1):
        print(f"   [{threshold_idx}/{len(CONFIDENCE_THRESHOLDS)}] Threshold = {CONFIDENCE_THRESHOLD}...")

        # 3. Construye las señales finales (empieza sin operar)
        # NaN = NO OPERA, 1.0 = Compra (TP), 0.0 = Venta (SL)
        y_pred_signals = pd.Series(np.nan, index=y_test_fold.index)

        # 4. Asigna señales SOLO si superan el umbral
        # Usa el índice de y_test_fold para mantener alineamiento
        mask_high_conf_tp = prob_tp > CONFIDENCE_THRESHOLD
        mask_high_conf_sl = prob_sl > CONFIDENCE_THRESHOLD

        y_pred_signals.iloc[mask_high_conf_tp] = 1.0  # Señal de Compra (TP)
        y_pred_signals.iloc[mask_high_conf_sl] = 0.0  # Señal de Venta (SL)

        # Estadísticas del filtro
        high_conf_tp = mask_high_conf_tp.sum()
        high_conf_sl = mask_high_conf_sl.sum()
        total_high_conf = high_conf_tp + high_conf_sl
        pct_filtered = (1 - total_high_conf / len(X_test_fold)) * 100

        # Para accuracy, comparamos solo los trades tomados (no NaN)
        valid_mask = ~y_pred_signals.isna()
        if valid_mask.sum() > 0:
            y_pred_valid = y_pred_signals[valid_mask].astype(int)
            y_test_valid = y_test_fold[valid_mask]
            accuracy = (y_pred_valid == y_test_valid).mean()
        else:
            accuracy = np.nan

        threshold_accuracies[CONFIDENCE_THRESHOLD].append(accuracy)

        # Vectorbt necesita arrays booleanos (no NaN)
        entries_fold = (y_pred_signals == 1.0).values
        exits_fold = (y_pred_signals == 0.0).values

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

            threshold_returns[CONFIDENCE_THRESHOLD].append(total_return)
            threshold_sharpes[CONFIDENCE_THRESHOLD].append(sharpe_ratio)

            threshold_results[CONFIDENCE_THRESHOLD].append({
                'fold': fold_idx,
                'accuracy': accuracy,
                'return': total_return,
                'sharpe': sharpe_ratio,
                'win_rate': stats_fold['Win Rate [%]'],
                'profit_factor': stats_fold['Profit Factor'],
                'trades': int(stats_fold['Total Trades']),
                'max_drawdown': stats_fold['Max Drawdown [%]'],
                'trades_filtered': total_high_conf
            })

            print(f"      ✓ Sharpe: {sharpe_ratio:.4f} | Retorno: {total_return*100:.2f}% | Trades: {int(stats_fold['Total Trades'])}/{total_high_conf}")

        except Exception as e:
            print(f"      ⚠️ Error: {str(e)[:50]}")
            threshold_results[CONFIDENCE_THRESHOLD].append({
                'fold': fold_idx,
                'accuracy': accuracy,
                'return': np.nan,
                'sharpe': np.nan,
                'trades_filtered': total_high_conf
            })

        print()

# ============================================================================
# 7. RESUMEN Y ANÁLISIS
# ============================================================================

print(f"\n{'='*80}")
print("RESUMEN DE VALIDACIÓN CRUZADA - MULTI-THRESHOLD OPTIMIZATION")
print(f"{'='*80}\n")

# Crear tabla de resumen para cada umbral
summary_data = []

for threshold in CONFIDENCE_THRESHOLDS:
    results = threshold_results[threshold]
    sharpes = threshold_sharpes[threshold]
    returns = threshold_returns[threshold]
    accuracies = threshold_accuracies[threshold]

    mean_sharpe = np.mean(sharpes)
    mean_return = np.mean(returns)
    mean_trades = np.mean([r['trades'] for r in results if 'trades' in r])
    mean_trades_filtered = np.mean([r['trades_filtered'] for r in results if 'trades_filtered' in r])
    mean_wr = np.mean([r['win_rate'] for r in results if 'win_rate' in r])
    mean_pf = np.mean([r['profit_factor'] for r in results if 'profit_factor' in r and r['profit_factor'] != np.inf])
    std_return = np.std(returns)

    summary_data.append({
        'Threshold': f"{threshold:.2f}",
        'Sharpe': f"{mean_sharpe:.4f}",
        'Return %': f"{mean_return*100:.2f}",
        'Win Rate': f"{mean_wr:.1f}",
        'Trades': f"{mean_trades:.1f}",
        'Trades Filter': f"{mean_trades_filtered:.0f}",
        'Std Dev': f"{std_return*100:.2f}"
    })

summary_df = pd.DataFrame(summary_data)
print(summary_df.to_string(index=False))
print()

print("=" * 80)
print("RECOMENDACIÓN: Selecciona el umbral que maximice Sharpe CON Trades > 30")
print("=" * 80)
print()

# ============================================================================
# 8. ANÁLISIS COMPARATIVO - UMBRALES vs BASELINE
# ============================================================================

print("=" * 80)
print("ANÁLISIS COMPARATIVO - BASELINE vs UMBRALES OPTIMIZADOS")
print("=" * 80)
print()

print("BASELINE - Final V2 (sin filtro de confianza):")
print("  Sharpe:     +0.7861 ✅")
print("  Retorno:    +1.39%")
print("  Win Rate:   52.6%")
print("  Trades/Fold: 81.2 (promedio)")
print()

print("ANÁLISIS POR UMBRAL:")
print()

best_sharpe = -np.inf
best_threshold_sharpe = None
best_trades = -np.inf
best_threshold_trades = None
best_balanced = None
best_balanced_score = -np.inf

for threshold in CONFIDENCE_THRESHOLDS:
    results = threshold_results[threshold]
    sharpes = threshold_sharpes[threshold]
    returns = threshold_returns[threshold]

    mean_sharpe = np.mean(sharpes)
    mean_return = np.mean(returns)
    mean_trades = np.mean([r['trades'] for r in results if 'trades' in r])
    mean_trades_filtered = np.mean([r['trades_filtered'] for r in results if 'trades_filtered' in r])
    mean_wr = np.mean([r['win_rate'] for r in results if 'win_rate' in r])
    std_return = np.std(returns)

    # Determinar calidad del umbral
    is_viable = mean_trades >= 30  # Al menos 30 trades para significancia
    sharpe_improvement = mean_sharpe - 0.7861

    # Score de balance (Sharpe que mantiene trades > 30)
    if is_viable:
        balance_score = mean_sharpe - (max(0, (30 - mean_trades) / 10) * 0.1)
        if balance_score > best_balanced_score:
            best_balanced_score = balance_score
            best_balanced = threshold

    # Track best sharpe
    if mean_sharpe > best_sharpe:
        best_sharpe = mean_sharpe
        best_threshold_sharpe = threshold

    # Track best trades
    if mean_trades > best_trades:
        best_trades = mean_trades
        best_threshold_trades = threshold

    viability_marker = "✅" if is_viable else "⚠️"
    improvement_marker = "↑" if sharpe_improvement > 0 else "↓"

    print(f"{viability_marker} Threshold {threshold:.2f}:")
    print(f"   Sharpe: {mean_sharpe:.4f} {improvement_marker} ({sharpe_improvement:+.4f}) vs Baseline")
    print(f"   Retorno: {mean_return*100:.2f}% | Win Rate: {mean_wr:.1f}% | Desv.Est: {std_return*100:.2f}%")
    print(f"   Trades: {mean_trades:.1f}/fold ({mean_trades_filtered:.0f} filtrados) {'[VIABLE]' if is_viable else '[INSUFICIENTE]'}")
    print()

print()
print("=" * 80)
print("RECOMENDACIÓN FINAL")
print("=" * 80)
print()

if best_balanced and best_trades >= 30:
    best_threshold_results = threshold_results[best_balanced]
    best_sharpe_val = np.mean(threshold_sharpes[best_balanced])
    best_trades_val = np.mean([r['trades'] for r in best_threshold_results if 'trades' in r])

    print(f"✅ UMBRAL ÓPTIMO: {best_balanced:.2f}")
    print(f"   • Sharpe: {best_sharpe_val:.4f} (vs {0.7861:.4f} baseline)")
    print(f"   • Trades/Fold: {best_trades_val:.1f} (✅ Estadísticamente significativo > 30)")
    print(f"   • Balance: Máximo Sharpe con Trades suficientes")
else:
    print("⚠️ NINGÚN UMBRAL CUMPLE CRITERIO DE TRADES > 30")
    print(f"   Best Sharpe: {best_threshold_sharpe:.2f} ({best_sharpe:.4f})")
    print(f"   Best Trades: {best_threshold_trades:.2f} ({best_trades:.1f})")
    print(f"   Recomendación: Considerar umbrales más bajos (ej: 0.50, 0.52) para viabilidad")

print()
print("=" * 80)

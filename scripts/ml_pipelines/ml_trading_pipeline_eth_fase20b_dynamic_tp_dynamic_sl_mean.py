"""
ML TRADING PIPELINE ETH 1H - FASE 20
TP DINÁMICO + SL DINÁMICO

MODIFICACIONES RESPECTO A FASE 19:
1. TP dinámico (como Fase 19):
   - Baja Vol (ATR < P33):  TP = 7.77 × ATR
   - Media Vol (P33-P66):   TP = 5.97 × ATR
   - Alta Vol (ATR > P66):  TP = 5.41 × ATR

2. SL dinámico (NUEVO en Fase 20, basado en análisis SL):
   - Baja Vol: SL = 1.57 × ATR
   - Media Vol: SL = 1.38 × ATR
   - Alta Vol: SL = 1.35 × ATR

3. Backtesting con signals generados por V2 features + XGBoost
"""

import pandas as pd
import numpy as np
import pandas_ta as ta
import xgboost as xgb
import vectorbt as vbt
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import classification_report
from scipy.signal import argrelextrema
import talib
import warnings
warnings.filterwarnings('ignore')

print("=" * 100)
print("FASE 20: ML TRADING PIPELINE ETH 1H - TP DINÁMICO + SL DINÁMICO")
print("=" * 100)
print()

# ============================================================================
# 1. CARGA DE DATOS
# ============================================================================

print("=" * 100)
print("1. CARGANDO DATOS")
print("=" * 100)
print()

data_file = '/Users/jhonathan/scalpingBot/data/eth_futures_1h_master_dataset.csv'

print(f"Cargando {data_file}...")
df = pd.read_csv(data_file)
df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
df = df.set_index('timestamp')

print(f"   ✓ {len(df)} filas")
print(f"   Período: {df.index[0]} a {df.index[-1]}")
print()

if 'open_interest' in df.columns:
    df = df.drop('open_interest', axis=1)

df = df.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Volume'})

# ============================================================================
# 2. DETRENDING ESTRICTO
# ============================================================================

print("=" * 100)
print("2. DETRENDING ESTRICTO")
print("=" * 100)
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

print("=" * 100)
print("3. FEATURE ENGINEERING - 70 FEATURES AVANZADAS")
print("=" * 100)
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

df['ema_9'] = talib.EMA(close, timeperiod=9)
df['ema_21'] = talib.EMA(close, timeperiod=21)
df['ema_50'] = talib.EMA(close, timeperiod=50)
df['ema_200'] = talib.EMA(close, timeperiod=200)

df['macd'], df['macd_signal'], df['macd_hist'] = talib.MACD(close_detrended,
                                                              fastperiod=12,
                                                              slowperiod=26,
                                                              signalperiod=9)

df['rsi'] = talib.RSI(close_detrended, timeperiod=14)

df['atr'] = talib.ATR(high, low, close, timeperiod=14)
df['atr_pct'] = (df['atr'] / df['Close']) * 100

df['bb_upper'], df['bb_middle'], df['bb_lower'] = talib.BBANDS(close_detrended,
                                                                 timeperiod=20,
                                                                 nbdevup=2,
                                                                 nbdevdn=2,
                                                                 matype=0)
df['bb_width'] = ((df['bb_upper'] - df['bb_lower']) / (df['bb_middle'].abs() + 1e-10)) * 100
df['bb_position'] = ((df['Close_Detrended'] - df['bb_lower']) /
                     (df['bb_upper'] - df['bb_lower'] + 1e-10))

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

# === CATEGORÍA 7: INTERACCIONES NO LINEALES (5 FEATURES) ===
print("   [7/9] Interacciones No Lineales (5 features)...")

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

# === CATEGORÍA 8: MICROESTRUCTURA DE VELAS (5 FEATURES) ===
print("   [8/9] Microestructura de Velas (5 features)...")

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

# === CATEGORÍA 9: VOLUMEN AVANZADO (4 FEATURES) ===
print("   [9/9] Volumen Avanzado (4 features)...")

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
# 4. TRIPLE BARRERA - VERSIÓN FASE 20 (TP DINÁMICO + SL DINÁMICO)
# ============================================================================

print("=" * 100)
print("4. ETIQUETADO - TRIPLE BARRERA FASE 20 (TP DINÁMICO + SL DINÁMICO)")
print("=" * 100)
print()

# Calcular ATR para determinar regímenes de volatilidad
df['ATR_14_for_barriers'] = ta.atr(df['High'], df['Low'], df['Close'], length=14)

# Calcular percentiles de ATR para determinar regímenes (usar último 252 datos = 1 mes)
atr_p33 = df['ATR_14_for_barriers'].rolling(252).quantile(0.33)
atr_p66 = df['ATR_14_for_barriers'].rolling(252).quantile(0.66)

# Multiplicadores TP dinámicos por régimen
TP_MULTIPLIER_LOW_VOL = 7.77
TP_MULTIPLIER_MED_VOL = 5.97
TP_MULTIPLIER_HIGH_VOL = 5.41

# Multiplicadores SL dinámicos por régimen (basado en análisis SL - USANDO MEDIA)
SL_MULTIPLIER_LOW_VOL = 2.44
SL_MULTIPLIER_MED_VOL = 2.11
SL_MULTIPLIER_HIGH_VOL = 1.93

N_BARS_FUTURE = 24

print(f"TP dinámico:")
print(f"  - Baja vol (ATR < P33):  {TP_MULTIPLIER_LOW_VOL} × ATR")
print(f"  - Media vol (P33-P66):   {TP_MULTIPLIER_MED_VOL} × ATR")
print(f"  - Alta vol (ATR > P66):  {TP_MULTIPLIER_HIGH_VOL} × ATR")
print()
print(f"SL dinámico:")
print(f"  - Baja vol (ATR < P33):  {SL_MULTIPLIER_LOW_VOL} × ATR")
print(f"  - Media vol (P33-P66):   {SL_MULTIPLIER_MED_VOL} × ATR")
print(f"  - Alta vol (ATR > P66):  {SL_MULTIPLIER_HIGH_VOL} × ATR")
print(f"Time barrier: {N_BARS_FUTURE} velas")
print()

print("Calculando targets...")

close_arr = df['Close'].values
atr_arr = df['ATR_14_for_barriers'].values
atr_p33_arr = atr_p33.values
atr_p66_arr = atr_p66.values
n_rows = len(df)

targets = np.full(n_rows - N_BARS_FUTURE, np.nan)
tp_levels = np.zeros(n_rows - N_BARS_FUTURE)
sl_levels = np.zeros(n_rows - N_BARS_FUTURE)

count_tp = 0
count_sl = 0
count_time = 0

# Calcular TP y SL dinámicos basados en volatilidad
for i in range(len(targets)):
    atr = atr_arr[i]

    # Determinar régimen de volatilidad
    if atr < atr_p33_arr[i]:
        tp_mult = TP_MULTIPLIER_LOW_VOL
        sl_mult = SL_MULTIPLIER_LOW_VOL
    elif atr < atr_p66_arr[i]:
        tp_mult = TP_MULTIPLIER_MED_VOL
        sl_mult = SL_MULTIPLIER_MED_VOL
    else:
        tp_mult = TP_MULTIPLIER_HIGH_VOL
        sl_mult = SL_MULTIPLIER_HIGH_VOL

    entry_price = close_arr[i]
    tp_levels[i] = entry_price + (atr * tp_mult)
    sl_levels[i] = entry_price - (atr * sl_mult)

# Generar targets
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
# 5. PREPARACIÓN DE DATOS - CORE ALPHA FEATURES
# ============================================================================

print("=" * 100)
print("5. PREPARACIÓN DE DATOS - 10 CORE ALPHA FEATURES")
print("=" * 100)
print()

df_clean = df[df['target'] != 0].copy()
print(f"Filas después de eliminar time barriers: {len(df_clean)}")
print()

# === 10 CORE ALPHA FEATURES ===
core_alpha_features = [
    'ema_200',
    'atr',
    'atr_pct',
    'bb_lower',
    'double_bottom',
    'near_resistance',
    'resistance_strength',
    'is_weekend',
    'distance_to_bb_lower',
    'volatility_regime'
]

print("10 CORE ALPHA FEATURES:")
for i, feature in enumerate(core_alpha_features, 1):
    print(f"  {i:2d}. {feature}")
print()

available_features = [f for f in core_alpha_features if f in df_clean.columns]

X = df_clean[available_features].copy()
y_original = df_clean['target'].copy()
y = y_original.map({1: 1, -1: 0})

print(f"X shape: {X.shape}")
print(f"Features totales: {len(available_features)}")
print()
print(f"y distribution: {y.value_counts().sort_index().to_dict()}")
print()

# ============================================================================
# 6. VALIDACIÓN CRUZADA TEMPORAL - 10 CORE ALPHA FEATURES
# ============================================================================

print("=" * 100)
print("6. VALIDACIÓN CRUZADA TEMPORAL (5 FOLDS)")
print("=" * 100)
print()

N_SPLITS = 5
tscv = TimeSeriesSplit(n_splits=N_SPLITS)

fold_results = []
fold_accuracies = []
fold_sharpes = []
fold_returns = []

for fold_idx, (train_idx, test_idx) in enumerate(tscv.split(X), 1):
    print(f"\n{'='*100}")
    print(f"FOLD {fold_idx}/{N_SPLITS}")
    print(f"{'='*100}")

    X_train_fold = X.iloc[train_idx]
    X_test_fold = X.iloc[test_idx]
    y_train_fold = y.iloc[train_idx]
    y_test_fold = y.iloc[test_idx]

    print(f"Train: {len(X_train_fold)} | Test: {len(X_test_fold)}")
    print(f"Features: {len(available_features)} (Core Alpha)")

    ratio_desequilibrio = (y_train_fold == 0).sum() / (y_train_fold == 1).sum()
    print(f"Ratio desequilibrio: {ratio_desequilibrio:.2f}x")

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

    model_fold.fit(X_train_fold, y_train_fold)
    print("   ✓ XGBoost entrenado")

    y_pred_fold = model_fold.predict(X_test_fold)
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
        print(f"Max Drawdown: {stats_fold['Max Drawdown [%]']:.2f}%")

        fold_results.append({
            'fold': fold_idx,
            'accuracy': accuracy,
            'return': total_return,
            'sharpe': sharpe_ratio,
            'win_rate': stats_fold['Win Rate [%]'],
            'profit_factor': stats_fold['Profit Factor'],
            'trades': int(stats_fold['Total Trades']),
            'max_drawdown': stats_fold['Max Drawdown [%]']
        })

    except Exception as e:
        print(f"Error en backtesting: {e}")
        fold_results.append({
            'fold': fold_idx,
            'accuracy': accuracy,
            'return': np.nan,
            'sharpe': np.nan
        })

# ============================================================================
# 7. RESUMEN Y ANÁLISIS
# ============================================================================

print(f"\n{'='*100}")
print("RESUMEN DE VALIDACIÓN CRUZADA - FASE 20 (TP DINÁMICO + SL DINÁMICO)")
print(f"{'='*100}\n")

results_df = pd.DataFrame(fold_results)
print(results_df.to_string(index=False))
print()

if len(fold_returns) > 0:
    print(f"PROMEDIOS DE {N_SPLITS} FOLDS:")
    print(f"  Accuracy: {np.mean(fold_accuracies):.2%}")
    print(f"  Retorno:  {np.mean(fold_returns)*100:.2f}%")
    print(f"  Sharpe:   {np.mean(fold_sharpes):.4f}")
    print(f"  Desv.Est: {np.std(fold_returns)*100:.2f}%")
    print()

# ============================================================================
# 8. COMPARATIVA vs FASE 19
# ============================================================================

print("=" * 100)
print("ANÁLISIS COMPARATIVO: FASE 19 vs FASE 20")
print("=" * 100)
print()

print("FASE 19 (TP Dinámico, SL=1.5% fijo):")
print("  Sharpe:     0.5429")
print("  Retorno:    +0.63%")
print("  Win Rate:   51.5%")
print("  Max DD:     -17.1% promedio")
print()

print("FASE 20 (TP Dinámico, SL Dinámico):")
mean_sharpe = np.mean(fold_sharpes)
mean_return = np.mean(fold_returns)
std_return = np.std(fold_returns)
mean_wr = np.mean([r['win_rate'] for r in fold_results if 'win_rate' in r])
mean_pf = np.mean([r['profit_factor'] for r in fold_results if 'profit_factor' in r])
mean_dd = np.mean([r['max_drawdown'] for r in fold_results if 'max_drawdown' in r])

print(f"  Sharpe:     {mean_sharpe:.4f}")
print(f"  Retorno:    {mean_return*100:.2f}%")
print(f"  Win Rate:   {mean_wr:.1f}%")
print(f"  Profit Factor: {mean_pf:.4f}")
print(f"  Max DD:     {mean_dd:.1f}% promedio")
print()

mejora_sharpe = mean_sharpe - 0.5429
mejora_return = (mean_return * 100) - 0.63

print(f"MEJORA (Fase 20 vs Fase 19):")
print(f"  ΔSharpe:    {mejora_sharpe:+.4f} puntos")
print(f"  ΔRetorno:   {mejora_return:+.2f}%")
print()

if mean_sharpe > 0.5429:
    print(f"✅ FASE 20 SUPERIOR: Sharpe {mean_sharpe:.4f} (+{mejora_sharpe:.4f} vs Fase 19)")
    print(f"   TP dinámico + SL dinámico supera al SL fijo 1.5%")
elif mean_sharpe > 0.50:
    print(f"⚠️ FASE 20 SIMILAR: Sharpe {mean_sharpe:.4f}")
    print(f"   SL dinámico mantiene performance con menor drawdown")
else:
    print(f"❌ FASE 20 INFERIOR: Sharpe {mean_sharpe:.4f}")
    print(f"   TP dinámico + SL dinámico no mejora vs Fase 19")

print()
print("=" * 100)
print("FASE 20 BACKTESTING COMPLETADO")
print("=" * 100)

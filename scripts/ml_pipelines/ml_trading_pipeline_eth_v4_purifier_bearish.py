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
# ML TRADING PIPELINE ETH 1H - V4 PURIFIER BEARISH SPECIALIST
# ============================================================================
# ARQUITECTURA: Especialista Bajista Puro con Filtro de Régimen Estricto
#
# COMPONENTES:
#   1. BLOQUEADOR (Triple Filter):
#      - Price < EMA200 (largo plazo bajista)
#      - EMA50 < EMA200 (cruce bajista medio plazo)
#      - ADX > 25 (tendencia clara, no lateral)
#
#   2. CALCULADOR (XGBoost Features):
#      - Features de contexto (EMA, ATR, ADX)
#      - BB_Upper + Distance to BB_Upper (resistencia)
#      - Double Top / Head & Shoulders
#      - RSI (detección rebotes)
#      - Fibonacci Retracement (niveles de entrada)
#
#   3. MOTOR DE RIESGO (V3.1 Optimizado):
#      - Triple Barrier invertido (Short)
#      - Dynamic SL/TP basado en ATR
#      - Early exits por regime changes
#
# Target: Especialista en mercados SOLO bajistas. Cero trading en alcista/lateral.
# ============================================================================

print("=" * 80)
print("ML TRADING PIPELINE ETH 1H - V4 PURIFIER BEARISH SPECIALIST")
print("Strict Regime Blocker + Advanced Features (Fibonacci, RSI, Resistance)")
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
# 3. FEATURE ENGINEERING - V4 PURIFIER OPTIMIZED
# ============================================================================

print("=" * 80)
print("3. FEATURE ENGINEERING - V4 PURIFIER (Specialized Features)")
print("=" * 80)
print()

close = df['Close'].values.astype(np.float64)
high = df['High'].values.astype(np.float64)
low = df['Low'].values.astype(np.float64)
open_prices = df['Open'].values.astype(np.float64)
volume = df['Volume'].values.astype(np.float64)
close_detrended = df['Close_Detrended'].values.astype(np.float64)
high_detrended = df['High_Detrended'].values.astype(np.float64)
low_detrended = df['Low_Detrended'].values.astype(np.float64)

# === FEATURES DE CONTEXTO (BLOQUEADOR) ===
print("   [1/5] Features de Contexto (Filtro de Régimen)...")

# EMAs - Critical for blocker
df['ema_9'] = talib.EMA(close, timeperiod=9)
df['ema_21'] = talib.EMA(close, timeperiod=21)
df['ema_50'] = talib.EMA(close, timeperiod=50)
df['ema_200'] = talib.EMA(close, timeperiod=200)

# ADX - Critical for blocker
df['adx'] = talib.ADX(high, low, close, timeperiod=14)
df['plus_di'] = talib.PLUS_DI(high, low, close, timeperiod=14)
df['minus_di'] = talib.MINUS_DI(high, low, close, timeperiod=14)

# ATR para TP/SL
df['atr'] = talib.ATR(high, low, close, timeperiod=14)
df['atr_pct'] = (df['atr'] / df['Close']) * 100

# Temporal
df['is_weekend'] = (df.index.dayofweek >= 5).astype(int)
df['volatility_regime'] = pd.qcut(
    df['atr_pct'],
    q=3,
    labels=[0, 1, 2],
    duplicates='drop'
).astype(float).fillna(1.0)

print("      ✓ EMAs, ADX, ATR, Temporal (blocker features)")

# === FEATURES DE RESISTENCIA (CALCULADOR) ===
print("   [2/5] Features de Resistencia (BB_Upper, Double Top)...")

# Bollinger Bands - ENFOCADO EN BB_UPPER
df['bb_upper'], df['bb_middle'], df['bb_lower'] = talib.BBANDS(close_detrended,
                                                                 timeperiod=20,
                                                                 nbdevup=2,
                                                                 nbdevdn=2,
                                                                 matype=0)
df['bb_width'] = ((df['bb_upper'] - df['bb_lower']) / (df['bb_middle'].abs() + 1e-10)) * 100
df['distance_to_bb_upper'] = ((df['bb_upper'] - df['Close']) / (df['Close'].abs() + 1e-10)) * 100

# RSI para detectar rebotes (NUEVO V4)
df['rsi'] = talib.RSI(close_detrended, timeperiod=14)

# Double Top detection
def detect_double_top_v4(df, window=30, tolerance=0.015):
    """Detectar Double Top (patrón bajista de resistencia)"""
    df['double_top'] = 0
    peaks_idx = argrelextrema(df['High'].values, np.greater, order=window//3)[0]

    for i in range(len(peaks_idx) - 1):
        idx1, idx2 = peaks_idx[i], peaks_idx[i+1]
        if idx2 >= len(df) or idx2 - idx1 > window:
            continue
        if abs(df['High'].iloc[idx1] - df['High'].iloc[idx2]) / df['High'].iloc[idx1] < tolerance:
            df.loc[df.index[idx2:min(idx2+window//2, len(df))], 'double_top'] = 1
    return df

# Head and Shoulders detection
def detect_head_and_shoulders_v4(df, window=40, tolerance=0.02):
    """Detectar Head and Shoulders (patrón bajista avanzado)"""
    df['head_and_shoulders'] = 0
    peaks_idx = argrelextrema(df['High'].values, np.greater, order=window//3)[0]

    if len(peaks_idx) >= 3:
        for i in range(len(peaks_idx) - 2):
            left_shoulder = df['High'].iloc[peaks_idx[i]]
            head = df['High'].iloc[peaks_idx[i+1]]
            right_shoulder = df['High'].iloc[peaks_idx[i+2]]

            # Head debe ser máximo
            if head > left_shoulder and head > right_shoulder:
                # Hombros deben ser similares
                if abs(left_shoulder - right_shoulder) / left_shoulder < tolerance:
                    # Marcar período
                    df.loc[df.index[peaks_idx[i+2]:min(peaks_idx[i+2]+window//2, len(df))], 'head_and_shoulders'] = 1
    return df

df = detect_double_top_v4(df)
df = detect_head_and_shoulders_v4(df)

# Support/Resistance
def detect_resistance_v4(df, window=100, tolerance=0.02):
    """Detectar resistencias (crítico para shorts)"""
    df['near_resistance'] = 0
    df['resistance_strength'] = 0.0

    for i in range(window, len(df)):
        current_price = df['Close'].iloc[i]
        window_data = df.iloc[i-window:i]
        resistance_levels = window_data.nlargest(10, 'High')['High'].values

        for resistance in resistance_levels:
            if abs(current_price - resistance) / resistance < tolerance:
                df.loc[df.index[i], 'near_resistance'] = 1
                touches = np.sum(np.abs(window_data['High'].values - resistance) / resistance < tolerance)
                df.loc[df.index[i], 'resistance_strength'] = touches / 10
                break
    return df

df = detect_resistance_v4(df)

print("      ✓ BB_Upper, RSI, Double Top, H&S, Resistance")

# === FEATURES DE FIBONACCI (CALCULADOR) ===
print("   [3/5] Features de Fibonacci Retracement...")

FIBO_LOOKBACK = 100
df['swing_high'] = df['High'].rolling(window=FIBO_LOOKBACK).max()
df['swing_low'] = df['Low'].rolling(window=FIBO_LOOKBACK).min()

df['fibo_0.382'] = df['swing_high'] - (df['swing_high'] - df['swing_low']) * 0.382
df['fibo_0.500'] = df['swing_high'] - (df['swing_high'] - df['swing_low']) * 0.500
df['fibo_0.618'] = df['swing_high'] - (df['swing_high'] - df['swing_low']) * 0.618

df['dist_to_fibo_0.382'] = (df['Close'] - df['fibo_0.382']) / (df['Close'].abs() + 1e-10)
df['dist_to_fibo_0.500'] = (df['Close'] - df['fibo_0.500']) / (df['Close'].abs() + 1e-10)
df['dist_to_fibo_0.618'] = (df['Close'] - df['fibo_0.618']) / (df['Close'].abs() + 1e-10)

df['fibo_range'] = (df['swing_high'] - df['swing_low']) / (df['Close'].abs() + 1e-10)

# Is touching any Fibonacci level
df['is_touching_fibo_level'] = (
    ((df['Close'] - df['fibo_0.382']).abs() / df['Close'] < 0.01) |
    ((df['Close'] - df['fibo_0.500']).abs() / df['Close'] < 0.01) |
    ((df['Close'] - df['fibo_0.618']).abs() / df['Close'] < 0.01)
).astype(int)

print("      ✓ Fibonacci levels (0.382, 0.500, 0.618) + distance + touching")

# === FEATURES COMPUESTAS ===
print("   [4/5] Features Compuestas...")

# MACD invertido para bearish
df['macd'], df['macd_signal'], df['macd_hist'] = talib.MACD(close_detrended,
                                                              fastperiod=12,
                                                              slowperiod=26,
                                                              signalperiod=9)

# Trend features
df['distance_to_ema200'] = ((df['Close'] - df['ema_200']) / (df['ema_200'].abs() + 1e-10)) * 100
df['ema_50_ema_200_gap'] = ((df['ema_50'] - df['ema_200']) / (df['ema_200'].abs() + 1e-10)) * 100

# Momentum
df['momentum_4h'] = df['Close'].pct_change(4) * 100
df['momentum_score'] = (
    df['Close'].pct_change(1).rank(pct=True) * 0.3 +
    df['Close'].pct_change(4).rank(pct=True) * 0.4 +
    df['macd_hist'].rank(pct=True) * 0.3
)

# Candle features
df['candle_body'] = abs(df['Close'] - df['Open'])
df['candle_range'] = df['High'] - df['Low']
df['candle_body_pct'] = (df['candle_body'] / (df['candle_range'] + 1e-10))

# Volume
df['volume_ma_24'] = df['Volume'].rolling(24).mean()
df['volume_ratio'] = df['Volume'] / (df['volume_ma_24'] + 1e-10)

print("      ✓ MACD, Momentum, Candles, Volume")

# === FEATURES AVANZADAS ===
print("   [5/5] Features Avanzadas...")

# Trend consistency
df['trend_strength'] = ((df['ema_9'] - df['ema_200']) / (df['ema_200'].abs() + 1e-10)) * 100
df['trend_consistency'] = df['trend_strength'].rolling(12).std()

# Volatility adjusted momentum
df['momentum_volatility_adjusted'] = (
    df['rsi'] * df['atr_pct'] * df['volume_ratio']
).rank(pct=True)

# Price action
df['close_position'] = ((df['Close'] - df['Low']) / (df['candle_range'] + 1e-10))

print("      ✓ Trend features, Advanced momentum")
print()

# ============================================================================
# 4. TRIPLE BARRIER LABELING (INVERTIDO PARA SHORTS)
# ============================================================================

print("=" * 80)
print("4. TRIPLE BARRIER LABELING (INVERTIDO PARA SHORT)")
print("=" * 80)
print()

TP_ATR_MULTIPLIER = 2.0
SL_ATR_MULTIPLIER = 1.0
N_BARS_FUTURE = 24

close_arr = df['Close'].values
atr_arr = df['atr'].values
n_rows = len(df)

targets = np.full(n_rows - N_BARS_FUTURE, np.nan)
tp_levels = close_arr[:-N_BARS_FUTURE] - (atr_arr[:-N_BARS_FUTURE] * TP_ATR_MULTIPLIER)
sl_levels = close_arr[:-N_BARS_FUTURE] + (atr_arr[:-N_BARS_FUTURE] * SL_ATR_MULTIPLIER)

count_tp = 0
count_sl = 0
count_time = 0

for i in range(len(targets)):
    future_prices = close_arr[i+1:i+N_BARS_FUTURE+1]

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

print(f"   TP Hits: {count_tp}")
print(f"   SL Hits: {count_sl}")
print(f"   Time Barrier: {count_time}")
print()

# ============================================================================
# 5. DATA PREPARATION & TRAIN/TEST SPLIT
# ============================================================================

print("=" * 80)
print("5. DATA PREPARATION & MODELING")
print("=" * 80)
print()

df_clean = df[df['target'] != 0].copy()

feature_cols = [col for col in df_clean.columns if col not in [
    'timestamp', 'Open', 'High', 'Low', 'Close', 'Volume',
    'SMA_200', 'Close_Detrended', 'High_Detrended', 'Low_Detrended',
    'atr', 'target', 'funding_rate', 'swing_high', 'swing_low',
    'fibo_0.382', 'fibo_0.500', 'fibo_0.618'
]]

X_full = df_clean[feature_cols].copy()
X_full = X_full.fillna(X_full.mean())
y = df_clean['target'].copy().map({1: 1, -1: 0})

print(f"Total features: {len(feature_cols)}")
print(f"Total samples: {len(X_full)}")
print()

# ============================================================================
# 6. 5-FOLD CROSS-VALIDATION
# ============================================================================

print("=" * 80)
print("6. CROSS-VALIDATION (5-FOLD TIME SERIES)")
print("=" * 80)
print()

tscv = TimeSeriesSplit(n_splits=5)
fold_results = []

for fold_idx, (train_idx, test_idx) in enumerate(tscv.split(X_full), 1):
    print(f"\n   [FOLD {fold_idx}/5]")

    X_train = X_full.iloc[train_idx]
    X_test = X_full.iloc[test_idx]
    y_train = y.iloc[train_idx]
    y_test = y.iloc[test_idx]

    # Feature selection
    selector = SelectKBest(score_func=f_classif, k=min(30, len(feature_cols)))
    X_train_selected = selector.fit_transform(X_train, y_train)
    X_test_selected = selector.transform(X_test)

    # XGBoost
    ratio = (y_train == 0).sum() / (y_train == 1).sum()

    model = xgb.XGBClassifier(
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
        scale_pos_weight=ratio,
        verbosity=0
    )

    model.fit(X_train_selected, y_train)
    y_pred_fold = model.predict(X_test_selected)

    # === V4 PURIFIER BLOCKER (STRICT REGIME FILTER) ===
    print(f"      Applying V4 Purifier Blocker...")

    adx_test = X_test.loc[:, 'adx'].values
    ema50_test = X_test.loc[:, 'ema_50'].values
    ema200_test = X_test.loc[:, 'ema_200'].values
    close_test = df.loc[df_clean.iloc[test_idx].index, 'Close'].values

    # V4 BLOCKER: ALL THREE CONDITIONS MUST BE TRUE
    # 1. Price < EMA200
    # 2. EMA50 < EMA200
    # 3. ADX > 25
    blocker_mask = (close_test < ema200_test) & \
                   (ema50_test < ema200_test) & \
                   (adx_test > 25)

    y_pred_filtered = y_pred_fold.copy()
    y_pred_filtered[~blocker_mask & (y_pred_fold == 1)] = 0

    entries_blocked = np.sum(~blocker_mask & (y_pred_fold == 1))
    entries_kept = np.sum(y_pred_filtered == 1)

    print(f"      Entries blocked by blocker: {entries_blocked}")
    print(f"      Entries kept: {entries_kept}")
    print(f"      Blocker efficiency: {blocker_mask.sum()}/{len(blocker_mask)} ({blocker_mask.sum()/len(blocker_mask)*100:.1f}%)")

    # === BACKTESTING ===
    print(f"      Backtesting...")

    test_indices_original = df_clean.iloc[test_idx].index
    df_test_fold = df.loc[test_indices_original].copy()
    df_test_fold['signal'] = y_pred_filtered

    entries_series = pd.Series(y_pred_filtered == 1, index=df_test_fold.index)

    trades_df = apply_dynamic_sltp_to_signals(
        df=df_test_fold,
        entries=entries_series,
        position_type='SHORT',
        initial_sl_mult=1.5,    # V3.1 params
        trail_mult=1.2,
        lateral_tp=1.2,
        moderate_tp=1.8,
        strong_tp=2.5,
        adx_drop_threshold=10,
        rsi_overbought=35
    )

    # Metrics
    if len(trades_df) > 0:
        pnl_pcts = trades_df['pnl_pct'].values / 100
        winning = len([p for p in pnl_pcts if p > 0])
        losing = len([p for p in pnl_pcts if p < 0])
        win_rate = (winning / len(pnl_pcts)) * 100 if len(pnl_pcts) > 0 else 0

        if len(pnl_pcts) > 1:
            sharpe = np.mean(pnl_pcts) / (np.std(pnl_pcts) + 1e-10) * np.sqrt(365 * 24)
        else:
            sharpe = 0

        gross_profit = sum([p for p in pnl_pcts if p > 0])
        gross_loss = abs(sum([p for p in pnl_pcts if p < 0]))
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else np.inf

        return_pct = np.sum(pnl_pcts) * 100

        fold_results.append({
            'fold': fold_idx,
            'trades': len(trades_df),
            'win_rate': win_rate,
            'sharpe': sharpe,
            'return': return_pct,
            'profit_factor': profit_factor,
            'blocker_efficiency': blocker_mask.sum() / len(blocker_mask) * 100
        })

        print(f"      Trades: {len(trades_df)} | Win Rate: {win_rate:.1f}% | Sharpe: {sharpe:.4f} | Return: {return_pct:+.2f}%")
    else:
        print(f"      NO TRADES EXECUTED")

print()
print("=" * 80)
print("FOLD RESULTS SUMMARY")
print("=" * 80)
print()

if fold_results:
    results_df = pd.DataFrame(fold_results)
    print(results_df.to_string(index=False))
    print()

    print(f"CONSOLIDATED (5-FOLD):")
    print(f"├─ Avg Trades: {results_df['trades'].mean():.0f}")
    print(f"├─ Avg Win Rate: {results_df['win_rate'].mean():.1f}%")
    print(f"├─ Avg Sharpe: {results_df['sharpe'].mean():.4f}")
    print(f"├─ Avg Return: {results_df['return'].mean():+.2f}%")
    print(f"├─ Avg Profit Factor: {results_df['profit_factor'].mean():.4f}")
    print(f"└─ Avg Blocker Efficiency: {results_df['blocker_efficiency'].mean():.1f}%")
else:
    print("NO TRADES IN ANY FOLD")

print()
print("=" * 80)
print("✅ V4 PURIFIER BACKTEST COMPLETE")
print("=" * 80)

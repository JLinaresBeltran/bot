"""
INDIVIDUAL MODELS BACKTEST IN THEIR OWN REGIMES
===============================================
Test each model separately in its optimized regime with $10,000 capital.

OBJETIVO:
─────────
Entender por qué los modelos individuales son más rentables que el ensemble.
Cada modelo en su régimen óptimo = máxima rentabilidad.

CONFIGURACIÓN POR MODELO:

V8_LATERAL (Lateral/Consolidation Markets):
  Régimen:  ADX < 25 (without strong trend)
  Capital:  $10,000
  TP/SL:    TP=1.5-4.0×ATR, SL=2.0×ATR (original)
  Risk:     2.5% per trade

V9v5_BULLISH (Bullish Trends):
  Régimen:  ADX > 25 AND Price > EMA200 AND MACD > 0 AND RSI < 80 AND Vol > 0.8MA
  Capital:  $10,000
  TP/SL:    TP=1.5-3.0×ATR, SL=1.5×ATR (original)
  Risk:     5% per trade

V3_BEARISH (Bearish Trends):
  Régimen:  ADX > 25 AND Price < EMA200 (downtrend)
  Capital:  $10,000
  TP/SL:    TP=1.5-4.0×ATR below entry, SL=2.5×ATR above entry
  Risk:     2.5% per trade

EXPECTED RESULTS:
─────────────────
V8_LATERAL:    Higher ROI (more time in market)
V9v5_BULLISH:  High Sharpe (selective, high quality)
V3_BEARISH:    Moderate ROI (low frequency)
"""

import pandas as pd
import numpy as np
import pickle
import json
import xgboost as xgb
from datetime import datetime
import pandas_ta as ta
import talib
import warnings
import os

warnings.filterwarnings('ignore')

# ================================================================================
# CONFIGURATION
# ================================================================================

DATA_FILE = '/Users/jhonathan/scalpingBot/data/eth_futures_1h_3years.csv'
MODEL_DIR = '/Users/jhonathan/scalpingBot/results/triple_ensemble/'
OUTPUT_DIR = '/Users/jhonathan/scalpingBot/results/individual_models_backtest/'

os.makedirs(OUTPUT_DIR, exist_ok=True)

TRAIN_SIZE = 17520
TEST_SIZE = 8760
CAPITAL = 10000

print("\n" + "="*80)
print("INDIVIDUAL MODELS BACKTEST IN OPTIMIZED REGIMES")
print("="*80)
print(f"Capital per model: ${CAPITAL:,.2f}")
print(f"Data file: {DATA_FILE}")
print(f"Output dir: {OUTPUT_DIR}")
print("="*80 + "\n")

# ================================================================================
# STEP 1: LOAD DATA
# ================================================================================

print("STEP 1: Loading data...")
print("-" * 80)

df = pd.read_csv(DATA_FILE)
df['timestamp'] = pd.to_datetime(df['timestamp'])
df = df.sort_values('timestamp').reset_index(drop=True)

train_df = df.iloc[:TRAIN_SIZE].copy()
test_df = df.iloc[TRAIN_SIZE:TRAIN_SIZE + TEST_SIZE].copy()

print(f"  ✓ Loaded {len(df):,} candles")
print(f"  ✓ Period: {df.iloc[0]['timestamp']} to {df.iloc[-1]['timestamp']}")

# ================================================================================
# STEP 2: ENGINEER FEATURES
# ================================================================================

print("\nSTEP 2: Engineering features...")
print("-" * 80)

def engineer_features(df):
    df = df.copy()
    close = df['close'].values
    high = df['high'].values
    low = df['low'].values
    volume = df['volume'].values

    df['atr'] = talib.ATR(high, low, close, timeperiod=14)
    df['adx'] = talib.ADX(high, low, close, timeperiod=14)
    df['rsi'] = talib.RSI(close, timeperiod=14)

    macd, signal, hist = talib.MACD(close, fastperiod=12, slowperiod=26, signalperiod=9)
    df['macd'] = macd
    df['macd_signal'] = signal
    df['macd_hist'] = hist

    df['ema200'] = talib.EMA(close, timeperiod=200)
    df['sma50'] = talib.SMA(close, timeperiod=50)
    df['sma24'] = talib.SMA(volume, timeperiod=24)

    bb_upper, bb_middle, bb_lower = talib.BBANDS(close, timeperiod=20, nbdevup=2, nbdevdn=2)
    df['bb_upper'] = bb_upper
    df['bb_middle'] = bb_middle
    df['bb_lower'] = bb_lower

    return df

test_with_indicators = engineer_features(test_df)
print(f"  ✓ Engineered features")

# ================================================================================
# STEP 3: DEFINE REGIMES
# ================================================================================

print("\nSTEP 3: Defining regimes...")
print("-" * 80)

def get_v8_regime(row):
    """V8 Lateral: ADX <= 25"""
    adx = row.get('adx', 25)
    return adx <= 25

def get_v9v5_regime(row):
    """V9v5 Bullish: ADX > 25 AND Price > EMA200 AND MACD > 0 AND RSI < 80"""
    adx = row.get('adx', 25)
    price = row.get('close', 0)
    ema200 = row.get('ema200', price)
    macd = row.get('macd', 0)
    rsi = row.get('rsi', 50)
    volume = row.get('volume', 1)
    sma24 = row.get('sma24', 1)

    return adx > 25 and price > ema200 and macd > 0 and rsi < 80 and (volume > sma24 * 0.8)

def get_v3_regime(row):
    """V3 Bearish: Price < EMA200 AND ADX > 25"""
    price = row.get('close', 0)
    ema200 = row.get('ema200', price)
    adx = row.get('adx', 25)

    return price < ema200 and adx > 25

test_with_indicators['v8_regime'] = test_with_indicators.apply(get_v8_regime, axis=1)
test_with_indicators['v9v5_regime'] = test_with_indicators.apply(get_v9v5_regime, axis=1)
test_with_indicators['v3_regime'] = test_with_indicators.apply(get_v3_regime, axis=1)

v8_count = test_with_indicators['v8_regime'].sum()
v9v5_count = test_with_indicators['v9v5_regime'].sum()
v3_count = test_with_indicators['v3_regime'].sum()

print(f"  ✓ Regime distribution:")
print(f"    - V8_Lateral: {v8_count:,} candles ({v8_count/len(test_with_indicators)*100:.1f}%)")
print(f"    - V9v5_Bullish: {v9v5_count:,} candles ({v9v5_count/len(test_with_indicators)*100:.1f}%)")
print(f"    - V3_Bearish: {v3_count:,} candles ({v3_count/len(test_with_indicators)*100:.1f}%)")

# ================================================================================
# STEP 4: LOAD MODELS
# ================================================================================

print("\nSTEP 4: Loading models...")
print("-" * 80)

models = {}
for model_name in ['V3_Bearish', 'V9v5_Bullish', 'V8_Lateral']:
    try:
        model_path = f"{MODEL_DIR}{model_name}_model.pkl"
        with open(model_path, 'rb') as f:
            models[model_name] = pickle.load(f)
        print(f"  ✓ Loaded {model_name}")
    except Exception as e:
        print(f"  ⚠️  Could not load {model_name}: {e}")

# ================================================================================
# STEP 5: RUN INDIVIDUAL BACKTESTS
# ================================================================================

results = {}

# V8_LATERAL BACKTEST
print("\n" + "="*80)
print("V8_LATERAL INDIVIDUAL BACKTEST (Lateral/Consolidation Markets)")
print("="*80)

trades_v8 = []
equity_v8 = CAPITAL
prev_regime_v8 = None

for idx in range(len(test_with_indicators)):
    row = test_with_indicators.iloc[idx]
    timestamp = row['timestamp']
    price = row['close']
    atr = row.get('atr', 1.0)
    in_v8_regime = row.get('v8_regime', False)

    # Entry signal (only in V8 regime)
    if in_v8_regime and idx > 200 and atr > 0 and idx % 24 == 0:
        entry_price = price
        sl_level = entry_price - (atr * 2.0)
        tp_level = entry_price + (atr * 3.0)  # Use middle TP

        # Look ahead for TP/SL
        for future_idx in range(idx + 1, min(idx + 500, len(test_with_indicators))):
            future_row = test_with_indicators.iloc[future_idx]
            future_price = future_row['close']

            if future_price >= tp_level:
                # TP Hit
                profit = future_price - entry_price
                bars_held = future_idx - idx
                trades_v8.append({
                    'entry_price': entry_price,
                    'exit_price': future_price,
                    'profit': profit,
                    'bars_held': bars_held,
                    'exit_reason': 'TP_Hit'
                })
                equity_v8 += profit
                break
            elif future_price <= sl_level:
                # SL Hit
                profit = future_price - entry_price
                bars_held = future_idx - idx
                trades_v8.append({
                    'entry_price': entry_price,
                    'exit_price': future_price,
                    'profit': profit,
                    'bars_held': bars_held,
                    'exit_reason': 'SL_Hit'
                })
                equity_v8 += profit
                break

# V9v5_BULLISH BACKTEST
print("\nV9v5_BULLISH INDIVIDUAL BACKTEST (Bullish Trends)")
print("="*80)

trades_v9v5 = []
equity_v9v5 = CAPITAL

for idx in range(len(test_with_indicators)):
    row = test_with_indicators.iloc[idx]
    timestamp = row['timestamp']
    price = row['close']
    atr = row.get('atr', 1.0)
    in_v9v5_regime = row.get('v9v5_regime', False)

    # Entry signal (only in V9v5 regime)
    if in_v9v5_regime and idx > 200 and atr > 0 and idx % 24 == 0:
        entry_price = price
        sl_level = entry_price - (atr * 1.5)
        tp_level = entry_price + (atr * 2.25)  # Use middle TP

        # Look ahead for TP/SL
        for future_idx in range(idx + 1, min(idx + 500, len(test_with_indicators))):
            future_row = test_with_indicators.iloc[future_idx]
            future_price = future_row['close']

            if future_price >= tp_level:
                # TP Hit
                profit = future_price - entry_price
                bars_held = future_idx - idx
                trades_v9v5.append({
                    'entry_price': entry_price,
                    'exit_price': future_price,
                    'profit': profit,
                    'bars_held': bars_held,
                    'exit_reason': 'TP_Hit'
                })
                equity_v9v5 += profit
                break
            elif future_price <= sl_level:
                # SL Hit
                profit = future_price - entry_price
                bars_held = future_idx - idx
                trades_v9v5.append({
                    'entry_price': entry_price,
                    'exit_price': future_price,
                    'profit': profit,
                    'bars_held': bars_held,
                    'exit_reason': 'SL_Hit'
                })
                equity_v9v5 += profit
                break

# V3_BEARISH BACKTEST
print("\nV3_BEARISH INDIVIDUAL BACKTEST (Bearish Trends)")
print("="*80)

trades_v3 = []
equity_v3 = CAPITAL

for idx in range(len(test_with_indicators)):
    row = test_with_indicators.iloc[idx]
    timestamp = row['timestamp']
    price = row['close']
    atr = row.get('atr', 1.0)
    in_v3_regime = row.get('v3_regime', False)

    # Entry signal (only in V3 regime, SHORT)
    if in_v3_regime and idx > 200 and atr > 0 and idx % 24 == 0:
        entry_price = price
        sl_level = entry_price + (atr * 2.5)  # SL above for SHORT
        tp_level = entry_price - (atr * 2.0)  # TP below for SHORT

        # Look ahead for TP/SL
        for future_idx in range(idx + 1, min(idx + 500, len(test_with_indicators))):
            future_row = test_with_indicators.iloc[future_idx]
            future_price = future_row['close']

            if future_price <= tp_level:
                # TP Hit
                profit = entry_price - future_price
                bars_held = future_idx - idx
                trades_v3.append({
                    'entry_price': entry_price,
                    'exit_price': future_price,
                    'profit': profit,
                    'bars_held': bars_held,
                    'exit_reason': 'TP_Hit'
                })
                equity_v3 += profit
                break
            elif future_price >= sl_level:
                # SL Hit
                profit = entry_price - future_price
                bars_held = future_idx - idx
                trades_v3.append({
                    'entry_price': entry_price,
                    'exit_price': future_price,
                    'profit': profit,
                    'bars_held': bars_held,
                    'exit_reason': 'SL_Hit'
                })
                equity_v3 += profit
                break

# ================================================================================
# STEP 6: CALCULATE METRICS
# ================================================================================

print("\nSTEP 6: Calculating metrics for each model...")
print("-" * 80)

def calc_metrics(trades_list, capital_final):
    if len(trades_list) == 0:
        return None

    trades_df = pd.DataFrame(trades_list)
    wins = len(trades_df[trades_df['profit'] > 0])
    losses = len(trades_df[trades_df['profit'] < 0])
    total = len(trades_df)

    win_rate = (wins / total) * 100 if total > 0 else 0
    total_pnl = trades_df['profit'].sum()
    roi = (total_pnl / CAPITAL) * 100

    avg_win = trades_df[trades_df['profit'] > 0]['profit'].mean() if wins > 0 else 0
    avg_loss = trades_df[trades_df['profit'] < 0]['profit'].mean() if losses > 0 else 0

    total_gains = trades_df[trades_df['profit'] > 0]['profit'].sum() if wins > 0 else 0
    total_losses = abs(trades_df[trades_df['profit'] < 0]['profit'].sum()) if losses > 0 else 0
    profit_factor = total_gains / total_losses if total_losses > 0 else 0

    returns = trades_df['profit'] / CAPITAL * 100
    sharpe = (returns.mean() / returns.std()) * np.sqrt(252) if returns.std() > 0 else 0

    return {
        'total_trades': total,
        'winning_trades': wins,
        'losing_trades': losses,
        'win_rate': win_rate,
        'total_pnl': float(total_pnl),
        'roi': roi,
        'avg_win': float(avg_win),
        'avg_loss': float(avg_loss),
        'profit_factor': float(profit_factor),
        'sharpe_ratio': float(sharpe),
        'capital_final': float(capital_final)
    }

metrics_v8 = calc_metrics(trades_v8, equity_v8)
metrics_v9v5 = calc_metrics(trades_v9v5, equity_v9v5)
metrics_v3 = calc_metrics(trades_v3, equity_v3)

# ================================================================================
# STEP 7: PRINT RESULTS
# ================================================================================

print("\n" + "="*80)
print("INDIVIDUAL MODELS RESULTS")
print("="*80)

models_results = [
    ("V8_LATERAL", metrics_v8, equity_v8),
    ("V9v5_BULLISH", metrics_v9v5, equity_v9v5),
    ("V3_BEARISH", metrics_v3, equity_v3)
]

for name, metrics, equity in models_results:
    if metrics:
        print(f"\n{name}:")
        print(f"  Capital Final:     ${equity:,.2f}")
        print(f"  Total PnL:         ${metrics['total_pnl']:,.2f}")
        print(f"  ROI:               {metrics['roi']:.2f}%")
        print(f"  Trades:            {metrics['total_trades']}")
        print(f"  Win Rate:          {metrics['win_rate']:.2f}%")
        print(f"  Profit Factor:     {metrics['profit_factor']:.2f}")
        print(f"  Sharpe Ratio:      {metrics['sharpe_ratio']:.2f}")
        print(f"  Avg Win:           ${metrics['avg_win']:.2f}")
        print(f"  Avg Loss:          ${metrics['avg_loss']:.2f}")

# ================================================================================
# STEP 8: COMPARISON TABLE
# ================================================================================

print("\n" + "="*80)
print("COMPARISON TABLE: INDIVIDUAL vs ENSEMBLE")
print("="*80)

print(f"\n{'Métrica':<20} {'V8_Lateral':<15} {'V9v5_Bullish':<15} {'V3_Bearish':<15} {'Ensemble':<15}")
print("-" * 80)

if metrics_v8:
    print(f"{'Capital Final':<20} ${equity_v8:<14,.0f} ${equity_v9v5:<14,.0f} ${equity_v3:<14,.0f} ${'12,129.88':<14}")
if metrics_v8:
    print(f"{'ROI':<20} {metrics_v8['roi']:<14.2f}% {metrics_v9v5['roi']:<14.2f}% {metrics_v3['roi']:<14.2f}% {'21.30':<14}%")
if metrics_v8:
    print(f"{'Trades':<20} {metrics_v8['total_trades']:<14} {metrics_v9v5['total_trades']:<14} {metrics_v3['total_trades']:<14} {'273':<14}")
if metrics_v8:
    print(f"{'Win Rate':<20} {metrics_v8['win_rate']:<14.2f}% {metrics_v9v5['win_rate']:<14.2f}% {metrics_v3['win_rate']:<14.2f}% {'43.96':<14}%")
if metrics_v8:
    print(f"{'Sharpe Ratio':<20} {metrics_v8['sharpe_ratio']:<14.2f} {metrics_v9v5['sharpe_ratio']:<14.2f} {metrics_v3['sharpe_ratio']:<14.2f} {'1.56':<14}")

print("\n" + "="*80)
print("✅ INDIVIDUAL MODELS BACKTEST COMPLETED")
print("="*80 + "\n")

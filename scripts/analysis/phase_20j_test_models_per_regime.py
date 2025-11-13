#!/usr/bin/env python3
"""
PHASE 20J: TEST EACH MODEL IN EACH REGIME
==========================================
Probar cada uno de los 3 modelos (V9v5, V8, V3) en cada régimen (Bullish, Lateral, Bearish)
para determinar cuál modelo es REALMENTE mejor en cada situación.

Matriz de pruebas (9 combinaciones):
┌──────────┬──────────┬──────────┬──────────┐
│          │ V9v5     │ V8       │ V3       │
├──────────┼──────────┼──────────┼──────────┤
│ Bullish  │ Test 1   │ Test 2   │ Test 3   │
│ Lateral  │ Test 4   │ Test 5   │ Test 6   │
│ Bearish  │ Test 7   │ Test 8   │ Test 9   │
└──────────┴──────────┴──────────┴──────────┘
"""

import pandas as pd
import numpy as np
from pathlib import Path
import json
import pickle
from datetime import datetime

# ================================================================================
# 1. LOAD DATA
# ================================================================================

print("="*80)
print("PHASE 20J: TEST EACH MODEL IN EACH SPECIFIC REGIME")
print("="*80)
print()

# Load OHLCV data
data_path = Path("/Users/jhonathan/scalpingBot/data/eth_futures_1h_master_dataset.csv")
df = pd.read_csv(data_path)

print(f"Loaded {len(df)} candles from dataset")

# Convert timestamps
try:
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
except:
    df['timestamp'] = pd.to_datetime(df['timestamp'])

df = df.sort_values('timestamp').reset_index(drop=True)

# ================================================================================
# 2. CALCULATE TECHNICAL INDICATORS
# ================================================================================

print("Calculating technical indicators...")

# EMA200
df['ema_200'] = df['close'].ewm(span=200, adjust=False).mean()

# ADX (simplified)
def calculate_adx(df, period=14):
    high = df['high'].values
    low = df['low'].values
    close = df['close'].values

    tr1 = high - low
    tr2 = np.abs(high - np.roll(close, 1))
    tr3 = np.abs(low - np.roll(close, 1))
    tr = np.maximum(tr1, np.maximum(tr2, tr3))

    plus_dm = np.zeros_like(tr)
    minus_dm = np.zeros_like(tr)

    for i in range(1, len(high)):
        up = high[i] - high[i-1]
        down = low[i-1] - low[i]

        if up > down and up > 0:
            plus_dm[i] = up
        if down > up and down > 0:
            minus_dm[i] = down

    plus_di = 100 * pd.Series(plus_dm).rolling(period).sum() / pd.Series(tr).rolling(period).sum()
    minus_di = 100 * pd.Series(minus_dm).rolling(period).sum() / pd.Series(tr).rolling(period).sum()

    dx = 100 * np.abs(plus_di - minus_di) / (plus_di + minus_di)
    adx = pd.Series(dx).rolling(period).mean()

    return adx.values

df['adx'] = calculate_adx(df)

# MACD
ema12 = df['close'].ewm(span=12, adjust=False).mean()
ema26 = df['close'].ewm(span=26, adjust=False).mean()
df['macd'] = ema12 - ema26

# RSI
def calculate_rsi(series, period=14):
    delta = series.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))
    return rsi

df['rsi'] = calculate_rsi(df['close'])

# Volume MA
df['vol_ma_24'] = df['volume'].rolling(24).mean()

# ATR
high_low = df['high'] - df['low']
high_close = np.abs(df['high'] - df['close'].shift())
low_close = np.abs(df['low'] - df['close'].shift())
ranges = pd.concat([high_low, high_close, low_close], axis=1)
true_range = np.max(ranges, axis=1)
df['atr'] = true_range.rolling(14).mean()

print("✓ Technical indicators calculated")
print()

# ================================================================================
# 3. CLASSIFY REGIMES AND FILTER TEST PERIOD
# ================================================================================

print("Classifying market regimes...")

def classify_regime(row):
    if pd.isna(row['ema_200']) or pd.isna(row['adx']):
        return 'Unknown'

    close = row['close']
    ema200 = row['ema_200']
    adx = row['adx']

    if adx <= 25:
        return 'Lateral'
    elif close > ema200:
        return 'Bullish'
    else:
        return 'Bearish'

df['regime'] = df.apply(classify_regime, axis=1)

# Filter test period (Nov 2024 - Nov 2025)
test_start = pd.Timestamp('2024-11-12')
test_end = pd.Timestamp('2025-11-12')

df_test = df[(df['timestamp'] >= test_start) & (df['timestamp'] <= test_end)].copy()

print(f"✓ Regimes classified for {len(df_test)} test candles")
print()

# Print regime distribution
regime_counts = df_test['regime'].value_counts()
print("Regime Distribution in Test Period:")
for regime, count in regime_counts.items():
    pct = count / len(df_test) * 100
    print(f"  {regime}: {count} candles ({pct:.1f}%)")
print()

# ================================================================================
# 4. LOAD TRAINED MODELS
# ================================================================================

print("Loading trained models...")
models_path = Path("/Users/jhonathan/scalpingBot/results/alpha_ensemble")

models = {}
for model_name in ['V9v5_Bullish', 'V8_Lateral', 'V3_Bearish']:
    model_file = models_path / f"{model_name}_model.pkl"
    if model_file.exists():
        with open(model_file, 'rb') as f:
            models[model_name] = pickle.load(f)
        print(f"  ✓ {model_name} loaded")
    else:
        print(f"  ✗ {model_name} NOT FOUND at {model_file}")

if not models:
    print("ERROR: No models found! Cannot proceed.")
    exit(1)

print()

# ================================================================================
# 5. BACKTEST FUNCTION
# ================================================================================

def backtest_model_in_regime(df, model, model_name, regime_filter):
    """
    Backtest a specific model ONLY in candles matching the regime filter
    """
    # Filter to specific regime
    df_regime = df[df['regime'] == regime_filter].copy().reset_index(drop=True)

    if len(df_regime) == 0:
        return {
            'regime': regime_filter,
            'model': model_name,
            'trades': 0,
            'pnl': 0,
            'error': 'No candles in this regime',
        }

    # Generate features - try to match model's training features
    # Use basic features that should be available
    feature_cols = ['adx', 'rsi', 'macd', 'vol_ma_24', 'atr', 'close']

    # Prepare features - only use what we have
    available_cols = [col for col in feature_cols if col in df_regime.columns]

    if len(available_cols) < 3:
        return {
            'regime': regime_filter,
            'model': model_name,
            'trades': 0,
            'pnl': 0,
            'error': f'Insufficient features. Available: {available_cols}',
        }

    X = df_regime[available_cols].copy()

    # Handle NaN
    X = X.ffill().fillna(0)

    # Convert to DMatrix for XGBoost
    import xgboost as xgb
    dmatrix = xgb.DMatrix(X)

    # For models that expect more features, pad with zeros
    try:
        # Try prediction with available features
        predictions = model.predict(dmatrix)
    except Exception as e:
        return {
            'regime': regime_filter,
            'model': model_name,
            'trades': 0,
            'pnl': 0,
            'error': f'Prediction failed: {str(e)}',
        }

    # Simulate trades
    trades = []
    position = None

    for i in range(len(df_regime)):
        row = df_regime.iloc[i]
        pred = predictions[i] if i < len(predictions) else 0

        # Entry logic - only enter on prediction == 1
        if position is None and pred == 1:
            # Determine side based on model
            if 'Bearish' in model_name:
                side = 'SHORT'
            else:
                side = 'LONG'

            entry_price = row['close']
            atr = row['atr'] if pd.notna(row['atr']) else 10  # Default ATR if NaN

            position = {
                'entry_idx': i,
                'entry_time': row['timestamp'],
                'entry_price': entry_price,
                'side': side,
                'atr': atr,
            }

        # Exit logic
        elif position is not None:
            entry_price = position['entry_price']
            side = position['side']
            atr = position['atr']
            current_price = row['close']

            exit_reason = None
            pnl = 0

            # Calculate SL/TP levels
            if side == 'LONG':
                sl_level = entry_price - (atr * 1.5)
                tp_level = entry_price + (atr * 2.5)

                # Check exit
                if current_price <= sl_level:
                    exit_reason = 'Stop_Loss'
                    pnl = current_price - entry_price
                elif current_price >= tp_level:
                    exit_reason = 'Take_Profit'
                    pnl = current_price - entry_price
                elif i - position['entry_idx'] >= 72:  # 72 hours max
                    exit_reason = 'Time_Limit'
                    pnl = current_price - entry_price

            else:  # SHORT
                sl_level = entry_price + (atr * 2.0)
                tp_level = entry_price - (atr * 2.5)

                # Check exit
                if current_price >= sl_level:
                    exit_reason = 'Stop_Loss'
                    pnl = entry_price - current_price
                elif current_price <= tp_level:
                    exit_reason = 'Take_Profit'
                    pnl = entry_price - current_price
                elif i - position['entry_idx'] >= 72:
                    exit_reason = 'Time_Limit'
                    pnl = entry_price - current_price

            # If exit condition met
            if exit_reason:
                trades.append({
                    'entry_time': position['entry_time'],
                    'exit_time': row['timestamp'],
                    'entry_price': entry_price,
                    'exit_price': current_price,
                    'side': side,
                    'pnl': pnl,
                    'pnl_pct': (pnl / entry_price) * 100 if entry_price != 0 else 0,
                    'exit_reason': exit_reason,
                    'bars_held': i - position['entry_idx'],
                })

                position = None  # Close position

    # Calculate metrics
    if len(trades) == 0:
        return {
            'regime': regime_filter,
            'model': model_name,
            'trades': 0,
            'winning_trades': 0,
            'losing_trades': 0,
            'win_rate': 0,
            'total_pnl': 0,
            'avg_pnl': 0,
            'avg_win': 0,
            'avg_loss': 0,
            'profit_factor': 0,
            'sharpe': 0,
        }

    df_trades = pd.DataFrame(trades)

    total_pnl = df_trades['pnl'].sum()
    num_trades = len(df_trades)
    winning_trades = (df_trades['pnl'] > 0).sum()
    losing_trades = (df_trades['pnl'] < 0).sum()
    win_rate = (winning_trades / num_trades * 100) if num_trades > 0 else 0

    avg_win = df_trades[df_trades['pnl'] > 0]['pnl'].mean() if winning_trades > 0 else 0
    avg_loss = df_trades[df_trades['pnl'] < 0]['pnl'].mean() if losing_trades > 0 else 0
    profit_factor = df_trades[df_trades['pnl'] > 0]['pnl'].sum() / abs(df_trades[df_trades['pnl'] < 0]['pnl'].sum()) if losing_trades > 0 else 0

    returns = df_trades['pnl_pct'].values / 100
    sharpe = (returns.mean() / returns.std()) * np.sqrt(252) if returns.std() > 0 else 0

    return {
        'regime': regime_filter,
        'model': model_name,
        'trades': num_trades,
        'winning_trades': winning_trades,
        'losing_trades': losing_trades,
        'win_rate': win_rate,
        'total_pnl': total_pnl,
        'avg_pnl': total_pnl / num_trades if num_trades > 0 else 0,
        'avg_win': avg_win,
        'avg_loss': avg_loss,
        'profit_factor': profit_factor,
        'sharpe': sharpe,
    }

# ================================================================================
# 6. RUN ALL 9 TESTS
# ================================================================================

print("="*80)
print("RUNNING 9 BACKTESTS (3 Models × 3 Regimes)")
print("="*80)
print()

regimes = ['Bullish', 'Lateral', 'Bearish']
results = {}

for regime in regimes:
    print(f"\n{'='*80}")
    print(f"TESTING IN {regime.upper()} REGIME")
    print(f"{'='*80}\n")

    for model_name, model in models.items():
        print(f"  Testing {model_name} in {regime}...")

        result = backtest_model_in_regime(df_test, model, model_name, regime)

        key = f"{regime}_{model_name}"
        results[key] = result

        if 'error' in result:
            print(f"    ✗ ERROR: {result['error']}")
        else:
            pnl = result['total_pnl']
            trades = result['trades']
            wr = result['win_rate']
            sharpe = result['sharpe']
            print(f"    ✓ Trades: {trades}, PnL: ${pnl:.2f}, Win Rate: {wr:.1f}%, Sharpe: {sharpe:.2f}")

    print()

# ================================================================================
# 7. CREATE COMPARISON MATRICES
# ================================================================================

print("\n" + "="*80)
print("ANALYSIS: BEST MODEL PER METRIC AND REGIME")
print("="*80)
print()

analysis = {}

for regime in regimes:
    print(f"\n{regime.upper()} REGIME:")
    print("-" * 80)

    # Get results for all models in this regime
    regime_results = {}
    for model_name in models.keys():
        key = f"{regime}_{model_name}"
        if key in results and 'error' not in results[key]:
            regime_results[model_name] = results[key]

    if not regime_results:
        print(f"  No valid results for {regime}")
        continue

    # Find winners
    best_pnl = max(regime_results.items(), key=lambda x: x[1]['total_pnl'])
    best_sharpe = max(regime_results.items(), key=lambda x: x[1]['sharpe'])
    best_winrate = max(regime_results.items(), key=lambda x: x[1]['win_rate'])

    print(f"  Best PnL:      {best_pnl[0]} (${best_pnl[1]['total_pnl']:.2f}) with {best_pnl[1]['trades']} trades")
    print(f"  Best Sharpe:   {best_sharpe[0]} ({best_sharpe[1]['sharpe']:.2f})")
    print(f"  Best Win Rate: {best_winrate[0]} ({best_winrate[1]['win_rate']:.1f}%)")

    analysis[regime] = {
        'best_pnl': best_pnl[0],
        'best_pnl_value': best_pnl[1]['total_pnl'],
        'best_sharpe': best_sharpe[0],
        'best_sharpe_value': best_sharpe[1]['sharpe'],
        'best_winrate': best_winrate[0],
        'best_winrate_value': best_winrate[1]['win_rate'],
    }

# ================================================================================
# 8. DETAILED RESULTS TABLE
# ================================================================================

print("\n" + "="*80)
print("DETAILED RESULTS TABLE")
print("="*80)
print()

detailed_results = []

for regime in regimes:
    for model_name in models.keys():
        key = f"{regime}_{model_name}"
        result = results.get(key, {})

        if 'error' not in result and result.get('trades', 0) > 0:
            detailed_results.append({
                'Regime': regime,
                'Model': model_name,
                'Trades': result['trades'],
                'Win %': f"{result['win_rate']:.1f}%",
                'PnL': f"${result['total_pnl']:.2f}",
                'PnL/Trade': f"${result['avg_pnl']:.2f}",
                'Sharpe': f"{result['sharpe']:.2f}",
                'Profit Factor': f"{result['profit_factor']:.2f}",
            })

if detailed_results:
    df_detailed = pd.DataFrame(detailed_results)
    print(df_detailed.to_string(index=False))
else:
    print("No valid test results to display")

print()

# ================================================================================
# 9. SAVE RESULTS
# ================================================================================

print("="*80)
print("SAVING RESULTS")
print("="*80)
print()

# Save JSON
output_path = Path("/Users/jhonathan/scalpingBot/results/phase_20j_model_regime_matrix.json")
with open(output_path, 'w') as f:
    json.dump(results, f, indent=2, default=str)

print(f"✓ Results saved to: {output_path}")

# Save detailed table to CSV if we have results
if detailed_results:
    csv_path = Path("/Users/jhonathan/scalpingBot/results/phase_20j_model_regime_matrix.csv")
    df_detailed.to_csv(csv_path, index=False)
    print(f"✓ CSV saved to: {csv_path}")

print()
print("="*80)
print("PHASE 20J ANALYSIS COMPLETE")
print("="*80)

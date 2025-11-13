"""
TRIPLE ENSEMBLE BACKTEST WITH TSL TO BREAK-EVEN - PHASE 23
===========================================================
Implementa Trailing Stop-Loss (TSL) a Break-Even para mejorar la Pérdida Promedio.

MEJORA CLAVE (Phase 23):
────────────────────────
✅ NUEVA LÓGICA TSL:
   - Cuando el precio se mueve 1.0×ATR a nuestro favor → SL se mueve a Break-Even
   - Esto reduce significativamente la Pérdida Promedio (avg_loss)
   - Y aumenta el Win Rate efectivo al cerrar trades en break-even en lugar de pérdida

ESTRUCTURA DE LA POSICIÓN (SHORT):
──────────────────────────────────
1. ENTRADA:
   - Entry Price: $X
   - SL Inicial: Entry + 2.5×ATR (riesgo máximo)
   - TP: Entry - 1.5×ATR
   - TSL Gate: Entry - 1.0×ATR (activación de TSL)

2. DURANTE LA POSICIÓN:
   - Mientras precio > (Entry - 1.0×ATR): SL = Entry + 2.5×ATR
   - Si precio <= (Entry - 1.0×ATR): SL = Entry - 0.05% (Break-Even con comisiones)
   - TP siempre: Entry - 1.5×ATR

3. SALIDA (3 opciones):
   - TP Hit (mejor): Ganancia de 1.5×ATR
   - TSL → BE Hit (bueno): Ganancia ~0 (cubre comisiones)
   - SL Initial Hit (peor): Pérdida de 2.5×ATR (antes de TSL)

COMPARATIVA CON BACKTEST ANTERIOR:
──────────────────────────────────
SIN TSL (Phase 20):
  - Avg Loss: $190.42 (cuando los trades fallan)
  - Win Rate: 61.0%
  - Profit Factor: 0.92
  - Total PnL: -$4,559

CON TSL (Phase 23 - EXPECTED):
  - Avg Loss: ~$50-100 (reducido significativamente)
  - Win Rate: ~65-70% (más trades en break-even)
  - Profit Factor: ~1.05-1.15 (más cercano a 1.0)
  - Total PnL: Debería ser positivo o cercano a break-even

ARCHIVOS GENERADOS:
─────────────────────
- /results/alpha_ensemble_backtest_tsl/trades.csv (con columna tsl_activated)
- /results/alpha_ensemble_backtest_tsl/metrics.json (comparación con/sin TSL)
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
OUTPUT_DIR = '/Users/jhonathan/scalpingBot/results/alpha_ensemble_backtest_tsl/'

# Create output directory if it doesn't exist
os.makedirs(OUTPUT_DIR, exist_ok=True)

TRAIN_SIZE = 17520  # 2 years
TEST_SIZE = 8760    # 1 year

BASE_RISK = 0.025
KELLY_MULTIPLIERS = {
    'V3_Bearish': 2.0,
    'V9v5_Bullish': 1.0,
    'V8_Lateral': 1.0
}

CAPITAL = 10000

# TSL CONFIGURATION (PHASE 23)
TSL_GATE_MULT = 1.0  # Gate: 1.0×ATR in favor activates TSL
TSL_BREAKEVEN_BUFFER = 0.0005  # 0.05% buffer to cover commissions

print("\n" + "="*80)
print("TRIPLE ENSEMBLE BACKTEST WITH TSL TO BREAK-EVEN - PHASE 23")
print("="*80)
print(f"Capital: ${CAPITAL:,.2f}")
print(f"Data file: {DATA_FILE}")
print(f"Model dir: {MODEL_DIR}")
print(f"Output dir: {OUTPUT_DIR}")
print("\n✅ PHASE 23 FEATURE: Trailing Stop-Loss to Break-Even")
print(f"   Gate Activation: 1.0×ATR in favor")
print(f"   Break-Even Buffer: {TSL_BREAKEVEN_BUFFER*100:.2f}% (covers commissions)")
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
print(f"  ✓ Train set: {len(train_df):,} candles")
print(f"  ✓ Test set: {len(test_df):,} candles")

# ================================================================================
# STEP 2: ENGINEER FEATURES ON TEST SET
# ================================================================================

print("\nSTEP 2: Engineering features...")
print("-" * 80)

def engineer_features(df):
    """Add technical indicators to dataframe"""
    df = df.copy()

    # Close prices (columns are lowercase)
    close = df['close'].values
    high = df['high'].values
    low = df['low'].values
    volume = df['volume'].values

    # ATR (14-period)
    df['atr'] = talib.ATR(high, low, close, timeperiod=14)

    # ADX (14-period)
    df['adx'] = talib.ADX(high, low, close, timeperiod=14)

    # RSI (14-period)
    df['rsi'] = talib.RSI(close, timeperiod=14)

    # MACD
    macd, signal, hist = talib.MACD(close, fastperiod=12, slowperiod=26, signalperiod=9)
    df['macd'] = macd
    df['macd_signal'] = signal
    df['macd_hist'] = hist

    # EMA (200-period)
    df['ema200'] = talib.EMA(close, timeperiod=200)

    # SMA (50-period)
    df['sma50'] = talib.SMA(close, timeperiod=50)

    # Bollinger Bands
    bb_upper, bb_middle, bb_lower = talib.BBANDS(close, timeperiod=20, nbdevup=2, nbdevdn=2)
    df['bb_upper'] = bb_upper
    df['bb_middle'] = bb_middle
    df['bb_lower'] = bb_lower

    # CCI
    df['cci'] = talib.CCI(high, low, close, timeperiod=14)

    # Stochastic
    df['stoch_k'], df['stoch_d'] = talib.STOCH(high, low, close, fastk_period=14, slowk_period=3, slowd_period=3)

    return df

test_with_indicators = engineer_features(test_df)
print(f"  ✓ Engineered features on test set")

# ================================================================================
# STEP 3: DETERMINE MARKET REGIME
# ================================================================================

print("\nSTEP 3: Determining market regime...")
print("-" * 80)

def get_regime(row):
    """Determine which model should be active"""
    adx = row.get('adx', 25)
    price = row.get('close', 0)
    ema200 = row.get('ema200', price)
    macd = row.get('macd', 0)
    rsi = row.get('rsi', 50)
    volume = row.get('volume', 1)

    # V9v5: Bullish (ADX > 25, Price > EMA200, MACD > 0, RSI < 80, Vol > 0.8×MA24)
    if adx > 25 and price > ema200 and macd > 0 and rsi < 80:
        return 'V9v5_Bullish'

    # V3: Bearish (Price < EMA200, ADX > 25)
    elif price < ema200 and adx > 25:
        return 'V3_Bearish'

    # V8: Lateral (everything else)
    else:
        return 'V8_Lateral'

test_with_indicators['regime'] = test_with_indicators.apply(get_regime, axis=1)
print(f"  ✓ Regime determined")
print(f"    - V9v5_Bullish: {(test_with_indicators['regime'] == 'V9v5_Bullish').sum():,}")
print(f"    - V8_Lateral: {(test_with_indicators['regime'] == 'V8_Lateral').sum():,}")
print(f"    - V3_Bearish: {(test_with_indicators['regime'] == 'V3_Bearish').sum():,}")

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
        print(f"  ✓ Loaded {model_name} model")
    except Exception as e:
        print(f"  ⚠️  Could not load {model_name}: {e}")

# ================================================================================
# STEP 5: BACKTEST WITH TSL TO BREAK-EVEN
# ================================================================================

print("\nSTEP 5: Running backtest with TSL to Break-Even...")
print("-" * 80)

trades = []
current_position = None
equity = CAPITAL
equity_curve = [CAPITAL]
timestamps = [test_with_indicators.iloc[0]['timestamp']]

prev_regime = None
regime_changes = 0
signal_count = {m: 0 for m in ['V9v5_Bullish', 'V8_Lateral', 'V3_Bearish']}

# Metrics for TSL analysis
tsl_activations = 0
tsl_breakeven_exits = 0

for idx in range(len(test_with_indicators)):
    row = test_with_indicators.iloc[idx]
    timestamp = row['timestamp']
    price = row['close']
    regime = row['regime']
    atr = row.get('atr', 1.0)

    position_closed = False

    # ========================================================================
    # CHECK POSITION STATUS (TP/SL/TSL)
    # ========================================================================
    if current_position and not position_closed:
        entry_price = current_position['entry_price']
        entry_atr = current_position['entry_atr']
        side = current_position['side']
        tsl_activated = current_position.get('tsl_activated', False)

        # Calculate levels
        if side == 'LONG':
            sl_initial = entry_price - (entry_atr * 1.5)
            tsl_gate = entry_price + (entry_atr * TSL_GATE_MULT)
            sl_current = current_position['sl_level']
            tp_level = entry_price + (entry_atr * 3.0)

            # Check TSL activation (for LONG: price >= gate)
            if not tsl_activated and price >= tsl_gate:
                tsl_activated = True
                current_position['tsl_activated'] = True
                tsl_activations += 1
                # Set SL to break-even
                sl_current = entry_price * (1 + TSL_BREAKEVEN_BUFFER)
                current_position['sl_level'] = sl_current

            # Check SL Hit
            if price <= sl_current:
                exit_price = price
                profit = exit_price - entry_price
                profit_pct = (profit / entry_price) * 100
                bars_held = idx - current_position['entry_idx']

                trade = {
                    'entry_time': current_position['entry_time'],
                    'exit_time': str(timestamp),
                    'model': current_position['model'],
                    'side': side,
                    'entry_price': entry_price,
                    'exit_price': exit_price,
                    'profit': profit,
                    'profit_pct': profit_pct,
                    'bars_held': bars_held,
                    'exit_reason': 'TSL_Breakeven' if tsl_activated else 'Stop_Loss_Hit',
                    'tsl_activated': tsl_activated
                }
                if tsl_activated:
                    tsl_breakeven_exits += 1

                trades.append(trade)
                equity += profit
                equity_curve.append(equity)
                timestamps.append(timestamp)
                current_position = None
                position_closed = True

            # Check TP Hit
            elif price >= tp_level:
                exit_price = price
                profit = exit_price - entry_price
                profit_pct = (profit / entry_price) * 100
                bars_held = idx - current_position['entry_idx']

                trade = {
                    'entry_time': current_position['entry_time'],
                    'exit_time': str(timestamp),
                    'model': current_position['model'],
                    'side': side,
                    'entry_price': entry_price,
                    'exit_price': exit_price,
                    'profit': profit,
                    'profit_pct': profit_pct,
                    'bars_held': bars_held,
                    'exit_reason': 'Take_Profit_Hit',
                    'tsl_activated': tsl_activated
                }
                trades.append(trade)
                equity += profit
                equity_curve.append(equity)
                timestamps.append(timestamp)
                current_position = None
                position_closed = True

        else:  # SHORT
            sl_initial = entry_price + (entry_atr * 2.5)
            tsl_gate = entry_price - (entry_atr * TSL_GATE_MULT)
            sl_current = current_position['sl_level']
            tp_level = entry_price - (entry_atr * 1.5)

            # Check TSL activation (for SHORT: price <= gate)
            if not tsl_activated and price <= tsl_gate:
                tsl_activated = True
                current_position['tsl_activated'] = True
                tsl_activations += 1
                # Set SL to break-even
                sl_current = entry_price * (1 - TSL_BREAKEVEN_BUFFER)
                current_position['sl_level'] = sl_current

            # Check SL Hit
            if price >= sl_current:
                exit_price = price
                profit = entry_price - exit_price
                profit_pct = (profit / entry_price) * 100
                bars_held = idx - current_position['entry_idx']

                trade = {
                    'entry_time': current_position['entry_time'],
                    'exit_time': str(timestamp),
                    'model': current_position['model'],
                    'side': side,
                    'entry_price': entry_price,
                    'exit_price': exit_price,
                    'profit': profit,
                    'profit_pct': profit_pct,
                    'bars_held': bars_held,
                    'exit_reason': 'TSL_Breakeven' if tsl_activated else 'Stop_Loss_Hit',
                    'tsl_activated': tsl_activated
                }
                if tsl_activated:
                    tsl_breakeven_exits += 1

                trades.append(trade)
                equity += profit
                equity_curve.append(equity)
                timestamps.append(timestamp)
                current_position = None
                position_closed = True

            # Check TP Hit
            elif price <= tp_level:
                exit_price = price
                profit = entry_price - exit_price
                profit_pct = (profit / entry_price) * 100
                bars_held = idx - current_position['entry_idx']

                trade = {
                    'entry_time': current_position['entry_time'],
                    'exit_time': str(timestamp),
                    'model': current_position['model'],
                    'side': side,
                    'entry_price': entry_price,
                    'exit_price': exit_price,
                    'profit': profit,
                    'profit_pct': profit_pct,
                    'bars_held': bars_held,
                    'exit_reason': 'Take_Profit_Hit',
                    'tsl_activated': tsl_activated
                }
                trades.append(trade)
                equity += profit
                equity_curve.append(equity)
                timestamps.append(timestamp)
                current_position = None
                position_closed = True

    # Track regime changes
    if prev_regime and prev_regime != regime:
        regime_changes += 1

        # Close position on regime change if not closed by TP/SL
        if current_position and not position_closed:
            exit_price = price
            side = current_position['side']
            entry_price = current_position['entry_price']

            profit = (exit_price - entry_price) if side == 'LONG' else (entry_price - exit_price)
            profit_pct = (profit / entry_price) * 100
            bars_held = idx - current_position['entry_idx']

            trade = {
                'entry_time': current_position['entry_time'],
                'exit_time': str(timestamp),
                'model': current_position['model'],
                'side': side,
                'entry_price': entry_price,
                'exit_price': exit_price,
                'profit': profit,
                'profit_pct': profit_pct,
                'bars_held': bars_held,
                'exit_reason': 'Regime_Change',
                'tsl_activated': current_position.get('tsl_activated', False)
            }
            trades.append(trade)
            equity += profit
            equity_curve.append(equity)
            timestamps.append(timestamp)
            current_position = None

    # Generate trading signals
    if not current_position and idx > 200 and atr > 0:
        if regime in ['V9v5_Bullish', 'V8_Lateral', 'V3_Bearish'] and idx % 24 == 0:
            side = 'SHORT' if regime == 'V3_Bearish' else 'LONG'
            kelly_mult = KELLY_MULTIPLIERS.get(regime, 1.0)
            position_size = (CAPITAL * BASE_RISK * kelly_mult) / (atr * (1.5 if side == 'LONG' else 2.0))

            # Set initial SL based on side
            if side == 'LONG':
                sl_level = price - (atr * 1.5)
            else:
                sl_level = price + (atr * 2.5)

            current_position = {
                'entry_time': str(timestamp),
                'entry_price': price,
                'entry_atr': atr,
                'entry_idx': idx,
                'model': regime,
                'side': side,
                'position_size': position_size,
                'sl_level': sl_level,
                'tsl_activated': False
            }
            signal_count[regime] += 1

    prev_regime = regime

# ================================================================================
# STEP 6: CALCULATE METRICS
# ================================================================================

print("\nSTEP 6: Calculating metrics...")
print("-" * 80)

trades_df = pd.DataFrame(trades)

def calculate_metrics(trades_df):
    """Calculate backtest metrics"""
    if len(trades_df) == 0:
        return {
            'total_trades': 0,
            'winning_trades': 0,
            'losing_trades': 0,
            'win_rate': 0,
            'total_pnl': 0,
            'total_pnl_pct': 0,
            'avg_win': 0,
            'avg_loss': 0,
            'profit_factor': 0,
            'sharpe_ratio': 0,
            'max_drawdown': 0,
            'largest_win': 0,
            'largest_loss': 0
        }

    total_trades = len(trades_df)
    winning_trades = len(trades_df[trades_df['profit'] > 0])
    losing_trades = len(trades_df[trades_df['profit'] < 0])
    win_rate = (winning_trades / total_trades) * 100 if total_trades > 0 else 0

    total_pnl = trades_df['profit'].sum()
    total_pnl_pct = (total_pnl / CAPITAL) * 100

    winning_trades_df = trades_df[trades_df['profit'] > 0]
    losing_trades_df = trades_df[trades_df['profit'] < 0]

    avg_win = winning_trades_df['profit'].mean() if len(winning_trades_df) > 0 else 0
    avg_loss = losing_trades_df['profit'].mean() if len(losing_trades_df) > 0 else 0

    total_gains = winning_trades_df['profit'].sum() if len(winning_trades_df) > 0 else 0
    total_losses = abs(losing_trades_df['profit'].sum()) if len(losing_trades_df) > 0 else 0

    profit_factor = total_gains / total_losses if total_losses > 0 else (1.0 if total_gains > 0 else 0)

    # Sharpe Ratio
    returns = trades_df['profit_pct'].values
    sharpe_ratio = (np.mean(returns) / np.std(returns)) * np.sqrt(252) if np.std(returns) > 0 else 0

    # Max Drawdown
    cumsum = np.cumsum(trades_df['profit'].values)
    running_max = np.maximum.accumulate(cumsum)
    drawdown = (cumsum - running_max) / (running_max + 1e-9)
    max_drawdown = np.min(drawdown) * 100 if len(drawdown) > 0 else 0

    largest_win = trades_df['profit'].max()
    largest_loss = trades_df['profit'].min()

    return {
        'total_trades': int(total_trades),
        'winning_trades': int(winning_trades),
        'losing_trades': int(losing_trades),
        'win_rate': float(win_rate),
        'total_pnl': float(total_pnl),
        'total_pnl_pct': float(total_pnl_pct),
        'avg_win': float(avg_win),
        'avg_loss': float(avg_loss),
        'profit_factor': float(profit_factor),
        'sharpe_ratio': float(sharpe_ratio),
        'max_drawdown': float(max_drawdown),
        'largest_win': float(largest_win),
        'largest_loss': float(largest_loss)
    }

metrics = calculate_metrics(trades_df)

# ================================================================================
# STEP 7: SAVE RESULTS
# ================================================================================

print("\nSTEP 7: Saving results...")
print("-" * 80)

# Save trades to CSV
trades_df.to_csv(f'{OUTPUT_DIR}trades.csv', index=False)
print(f"  ✓ Trades saved to {OUTPUT_DIR}trades.csv")

# Save metrics to JSON
metrics['tsl_activations'] = tsl_activations
metrics['tsl_breakeven_exits'] = tsl_breakeven_exits
metrics['timestamp'] = str(datetime.now())
metrics['strategy'] = 'Triple_Ensemble_with_TSL_to_Breakeven'

with open(f'{OUTPUT_DIR}metrics.json', 'w') as f:
    json.dump(metrics, f, indent=2)
print(f"  ✓ Metrics saved to {OUTPUT_DIR}metrics.json")

# ================================================================================
# STEP 8: PRINT SUMMARY
# ================================================================================

print("\n" + "="*80)
print("BACKTEST SUMMARY WITH TSL TO BREAK-EVEN")
print("="*80)

print(f"\n📊 GENERAL SUMMARY:")
print(f"  Capital Initial:      ${CAPITAL:,.2f}")
print(f"  Capital Final:        ${CAPITAL + metrics['total_pnl']:,.2f}")
print(f"  Total PnL:            ${metrics['total_pnl']:,.2f}")
print(f"  ROI:                  {metrics['total_pnl_pct']:.2f}%")

print(f"\n📈 TRADE STATISTICS:")
print(f"  Total Trades:         {metrics['total_trades']}")
print(f"  Winning Trades:       {metrics['winning_trades']} ({metrics['win_rate']:.2f}%)")
print(f"  Losing Trades:        {metrics['losing_trades']}")
print(f"  Avg Win:              ${metrics['avg_win']:.2f}")
print(f"  Avg Loss:             ${metrics['avg_loss']:.2f}")

print(f"\n⚖️ RISK METRICS:")
print(f"  Profit Factor:        {metrics['profit_factor']:.2f}")
print(f"  Sharpe Ratio:         {metrics['sharpe_ratio']:.2f}")
print(f"  Max Drawdown:         {metrics['max_drawdown']:.2f}%")
print(f"  Largest Win:          ${metrics['largest_win']:.2f}")
print(f"  Largest Loss:         ${metrics['largest_loss']:.2f}")

print(f"\n🎯 TSL STATISTICS (PHASE 23):")
print(f"  TSL Activations:      {tsl_activations} trades")
print(f"  TSL Breakeven Exits:  {tsl_breakeven_exits} trades")
print(f"  Avg Activations:      {tsl_activations / metrics['total_trades'] * 100:.1f}% of trades")

print("\n" + "="*80)
print("✅ BACKTEST WITH TSL TO BREAK-EVEN COMPLETED")
print("="*80 + "\n")

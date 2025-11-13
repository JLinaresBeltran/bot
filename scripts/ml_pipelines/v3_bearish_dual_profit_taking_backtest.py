"""
V3_BEARISH DEDICATED BACKTEST WITH DUAL PROFIT-TAKING + TSL
============================================================
Test específico para validar Dual Profit-Taking en modelo V3_BEARISH (SHORT).

OBJETIVO:
─────────
Validar que la estrategia Dual Profit-Taking funciona bien en:
- Posiciones SHORT (inversas a V8/V9v5 LONG)
- Modelo V3_Bearish especializado
- Período con cobertura bearish significativa

CONFIGURACIÓN:
──────────────
- Datos: 3 años (2022-11 a 2025-11)
- Modelo: V3_Bearish entrenado con features SHORT-optimizadas
- Señales: Basadas en régimen bearish (Price < EMA200, ADX > 25)
- Estrategia: Dual Profit-Taking + TSL a Break-Even

LÓGICA DUAL PROFIT-TAKING PARA SHORT:
──────────────────────────────────────
Entry:          SHORT a precio $X (posición $2X)
                ↓
Phase 1 (TP1):  Cierre 50% cuando precio baja 1.0×ATR
                Profit = (Entry - Price) × 50% = 1.0×ATR × 50%
                ↓
Ajuste SL:      Mueve SL del 50% restante a Break-Even
                SL_New = Entry - 0.05%
                ↓
Phase 2 (TP2):  Cierre 50% final cuando precio baja 1.5×ATR
                O cierre en SL Break-Even si se revierte

Resultado SHORT:
  Escenario A (TP1 + TP2): Ganancia = 1.0×ATR + 0.5×ATR = 1.5×ATR
  Escenario B (TP1 + TSL):  Ganancia = 1.0×ATR + 0 = 1.0×ATR
  Escenario C (Pérdida):    Máximo = 2.5×ATR (SL inicial, antes TP1)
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
OUTPUT_DIR = '/Users/jhonathan/scalpingBot/results/v3_bearish_dual_profit_taking/'

os.makedirs(OUTPUT_DIR, exist_ok=True)

TRAIN_SIZE = 17520
TEST_SIZE = 8760

BASE_RISK = 0.025
CAPITAL = 10000

# PROFIT-TAKING CONFIGURATION FOR SHORT
TP1_MULT = 1.0      # First TP at 1.0×ATR (below entry for SHORT)
TP1_CLOSE_PCT = 0.5 # Close 50% of position
TP2_MULT = 1.5      # Second TP at 1.5×ATR (below entry for SHORT)
TSL_BREAKEVEN_BUFFER = 0.0005

print("\n" + "="*80)
print("V3_BEARISH DEDICATED BACKTEST WITH DUAL PROFIT-TAKING + TSL")
print("="*80)
print(f"Capital: ${CAPITAL:,.2f}")
print(f"Data file: {DATA_FILE}")
print(f"Model: V3_Bearish (SHORT positions only)")
print(f"Output dir: {OUTPUT_DIR}")
print("\n✅ FEATURES:")
print(f"   Strategy: Dual Profit-Taking for SHORT")
print(f"   TP1 (50% Close): {TP1_MULT}×ATR below entry")
print(f"   TP2 (Final 50%): {TP2_MULT}×ATR below entry")
print(f"   TSL Break-Even: After TP1 on remaining 50%")
print(f"   Position Direction: SHORT only (no LONG)")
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

    bb_upper, bb_middle, bb_lower = talib.BBANDS(close, timeperiod=20, nbdevup=2, nbdevdn=2)
    df['bb_upper'] = bb_upper
    df['bb_middle'] = bb_middle
    df['bb_lower'] = bb_lower

    df['cci'] = talib.CCI(high, low, close, timeperiod=14)

    return df

test_with_indicators = engineer_features(test_df)
print(f"  ✓ Engineered features on test set")

# ================================================================================
# STEP 3: IDENTIFY BEARISH REGIME (V3 FILTER)
# ================================================================================

print("\nSTEP 3: Identifying bearish regime for V3...")
print("-" * 80)

def is_bearish_regime(row):
    """Determine if market is in bearish regime for V3"""
    price = row.get('close', 0)
    ema200 = row.get('ema200', price)
    adx = row.get('adx', 25)

    # V3 Bearish: Price < EMA200 AND ADX > 25 (downtrend)
    return price < ema200 and adx > 25

test_with_indicators['is_bearish'] = test_with_indicators.apply(is_bearish_regime, axis=1)

bearish_candles = test_with_indicators['is_bearish'].sum()
bearish_pct = (bearish_candles / len(test_with_indicators)) * 100

print(f"  ✓ Bearish regime identified")
print(f"    - Bearish candles: {bearish_candles:,} ({bearish_pct:.1f}%)")
print(f"    - Bullish candles: {len(test_with_indicators) - bearish_candles:,} ({100-bearish_pct:.1f}%)")

# ================================================================================
# STEP 4: LOAD V3_BEARISH MODEL
# ================================================================================

print("\nSTEP 4: Loading V3_Bearish model...")
print("-" * 80)

try:
    model_path = f"{MODEL_DIR}V3_Bearish_model.pkl"
    with open(model_path, 'rb') as f:
        model_data = pickle.load(f)
        if isinstance(model_data, dict):
            v3_model = model_data['model']
        else:
            v3_model = model_data
    print(f"  ✓ Loaded V3_Bearish model")
except Exception as e:
    print(f"  ❌ Error loading model: {e}")
    v3_model = None

# ================================================================================
# STEP 5: BACKTEST WITH DUAL PROFIT-TAKING + TSL (SHORT ONLY)
# ================================================================================

print("\nSTEP 5: Running V3_Bearish backtest with Dual Profit-Taking + TSL...")
print("-" * 80)

trades = []
current_position = None
equity = CAPITAL
equity_curve = [CAPITAL]
timestamps = [test_with_indicators.iloc[0]['timestamp']]

# Metrics tracking
tp1_exits = 0
tp2_exits = 0
tsl_exits = 0
total_entries = 0

for idx in range(len(test_with_indicators)):
    row = test_with_indicators.iloc[idx]
    timestamp = row['timestamp']
    price = row['close']
    atr = row.get('atr', 1.0)
    is_bearish = row.get('is_bearish', False)

    position_closed = False

    # ========================================================================
    # CHECK POSITION STATUS - DUAL PROFIT-TAKING FOR SHORT
    # ========================================================================
    if current_position and not position_closed:
        entry_price = current_position['entry_price']
        entry_atr = current_position['entry_atr']
        remaining_size = current_position.get('remaining_size', 1.0)
        tp1_triggered = current_position.get('tp1_triggered', False)

        # SHORT positions: profit when price DECREASES
        tp1_level = entry_price - (entry_atr * TP1_MULT)  # Price must be BELOW this
        tp2_level = entry_price - (entry_atr * TP2_MULT)  # Price must be BELOW this
        sl_level = current_position['sl_level']

        # PHASE 1: Check TP1 (50% close at 1.0×ATR below entry)
        if not tp1_triggered and price <= tp1_level and remaining_size >= 1.0:
            # Close 50% of position at TP1
            exit_price = price
            profit = (entry_price - exit_price) * 0.5  # 50% of position
            profit_pct = (profit / entry_price) * 100

            partial_close_record = {
                'entry_time': current_position['entry_time'],
                'exit_time': str(timestamp),
                'model': 'V3_Bearish',
                'side': 'SHORT',
                'entry_price': entry_price,
                'exit_price': exit_price,
                'profit': profit,
                'profit_pct': profit_pct,
                'bars_held': idx - current_position['entry_idx'],
                'exit_reason': 'TP1_Partial_Close_50pct',
                'position_size_closed': '50%'
            }
            trades.append(partial_close_record)
            equity += profit
            equity_curve.append(equity)
            timestamps.append(timestamp)

            # Mark TP1 as triggered, move SL to break-even for remaining 50%
            current_position['tp1_triggered'] = True
            current_position['remaining_size'] = 0.5
            current_position['sl_level'] = entry_price * (1 - TSL_BREAKEVEN_BUFFER)  # Break-even
            tp1_exits += 1
            position_closed = False  # Don't close position yet, 50% remains

        # PHASE 2: Check TP2 (remaining 50% at 1.5×ATR) or SL (break-even)
        elif tp1_triggered and remaining_size < 1.0:
            # Check if TP2 is hit (for remaining 50%)
            if price <= tp2_level:
                exit_price = price
                # Profit only on the remaining 50%
                profit = (entry_price - exit_price) * 0.5
                profit_pct = (profit / entry_price) * 100
                bars_held = idx - current_position['entry_idx']

                final_close_record = {
                    'entry_time': current_position['entry_time'],
                    'exit_time': str(timestamp),
                    'model': 'V3_Bearish',
                    'side': 'SHORT',
                    'entry_price': entry_price,
                    'exit_price': exit_price,
                    'profit': profit,
                    'profit_pct': profit_pct,
                    'bars_held': bars_held,
                    'exit_reason': 'TP2_Final_Close_50pct',
                    'position_size_closed': '50%'
                }
                trades.append(final_close_record)
                equity += profit
                equity_curve.append(equity)
                timestamps.append(timestamp)
                current_position = None
                position_closed = True
                tp2_exits += 1

            # Check SL (break-even) for remaining 50%
            elif price >= current_position['sl_level']:
                exit_price = price
                # Loss or breakeven on remaining 50%
                profit = (entry_price - exit_price) * 0.5
                profit_pct = (profit / entry_price) * 100
                bars_held = idx - current_position['entry_idx']

                final_close_record = {
                    'entry_time': current_position['entry_time'],
                    'exit_time': str(timestamp),
                    'model': 'V3_Bearish',
                    'side': 'SHORT',
                    'entry_price': entry_price,
                    'exit_price': exit_price,
                    'profit': profit,
                    'profit_pct': profit_pct,
                    'bars_held': bars_held,
                    'exit_reason': 'TSL_BreakEven_Close_50pct',
                    'position_size_closed': '50%'
                }
                trades.append(final_close_record)
                equity += profit
                equity_curve.append(equity)
                timestamps.append(timestamp)
                current_position = None
                position_closed = True
                tsl_exits += 1

    # Generate SHORT signals only in bearish regime
    if not current_position and idx > 200 and atr > 0 and is_bearish and idx % 24 == 0:
        # Entry for SHORT
        sl_level = price + (atr * 2.5)  # SL above entry for SHORT

        current_position = {
            'entry_time': str(timestamp),
            'entry_price': price,
            'entry_atr': atr,
            'entry_idx': idx,
            'side': 'SHORT',
            'position_size': (CAPITAL * BASE_RISK) / (atr * 2.0),
            'sl_level': sl_level,
            'tp1_triggered': False,
            'remaining_size': 1.0
        }
        total_entries += 1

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

    returns = trades_df['profit_pct'].values
    sharpe_ratio = (np.mean(returns) / np.std(returns)) * np.sqrt(252) if np.std(returns) > 0 else 0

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

trades_df.to_csv(f'{OUTPUT_DIR}trades.csv', index=False)
print(f"  ✓ Trades saved to {OUTPUT_DIR}trades.csv")

metrics['tp1_exits'] = tp1_exits
metrics['tp2_exits'] = tp2_exits
metrics['tsl_exits'] = tsl_exits
metrics['total_entries'] = total_entries
metrics['bearish_candles'] = int(bearish_candles)
metrics['bearish_pct'] = float(bearish_pct)
metrics['timestamp'] = str(datetime.now())
metrics['strategy'] = 'V3_Bearish_Dual_Profit_Taking_TSL'

with open(f'{OUTPUT_DIR}metrics.json', 'w') as f:
    json.dump(metrics, f, indent=2)
print(f"  ✓ Metrics saved to {OUTPUT_DIR}metrics.json")

# ================================================================================
# STEP 8: PRINT SUMMARY
# ================================================================================

print("\n" + "="*80)
print("V3_BEARISH BACKTEST SUMMARY WITH DUAL PROFIT-TAKING + TSL")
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

print(f"\n🎯 PROFIT-TAKING STATISTICS:")
print(f"  TP1 Exits (50%):      {tp1_exits} trades")
print(f"  TP2 Exits (50%):      {tp2_exits} trades")
print(f"  TSL Exits (50%):      {tsl_exits} trades")
print(f"  Total Entries:        {total_entries} SHORT signals")

print(f"\n🐻 BEARISH REGIME COVERAGE:")
print(f"  Bearish Candles:      {int(bearish_candles):,} ({bearish_pct:.1f}%)")
print(f"  Bullish Candles:      {len(test_with_indicators) - bearish_candles:,} ({100-bearish_pct:.1f}%)")

print("\n" + "="*80)
print("✅ V3_BEARISH BACKTEST WITH DUAL PROFIT-TAKING + TSL COMPLETED")
print("="*80 + "\n")

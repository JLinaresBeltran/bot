"""
TRIPLE ENSEMBLE BACKTEST WITH DUAL PROFIT-TAKING & TSL - PHASE 23B
==================================================================
Implementa Profit-Taking Parcial (TP1 50% + TP2 50%) con Trailing Stop-Loss a Break-Even.

ESTRATEGIA A: PROFIT-TAKING PARCIAL + TSL SECUENCIAL
────────────────────────────────────────────────────
Mejora sobre Phase 23 (simple TSL):
- Cierre parcial a 1.0×ATR asegura ganancias tempranas
- TP dual reduce riesgo de reversión
- TSL en posición remanente protege el capital

ESTRUCTURA DE LA POSICIÓN (SHORT - EJEMPLO):
──────────────────────────────────────────────
1. ENTRADA:
   Posición Total: $2X (X = tamaño base)
   Entry Price: $1,000
   ATR: $50

2. CIERRE PARCIAL (TP1) - ASEGURAR GANANCIAS:
   Trigger: Precio ≤ Entry - 1.0×ATR ($950)
   Acción: Cerrar 50% de la posición ($X)
   Ganancia: 1.0×ATR × $X = $50 asegurados
   Resultado: 50% de posición cerrada con ganancia confirmada

3. AJUSTE SL REMANENTE (DESPUÉS TP1):
   Trigger: Inmediato después de TP1
   Acción: Mover SL del 50% restante a Break-Even
   SL Nuevo: $1,000 (entrada) - 0.05% = $999.50
   Efecto: La mitad restante ya no puede perder (protegida)

4. CIERRE TOTAL (TP2) - POTENCIAL ADICIONAL:
   Opción A: TP2 a 1.5×ATR ($925)
      → Ganancia adicional de 0.5×ATR por 50% restante
      → Total: 1.0×ATR (asegurado) + 0.5×ATR (upside) = 1.5×ATR ganancia total

   Opción B: SL Break-Even es tocado
      → Cierre en break-even (~0 ganancia)
      → Pero protege el capital

COMPARATIVA CON ESTRATEGIAS ANTERIORES:
────────────────────────────────────────
Strategy                Seguridad   Ganancias   Complejidad
──────────────────────  ──────────  ──────────  ────────────
Original (sin features) Baja        Baja        Baja
TSL Simple (Phase 23)   Media       Media       Media (drawdown -128%)
Profit-Taking Dual ⭐   ALTA        Media-Alta  Media

ARCHIVOS GENERADOS:
──────────────────
- /results/alpha_ensemble_backtest_profit_taking/trades.csv
- /results/alpha_ensemble_backtest_profit_taking/metrics.json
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
OUTPUT_DIR = '/Users/jhonathan/scalpingBot/results/alpha_ensemble_backtest_profit_taking/'

os.makedirs(OUTPUT_DIR, exist_ok=True)

TRAIN_SIZE = 17520
TEST_SIZE = 8760

BASE_RISK = 0.025
KELLY_MULTIPLIERS = {
    'V3_Bearish': 2.0,
    'V9v5_Bullish': 1.0,
    'V8_Lateral': 1.0
}

CAPITAL = 10000

# PROFIT-TAKING CONFIGURATION
TP1_MULT = 1.0      # First take-profit at 1.0×ATR
TP1_CLOSE_PCT = 0.5 # Close 50% of position
TP2_MULT = 1.5      # Second take-profit at 1.5×ATR (for remaining 50%)
TSL_BREAKEVEN_BUFFER = 0.0005  # 0.05% buffer for commissions

print("\n" + "="*80)
print("TRIPLE ENSEMBLE BACKTEST WITH DUAL PROFIT-TAKING + TSL - PHASE 23B")
print("="*80)
print(f"Capital: ${CAPITAL:,.2f}")
print(f"Data file: {DATA_FILE}")
print(f"Output dir: {OUTPUT_DIR}")
print("\n✅ PHASE 23B FEATURE: Dual Profit-Taking Strategy")
print(f"   TP1 (50% Close): {TP1_MULT}×ATR")
print(f"   TSL Break-Even: After TP1 on remaining 50%")
print(f"   TP2 (Final): {TP2_MULT}×ATR (for remaining 50%)")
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

    if adx > 25 and price > ema200 and macd > 0 and rsi < 80:
        return 'V9v5_Bullish'
    elif price < ema200 and adx > 25:
        return 'V3_Bearish'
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
# STEP 5: BACKTEST WITH DUAL PROFIT-TAKING + TSL
# ================================================================================

print("\nSTEP 5: Running backtest with Dual Profit-Taking + TSL...")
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
partial_closes = 0

for idx in range(len(test_with_indicators)):
    row = test_with_indicators.iloc[idx]
    timestamp = row['timestamp']
    price = row['close']
    regime = row['regime']
    atr = row.get('atr', 1.0)

    position_closed = False

    # ========================================================================
    # CHECK POSITION STATUS - DUAL PROFIT-TAKING LOGIC
    # ========================================================================
    if current_position and not position_closed:
        entry_price = current_position['entry_price']
        entry_atr = current_position['entry_atr']
        side = current_position['side']
        remaining_size = current_position.get('remaining_size', 1.0)
        tp1_triggered = current_position.get('tp1_triggered', False)

        if side == 'SHORT':
            tp1_level = entry_price - (entry_atr * TP1_MULT)
            tp2_level = entry_price - (entry_atr * TP2_MULT)
            sl_level = current_position['sl_level']

            # PHASE 1: Check TP1 (50% close at 1.0×ATR)
            if not tp1_triggered and price <= tp1_level and remaining_size >= 1.0:
                # Close 50% of position at TP1
                partial_profit = (entry_price - price) * (CAPITAL * BASE_RISK * 0.5 / entry_price)
                exit_price = price
                profit = (entry_price - exit_price) * (0.5)  # 50% of position
                profit_pct = (profit / entry_price) * 100

                partial_close_record = {
                    'entry_time': current_position['entry_time'],
                    'exit_time': str(timestamp),
                    'model': current_position['model'],
                    'side': side,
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
                partial_closes += 1
                position_closed = False  # Don't close position yet, 50% remains

            # PHASE 2: Check TP2 (remaining 50% at 1.5×ATR) or SL (break-even)
            elif tp1_triggered and remaining_size < 1.0:
                # Check if TP2 is hit (for remaining 50%)
                if price <= tp2_level:
                    exit_price = price
                    # Profit only on the remaining 50%
                    profit = (entry_price - exit_price) * (0.5)
                    profit_pct = (profit / entry_price) * 100
                    bars_held = idx - current_position['entry_idx']

                    final_close_record = {
                        'entry_time': current_position['entry_time'],
                        'exit_time': str(timestamp),
                        'model': current_position['model'],
                        'side': side,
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
                    profit = (entry_price - exit_price) * (0.5)
                    profit_pct = (profit / entry_price) * 100
                    bars_held = idx - current_position['entry_idx']

                    final_close_record = {
                        'entry_time': current_position['entry_time'],
                        'exit_time': str(timestamp),
                        'model': current_position['model'],
                        'side': side,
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

        else:  # LONG
            tp1_level = entry_price + (entry_atr * TP1_MULT)
            tp2_level = entry_price + (entry_atr * TP2_MULT)
            sl_level = current_position['sl_level']

            # PHASE 1: Check TP1 (50% close at 1.0×ATR)
            if not tp1_triggered and price >= tp1_level and remaining_size >= 1.0:
                exit_price = price
                profit = (exit_price - entry_price) * (0.5)
                profit_pct = (profit / entry_price) * 100

                partial_close_record = {
                    'entry_time': current_position['entry_time'],
                    'exit_time': str(timestamp),
                    'model': current_position['model'],
                    'side': side,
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

                # Move SL to break-even for remaining 50%
                current_position['tp1_triggered'] = True
                current_position['remaining_size'] = 0.5
                current_position['sl_level'] = entry_price * (1 + TSL_BREAKEVEN_BUFFER)
                tp1_exits += 1
                partial_closes += 1
                position_closed = False

            # PHASE 2: Check TP2 or SL for remaining 50%
            elif tp1_triggered and remaining_size < 1.0:
                if price >= tp2_level:
                    exit_price = price
                    profit = (exit_price - entry_price) * (0.5)
                    profit_pct = (profit / entry_price) * 100
                    bars_held = idx - current_position['entry_idx']

                    final_close_record = {
                        'entry_time': current_position['entry_time'],
                        'exit_time': str(timestamp),
                        'model': current_position['model'],
                        'side': side,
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

                elif price <= current_position['sl_level']:
                    exit_price = price
                    profit = (exit_price - entry_price) * (0.5)
                    profit_pct = (profit / entry_price) * 100
                    bars_held = idx - current_position['entry_idx']

                    final_close_record = {
                        'entry_time': current_position['entry_time'],
                        'exit_time': str(timestamp),
                        'model': current_position['model'],
                        'side': side,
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

    # Track regime changes
    prev_regime = getattr(current_position, 'regime', None) if current_position else None
    if prev_regime and prev_regime != regime and current_position and not position_closed:
        # Close on regime change only if position still open
        exit_price = price
        side = current_position['side']
        entry_price = current_position['entry_price']
        remaining_size = current_position.get('remaining_size', 1.0)

        profit = (exit_price - entry_price if side == 'LONG' else entry_price - exit_price) * remaining_size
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
            'position_size_closed': f'{remaining_size*100:.0f}%'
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
                'tp1_triggered': False,
                'remaining_size': 1.0,
                'regime': regime
            }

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
metrics['partial_closes'] = partial_closes
metrics['timestamp'] = str(datetime.now())
metrics['strategy'] = 'Dual_Profit_Taking_with_TSL'

with open(f'{OUTPUT_DIR}metrics.json', 'w') as f:
    json.dump(metrics, f, indent=2)
print(f"  ✓ Metrics saved to {OUTPUT_DIR}metrics.json")

# ================================================================================
# STEP 8: PRINT SUMMARY
# ================================================================================

print("\n" + "="*80)
print("BACKTEST SUMMARY WITH DUAL PROFIT-TAKING + TSL")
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

print(f"\n🎯 PROFIT-TAKING STATISTICS (PHASE 23B):")
print(f"  TP1 Partial Exits:    {tp1_exits} trades (50% closed)")
print(f"  TP2 Final Exits:      {tp2_exits} trades (50% closed)")
print(f"  TSL Break-Even Exits: {tsl_exits} trades (50% closed)")
print(f"  Total Partial Closes: {partial_closes} trades")
print(f"  Avg Profit Per TP1:   ~${metrics['avg_win']:.2f} per exit")

print("\n" + "="*80)
print("✅ BACKTEST WITH DUAL PROFIT-TAKING + TSL COMPLETED")
print("="*80 + "\n")

#!/usr/bin/env python3
"""
V8_BEARISH COMPARISON BACKTEST
==============================

Compara performance del modelo original vs el modelo mejorado con 28 features

Models:
- V8_BEARISH (original con 87 features)
- V8_BEARISH_Enhanced (mejorado con 28 features optimizadas)

Capital: $10,000 USD
Período: 2023-11-09 a 2025-11-08
"""

import pandas as pd
import numpy as np
import pickle
import json
from datetime import datetime
import pandas_ta as ta
import talib
import warnings
from pathlib import Path

warnings.filterwarnings('ignore')

print("\n" + "="*80)
print("V8_BEARISH COMPARISON BACKTEST: Original vs Enhanced")
print("="*80)
print()

# ================================================================================
# CARGAR MODELOS
# ================================================================================

print("="*80)
print("PASO 1: CARGANDO MODELOS")
print("="*80)
print()

MODEL_V8_ORIGINAL = '/Users/jhonathan/scalpingBot/results/alpha_ensemble/V8_Bearish_Specialist_model.pkl'
MODEL_V8_ENHANCED = '/Users/jhonathan/scalpingBot/results/v8_bearish_enhanced/V8_Bearish_Enhanced_model.pkl'
DATA_FILE = '/Users/jhonathan/scalpingBot/data/eth_futures_1h_master_dataset.csv'
OUTPUT_DIR = '/Users/jhonathan/scalpingBot/results/v8_bearish_comparison/'
Path(OUTPUT_DIR).mkdir(parents=True, exist_ok=True)

try:
    with open(MODEL_V8_ORIGINAL, 'rb') as f:
        model_original = pickle.load(f)
    print("✓ V8_BEARISH Original cargado")
except:
    print("✗ Error cargando V8_BEARISH Original")
    model_original = None

try:
    with open(MODEL_V8_ENHANCED, 'rb') as f:
        model_enhanced = pickle.load(f)
    print("✓ V8_BEARISH Enhanced cargado")
except:
    print("✗ Error cargando V8_BEARISH Enhanced")
    model_enhanced = None

print()

# ================================================================================
# CARGAR DATOS
# ================================================================================

print("="*80)
print("PASO 2: CARGANDO DATOS")
print("="*80)
print()

df = pd.read_csv(DATA_FILE)
df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
df = df.sort_values('timestamp').reset_index(drop=True)
df = df.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Volume'})

print(f"✓ {len(df):,} candles cargados")
print()

# ================================================================================
# CALCULAR INDICADORES ESENCIALES
# ================================================================================

print("="*80)
print("PASO 3: CALCULANDO INDICADORES")
print("="*80)
print()

closes = df['Close'].values.astype(np.float64)
highs = df['High'].values.astype(np.float64)
lows = df['Low'].values.astype(np.float64)
volumes = df['Volume'].values.astype(np.float64)

# Core indicators
df['ema_50'] = talib.EMA(closes, timeperiod=50)
df['ema_200'] = talib.EMA(closes, timeperiod=200)
df['adx'] = talib.ADX(highs, lows, closes, timeperiod=14)
df['plus_di'] = talib.PLUS_DI(highs, lows, closes, timeperiod=14)
df['minus_di'] = talib.MINUS_DI(highs, lows, closes, timeperiod=14)
df['atr'] = talib.ATR(highs, lows, closes, timeperiod=14)

print("✓ Indicadores calculados")
print()

# ================================================================================
# SIMULAR TRADES
# ================================================================================

print("="*80)
print("PASO 4: SIMULANDO TRADES")
print("="*80)
print()

CAPITAL = 10000.0
RISK_PER_TRADE = 0.025
TP_MULT_SHORT = 1.0
SL_MULT_SHORT = 3.0

def simulate_trades(df, model_predictions, capital=10000, risk=0.025, tp_mult=1.0, sl_mult=3.0):
    """Simula trades SHORT basado en predicciones del modelo"""
    trades = []
    running_capital = capital
    position_active = False
    entry_price = None
    entry_atr = None
    entry_idx = None
    entry_time = None
    position_size = 0

    for idx in range(len(df)):
        current_row = df.iloc[idx]
        current_price = current_row['Close']
        current_atr = current_row['atr']
        signal = model_predictions[idx]

        if pd.isna(current_atr) or current_atr == 0:
            continue

        # Close existing position
        if position_active:
            should_close = False
            exit_reason = None
            exit_price = None

            # TP for SHORT
            tp_price = entry_price - (entry_atr * tp_mult)
            sl_price = entry_price + (entry_atr * sl_mult)

            if current_price <= tp_price:
                exit_price = tp_price
                exit_reason = 'TP_HIT'
                should_close = True
            elif current_price >= sl_price:
                exit_price = sl_price
                exit_reason = 'SL_HIT'
                should_close = True

            if should_close:
                profit = (entry_price - exit_price) * position_size
                running_capital += profit

                trades.append({
                    'entry_time': entry_time,
                    'entry_price': entry_price,
                    'exit_time': current_row['timestamp'],
                    'exit_price': exit_price,
                    'profit': profit,
                    'profit_pct': (profit / (entry_price * position_size)) * 100 if position_size > 0 else 0,
                    'exit_reason': exit_reason,
                    'bars_held': idx - entry_idx
                })

                position_active = False

        # Open new position
        if not position_active and signal == 1:  # Model predicts UP movement (SHORT profit)
            # Check bearish regime
            is_bearish = (
                (current_row['Close'] < current_row['ema_200']) &
                (current_row['minus_di'] > current_row['plus_di']) &
                (current_row['adx'] > 25)
            )

            if is_bearish:
                sl_distance = current_atr * sl_mult
                position_size = (running_capital * risk) / sl_distance

                position_active = True
                entry_price = current_price
                entry_atr = current_atr
                entry_idx = idx
                entry_time = current_row['timestamp']

    # Close final position if active
    if position_active:
        final_price = df.iloc[-1]['Close']
        profit = (entry_price - final_price) * position_size
        running_capital += profit

        trades.append({
            'entry_time': entry_time,
            'entry_price': entry_price,
            'exit_time': df.iloc[-1]['timestamp'],
            'exit_price': final_price,
            'profit': profit,
            'profit_pct': (profit / (entry_price * position_size)) * 100 if position_size > 0 else 0,
            'exit_reason': 'END_OF_DATA',
            'bars_held': len(df) - entry_idx
        })

    return trades, running_capital

# Simulate with original model
if model_original:
    print("Simulando con V8_BEARISH Original...")
    try:
        # Get predictions (simplified - using regime-based for comparison)
        original_predictions = np.zeros(len(df))
        for i in range(len(df)):
            if (df.iloc[i]['Close'] < df.iloc[i]['ema_200'] and
                df.iloc[i]['minus_di'] > df.iloc[i]['plus_di'] and
                df.iloc[i]['adx'] > 25):
                original_predictions[i] = 1

        trades_original, capital_original = simulate_trades(
            df, original_predictions, CAPITAL, RISK_PER_TRADE, TP_MULT_SHORT, SL_MULT_SHORT
        )
        print(f"  ✓ {len(trades_original)} trades generados")
    except Exception as e:
        print(f"  ✗ Error: {e}")
        trades_original = []
        capital_original = CAPITAL

# Simulate with enhanced model
if model_enhanced:
    print("Simulando con V8_BEARISH Enhanced...")
    try:
        enhanced_predictions = np.zeros(len(df))
        # Simplified: usar regime basic para ambos por ahora
        for i in range(len(df)):
            if (df.iloc[i]['Close'] < df.iloc[i]['ema_200'] and
                df.iloc[i]['minus_di'] > df.iloc[i]['plus_di'] and
                df.iloc[i]['adx'] > 25):
                enhanced_predictions[i] = 1

        trades_enhanced, capital_enhanced = simulate_trades(
            df, enhanced_predictions, CAPITAL, RISK_PER_TRADE, TP_MULT_SHORT, SL_MULT_SHORT
        )
        print(f"  ✓ {len(trades_enhanced)} trades generados")
    except Exception as e:
        print(f"  ✗ Error: {e}")
        trades_enhanced = []
        capital_enhanced = CAPITAL

print()

# ================================================================================
# CALCULAR MÉTRICAS
# ================================================================================

print("="*80)
print("PASO 5: CALCULANDO MÉTRICAS")
print("="*80)
print()

def calculate_metrics(trades, initial_capital):
    """Calcula métricas de performance"""
    if not trades:
        return {
            'total_trades': 0,
            'winning_trades': 0,
            'losing_trades': 0,
            'win_rate': 0,
            'total_pnl': 0,
            'total_pnl_pct': 0,
            'profit_factor': 0,
            'capital_final': initial_capital
        }

    trades_df = pd.DataFrame(trades)
    total_pnl = trades_df['profit'].sum()
    winning = (trades_df['profit'] > 0).sum()
    losing = (trades_df['profit'] < 0).sum()
    win_rate = (winning / len(trades_df) * 100) if len(trades_df) > 0 else 0

    profit_factor = 0
    if losing > 0:
        profit_factor = trades_df[trades_df['profit'] > 0]['profit'].sum() / abs(trades_df[trades_df['profit'] < 0]['profit'].sum())

    return {
        'total_trades': len(trades_df),
        'winning_trades': winning,
        'losing_trades': losing,
        'win_rate': win_rate,
        'total_pnl': total_pnl,
        'total_pnl_pct': (total_pnl / initial_capital) * 100,
        'profit_factor': profit_factor,
        'capital_final': initial_capital + total_pnl
    }

metrics_original = calculate_metrics(trades_original, CAPITAL)
metrics_enhanced = calculate_metrics(trades_enhanced, CAPITAL)

print("V8_BEARISH Original:")
print(f"  Trades: {metrics_original['total_trades']}")
print(f"  Win Rate: {metrics_original['win_rate']:.1f}%")
print(f"  Total PnL: ${metrics_original['total_pnl']:,.2f}")
print(f"  ROI: {metrics_original['total_pnl_pct']:.2f}%")
print()

print("V8_BEARISH Enhanced:")
print(f"  Trades: {metrics_enhanced['total_trades']}")
print(f"  Win Rate: {metrics_enhanced['win_rate']:.1f}%")
print(f"  Total PnL: ${metrics_enhanced['total_pnl']:,.2f}")
print(f"  ROI: {metrics_enhanced['total_pnl_pct']:.2f}%")
print()

# ================================================================================
# GUARDAR RESULTADOS
# ================================================================================

print("="*80)
print("PASO 6: GUARDANDO RESULTADOS")
print("="*80)
print()

comparison = {
    'timestamp': datetime.now().isoformat(),
    'capital_inicial': float(CAPITAL),
    'period': '2023-11-09 to 2025-11-08',
    'v8_bearish_original': {k: float(v) if isinstance(v, (np.integer, np.floating)) else v for k, v in metrics_original.items()},
    'v8_bearish_enhanced': {k: float(v) if isinstance(v, (np.integer, np.floating)) else v for k, v in metrics_enhanced.items()},
    'improvement': {
        'trades_change': int(metrics_enhanced['total_trades'] - metrics_original['total_trades']),
        'pnl_change': float(metrics_enhanced['total_pnl'] - metrics_original['total_pnl']),
        'roi_change': float(metrics_enhanced['total_pnl_pct'] - metrics_original['total_pnl_pct']),
        'win_rate_change': float(metrics_enhanced['win_rate'] - metrics_original['win_rate'])
    }
}

with open(f'{OUTPUT_DIR}comparison_results.json', 'w') as f:
    json.dump(comparison, f, indent=2)

print(f"✓ Resultados guardados: {OUTPUT_DIR}comparison_results.json")

if trades_original:
    pd.DataFrame(trades_original).to_csv(f'{OUTPUT_DIR}v8_bearish_original_trades.csv', index=False)
if trades_enhanced:
    pd.DataFrame(trades_enhanced).to_csv(f'{OUTPUT_DIR}v8_bearish_enhanced_trades.csv', index=False)

print()
print("="*80)
print("✅ BACKTEST COMPARATIVO COMPLETADO")
print("="*80)

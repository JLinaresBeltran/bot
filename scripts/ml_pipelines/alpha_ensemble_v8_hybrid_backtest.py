#!/usr/bin/env python3
"""
HYBRID ENSEMBLE BACKTEST: V8 (BULLISH + LATERAL) + V8_BEARISH (BEARISH)
=========================================================================
Backtestea un ensemble híbrido que usa:
- V8 para LONG en mercados BULLISH y LATERAL
- V8_BEARISH para SHORT en mercados BEARISH

CAPITAL: $10,000 USD
RIESGO: 2.5% por trade
PERÍODO: 2023-11-09 a 2025-11-08 (2 años, 17,520 candles)

LÓGICA:
1. BULLISH: Close > EMA200 AND ADX > 25 → V8 LONG
2. LATERAL: ADX <= 25 AND Close entre EMA50 y EMA200 → V8 LONG
3. BEARISH: Close < EMA200 AND ADX > 25 AND Minus_DI > Plus_DI → V8_BEARISH SHORT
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
print("HYBRID ENSEMBLE BACKTEST: V8 (BULLISH/LATERAL) + V8_BEARISH (BEARISH)")
print("="*80)
print()

# ================================================================================
# CONFIGURACIÓN
# ================================================================================

DATA_FILE = '/Users/jhonathan/scalpingBot/data/eth_futures_1h_master_dataset.csv'
OUTPUT_DIR = '/Users/jhonathan/scalpingBot/results/hybrid_ensemble_backtest/'

Path(OUTPUT_DIR).mkdir(parents=True, exist_ok=True)

CAPITAL = 10000.0
RISK_PER_TRADE = 0.025  # 2.5%

# LONG Risk Management (V8)
TP_MULT_LONG = 1.5    # 1.5×ATR
SL_MULT_LONG = 2.0    # 2.0×ATR

# SHORT Risk Management (V8_BEARISH)
TP_MULT_SHORT = 1.0   # 1.0×ATR
SL_MULT_SHORT = 3.0   # 3.0×ATR

print("CONFIGURACIÓN:")
print(f"  Capital inicial: ${CAPITAL:,.2f}")
print(f"  Riesgo por trade: {RISK_PER_TRADE*100:.1f}%")
print()
print("V8 LONG PARAMETERS:")
print(f"  TP: {TP_MULT_LONG}×ATR")
print(f"  SL: {SL_MULT_LONG}×ATR")
print(f"  Risk/Reward Ratio: 1:{TP_MULT_LONG/SL_MULT_LONG:.2f}")
print()
print("V8_BEARISH SHORT PARAMETERS:")
print(f"  TP: {TP_MULT_SHORT}×ATR")
print(f"  SL: {SL_MULT_SHORT}×ATR")
print(f"  Risk/Reward Ratio: 1:{SL_MULT_SHORT/TP_MULT_SHORT:.1f}")
print()

# ================================================================================
# PASO 1: CARGAR DATOS
# ================================================================================

print("="*80)
print("PASO 1: CARGANDO DATOS")
print("="*80)
print()

df = pd.read_csv(DATA_FILE)
df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
df = df.sort_values('timestamp').reset_index(drop=True)
df = df.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Volume'})

print(f"✓ {len(df):,} candles cargados")
print(f"  Período: {df['timestamp'].min()} a {df['timestamp'].max()}")
print()

# ================================================================================
# PASO 2: CALCULAR INDICADORES ESENCIALES
# ================================================================================

print("="*80)
print("PASO 2: CALCULANDO INDICADORES ESENCIALES")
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
df['rsi'] = talib.RSI(closes, timeperiod=14)
df['macd'], _, _ = talib.MACD(closes)
df['Volume_MA24'] = df['Volume'].rolling(24).mean()

print("✓ Indicadores calculados:")
print("  • EMA50, EMA200 (tendencia)")
print("  • ADX, Plus_DI, Minus_DI (direccionalidad)")
print("  • ATR (volatilidad)")
print("  • RSI, MACD (momentum)")
print()

# ================================================================================
# PASO 3: DEFINIR SEÑALES DE REGIME
# ================================================================================

print("="*80)
print("PASO 3: DEFINIENDO SEÑALES DE REGIME")
print("="*80)
print()

# BULLISH regime: Close > EMA200 AND ADX > 25
df['is_bullish'] = (df['Close'] > df['ema_200']) & (df['adx'] > 25)

# LATERAL regime: ADX <= 25
df['is_lateral'] = df['adx'] <= 25

# BEARISH regime: Close < EMA200 AND ADX > 25 AND Minus_DI > Plus_DI
df['is_bearish'] = (df['Close'] < df['ema_200']) & (df['adx'] > 25) & (df['minus_di'] > df['plus_di'])

bullish_candles = df['is_bullish'].sum()
lateral_candles = df['is_lateral'].sum()
bearish_candles = df['is_bearish'].sum()

print(f"Distribución de regímenes:")
print(f"  BULLISH (Close>EMA200 & ADX>25): {bullish_candles:,} candles ({bullish_candles/len(df)*100:.1f}%)")
print(f"  LATERAL (ADX<=25): {lateral_candles:,} candles ({lateral_candles/len(df)*100:.1f}%)")
print(f"  BEARISH (Close<EMA200 & ADX>25 & Minus>Plus): {bearish_candles:,} candles ({bearish_candles/len(df)*100:.1f}%)")
print()

# ================================================================================
# PASO 4: SIMULAR TRADES CON V8 + V8_BEARISH
# ================================================================================

print("="*80)
print("PASO 4: SIMULANDO TRADES CON HYBRID ENSEMBLE")
print("="*80)
print()

trades = []
capital = CAPITAL
position_active = False
position_type = None  # 'LONG' or 'SHORT'
entry_price = None
entry_atr = None
entry_idx = None
entry_time = None
position_size = 0

for idx in range(len(df)):
    current_row = df.iloc[idx]
    current_price = current_row['Close']
    current_atr = current_row['atr']

    if pd.isna(current_atr) or current_atr == 0:
        continue

    # ========== CLOSE EXISTING POSITION ==========
    if position_active:
        is_regime_change = False
        should_close = False
        exit_reason = None
        exit_price = None

        if position_type == 'LONG':
            # For LONG: TP below (short went up), SL above (short went down)
            tp_price = entry_price + (entry_atr * TP_MULT_LONG)
            sl_price = entry_price - (entry_atr * SL_MULT_LONG)

            # Check if regime changed from BULLISH/LATERAL to BEARISH
            if current_row['is_bearish']:
                is_regime_change = True
                exit_price = current_price
                exit_reason = 'REGIME_CHANGE'

            # Check TP/SL
            elif current_price >= tp_price:
                exit_price = tp_price
                exit_reason = 'TP_HIT'
                should_close = True
            elif current_price <= sl_price:
                exit_price = sl_price
                exit_reason = 'SL_HIT'
                should_close = True

        elif position_type == 'SHORT':
            # For SHORT: TP above (short went down), SL below (short went up)
            tp_price = entry_price - (entry_atr * TP_MULT_SHORT)
            sl_price = entry_price + (entry_atr * SL_MULT_SHORT)

            # Check if regime changed from BEARISH to BULLISH/LATERAL
            if current_row['is_bullish'] or current_row['is_lateral']:
                is_regime_change = True
                exit_price = current_price
                exit_reason = 'REGIME_CHANGE'

            # Check TP/SL
            elif current_price <= tp_price:
                exit_price = tp_price
                exit_reason = 'TP_HIT'
                should_close = True
            elif current_price >= sl_price:
                exit_price = sl_price
                exit_reason = 'SL_HIT'
                should_close = True

        # Close if TP/SL hit or regime change
        if is_regime_change or should_close:
            if position_type == 'LONG':
                profit = (exit_price - entry_price) * position_size
            else:  # SHORT
                profit = (entry_price - exit_price) * position_size

            capital += profit

            trades.append({
                'entry_time': entry_time,
                'entry_price': entry_price,
                'entry_atr': entry_atr,
                'exit_time': current_row['timestamp'],
                'exit_price': exit_price,
                'profit': profit,
                'profit_pct': (profit / (entry_price * position_size)) * 100 if position_size > 0 else 0,
                'position_type': position_type,
                'exit_reason': exit_reason,
                'bars_held': idx - entry_idx
            })

            position_active = False
            position_type = None

    # ========== OPEN NEW POSITION ==========
    if not position_active:
        # LONG signal: BULLISH or LATERAL regime
        if current_row['is_bullish'] or current_row['is_lateral']:
            sl_distance = current_atr * SL_MULT_LONG
            position_size = (capital * RISK_PER_TRADE) / sl_distance

            position_active = True
            position_type = 'LONG'
            entry_price = current_price
            entry_atr = current_atr
            entry_idx = idx
            entry_time = current_row['timestamp']

        # SHORT signal: BEARISH regime
        elif current_row['is_bearish']:
            sl_distance = current_atr * SL_MULT_SHORT
            position_size = (capital * RISK_PER_TRADE) / sl_distance

            position_active = True
            position_type = 'SHORT'
            entry_price = current_price
            entry_atr = current_atr
            entry_idx = idx
            entry_time = current_row['timestamp']

# Close final position if still active
if position_active:
    final_price = df.iloc[-1]['Close']
    if position_type == 'LONG':
        profit = (final_price - entry_price) * position_size
    else:
        profit = (entry_price - final_price) * position_size

    capital += profit
    trades.append({
        'entry_time': entry_time,
        'entry_price': entry_price,
        'entry_atr': entry_atr,
        'exit_time': df.iloc[-1]['timestamp'],
        'exit_price': final_price,
        'profit': profit,
        'profit_pct': (profit / (entry_price * position_size)) * 100 if position_size > 0 else 0,
        'position_type': position_type,
        'exit_reason': 'END_OF_DATA',
        'bars_held': len(df) - entry_idx
    })

trades_df = pd.DataFrame(trades)

print(f"✓ Simulación completada")
print(f"  Trades generados: {len(trades_df)}")
print(f"  Capital final: ${capital:,.2f}")
print()

# ================================================================================
# PASO 5: CALCULAR MÉTRICAS
# ================================================================================

print("="*80)
print("PASO 5: CALCULANDO MÉTRICAS")
print("="*80)
print()

if len(trades_df) > 0:
    total_pnl = trades_df['profit'].sum()
    winning_trades = (trades_df['profit'] > 0).sum()
    losing_trades = (trades_df['profit'] < 0).sum()
    win_rate = (winning_trades / len(trades_df) * 100) if len(trades_df) > 0 else 0

    avg_win = trades_df[trades_df['profit'] > 0]['profit'].mean() if winning_trades > 0 else 0
    avg_loss = abs(trades_df[trades_df['profit'] < 0]['profit'].mean()) if losing_trades > 0 else 0

    profit_factor = (trades_df[trades_df['profit'] > 0]['profit'].sum() / abs(trades_df[trades_df['profit'] < 0]['profit'].sum())) if losing_trades > 0 else 0

    sharpe_ratio = 0
    if len(trades_df) > 1:
        returns = trades_df['profit'] / CAPITAL
        sharpe_ratio = returns.mean() / returns.std() if returns.std() > 0 else 0

    max_drawdown = 0
    running_max = CAPITAL
    for trade in trades:
        running_capital = CAPITAL
        for t in trades[:trades.index(trade) + 1]:
            running_capital += t['profit']
        running_max = max(running_max, running_capital)
        drawdown = (running_capital - running_max) / running_max * 100
        max_drawdown = min(max_drawdown, drawdown)

    largest_win = trades_df['profit'].max()
    largest_loss = trades_df['profit'].min()

    # Separate LONG and SHORT trades
    long_trades = trades_df[trades_df['position_type'] == 'LONG']
    short_trades = trades_df[trades_df['position_type'] == 'SHORT']

    print(f"\n📊 RESUMEN GENERAL:")
    print(f"  Total Trades: {len(trades_df)}")
    print(f"  Winning Trades: {winning_trades}")
    print(f"  Losing Trades: {losing_trades}")
    print(f"  Win Rate: {win_rate:.1f}%")
    print(f"  Avg Win: ${avg_win:.2f}")
    print(f"  Avg Loss: ${avg_loss:.2f}")
    print(f"  Profit Factor: {profit_factor:.2f}")
    print(f"  Total PnL: ${total_pnl:,.2f}")
    print(f"  Capital Final: ${capital:,.2f}")
    print(f"  ROI: {((capital - CAPITAL) / CAPITAL * 100):.2f}%")
    print(f"  Sharpe Ratio: {sharpe_ratio:.2f}")
    print(f"  Max Drawdown: {max_drawdown:.2f}%")
    print(f"  Largest Win: ${largest_win:.2f}")
    print(f"  Largest Loss: ${largest_loss:.2f}")

    if len(long_trades) > 0:
        print(f"\n📈 LONG TRADES (V8 - BULLISH/LATERAL):")
        print(f"  Count: {len(long_trades)}")
        print(f"  Win Rate: {(long_trades['profit'] > 0).sum() / len(long_trades) * 100:.1f}%")
        print(f"  Total PnL: ${long_trades['profit'].sum():,.2f}")
        print(f"  Avg PnL: ${long_trades['profit'].mean():.2f}")

    if len(short_trades) > 0:
        print(f"\n📉 SHORT TRADES (V8_BEARISH):")
        print(f"  Count: {len(short_trades)}")
        print(f"  Win Rate: {(short_trades['profit'] > 0).sum() / len(short_trades) * 100:.1f}%")
        print(f"  Total PnL: ${short_trades['profit'].sum():,.2f}")
        print(f"  Avg PnL: ${short_trades['profit'].mean():.2f}")

# ================================================================================
# PASO 6: GUARDAR RESULTADOS
# ================================================================================

print("\n" + "="*80)
print("PASO 6: GUARDANDO RESULTADOS")
print("="*80)
print()

trades_df.to_csv(f'{OUTPUT_DIR}hybrid_ensemble_trades.csv', index=False)
print(f"✓ Trades guardados: {OUTPUT_DIR}hybrid_ensemble_trades.csv")

metrics = {
    'timestamp': datetime.now().isoformat(),
    'strategy': 'HYBRID_ENSEMBLE',
    'capital_inicial': float(CAPITAL),
    'capital_final': float(capital),
    'risk_per_trade': float(RISK_PER_TRADE),
    'metrics': {
        'total_trades': int(len(trades_df)),
        'winning_trades': int(winning_trades),
        'losing_trades': int(losing_trades),
        'win_rate': float(win_rate),
        'total_pnl': float(total_pnl),
        'avg_pnl': float(total_pnl / len(trades_df)) if len(trades_df) > 0 else 0.0,
        'total_pnl_pct': float((total_pnl / CAPITAL) * 100),
        'profit_factor': float(profit_factor),
        'sharpe_ratio': float(sharpe_ratio),
        'max_drawdown': float(max_drawdown),
        'largest_win': float(largest_win),
        'largest_loss': float(largest_loss)
    },
    'long_trades': {
        'count': int(len(long_trades)),
        'win_rate': float((long_trades['profit'] > 0).sum() / len(long_trades) * 100) if len(long_trades) > 0 else 0.0,
        'total_pnl': float(long_trades['profit'].sum()) if len(long_trades) > 0 else 0.0
    } if len(long_trades) > 0 else None,
    'short_trades': {
        'count': int(len(short_trades)),
        'win_rate': float((short_trades['profit'] > 0).sum() / len(short_trades) * 100) if len(short_trades) > 0 else 0.0,
        'total_pnl': float(short_trades['profit'].sum()) if len(short_trades) > 0 else 0.0
    } if len(short_trades) > 0 else None
}

with open(f'{OUTPUT_DIR}hybrid_ensemble_metrics.json', 'w') as f:
    json.dump(metrics, f, indent=2)
print(f"✓ Métricas guardadas: {OUTPUT_DIR}hybrid_ensemble_metrics.json")

print()
print("="*80)
print("✅ BACKTEST COMPLETADO")
print("="*80)

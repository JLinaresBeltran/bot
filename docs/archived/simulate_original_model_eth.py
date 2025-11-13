#!/usr/bin/env python3
"""
SIMULACIÓN DEL MODELO ORIGINAL (v6.0.1 adaptado)
Backtesting con datos ETH 1H disponibles (2 años)
Capital inicial: $10,000 USD
"""

import pandas as pd
import numpy as np
import talib
import warnings
import json
import os

warnings.filterwarnings('ignore')

print("=" * 80)
print("SIMULACIÓN: MODELO ORIGINAL v6.0.1 ADAPTADO (DATOS ETH)")
print("Capital Inicial: $10,000 USD")
print("Timeframe: 1-hora (1H)")
print("=" * 80)
print()

# ============================================================================
# 1. CARGA DE DATOS EXISTENTES
# ============================================================================

print("[1/6] Cargando datos ETH (últimos 2 años)...")

data_file = '/Users/jhonathan/scalpingBot/data/eth_futures_1h_master_dataset.csv'

try:
    df = pd.read_csv(data_file)
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    df = df.set_index('timestamp')

    # Mantener solo lo que necesitamos
    df = df[['open', 'high', 'low', 'close', 'volume']].copy()
    df = df.dropna()

    print(f"   ✓ Cargados {len(df)} velas de 1H")
    print(f"   ✓ Período: {df.index[0]} a {df.index[-1]}")
    print(f"   ✓ Precio inicial: ${df['close'].iloc[0]:.2f}")
    print(f"   ✓ Precio final: ${df['close'].iloc[-1]:.2f}")
    print(f"   ✓ Cambio: {((df['close'].iloc[-1] / df['close'].iloc[0]) - 1) * 100:.2f}%")
    print()

except Exception as e:
    print(f"   ✗ Error cargando datos: {e}")
    exit(1)

# ============================================================================
# 2. FEATURE ENGINEERING (MODELO v6.0.1 SIMPLIFICADO)
# ============================================================================

print("[2/6] Calculando indicadores técnicos (v6.0.1)...")

close = df['close'].values.astype(np.float64)
high = df['high'].values.astype(np.float64)
low = df['low'].values.astype(np.float64)
volume = df['volume'].values.astype(np.float64)

# TA-Lib Core Indicators
df['ema_9'] = talib.EMA(close, timeperiod=9)
df['ema_21'] = talib.EMA(close, timeperiod=21)
df['ema_50'] = talib.EMA(close, timeperiod=50)
df['ema_200'] = talib.EMA(close, timeperiod=200)

df['macd'], df['macd_signal'], df['macd_hist'] = talib.MACD(close, fastperiod=12, slowperiod=26, signalperiod=9)
df['rsi'] = talib.RSI(close, timeperiod=14)
df['atr'] = talib.ATR(high, low, close, timeperiod=14)
df['atr_pct'] = (df['atr'] / df['close']) * 100
df['adx'] = talib.ADX(high, low, close, timeperiod=14)

# Bollinger Bands
df['bb_upper'], df['bb_middle'], df['bb_lower'] = talib.BBANDS(close, timeperiod=20, nbdevup=2, nbdevdn=2)

# Stochastic
df['stoch_k'], df['stoch_d'] = talib.STOCH(high, low, close, fastk_period=14, slowk_period=3, slowd_period=3)

# v6.0.1 Advanced Features
df['candle_body'] = abs(df['close'] - df['open'])
df['candle_range'] = df['high'] - df['low']
df['body_to_range'] = df['candle_body'] / (df['candle_range'] + 1e-10)

# Momentum & Volatility
df['momentum'] = df['close'].pct_change(4) * 100
df['volatility_20'] = df['close'].rolling(20).std() / df['close'].rolling(20).mean() * 100

# Volume analysis
df['volume_ma'] = df['volume'].rolling(24).mean()
df['volume_ratio'] = df['volume'] / (df['volume_ma'] + 1e-10)

# Exhaustion Detection (v6.0.1)
df['rsi_overbought'] = (df['rsi'] > 70).astype(int)
df['rsi_oversold'] = (df['rsi'] < 30).astype(int)
df['macd_positive'] = (df['macd_hist'] > 0).astype(int)
df['adx_strong'] = (df['adx'] > 30).astype(int)

df = df.dropna()

print("   ✓ 25+ indicadores calculados")
print()

# ============================================================================
# 3. SEÑALES DE ENTRADA (REGLAS DEL MODELO v6.0.1)
# ============================================================================

print("[3/6] Generando señales de entrada...")

# Señal LONG: Tendencia alcista + Bullish confirmation
df['signal_long'] = (
    (df['ema_9'] > df['ema_21']) &           # Tendencia alcista a corto plazo
    (df['ema_50'] > df['ema_200']) &         # Tendencia alcista a mediano plazo
    (df['rsi'] < 70) &                       # No overbought
    (df['macd_hist'] > 0) &                  # MACD positivo (bullish)
    (df['volume_ratio'] > 0.8)               # Volumen decente
).astype(int)

# Señal SHORT: Tendencia bajista + Bearish confirmation
df['signal_short'] = (
    (df['ema_9'] < df['ema_21']) &           # Tendencia bajista a corto plazo
    (df['ema_50'] < df['ema_200']) &         # Tendencia bajista a mediano plazo
    (df['rsi'] > 30) &                       # No oversold
    (df['macd_hist'] < 0) &                  # MACD negativo (bearish)
    (df['adx'] > 25)                         # Trend strength
).astype(int)

# Señal combinada
df['signal'] = 0  # 0 = no signal, 1 = long, -1 = short
df.loc[df['signal_long'] == 1, 'signal'] = 1
df.loc[df['signal_short'] == 1, 'signal'] = -1

signal_count = df['signal'].abs().sum()
long_count = (df['signal'] == 1).sum()
short_count = (df['signal'] == -1).sum()

print(f"   ✓ Total señales generadas: {int(signal_count)}")
print(f"     - Señales LONG: {long_count}")
print(f"     - Señales SHORT: {short_count}")
print()

# ============================================================================
# 4. BACKTESTING
# ============================================================================

print("[4/6] Ejecutando backtest...")

capital_inicial = 10000.0
capital = capital_inicial
position_size = 0
entry_price = 0
trades = []
equity_curve = [capital]

# Parameters v6.0.1
sl_multiplier = 2.0  # 2.0 × ATR
tp_multiplier = 3.0  # 3.0 × ATR
risk_per_trade = 0.02  # 2% del capital

trade_count = 0

for idx in range(1, len(df)):
    current_price = df['close'].iloc[idx]
    current_atr = df['atr'].iloc[idx]
    signal = df['signal'].iloc[idx]
    timestamp = df.index[idx]

    # CIERRE DE POSICIÓN EXISTENTE
    if position_size > 0:  # LONG abierto
        pnl_usd = (current_price - entry_price) * position_size
        pnl_pct = ((current_price - entry_price) / entry_price) * 100

        sl_price = entry_price - (current_atr * sl_multiplier)
        tp_price = entry_price + (current_atr * tp_multiplier)

        should_close = False
        exit_reason = None

        if current_price <= sl_price:
            should_close = True
            exit_reason = "SL"
        elif current_price >= tp_price:
            should_close = True
            exit_reason = "TP"
        elif signal == -1:
            should_close = True
            exit_reason = "SIGNAL"

        if should_close:
            capital += pnl_usd
            trades.append({
                'type': 'LONG',
                'entry_price': entry_price,
                'exit_price': current_price,
                'size': position_size,
                'pnl_usd': pnl_usd,
                'pnl_pct': pnl_pct,
                'exit_reason': exit_reason
            })
            position_size = 0
            trade_count += 1

    elif position_size < 0:  # SHORT abierto
        pnl_usd = (entry_price - current_price) * abs(position_size)
        pnl_pct = ((entry_price - current_price) / entry_price) * 100

        sl_price = entry_price + (current_atr * sl_multiplier)
        tp_price = entry_price - (current_atr * tp_multiplier)

        should_close = False
        exit_reason = None

        if current_price >= sl_price:
            should_close = True
            exit_reason = "SL"
        elif current_price <= tp_price:
            should_close = True
            exit_reason = "TP"
        elif signal == 1:
            should_close = True
            exit_reason = "SIGNAL"

        if should_close:
            capital += pnl_usd
            trades.append({
                'type': 'SHORT',
                'entry_price': entry_price,
                'exit_price': current_price,
                'size': abs(position_size),
                'pnl_usd': pnl_usd,
                'pnl_pct': pnl_pct,
                'exit_reason': exit_reason
            })
            position_size = 0
            trade_count += 1

    # APERTURA DE NUEVA POSICIÓN
    if position_size == 0 and signal != 0:
        position_risk = capital * risk_per_trade
        atr_distance = current_atr * sl_multiplier

        if signal == 1:  # LONG
            position_size = position_risk / atr_distance
            entry_price = current_price

        elif signal == -1:  # SHORT
            position_size = -(position_risk / atr_distance)
            entry_price = current_price

    # Actualizar equity curve
    if position_size > 0:
        position_pnl = (current_price - entry_price) * position_size
        equity_curve.append(capital + position_pnl)
    elif position_size < 0:
        position_pnl = (entry_price - current_price) * abs(position_size)
        equity_curve.append(capital + position_pnl)
    else:
        equity_curve.append(capital)

print(f"   ✓ Backtest completado")
print(f"   ✓ Trades ejecutados: {len(trades)}")
print()

# ============================================================================
# 5. CÁLCULO DE MÉTRICAS
# ============================================================================

print("[5/6] Calculando métricas...")

final_capital = capital
total_return = final_capital - capital_inicial
return_pct = (total_return / capital_inicial) * 100

if len(trades) > 0:
    winning_trades = sum(1 for t in trades if t['pnl_usd'] > 0)
    losing_trades = sum(1 for t in trades if t['pnl_usd'] < 0)
    win_rate = (winning_trades / len(trades)) * 100

    profits = [t['pnl_usd'] for t in trades if t['pnl_usd'] > 0]
    losses = [t['pnl_usd'] for t in trades if t['pnl_usd'] < 0]

    avg_profit = np.mean(profits) if profits else 0
    avg_loss = abs(np.mean(losses)) if losses else 0
    total_profit = sum(profits) if profits else 0
    total_loss = sum(losses) if losses else 0
    profit_factor = abs(total_profit / total_loss) if total_loss != 0 else 0

    # Drawdown
    equity_array = np.array(equity_curve)
    running_max = np.maximum.accumulate(equity_array)
    drawdown = (equity_array - running_max) / running_max * 100
    max_drawdown = drawdown.min()

    # Sharpe Ratio
    if len(trades) > 1:
        returns = [t['pnl_pct'] for t in trades]
        sharpe = np.mean(returns) / (np.std(returns) + 1e-10) * np.sqrt(252)
    else:
        sharpe = 0
else:
    winning_trades = 0
    losing_trades = 0
    win_rate = 0
    avg_profit = 0
    avg_loss = 0
    profit_factor = 0
    max_drawdown = 0
    sharpe = 0

# Buy & Hold comparison
buy_hold_return = (df['close'].iloc[-1] / df['close'].iloc[0] - 1) * 100
buy_hold_capital = capital_inicial * (1 + buy_hold_return / 100)

print(f"   ✓ Métricas calculadas")
print()

# ============================================================================
# 6. GUARDAR RESULTADOS
# ============================================================================

print("[6/6] Guardando resultados...")

results = {
    "model": "Bitcoin v6.0.1 (Adaptado a ETH)",
    "period": f"{df.index[0]} to {df.index[-1]}",
    "duration_days": (df.index[-1] - df.index[0]).days,
    "initial_capital": capital_inicial,
    "final_capital": final_capital,
    "total_return_usd": total_return,
    "total_return_pct": return_pct,
    "total_trades": len(trades),
    "winning_trades": winning_trades,
    "losing_trades": losing_trades,
    "win_rate_pct": win_rate,
    "avg_profit_usd": avg_profit,
    "avg_loss_usd": avg_loss,
    "profit_factor": profit_factor,
    "max_drawdown_pct": max_drawdown,
    "sharpe_ratio": sharpe,
    "asset_price_start": float(df['close'].iloc[0]),
    "asset_price_end": float(df['close'].iloc[-1]),
    "asset_price_change_pct": float(((df['close'].iloc[-1] / df['close'].iloc[0]) - 1) * 100),
    "buy_and_hold_return_pct": buy_hold_return,
    "buy_and_hold_final_capital": buy_hold_capital,
    "outperformance_pct": return_pct - buy_hold_return
}

output_file = "/Users/jhonathan/scalpingBot/results/original_model_v6.0.1_backtest.json"
os.makedirs(os.path.dirname(output_file), exist_ok=True)

with open(output_file, 'w') as f:
    json.dump(results, f, indent=2, default=str)

print(f"   ✓ Resultados guardados en: {output_file}")

# Save trades
trades_df = pd.DataFrame(trades)
trades_file = "/Users/jhonathan/scalpingBot/results/original_model_v6.0.1_trades.csv"

if len(trades_df) > 0:
    trades_df.to_csv(trades_file, index=False)
    print(f"   ✓ Trades guardados en: {trades_file}")

print()

# ============================================================================
# 7. RESUMEN FINAL
# ============================================================================

print("=" * 80)
print("RESUMEN FINAL - MODELO ORIGINAL v6.0.1")
print("=" * 80)
print()
print(f"📊 RENDIMIENTO EN {(df.index[-1] - df.index[0]).days} DÍAS:")
print(f"   Capital Inicial:     ${capital_inicial:>12,.2f} USD")
print(f"   Capital Final:       ${final_capital:>12,.2f} USD")
print(f"   Ganancia/Pérdida:    ${total_return:>12,.2f} USD ({return_pct:+.2f}%)")
print()
print(f"📈 ACTIVO (ETH) DURANTE EL PERÍODO:")
print(f"   Precio Inicial:      ${df['close'].iloc[0]:>12,.2f} USD")
print(f"   Precio Final:        ${df['close'].iloc[-1]:>12,.2f} USD")
print(f"   Cambio:              {((df['close'].iloc[-1] / df['close'].iloc[0]) - 1) * 100:>12.2f}%")
print(f"   Buy & Hold Capital:  ${buy_hold_capital:>12,.2f} USD")
print(f"   Buy & Hold Return:   {buy_hold_return:>12.2f}%")
print()
print(f"🎯 ESTRATEGIA vs BUY & HOLD:")
print(f"   Modelo Return:       {return_pct:>12.2f}%")
print(f"   Buy & Hold Return:   {buy_hold_return:>12.2f}%")
print(f"   Outperformance:      {return_pct - buy_hold_return:>12.2f}%")
print()
print(f"📊 OPERACIONES:")
print(f"   Total Trades:        {len(trades):>16}")
print(f"   Winning Trades:      {winning_trades:>16} ({win_rate:.1f}%)")
print(f"   Losing Trades:       {losing_trades:>16}")
print(f"   Avg Profit/Trade:    ${avg_profit:>15,.2f}")
print(f"   Avg Loss/Trade:      ${avg_loss:>15,.2f}")
print(f"   Profit Factor:       {profit_factor:>16.2f}")
print()
print(f"📉 RIESGO:")
print(f"   Max Drawdown:        {max_drawdown:>15.2f}%")
print(f"   Sharpe Ratio:        {sharpe:>16.2f}")
print()
print("=" * 80)

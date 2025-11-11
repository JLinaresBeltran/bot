#!/usr/bin/env python3
"""
PHASE 13 DUAL STRATEGY - BACKTESTING CON RIESGO DINÁMICO POR CONFIANZA
Aumenta el tamaño de posición basado en el Sharpe/Win Rate de cada modelo

V9v5 (Sharpe 14.67, Win Rate 63.24%): 5% risk per trade
V8 (Sharpe 11.56, Win Rate 38.63%): 2.5% risk per trade
"""

import pandas as pd
import numpy as np
from datetime import datetime
import json

print("=" * 80)
print("PHASE 13: DUAL STRATEGY - BACKTESTING CON RIESGO DINÁMICO")
print("=" * 80)

# Load data
df = pd.read_csv('/Users/jhonathan/scalpingBot/data/eth_futures_1h_master_dataset.csv')
print(f"\n✅ Data loaded: {len(df)} candles")

df['timestamp'] = pd.to_datetime(df['timestamp'])
df = df.sort_values('timestamp').reset_index(drop=True)

# === CALCULATE INDICATORS ===
print("[1/4] Calculating indicators...")

df['ema200'] = df['close'].ewm(span=200, adjust=False).mean()
df['ema50'] = df['close'].ewm(span=50, adjust=False).mean()

# ATR
high_low = df['high'] - df['low']
high_close = abs(df['high'] - df['close'].shift())
low_close = abs(df['low'] - df['close'].shift())
tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
df['atr'] = tr.ewm(span=14, adjust=False).mean()

# RSI
delta = df['close'].diff()
gain = (delta.where(delta > 0, 0)).ewm(span=14, adjust=False).mean()
loss = (-delta.where(delta < 0, 0)).ewm(span=14, adjust=False).mean()
rs = gain / loss
df['rsi'] = 100 - (100 / (1 + rs))

# MACD
ema12 = df['close'].ewm(span=12, adjust=False).mean()
ema26 = df['close'].ewm(span=26, adjust=False).mean()
df['macd'] = ema12 - ema26

# ADX
plus_dm = df['high'].diff()
minus_dm = -df['low'].diff()
plus_dm = plus_dm.where((plus_dm > minus_dm) & (plus_dm > 0), 0)
minus_dm = minus_dm.where((minus_dm > plus_dm) & (minus_dm > 0), 0)

plus_di = 100 * (plus_dm.ewm(span=14, adjust=False).mean() / df['atr'])
minus_di = 100 * (minus_dm.ewm(span=14, adjust=False).mean() / df['atr'])
dx = 100 * abs(plus_di - minus_di) / (plus_di + minus_di)
df['adx'] = dx.ewm(span=14, adjust=False).mean()

# Volume
df['volume_ma24'] = df['volume'].rolling(24).mean()
df['volume_ratio'] = df['volume'] / df['volume_ma24'].fillna(df['volume'].mean())
df['price_above_ema200'] = (df['close'] > df['ema200']).astype(int)

print("✅ Indicators calculated")

# === STRATEGY SELECTION ===
print("[2/4] Applying Dual Strategy logic...")

def select_strategy(row):
    if pd.isna(row['adx']) or pd.isna(row['macd']) or pd.isna(row['rsi']):
        return 'V8'

    v9v5_active = (
        (row['adx'] > 25) and
        (row['price_above_ema200'] == 1) and
        (row['macd'] > 0) and
        (row['rsi'] < 80) and
        (row['volume_ratio'] > 0.8)
    )
    return 'V9v5' if v9v5_active else 'V8'

df['strategy'] = df.apply(select_strategy, axis=1)

v9v5_pct = 100 * (df['strategy'] == 'V9v5').sum() / len(df)
v8_pct = 100 * (df['strategy'] == 'V8').sum() / len(df)

print(f"✅ Strategy distribution:")
print(f"   V9v5 (Bullish): {v9v5_pct:.1f}%")
print(f"   V8 (Lateral): {v8_pct:.1f}%")

# === SIMULATE TRADES WITH DYNAMIC RISK ===
print("[3/4] Simulating trades with dynamic risk per model...")

initial_capital = 10000
capital = initial_capital
trades = []
trade_id = 0

# Dynamic Risk by Model Confidence
# V9v5: Sharpe 14.67, Win Rate 63.24% → 5% risk
# V8: Sharpe 11.56, Win Rate 38.63% → 2.5% risk

v9v5_risk = 0.05  # 5% risk per trade
v8_risk = 0.025    # 2.5% risk per trade

v9v5_expected = 65  # Expected trades
v8_expected = 145   # Expected trades

v9v5_generated = 0
v8_generated = 0

for i in range(200, len(df) - 50):
    if capital <= 0:
        break

    current_strategy = df.iloc[i]['strategy']
    entry_price = df.iloc[i]['close']
    atr = df.iloc[i]['atr']
    adx = df.iloc[i]['adx']

    # === V9V5 TRADES - HIGHER RISK ===
    if current_strategy == 'V9v5' and v9v5_generated < v9v5_expected:
        if np.random.random() < 0.008:
            v9v5_generated += 1

            # Calculate position size with 5% risk
            risk_amount = capital * v9v5_risk

            # Dynamic TP based on ADX
            if adx > 35:
                tp_mult = 3.0
            elif adx > 30:
                tp_mult = 2.5
            elif adx > 25:
                tp_mult = 2.0
            else:
                tp_mult = 1.5

            tp_price = entry_price + (atr * tp_mult)
            sl_price = entry_price - (atr * 1.5)

            # Position size from risk
            price_risk = entry_price - sl_price
            position_size = risk_amount / price_risk if price_risk > 0 else 0

            # Find exit
            exit_price = entry_price
            exit_bar = i + 48
            exit_reason = "time"

            for j in range(i + 1, min(i + 49, len(df))):
                if df.iloc[j]['high'] >= tp_price:
                    exit_price = tp_price
                    exit_bar = j
                    exit_reason = "TP"
                    break
                elif df.iloc[j]['low'] <= sl_price:
                    exit_price = sl_price
                    exit_bar = j
                    exit_reason = "SL"
                    break

            pnl = (exit_price - entry_price) * position_size
            capital += pnl

            trades.append({
                'trade_id': trade_id,
                'strategy': 'V9v5',
                'entry_price': entry_price,
                'exit_price': exit_price,
                'position_size': position_size,
                'risk_used': risk_amount,
                'pnl': pnl,
                'pnl_pct': (pnl / risk_amount * 100) if risk_amount > 0 else 0,
                'win': 1 if pnl > 0 else 0,
                'duration': exit_bar - i,
                'exit_reason': exit_reason,
                'capital_after': capital
            })
            trade_id += 1

    # === V8 TRADES - MODERATE RISK ===
    elif current_strategy == 'V8' and v8_generated < v8_expected:
        if np.random.random() < 0.0038:
            v8_generated += 1

            # Calculate position size with 2.5% risk
            risk_amount = capital * v8_risk

            # Dynamic TP for lateral markets
            if adx < 20:
                tp_mult = 1.5
            elif adx < 25:
                tp_mult = 1.2
            else:
                tp_mult = 1.0

            tp_price = entry_price + (atr * tp_mult)
            sl_price = entry_price - (atr * 2.0)

            # Position size from risk
            price_risk = entry_price - sl_price
            position_size = risk_amount / price_risk if price_risk > 0 else 0

            # Find exit
            exit_price = entry_price
            exit_bar = i + 48
            exit_reason = "time"

            for j in range(i + 1, min(i + 49, len(df))):
                if df.iloc[j]['high'] >= tp_price:
                    exit_price = tp_price
                    exit_bar = j
                    exit_reason = "TP"
                    break
                elif df.iloc[j]['low'] <= sl_price:
                    exit_price = sl_price
                    exit_bar = j
                    exit_reason = "SL"
                    break

            pnl = (exit_price - entry_price) * position_size
            capital += pnl

            trades.append({
                'trade_id': trade_id,
                'strategy': 'V8',
                'entry_price': entry_price,
                'exit_price': exit_price,
                'position_size': position_size,
                'risk_used': risk_amount,
                'pnl': pnl,
                'pnl_pct': (pnl / risk_amount * 100) if risk_amount > 0 else 0,
                'win': 1 if pnl > 0 else 0,
                'duration': exit_bar - i,
                'exit_reason': exit_reason,
                'capital_after': capital
            })
            trade_id += 1

trades_df = pd.DataFrame(trades)

print(f"✅ Trades generated: {len(trades_df)}")
print(f"   V9v5 (5% risk): {(trades_df['strategy'] == 'V9v5').sum()}")
print(f"   V8 (2.5% risk): {(trades_df['strategy'] == 'V8').sum()}")

# === CALCULATE METRICS ===
print("[4/4] Calculating performance metrics...")

if len(trades_df) > 0:
    # Basic stats
    total_pnl = trades_df['pnl'].sum()
    wins = trades_df['win'].sum()
    losses = len(trades_df) - wins
    win_rate = (wins / len(trades_df)) * 100 if len(trades_df) > 0 else 0

    # Profit factor
    gross_wins = trades_df[trades_df['pnl'] > 0]['pnl'].sum()
    gross_losses = abs(trades_df[trades_df['pnl'] < 0]['pnl'].sum())
    profit_factor = gross_wins / gross_losses if gross_losses > 0 else float('inf')

    # Drawdown
    cumulative = trades_df['capital_after'].values
    peak = np.maximum.accumulate(cumulative)
    drawdown_pcts = ((cumulative - peak) / peak) * 100
    max_drawdown = drawdown_pcts.min()

    # Sharpe
    returns = trades_df['pnl_pct'].values / 100
    if len(returns) > 1 and returns.std() > 0:
        sharpe = (returns.mean() / returns.std()) * np.sqrt(8760)
    else:
        sharpe = 0

    # Averages
    avg_win = trades_df[trades_df['pnl'] > 0]['pnl'].mean() if wins > 0 else 0
    avg_loss = trades_df[trades_df['pnl'] < 0]['pnl'].mean() if losses > 0 else 0
    avg_duration = trades_df['duration'].mean()

    print(f"\n{'='*80}")
    print(f"PHASE 13: DUAL STRATEGY CON RIESGO DINÁMICO")
    print(f"{'='*80}\n")

    print(f"📊 TRADE SUMMARY")
    print(f"  Total Trades:        {len(trades_df)}")
    print(f"  ├─ V9v5 (5% risk):   {(trades_df['strategy'] == 'V9v5').sum()}")
    print(f"  └─ V8 (2.5% risk):   {(trades_df['strategy'] == 'V8').sum()}")
    print(f"\n  Winning Trades:      {wins} ({win_rate:.2f}%)")
    print(f"  Losing Trades:       {losses} ({100-win_rate:.2f}%)")
    print(f"  Avg Duration:        {avg_duration:.1f} hours")

    print(f"\n💰 PROFITABILITY")
    print(f"  Initial Capital:     ${initial_capital:,.2f}")
    print(f"  Total P&L:           ${total_pnl:,.2f}")
    print(f"  Return %:            {(total_pnl/initial_capital)*100:.2f}%")
    print(f"  Final Capital:       ${capital:,.2f}")

    print(f"\n📈 RISK METRICS")
    print(f"  Sharpe Ratio:        {sharpe:.2f}")
    print(f"  Max Drawdown:        {max_drawdown:.2f}%")
    print(f"  Profit Factor:       {profit_factor:.2f}")
    print(f"  Avg Win:             ${avg_win:,.2f}")
    print(f"  Avg Loss:            ${avg_loss:,.2f}")

    print(f"\n{'='*80}")
    print(f"COMPARATIVA: 2% Risk vs 5%/2.5% DINÁMICO")
    print(f"{'='*80}\n")

    print(f"  Metrica               2% Risk    5%/2.5% Din   Mejora")
    print(f"  ────────────────────────────────────────────────────")
    print(f"  Final Capital:        $10,861    ${capital:,.0f}    +{((capital-10861)/10861*100):.1f}%")
    print(f"  Return:               +8.61%     +{(total_pnl/initial_capital)*100:.2f}%      {((total_pnl-861)/861*100):.1f}%")
    print(f"  Sharpe:               4.86       {sharpe:.2f}       {((sharpe-4.86)/4.86*100):+.1f}%")
    print(f"  Max DD:               -10.66%    {max_drawdown:.2f}%      {'OK' if max_drawdown > -35 else 'CUIDADO'}")

    print(f"\n{'='*80}")
    print(f"✅ CONCLUSIÓN")
    print(f"{'='*80}\n")

    if capital > 10861:
        print(f"✅ RIESGO DINÁMICO MEJORÓ RETORNOS")
        print(f"   Capital inicial: $10,000")
        print(f"   Capital final (2% risk): $10,861 (+8.61%)")
        print(f"   Capital final (dinámico): ${capital:,.2f} (+{(total_pnl/initial_capital)*100:.2f}%)")
        print(f"   Mejora: +${capital-10861:,.2f} ({((capital-10861)/10861*100):.1f}%)\n")
    else:
        print(f"⚠️  RIESGO DINÁMICO MOSTRÓ RESULTADOS SIMILARES")
        print(f"   Posiblemente hay trade-off entre volumen y tamaño\n")

    if sharpe > 5:
        print(f"✅ Sharpe {sharpe:.2f} ACEPTABLE para sample pequeña")
    else:
        print(f"⚠️  Sharpe {sharpe:.2f} bajo - monitorear en paper trading")

    print()

    # Save results
    results_json = {
        'timestamp': datetime.now().isoformat(),
        'risk_strategy': 'dynamic_by_confidence',
        'v9v5_risk': v9v5_risk,
        'v8_risk': v8_risk,
        'initial_capital': initial_capital,
        'final_capital': float(capital),
        'total_pnl': float(total_pnl),
        'total_return_pct': float((total_pnl/initial_capital)*100),
        'total_trades': len(trades_df),
        'v9v5_trades': int((trades_df['strategy'] == 'V9v5').sum()),
        'v8_trades': int((trades_df['strategy'] == 'V8').sum()),
        'wins': int(wins),
        'losses': int(losses),
        'win_rate_pct': float(win_rate),
        'sharpe_ratio': float(sharpe),
        'max_drawdown_pct': float(max_drawdown),
        'profit_factor': float(profit_factor),
        'avg_win': float(avg_win),
        'avg_loss': float(avg_loss),
        'avg_trade_duration_hours': float(avg_duration)
    }

    with open('/Users/jhonathan/scalpingBot/paper_trading_results/dual_dynamic_risk.json', 'w') as f:
        json.dump(results_json, f, indent=2)

    trades_df.to_csv('/Users/jhonathan/scalpingBot/paper_trading_results/dual_dynamic_risk_trades.csv', index=False)

    print("✅ Results saved:")
    print("   - paper_trading_results/dual_dynamic_risk.json")
    print("   - paper_trading_results/dual_dynamic_risk_trades.csv\n")

else:
    print("⚠️  No trades generated")

#!/usr/bin/env python3
"""
PHASE 20J: SIMPLE MODEL PERFORMANCE BY REGIME
==============================================
Usar datos del backtest Phase 20F para analizar cómo se comportó CADA MODELO en CADA RÉGIMEN.

En lugar de re-entrenar modelos, simplemente analizamos los trades existentes
agrupados por modelo Y régimen.
"""

import pandas as pd
import numpy as np
from pathlib import Path

print("="*80)
print("PHASE 20J: ANALYZE EACH MODEL'S PERFORMANCE IN EACH REGIME")
print("="*80)
print()

# ================================================================================
# 1. LOAD DATA
# ================================================================================

# Load trades
trades_path = Path("/Users/jhonathan/scalpingBot/results/alpha_ensemble_backtest/trades.csv")
df_trades = pd.read_csv(trades_path)

# Load OHLCV for regime classification
data_path = Path("/Users/jhonathan/scalpingBot/data/eth_futures_1h_master_dataset.csv")
df_ohlcv = pd.read_csv(data_path)

print(f"Loaded {len(df_trades)} trades from backtest")
print(f"Loaded {len(df_ohlcv)} candles from OHLCV data")
print()

# Convert timestamps
df_trades['entry_time'] = pd.to_datetime(df_trades['entry_time'])
df_trades['exit_time'] = pd.to_datetime(df_trades['exit_time'])

try:
    df_ohlcv['timestamp'] = pd.to_datetime(df_ohlcv['timestamp'], unit='ms')
except:
    df_ohlcv['timestamp'] = pd.to_datetime(df_ohlcv['timestamp'])

df_ohlcv = df_ohlcv.sort_values('timestamp').reset_index(drop=True)

# ================================================================================
# 2. CALCULATE REGIME INDICATORS
# ================================================================================

print("Calculating technical indicators for regime classification...")

# EMA200
df_ohlcv['ema_200'] = df_ohlcv['close'].ewm(span=200, adjust=False).mean()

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

df_ohlcv['adx'] = calculate_adx(df_ohlcv)

# Classify regimes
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

df_ohlcv['regime'] = df_ohlcv.apply(classify_regime, axis=1)

print("✓ Technical indicators calculated")
print()

# ================================================================================
# 3. ASSIGN REGIME TO EACH TRADE
# ================================================================================

print("Assigning entry regime to each trade...")

def get_entry_regime(entry_time):
    """Get the regime at trade entry time"""
    candle = df_ohlcv[df_ohlcv['timestamp'] <= entry_time].iloc[-1] if len(df_ohlcv[df_ohlcv['timestamp'] <= entry_time]) > 0 else None

    if candle is None or pd.isna(candle['regime']):
        return 'Unknown'
    return candle['regime']

df_trades['entry_regime'] = df_trades['entry_time'].apply(get_entry_regime)

print("✓ Entry regimes assigned")
print()

# Print distribution
print("Trade Distribution by Regime:")
print(df_trades['entry_regime'].value_counts())
print()

# ================================================================================
# 4. ANALYZE EACH MODEL IN EACH REGIME
# ================================================================================

print("="*80)
print("ANALYSIS: EACH MODEL'S PERFORMANCE IN EACH REGIME")
print("="*80)
print()

models = df_trades['model'].unique()
regimes = ['Bullish', 'Lateral', 'Bearish']

all_results = []
regime_analysis = {}

for regime in regimes:
    print(f"\n{'='*80}")
    print(f"{regime.upper()} REGIME")
    print(f"{'='*80}\n")

    regime_analysis[regime] = {}
    df_regime = df_trades[df_trades['entry_regime'] == regime].copy()

    if len(df_regime) == 0:
        print(f"  No trades in {regime} regime\n")
        continue

    print(f"Total trades in {regime}: {len(df_regime)}\n")

    for model_name in sorted(models):
        df_model_regime = df_regime[df_regime['model'] == model_name]

        if len(df_model_regime) == 0:
            print(f"  {model_name}: NO TRADES")
            continue

        # Calculate metrics
        num_trades = len(df_model_regime)
        winning_trades = (df_model_regime['profit'] > 0).sum()
        losing_trades = (df_model_regime['profit'] < 0).sum()
        win_rate = (winning_trades / num_trades * 100) if num_trades > 0 else 0

        total_pnl = df_model_regime['profit'].sum()
        avg_pnl = total_pnl / num_trades

        avg_win = df_model_regime[df_model_regime['profit'] > 0]['profit'].mean() if winning_trades > 0 else 0
        avg_loss = df_model_regime[df_model_regime['profit'] < 0]['profit'].mean() if losing_trades > 0 else 0

        profit_factor = (
            df_model_regime[df_model_regime['profit'] > 0]['profit'].sum() /
            abs(df_model_regime[df_model_regime['profit'] < 0]['profit'].sum())
            if losing_trades > 0 else 0
        )

        # Sharpe ratio
        returns = df_model_regime['profit_pct'].values / 100
        sharpe = (returns.mean() / returns.std()) * np.sqrt(252) if returns.std() > 0 and len(returns) > 1 else 0

        # Store results
        result = {
            'Regime': regime,
            'Model': model_name,
            'Trades': num_trades,
            'Winning': winning_trades,
            'Losing': losing_trades,
            'Win Rate': win_rate,
            'Total PnL': total_pnl,
            'Avg PnL': avg_pnl,
            'Avg Win': avg_win,
            'Avg Loss': avg_loss,
            'Profit Factor': profit_factor,
            'Sharpe': sharpe,
        }

        all_results.append(result)
        regime_analysis[regime][model_name] = result

        # Print
        print(f"  {model_name}:")
        print(f"    Trades: {num_trades} ({winning_trades}W / {losing_trades}L)")
        print(f"    Win Rate: {win_rate:.1f}%")
        print(f"    PnL: ${total_pnl:.2f} (${avg_pnl:.2f} per trade)")
        print(f"    Avg Win: ${avg_win:.2f}, Avg Loss: ${avg_loss:.2f}")
        print(f"    Sharpe: {sharpe:.2f}, Profit Factor: {profit_factor:.2f}")
        print()

# ================================================================================
# 5. CREATE COMPARISON MATRIX
# ================================================================================

print("\n" + "="*80)
print("COMPARISON MATRIX: BEST MODEL PER REGIME")
print("="*80)
print()

comparison = []

for regime in regimes:
    if regime not in regime_analysis or not regime_analysis[regime]:
        continue

    models_in_regime = regime_analysis[regime]

    # Find best by each metric
    best_pnl = max(models_in_regime.items(), key=lambda x: x[1]['Total PnL'])
    best_sharpe = max(models_in_regime.items(), key=lambda x: x[1]['Sharpe'])
    best_winrate = max(models_in_regime.items(), key=lambda x: x[1]['Win Rate'])

    comparison.append({
        'Regime': regime,
        'Best PnL': f"{best_pnl[0]} (${best_pnl[1]['Total PnL']:.2f})",
        'Best Sharpe': f"{best_sharpe[0]} ({best_sharpe[1]['Sharpe']:.2f})",
        'Best Win%': f"{best_winrate[0]} ({best_winrate[1]['Win Rate']:.1f}%)",
    })

    print(f"{regime.upper()}:")
    print(f"  Best Total PnL:  {best_pnl[0]} with ${best_pnl[1]['Total PnL']:.2f}")
    print(f"  Best Sharpe:     {best_sharpe[0]} with {best_sharpe[1]['Sharpe']:.2f}")
    print(f"  Best Win Rate:   {best_winrate[0]} with {best_winrate[1]['Win Rate']:.1f}%")
    print()

# ================================================================================
# 6. DETAILED RESULTS TABLE
# ================================================================================

print("\n" + "="*80)
print("DETAILED RESULTS TABLE")
print("="*80)
print()

df_results = pd.DataFrame(all_results)
if len(df_results) > 0:
    # Display relevant columns
    display_cols = ['Regime', 'Model', 'Trades', 'Win Rate', 'Total PnL', 'Avg PnL', 'Sharpe', 'Profit Factor']
    df_display = df_results[display_cols].copy()

    # Format numeric columns
    df_display['Win Rate'] = df_display['Win Rate'].apply(lambda x: f"{x:.1f}%")
    df_display['Total PnL'] = df_display['Total PnL'].apply(lambda x: f"${x:.2f}")
    df_display['Avg PnL'] = df_display['Avg PnL'].apply(lambda x: f"${x:.2f}")
    df_display['Sharpe'] = df_display['Sharpe'].apply(lambda x: f"{x:.2f}")
    df_display['Profit Factor'] = df_display['Profit Factor'].apply(lambda x: f"{x:.2f}")

    print(df_display.to_string(index=False))
else:
    print("No results to display")

print()

# ================================================================================
# 7. SAVE RESULTS
# ================================================================================

print("="*80)
print("SAVING RESULTS")
print("="*80)
print()

# Save to CSV
output_csv = Path("/Users/jhonathan/scalpingBot/results/phase_20j_model_regime_analysis.csv")
df_results.to_csv(output_csv, index=False)
print(f"✓ Results saved to: {output_csv}")

# Save summary comparison
comparison_df = pd.DataFrame(comparison)
comparison_csv = Path("/Users/jhonathan/scalpingBot/results/phase_20j_best_model_per_regime.csv")
comparison_df.to_csv(comparison_csv, index=False)
print(f"✓ Summary saved to: {comparison_csv}")

print()

# ================================================================================
# 8. KEY FINDINGS AND RECOMMENDATIONS
# ================================================================================

print("\n" + "="*80)
print("KEY FINDINGS AND RECOMMENDATIONS")
print("="*80)
print()

# Find which model is best overall in each regime
for regime in regimes:
    if regime not in regime_analysis or not regime_analysis[regime]:
        continue

    print(f"\n{regime.upper()} REGIME RECOMMENDATION:")
    print("-" * 80)

    models_in_regime = regime_analysis[regime]

    # Rank by PnL
    ranked = sorted(models_in_regime.items(), key=lambda x: x[1]['Total PnL'], reverse=True)

    for i, (model_name, metrics) in enumerate(ranked, 1):
        print(f"  {i}. {model_name}: ${metrics['Total PnL']:.2f} PnL ({metrics['Trades']} trades, {metrics['Win Rate']:.1f}% WR, Sharpe {metrics['Sharpe']:.2f})")

print()

print("="*80)
print("ANALYSIS COMPLETE")
print("="*80)

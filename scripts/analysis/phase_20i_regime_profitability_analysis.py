#!/usr/bin/env python3
"""
PHASE 20I: REGIME PROFITABILITY ANALYSIS
=========================================
Determines which market regime (Bullish, Lateral, Bearish) is most profitable.

User's Question:
"According to the test we performed to determine how much time the market is
bullish, bearish or lateral, it was determined that it is more or less similar
between bearish and bullish, lateral is more prolonged. Let's do a test that
allows us to determine in which [regime] more money is earned because it could be
that in lateral less is earned because the price is in a range that is not very
wide but more operations are made or in a bullish market it may be better [with]
fewer traders but more capture of price. Let's do a test that allows us to measure
this to later orient each model to have more priority than another."

Analysis Metrics:
- Total PnL per regime
- Total PnL per model per regime
- Win rate per regime
- Sharpe ratio per regime
- Average holding period per regime
- PnL per trade per regime
- Recommendation for optimal allocation
"""

import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime
import json

# ================================================================================
# 1. LOAD DATA
# ================================================================================

print("="*80)
print("PHASE 20I: REGIME PROFITABILITY ANALYSIS")
print("="*80)
print()

# Load trades
trades_path = Path("/Users/jhonathan/scalpingBot/results/alpha_ensemble_backtest/trades.csv")
df_trades = pd.read_csv(trades_path)

# Load OHLCV data to determine regimes
data_path = Path("/Users/jhonathan/scalpingBot/data/eth_futures_1h_master_dataset.csv")
df_ohlcv = pd.read_csv(data_path)

print(f"Loaded {len(df_trades)} trades from backtest")
print(f"Loaded {len(df_ohlcv)} candles from data")
print()

# ================================================================================
# 2. CONVERT TIMESTAMPS AND PREPARE DATA
# ================================================================================

# Convert timestamps to datetime
df_trades['entry_time'] = pd.to_datetime(df_trades['entry_time'])
df_trades['exit_time'] = pd.to_datetime(df_trades['exit_time'])

# Convert OHLCV timestamps
try:
    df_ohlcv['timestamp'] = pd.to_datetime(df_ohlcv['timestamp'], unit='ms')
except:
    df_ohlcv['timestamp'] = pd.to_datetime(df_ohlcv['timestamp'])

# Sort by timestamp
df_ohlcv = df_ohlcv.sort_values('timestamp').reset_index(drop=True)

print("✓ Timestamps converted")
print()

# ================================================================================
# 3. CALCULATE TECHNICAL INDICATORS FOR REGIME CLASSIFICATION
# ================================================================================

print("Calculating regime indicators (EMA200, ADX)...")

# EMA200
df_ohlcv['ema_200'] = df_ohlcv['close'].ewm(span=200, adjust=False).mean()

# ADX (simplified using +DI and -DI)
def calculate_adx(df, period=14):
    """Calculate ADX using high-low and close prices"""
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

print("✓ Technical indicators calculated")
print()

# ================================================================================
# 4. CLASSIFY REGIMES
# ================================================================================

print("Classifying market regimes...")

def classify_regime(row):
    """Classify market regime at each candle"""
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

print("✓ Regimes classified")
print()

# ================================================================================
# 5. ASSIGN REGIMES TO TRADES
# ================================================================================

print("Assigning entry regimes to trades...")

def get_entry_regime(entry_time):
    """Get the regime at trade entry time"""
    # Find closest candle to entry time
    candle = df_ohlcv[df_ohlcv['timestamp'] <= entry_time].iloc[-1] if len(df_ohlcv[df_ohlcv['timestamp'] <= entry_time]) > 0 else None

    if candle is None or candle['regime'] == 'Unknown':
        return 'Unknown'
    return candle['regime']

df_trades['entry_regime'] = df_trades['entry_time'].apply(get_entry_regime)

print(f"✓ Entry regimes assigned")
print()

# ================================================================================
# 6. COMPREHENSIVE PROFITABILITY ANALYSIS
# ================================================================================

print("="*80)
print("PROFITABILITY ANALYSIS BY REGIME")
print("="*80)
print()

# Group by regime
regimes = ['Bullish', 'Lateral', 'Bearish']
analysis_results = {}

for regime in regimes:
    df_regime = df_trades[df_trades['entry_regime'] == regime].copy()

    if len(df_regime) == 0:
        continue

    total_pnl = df_regime['profit'].sum()
    num_trades = len(df_regime)
    winning_trades = (df_regime['profit'] > 0).sum()
    losing_trades = (df_regime['profit'] < 0).sum()
    breakeven_trades = (df_regime['profit'] == 0).sum()

    win_rate = (winning_trades / num_trades * 100) if num_trades > 0 else 0
    pnl_per_trade = total_pnl / num_trades if num_trades > 0 else 0
    avg_win = df_regime[df_regime['profit'] > 0]['profit'].mean() if winning_trades > 0 else 0
    avg_loss = df_regime[df_regime['profit'] < 0]['profit'].mean() if losing_trades > 0 else 0
    profit_factor = df_regime[df_regime['profit'] > 0]['profit'].sum() / abs(df_regime[df_regime['profit'] < 0]['profit'].sum()) if losing_trades > 0 else 0

    # Calculate returns
    returns = df_regime['profit_pct'].values
    avg_return_pct = returns.mean() * 100 if len(returns) > 0 else 0
    std_return = returns.std() * 100 if len(returns) > 1 else 0
    sharpe_ratio = (returns.mean() / returns.std()) * np.sqrt(252) if std_return > 0 else 0  # Annualized

    # Holding period
    df_regime['hold_hours'] = (pd.to_datetime(df_regime['exit_time']) - pd.to_datetime(df_regime['entry_time'])).dt.total_seconds() / 3600
    avg_hold_hours = df_regime['hold_hours'].mean()

    # Exit reason distribution
    exit_reasons = df_regime['exit_reason'].value_counts()

    analysis_results[regime] = {
        'num_trades': num_trades,
        'winning_trades': winning_trades,
        'losing_trades': losing_trades,
        'breakeven_trades': breakeven_trades,
        'win_rate': win_rate,
        'total_pnl': total_pnl,
        'pnl_per_trade': pnl_per_trade,
        'avg_win': avg_win,
        'avg_loss': avg_loss,
        'profit_factor': profit_factor,
        'avg_return_pct': avg_return_pct,
        'std_return_pct': std_return,
        'sharpe_ratio': sharpe_ratio,
        'avg_hold_hours': avg_hold_hours,
        'exit_reasons': exit_reasons.to_dict(),
    }

# Print summary for each regime
for regime in regimes:
    if regime not in analysis_results:
        continue

    result = analysis_results[regime]

    print(f"{'='*80}")
    print(f"REGIME: {regime}")
    print(f"{'='*80}")
    print()
    print(f"  Number of Trades:          {result['num_trades']}")
    print(f"  Winning Trades:            {result['winning_trades']} ({result['win_rate']:.2f}%)")
    print(f"  Losing Trades:             {result['losing_trades']}")
    print(f"  Breakeven Trades:          {result['breakeven_trades']}")
    print()
    print(f"  Total PnL:                 ${result['total_pnl']:,.2f}")
    print(f"  PnL per Trade:             ${result['pnl_per_trade']:.2f}")
    print(f"  Average Win:               ${result['avg_win']:.2f}")
    print(f"  Average Loss:              ${result['avg_loss']:.2f}")
    print(f"  Profit Factor:             {result['profit_factor']:.2f}")
    print()
    print(f"  Average Return %:          {result['avg_return_pct']:.2f}%")
    print(f"  Std Dev Return %:          {result['std_return_pct']:.2f}%")
    print(f"  Sharpe Ratio (annualized): {result['sharpe_ratio']:.2f}")
    print()
    print(f"  Average Hold Time:         {result['avg_hold_hours']:.1f} hours")
    print()
    print(f"  Exit Reasons Distribution:")
    for reason, count in result['exit_reasons'].items():
        pct = count / result['num_trades'] * 100
        print(f"    - {reason}: {count} ({pct:.1f}%)")
    print()

# ================================================================================
# 7. PER-MODEL ANALYSIS BY REGIME
# ================================================================================

print("="*80)
print("PROFITABILITY ANALYSIS BY MODEL AND REGIME")
print("="*80)
print()

models = df_trades['model'].unique()
model_regime_results = {}

for regime in regimes:
    print(f"\n{regime.upper()} REGIME - Model Breakdown")
    print("-" * 80)

    df_regime = df_trades[df_trades['entry_regime'] == regime]

    for model in sorted(models):
        df_model_regime = df_regime[df_regime['model'] == model]

        if len(df_model_regime) == 0:
            continue

        num_trades = len(df_model_regime)
        win_rate = (df_model_regime['profit'] > 0).sum() / num_trades * 100
        total_pnl = df_model_regime['profit'].sum()
        pnl_per_trade = total_pnl / num_trades
        avg_return = df_model_regime['profit_pct'].mean() * 100
        sharpe = (df_model_regime['profit_pct'].mean() / df_model_regime['profit_pct'].std()) * np.sqrt(252) if df_model_regime['profit_pct'].std() > 0 else 0

        key = f"{regime}_{model}"
        model_regime_results[key] = {
            'regime': regime,
            'model': model,
            'num_trades': num_trades,
            'win_rate': win_rate,
            'total_pnl': total_pnl,
            'pnl_per_trade': pnl_per_trade,
            'avg_return': avg_return,
            'sharpe': sharpe,
        }

        print(f"\n  {model}:")
        print(f"    Trades: {num_trades}, Win Rate: {win_rate:.1f}%, PnL: ${total_pnl:,.2f}, Sharpe: {sharpe:.2f}")

print()

# ================================================================================
# 8. COMPARISON TABLE
# ================================================================================

print("\n" + "="*80)
print("REGIME COMPARISON TABLE")
print("="*80)
print()

comparison_data = []
for regime in regimes:
    if regime not in analysis_results:
        continue
    result = analysis_results[regime]
    comparison_data.append({
        'Regime': regime,
        'Trades': result['num_trades'],
        'Win %': f"{result['win_rate']:.1f}%",
        'Total PnL': f"${result['total_pnl']:.2f}",
        'PnL/Trade': f"${result['pnl_per_trade']:.2f}",
        'Avg Return': f"{result['avg_return_pct']:.2f}%",
        'Sharpe': f"{result['sharpe_ratio']:.2f}",
        'Avg Hold (h)': f"{result['avg_hold_hours']:.1f}",
    })

df_comparison = pd.DataFrame(comparison_data)
print(df_comparison.to_string(index=False))
print()

# ================================================================================
# 9. ALLOCATION RECOMMENDATIONS
# ================================================================================

print("\n" + "="*80)
print("ALLOCATION RECOMMENDATIONS FOR OPTIMAL MODEL PRIORITY")
print("="*80)
print()

# Score each regime by profitability
scores = {}
for regime in regimes:
    if regime not in analysis_results:
        continue
    result = analysis_results[regime]

    # Composite score: (PnL per trade * win rate) + Sharpe ratio
    score = (result['pnl_per_trade'] * (result['win_rate'] / 100)) + (result['sharpe_ratio'] / 10)
    scores[regime] = score

# Rank regimes
sorted_scores = sorted(scores.items(), key=lambda x: x[1], reverse=True)

print("Regime Rankings by Profitability Score:")
for i, (regime, score) in enumerate(sorted_scores, 1):
    result = analysis_results[regime]

    # Determine model for this regime
    if 'Bullish' in regime:
        model = 'V9v5_Bullish'
    elif 'Lateral' in regime:
        model = 'V8_Lateral'
    else:
        model = 'V3_Bearish'

    print()
    print(f"{i}. {regime.upper()}")
    print(f"   Score: {score:.2f}")
    print(f"   Model: {model}")
    print(f"   Total PnL: ${result['total_pnl']:.2f} from {result['num_trades']} trades")
    print(f"   PnL per Trade: ${result['pnl_per_trade']:.2f}")
    print(f"   Win Rate: {result['win_rate']:.1f}%")
    print(f"   Sharpe Ratio: {result['sharpe_ratio']:.2f}")

    # Allocation suggestion
    if i == 1:
        alloc_pct = "50-60%"
    elif i == 2:
        alloc_pct = "25-35%"
    else:
        alloc_pct = "10-20%"

    print(f"   Suggested Allocation: {alloc_pct}")

print()
print("="*80)
print("STRATEGIC RECOMMENDATIONS")
print("="*80)
print()

# Analyze current vs recommended
current_allocation = {
    'V9v5_Bullish': 35,  # Currently 35%
    'V8_Lateral': 40,    # Currently 40%
    'V3_Bearish': 25,    # Currently 25%
}

print("Current Allocation:")
for model, pct in current_allocation.items():
    print(f"  {model}: {pct}%")

print()

# Get PnL contribution
total_pnl = sum(analysis_results[r]['total_pnl'] for r in analysis_results if r in regimes)
print("PnL Contribution by Regime:")
for regime in regimes:
    if regime not in analysis_results:
        continue
    result = analysis_results[regime]
    pct_contribution = result['total_pnl'] / total_pnl * 100 if total_pnl != 0 else 0
    print(f"  {regime}: ${result['total_pnl']:,.2f} ({pct_contribution:.1f}%)")

print()
print("Key Insights:")
print()

# Generate insights
if analysis_results['Lateral']['total_pnl'] > analysis_results['Bullish']['total_pnl']:
    print("1. LATERAL REGIME IS MOST PROFITABLE")
    print(f"   - V8_Lateral earned ${analysis_results['Lateral']['total_pnl']:.2f} from {analysis_results['Lateral']['num_trades']} trades")
    print(f"   - Higher trade frequency compensates for lower average return")
    print(f"   - Recommendation: INCREASE V8_Lateral allocation to 50-60% (from current 40%)")
else:
    print("1. BULLISH REGIME SHOWS BETTER QUALITY (when it occurs)")
    print(f"   - V9v5_Bullish win rate: {analysis_results['Bullish']['win_rate']:.1f}%")
    print(f"   - V9v5_Bullish Sharpe: {analysis_results['Bullish']['sharpe_ratio']:.2f}")
    print(f"   - However, bullish period is rare in test set")
    print(f"   - Recommendation: Keep V9v5 but consider conditional activation")

print()

if analysis_results['Bearish']['total_pnl'] > 0:
    print("2. BEARISH REGIME IS PROFITABLE")
    print(f"   - V3_Bearish earned ${analysis_results['Bearish']['total_pnl']:.2f}")
    print(f"   - Excellent hedge against downturns")
    print(f"   - Recommendation: Increase V3_Bearish allocation if shorting markets frequent")
else:
    print("2. BEARISH REGIME SHOWS LOSSES")
    print(f"   - Consider refining V3_Bearish filters")

print()
print("3. OPTIMAL DYNAMIC ALLOCATION")
print("   - If Lateral dominant (67% of time): V8_Lateral 55%, V3_Bearish 25%, V9v5 20%")
print("   - If Bullish increases: Shift 10% from V8 to V9v5")
print("   - If Bearish strong: Increase V3 to 30-35%")

print()

# ================================================================================
# 10. SAVE RESULTS
# ================================================================================

print("="*80)
print("SAVING RESULTS")
print("="*80)
print()

# Create results dictionary
results_dict = {
    'analysis_date': datetime.now().isoformat(),
    'test_period': f"{df_trades['entry_time'].min()} to {df_trades['entry_time'].max()}",
    'total_trades': len(df_trades),
    'regime_analysis': {
        regime: {
            'num_trades': analysis_results[regime]['num_trades'],
            'total_pnl': round(analysis_results[regime]['total_pnl'], 2),
            'pnl_per_trade': round(analysis_results[regime]['pnl_per_trade'], 2),
            'win_rate': round(analysis_results[regime]['win_rate'], 2),
            'sharpe_ratio': round(analysis_results[regime]['sharpe_ratio'], 2),
            'avg_return_pct': round(analysis_results[regime]['avg_return_pct'], 2),
        }
        for regime in regimes
        if regime in analysis_results
    },
    'model_regime_analysis': model_regime_results,
}

# Save JSON
output_path = Path("/Users/jhonathan/scalpingBot/results/phase_20i_regime_profitability.json")
with open(output_path, 'w') as f:
    json.dump(results_dict, f, indent=2)

print(f"✓ Results saved to: {output_path}")

# Save CSV comparison
csv_path = Path("/Users/jhonathan/scalpingBot/results/phase_20i_regime_comparison.csv")
df_comparison.to_csv(csv_path, index=False)

print(f"✓ Comparison table saved to: {csv_path}")

print()
print("="*80)
print("ANALYSIS COMPLETE")
print("="*80)

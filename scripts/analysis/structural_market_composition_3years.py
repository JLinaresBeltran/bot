#!/usr/bin/env python3
"""
PHASE 20G: STRUCTURAL MARKET COMPOSITION ANALYSIS (3 YEARS)
===========================================================

Analiza la composición real del mercado usando criterios estructurales simples,
independientes de los filtros específicos de V9v5 (RSI < 80, Vol > 0.8×MA24).

Objetivo: Determinar si V9v5 falla porque:
  A) Los filtros son demasiado restrictivos (bullish real > 7.9%)
  B) El mercado fue genuinamente no-bullish (bullish real ≈ 7.9%)

Criterios Estructurales (SIN filtros V9v5):
  - Bullish Estructural: Close > EMA200 AND ADX > 25
  - Bearish Estructural: Close < EMA200 AND ADX > 25
  - Lateral: ADX ≤ 25
"""

import pandas as pd
import numpy as np
import talib
from datetime import datetime

print("=" * 80)
print("PHASE 20G: STRUCTURAL MARKET COMPOSITION ANALYSIS (3 YEARS)")
print("=" * 80)
print()

# Load data
print("STEP 1: Loading 3-year data...")
print("-" * 80)

data_file = '/Users/jhonathan/scalpingBot/data/eth_futures_1h_3years.csv'
df = pd.read_csv(data_file)

# Handle timestamp conversion - try as string first, then milliseconds if numeric
try:
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
except:
    df['timestamp'] = pd.to_datetime(df['timestamp'])

df = df.sort_values('timestamp').reset_index(drop=True)

print(f"✓ Loaded {len(df)} candles")
print(f"  Period: {df['timestamp'].min()} to {df['timestamp'].max()}")
print(f"  Duration: {(df['timestamp'].max() - df['timestamp'].min()).days} days")
print()

# Rename columns for consistency
df = df.rename(columns={
    'open': 'Open',
    'high': 'High',
    'low': 'Low',
    'close': 'Close',
    'volume': 'Volume'
})

# Calculate indicators
print("STEP 2: Calculating structural indicators...")
print("-" * 80)

closes = df['Close'].values.astype(np.float64)
highs = df['High'].values.astype(np.float64)
lows = df['Low'].values.astype(np.float64)

# EMA200
df['ema_200'] = talib.EMA(closes, timeperiod=200)

# ADX
df['adx'] = talib.ADX(highs, lows, closes, timeperiod=14)

# Also calculate V9v5 specific filters for comparison
df['rsi'] = talib.RSI(closes, timeperiod=14)
df['macd'], df['macd_signal'], df['macd_hist'] = talib.MACD(closes)
df['vol_ma_24'] = df['Volume'].rolling(24).mean()

print(f"✓ EMA200, ADX, RSI, MACD calculated")
print()

# Remove NaN rows
df_clean = df.dropna().reset_index(drop=True)
print(f"  Clean rows (after removing NaN): {len(df_clean)}")
print()

# Classify structural regimes
print("STEP 3: Classifying structural regimes...")
print("-" * 80)

def classify_structural_regime(row):
    """Classify using ONLY structural criteria (no V9v5 filters)"""
    close = row['Close']
    ema200 = row['ema_200']
    adx = row['adx']

    if adx > 25:
        if close > ema200:
            return 'Bullish_Structural'
        else:
            return 'Bearish_Structural'
    else:
        return 'Lateral'

df_clean['regime_structural'] = df_clean.apply(classify_structural_regime, axis=1)

# Count regimes
regime_counts = df_clean['regime_structural'].value_counts()
total = len(df_clean)

print(f"Structural Regime Composition (3 years):")
print()
for regime in ['Bullish_Structural', 'Bearish_Structural', 'Lateral']:
    count = regime_counts.get(regime, 0)
    pct = (count / total) * 100
    print(f"  {regime:20} : {count:6} candles ({pct:6.2f}%)")

print()
print(f"  TOTAL               : {total:6} candles (100.00%)")
print()

bullish_pct = (regime_counts.get('Bullish_Structural', 0) / total) * 100
print(f"KEY FINDING: Bullish Estructural = {bullish_pct:.2f}%")
print()

# Now apply V9v5 specific filters to bullish structural candles
print("STEP 4: Analyzing V9v5 filter impact...")
print("-" * 80)

bullish_structural = df_clean[df_clean['regime_structural'] == 'Bullish_Structural'].copy()
print(f"Bullish Structural candles: {len(bullish_structural)}")
print()

if len(bullish_structural) > 0:
    # Apply V9v5 filters one by one
    print("Applying V9v5 filters progressively:")
    print()

    # Filter 1: MACD > 0
    macd_filter = bullish_structural['macd'] > 0
    after_macd = bullish_structural[macd_filter]
    lost_macd = len(bullish_structural) - len(after_macd)
    print(f"  After MACD > 0           : {len(after_macd):6} candles (-{lost_macd})")

    # Filter 2: RSI < 80
    rsi_filter = after_macd['rsi'] < 80
    after_rsi = after_macd[rsi_filter]
    lost_rsi = len(after_macd) - len(after_rsi)
    print(f"  After RSI < 80           : {len(after_rsi):6} candles (-{lost_rsi})")

    # Filter 3: Volume > 0.8 × MA24
    vol_filter = after_rsi['Volume'] > (0.8 * after_rsi['vol_ma_24'])
    after_vol = after_rsi[vol_filter]
    lost_vol = len(after_rsi) - len(after_vol)
    print(f"  After Volume > 0.8×MA24 : {len(after_vol):6} candles (-{lost_vol})")

    print()
    print(f"SUMMARY: {len(bullish_structural)} bullish candles → {len(after_vol)} V9v5-eligible candles")
    print(f"Loss rate: {((len(bullish_structural) - len(after_vol)) / len(bullish_structural)) * 100:.1f}%")
    print()

# Comparison: Structural vs V9v5 Detected
print("STEP 5: Comparison - Structural vs V9v5 Detected...")
print("-" * 80)

print()
print("Reality Check:")
print(f"  Bullish Structural (3 years) : {bullish_pct:.2f}%")
print(f"  V9v5 Detected (Nov2024-Nov2025 test set): 7.90%")
print()

if bullish_pct > 15:
    print("⚠️  SIGNIFICANT GAP DETECTED!")
    print(f"   V9v5 is filtering out {bullish_pct - 7.90:.2f}% of potential bullish opportunities")
    print()
    print("HYPOTHESIS: V9v5 filters (RSI < 80, Vol > 0.8×MA24) are TOO RESTRICTIVE")
    print("RECOMMENDATION: Relax filters to capture more bullish regimes")
    print()
    result = "FILTERS_TOO_RESTRICTIVE"
elif bullish_pct < 12:
    print("✓ NO SIGNIFICANT GAP")
    print(f"   V9v5 detection (7.90%) aligns with structural bullish frequency ({bullish_pct:.2f}%)")
    print()
    print("HYPOTHESIS: Market was genuinely non-bullish, V9v5 working correctly")
    print("RECOMMENDATION: Accept V9v5 limitation, optimize for current market regime")
    print()
    result = "MARKET_NOT_BULLISH"
else:
    print("~ MODERATE GAP")
    print(f"   Small discrepancy ({bullish_pct - 7.90:.2f}%) could be normal variation")
    print()
    result = "MODERATE_VARIATION"

print()

# Detailed filter impact analysis
print("STEP 6: Detailed filter impact quantification...")
print("-" * 80)
print()

# Test different filter relaxations
test_cases = [
    {'name': 'Current (strict)', 'macd': 0, 'rsi': 80, 'vol_mult': 0.8},
    {'name': 'Relax RSI: 80→85', 'macd': 0, 'rsi': 85, 'vol_mult': 0.8},
    {'name': 'Relax Volume: 0.8→0.7', 'macd': 0, 'rsi': 80, 'vol_mult': 0.7},
    {'name': 'Relax RSI+Volume', 'macd': 0, 'rsi': 85, 'vol_mult': 0.7},
    {'name': 'Relax all', 'macd': -0.001, 'rsi': 90, 'vol_mult': 0.6},
]

for test in test_cases:
    bs = bullish_structural.copy()

    # Apply filters
    bs = bs[bs['macd'] > test['macd']]
    bs = bs[bs['rsi'] < test['rsi']]
    bs = bs[bs['Volume'] > (test['vol_mult'] * bs['vol_ma_24'])]

    eligible = len(bs)
    pct_of_structural = (eligible / len(bullish_structural)) * 100 if len(bullish_structural) > 0 else 0
    pct_of_total = (eligible / total) * 100

    print(f"{test['name']:25} : {eligible:6} candles ({pct_of_structural:6.1f}% of bullish, {pct_of_total:5.2f}% of total)")

print()
print()

# Final recommendations
print("=" * 80)
print("PHASE 20G CONCLUSION")
print("=" * 80)
print()

print(f"Market Composition (3 years):")
print(f"  Bullish Structural: {bullish_pct:.2f}%")
print(f"  Bearish Structural: {(regime_counts.get('Bearish_Structural', 0) / total * 100):.2f}%")
print(f"  Lateral: {(regime_counts.get('Lateral', 0) / total * 100):.2f}%")
print()

if result == "FILTERS_TOO_RESTRICTIVE":
    print("FINDING: V9v5 Filters Are Too Restrictive")
    print()
    print("NEXT STEP: Phase 20H - Filter Relaxation")
    print("  Relax RSI from 80 to 85 (allow more overbought entries)")
    print("  Relax Volume from 0.8×MA24 to 0.7×MA24 (allow weaker volume confirmation)")
    print()
elif result == "MARKET_NOT_BULLISH":
    print("FINDING: Market Was Genuinely Non-Bullish")
    print()
    print("NEXT STEP: Accept Limitation")
    print("  V9v5 is correctly identifying rare bullish regimes")
    print("  Problem: Market period was not bullish-favorable")
    print("  V9v5 will shine in authentic bull markets")
    print()
else:
    print("FINDING: Moderate Variation")
    print()
    print("NEXT STEP: Investigate Specific Filter Impact")
    print("  Focus on RSI and Volume filters")
    print()

print("=" * 80)

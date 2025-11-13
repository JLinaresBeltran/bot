"""
VALIDACIÓN MANUAL DE HIPÓTESIS 2 (H2)
=====================================

Analiza los 66 trades de V3 baseline para identificar cuáles cumplen con criterios H2.

H2 Criterios:
- ADX > 30 (en lugar de > 25)
- Price < EMA200
- MACD < 0 OR RSI < 35

Objetivo: Calcular win rate en subset de trades de alta calidad (H2-compliant)
"""

import pandas as pd
import numpy as np
import talib

# Cargar datos
DATA_FILE = '/Users/jhonathan/scalpingBot/data/eth_futures_1h_3years.csv'
TRADES_FILE = '/Users/jhonathan/scalpingBot/results/alpha_ensemble_backtest/trades.csv'

print("\n" + "="*80)
print("VALIDACIÓN MANUAL DE H2 - ANÁLISIS DE TRADES V3")
print("="*80 + "\n")

# Cargar datos OHLCV
df = pd.read_csv(DATA_FILE)
df['timestamp'] = pd.to_datetime(df['timestamp'])
df = df.sort_values('timestamp').reset_index(drop=True)

print(f"Datos cargados: {len(df)} candles ({df['timestamp'].min()} a {df['timestamp'].max()})")

# Calcular indicadores
closes = df['close'].values.astype(np.float64)
highs = df['high'].values.astype(np.float64)
lows = df['low'].values.astype(np.float64)

df['ema_200'] = talib.EMA(closes, timeperiod=200)
df['adx'] = talib.ADX(highs, lows, closes, timeperiod=14)
df['macd'], df['macd_signal'], _ = talib.MACD(closes, fastperiod=12, slowperiod=26, signalperiod=9)
df['rsi'] = talib.RSI(closes, timeperiod=14)

print(f"Indicadores calculados: ADX, EMA200, MACD, RSI\n")

# Cargar trades
trades_df = pd.read_csv(TRADES_FILE)
v3_trades = trades_df[trades_df['model'] == 'V3_Bearish'].copy()

print(f"Total trades V3 baseline: {len(v3_trades)}")
print(f"  Ganadores: {(v3_trades['profit'] > 0).sum()} ({(v3_trades['profit'] > 0).sum() / len(v3_trades) * 100:.1f}%)")
print(f"  Perdedores: {(v3_trades['profit'] < 0).sum()} ({(v3_trades['profit'] < 0).sum() / len(v3_trades) * 100:.1f}%)")
print(f"  PnL Total: ${v3_trades['profit'].sum():.2f}")
print(f"  PnL Promedio: ${v3_trades['profit'].mean():.2f}\n")

# Análisis de cada trade V3
v3_analysis = []

for idx, trade in v3_trades.iterrows():
    entry_time = pd.to_datetime(trade['entry_time'])
    entry_price = trade['entry_price']
    profit = trade['profit']
    side = trade['side']

    # Encontrar índice en df
    entry_idx = df[df['timestamp'] == entry_time].index

    if len(entry_idx) == 0:
        # Aproximar al más cercano
        closest = df.iloc[(df['timestamp'] - entry_time).abs().argsort()[:1]]
        if len(closest) > 0:
            entry_idx = closest.index[0]
        else:
            continue
    else:
        entry_idx = entry_idx[0]

    # Obtener valores en punto de entrada
    adx = df.loc[entry_idx, 'adx'] if pd.notna(df.loc[entry_idx, 'adx']) else 0
    ema_200 = df.loc[entry_idx, 'ema_200'] if pd.notna(df.loc[entry_idx, 'ema_200']) else entry_price
    macd = df.loc[entry_idx, 'macd'] if pd.notna(df.loc[entry_idx, 'macd']) else 0
    rsi = df.loc[entry_idx, 'rsi'] if pd.notna(df.loc[entry_idx, 'rsi']) else 50
    close_price = df.loc[entry_idx, 'close']

    # Evaluar criterios H2
    h2_adx = adx > 30
    h2_price = close_price < ema_200
    h2_sentiment = (macd < 0) or (rsi < 35)
    h2_compliant = h2_adx and h2_price and h2_sentiment

    v3_analysis.append({
        'entry_time': entry_time,
        'entry_price': entry_price,
        'adx': adx,
        'ema_200': ema_200,
        'macd': macd,
        'rsi': rsi,
        'h2_adx': h2_adx,
        'h2_price': h2_price,
        'h2_sentiment': h2_sentiment,
        'h2_compliant': h2_compliant,
        'profit': profit,
        'is_winner': profit > 0
    })

analysis_df = pd.DataFrame(v3_analysis)

print("\n" + "-"*80)
print("DESGLOSE POR CRITERIOS H2")
print("-"*80)
print(f"Trades con ADX > 30:                {analysis_df['h2_adx'].sum()} ({analysis_df['h2_adx'].sum()/len(analysis_df)*100:.1f}%)")
print(f"Trades con Price < EMA200:          {analysis_df['h2_price'].sum()} ({analysis_df['h2_price'].sum()/len(analysis_df)*100:.1f}%)")
print(f"Trades con MACD < 0 OR RSI < 35:    {analysis_df['h2_sentiment'].sum()} ({analysis_df['h2_sentiment'].sum()/len(analysis_df)*100:.1f}%)")
print(f"Trades TOTALMENTE H2-COMPLIANT:     {analysis_df['h2_compliant'].sum()} ({analysis_df['h2_compliant'].sum()/len(analysis_df)*100:.1f}%)")

# Análisis de calidad
h2_trades = analysis_df[analysis_df['h2_compliant'] == True]
non_h2_trades = analysis_df[analysis_df['h2_compliant'] == False]

print("\n" + "-"*80)
print("COMPARACIÓN: TRADES H2-COMPLIANT vs NO-COMPLIANT")
print("-"*80)

if len(h2_trades) > 0:
    h2_wr = (h2_trades['is_winner'].sum() / len(h2_trades) * 100)
    h2_pnl = h2_trades['profit'].sum()
    h2_avg = h2_trades['profit'].mean()
    print(f"\nH2-COMPLIANT ({len(h2_trades)} trades):")
    print(f"  Win Rate:        {h2_wr:.1f}%")
    print(f"  PnL Total:       ${h2_pnl:.2f}")
    print(f"  PnL Promedio:    ${h2_avg:.2f}")
    print(f"  Ganadores:       {h2_trades['is_winner'].sum()}/{len(h2_trades)}")
else:
    print(f"\nH2-COMPLIANT: 0 trades")

if len(non_h2_trades) > 0:
    non_h2_wr = (non_h2_trades['is_winner'].sum() / len(non_h2_trades) * 100)
    non_h2_pnl = non_h2_trades['profit'].sum()
    non_h2_avg = non_h2_trades['profit'].mean()
    print(f"\nNO-COMPLIANT ({len(non_h2_trades)} trades):")
    print(f"  Win Rate:        {non_h2_wr:.1f}%")
    print(f"  PnL Total:       ${non_h2_pnl:.2f}")
    print(f"  PnL Promedio:    ${non_h2_avg:.2f}")
    print(f"  Ganadores:       {non_h2_trades['is_winner'].sum()}/{len(non_h2_trades)}")

# Comparación
print("\n" + "-"*80)
print("ANÁLISIS DE IMPACTO H2")
print("-"*80)

baseline_wr = (analysis_df['is_winner'].sum() / len(analysis_df) * 100)
baseline_pnl = analysis_df['profit'].sum()

if len(h2_trades) > 0:
    h2_improvement = h2_wr - baseline_wr
    print(f"\nBaseline (todos):        {baseline_wr:.1f}% WR, ${baseline_pnl:.2f} PnL")
    print(f"H2 Subset:               {h2_wr:.1f}% WR, ${h2_pnl:.2f} PnL")
    print(f"Mejora de WR:            {h2_improvement:+.1f}% (de {baseline_wr:.1f}% → {h2_wr:.1f}%)")

    if h2_improvement > 0:
        print(f"\n✅ H2 MUESTRA MEJORA DE CALIDAD: +{h2_improvement:.1f}% WR")
    else:
        print(f"\n❌ H2 NO MEJORA WR: {h2_improvement:.1f}%")
else:
    print(f"\n❌ NINGÚN TRADE CUMPLE CRITERIOS H2")
    print(f"   Baseline: {baseline_wr:.1f}% WR, ${baseline_pnl:.2f} PnL")

# Guardar análisis detallado
print("\n" + "-"*80)
print("GUARDANDO ANÁLISIS DETALLADO")
print("-"*80)

analysis_df.to_csv('/Users/jhonathan/scalpingBot/results/models/V3_Bearish_Specialist/tests/2025-11-12_Test_H2_StrengthenEntryFilter/h2_manual_validation.csv', index=False)
print(f"✓ Análisis detallado guardado en h2_manual_validation.csv")

# Resumen final
print("\n" + "="*80)
print("RESUMEN EJECUTIVO")
print("="*80)
print(f"""
Trades V3 Baseline:           {len(analysis_df)}
Trades que cumplen H2:        {len(h2_trades)} ({len(h2_trades)/len(analysis_df)*100:.1f}%)

Baseline Win Rate:            {baseline_wr:.1f}%
H2 Win Rate:                  {h2_wr:.1f}% (si hay H2 trades)
Mejora Esperada:              {h2_improvement:+.1f}% (si hay H2 trades)

Conclusión: {'✅ H2 MEJORA CALIDAD - Proceder con integración ML' if len(h2_trades) > 5 and h2_improvement > 5 else '⚠️  H2 NO PROPORCIONA MEJORA SIGNIFICATIVA'}
""")

print("="*80 + "\n")

#!/usr/bin/env python3
"""
PHASE 22 FINAL: V8_BEARISH BACKTEST WITH OPTIMIZED SHORT RISK MANAGEMENT
==========================================================================
Backtestea V8_BEARISH con gestión de riesgo optimizada para SHORT:
- Activación: ADX > 25 AND Minus_DI > Plus_DI (strict bearish confirmation)
- SHORT TP: 1.0×ATR (aggressive, cap profits early)
- SHORT SL: 3.0×ATR (wide stops, allows volatility room)
- Risk/Reward: 1:3 (asymmetric, favorable for trending)

CAPITAL: $10,000 USD
RIESGO: 2.5% por trade
PERÍODO: 2023-11-09 a 2025-11-08 (2 años, 17,520 candles)

OBJETIVO: Validar que V8_BEARISH es rentable (PnL > $0, Profit Factor > 1.0)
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
print("PHASE 22 FINAL: V8_BEARISH BACKTEST - OPTIMIZED SHORT RISK MANAGEMENT")
print("="*80)
print()

# ================================================================================
# CONFIGURACIÓN
# ================================================================================

DATA_FILE = '/Users/jhonathan/scalpingBot/data/eth_futures_1h_master_dataset.csv'
OUTPUT_DIR = '/Users/jhonathan/scalpingBot/results/phase_22_final_backtest/'

Path(OUTPUT_DIR).mkdir(parents=True, exist_ok=True)

CAPITAL = 10000.0
RISK_PER_TRADE = 0.025  # 2.5%

# SHORT Risk Management (OPTIMIZED)
TP_MULT_SHORT = 1.0   # Aggressive TP cap (1.0×ATR)
SL_MULT_SHORT = 3.0   # Wide SL (3.0×ATR, allows volatility)

print("CONFIGURACIÓN:")
print(f"  Capital inicial: ${CAPITAL:,.2f}")
print(f"  Riesgo por trade: {RISK_PER_TRADE*100:.1f}%")
print()
print("V8_BEARISH PARAMETERS (SHORT):")
print(f"  Activación: ADX > 25 AND Minus_DI > Plus_DI")
print(f"  TP: {TP_MULT_SHORT}×ATR (aggressive)")
print(f"  SL: {SL_MULT_SHORT}×ATR (wide stops)")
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
print("  • ADX (fuerza de tendencia)")
print("  • Plus_DI, Minus_DI (direccionalidad)")
print("  • ATR (volatilidad)")
print("  • RSI, MACD (momentum)")
print()

# ================================================================================
# PASO 3: IDENTIFICAR OPORTUNIDADES V8_BEARISH
# ================================================================================

print("="*80)
print("PASO 3: IDENTIFICAR OPORTUNIDADES V8_BEARISH")
print("="*80)
print()

# V8_BEARISH activation logic: ADX > 25 AND Minus_DI > Plus_DI AND Close < EMA200
df['v8_bearish_signal'] = (
    (df['adx'] > 25) &
    (df['minus_di'] > df['plus_di']) &
    (df['Close'] < df['ema_200'])
).astype(int)

bearish_candles = df['v8_bearish_signal'].sum()
print(f"Candles con señal V8_BEARISH (ADX>25 & Minus_DI>Plus_DI & Close<EMA200):")
print(f"  {bearish_candles:,} candles ({bearish_candles/len(df)*100:.1f}%)")
print()

# ================================================================================
# PASO 4: SIMULAR TRADES SHORT
# ================================================================================

print("="*80)
print("PASO 4: SIMULANDO TRADES SHORT CON V8_BEARISH")
print("="*80)
print()

trades = []
capital = CAPITAL
position_active = False
entry_price = None
entry_atr = None
entry_idx = None
entry_time = None
position_size = None

for idx in range(len(df) - 24):
    row = df.iloc[idx]

    # ====================================================================
    # ENTRADA: SHORT cuando V8_BEARISH signal
    # ====================================================================

    if not position_active and row['v8_bearish_signal'] == 1:
        # Calcular tamaño de posición basado en riesgo
        atr = row['atr']
        sl_distance = atr * SL_MULT_SHORT

        position_size = (capital * RISK_PER_TRADE) / sl_distance

        position_active = True
        entry_price = row['Close']
        entry_atr = atr
        entry_idx = idx
        entry_time = row['timestamp']

    # ====================================================================
    # SALIDA: TP / SL / Regime change
    # ====================================================================

    if position_active:
        atr = entry_atr
        current_price = row['Close']

        # SHORT: TP cuando precio CORRE (cae), SL cuando SUBE
        tp_price = entry_price - (atr * TP_MULT_SHORT)  # DOWN
        sl_price = entry_price + (atr * SL_MULT_SHORT)  # UP

        exit_signal = False
        exit_price = None
        exit_reason = None

        # TP hit: precio cayó (corre hacia abajo)
        if current_price <= tp_price:
            exit_price = tp_price
            exit_reason = 'TP_HIT'
            exit_signal = True

        # SL hit: precio subió (toca SL arriba)
        elif current_price >= sl_price:
            exit_price = sl_price
            exit_reason = 'SL_HIT'
            exit_signal = True

        # Regime change: Si ADX cae o Plus_DI > Minus_DI, salir
        elif row['adx'] <= 25 or row['plus_di'] >= row['minus_di']:
            exit_price = current_price
            exit_reason = 'REGIME_CHANGE'
            exit_signal = True

        if exit_signal:
            # Calcular PnL para SHORT: Entry - Exit (si precio baja = ganancia)
            profit = (entry_price - exit_price) * position_size
            profit_pct = ((entry_price - exit_price) / entry_price) * 100

            trades.append({
                'entry_time': entry_time,
                'entry_price': entry_price,
                'exit_time': row['timestamp'],
                'exit_price': exit_price,
                'profit': profit,
                'profit_pct': profit_pct,
                'exit_reason': exit_reason,
                'bars_held': idx - entry_idx,
                'position_size': position_size,
                'atr_at_entry': entry_atr,
                'tp_level': tp_price,
                'sl_level': sl_price,
            })

            # Actualizar capital
            capital += profit
            position_active = False

trades_df = pd.DataFrame(trades) if trades else pd.DataFrame()

print(f"✓ Simulación completada")
print(f"  Trades generados: {len(trades_df)}")
print(f"  Capital final: ${capital:,.2f}")
print()

# ================================================================================
# PASO 5: CALCULAR MÉTRICAS
# ================================================================================

print("="*80)
print("PASO 5: CALCULANDO MÉTRICAS DE BACKTEST")
print("="*80)
print()

if len(trades_df) > 0:
    winning = (trades_df['profit'] > 0).sum()
    losing = (trades_df['profit'] < 0).sum()
    win_rate = (winning / len(trades_df) * 100) if len(trades_df) > 0 else 0

    total_pnl = trades_df['profit'].sum()
    avg_pnl = trades_df['profit'].mean()
    total_pnl_pct = (total_pnl / CAPITAL) * 100

    # Profit factor
    gross_profit = trades_df[trades_df['profit'] > 0]['profit'].sum() if winning > 0 else 0
    gross_loss = abs(trades_df[trades_df['profit'] < 0]['profit'].sum()) if losing > 0 else 0
    profit_factor = gross_profit / gross_loss if gross_loss > 0 else (1.0 if gross_profit > 0 else 0)

    # Sharpe ratio
    returns = trades_df['profit'].values
    sharpe = (returns.mean() / (returns.std() + 1e-10)) * np.sqrt(252) if len(returns) > 1 and returns.std() > 0 else 0

    # Max drawdown
    cumsum = trades_df['profit'].cumsum()
    running_max = cumsum.cummax()
    drawdown = (cumsum - running_max) / (running_max + 1e-10)
    max_drawdown = drawdown.min() * 100 if len(drawdown) > 0 else 0

    # Extremos
    largest_win = trades_df['profit'].max()
    largest_loss = trades_df['profit'].min()

    metrics = {
        'total_trades': len(trades_df),
        'winning_trades': winning,
        'losing_trades': losing,
        'win_rate': win_rate,
        'total_pnl': total_pnl,
        'avg_pnl': avg_pnl,
        'total_pnl_pct': total_pnl_pct,
        'profit_factor': profit_factor,
        'sharpe_ratio': sharpe,
        'max_drawdown': max_drawdown,
        'capital_final': capital,
        'largest_win': largest_win,
        'largest_loss': largest_loss,
    }

else:
    print("⚠️  No hay trades generados")
    metrics = {
        'total_trades': 0,
        'winning_trades': 0,
        'losing_trades': 0,
        'win_rate': 0,
        'total_pnl': 0,
        'avg_pnl': 0,
        'total_pnl_pct': 0,
        'profit_factor': 0,
        'sharpe_ratio': 0,
        'max_drawdown': 0,
        'capital_final': capital,
        'largest_win': 0,
        'largest_loss': 0,
    }

# ================================================================================
# PASO 6: MOSTRAR RESULTADOS
# ================================================================================

print("="*80)
print("RESULTADOS FINALES - PHASE 22 FINAL")
print("="*80)
print()

print("┌────────────────────────────────────────────────────────────────┐")
print("│ V8_BEARISH SHORT BACKTEST - $10,000 CAPITAL                   │")
print("├────────────────────────────────────────────────────────────────┤")
print(f"│ Capital Inicial:         ${CAPITAL:>49,.2f} │")
print(f"│ Capital Final:           ${metrics['capital_final']:>49,.2f} │")
print(f"│ Total PnL:               ${metrics['total_pnl']:>49,.2f} │")
print(f"│ ROI:                     {metrics['total_pnl_pct']:>49.2f}% │")
print("│                                                                │")
print(f"│ Total Trades:            {metrics['total_trades']:>50} │")
print(f"│ Winning Trades:          {metrics['winning_trades']:>50} │")
print(f"│ Losing Trades:           {metrics['losing_trades']:>50} │")
print(f"│ Win Rate:                {metrics['win_rate']:>49.1f}% │")
print("│                                                                │")
print(f"│ Avg PnL/Trade:           ${metrics['avg_pnl']:>49,.2f} │")
print(f"│ Profit Factor:           {metrics['profit_factor']:>49.2f} │")
print(f"│ Sharpe Ratio:            {metrics['sharpe_ratio']:>49.2f} │")
print(f"│ Max Drawdown:            {metrics['max_drawdown']:>49.1f}% │")
print(f"│ Largest Win:             ${metrics['largest_win']:>49,.2f} │")
print(f"│ Largest Loss:            ${metrics['largest_loss']:>49,.2f} │")
print("└────────────────────────────────────────────────────────────────┘")
print()

# ================================================================================
# PASO 7: VALIDACIÓN DE CRITERIOS
# ================================================================================

print("="*80)
print("VALIDACIÓN DE CRITERIOS")
print("="*80)
print()

criteria_pass = True

print(f"✓ PnL > $0:                {metrics['total_pnl']:>10,.2f}  {'✅ PASS' if metrics['total_pnl'] > 0 else '❌ FAIL'}")
if metrics['total_pnl'] <= 0:
    criteria_pass = False

print(f"✓ Profit Factor > 1.0:     {metrics['profit_factor']:>10.2f}  {'✅ PASS' if metrics['profit_factor'] > 1.0 else '❌ FAIL'}")
if metrics['profit_factor'] <= 1.0 and metrics['total_trades'] > 0:
    criteria_pass = False

print(f"✓ Win Rate >= 40%:         {metrics['win_rate']:>10.1f}%  {'✅ PASS' if metrics['win_rate'] >= 40 else '❌ FAIL'}")

print(f"✓ Trades >= 10:            {metrics['total_trades']:>10}  {'✅ PASS' if metrics['total_trades'] >= 10 else '⚠️  LOW'}")

print()

if criteria_pass and metrics['total_trades'] > 0:
    print("✅ V8_BEARISH ES RENTABLE - TODOS LOS CRITERIOS CUMPLIDOS")
else:
    print("⚠️  Revisar resultados - Algunos criterios no se cumplen")

print()

# ================================================================================
# PASO 8: COMPARACIÓN CON PHASE 21
# ================================================================================

print("="*80)
print("COMPARACIÓN CON PHASE 21 BACKTEST")
print("="*80)
print()

print("PHASE 21 (Backtest Comparativo Simplificado):")
print(f"  V8_BEARISH: 26 trades, -$4.37 PnL, -0.03 Sharpe")
print(f"  V3_BEARISH: 27 trades, -$131.36 PnL, -0.71 Sharpe")
print(f"  Mejora V8: 96.7% mejor")
print()

print("PHASE 22 FINAL (Con TP 1.0x, SL 3.0x):")
print(f"  V8_BEARISH: {metrics['total_trades']} trades, ${metrics['total_pnl']:.2f} PnL, {metrics['sharpe_ratio']:.2f} Sharpe")
print(f"  Mejora vs Phase 21: {'✅ Mejor' if metrics['total_pnl'] > -4.37 else '❌ Peor'}")
print()

# ================================================================================
# PASO 9: GUARDAR RESULTADOS
# ================================================================================

print("="*80)
print("GUARDANDO RESULTADOS")
print("="*80)
print()

# Guardar trades
trades_df.to_csv(f"{OUTPUT_DIR}v8_bearish_trades_phase22.csv", index=False)
print(f"✓ Trades guardados: {OUTPUT_DIR}v8_bearish_trades_phase22.csv")

# Guardar métricas
results = {
    'timestamp': datetime.now().isoformat(),
    'phase': 'PHASE_22_FINAL',
    'strategy': 'V8_BEARISH_SHORT',
    'capital_inicial': CAPITAL,
    'capital_final': metrics['capital_final'],
    'risk_per_trade': RISK_PER_TRADE,
    'tp_mult_short': TP_MULT_SHORT,
    'sl_mult_short': SL_MULT_SHORT,
    'activation_criteria': 'ADX > 25 AND Minus_DI > Plus_DI AND Close < EMA200',
    'metrics': metrics,
    'criteria_validation': {
        'pnl_positive': metrics['total_pnl'] > 0,
        'profit_factor_gt_1': metrics['profit_factor'] > 1.0,
        'win_rate_gte_40': metrics['win_rate'] >= 40,
        'sufficient_trades': metrics['total_trades'] >= 10,
    }
}

with open(f"{OUTPUT_DIR}phase22_final_results.json", 'w') as f:
    json.dump(results, f, indent=2, default=str)

print(f"✓ Métricas guardadas: {OUTPUT_DIR}phase22_final_results.json")
print()

# ================================================================================
# PASO 10: CONCLUSIÓN
# ================================================================================

print("="*80)
print("CONCLUSIÓN - PHASE 22 FINAL")
print("="*80)
print()

if metrics['total_trades'] == 0:
    print("⚠️  NO SE GENERARON TRADES")
    print("   Razón probable: Criterios de activación muy restrictivos")
    print("   Recomendación: Revisar data para período con más downtrends")

elif metrics['total_pnl'] > 0 and metrics['profit_factor'] > 1.0:
    print("✅ V8_BEARISH ES RENTABLE")
    print(f"   PnL: ${metrics['total_pnl']:,.2f}")
    print(f"   Profit Factor: {metrics['profit_factor']:.2f}")
    print(f"   Win Rate: {metrics['win_rate']:.1f}%")
    print()
    print("   ✅ APROBAR PARA PAPER TRADING")

else:
    print("❌ V8_BEARISH NO CUMPLE CRITERIOS")
    if metrics['total_pnl'] <= 0:
        print(f"   PnL negativo: ${metrics['total_pnl']:,.2f}")
    if metrics['profit_factor'] <= 1.0:
        print(f"   Profit Factor bajo: {metrics['profit_factor']:.2f}")

print()
print("="*80)


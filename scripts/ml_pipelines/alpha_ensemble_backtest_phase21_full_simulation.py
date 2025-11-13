#!/usr/bin/env python3
"""
PHASE 21: FULL BACKTEST SIMULATION WITH $10,000 CAPITAL
========================================================
Backtestea el ensemble NUEVO (V8_Lateral + V8_Bearish) vs ANTERIOR (V8 + V9v5 + V3)
Simulando $10,000 USD con gestión de riesgo completa.

ENSEMBLE NUEVO:
├─ V8_Lateral: Bullish & Lateral trades
└─ V8_Bearish: Bearish trades (ADX > 25 & Minus_DI > Plus_DI)

ENSEMBLE ANTERIOR (para comparación):
├─ V9v5_Bullish: Bullish trades
├─ V8_Lateral: Lateral trades
└─ V3_Bearish: Bearish trades

CAPITAL: $10,000 USD
RIESGO: 2.5% por trade
PERÍODO: 2023-11-09 a 2025-11-08 (2 años, 17,520 candles)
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
print("PHASE 21: FULL BACKTEST SIMULATION - $10,000 CAPITAL")
print("="*80)
print()

# ================================================================================
# CONFIGURACIÓN
# ================================================================================

DATA_FILE = '/Users/jhonathan/scalpingBot/data/eth_futures_1h_master_dataset.csv'
MODEL_DIR = '/Users/jhonathan/scalpingBot/results/alpha_ensemble/'
OUTPUT_DIR = '/Users/jhonathan/scalpingBot/results/phase_21_full_backtest/'

Path(OUTPUT_DIR).mkdir(parents=True, exist_ok=True)

CAPITAL = 10000.0
RISK_PER_TRADE = 0.025  # 2.5%

print("CONFIGURACIÓN:")
print(f"  Capital inicial: ${CAPITAL:,.2f}")
print(f"  Riesgo por trade: {RISK_PER_TRADE*100:.1f}%")
print(f"  Data file: {DATA_FILE}")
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
# PASO 2: CARGAR MODELOS
# ================================================================================

print("="*80)
print("PASO 2: CARGANDO MODELOS")
print("="*80)
print()

models = {}

try:
    with open(f"{MODEL_DIR}V8_Lateral_model.pkl", "rb") as f:
        models['V8_Lateral'] = pickle.load(f)
    print("✓ V8_Lateral modelo cargado")
except Exception as e:
    print(f"✗ Error cargando V8_Lateral: {e}")
    models['V8_Lateral'] = None

try:
    with open(f"{MODEL_DIR}V8_Bearish_Specialist_model.pkl", "rb") as f:
        models['V8_Bearish'] = pickle.load(f)
    print("✓ V8_Bearish_Specialist modelo cargado")
except Exception as e:
    print(f"✗ Error cargando V8_Bearish: {e}")
    models['V8_Bearish'] = None

try:
    with open(f"{MODEL_DIR}V9v5_model.pkl", "rb") as f:
        models['V9v5'] = pickle.load(f)
    print("✓ V9v5_Bullish modelo cargado")
except Exception as e:
    print(f"✗ Error cargando V9v5: {e}")
    models['V9v5'] = None

try:
    with open(f"{MODEL_DIR}V3_model.pkl", "rb") as f:
        models['V3'] = pickle.load(f)
    print("✓ V3_Bearish modelo cargado")
except Exception as e:
    print(f"✗ Error cargando V3: {e}")
    models['V3'] = None

print()

# ================================================================================
# PASO 3: CALCULAR INDICADORES
# ================================================================================

print("="*80)
print("PASO 3: CALCULANDO INDICADORES")
print("="*80)
print()

closes = df['Close'].values.astype(np.float64)
highs = df['High'].values.astype(np.float64)
lows = df['Low'].values.astype(np.float64)
volumes = df['Volume'].values.astype(np.float64)

# EMAs
df['ema_9'] = talib.EMA(closes, timeperiod=9)
df['ema_21'] = talib.EMA(closes, timeperiod=21)
df['ema_50'] = talib.EMA(closes, timeperiod=50)
df['ema_200'] = talib.EMA(closes, timeperiod=200)

# ADX + DI
df['adx'] = talib.ADX(highs, lows, closes, timeperiod=14)
df['plus_di'] = talib.PLUS_DI(highs, lows, closes, timeperiod=14)
df['minus_di'] = talib.MINUS_DI(highs, lows, closes, timeperiod=14)

# MACD
df['macd'], df['macd_signal'], df['macd_hist'] = talib.MACD(closes)

# RSI
df['rsi'] = talib.RSI(closes, timeperiod=14)

# ATR
df['atr'] = talib.ATR(highs, lows, closes, timeperiod=14)

# Bollinger Bands
df['bb_upper'], df['bb_middle'], df['bb_lower'] = talib.BBANDS(closes, timeperiod=20)

# Volume MA
df['vol_ma_24'] = df['Volume'].rolling(24).mean()

print("✓ Indicadores calculados")
print()

# ================================================================================
# PASO 4: DEFINIR REGIME FILTERS
# ================================================================================

print("="*80)
print("PASO 4: DEFINIENDO FILTROS DE RÉGIMEN")
print("="*80)
print()

def get_regime_nuevo(row):
    """NUEVO ENSEMBLE: V8_Lateral + V8_Bearish"""
    adx = row.get('adx', 20)
    close = row.get('Close', 0)
    ema_200 = row.get('ema_200', close)
    minus_di = row.get('minus_di', 0)
    plus_di = row.get('plus_di', 0)
    macd = row.get('macd', 0)
    rsi = row.get('rsi', 50)
    vol = row.get('Volume', 0)
    vol_ma = row.get('vol_ma_24', vol)

    # V8_Bearish: Bearish strict (ADX > 25 AND Minus_DI > Plus_DI)
    if (adx > 25 and close < ema_200 and minus_di > plus_di):
        return 'V8_Bearish'

    # V8_Lateral: Default (Bullish, Lateral, o fallback)
    return 'V8_Lateral'

def get_regime_anterior(row):
    """ANTERIOR ENSEMBLE: V9v5 + V8 + V3"""
    adx = row.get('adx', 20)
    close = row.get('Close', 0)
    ema_200 = row.get('ema_200', close)
    macd = row.get('macd', 0)
    rsi = row.get('rsi', 50)
    vol = row.get('Volume', 0)
    vol_ma = row.get('vol_ma_24', vol)

    # V9v5_Bullish: Bullish LONG (priority 1)
    if (adx > 25 and
        close > ema_200 and
        macd > 0 and
        rsi < 80 and
        vol > 0.8 * vol_ma):
        return 'V9v5_Bullish'

    # V3_Bearish: Bearish SHORT (priority 2)
    if (adx > 25 and close < ema_200):
        return 'V3_Bearish'

    # V8_Lateral: Default fallback
    return 'V8_Lateral'

df['regime_nuevo'] = df.apply(get_regime_nuevo, axis=1)
df['regime_anterior'] = df.apply(get_regime_anterior, axis=1)

print("Distribución de regímenes - NUEVO ENSEMBLE:")
print(df['regime_nuevo'].value_counts())
print()

print("Distribución de regímenes - ANTERIOR ENSEMBLE:")
print(df['regime_anterior'].value_counts())
print()

# ================================================================================
# PASO 5: SIMULAR TRADES
# ================================================================================

print("="*80)
print("PASO 5: SIMULANDO TRADES")
print("="*80)
print()

def simulate_ensemble_backtest(df_data, regime_col, model_selector, ensemble_name, capital_inicial):
    """
    Simula backtest de un ensemble

    Args:
        df_data: DataFrame con datos e indicadores
        regime_col: Columna con régimen (regime_nuevo o regime_anterior)
        model_selector: Función para seleccionar modelo basado en régimen
        ensemble_name: Nombre del ensemble (para logging)
        capital_inicial: Capital inicial
    """

    trades = []
    df_sim = df_data.copy()
    df_sim = df_sim.dropna()

    current_position = None
    position_entry_idx = None
    position_entry_price = None
    position_side = None
    position_atr = None

    capital = capital_inicial

    for idx in range(1, len(df_sim) - 24):
        row = df_sim.iloc[idx]
        regime = row[regime_col]

        # ====================================================================
        # LÓGICA DE ENTRADA
        # ====================================================================

        if current_position is None:
            # Determinar si hay señal de entrada
            signal = False
            signal_type = None

            if regime == 'V8_Lateral':
                # Usar indicators como proxy (no features completas en este sim)
                # Para SHORT fallback: precio < EMA200, ADX > 25
                # Para LONG: precio > EMA200
                if row['Close'] < row['ema_200'] and row['adx'] > 25:
                    signal = True
                    signal_type = 'SHORT'
                elif row['Close'] > row['ema_200']:
                    signal = True
                    signal_type = 'LONG'

            elif regime == 'V8_Bearish':
                # SHORT signal
                if row['Close'] < row['ema_200'] and row['adx'] > 25 and row['minus_di'] > row['plus_di']:
                    signal = True
                    signal_type = 'SHORT'

            elif regime == 'V9v5_Bullish':
                # LONG signal
                if (row['adx'] > 25 and row['Close'] > row['ema_200'] and
                    row['macd'] > 0 and row['rsi'] < 80 and
                    row['Volume'] > 0.8 * row['vol_ma_24']):
                    signal = True
                    signal_type = 'LONG'

            elif regime == 'V3_Bearish':
                # SHORT signal
                if row['Close'] < row['ema_200'] and row['adx'] > 25:
                    signal = True
                    signal_type = 'SHORT'

            if signal:
                # Calcular tamaño de posición basado en riesgo
                atr = row['atr']
                if signal_type == 'LONG':
                    sl_distance = atr * 2.0
                    position_size = (capital * RISK_PER_TRADE) / sl_distance
                else:  # SHORT
                    sl_distance = atr * 2.0
                    position_size = (capital * RISK_PER_TRADE) / sl_distance

                current_position = {
                    'regime': regime,
                    'entry_idx': idx,
                    'entry_time': row['timestamp'],
                    'entry_price': row['Close'],
                    'atr': atr,
                    'position_size': position_size,
                    'side': signal_type,
                }
                position_entry_idx = idx
                position_entry_price = row['Close']
                position_side = signal_type
                position_atr = atr

        # ====================================================================
        # LÓGICA DE SALIDA
        # ====================================================================

        if current_position is not None:
            entry_price = current_position['entry_price']
            atr = current_position['atr']
            side = current_position['side']
            regime = current_position['regime']

            current_price = row['Close']

            exit_signal = None
            exit_price = None
            exit_reason = None

            if side == 'LONG':
                # Para LONG: TP cuando precio sube, SL cuando precio baja
                tp_price = entry_price + (atr * 1.5)
                sl_price = entry_price - (atr * 2.0)

                if current_price >= tp_price:
                    exit_price = tp_price
                    exit_reason = 'TP_HIT'
                elif current_price <= sl_price:
                    exit_price = sl_price
                    exit_reason = 'SL_HIT'
                elif row['Close'] < row['ema_200'] and row['adx'] > 25:
                    exit_price = current_price
                    exit_reason = 'REGIME_CHANGE'

            else:  # SHORT
                # Para SHORT: TP cuando precio cae, SL cuando precio sube
                tp_price = entry_price - (atr * 1.5)
                sl_price = entry_price + (atr * 2.0)

                if current_price <= tp_price:
                    exit_price = tp_price
                    exit_reason = 'TP_HIT'
                elif current_price >= sl_price:
                    exit_price = sl_price
                    exit_reason = 'SL_HIT'
                elif row['Close'] > row['ema_200'] or row['minus_di'] <= row['plus_di']:
                    exit_price = current_price
                    exit_reason = 'REGIME_CHANGE'

            if exit_reason:
                # Calcular PnL
                if side == 'LONG':
                    profit = (exit_price - entry_price) * current_position['position_size']
                else:  # SHORT
                    profit = (entry_price - exit_price) * current_position['position_size']

                profit_pct = ((exit_price - entry_price) / entry_price * 100) if side == 'LONG' else \
                             ((entry_price - exit_price) / entry_price * 100)

                trades.append({
                    'regime': regime,
                    'side': side,
                    'entry_time': current_position['entry_time'],
                    'entry_price': entry_price,
                    'exit_time': row['timestamp'],
                    'exit_price': exit_price,
                    'profit': profit,
                    'profit_pct': profit_pct,
                    'exit_reason': exit_reason,
                    'bars_held': idx - position_entry_idx,
                    'position_size': current_position['position_size'],
                })

                # Actualizar capital
                capital += profit
                current_position = None

    return pd.DataFrame(trades) if trades else pd.DataFrame(), capital

# ====================================================================
# BACKTESTEAR AMBOS ENSEMBLES
# ====================================================================

print("Backtesting NUEVO ENSEMBLE (V8_Lateral + V8_Bearish)...")
trades_nuevo, capital_final_nuevo = simulate_ensemble_backtest(
    df, 'regime_nuevo', None, 'NUEVO', CAPITAL
)
print(f"  ✓ {len(trades_nuevo)} trades generados")
print(f"  Capital final: ${capital_final_nuevo:,.2f}")
print()

print("Backtesting ANTERIOR ENSEMBLE (V9v5 + V8 + V3)...")
trades_anterior, capital_final_anterior = simulate_ensemble_backtest(
    df, 'regime_anterior', None, 'ANTERIOR', CAPITAL
)
print(f"  ✓ {len(trades_anterior)} trades generados")
print(f"  Capital final: ${capital_final_anterior:,.2f}")
print()

# ================================================================================
# PASO 6: CALCULAR MÉTRICAS
# ================================================================================

print("="*80)
print("PASO 6: CALCULANDO MÉTRICAS")
print("="*80)
print()

def calculate_metrics(trades_df, capital_inicial, ensemble_name):
    """Calcula métricas de backtesting"""

    if len(trades_df) == 0:
        return {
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
            'capital_final': capital_inicial,
            'largest_win': 0,
            'largest_loss': 0,
        }

    winning = (trades_df['profit'] > 0).sum()
    losing = (trades_df['profit'] < 0).sum()
    win_rate = winning / len(trades_df) * 100 if len(trades_df) > 0 else 0

    total_pnl = trades_df['profit'].sum()
    avg_pnl = trades_df['profit'].mean()
    total_pnl_pct = (total_pnl / capital_inicial) * 100

    # Profit factor
    gross_profit = trades_df[trades_df['profit'] > 0]['profit'].sum()
    gross_loss = abs(trades_df[trades_df['profit'] < 0]['profit'].sum())
    profit_factor = gross_profit / gross_loss if gross_loss > 0 else 0

    # Sharpe ratio
    returns = trades_df['profit'].values
    sharpe = (returns.mean() / (returns.std() + 1e-10)) * np.sqrt(252) if len(returns) > 1 and returns.std() > 0 else 0

    # Max drawdown (cumulative)
    cumsum = trades_df['profit'].cumsum()
    running_max = cumsum.cummax()
    drawdown = (cumsum - running_max) / (running_max + 1e-10)
    max_drawdown = drawdown.min() * 100 if len(drawdown) > 0 else 0

    # Largest win/loss
    largest_win = trades_df['profit'].max()
    largest_loss = trades_df['profit'].min()

    capital_final = capital_inicial + total_pnl

    return {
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
        'capital_final': capital_final,
        'largest_win': largest_win,
        'largest_loss': largest_loss,
    }

metrics_nuevo = calculate_metrics(trades_nuevo, CAPITAL, 'NUEVO')
metrics_anterior = calculate_metrics(trades_anterior, CAPITAL, 'ANTERIOR')

# ================================================================================
# PASO 7: MOSTRAR RESULTADOS COMPARATIVOS
# ================================================================================

print("="*80)
print("RESULTADOS COMPARATIVOS: NUEVO ENSEMBLE vs ANTERIOR ENSEMBLE")
print("="*80)
print()

print("┌─────────────────────────────────────┬────────────────┬────────────────┬──────────────┐")
print("│ MÉTRICA                             │  NUEVO ENSA.   │ ANTERIOR ENSA. │   MEJORA     │")
print("├─────────────────────────────────────┼────────────────┼────────────────┼──────────────┤")

comparisons = [
    ('Total Trades', 'total_trades', '{:.0f}'),
    ('Winning Trades', 'winning_trades', '{:.0f}'),
    ('Losing Trades', 'losing_trades', '{:.0f}'),
    ('Win Rate %', 'win_rate', '{:.1f}%'),
    ('Total PnL $', 'total_pnl', '${:.2f}'),
    ('Total PnL %', 'total_pnl_pct', '{:.2f}%'),
    ('Avg PnL/Trade $', 'avg_pnl', '${:.2f}'),
    ('Profit Factor', 'profit_factor', '{:.2f}'),
    ('Sharpe Ratio', 'sharpe_ratio', '{:.2f}'),
    ('Max Drawdown %', 'max_drawdown', '{:.1f}%'),
    ('Largest Win $', 'largest_win', '${:.2f}'),
    ('Largest Loss $', 'largest_loss', '${:.2f}'),
    ('Final Capital $', 'capital_final', '${:,.2f}'),
]

for metric_label, metric_key, fmt in comparisons:
    nuevo_val = metrics_nuevo[metric_key]
    anterior_val = metrics_anterior[metric_key]

    nuevo_str = fmt.format(nuevo_val)
    anterior_str = fmt.format(anterior_val)

    # Calcular mejora
    if anterior_val != 0 and metric_key not in ['max_drawdown', 'losing_trades', 'largest_loss']:
        if nuevo_val > anterior_val:
            mejora_str = f"+{((nuevo_val/anterior_val - 1)*100):.1f}%"
            symbol = "✅"
        else:
            mejora_str = f"{((nuevo_val/anterior_val - 1)*100):.1f}%"
            symbol = "❌" if nuevo_val < anterior_val else "⚪"
    elif metric_key in ['max_drawdown']:
        if nuevo_val > anterior_val:  # Menos drawdown es mejor (menos negativo)
            mejora_str = f"+{((anterior_val/nuevo_val - 1)*100):.1f}%"
            symbol = "✅"
        else:
            mejora_str = f"{((anterior_val/nuevo_val - 1)*100):.1f}%"
            symbol = "❌"
    else:
        mejora_str = "N/A"
        symbol = "⚪"

    print(f"│ {metric_label:35} │ {nuevo_str:>14} │ {anterior_str:>14} │ {symbol} {mejora_str:>10} │")

print("└─────────────────────────────────────┴────────────────┴────────────────┴──────────────┘")
print()

# ================================================================================
# PASO 8: ANÁLISIS DETALLADO
# ================================================================================

print("="*80)
print("ANÁLISIS DETALLADO")
print("="*80)
print()

print("NUEVO ENSEMBLE (V8_Lateral + V8_Bearish):")
print(f"  • Capital inicial: ${CAPITAL:,.2f}")
print(f"  • Capital final: ${metrics_nuevo['capital_final']:,.2f}")
print(f"  • PnL total: ${metrics_nuevo['total_pnl']:,.2f} ({metrics_nuevo['total_pnl_pct']:.2f}%)")
print(f"  • Trades: {metrics_nuevo['total_trades']} ({metrics_nuevo['winning_trades']}W / {metrics_nuevo['losing_trades']}L)")
print(f"  • Win Rate: {metrics_nuevo['win_rate']:.1f}%")
print(f"  • Sharpe: {metrics_nuevo['sharpe_ratio']:.2f}")
print()

print("ANTERIOR ENSEMBLE (V9v5 + V8 + V3):")
print(f"  • Capital inicial: ${CAPITAL:,.2f}")
print(f"  • Capital final: ${metrics_anterior['capital_final']:,.2f}")
print(f"  • PnL total: ${metrics_anterior['total_pnl']:,.2f} ({metrics_anterior['total_pnl_pct']:.2f}%)")
print(f"  • Trades: {metrics_anterior['total_trades']} ({metrics_anterior['winning_trades']}W / {metrics_anterior['losing_trades']}L)")
print(f"  • Win Rate: {metrics_anterior['win_rate']:.1f}%")
print(f"  • Sharpe: {metrics_anterior['sharpe_ratio']:.2f}")
print()

# ================================================================================
# PASO 9: RECOMENDACIÓN
# ================================================================================

print("="*80)
print("RECOMENDACIÓN FINAL")
print("="*80)
print()

pnl_diff = metrics_nuevo['total_pnl'] - metrics_anterior['total_pnl']

if pnl_diff > 0:
    print(f"✅ NUEVO ENSEMBLE ES MEJOR")
    print(f"   Mejora: ${abs(pnl_diff):,.2f} ({(abs(pnl_diff)/abs(metrics_anterior['total_pnl'])*100):.1f}% más ganancia)")
    recommendation = "NUEVO"
elif pnl_diff < 0:
    print(f"❌ ANTERIOR ENSEMBLE ES MEJOR")
    print(f"   Pérdida: ${abs(pnl_diff):,.2f} ({(abs(pnl_diff)/abs(metrics_nuevo['total_pnl'])*100):.1f}% menos ganancia)")
    recommendation = "ANTERIOR"
else:
    print(f"⚪ RESULTADOS EMPATADOS")
    recommendation = "ANALIZAR"

print()

# ================================================================================
# PASO 10: GUARDAR RESULTADOS
# ================================================================================

print("="*80)
print("GUARDANDO RESULTADOS")
print("="*80)
print()

# Guardar trades
trades_nuevo.to_csv(f"{OUTPUT_DIR}trades_nuevo_ensemble.csv", index=False)
trades_anterior.to_csv(f"{OUTPUT_DIR}trades_anterior_ensemble.csv", index=False)

print(f"✓ Trades NUEVO guardados: {OUTPUT_DIR}trades_nuevo_ensemble.csv")
print(f"✓ Trades ANTERIOR guardados: {OUTPUT_DIR}trades_anterior_ensemble.csv")
print()

# Guardar métricas
results = {
    'timestamp': datetime.now().isoformat(),
    'capital_inicial': CAPITAL,
    'risk_per_trade': RISK_PER_TRADE,
    'nuevo_ensemble': metrics_nuevo,
    'anterior_ensemble': metrics_anterior,
    'pnl_difference': pnl_diff,
    'recommendation': recommendation,
}

with open(f"{OUTPUT_DIR}comparison_metrics_full.json", 'w') as f:
    json.dump(results, f, indent=2, default=str)

print(f"✓ Métricas guardadas: {OUTPUT_DIR}comparison_metrics_full.json")
print()

# ================================================================================
# PASO 11: RESUMEN FINAL
# ================================================================================

print("="*80)
print("RESUMEN FINAL")
print("="*80)
print()

print("📊 PERFORMANCE SUMMARY:")
print()
print(f"NUEVO ENSEMBLE (V8_Lateral + V8_Bearish):")
print(f"  Capital Final: ${metrics_nuevo['capital_final']:,.2f}")
print(f"  ROI: {metrics_nuevo['total_pnl_pct']:.2f}%")
print()
print(f"ANTERIOR ENSEMBLE (V9v5 + V8 + V3):")
print(f"  Capital Final: ${metrics_anterior['capital_final']:,.2f}")
print(f"  ROI: {metrics_anterior['total_pnl_pct']:.2f}%")
print()

if recommendation == "NUEVO":
    print(f"✅ RECOMENDACIÓN: Implementar NUEVO ENSEMBLE")
    print(f"   Ganancia adicional: ${pnl_diff:,.2f}")
elif recommendation == "ANTERIOR":
    print(f"❌ RECOMENDACIÓN: Mantener ANTERIOR ENSEMBLE")
    print(f"   Pérdida con cambio: ${abs(pnl_diff):,.2f}")
else:
    print(f"⚪ RECOMENDACIÓN: Resultados muy similares, analizar otros factores")

print()

print("="*80)
print("PHASE 21 FULL BACKTEST SIMULATION - COMPLETADO")
print("="*80)
print()


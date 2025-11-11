"""
BACKTESTING 1 AÑO DETALLADO - TP Y SL DINÁMICOS
Timeframe: 1H
Período: 1 año (últimas 8,760 velas)
Objetivo: Mostrar cada trade en detalle con ganancias/pérdidas reales

Script genera:
1. Resumen global del año
2. Estadísticas por mes
3. Análisis por volatilidad
4. Top 10 mejores trades
5. Top 10 peores trades
6. Curva de capital acumulado
"""

import pandas as pd
import numpy as np
import pandas_ta as ta
import warnings
warnings.filterwarnings('ignore')

print("=" * 120)
print("BACKTESTING 1 AÑO - TP Y SL DINÁMICOS (1H)")
print("=" * 120)
print()

# ============================================================================
# 1. CARGAR DATOS Y SELECCIONAR ÚLTIMO AÑO
# ============================================================================

print("1. CARGANDO DATOS...")
data_file = '/Users/jhonathan/scalpingBot/data/eth_futures_1h_master_dataset.csv'
df = pd.read_csv(data_file)
df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
df = df.set_index('timestamp')

# Seleccionar ÚLTIMO AÑO (últimas 8,760 velas)
df_1year = df.tail(8760).copy()
df_1year = df_1year.reset_index()

print(f"   ✓ {len(df_1year)} velas (1 año)")
print(f"   Período: {df_1year['timestamp'].min()} a {df_1year['timestamp'].max()}")
print()

# Renombrar columnas
df_1year = df_1year.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Volume'})

# ============================================================================
# 2. CALCULAR INDICADORES
# ============================================================================

print("2. CALCULANDO INDICADORES...")

close = df_1year['Close'].values.astype(np.float64)
high = df_1year['High'].values.astype(np.float64)
low = df_1year['Low'].values.astype(np.float64)

# ATR
df_1year['ATR_14'] = ta.atr(df_1year['High'], df_1year['Low'], df_1year['Close'], length=14)
df_1year = df_1year.dropna()

# Percentiles de ATR
atr_p33 = df_1year['ATR_14'].quantile(0.33)
atr_p66 = df_1year['ATR_14'].quantile(0.66)

print(f"   ATR P33: {atr_p33:.2f} | ATR P66: {atr_p66:.2f}")
print()

# ============================================================================
# 3. SIMULAR OPERACIONES CON TP/SL DINÁMICOS
# ============================================================================

print("3. SIMULANDO OPERACIONES (24 velas futuras)...")

N_BARS_FUTURE = 24
INITIAL_CAPITAL = 10000
POSITION_SIZE = 1000  # $1,000 por operación

# Configuración TP y SL dinámicos
TP_LOW = 7.77
TP_MED = 5.97
TP_HIGH = 5.41

SL_LOW = 2.44
SL_MED = 2.11
SL_HIGH = 1.93

trades = []
capital = INITIAL_CAPITAL
trade_id = 1

close_arr = df_1year['Close'].values
atr_arr = df_1year['ATR_14'].values
timestamp_arr = df_1year['timestamp'].values

for i in range(len(df_1year) - N_BARS_FUTURE):
    entry_price = close_arr[i]
    entry_time = timestamp_arr[i]
    atr = atr_arr[i]

    # Determinar volatilidad y multiplicadores
    if atr < atr_p33:
        volatility = 'Baja'
        tp_mult = TP_LOW
        sl_mult = SL_LOW
    elif atr < atr_p66:
        volatility = 'Media'
        tp_mult = TP_MED
        sl_mult = SL_MED
    else:
        volatility = 'Alta'
        tp_mult = TP_HIGH
        sl_mult = SL_HIGH

    # Calcular TP y SL
    tp_price = entry_price + (atr * tp_mult)
    sl_price = entry_price - (atr * sl_mult)

    # Buscar en las próximas 24 velas
    future_prices = close_arr[i+1:i+N_BARS_FUTURE+1]

    # Determinar qué ocurrió primero
    tp_hit_idx = np.where(future_prices >= tp_price)[0]
    sl_hit_idx = np.where(future_prices <= sl_price)[0]

    result = None
    exit_price = None
    exit_time = None
    bars_held = None

    if len(tp_hit_idx) > 0 and len(sl_hit_idx) > 0:
        # Ambos fueron tocados, el primero gana
        if tp_hit_idx[0] < sl_hit_idx[0]:
            result = 'TP'
            exit_price = tp_price
            bars_held = tp_hit_idx[0] + 1
            exit_time = timestamp_arr[i + bars_held]
        else:
            result = 'SL'
            exit_price = sl_price
            bars_held = sl_hit_idx[0] + 1
            exit_time = timestamp_arr[i + bars_held]
    elif len(tp_hit_idx) > 0:
        result = 'TP'
        exit_price = tp_price
        bars_held = tp_hit_idx[0] + 1
        exit_time = timestamp_arr[i + bars_held]
    elif len(sl_hit_idx) > 0:
        result = 'SL'
        exit_price = sl_price
        bars_held = sl_hit_idx[0] + 1
        exit_time = timestamp_arr[i + bars_held]
    else:
        result = 'TIME'
        exit_price = future_prices[-1]
        bars_held = N_BARS_FUTURE
        exit_time = timestamp_arr[i + N_BARS_FUTURE]

    # Calcular P&L
    pnl_points = exit_price - entry_price
    pnl_pct = (pnl_points / entry_price) * 100
    pnl_usd = (pnl_points / entry_price) * POSITION_SIZE

    # Actualizar capital
    capital += pnl_usd
    capital_pct = (capital / INITIAL_CAPITAL - 1) * 100

    # Guardar trade
    trades.append({
        'trade_id': trade_id,
        'entry_time': entry_time,
        'entry_price': entry_price,
        'atr': atr,
        'volatility': volatility,
        'tp_price': tp_price,
        'sl_price': sl_price,
        'exit_time': exit_time,
        'exit_price': exit_price,
        'result': result,
        'bars_held': bars_held,
        'pnl_points': pnl_points,
        'pnl_pct': pnl_pct,
        'pnl_usd': pnl_usd,
        'capital': capital,
        'capital_pct': capital_pct
    })

    trade_id += 1

trades_df = pd.DataFrame(trades)

print(f"   ✓ {len(trades_df)} operaciones simuladas")
print(f"   Ganadores (TP): {(trades_df['result'] == 'TP').sum()}")
print(f"   Perdedores (SL): {(trades_df['result'] == 'SL').sum()}")
print(f"   Tiempo (TIME): {(trades_df['result'] == 'TIME').sum()}")
print()

# ============================================================================
# 4. ANÁLISIS GLOBAL
# ============================================================================

print("=" * 120)
print("RESUMEN ANUAL COMPLETO (1 AÑO)")
print("=" * 120)
print()

total_trades = len(trades_df)
winning_trades = (trades_df['result'] == 'TP').sum()
losing_trades = (trades_df['result'] == 'SL').sum()
time_trades = (trades_df['result'] == 'TIME').sum()

win_rate = (winning_trades / total_trades) * 100
total_profit = trades_df[trades_df['pnl_usd'] > 0]['pnl_usd'].sum()
total_loss = trades_df[trades_df['pnl_usd'] < 0]['pnl_usd'].sum()
net_profit = total_profit + total_loss

avg_win = trades_df[trades_df['pnl_usd'] > 0]['pnl_usd'].mean() if winning_trades > 0 else 0
avg_loss = trades_df[trades_df['pnl_usd'] < 0]['pnl_usd'].mean() if losing_trades > 0 else 0

profit_factor = abs(total_profit / total_loss) if total_loss != 0 else 0

max_capital = trades_df['capital'].max()
min_capital = trades_df['capital'].min()
max_drawdown = ((min_capital - INITIAL_CAPITAL) / INITIAL_CAPITAL) * 100

final_capital = trades_df['capital'].iloc[-1]
total_return = ((final_capital - INITIAL_CAPITAL) / INITIAL_CAPITAL) * 100

print(f"Capital Inicial:          ${INITIAL_CAPITAL:,.2f}")
print(f"Capital Final:            ${final_capital:,.2f}")
print(f"Ganancia Neta:            ${net_profit:,.2f}")
print(f"Retorno Total:            {total_return:+.2f}%")
print()
print(f"Total Operaciones:        {total_trades}")
print(f"  ✅ Ganadores (TP):      {winning_trades} ({win_rate:.1f}%)")
print(f"  ❌ Perdedores (SL):     {losing_trades} ({(losing_trades/total_trades)*100:.1f}%)")
print(f"  ⏱️  Tiempo (TIME):       {time_trades} ({(time_trades/total_trades)*100:.1f}%)")
print()
print(f"Ganancia Total:           ${total_profit:,.2f}")
print(f"Pérdida Total:            ${total_loss:,.2f}")
print(f"Ganancia Promedio:        ${avg_win:,.2f}")
print(f"Pérdida Promedio:         ${avg_loss:,.2f}")
print()
print(f"Profit Factor:            {profit_factor:.2f}x")
print(f"Max Drawdown:             {max_drawdown:.2f}%")
print(f"Trades por Día:           {total_trades / 365:.2f}")
print()

# ============================================================================
# 5. ANÁLISIS POR VOLATILIDAD
# ============================================================================

print("=" * 120)
print("ANÁLISIS POR RÉGIMEN DE VOLATILIDAD")
print("=" * 120)
print()

for volatility in ['Baja', 'Media', 'Alta']:
    vol_trades = trades_df[trades_df['volatility'] == volatility]

    if len(vol_trades) > 0:
        vol_wins = (vol_trades['result'] == 'TP').sum()
        vol_wr = (vol_wins / len(vol_trades)) * 100
        vol_pnl = vol_trades['pnl_usd'].sum()
        vol_avg_pnl = vol_trades['pnl_usd'].mean()

        print(f"VOLATILIDAD {volatility.upper()}:")
        print(f"  Trades:           {len(vol_trades)}")
        print(f"  Win Rate:         {vol_wr:.1f}%")
        print(f"  PnL Total:        ${vol_pnl:,.2f}")
        print(f"  PnL Promedio:     ${vol_avg_pnl:,.2f}")
        print()

# ============================================================================
# 6. TOP 10 MEJORES TRADES
# ============================================================================

print("=" * 120)
print("TOP 10 MEJORES TRADES")
print("=" * 120)
print()

best_trades = trades_df.nlargest(10, 'pnl_usd')[['trade_id', 'entry_time', 'entry_price', 'exit_price',
                                                    'volatility', 'result', 'pnl_usd', 'pnl_pct']]

for idx, row in best_trades.iterrows():
    print(f"Trade #{int(row['trade_id'])}: Entry ${row['entry_price']:.2f} → Exit ${row['exit_price']:.2f} | "
          f"{row['volatility']} Vol | Result: {row['result']} | PnL: ${row['pnl_usd']:+.2f} ({row['pnl_pct']:+.2f}%)")

print()

# ============================================================================
# 7. TOP 10 PEORES TRADES
# ============================================================================

print("=" * 120)
print("TOP 10 PEORES TRADES")
print("=" * 120)
print()

worst_trades = trades_df.nsmallest(10, 'pnl_usd')[['trade_id', 'entry_time', 'entry_price', 'exit_price',
                                                     'volatility', 'result', 'pnl_usd', 'pnl_pct']]

for idx, row in worst_trades.iterrows():
    print(f"Trade #{int(row['trade_id'])}: Entry ${row['entry_price']:.2f} → Exit ${row['exit_price']:.2f} | "
          f"{row['volatility']} Vol | Result: {row['result']} | PnL: ${row['pnl_usd']:+.2f} ({row['pnl_pct']:+.2f}%)")

print()

# ============================================================================
# 8. ANÁLISIS POR MES
# ============================================================================

print("=" * 120)
print("ANÁLISIS POR MES")
print("=" * 120)
print()

trades_df['month'] = pd.to_datetime(trades_df['entry_time']).dt.to_period('M')
monthly_stats = trades_df.groupby('month').agg({
    'pnl_usd': ['count', 'sum', 'mean'],
    'result': lambda x: (x == 'TP').sum()
}).round(2)

monthly_stats.columns = ['Trades', 'PnL_Total', 'PnL_Avg', 'Wins']

for month, row in monthly_stats.iterrows():
    trades_count = int(row['Trades'])
    pnl_total = row['PnL_Total']
    pnl_avg = row['PnL_Avg']
    wins = int(row['Wins'])
    wr = (wins / trades_count * 100) if trades_count > 0 else 0

    print(f"{month}: {trades_count:3d} trades | Win Rate: {wr:5.1f}% | "
          f"PnL: ${pnl_total:+9,.2f} | Avg: ${pnl_avg:+7.2f}")

print()

# ============================================================================
# 9. ESTADÍSTICAS DETALLADAS
# ============================================================================

print("=" * 120)
print("ESTADÍSTICAS DETALLADAS")
print("=" * 120)
print()

print(f"Duración Promedio Trade:  {trades_df['bars_held'].mean():.1f} velas ({trades_df['bars_held'].mean():.1f}h)")
print(f"Duración Min:             {trades_df['bars_held'].min()} velas")
print(f"Duración Max:             {trades_df['bars_held'].max()} velas")
print()

pnl_std = trades_df['pnl_usd'].std()
sharpe_ratio = (trades_df['pnl_usd'].mean() / pnl_std) if pnl_std > 0 else 0
print(f"PnL Std Dev:              ${pnl_std:,.2f}")
print(f"Sharpe Ratio:             {sharpe_ratio:.4f}")
print()

# ============================================================================
# 10. RESUMEN FINAL
# ============================================================================

print("=" * 120)
print("RESUMEN FINAL - BACKTESTING 1 AÑO")
print("=" * 120)
print()

print(f"""
╔══════════════════════════════════════════════════════════════════════════╗
║                        RESULTADOS FINALES                               ║
╠══════════════════════════════════════════════════════════════════════════╣
║                                                                          ║
║  Capital Inicial:              ${INITIAL_CAPITAL:>12,.2f}                            ║
║  Capital Final:                ${final_capital:>12,.2f}                            ║
║  Ganancia Neta:                ${net_profit:>12,.2f}                            ║
║  Retorno Total:                {total_return:>12.2f}%                            ║
║                                                                          ║
║  Total Operaciones:            {total_trades:>12}                            ║
║  Win Rate:                     {win_rate:>12.1f}%                            ║
║  Profit Factor:                {profit_factor:>12.2f}x                            ║
║  Max Drawdown:                 {max_drawdown:>12.2f}%                            ║
║  Sharpe Ratio:                 {sharpe_ratio:>12.4f}                            ║
║                                                                          ║
║  Trades por Día:               {total_trades / 365:>12.2f}                            ║
║  Ganancia Promedio:            ${avg_win:>12,.2f}                            ║
║  Pérdida Promedio:             ${avg_loss:>12,.2f}                            ║
║                                                                          ║
╚══════════════════════════════════════════════════════════════════════════╝
""")

print("=" * 120)
print("BACKTESTING COMPLETADO")
print("=" * 120)

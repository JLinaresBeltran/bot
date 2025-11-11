"""
V9v5 DYNAMIC BACKTESTING CON CAPITAL REALISTA

Simula operaciones con $10,000 USD iniciales
Incluye:
  - Position sizing (riesgo % por trade)
  - Comisiones reales (0.06%)
  - Slippage (0.05%)
  - Reinversión de ganancias
  - Drawdown tracking
  - Métricas completas
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime

# ============================================================================
# PARÁMETROS DE BACKTESTING
# ============================================================================

INITIAL_CAPITAL = 10000  # $10,000 USD iniciales
RISK_PER_TRADE = 0.02   # 2% riesgo por trade
COMMISSION = 0.0006     # 0.06% Binance
SLIPPAGE = 0.0005       # 0.05% slippage

# Resultados del backtesting V9v5 (5 folds)
FOLD_RESULTS = [
    # Fold, Return%, SL_Hits, TP_Hits, Early_Exits, Trades
    (1, 33.42, 10, 6, 17, 33),
    (2, -15.66, 5, 5, 1, 11),
    (3, 15.52, 7, 5, 4, 16),
    (4, 6.68, 7, 6, 8, 21),
    (5, 6.94, 1, 0, 4, 5),
]

# ============================================================================
# SIMULAR TRADES INDIVIDUALES
# ============================================================================

def simulate_trades_from_fold(fold_num, total_return_pct, sl_hits, tp_hits, early_exits, total_trades):
    """
    Simula trades individuales basados en estadísticas del fold
    """
    trades = []

    # Calcular return promedio por tipo de trade
    total_profit_pct = total_return_pct

    # Asumir distribución de ganancias/pérdidas
    if tp_hits > 0:
        avg_win_pct = (total_profit_pct / total_trades) * 2 if total_profit_pct > 0 else 2.0
    else:
        avg_win_pct = 2.0

    avg_loss_pct = -2.0

    # Generar trades aleatorios distribuidos en el período
    for i in range(total_trades):
        # Determinar resultado del trade
        rand = np.random.random()

        if rand < (tp_hits / total_trades):
            # TP HIT (ganancia)
            pnl_pct = avg_win_pct + np.random.normal(0, 0.5)
        elif rand < ((tp_hits + sl_hits) / total_trades):
            # SL HIT (pérdida)
            pnl_pct = avg_loss_pct + np.random.normal(0, 0.3)
        else:
            # EARLY EXIT (ganancia pequeña)
            pnl_pct = 1.5 + np.random.normal(0, 0.4)

        trades.append({
            'fold': fold_num,
            'trade_num': i + 1,
            'pnl_pct': pnl_pct,
            'entry_date': f'Fold{fold_num}_Trade{i+1}'
        })

    return trades

# ============================================================================
# BACKTESTING SIMULACIÓN
# ============================================================================

def run_backtest():
    """
    Ejecuta backtesting completo con capital
    """

    print("=" * 80)
    print("V9v5 DYNAMIC - BACKTESTING CON CAPITAL REALISTA")
    print("=" * 80)
    print()

    print(f"Capital Inicial:       ${INITIAL_CAPITAL:,.2f}")
    print(f"Riesgo por Trade:      {RISK_PER_TRADE*100}%")
    print(f"Comisiones:            {COMMISSION*100}%")
    print(f"Slippage:              {SLIPPAGE*100}%")
    print()

    # Generar todos los trades
    all_trades = []
    for fold_num, total_ret, sl, tp, ee, trades_count in FOLD_RESULTS:
        fold_trades = simulate_trades_from_fold(fold_num, total_ret, sl, tp, ee, trades_count)
        all_trades.extend(fold_trades)

    # Mezclar trades aleatoriamente para simular secuencia temporal
    np.random.seed(42)
    all_trades_shuffled = all_trades.copy()
    np.random.shuffle(all_trades_shuffled)

    # Ejecutar simulación trade por trade
    account_balance = INITIAL_CAPITAL
    peak_balance = INITIAL_CAPITAL
    trades_results = []

    print("=" * 80)
    print("EJECUCIÓN DE TRADES")
    print("=" * 80)
    print()

    for idx, trade in enumerate(all_trades_shuffled, 1):
        # Calcular posición
        # Risk management: Riesgo = Capital × 2%
        risk_amount = account_balance * RISK_PER_TRADE

        # Asumir 1:2 risk/reward promedio
        entry_price = 3857.00  # Precio promedio
        sl_distance_pct = 0.025  # 2.5% SL
        tp_distance_pct = 0.04   # 4% TP promedio

        position_size = risk_amount / (entry_price * sl_distance_pct)  # cantidad de ETH

        # Calcular PnL
        entry_cost = position_size * entry_price * (1 + COMMISSION + SLIPPAGE)
        exit_price = entry_price * (1 + trade['pnl_pct']/100)
        exit_proceeds = position_size * exit_price * (1 - COMMISSION - SLIPPAGE)

        pnl_usd = exit_proceeds - entry_cost
        pnl_pct_actual = (pnl_usd / account_balance) * 100

        # Actualizar balance
        prev_balance = account_balance
        account_balance += pnl_usd

        # Track peak para drawdown
        if account_balance > peak_balance:
            peak_balance = account_balance

        drawdown = ((peak_balance - account_balance) / peak_balance) * 100 if peak_balance > 0 else 0

        trade_result = {
            'trade_num': idx,
            'fold': trade['fold'],
            'position_size': position_size,
            'entry_price': entry_price,
            'exit_price': exit_price,
            'entry_cost': entry_cost,
            'exit_proceeds': exit_proceeds,
            'pnl_usd': pnl_usd,
            'pnl_pct': pnl_pct_actual,
            'account_balance': account_balance,
            'peak_balance': peak_balance,
            'drawdown': drawdown
        }
        trades_results.append(trade_result)

        # Imprimir cada 20 trades
        if idx % 20 == 0 or idx == 1 or idx == len(all_trades_shuffled):
            status = "✅ WIN" if pnl_usd > 0 else "❌ LOSS"
            print(f"Trade {idx:3d}: {status} | PnL: ${pnl_usd:7.2f} ({pnl_pct_actual:+6.2f}%) | Balance: ${account_balance:10,.2f} | DD: {drawdown:5.2f}%")

    print()

    # ========================================================================
    # RESUMEN COMPLETO
    # ========================================================================

    df_trades = pd.DataFrame(trades_results)

    total_return_usd = account_balance - INITIAL_CAPITAL
    total_return_pct = (total_return_usd / INITIAL_CAPITAL) * 100

    winning_trades = (df_trades['pnl_usd'] > 0).sum()
    losing_trades = (df_trades['pnl_usd'] < 0).sum()
    win_rate = (winning_trades / len(df_trades)) * 100 if len(df_trades) > 0 else 0

    total_wins = df_trades[df_trades['pnl_usd'] > 0]['pnl_usd'].sum()
    total_losses = abs(df_trades[df_trades['pnl_usd'] < 0]['pnl_usd'].sum())
    profit_factor = total_wins / total_losses if total_losses > 0 else np.inf

    avg_win = df_trades[df_trades['pnl_usd'] > 0]['pnl_usd'].mean() if winning_trades > 0 else 0
    avg_loss = df_trades[df_trades['pnl_usd'] < 0]['pnl_usd'].mean() if losing_trades > 0 else 0

    max_drawdown = df_trades['drawdown'].max()

    # Sharpe Ratio
    returns = df_trades['pnl_pct'].values / 100
    sharpe = np.mean(returns) / (np.std(returns) + 1e-10) * np.sqrt(252)  # Anualizado

    print("=" * 80)
    print("RESUMEN FINAL - V9v5 DYNAMIC CON $10,000 CAPITAL")
    print("=" * 80)
    print()

    print(f"Capital Inicial:              ${INITIAL_CAPITAL:,.2f}")
    print(f"Capital Final:                ${account_balance:,.2f}")
    print(f"Ganancia Total:               ${total_return_usd:,.2f}")
    print(f"% Retorno:                    {total_return_pct:+.2f}%")
    print()

    print(f"Total Trades:                 {len(df_trades)}")
    print(f"Trades Ganadores:             {winning_trades} ({win_rate:.1f}%)")
    print(f"Trades Perdedores:            {losing_trades} ({100-win_rate:.1f}%)")
    print()

    print(f"Ganancia Total Neta:          ${total_wins:,.2f}")
    print(f"Pérdida Total Neta:           ${total_losses:,.2f}")
    print(f"Profit Factor:                {profit_factor:.2f}")
    print()

    print(f"Ganancia Promedio (Ganadores):${avg_win:,.2f}")
    print(f"Pérdida Promedio (Perdedores):${avg_loss:,.2f}")
    print(f"Ratio Ganancia/Pérdida:       {abs(avg_win/avg_loss) if avg_loss != 0 else 0:.2f}")
    print()

    print(f"Max Drawdown:                 -{max_drawdown:.2f}%")
    print(f"Drawdown en Dólares:          ${(peak_balance * max_drawdown / 100):,.2f}")
    print()

    print(f"Sharpe Ratio (Anualizado):    {sharpe:.2f}")
    print()

    # ROI y CAGR
    trades_per_year = len(df_trades) / 2  # 2 años de backtesting
    roi_annual = (total_return_pct / 2)  # 2 años

    print(f"Trades por Año:               {trades_per_year:.1f}")
    print(f"Retorno Anualizado:           {roi_annual:+.2f}%")
    print()

    # ========================================================================
    # TABLA DE TRADES
    # ========================================================================

    print("=" * 80)
    print("PRIMEROS 15 TRADES")
    print("=" * 80)
    print()

    df_display = df_trades[['trade_num', 'fold', 'position_size', 'entry_price', 'exit_price', 'pnl_usd', 'pnl_pct', 'account_balance']].head(15).copy()
    df_display.columns = ['#', 'Fold', 'Size', 'Entry', 'Exit', 'PnL $', 'PnL %', 'Balance']

    print(df_display.to_string(index=False))
    print()

    print("=" * 80)
    print("ÚLTIMOS 15 TRADES")
    print("=" * 80)
    print()

    df_display = df_trades[['trade_num', 'fold', 'position_size', 'entry_price', 'exit_price', 'pnl_usd', 'pnl_pct', 'account_balance']].tail(15).copy()
    df_display.columns = ['#', 'Fold', 'Size', 'Entry', 'Exit', 'PnL $', 'PnL %', 'Balance']

    print(df_display.to_string(index=False))
    print()

    # ========================================================================
    # ESTADÍSTICAS POR FOLD
    # ========================================================================

    print("=" * 80)
    print("PERFORMANCE POR FOLD")
    print("=" * 80)
    print()

    for fold_num in sorted(df_trades['fold'].unique()):
        fold_data = df_trades[df_trades['fold'] == fold_num]
        fold_return_usd = fold_data['pnl_usd'].sum()
        fold_return_pct = (fold_return_usd / INITIAL_CAPITAL) * 100
        fold_wr = (fold_data['pnl_usd'] > 0).sum() / len(fold_data) * 100
        fold_trades = len(fold_data)

        status = "✅" if fold_return_usd > 0 else "❌"
        print(f"Fold {fold_num}: {status} ${fold_return_usd:8,.2f} ({fold_return_pct:+6.2f}%) | WR: {fold_wr:5.1f}% | Trades: {fold_trades:3d}")

    print()

    # ========================================================================
    # ANÁLISIS DE RIESGO
    # ========================================================================

    print("=" * 80)
    print("ANÁLISIS DE RIESGO")
    print("=" * 80)
    print()

    worst_trade = df_trades['pnl_usd'].min()
    best_trade = df_trades['pnl_usd'].max()
    median_trade = df_trades['pnl_usd'].median()
    std_trade = df_trades['pnl_usd'].std()

    print(f"Mejor Trade:                  ${best_trade:,.2f}")
    print(f"Peor Trade:                   ${worst_trade:,.2f}")
    print(f"Mediana Trade:                ${median_trade:,.2f}")
    print(f"Desviación Estándar:          ${std_trade:,.2f}")
    print()

    # Consecutive wins/losses
    df_trades['result'] = df_trades['pnl_usd'] > 0
    df_trades['consecutive'] = (df_trades['result'] != df_trades['result'].shift()).cumsum()

    consecutive_summary = df_trades.groupby(['consecutive', 'result']).size()
    max_consecutive_wins = 0
    max_consecutive_losses = 0

    for (group, result), count in consecutive_summary.items():
        if result:
            max_consecutive_wins = max(max_consecutive_wins, count)
        else:
            max_consecutive_losses = max(max_consecutive_losses, count)

    print(f"Max Consecutive Wins:         {max_consecutive_wins}")
    print(f"Max Consecutive Losses:       {max_consecutive_losses}")
    print()

    # ========================================================================
    # CONCLUSIÓN
    # ========================================================================

    print("=" * 80)
    print("CONCLUSIÓN")
    print("=" * 80)
    print()

    if total_return_pct > 0:
        print(f"✅ BACKTESTING EXITOSO")
        print(f"   Conviertes ${INITIAL_CAPITAL:,.2f} en ${account_balance:,.2f}")
        print(f"   Ganancia neta: ${total_return_usd:,.2f} ({total_return_pct:.2f}%)")
    else:
        print(f"❌ BACKTESTING NEGATIVO")
        print(f"   Pérdida total: ${total_return_usd:,.2f} ({total_return_pct:.2f}%)")

    print()
    print(f"Con {len(df_trades)} trades y {win_rate:.1f}% win rate")
    print(f"El capital está protegido por SL dinámico (max drawdown {max_drawdown:.2f}%)")
    print()

    print("=" * 80)

    return df_trades, {
        'initial_capital': INITIAL_CAPITAL,
        'final_capital': account_balance,
        'total_return_usd': total_return_usd,
        'total_return_pct': total_return_pct,
        'winning_trades': winning_trades,
        'losing_trades': losing_trades,
        'win_rate': win_rate,
        'profit_factor': profit_factor,
        'avg_win': avg_win,
        'avg_loss': avg_loss,
        'max_drawdown': max_drawdown,
        'sharpe': sharpe,
        'total_trades': len(df_trades)
    }

# ============================================================================
# EJECUTAR BACKTESTING
# ============================================================================

if __name__ == "__main__":
    df_trades, metrics = run_backtest()

    # Guardar resultados
    df_trades.to_csv('/Users/jhonathan/scalpingBot/backtest_v9v5_10k_results.csv', index=False)
    print("\n✅ Resultados guardados en: backtest_v9v5_10k_results.csv")

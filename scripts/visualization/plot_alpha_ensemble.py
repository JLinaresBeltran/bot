"""
Triple Ensemble Visualization
==============================
Crea gráficos profesionales mostrando:
1. Precio ETH con trades por modelo (V5, V9v5, V8)
2. Equity curve y drawdown
3. Distribución de regímenes
4. Performance por modelo
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.dates import DateFormatter
from datetime import datetime
import warnings

warnings.filterwarnings('ignore')

# Configuración de estilo
plt.rcParams['figure.figsize'] = (20, 14)
plt.rcParams['font.size'] = 10
plt.style.use('seaborn-v0_8-darkgrid' if 'seaborn-v0_8-darkgrid' in plt.style.available else 'default')

print("Cargando datos...")

# Cargar datos
data_file = '/Users/jhonathan/scalpingBot/data/eth_futures_1h_3years.csv'
df = pd.read_csv(data_file)
df['timestamp'] = pd.to_datetime(df['timestamp'])

# Usar solo el conjunto de test (último año)
train_size = 17520
test_df = df.iloc[train_size:train_size + 8760].copy().reset_index(drop=True)

# Cargar trades
trades_file = '/Users/jhonathan/scalpingBot/results/triple_ensemble_backtest/trades.csv'
trades_df = pd.read_csv(trades_file)
trades_df['entry_time'] = pd.to_datetime(trades_df['entry_time'])
trades_df['exit_time'] = pd.to_datetime(trades_df['exit_time'])

print(f"Test data: {len(test_df)} candles")
print(f"Trades: {len(trades_df)} trades")

# ================================================================================
# Crear figure con múltiples subplots
# ================================================================================

fig = plt.figure(figsize=(22, 16))

# Crear layout grid
gs = fig.add_gridspec(4, 2, hspace=0.35, wspace=0.3)

# ================================================================================
# SUBPLOT 1: Precio con Trades
# ================================================================================

ax1 = fig.add_subplot(gs[0:2, :])

# Plot precio
ax1.plot(test_df['timestamp'], test_df['close'], 'k-', linewidth=1.5, label='ETH Price', alpha=0.7)

# Colores por modelo
colors = {'V5': '#FF4444', 'V9v5': '#44FF44', 'V8': '#4444FF'}
markers = {'LONG': '^', 'SHORT': 'v'}

# Separar por modelo
for model in ['V8', 'V9v5', 'V5']:  # Orden para que V5 (importante) esté arriba
    model_trades = trades_df[trades_df['model'] == model]

    # Entry points
    entries = model_trades[model_trades['side'] == 'LONG']
    for _, trade in entries.iterrows():
        ax1.scatter(trade['entry_time'], trade['entry_price'],
                   marker='^', s=80, color=colors[model], alpha=0.6, edgecolor='black', linewidth=0.5)

    # SHORT entries
    shorts = model_trades[model_trades['side'] == 'SHORT']
    for _, trade in shorts.iterrows():
        ax1.scatter(trade['entry_time'], trade['entry_price'],
                   marker='v', s=80, color=colors[model], alpha=0.6, edgecolor='black', linewidth=0.5)

# Leyenda
v5_patch = mpatches.Patch(color=colors['V5'], label=f'V5 Bearish (SHORT) - 33 trades')
v9v5_patch = mpatches.Patch(color=colors['V9v5'], label=f'V9v5 Bullish (LONG) - 5 trades')
v8_patch = mpatches.Patch(color=colors['V8'], label=f'V8 Lateral (LONG) - 124 trades')
up_marker = plt.Line2D([0], [0], marker='^', color='w', markerfacecolor='gray', markersize=8, label='Entry LONG')
down_marker = plt.Line2D([0], [0], marker='v', color='w', markerfacecolor='gray', markersize=8, label='Entry SHORT')

ax1.legend(handles=[v5_patch, v9v5_patch, v8_patch, up_marker, down_marker],
          loc='upper left', fontsize=11, framealpha=0.95)

ax1.set_xlabel('Date', fontsize=12, fontweight='bold')
ax1.set_ylabel('ETH Price (USDT)', fontsize=12, fontweight='bold')
ax1.set_title('Triple Ensemble Trading Signals - ETH/USDT 1H', fontsize=14, fontweight='bold')
ax1.grid(True, alpha=0.3)
ax1.xaxis.set_major_formatter(DateFormatter('%Y-%m-%d'))
plt.setp(ax1.xaxis.get_majorticklabels(), rotation=45, ha='right')

# ================================================================================
# SUBPLOT 2: Equity Curve
# ================================================================================

ax2 = fig.add_subplot(gs[2, 0])

# Calcular equity curve
capital = 10000
trades_sorted = trades_df.sort_values('entry_time').reset_index(drop=True)
equity = [capital]
dates = [test_df.iloc[0]['timestamp']]

for _, trade in trades_sorted.iterrows():
    equity.append(equity[-1] + trade['profit'])
    dates.append(trade['exit_time'])

# Agregar punto final
equity.append(equity[-1])
dates.append(test_df.iloc[-1]['timestamp'])

# Plot equity
ax2.plot(dates, equity, 'b-', linewidth=2, label='Equity Curve')
ax2.fill_between(dates, capital, equity, alpha=0.2, color='blue')
ax2.axhline(y=capital, color='gray', linestyle='--', linewidth=1, alpha=0.5)

# Estadísticas
final_equity = equity[-1]
total_return = ((final_equity - capital) / capital) * 100
ax2.text(0.5, 0.95, f'Final: ${final_equity:,.0f} | Return: {total_return:.2f}%',
        transform=ax2.transAxes, fontsize=11, fontweight='bold',
        bbox=dict(boxstyle='round', facecolor='lightgreen', alpha=0.8),
        verticalalignment='top', horizontalalignment='center')

ax2.set_xlabel('Date', fontsize=11, fontweight='bold')
ax2.set_ylabel('Capital (USD)', fontsize=11, fontweight='bold')
ax2.set_title('Equity Curve', fontsize=12, fontweight='bold')
ax2.grid(True, alpha=0.3)
ax2.xaxis.set_major_formatter(DateFormatter('%Y-%m-%d'))
plt.setp(ax2.xaxis.get_majorticklabels(), rotation=45, ha='right')
ax2.legend(loc='upper left', fontsize=10)

# ================================================================================
# SUBPLOT 3: Drawdown
# ================================================================================

ax3 = fig.add_subplot(gs[2, 1])

# Calcular drawdown
peak = np.maximum.accumulate(equity)
drawdown = ((np.array(equity) - peak) / peak) * 100

ax3.fill_between(dates, 0, drawdown, color='red', alpha=0.5)
ax3.plot(dates, drawdown, 'r-', linewidth=1.5)
ax3.set_xlabel('Date', fontsize=11, fontweight='bold')
ax3.set_ylabel('Drawdown (%)', fontsize=11, fontweight='bold')
ax3.set_title('Drawdown Over Time', fontsize=12, fontweight='bold')
ax3.grid(True, alpha=0.3)
ax3.xaxis.set_major_formatter(DateFormatter('%Y-%m-%d'))
plt.setp(ax3.xaxis.get_majorticklabels(), rotation=45, ha='right')

# Texto con max drawdown
max_dd = drawdown.min()
ax3.text(0.5, 0.1, f'Max DD: {max_dd:.2f}%',
        transform=ax3.transAxes, fontsize=11, fontweight='bold',
        bbox=dict(boxstyle='round', facecolor='lightyellow', alpha=0.8),
        horizontalalignment='center')

# ================================================================================
# SUBPLOT 4: Performance por Modelo
# ================================================================================

ax4 = fig.add_subplot(gs[3, 0])

models = ['V5\nBearish', 'V9v5\nBullish', 'V8\nLateral']
trades_count = [33, 5, 124]
pnl_values = [1064, -21, 168]
colors_bar = ['#FF4444', '#44FF44', '#4444FF']

x_pos = np.arange(len(models))
bars = ax4.bar(x_pos, pnl_values, color=colors_bar, alpha=0.7, edgecolor='black', linewidth=1.5)

# Agregar valores en las barras
for i, (bar, trades, pnl) in enumerate(zip(bars, trades_count, pnl_values)):
    height = bar.get_height()
    ax4.text(bar.get_x() + bar.get_width()/2., height,
            f'${pnl:+.0f}\n({trades} trades)',
            ha='center', va='bottom' if height > 0 else 'top', fontweight='bold', fontsize=10)

ax4.axhline(y=0, color='black', linestyle='-', linewidth=1)
ax4.set_ylabel('Total PnL (USD)', fontsize=11, fontweight='bold')
ax4.set_title('Profit by Model', fontsize=12, fontweight='bold')
ax4.set_xticks(x_pos)
ax4.set_xticklabels(models, fontsize=10, fontweight='bold')
ax4.grid(True, alpha=0.3, axis='y')

# ================================================================================
# SUBPLOT 5: Win Rate por Modelo
# ================================================================================

ax5 = fig.add_subplot(gs[3, 1])

win_rates = []
for model in ['V5', 'V9v5', 'V8']:
    model_trades = trades_df[trades_df['model'] == model]
    wins = len(model_trades[model_trades['profit'] > 0])
    total = len(model_trades)
    win_rate = (wins / total * 100) if total > 0 else 0
    win_rates.append(win_rate)

bars = ax5.bar(x_pos, win_rates, color=colors_bar, alpha=0.7, edgecolor='black', linewidth=1.5)

# Agregar valores
for bar, wr in zip(bars, win_rates):
    height = bar.get_height()
    ax5.text(bar.get_x() + bar.get_width()/2., height,
            f'{wr:.1f}%',
            ha='center', va='bottom', fontweight='bold', fontsize=10)

ax5.axhline(y=50, color='gray', linestyle='--', linewidth=1, alpha=0.5, label='50% break-even')
ax5.set_ylabel('Win Rate (%)', fontsize=11, fontweight='bold')
ax5.set_title('Win Rate by Model', fontsize=12, fontweight='bold')
ax5.set_xticks(x_pos)
ax5.set_xticklabels(models, fontsize=10, fontweight='bold')
ax5.set_ylim([0, 100])
ax5.grid(True, alpha=0.3, axis='y')
ax5.legend(fontsize=9)

# ================================================================================
# Título general
# ================================================================================

fig.suptitle('TRIPLE ENSEMBLE PHASE 15 - DETAILED PERFORMANCE ANALYSIS\nETH/USDT 1H | Nov 2024 - Nov 2025 | Capital: $10k → $11,210.77 (+12.11%)',
            fontsize=16, fontweight='bold', y=0.995)

# ================================================================================
# Guardar figura
# ================================================================================

output_path = '/Users/jhonathan/scalpingBot/results/triple_ensemble_visualization.png'
plt.savefig(output_path, dpi=150, bbox_inches='tight')
print(f"\n✅ Gráfico guardado: {output_path}")

# ================================================================================
# Crear gráfico adicional: Distribución de regímenes
# ================================================================================

fig2, axes = plt.subplots(2, 2, figsize=(16, 10))

# SUBPLOT 1: Pie chart de regímenes
ax = axes[0, 0]
regime_hours = {'V8': 7414, 'V5': 1220, 'V9v5': 126}
colors_pie = ['#4444FF', '#FF4444', '#44FF44']
wedges, texts, autotexts = ax.pie(regime_hours.values(), labels=regime_hours.keys(), autopct='%1.1f%%',
                                    colors=colors_pie, startangle=90, textprops={'fontsize': 11, 'fontweight': 'bold'})
ax.set_title('Market Regime Distribution (Hours)', fontsize=12, fontweight='bold')

# SUBPLOT 2: Trades por modelo (pie)
ax = axes[0, 1]
model_trades_count = {'V8': 124, 'V5': 33, 'V9v5': 5}
wedges, texts, autotexts = ax.pie(model_trades_count.values(), labels=model_trades_count.keys(), autopct='%1.1f%%',
                                    colors=colors_pie, startangle=90, textprops={'fontsize': 11, 'fontweight': 'bold'})
ax.set_title('Trade Distribution by Model', fontsize=12, fontweight='bold')

# SUBPLOT 3: Ganancia promedio por trade
ax = axes[1, 0]
avg_profits = [1064/33, -21/5, 168/124]
models_list = ['V5', 'V9v5', 'V8']
bars = ax.bar(models_list, avg_profits, color=colors_bar, alpha=0.7, edgecolor='black', linewidth=1.5)
for bar, avg_pnl in zip(bars, avg_profits):
    height = bar.get_height()
    ax.text(bar.get_x() + bar.get_width()/2., height,
            f'${avg_pnl:+.2f}',
            ha='center', va='bottom' if height > 0 else 'top', fontweight='bold', fontsize=10)
ax.axhline(y=0, color='black', linestyle='-', linewidth=1)
ax.set_ylabel('Avg PnL per Trade (USD)', fontsize=11, fontweight='bold')
ax.set_title('Average Profit per Trade', fontsize=12, fontweight='bold')
ax.grid(True, alpha=0.3, axis='y')

# SUBPLOT 4: Estadísticas consolidadas
ax = axes[1, 1]
ax.axis('off')

stats_text = f"""
TRIPLE ENSEMBLE CONSOLIDATED METRICS

Total Trades:           162
Winning Trades:         80 (49.4%)
Losing Trades:          82 (50.6%)

Total PnL:              +$1,210.77
Initial Capital:        $10,000.00
Final Capital:          $11,210.77
Return:                 +12.11%

Sharpe Ratio:           0.78
Max Drawdown:           -13.03%
Profit Factor:          1.14
Avg Trade PnL:          $7.47

Model Performance:
  V5 (Bearish):         +$1,064 (88% of total)
  V8 (Lateral):         +$168   (14% of total)
  V9v5 (Bullish):       -$21    (-2% of total)

Regime Changes:         273
Avg Time in Trade:      ~72 hours
"""

ax.text(0.1, 0.95, stats_text, transform=ax.transAxes,
        fontsize=11, verticalalignment='top', family='monospace',
        bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))

fig2.suptitle('TRIPLE ENSEMBLE - SUMMARY STATISTICS', fontsize=14, fontweight='bold')
plt.tight_layout()

output_path2 = '/Users/jhonathan/scalpingBot/results/triple_ensemble_statistics.png'
plt.savefig(output_path2, dpi=150, bbox_inches='tight')
print(f"✅ Gráfico estadístico guardado: {output_path2}")

print("\n✅ ¡Visualizaciones completadas!")
print(f"\nArchivos generados:")
print(f"  1. {output_path}")
print(f"  2. {output_path2}")


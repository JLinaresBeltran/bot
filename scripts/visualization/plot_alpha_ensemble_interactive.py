"""
Triple Ensemble Interactive Visualization
===========================================
Crea gráficos interactivos con Plotly que permiten:
- Zoom y pan
- Hover para detalles
- Toggle de series
- Exportar como HTML para abrir en navegador
"""

import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime
import warnings

warnings.filterwarnings('ignore')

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
# FIGURA 1: PRECIO + TRADES INTERACTIVO
# ================================================================================

fig1 = make_subplots(
    rows=2, cols=1,
    shared_xaxes=True,
    vertical_spacing=0.1,
    subplot_titles=("ETH/USDT Price with Trading Signals", "Equity Curve"),
    specs=[[{"secondary_y": False}], [{"secondary_y": False}]]
)

# Plot precio
fig1.add_trace(
    go.Scatter(
        x=test_df['timestamp'],
        y=test_df['close'],
        name='ETH Price',
        mode='lines',
        line=dict(color='black', width=1),
        hovertemplate='<b>Date</b>: %{x}<br><b>Price</b>: $%{y:,.2f}<extra></extra>',
        showlegend=True
    ),
    row=1, col=1
)

# Colores y marcadores por modelo
color_map = {'V5': '#FF4444', 'V9v5': '#44FF44', 'V8': '#4444FF'}
marker_map = {'LONG': 'triangle-up', 'SHORT': 'triangle-down'}

# Agregar trades
for model in ['V8', 'V9v5', 'V5']:  # Orden para visualización
    model_trades = trades_df[trades_df['model'] == model]

    for side in ['LONG', 'SHORT']:
        side_trades = model_trades[model_trades['side'] == side]

        if len(side_trades) > 0:
            hover_text = []
            for _, trade in side_trades.iterrows():
                text = (
                    f"<b>{model} - {side}</b><br>"
                    f"Entry: {trade['entry_time']}<br>"
                    f"Entry Price: ${trade['entry_price']:,.2f}<br>"
                    f"Exit Price: ${trade['exit_price']:,.2f}<br>"
                    f"PnL: ${trade['profit']:+.2f} ({trade['profit_pct']:+.2f}%)<br>"
                    f"Hold: {trade['bars_held']}h<br>"
                    f"Exit: {trade['exit_reason']}"
                )
                hover_text.append(text)

            fig1.add_trace(
                go.Scatter(
                    x=side_trades['entry_time'],
                    y=side_trades['entry_price'],
                    name=f'{model} - {side}',
                    mode='markers',
                    marker=dict(
                        size=8,
                        color=color_map[model],
                        symbol=marker_map[side],
                        line=dict(color='black', width=1),
                        opacity=0.7
                    ),
                    text=hover_text,
                    hovertemplate='%{text}<extra></extra>',
                    showlegend=True
                ),
                row=1, col=1
            )

# ================================================================================
# Equity Curve
# ================================================================================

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

fig1.add_trace(
    go.Scatter(
        x=dates,
        y=equity,
        name='Equity Curve',
        mode='lines',
        line=dict(color='blue', width=2),
        fill='tozeroy',
        fillcolor='rgba(0, 0, 255, 0.2)',
        hovertemplate='<b>Date</b>: %{x}<br><b>Capital</b>: $%{y:,.0f}<extra></extra>',
        showlegend=True
    ),
    row=2, col=1
)

# Línea de capital inicial
fig1.add_hline(y=capital, line_dash="dash", line_color="gray", row=2, col=1, opacity=0.5)

# Update layout
fig1.update_xaxes(title_text="Date", row=2, col=1)
fig1.update_yaxes(title_text="Price (USDT)", row=1, col=1)
fig1.update_yaxes(title_text="Capital (USD)", row=2, col=1)

fig1.update_layout(
    title_text="<b>TRIPLE ENSEMBLE PHASE 15 - INTERACTIVE TRADING ANALYSIS</b><br>" +
               "ETH/USDT 1H | Nov 2024 - Nov 2025 | Capital: $10k → $11,210.77 (+12.11%)",
    hovermode='x unified',
    height=900,
    template='plotly_dark',
    font=dict(size=11),
)

# Guardar
output1 = '/Users/jhonathan/scalpingBot/results/interactive_trades.html'
fig1.write_html(output1)
print(f"✅ Gráfico interactivo guardado: {output1}")

# ================================================================================
# FIGURA 2: DRAWDOWN + PERFORMANCE METRICS
# ================================================================================

fig2 = make_subplots(
    rows=2, cols=2,
    subplot_titles=(
        "Drawdown Over Time",
        "Cumulative PnL by Model",
        "Win Rate by Model",
        "Trade Distribution"
    ),
    specs=[
        [{"secondary_y": False}, {"secondary_y": False}],
        [{"secondary_y": False}, {"type": "pie"}]
    ]
)

# Drawdown
peak = np.maximum.accumulate(equity)
drawdown = ((np.array(equity) - peak) / peak) * 100

fig2.add_trace(
    go.Scatter(
        x=dates,
        y=drawdown,
        name='Drawdown',
        mode='lines',
        line=dict(color='red', width=2),
        fill='tozeroy',
        fillcolor='rgba(255, 0, 0, 0.2)',
        hovertemplate='<b>Date</b>: %{x}<br><b>Drawdown</b>: %{y:.2f}%<extra></extra>',
    ),
    row=1, col=1
)

# Cumulative PnL por modelo
models = ['V5', 'V9v5', 'V8']
colors = {'V5': '#FF4444', 'V9v5': '#44FF44', 'V8': '#4444FF'}

for model in models:
    model_trades = trades_df[trades_df['model'] == model].sort_values('exit_time')
    cumulative_pnl = [0]
    dates_model = [test_df.iloc[0]['timestamp']]

    for _, trade in model_trades.iterrows():
        cumulative_pnl.append(cumulative_pnl[-1] + trade['profit'])
        dates_model.append(trade['exit_time'])

    fig2.add_trace(
        go.Scatter(
            x=dates_model,
            y=cumulative_pnl,
            name=f'{model} PnL',
            mode='lines',
            line=dict(color=colors[model], width=2),
            hovertemplate='<b>%{fullData.name}</b><br><b>Date</b>: %{x}<br><b>PnL</b>: $%{y:+.0f}<extra></extra>',
        ),
        row=1, col=2
    )

# Win Rates
win_rates_list = []
for model in models:
    model_trades = trades_df[trades_df['model'] == model]
    wins = len(model_trades[model_trades['profit'] > 0])
    total = len(model_trades)
    win_rate = (wins / total * 100) if total > 0 else 0
    win_rates_list.append(win_rate)

fig2.add_trace(
    go.Bar(
        x=models,
        y=win_rates_list,
        name='Win Rate',
        marker=dict(color=[colors[m] for m in models]),
        text=[f'{wr:.1f}%' for wr in win_rates_list],
        textposition='auto',
        hovertemplate='<b>%{x}</b><br><b>Win Rate</b>: %{y:.2f}%<extra></extra>',
    ),
    row=2, col=1
)

# Trade distribution pie
trade_counts = [len(trades_df[trades_df['model'] == m]) for m in models]
fig2.add_trace(
    go.Pie(
        labels=models,
        values=trade_counts,
        marker=dict(colors=[colors[m] for m in models]),
        hovertemplate='<b>%{label}</b><br><b>Trades</b>: %{value}<br><b>Percent</b>: %{percent}<extra></extra>',
    ),
    row=2, col=2
)

# Update axes
fig2.update_yaxes(title_text="Drawdown (%)", row=1, col=1)
fig2.update_yaxes(title_text="Cumulative PnL (USD)", row=1, col=2)
fig2.update_yaxes(title_text="Win Rate (%)", row=2, col=1)

fig2.update_layout(
    title_text="<b>TRIPLE ENSEMBLE - DETAILED METRICS</b>",
    hovermode='closest',
    height=900,
    template='plotly_dark',
    font=dict(size=11),
    showlegend=True
)

output2 = '/Users/jhonathan/scalpingBot/results/interactive_metrics.html'
fig2.write_html(output2)
print(f"✅ Gráfico de métricas guardado: {output2}")

# ================================================================================
# FIGURA 3: DISTRIBUCIÓN HORARIA DE REGÍMENES
# ================================================================================

fig3 = make_subplots(
    rows=1, cols=1,
    specs=[[{"secondary_y": False}]]
)

# Crear series de régimen desde los trades
test_df_copy = test_df.copy()
test_df_copy['regime'] = 'V8'  # Default

for _, trade in trades_df.iterrows():
    entry = trade['entry_time']
    exit = trade['exit_time']
    model = trade['model']

    mask = (test_df_copy['timestamp'] >= entry) & (test_df_copy['timestamp'] <= exit)
    test_df_copy.loc[mask, 'regime'] = model

# Contar horas por régimen
regime_colors = {'V5': '#FF4444', 'V9v5': '#44FF44', 'V8': '#4444FF'}
regime_data = test_df_copy.groupby('regime').size()

fig3.add_trace(
    go.Bar(
        x=regime_data.index,
        y=regime_data.values,
        name='Hours in Regime',
        marker=dict(color=[regime_colors.get(r, 'gray') for r in regime_data.index]),
        text=[f'{v} hours<br>({v/len(test_df_copy)*100:.1f}%)' for v in regime_data.values],
        textposition='auto',
        hovertemplate='<b>%{x}</b><br><b>Hours</b>: %{y}<br><b>Percent</b>: %{customdata:.1f}%<extra></extra>',
        customdata=[v/len(test_df_copy)*100 for v in regime_data.values]
    ),
    row=1, col=1
)

fig3.update_yaxes(title_text="Hours", row=1, col=1)
fig3.update_xaxes(title_text="Market Regime", row=1, col=1)

fig3.update_layout(
    title_text="<b>Market Regime Distribution (Hours in Each Regime)</b>",
    height=600,
    template='plotly_dark',
    font=dict(size=12),
)

output3 = '/Users/jhonathan/scalpingBot/results/interactive_regime_distribution.html'
fig3.write_html(output3)
print(f"✅ Gráfico de distribución de regímenes guardado: {output3}")

# ================================================================================
# FIGURA 4: TABLA INTERACTIVA DE TRADES
# ================================================================================

trades_display = trades_df.copy()
trades_display['entry_time'] = trades_display['entry_time'].dt.strftime('%Y-%m-%d %H:%M')
trades_display['exit_time'] = trades_display['exit_time'].dt.strftime('%Y-%m-%d %H:%M')
trades_display = trades_display[[
    'entry_time', 'model', 'side', 'entry_price', 'exit_price', 'profit', 'profit_pct', 'bars_held', 'exit_reason'
]]

fig4 = go.Figure(data=[go.Table(
    header=dict(
        values=['<b>' + col + '</b>' for col in trades_display.columns],
        fill_color='#1f77b4',
        align='center',
        font=dict(color='white', size=12)
    ),
    cells=dict(
        values=[trades_display[col] for col in trades_display.columns],
        fill_color=['rgba(255,255,255,0.2)' if i % 2 == 0 else 'rgba(255,255,255,0.1)' for i in range(len(trades_display))],
        align='center',
        font=dict(size=11),
        height=25
    )
)])

fig4.update_layout(
    title_text="<b>ALL TRADES DETAILED LOG</b>",
    height=1200,
    template='plotly_dark',
)

output4 = '/Users/jhonathan/scalpingBot/results/interactive_trades_table.html'
fig4.write_html(output4)
print(f"✅ Tabla de trades guardada: {output4}")

# ================================================================================
# RESUMEN
# ================================================================================

print("\n" + "="*80)
print("✅ INTERACTIVE VISUALIZATIONS GENERATED")
print("="*80)
print("\nArchivos HTML interactivos creados:")
print(f"\n1. {output1}")
print("   → Precio + Señales de Trading + Curva de Capital (ZOOM Y PAN)")
print(f"\n2. {output2}")
print("   → Drawdown + PnL por Modelo + Win Rates + Distribución")
print(f"\n3. {output3}")
print("   → Distribución de Regímenes por Horas")
print(f"\n4. {output4}")
print("   → Tabla completa de 162 trades (ordena, filtra, etc.)")
print("\nPara visualizar:")
print("  1. Abre cualquier archivo .html en tu navegador")
print("  2. Haz zoom con scroll del mouse")
print("  3. Desplaza con click izquierdo + arrastrar")
print("  4. Hover para ver detalles")
print("  5. Click en leyenda para toggle de series")
print("  6. Doble click para resetear zoom")
print("="*80)


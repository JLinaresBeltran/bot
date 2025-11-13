#!/usr/bin/env python3
"""
V8_BEARISH PURE-ML BACKTEST
===========================

Backtest que aísla el valor del modelo V8_Bearish_Enhanced sin filtros de régimen.

Especificaciones:
- Modelo: V8_Bearish_Enhanced_model.pkl (28 features optimizadas)
- Filtros de Régimen: ANULADOS (PURE-ML)
- Take-Profit: 1.5×ATR (aumentado desde 1.0×ATR)
- Stop-Loss: 2.5×ATR (reducido desde 3.0×ATR)
- Ratio R:R: 0.60:1 (1.5 / 2.5)
- Capital: $10,000 USD
- Período: 2023-11-09 a 2025-11-08 (2 años)

Objetivo: Determinar si el modelo V8_Bearish_Enhanced tiene capacidad predictiva real.
Break-Even Win Rate: 62.5% (con ratio 0.60:1)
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
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings('ignore')

print("\n" + "="*80)
print("V8_BEARISH PURE-ML BACKTEST - ISOLATED MODEL EVALUATION")
print("="*80)
print()

# ================================================================================
# PASO 1: CARGAR MODELO Y DATOS
# ================================================================================

print("="*80)
print("PASO 1: CARGANDO MODELO Y DATOS")
print("="*80)
print()

MODEL_FILE = '/Users/jhonathan/scalpingBot/results/v8_bearish_enhanced/V8_Bearish_Enhanced_model.pkl'
DATA_FILE = '/Users/jhonathan/scalpingBot/data/eth_futures_1h_master_dataset.csv'
OUTPUT_DIR = '/Users/jhonathan/scalpingBot/results/v8_bearish_pure_ml_backtest/'
Path(OUTPUT_DIR).mkdir(parents=True, exist_ok=True)

# Load model
try:
    with open(MODEL_FILE, 'rb') as f:
        model_data = pickle.load(f)
    model = model_data['model']
    scaler = model_data['scaler']
    feature_cols = model_data['features']
    print("✓ V8_Bearish_Enhanced model cargado")
    print(f"  Features: {len(feature_cols)}")
except Exception as e:
    print(f"✗ Error cargando modelo: {e}")
    exit(1)

# Load data
df = pd.read_csv(DATA_FILE)
df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
df = df.sort_values('timestamp').reset_index(drop=True)
df = df.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Volume'})

print(f"✓ {len(df):,} candles cargados")
print(f"  Período: {df['timestamp'].min()} a {df['timestamp'].max()}")
print()

# ================================================================================
# PASO 2: FEATURE ENGINEERING PARA PREDICCIONES
# ================================================================================

print("="*80)
print("PASO 2: CALCULANDO 28 FEATURES PARA PREDICCIONES")
print("="*80)
print()

closes = df['Close'].values.astype(np.float64)
highs = df['High'].values.astype(np.float64)
lows = df['Low'].values.astype(np.float64)
volumes = df['Volume'].values.astype(np.float64)

# ===== GRUPO 1: TA-Lib Core Features =====
df['SMA_20'] = talib.SMA(closes, timeperiod=20)
df['SMA_50'] = talib.SMA(closes, timeperiod=50)
df['SMA_200'] = talib.SMA(closes, timeperiod=200)
df['EMA_12'] = talib.EMA(closes, timeperiod=12)
df['EMA_26'] = talib.EMA(closes, timeperiod=26)

df['Price_Below_SMA20'] = (df['Close'] < df['SMA_20']).astype(int)
df['Price_Below_SMA50'] = (df['Close'] < df['SMA_50']).astype(int)
df['Price_Below_SMA200'] = (df['Close'] < df['SMA_200']).astype(int)
df['EMA12_Below_EMA26'] = (df['EMA_12'] < df['EMA_26']).astype(int)

# ===== GRUPO 2: RSI with Divergence =====
df['RSI_14'] = talib.RSI(closes, timeperiod=14)
df['RSI_21'] = talib.RSI(closes, timeperiod=21)

df['Price_Change_5'] = df['Close'].diff(5)
df['RSI_Change_5'] = df['RSI_14'].diff(5)
df['RSI_Divergence_Bearish'] = (
    (df['Price_Change_5'] > 0) &
    (df['RSI_Change_5'] < 0)
).astype(int)

df['RSI_Overbought_Reversal'] = (
    (df['RSI_14'] > 70) &
    (df['RSI_Change_5'] < 0)
).astype(int)

# ===== GRUPO 3: MACD =====
df['MACD'], df['MACD_Signal'], df['MACD_Hist'] = talib.MACD(closes)
df['MACD_Below_Signal'] = (df['MACD'] < df['MACD_Signal']).astype(int)
df['MACD_Hist_Negative'] = (df['MACD_Hist'] < 0).astype(int)

# ===== GRUPO 4: Bollinger Bands =====
df['BB_Upper'], df['BB_Middle'], df['BB_Lower'] = talib.BBANDS(closes, timeperiod=20, nbdevup=2, nbdevdn=2)
df['Price_Below_BB_Lower'] = (df['Close'] < df['BB_Lower']).astype(int)
df['Price_Near_BB_Upper'] = ((df['Close'] > df['BB_Upper'] * 0.95) & (df['Close'] < df['BB_Upper'])).astype(int)

# ===== GRUPO 5: Volatility =====
df['ATR_14'] = talib.ATR(highs, lows, closes, timeperiod=14)
df['NATR_14'] = talib.NATR(highs, lows, closes, timeperiod=14)

# ===== GRUPO 6: ADX & Directional =====
df['ADX_14'] = talib.ADX(highs, lows, closes, timeperiod=14)
df['Plus_DI'] = talib.PLUS_DI(highs, lows, closes, timeperiod=14)
df['Minus_DI'] = talib.MINUS_DI(highs, lows, closes, timeperiod=14)

df['Minus_DI_Above_Plus_DI'] = (df['Minus_DI'] > df['Plus_DI']).astype(int)
df['ADX_Strong'] = (df['ADX_14'] > 25).astype(int)

# ===== GRUPO 7: Volume =====
df['Volume_MA_24'] = df['Volume'].rolling(24).mean()
df['Volume_MA_100'] = df['Volume'].rolling(100).mean()
df['Volume_Ratio'] = df['Volume'] / df['Volume_MA_24']
df['Volume_Below_MA'] = (df['Volume'] < df['Volume_MA_24']).astype(int)
df['Volume_Trend_Down'] = (df['Volume'].diff(5) < 0).astype(int)

# ===== GRUPO 8: OBV & Money Flow =====
df['OBV'] = talib.OBV(closes, volumes)
df['OBV_Signal'] = talib.SMA(df['OBV'], timeperiod=20)
df['OBV_Below_Signal'] = (df['OBV'] < df['OBV_Signal']).astype(int)

df['MFI_14'] = talib.MFI(highs, lows, closes, volumes, timeperiod=14)
df['MFI_Below_50'] = (df['MFI_14'] < 50).astype(int)

# ===== GRUPO 9: Stochastic =====
df['Stoch_K'], df['Stoch_D'] = talib.STOCH(highs, lows, closes, fastk_period=14, slowk_period=3, slowd_period=3)
df['Stoch_Below_50'] = (df['Stoch_K'] < 50).astype(int)

# ===== GRUPO 10: Exhaustion Pattern =====
df['High_5'] = df['High'].rolling(5).max()
df['Low_5'] = df['Low'].rolling(5).min()
df['Volume_5'] = df['Volume'].rolling(5).mean()

df['Higher_High'] = (df['High'] > df['High'].shift(5)).astype(int)
df['Volume_Declining'] = (df['Volume_5'] < df['Volume'].shift(5)).astype(int)
df['Exhaustion_Pattern_Bullish'] = (
    (df['Higher_High'] == 1) &
    (df['Volume_Declining'] == 1)
).astype(int)

# ===== GRUPO 11: Support/Resistance =====
df['Support_20'] = df['Low'].rolling(20).min()
df['Resistance_20'] = df['High'].rolling(20).max()

df['Support_Breakout'] = (
    (df['Close'] < df['Support_20']) &
    (df['Close'].shift(1) > df['Support_20'].shift(1))
).astype(int)

df['Price_Near_Resistance'] = (
    (df['Close'] > df['Resistance_20'] * 0.95) &
    (df['Close'] < df['Resistance_20'])
).astype(int)

# ===== GRUPO 12: Momentum =====
df['ROC_12'] = talib.ROC(closes, timeperiod=12)
df['ROC_Negative'] = (df['ROC_12'] < 0).astype(int)

df['CCI_14'] = talib.CCI(highs, lows, closes, timeperiod=14)
df['CCI_Overbought'] = (df['CCI_14'] > 100).astype(int)

print("✓ 28 features calculadas")
print()

# ================================================================================
# PASO 3: GENERAR PREDICCIONES DEL MODELO
# ================================================================================

print("="*80)
print("PASO 3: GENERANDO PREDICCIONES DEL MODELO")
print("="*80)
print()

# Preparar features para el modelo
X = df[feature_cols].dropna()
indices = X.index

print(f"Filas disponibles para predicción: {len(X):,}")

# Scale features
X_scaled = scaler.transform(X)

# Get predictions
try:
    predictions = model.predict(X_scaled)
    probabilities = model.predict_proba(X_scaled)
    print(f"✓ Predicciones generadas")
    print(f"  Señal SHORT (1): {(predictions == 1).sum():,}")
    print(f"  Señal NO-SHORT (0): {(predictions == 0).sum():,}")
except Exception as e:
    print(f"✗ Error en predicciones: {e}")
    exit(1)

# Mapa predictions al dataframe original
df['model_prediction'] = 0
df.loc[indices, 'model_prediction'] = predictions

print()

# ================================================================================
# PASO 4: SIMULAR TRADES CON PURE-ML (SIN FILTROS)
# ================================================================================

print("="*80)
print("PASO 4: SIMULANDO TRADES PURE-ML (SIN FILTROS DE RÉGIMEN)")
print("="*80)
print()

CAPITAL = 10000.0
RISK_PER_TRADE = 0.025

# ADJUSTED TP/SL
TP_MULT_SHORT = 1.5   # Aumentado desde 1.0
SL_MULT_SHORT = 2.5   # Reducido desde 3.0

print(f"Configuración de Riesgo:")
print(f"  TP: {TP_MULT_SHORT}×ATR (1.5×)")
print(f"  SL: {SL_MULT_SHORT}×ATR (2.5×)")
print(f"  Ratio R:R: {TP_MULT_SHORT/SL_MULT_SHORT:.2f}:1")
print(f"  Break-Even Win Rate: {SL_MULT_SHORT/(TP_MULT_SHORT+SL_MULT_SHORT)*100:.1f}%")
print()

trades = []
running_capital = CAPITAL
position_active = False
entry_price = None
entry_atr = None
entry_idx = None
entry_time = None
position_size = 0

for idx in range(len(df)):
    current_row = df.iloc[idx]
    current_price = current_row['Close']
    current_atr = current_row['atr'] if 'atr' in current_row.index else current_row['ATR_14']
    signal = current_row['model_prediction'] if idx in df.index else 0

    if pd.isna(current_atr) or current_atr == 0:
        continue

    # ========== CLOSE EXISTING POSITION ==========
    if position_active:
        should_close = False
        exit_reason = None
        exit_price = None

        # TP for SHORT (price goes down)
        tp_price = entry_price - (entry_atr * TP_MULT_SHORT)
        # SL for SHORT (price goes up)
        sl_price = entry_price + (entry_atr * SL_MULT_SHORT)

        if current_price <= tp_price:
            exit_price = tp_price
            exit_reason = 'TP_HIT'
            should_close = True
        elif current_price >= sl_price:
            exit_price = sl_price
            exit_reason = 'SL_HIT'
            should_close = True

        if should_close:
            profit = (entry_price - exit_price) * position_size
            running_capital += profit

            trades.append({
                'entry_time': entry_time,
                'entry_price': entry_price,
                'entry_atr': entry_atr,
                'exit_time': current_row['timestamp'],
                'exit_price': exit_price,
                'profit': profit,
                'profit_pct': (profit / (entry_price * position_size)) * 100 if position_size > 0 else 0,
                'exit_reason': exit_reason,
                'bars_held': idx - entry_idx,
                'tp_level': entry_price - (entry_atr * TP_MULT_SHORT),
                'sl_level': entry_price + (entry_atr * SL_MULT_SHORT)
            })

            position_active = False

    # ========== OPEN NEW POSITION (PURE-ML, NO REGIME FILTER) ==========
    if not position_active and signal == 1:
        sl_distance = current_atr * SL_MULT_SHORT
        position_size = (running_capital * RISK_PER_TRADE) / sl_distance

        position_active = True
        entry_price = current_price
        entry_atr = current_atr
        entry_idx = idx
        entry_time = current_row['timestamp']

# Close final position if active
if position_active:
    final_price = df.iloc[-1]['Close']
    profit = (entry_price - final_price) * position_size
    running_capital += profit

    trades.append({
        'entry_time': entry_time,
        'entry_price': entry_price,
        'entry_atr': entry_atr,
        'exit_time': df.iloc[-1]['timestamp'],
        'exit_price': final_price,
        'profit': profit,
        'profit_pct': (profit / (entry_price * position_size)) * 100 if position_size > 0 else 0,
        'exit_reason': 'END_OF_DATA',
        'bars_held': len(df) - entry_idx,
        'tp_level': entry_price - (entry_atr * TP_MULT_SHORT),
        'sl_level': entry_price + (entry_atr * SL_MULT_SHORT)
    })

trades_df = pd.DataFrame(trades)

print(f"✓ Simulación completada")
print(f"  Trades generados: {len(trades_df)}")
print(f"  Capital final: ${running_capital:,.2f}")
print()

# ================================================================================
# PASO 5: CALCULAR MÉTRICAS
# ================================================================================

print("="*80)
print("PASO 5: CALCULANDO MÉTRICAS DE PERFORMANCE")
print("="*80)
print()

if len(trades_df) > 0:
    total_pnl = trades_df['profit'].sum()
    winning_trades = (trades_df['profit'] > 0).sum()
    losing_trades = (trades_df['profit'] < 0).sum()
    win_rate = (winning_trades / len(trades_df) * 100) if len(trades_df) > 0 else 0

    avg_win = trades_df[trades_df['profit'] > 0]['profit'].mean() if winning_trades > 0 else 0
    avg_loss = abs(trades_df[trades_df['profit'] < 0]['profit'].mean()) if losing_trades > 0 else 0

    profit_factor = 0
    if losing_trades > 0:
        total_profit = trades_df[trades_df['profit'] > 0]['profit'].sum()
        total_loss = abs(trades_df[trades_df['profit'] < 0]['profit'].sum())
        if total_loss > 0:
            profit_factor = total_profit / total_loss

    sharpe_ratio = 0
    if len(trades_df) > 1:
        returns = trades_df['profit'] / CAPITAL
        if returns.std() > 0:
            sharpe_ratio = returns.mean() / returns.std()

    max_drawdown = 0
    running_max = CAPITAL
    for trade in trades:
        running_capital_temp = CAPITAL
        for t in trades[:trades.index(trade) + 1]:
            running_capital_temp += t['profit']
        running_max = max(running_max, running_capital_temp)
        drawdown = (running_capital_temp - running_max) / running_max * 100
        max_drawdown = min(max_drawdown, drawdown)

    largest_win = trades_df['profit'].max()
    largest_loss = trades_df['profit'].min()

    print(f"\n📊 RESUMEN GENERAL:")
    print(f"  Capital Inicial:      ${CAPITAL:>15,.2f}")
    print(f"  Capital Final:        ${running_capital:>15,.2f}")
    print(f"  Total PnL:            ${total_pnl:>15,.2f}")
    print(f"  ROI:                  {((running_capital - CAPITAL) / CAPITAL * 100):>15.2f}%")
    print()
    print(f"📈 ESTADÍSTICAS DE TRADES:")
    print(f"  Total Trades:         {len(trades_df):>15}")
    print(f"  Winning Trades:       {winning_trades:>15}")
    print(f"  Losing Trades:        {losing_trades:>15}")
    print(f"  Win Rate:             {win_rate:>15.1f}%")
    print(f"  Avg Win:              ${avg_win:>15,.2f}")
    print(f"  Avg Loss:             ${avg_loss:>15,.2f}")
    print()
    print(f"⚖️ RISK METRICS:")
    print(f"  Profit Factor:        {profit_factor:>15.2f}")
    print(f"  Sharpe Ratio:         {sharpe_ratio:>15.2f}")
    print(f"  Max Drawdown:         {max_drawdown:>15.2f}%")
    print(f"  Largest Win:          ${largest_win:>15,.2f}")
    print(f"  Largest Loss:         ${largest_loss:>15,.2f}")

# ================================================================================
# PASO 6: GUARDAR RESULTADOS
# ================================================================================

print("\n" + "="*80)
print("PASO 6: GUARDANDO RESULTADOS")
print("="*80)
print()

trades_df.to_csv(f'{OUTPUT_DIR}v8_bearish_pure_ml_trades.csv', index=False)
print(f"✓ Trades guardados: {OUTPUT_DIR}v8_bearish_pure_ml_trades.csv")

metrics = {
    'timestamp': datetime.now().isoformat(),
    'strategy': 'V8_BEARISH_PURE_ML',
    'description': 'Pure ML backtest without regime filters',
    'model': 'V8_Bearish_Enhanced_model.pkl',
    'total_features': len(feature_cols),
    'capital_inicial': float(CAPITAL),
    'capital_final': float(running_capital),
    'risk_per_trade': float(RISK_PER_TRADE),
    'tp_mult': float(TP_MULT_SHORT),
    'sl_mult': float(SL_MULT_SHORT),
    'risk_reward_ratio': float(TP_MULT_SHORT / SL_MULT_SHORT),
    'break_even_win_rate': float(SL_MULT_SHORT / (TP_MULT_SHORT + SL_MULT_SHORT) * 100),
    'metrics': {
        'total_trades': int(len(trades_df)),
        'winning_trades': int(winning_trades),
        'losing_trades': int(losing_trades),
        'win_rate': float(win_rate),
        'total_pnl': float(total_pnl),
        'total_pnl_pct': float((total_pnl / CAPITAL) * 100),
        'avg_win': float(avg_win),
        'avg_loss': float(avg_loss),
        'profit_factor': float(profit_factor),
        'sharpe_ratio': float(sharpe_ratio),
        'max_drawdown': float(max_drawdown),
        'largest_win': float(largest_win),
        'largest_loss': float(largest_loss)
    },
    'validation': {
        'actual_win_rate': float(win_rate),
        'break_even_win_rate': float(SL_MULT_SHORT / (TP_MULT_SHORT + SL_MULT_SHORT) * 100),
        'is_profitable': float(total_pnl) > 0,
        'break_even_exceeded': float(win_rate) >= float(SL_MULT_SHORT / (TP_MULT_SHORT + SL_MULT_SHORT) * 100)
    }
}

with open(f'{OUTPUT_DIR}pure_ml_backtest_metrics.json', 'w') as f:
    json.dump(metrics, f, indent=2)
print(f"✓ Métricas guardadas: {OUTPUT_DIR}pure_ml_backtest_metrics.json")

print()
print("="*80)
print("✅ PURE-ML BACKTEST COMPLETADO")
print("="*80)

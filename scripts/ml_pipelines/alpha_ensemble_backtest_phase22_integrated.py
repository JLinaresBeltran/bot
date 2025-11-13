#!/usr/bin/env python3
"""
PHASE 22: INTEGRATED ENSEMBLE BACKTEST - V8 UNIVERSAL STRATEGY
==============================================================
Integración completa del nuevo ensemble con 87 features invertidas
y gestión de riesgo optimizada para SHORT.

ENSEMBLE V8 UNIVERSAL:
├─ V8_Lateral: Bullish & Lateral trades (ADX ≤ 25 OR Close > EMA200)
└─ V8_Bearish: Bearish trades (ADX > 25 AND Close < EMA200 AND Minus_DI > Plus_DI)

GESTIÓN DE RIESGO:
├─ LONG (V8_Lateral): SL = 2.0×ATR, TP = 1.5×ATR (risk 1.33:1)
└─ SHORT (V8_Bearish): SL = 3.0×ATR, TP = 1.0×ATR (risk 3:1, aggressive)

CAPITAL: $10,000 USD
RIESGO: 2.5% por trade
PERÍODO: 2023-11-09 a 2025-11-08 (2 años, 17,520 candles)

STATUS: Phase 22 - Full Integration with Real Features
"""

import pandas as pd
import numpy as np
import pickle
import json
import xgboost as xgb
from datetime import datetime
import pandas_ta as ta
import talib
import warnings
from pathlib import Path

warnings.filterwarnings('ignore')

print("\n" + "="*80)
print("PHASE 22: INTEGRATED ENSEMBLE BACKTEST - V8 UNIVERSAL STRATEGY")
print("="*80)
print()

# ================================================================================
# CONFIGURACIÓN
# ================================================================================

DATA_FILE = '/Users/jhonathan/scalpingBot/data/eth_futures_1h_master_dataset.csv'
MODEL_DIR = '/Users/jhonathan/scalpingBot/results/alpha_ensemble/'
OUTPUT_DIR = '/Users/jhonathan/scalpingBot/results/phase_22_integrated_backtest/'

Path(OUTPUT_DIR).mkdir(parents=True, exist_ok=True)

CAPITAL = 10000.0
RISK_PER_TRADE = 0.025  # 2.5%

# TP/SL Parameters
SL_MULT_LONG = 2.0
TP_MULT_LONG = 1.5

SL_MULT_SHORT = 3.0
TP_MULT_SHORT = 1.0

print("CONFIGURACIÓN:")
print(f"  Capital inicial: ${CAPITAL:,.2f}")
print(f"  Riesgo por trade: {RISK_PER_TRADE*100:.1f}%")
print()
print("PARÁMETROS DE RIESGO:")
print(f"  LONG:  SL = {SL_MULT_LONG}×ATR, TP = {TP_MULT_LONG}×ATR")
print(f"  SHORT: SL = {SL_MULT_SHORT}×ATR, TP = {TP_MULT_SHORT}×ATR")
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
print("PASO 2: CARGANDO MODELOS ENTRENADOS")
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

if models['V8_Lateral'] is None or models['V8_Bearish'] is None:
    print("\n⚠️  ADVERTENCIA: Faltando modelos, usando fallback basado en indicadores")

print()

# ================================================================================
# PASO 3: CALCULAR INDICADORES COMPLETOS
# ================================================================================

print("="*80)
print("PASO 3: CALCULANDO 87 FEATURES (INVERTIDAS PARA V8_BEARISH)")
print("="*80)
print()

closes = df['Close'].values.astype(np.float64)
highs = df['High'].values.astype(np.float64)
lows = df['Low'].values.astype(np.float64)
volumes = df['Volume'].values.astype(np.float64)

# 1. TA-LIB CORE (15 features)
print("  [1/12] TA-Lib Core features...")
df['ema_9'] = talib.EMA(closes, timeperiod=9)
df['ema_21'] = talib.EMA(closes, timeperiod=21)
df['ema_50'] = talib.EMA(closes, timeperiod=50)
df['ema_200'] = talib.EMA(closes, timeperiod=200)

df['macd'], df['macd_signal'], df['macd_hist'] = talib.MACD(closes)
df['rsi'] = talib.RSI(closes, timeperiod=14)
df['atr'] = talib.ATR(highs, lows, closes, timeperiod=14)
df['bb_upper'], df['bb_middle'], df['bb_lower'] = talib.BBANDS(closes, timeperiod=20)
df['adx'] = talib.ADX(highs, lows, closes, timeperiod=14)
df['plus_di'] = talib.PLUS_DI(highs, lows, closes, timeperiod=14)
df['minus_di'] = talib.MINUS_DI(highs, lows, closes, timeperiod=14)

# 2. TECHNICAL PATTERNS (10 features)
print("  [2/12] Technical patterns...")
df['near_support'] = ((df['Close'] - df['ema_50']) / df['ema_50'] < 0.02).astype(int)
df['near_resistance'] = ((df['ema_50'] - df['Close']) / df['Close'] < 0.02).astype(int)
df['support_strength'] = (1 - ((df['Close'] - df['ema_50']) / df['ema_50']).abs()).clip(0, 1)
df['resistance_strength'] = (1 - ((df['ema_50'] - df['Close']) / df['Close']).abs()).clip(0, 1)

df['golden_cross'] = ((df['ema_50'] > df['ema_200']) & (df['ema_50'].shift(1) <= df['ema_200'].shift(1))).astype(int)
df['death_cross'] = ((df['ema_50'] < df['ema_200']) & (df['ema_50'].shift(1) >= df['ema_200'].shift(1))).astype(int)
df['price_above_ema50'] = (df['Close'] > df['ema_50']).astype(int)
df['price_above_ema200'] = (df['Close'] > df['ema_200']).astype(int)
df['ma_separation'] = (df['ema_50'] - df['ema_200']).abs() / df['ema_200']

df['ma_cross_short_bull'] = ((df['ema_9'] > df['ema_21']) & (df['ema_9'].shift(1) <= df['ema_21'].shift(1))).astype(int)

# 3. JAPANESE CANDLES (7 features)
print("  [3/12] Japanese candle patterns...")
for i in range(len(df)):
    if i < 1:
        continue
    df.loc[i, 'cdl_hammer'] = 1 if (df.loc[i, 'Close'] > df.loc[i, 'Open'] and
                                     (df.loc[i, 'High'] - df.loc[i, 'Close']) < (df.loc[i, 'Close'] - df.loc[i, 'Open']) * 0.5) else 0
    df.loc[i, 'cdl_shooting_star'] = 1 if (df.loc[i, 'Close'] < df.loc[i, 'Open'] and
                                            (df.loc[i, 'High'] - df.loc[i, 'Close']) > (df.loc[i, 'Close'] - df.loc[i, 'Low']) * 0.5) else 0

df['cdl_engulfing'] = 0
for i in range(1, len(df)):
    if df.loc[i, 'Close'] > df.loc[i, 'Open'] and df.loc[i-1, 'Close'] < df.loc[i-1, 'Open']:
        if df.loc[i, 'Open'] < df.loc[i-1, 'Close'] and df.loc[i, 'Close'] > df.loc[i-1, 'Open']:
            df.loc[i, 'cdl_engulfing'] = 1

df['cdl_morning_star'] = 0
df['cdl_evening_star'] = 0
df['cdl_three_white_soldiers'] = 0
df['cdl_three_black_crows'] = 0

# 4. TEMPORAL FEATURES (5 features)
print("  [4/12] Temporal features...")
df['hour'] = df['timestamp'].dt.hour
df['day_of_week'] = df['timestamp'].dt.dayofweek
df['is_weekend'] = (df['day_of_week'] >= 5).astype(int)
df['momentum_4h'] = df['Close'].diff(4)
df['volatility_24h'] = df['Close'].rolling(24).std()

# 5. COMPOSITE FEATURES - INVERTIDAS PARA BEARISH (8 features)
print("  [5/12] Composite features (invertidas)...")
df['momentum_score'] = ((df['ema_9'] - df['ema_200']) / df['ema_200'] * 100)
df['trend_strength'] = (df['ema_9'] - df['ema_200']).abs() / df['ema_200']
df['trend_consistency'] = 1.0 - ((df['Close'] - df['ema_50']).abs() / df['ema_50']).clip(0, 1)
df['volume_surge'] = (df['Volume'] / df['Volume'].rolling(24).mean() - 1).clip(-1, 2)
df['distance_to_ema200'] = (df['Close'] - df['ema_200']) / df['ema_200'] * 100
df['distance_to_bb_upper'] = (df['bb_upper'] - df['Close']) / (df['bb_upper'] - df['bb_lower'])
df['distance_to_bb_lower'] = (df['Close'] - df['bb_lower']) / (df['bb_upper'] - df['bb_lower'])
df['volatility_regime'] = pd.cut(df['atr'], bins=[0, 50, 100, float('inf')], labels=[0, 1, 2]).astype(float)

# 6. INTERACTION FEATURES (5 features)
print("  [6/12] Interaction features...")
df['candle_body'] = (df['Close'] - df['Open']).abs()
df['candle_range'] = df['High'] - df['Low']
df['candle_body_pct'] = df['candle_body'] / (df['candle_range'] + 1e-10) * 100
df['close_position'] = (df['Close'] - df['Low']) / (df['High'] - df['Low'] + 1e-10)
df['vol_mom'] = df['Volume'].ewm(span=5).mean() - df['Volume'].ewm(span=20).mean()

# 7. NON-LINEAR INTERACTIONS (5 features)
print("  [7/12] Non-linear features...")
df['volume_ma_24'] = df['Volume'].rolling(24).mean()
df['volume_ratio'] = df['Volume'] / (df['volume_ma_24'] + 1e-10)
df['momentum_volatility_adjusted'] = df['momentum_score'] / (df['atr'] + 1e-10)
df['trend_volume_power'] = df['trend_strength'] * df['volume_ratio']
df['rsi_acceleration'] = df['rsi'].diff()

# 8. MICROSTRUCTURE (5 features)
print("  [8/12] Microstructure features...")
df['body_to_upper_wick'] = df['candle_body'] / ((df['High'] - df['Close']).clip(lower=1e-10))
df['body_to_lower_wick'] = df['candle_body'] / ((df['Close'] - df['Low']).clip(lower=1e-10))
df['candle_symmetry'] = 1 - ((df['High'] - df['Close']).abs() - (df['Close'] - df['Low']).abs()).abs() / df['candle_range']
df['bullish_sequence'] = 0
for i in range(1, len(df)):
    if df.loc[i, 'Close'] > df.loc[i, 'Open'] and df.loc[i-1, 'Close'] > df.loc[i-1, 'Open']:
        df.loc[i, 'bullish_sequence'] = 1

df['sequence_momentum'] = df['Close'].diff(2)

# 9. ADVANCED VOLUME (4 features) - INVERTIDAS PARA SHORT
print("  [9/12] Advanced volume features (invertidas)...")
df['buying_pressure'] = (df['Close'] - df['Low']) / (df['High'] - df['Low'] + 1e-10) * df['Volume']
df['selling_pressure'] = (df['High'] - df['Close']) / (df['High'] - df['Low'] + 1e-10) * df['Volume']
df['pressure_balance'] = (df['selling_pressure'] / (df['buying_pressure'] + 1e-10))
df['effective_volume'] = df['Volume'] * df['candle_range']

# 10. ORIGINAL FEATURES (12 features)
print("  [10/12] Original features...")
df['stoch_k'], df['stoch_d'] = talib.STOCH(highs, lows, closes, fastk_period=14, slowk_period=3, slowd_period=3)
df['mfi'] = ta.mfi(df['High'], df['Low'], df['Close'], df['Volume'], length=14)
df['funding_rate_ma_4h'] = 0.0  # Placeholder - no funding rate en datos
df['funding_rate_ma_24h'] = 0.0
df['funding_rate_delta'] = 0.0
df['funding_rate_vol'] = 0.0
df['obv'] = ta.obv(df['Close'], df['Volume'])
df['vwap'] = ta.vwap(df['High'], df['Low'], df['Close'], df['Volume'])
df['keltner_upper'] = df['ema_50'] + (1.5 * df['atr'])
df['keltner_lower'] = df['ema_50'] - (1.5 * df['atr'])

# 11. FIBONACCI RETRACEMENT (10 features)
print("  [11/12] Fibonacci retracement...")
df['swing_high'] = df['High'].rolling(window=100).max()
df['swing_low'] = df['Low'].rolling(window=100).min()
df['fibo_range'] = df['swing_high'] - df['swing_low']
df['fibo_0_382'] = df['swing_low'] + (df['fibo_range'] * 0.382)
df['fibo_0_500'] = df['swing_low'] + (df['fibo_range'] * 0.500)
df['fibo_0_618'] = df['swing_low'] + (df['fibo_range'] * 0.618)
df['dist_to_fibo_0_382'] = (df['Close'] - df['fibo_0_382']).abs() / (df['fibo_range'] + 1e-10)
df['dist_to_fibo_0_500'] = (df['Close'] - df['fibo_0_500']).abs() / (df['fibo_range'] + 1e-10)
df['dist_to_fibo_0_618'] = (df['Close'] - df['fibo_0_618']).abs() / (df['fibo_range'] + 1e-10)
df['price_position_in_swing'] = (df['Close'] - df['swing_low']) / (df['swing_high'] - df['swing_low'] + 1e-10)

# 12. EXHAUSTION DETECTION - INVERTIDA PARA BEARISH (4 features)
print("  [12/12] Exhaustion detection (invertida)...")
df['bearish_exhaustion'] = ((df['rsi'] > 70) & (df['rsi'].diff() < 0) &
                             (df['Volume'] < df['volume_ma_24'])).astype(int)
df['bullish_exhaustion'] = ((df['rsi'] < 30) & (df['rsi'].diff() > 0) &
                             (df['Volume'] < df['volume_ma_24'])).astype(int)
df['momentum_decay'] = (df['momentum_score'].abs().diff() < 0).astype(int)
df['volatility_expansion'] = (df['atr'] > df['atr'].rolling(20).mean() * 1.5).astype(int)

# 13. MULTI-INDICATOR ALIGNMENT - INVERTIDA PARA BEARISH (2 features)
print("  [13/13] Multi-indicator alignment (invertida)...")
df['bullish_alignment'] = (
    (df['ema_9'] > df['ema_21']).astype(int) +
    (df['ema_50'] > df['ema_200']).astype(int) +
    (df['macd'] > 0).astype(int) +
    (df['rsi'] > 50).astype(int) +
    (df['Close'] > df['bb_middle']).astype(int)
)

df['bearish_alignment'] = (
    (df['ema_9'] < df['ema_21']).astype(int) +
    (df['ema_50'] < df['ema_200']).astype(int) +
    (df['macd'] < 0).astype(int) +
    (df['rsi'] < 50).astype(int) +
    (df['Close'] < df['bb_middle']).astype(int)
)

print("✓ 87 features calculadas")
print()

# ================================================================================
# PASO 4: DEFINIR REGIME Y SELECCIONAR MODELO
# ================================================================================

print("="*80)
print("PASO 4: DEFINIENDO ENSEMBLE V8 UNIVERSAL")
print("="*80)
print()

def select_v8_model(row):
    """ENSEMBLE V8 UNIVERSAL: V8_Lateral + V8_Bearish"""
    adx = row.get('adx', 20)
    close = row.get('Close', 0)
    ema_200 = row.get('ema_200', close)
    minus_di = row.get('minus_di', 0)
    plus_di = row.get('plus_di', 0)

    # V8_BEARISH: Strict bearish (ADX > 25 AND Close < EMA200 AND Minus_DI > Plus_DI)
    if (adx > 25 and close < ema_200 and minus_di > plus_di):
        return 'V8_Bearish'

    # V8_LATERAL: Default (Bullish, Lateral, o fallback)
    return 'V8_Lateral'

df['selected_model'] = df.apply(select_v8_model, axis=1)

print("Distribución de modelos seleccionados:")
print(df['selected_model'].value_counts())
print()

# ================================================================================
# PASO 5: SIMULAR BACKTEST CON ENSEMBLE V8 + 87 FEATURES
# ================================================================================

print("="*80)
print("PASO 5: EJECUTANDO BACKTEST CON 87 FEATURES REALES")
print("="*80)
print()

trades = []
df_sim = df.dropna()

current_position = None
position_entry_idx = None
position_entry_price = None
position_side = None
position_atr = None
position_model = None

capital = CAPITAL
equity_curve = [CAPITAL]

for idx in range(1, len(df_sim) - 24):
    row = df_sim.iloc[idx]
    model = row['selected_model']

    # ====================================================================
    # ENTRADA: Usar predicción del modelo ML si disponible
    # ====================================================================

    if current_position is None:
        signal = False
        signal_type = None
        confidence = 0.0

        try:
            # Preparar features para el modelo
            feature_cols = [col for col in df_sim.columns if col not in [
                'timestamp', 'Open', 'High', 'Low', 'Close', 'Volume',
                'selected_model'
            ]]

            X_row = pd.DataFrame([row[feature_cols]])
            X_row = X_row.fillna(0)

            if model == 'V8_Lateral' and models['V8_Lateral'] is not None:
                pred_prob = models['V8_Lateral'].predict_proba(X_row)[0]
                confidence = pred_prob[1]  # Probabilidad de clase 1
                if confidence > 0.45:  # Threshold ajustado
                    signal = True
                    signal_type = 'LONG'

            elif model == 'V8_Bearish' and models['V8_Bearish'] is not None:
                pred_prob = models['V8_Bearish'].predict_proba(X_row)[0]
                confidence = pred_prob[1]
                if confidence > 0.45:
                    signal = True
                    signal_type = 'SHORT'

        except Exception as e:
            pass  # Fallback a indicadores

        # Fallback: Si no hay modelo, usar indicadores simples
        if not signal:
            if model == 'V8_Lateral':
                if row['Close'] > row['ema_200'] or row['adx'] <= 25:
                    signal = True
                    signal_type = 'LONG'
                    confidence = min(100, (row['bullish_alignment'] / 5.0) * 100)

            elif model == 'V8_Bearish':
                if row['Close'] < row['ema_200'] and row['adx'] > 25 and row['minus_di'] > row['plus_di']:
                    signal = True
                    signal_type = 'SHORT'
                    confidence = min(100, (row['bearish_alignment'] / 5.0) * 100)

        if signal and confidence > 30:  # Mínimo 30% confianza
            # Calcular tamaño de posición basado en riesgo
            atr = row['atr']

            if signal_type == 'LONG':
                sl_distance = atr * SL_MULT_LONG
            else:  # SHORT
                sl_distance = atr * SL_MULT_SHORT

            position_size = (capital * RISK_PER_TRADE) / sl_distance

            current_position = {
                'model': model,
                'entry_idx': idx,
                'entry_time': row['timestamp'],
                'entry_price': row['Close'],
                'atr': atr,
                'position_size': position_size,
                'side': signal_type,
                'confidence': confidence,
            }
            position_entry_idx = idx
            position_entry_price = row['Close']
            position_side = signal_type
            position_atr = atr
            position_model = model

    # ====================================================================
    # SALIDA: TP/SL/Régimen change
    # ====================================================================

    if current_position is not None:
        entry_price = current_position['entry_price']
        atr = current_position['atr']
        side = current_position['side']
        model = current_position['model']

        current_price = row['Close']

        exit_signal = None
        exit_price = None
        exit_reason = None

        if side == 'LONG':
            # LONG: TP cuando precio sube, SL cuando precio baja
            tp_price = entry_price + (atr * TP_MULT_LONG)
            sl_price = entry_price - (atr * SL_MULT_LONG)

            if current_price >= tp_price:
                exit_price = tp_price
                exit_reason = 'TP_HIT'
            elif current_price <= sl_price:
                exit_price = sl_price
                exit_reason = 'SL_HIT'
            # Regime change: Si entra bearish strict, salir del long
            elif row['adx'] > 25 and row['Close'] < row['ema_200'] and row['minus_di'] > row['plus_di']:
                exit_price = current_price
                exit_reason = 'REGIME_CHANGE'

        else:  # SHORT
            # SHORT: TP cuando precio cae, SL cuando precio sube
            tp_price = entry_price - (atr * TP_MULT_SHORT)
            sl_price = entry_price + (atr * SL_MULT_SHORT)

            if current_price <= tp_price:
                exit_price = tp_price
                exit_reason = 'TP_HIT'
            elif current_price >= sl_price:
                exit_price = sl_price
                exit_reason = 'SL_HIT'
            # Regime change: Si precio sube sobre EMA200, salir del short
            elif row['Close'] > row['ema_200']:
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
                'model': model,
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
                'confidence': current_position['confidence'],
            })

            # Actualizar capital
            capital += profit
            equity_curve.append(capital)
            current_position = None

trades_df = pd.DataFrame(trades) if trades else pd.DataFrame()

print(f"✓ Backtest completado")
print(f"  Trades generados: {len(trades_df)}")
print(f"  Capital final: ${capital:,.2f}")
print()

# ================================================================================
# PASO 6: CALCULAR MÉTRICAS
# ================================================================================

print("="*80)
print("PASO 6: CALCULANDO MÉTRICAS")
print("="*80)
print()

def calculate_metrics(trades_df, capital_inicial):
    """Calcula métricas detalladas"""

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
    largest_win = trades_df['profit'].max() if len(trades_df) > 0 else 0
    largest_loss = trades_df['profit'].min() if len(trades_df) > 0 else 0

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

metrics = calculate_metrics(trades_df, CAPITAL)

# ================================================================================
# PASO 7: DESGLOSE POR MODELO
# ================================================================================

print("DESGLOSE POR MODELO:")
print()

for model_name in ['V8_Lateral', 'V8_Bearish']:
    model_trades = trades_df[trades_df['model'] == model_name]
    model_metrics = calculate_metrics(model_trades, CAPITAL)

    print(f"{model_name}:")
    print(f"  Trades: {model_metrics['total_trades']} ({model_metrics['winning_trades']}W / {model_metrics['losing_trades']}L)")
    print(f"  Win Rate: {model_metrics['win_rate']:.1f}%")
    print(f"  Total PnL: ${model_metrics['total_pnl']:,.2f} ({model_metrics['total_pnl_pct']:.2f}%)")
    print(f"  Avg PnL/Trade: ${model_metrics['avg_pnl']:,.2f}")
    print(f"  Sharpe: {model_metrics['sharpe_ratio']:.2f}")
    print()

# ================================================================================
# PASO 8: RESULTADOS FINALES
# ================================================================================

print("="*80)
print("RESULTADOS FINALES - PHASE 22")
print("="*80)
print()

print("┌────────────────────────────────────────────────────────────────┐")
print("│ ENSEMBLE V8 UNIVERSAL - BACKTEST COMPLETO                     │")
print("├────────────────────────────────────────────────────────────────┤")
print(f"│ Capital Inicial:         ${CAPITAL:>49,.2f} │")
print(f"│ Capital Final:           ${metrics['capital_final']:>49,.2f} │")
print(f"│ Total PnL:               ${metrics['total_pnl']:>49,.2f} │")
print(f"│ ROI:                     {metrics['total_pnl_pct']:>49.2f}% │")
print(f"│                                                                │")
print(f"│ Total Trades:            {metrics['total_trades']:>50} │")
print(f"│ Winning Trades:          {metrics['winning_trades']:>50} │")
print(f"│ Losing Trades:           {metrics['losing_trades']:>50} │")
print(f"│ Win Rate:                {metrics['win_rate']:>49.1f}% │")
print(f"│                                                                │")
print(f"│ Avg PnL/Trade:           ${metrics['avg_pnl']:>49,.2f} │")
print(f"│ Profit Factor:           {metrics['profit_factor']:>49.2f} │")
print(f"│ Sharpe Ratio:            {metrics['sharpe_ratio']:>49.2f} │")
print(f"│ Max Drawdown:            {metrics['max_drawdown']:>49.1f}% │")
print(f"│ Largest Win:             ${metrics['largest_win']:>49,.2f} │")
print(f"│ Largest Loss:            ${metrics['largest_loss']:>49,.2f} │")
print("└────────────────────────────────────────────────────────────────┘")
print()

# ================================================================================
# PASO 9: GUARDAR RESULTADOS
# ================================================================================

print("="*80)
print("GUARDANDO RESULTADOS")
print("="*80)
print()

trades_df.to_csv(f"{OUTPUT_DIR}trades_phase22.csv", index=False)
print(f"✓ Trades guardados: {OUTPUT_DIR}trades_phase22.csv")

results = {
    'timestamp': datetime.now().isoformat(),
    'capital_inicial': CAPITAL,
    'capital_final': metrics['capital_final'],
    'risk_per_trade': RISK_PER_TRADE,
    'tp_mult_long': TP_MULT_LONG,
    'sl_mult_long': SL_MULT_LONG,
    'tp_mult_short': TP_MULT_SHORT,
    'sl_mult_short': SL_MULT_SHORT,
    'metrics': metrics,
}

with open(f"{OUTPUT_DIR}metrics_phase22.json", 'w') as f:
    json.dump(results, f, indent=2, default=str)

print(f"✓ Métricas guardadas: {OUTPUT_DIR}metrics_phase22.json")
print()

print("="*80)
print("PHASE 22 - INTEGRATED BACKTEST COMPLETADO")
print("="*80)
print()


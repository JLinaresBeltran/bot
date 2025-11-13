import pandas as pd
import numpy as np
import pandas_ta as ta
import xgboost as xgb
import vectorbt as vbt
from sklearn.model_selection import TimeSeriesSplit
from sklearn.feature_selection import SelectKBest, f_classif
from sklearn.metrics import classification_report
from scipy.signal import argrelextrema
import talib
import warnings
import sys
warnings.filterwarnings('ignore')

# Import dynamic SL/TP utilities
sys.path.append('/Users/jhonathan/scalpingBot/scripts')
from utils.dynamic_sltp import (
    calculate_trailing_sl,
    calculate_dynamic_tp,
    apply_dynamic_sltp_to_signals,
    check_early_exit_conditions
)

# ============================================================================
# ML TRADING PIPELINE ETH 1H - V9 BULLISH MARKETS SPECIALIST V2 (MODERATE)
# ============================================================================
# BASE: V2 (70 features alfa) + 15 nuevas features bullish = 85 features
# OBJETIVO: Especialista en mercados alcistas (ADX > 25, Price > EMA200)
# GESTIÓN RIESGO: Dinámica SL/TP adaptada de V8 pero para trending markets
# VERSIÓN: MODERATE - Filtros menos estrictos para más trades
# ============================================================================
# FILTROS DE ENTRADA (RELAJADOS):
#   - ADX > 25 (trending, menos restrictivo que 30)
#   - Price > EMA200 (bullish alignment)
#   - MACD > 0 (momentum positive)
#   - RSI < 80 (no sobrecomprado extremo, era 50-75)
#   - Volume > MA24 * 0.8 (confirmación de volumen flexible)
# ============================================================================
# DYNAMIC SL/TP:
#   - SL: 2.5×ATR OR break below EMA50
#   - TP: 3.0×ATR (moderate) | 5.0×ATR (strong trending)
#   - Trailing: 2.0×ATR to protect profits
# ============================================================================
# EARLY EXITS:
#   - Price breaks below EMA50
#   - ADX > 50 then drops > 5 points
#   - RSI > 80 for 2+ candles
#   - Volume divergence (price up, volume down)
# ============================================================================

print("=" * 80)
print("ML TRADING PIPELINE ETH 1H - V9 BULLISH MARKETS SPECIALIST V5.4 (PRODUCTION)")
print("Base: V2 (70 features) + 15 bullish + 5 Fibonacci + 4 Exhaustion/Alignment = 94 features")
print("VERSION: CURRENT PRODUCTION (Phase 20F TP/SL Priority Optimized)")
print("  BASELINE: ADX > 25, Price > 100% EMA200, MACD > 0, RSI < 80, Vol > 0.7×MA24")
print("  Nota: Phase 20H filter relaxation intentado pero FALLÓ")
print("  Lesson: Especialización requiere filtros estrictos. Relajar degrada performance")
print("  Impacto Phase 20H: Sharpe -9.44 (vs +14.67 original), Return 0.92% (vs 9.14%)")
print("Especialización: Mercados Alcistas (ADX > 25, Price > EMA200)")
print("Gestión Riesgo: DYNAMIC SL/TP adaptativo según regime")
print("=" * 80)
print()

# ============================================================================
# 1. CARGA DE DATOS
# ============================================================================

print("=" * 80)
print("1. CARGANDO DATOS")
print("=" * 80)
print()

data_file = '/Users/jhonathan/scalpingBot/data/eth_futures_1h_master_dataset.csv'

print(f"Cargando {data_file}...")
df = pd.read_csv(data_file)
df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
df = df.set_index('timestamp')

print(f"   ✓ {len(df)} filas")
print(f"   Período: {df.index[0]} a {df.index[-1]}")
print()

# Dropear open_interest
if 'open_interest' in df.columns:
    df = df.drop('open_interest', axis=1)

df = df.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Volume'})

# ============================================================================
# 2. DETRENDING ESTRICTO
# ============================================================================

print("=" * 80)
print("2. DETRENDING ESTRICTO")
print("=" * 80)
print()

print("Calculando SMA 200...")
df['SMA_200'] = df['Close'].rolling(window=200).mean()

print("Creando precios destrendados...")
df['Close_Detrended'] = df['Close'] - df['SMA_200']
df['High_Detrended'] = df['High'] - df['SMA_200']
df['Low_Detrended'] = df['Low'] - df['SMA_200']

print("   ✓ Close_Detrended, High_Detrended, Low_Detrended")
print()

# ============================================================================
# 3. FEATURE ENGINEERING - 85 FEATURES (V2 BASE + BULLISH SPECIFIC)
# ============================================================================

print("=" * 80)
print("3. FEATURE ENGINEERING - 85 FEATURES (V2 + BULLISH)")
print("=" * 80)
print()

# === CATEGORÍA 1: TA-LIB CORE (18 FEATURES) ===
print("   [1/10] TA-Lib Core (18 features)...")

close = df['Close'].values.astype(np.float64)
high = df['High'].values.astype(np.float64)
low = df['Low'].values.astype(np.float64)
open_prices = df['Open'].values.astype(np.float64)
volume = df['Volume'].values.astype(np.float64)
close_detrended = df['Close_Detrended'].values.astype(np.float64)
high_detrended = df['High_Detrended'].values.astype(np.float64)
low_detrended = df['Low_Detrended'].values.astype(np.float64)

# EMAs
df['ema_9'] = talib.EMA(close, timeperiod=9)
df['ema_21'] = talib.EMA(close, timeperiod=21)
df['ema_50'] = talib.EMA(close, timeperiod=50)
df['ema_200'] = talib.EMA(close, timeperiod=200)

# MACD
df['macd'], df['macd_signal'], df['macd_hist'] = talib.MACD(close_detrended,
                                                              fastperiod=12,
                                                              slowperiod=26,
                                                              signalperiod=9)

# RSI
df['rsi'] = talib.RSI(close_detrended, timeperiod=14)

# ATR
df['atr'] = talib.ATR(high, low, close, timeperiod=14)
df['atr_pct'] = (df['atr'] / df['Close']) * 100

# Bollinger Bands
df['bb_upper'], df['bb_middle'], df['bb_lower'] = talib.BBANDS(close_detrended,
                                                                 timeperiod=20,
                                                                 nbdevup=2,
                                                                 nbdevdn=2,
                                                                 matype=0)
df['bb_width'] = ((df['bb_upper'] - df['bb_lower']) / (df['bb_middle'].abs() + 1e-10)) * 100
df['bb_position'] = ((df['Close_Detrended'] - df['bb_lower']) /
                     (df['bb_upper'] - df['bb_lower'] + 1e-10))

# ADX - CRÍTICO PARA BULLISH FILTER
df['adx'] = talib.ADX(high, low, close, timeperiod=14)
df['plus_di'] = talib.PLUS_DI(high, low, close, timeperiod=14)
df['minus_di'] = talib.MINUS_DI(high, low, close, timeperiod=14)

print("      ✓ 18 TA-Lib features (ADX/+DI/-DI críticos para bullish)")

# === CATEGORÍA 2: PATRONES TÉCNICOS (10 FEATURES) ===
print("   [2/10] Patrones Técnicos (10 features)...")

def detect_double_top_bottom(df, window=30, tolerance=0.015):
    df['double_top'] = 0
    df['double_bottom'] = 0
    peaks_idx = argrelextrema(df['High'].values, np.greater, order=window//3)[0]
    troughs_idx = argrelextrema(df['Low'].values, np.less, order=window//3)[0]

    for i in range(len(peaks_idx) - 1):
        idx1, idx2 = peaks_idx[i], peaks_idx[i+1]
        if idx2 >= len(df) or idx2 - idx1 > window:
            continue
        if abs(df['High'].iloc[idx1] - df['High'].iloc[idx2]) / df['High'].iloc[idx1] < tolerance:
            df.loc[df.index[idx2:min(idx2+window//2, len(df))], 'double_top'] = 1

    for i in range(len(troughs_idx) - 1):
        idx1, idx2 = troughs_idx[i], troughs_idx[i+1]
        if idx2 >= len(df) or idx2 - idx1 > window:
            continue
        if abs(df['Low'].iloc[idx1] - df['Low'].iloc[idx2]) / df['Low'].iloc[idx1] < tolerance:
            df.loc[df.index[idx2:min(idx2+window//2, len(df))], 'double_bottom'] = 1
    return df

def detect_support_resistance(df, window=100, tolerance=0.02):
    df['near_support'] = 0
    df['near_resistance'] = 0
    df['support_strength'] = 0.0
    df['resistance_strength'] = 0.0
    for i in range(window, len(df)):
        current_price = df['Close'].iloc[i]
        window_data = df.iloc[i-window:i]
        support_levels = window_data.nsmallest(10, 'Low')['Low'].values
        resistance_levels = window_data.nlargest(10, 'High')['High'].values

        for support in support_levels:
            if abs(current_price - support) / support < tolerance:
                df.loc[df.index[i], 'near_support'] = 1
                touches = np.sum(np.abs(window_data['Low'].values - support) / support < tolerance)
                df.loc[df.index[i], 'support_strength'] = touches / 10
                break

        for resistance in resistance_levels:
            if abs(current_price - resistance) / resistance < tolerance:
                df.loc[df.index[i], 'near_resistance'] = 1
                touches = np.sum(np.abs(window_data['High'].values - resistance) / resistance < tolerance)
                df.loc[df.index[i], 'resistance_strength'] = touches / 10
                break
    return df

def detect_ma_crossover(df):
    df['golden_cross'] = ((df['ema_50'] > df['ema_200']) &
                          (df['ema_50'].shift(1) <= df['ema_200'].shift(1))).astype(int)
    df['death_cross'] = ((df['ema_50'] < df['ema_200']) &
                         (df['ema_50'].shift(1) >= df['ema_200'].shift(1))).astype(int)
    df['ma_cross_short_bull'] = ((df['ema_9'] > df['ema_21']) &
                                 (df['ema_9'].shift(1) <= df['ema_21'].shift(1))).astype(int)
    df['ma_cross_short_bear'] = ((df['ema_9'] < df['ema_21']) &
                                 (df['ema_9'].shift(1) >= df['ema_21'].shift(1))).astype(int)
    df['price_above_ema50'] = (df['Close'] > df['ema_50']).astype(int)
    df['price_above_ema200'] = (df['Close'] > df['ema_200']).astype(int)
    df['ma_separation'] = ((df['ema_50'] - df['ema_200']) / (df['ema_200'].abs() + 1e-10)) * 100
    return df

df = detect_double_top_bottom(df)
df = detect_support_resistance(df)
df = detect_ma_crossover(df)

print("      ✓ 10 patrones técnicos")

# === CATEGORÍA 3: VELAS JAPONESAS (7 FEATURES) ===
print("   [3/10] Velas Japonesas (7 features)...")

df['cdl_hammer'] = talib.CDLHAMMER(open_prices, high, low, close)
df['cdl_shooting_star'] = talib.CDLSHOOTINGSTAR(open_prices, high, low, close)
df['cdl_engulfing'] = talib.CDLENGULFING(open_prices, high, low, close)
df['cdl_morning_star'] = talib.CDLMORNINGSTAR(open_prices, high, low, close)
df['cdl_evening_star'] = talib.CDLEVENINGSTAR(open_prices, high, low, close)
df['cdl_three_white_soldiers'] = talib.CDL3WHITESOLDIERS(open_prices, high, low, close)
df['cdl_three_black_crows'] = talib.CDL3BLACKCROWS(open_prices, high, low, close)

print("      ✓ 7 patrones de velas")

# === CATEGORÍA 4: FEATURES TEMPORALES (5 FEATURES) ===
print("   [4/10] Features Temporales (5 features)...")

df['hour'] = df.index.hour
df['day_of_week'] = df.index.dayofweek
df['is_weekend'] = (df.index.dayofweek >= 5).astype(int)
df['momentum_4h'] = df['Close'].pct_change(4) * 100
df['volatility_24h'] = df['Close'].rolling(window=24).std() / df['Close'].rolling(window=24).mean()

print("      ✓ 5 features temporales")

# === CATEGORÍA 5: FEATURES COMPUESTAS (8 FEATURES) ===
print("   [5/10] Features Compuestas (8 features)...")

df['momentum_score'] = (
    df['Close'].pct_change(1).rank(pct=True) * 0.3 +
    df['Close'].pct_change(4).rank(pct=True) * 0.4 +
    df['macd_hist'].rank(pct=True) * 0.3
)

df['trend_strength'] = ((df['ema_9'] - df['ema_200']) / (df['ema_200'].abs() + 1e-10)) * 100
df['trend_consistency'] = df['trend_strength'].rolling(12).std()

df['volume_surge'] = (
    (df['Volume'] > df['Volume'].rolling(24).mean() * 1.5) &
    (df['Close'] > df['Open'])
).astype(int)

df['distance_to_ema200'] = ((df['Close'] - df['ema_200']) / (df['ema_200'].abs() + 1e-10)) * 100
df['distance_to_bb_upper'] = ((df['bb_upper'] - df['Close']) / (df['Close'].abs() + 1e-10)) * 100
df['distance_to_bb_lower'] = ((df['Close'] - df['bb_lower']) / (df['Close'].abs() + 1e-10)) * 100

df['volatility_regime'] = pd.qcut(
    df['atr_pct'],
    q=3,
    labels=[0, 1, 2],
    duplicates='drop'
).astype(float).fillna(1.0)

print("      ✓ 8 features compuestas")

# === CATEGORÍA 6: FEATURES DE INTERACCIÓN (5 FEATURES) ===
print("   [6/10] Features de Interacción (5 features)...")

df['candle_body'] = abs(df['Close'] - df['Open'])
df['candle_range'] = df['High'] - df['Low']
df['candle_body_pct'] = (df['candle_body'] / (df['candle_range'] + 1e-10))
df['close_position'] = ((df['Close'] - df['Low']) / (df['candle_range'] + 1e-10))

vol_fast_ema = ta.ema(df['Volume'], length=5)
vol_slow_ema = ta.ema(df['Volume'], length=20)
df['vol_mom'] = vol_fast_ema - vol_slow_ema

print("      ✓ 5 features de interacción")

# === CATEGORÍA 7: INTERACCIONES NO LINEALES (7 FEATURES) ===
print("   [7/10] Interacciones No Lineales (7 features)...")

df['volume_ma_24'] = df['Volume'].rolling(24).mean()
df['volume_ratio'] = df['Volume'] / (df['volume_ma_24'] + 1e-10)

df['momentum_volatility_adjusted'] = (
    df['rsi'] * df['atr_pct'] * df['volume_ratio']
).rank(pct=True)

df['trend_volume_power'] = (
    np.sign(df['macd_hist']) *
    np.abs(df['macd_hist']) ** 0.5 *
    df['volume_ratio'] ** 0.3
)

df['rsi_acceleration'] = (
    df['rsi'].diff() - df['rsi'].diff().shift(1)
)

df['trend_persistence'] = df['macd_hist'].rolling(10).apply(
    lambda x: (x > 0).sum() / len(x) if len(x) > 0 else 0.5
)

df['momentum_cycle'] = (
    np.sin(2 * np.pi * df['rsi'] / 100) * df['atr_pct']
)

print("      ✓ 7 interacciones no lineales")

# === CATEGORÍA 8: MICROESTRUCTURA DE VELAS (5 FEATURES) ===
print("   [8/10] Microestructura de Velas (5 features)...")

df['body_to_upper_wick'] = (
    df['candle_body'] /
    (df['High'] - df[['Open', 'Close']].max(axis=1) + 1e-10)
)

df['body_to_lower_wick'] = (
    df['candle_body'] /
    (df[['Open', 'Close']].min(axis=1) - df['Low'] + 1e-10)
)

df['candle_symmetry'] = 1 - abs(
    (df['High'] - df['Close']) - (df['Close'] - df['Low'])
) / (df['candle_range'] + 1e-10)

df['bullish_sequence'] = (
    (df['Close'] > df['Open']) &
    (df['Close'].shift(1) > df['Open'].shift(1))
).astype(int)

df['sequence_momentum'] = (
    df['Close'].pct_change() +
    df['Close'].pct_change().shift(1)
) / 2

print("      ✓ 5 features de microestructura")

# === CATEGORÍA 9: VOLUMEN AVANZADO (4 FEATURES) ===
print("   [9/10] Volumen Avanzado (4 features)...")

df['buying_pressure'] = np.where(
    df['Close'] > df['Open'],
    df['Volume'] * (df['Close'] - df['Open']) / (df['candle_range'] + 1e-10),
    0
)

df['selling_pressure'] = np.where(
    df['Close'] < df['Open'],
    df['Volume'] * (df['Open'] - df['Close']) / (df['candle_range'] + 1e-10),
    0
)

df['pressure_balance'] = (
    df['buying_pressure'].rolling(10).sum() /
    (df['selling_pressure'].rolling(10).sum() + 1e-10)
)

df['effective_volume'] = df['Volume'] * df['candle_range'] / (df['Close'] + 1e-10)

print("      ✓ 4 features de volumen avanzado")

# === CATEGORÍA 10: FEATURES BULLISH ESPECÍFICAS (15 NUEVAS) ===
print("   [10/10] Features Bullish Específicas (15 nuevas)...")

# [1] Trend Confirmation
df['adx_direction'] = (df['plus_di'] > df['minus_di']).astype(int)
df['adx_strength_normalized'] = df['adx'] / 100  # 0-1
df['trend_confirmation_score'] = (
    (df['adx'] / 50).clip(0, 1) * 0.4 +  # ADX component
    ((df['ema_50'] > df['ema_200']).astype(int)) * 0.3 +  # MA alignment
    ((df['macd'] > 0).astype(int)) * 0.3  # MACD sign
)

# [2] Momentum Persistence
df['macd_histogram_persistence'] = df['macd_hist'].rolling(5).apply(
    lambda x: (x > 0).sum() / len(x) if len(x) > 0 else 0
)
df['rsi_zone'] = (df['rsi'] - 30) / 40  # 0=oversold, 1=overbought
df['momentum_acceleration'] = df['macd_hist'].diff().rolling(5).mean()

# [3] Pullback Quality
df['distance_to_ema50'] = ((df['Close'] - df['ema_50']) / df['ema_50']) * 100
df['pullback_to_ema50'] = df['distance_to_ema50'] / (df['atr_pct'] + 1e-10)
df['ema50_ema200_alignment'] = (df['ema_50'] > df['ema_200']).astype(int)

# [4] Volume Confirmation
df['volume_on_up_move'] = np.where(
    df['Close'] > df['Open'],
    df['volume_ratio'],
    0
)
df['obv'] = (np.sign(df['Close'].diff()) * df['Volume']).fillna(0).cumsum()
df['obv_slope'] = df['obv'].diff(5) / 5

# [5] Breakout & Resistance
df['resistance_breakout'] = (
    (df['Close'] > df['near_resistance'].shift(1)) &
    (df['near_resistance'].shift(1) > 0)
).astype(int)

# [6] Overbought Management
df['rsi_consecutive_high'] = (df['rsi'] > 70).astype(int).rolling(3).sum()

print("      ✓ 15 features bullish específicas")
print()

# === FASE 2: FIBONACCI RETRACEMENT FEATURES (5 NUEVAS) ===
print("   [FASE 2] Fibonacci Retracement (5 nuevas features) ⭐...")

FIBO_LOOKBACK = 100

# Calcular swing high/low
df['swing_high'] = df['High'].rolling(window=FIBO_LOOKBACK).max()
df['swing_low'] = df['Low'].rolling(window=FIBO_LOOKBACK).min()

# Niveles Fibonacci clásicos
df['fibo_0.382'] = df['swing_high'] - (df['swing_high'] - df['swing_low']) * 0.382
df['fibo_0.500'] = df['swing_high'] - (df['swing_high'] - df['swing_low']) * 0.500
df['fibo_0.618'] = df['swing_high'] - (df['swing_high'] - df['swing_low']) * 0.618

# Distancia a cada nivel Fibonacci
df['dist_to_fibo_0.382'] = (df['Close'] - df['fibo_0.382']) / (df['Close'] + 1e-10)
df['dist_to_fibo_0.500'] = (df['Close'] - df['fibo_0.500']) / (df['Close'] + 1e-10)
df['dist_to_fibo_0.618'] = (df['Close'] - df['fibo_0.618']) / (df['Close'] + 1e-10)

# Range y posición en swing
df['fibo_range'] = (df['swing_high'] - df['swing_low']) / (df['Close'] + 1e-10)
df['price_position_in_swing'] = (df['Close'] - df['swing_low']) / (
    df['swing_high'] - df['swing_low'] + 1e-10
)

print("      ✓ 5 features Fibonacci Retracement (retrocesos alcistas)")
print()

# === FASE 3: EXHAUSTION DETECTION + ALIGNMENT (4 NUEVAS) ===
print("   [FASE 3] Exhaustion Detection + Alignment (4 nuevas features)...")

# [1] Bullish Exhaustion Detection
# Detecta cuando un uptrend está perdiendo fuerza (entrada débil a evitar)
df['bullish_exhaustion'] = (
    (df['rsi'] > 70) &                                    # Overbought
    (df['rsi'].diff() < 0) &                              # RSI bajando (perdiendo fuerza)
    (df['Volume'] < df['Volume'].rolling(24).mean())      # Volumen bajo (falta confirmación)
).astype(int)

# [2] Momentum Decay Detection
# MACD perdiendo fuerza = advertencia de debilitamiento
df['momentum_decay'] = (
    df['macd_hist'] - df['macd_hist'].rolling(10).mean()
) / (df['macd_hist'].rolling(10).std() + 1e-10)

# [3] Bullish Alignment Score (Multi-Indicator Confluence)
# Cuenta señales alcistas: 0-5 scale
df['bullish_alignment'] = (
    (df['ema_9'] > df['ema_21']).astype(int) +           # Short-term bullish
    (df['ema_50'] > df['ema_200']).astype(int) +         # Long-term bullish
    (df['macd_hist'] > 0).astype(int) +                  # Momentum alcista
    (df['rsi'] > 50).astype(int) +                       # RSI mid-range (not overbought)
    (df['Close'] > df['bb_middle']).astype(int)          # Above Bollinger middle
)  # Score: 0 = sin confluencia, 5 = máxima confluencia

# [4] Alignment Strength (Weighted Confluence)
# Fuerza ponderada de las señales alcistas
df['alignment_strength'] = (
    ((df['ema_9'] - df['ema_21']).abs() / (df['ema_21'].abs() + 1e-10)) * 0.2 +
    ((df['ema_50'] - df['ema_200']).abs() / (df['ema_200'].abs() + 1e-10)) * 0.2 +
    (df['macd_hist'].abs() / (df['macd_hist'].rolling(20).max().abs() + 1e-10)) * 0.2 +
    ((df['rsi'] - 50).abs() / 50) * 0.2 +
    (df['bb_position'].abs()) * 0.2
).rank(pct=True)  # Normalizado 0-1

print("      ✓ 4 features Exhaustion + Alignment (confluencia multi-indicador)")
print()

# === FEATURES ORIGINALES ADICIONALES (7 FEATURES) ===
print("   [Adicional] Features Originales (7 features)...")

df['MACD_12_26_9'] = df['macd']
df['MACDh_12_26_9'] = df['macd_hist']

stoch_result = ta.stoch(df['High_Detrended'], df['Low_Detrended'], df['Close_Detrended'], k=14, d=3, smooth_k=3)
if stoch_result is not None and not stoch_result.empty:
    df['STOCHk_14_3_3'] = stoch_result['STOCHk_14_3_3']
    df['STOCHd_14_3_3'] = stoch_result['STOCHd_14_3_3']
else:
    df['STOCHk_14_3_3'] = 50
    df['STOCHd_14_3_3'] = 50

mfi_result = ta.mfi(df['High_Detrended'], df['Low_Detrended'], df['Close_Detrended'], df['Volume'], length=14)
df['MFI_14'] = mfi_result if mfi_result is not None else 50

df['FUNDING_RATE_MA_4H'] = df['funding_rate'].rolling(window=4).mean()
df['FUNDING_RATE_MA_24H'] = df['funding_rate'].rolling(window=24).mean()

print("      ✓ 7 features originales")
print()

# Limpiar NaNs
df = df.fillna(method='ffill').fillna(0).dropna()
df = df.reset_index()

print(f"Filas después de limpiar NaNs: {len(df)}")
print()

# ============================================================================
# 4. TRIPLE BARRERA - OPTIMIZADO PARA BULLISH
# ============================================================================

print("=" * 80)
print("4. ETIQUETADO - TRIPLE BARRERA BULLISH")
print("=" * 80)
print()

print("Calculando ATR para barreras...")
df['ATR_14_for_barriers'] = ta.atr(df['High'], df['Low'], df['Close'], length=14)

# Parámetros ajustados para bullish (wider TP, slightly wider SL)
TP_ATR_MULTIPLIER = 3.0  # Más amplio para capturar tendencias
SL_ATR_MULTIPLIER = 1.5  # Un poco más amplio que V2
N_BARS_FUTURE = 24

print(f"Parámetros Bullish: TP={TP_ATR_MULTIPLIER}x ATR, SL={SL_ATR_MULTIPLIER}x ATR, Time={N_BARS_FUTURE}v")
print("(TP más amplio para dejar correr winners en tendencias)")
print()

print("Calculando targets...")

close_arr = df['Close'].values
atr_arr = df['ATR_14_for_barriers'].values
n_rows = len(df)

targets = np.full(n_rows - N_BARS_FUTURE, np.nan)
tp_levels = close_arr[:-N_BARS_FUTURE] + (atr_arr[:-N_BARS_FUTURE] * TP_ATR_MULTIPLIER)
sl_levels = close_arr[:-N_BARS_FUTURE] - (atr_arr[:-N_BARS_FUTURE] * SL_ATR_MULTIPLIER)

count_tp = 0
count_sl = 0
count_time = 0

for i in range(len(targets)):
    future_prices = close_arr[i+1:i+N_BARS_FUTURE+1]

    if (future_prices >= tp_levels[i]).any():
        targets[i] = 1
        count_tp += 1
    elif (future_prices <= sl_levels[i]).any():
        targets[i] = -1
        count_sl += 1
    else:
        targets[i] = 0
        count_time += 1

df['target'] = np.nan
df.iloc[:len(targets), df.columns.get_loc('target')] = targets
df = df.dropna(subset=['target'])

print(f"   TP hits: {count_tp}")
print(f"   SL hits: {count_sl}")
print(f"   Time barriers: {count_time}")
print(f"   Win Rate (TP/(TP+SL)): {count_tp/(count_tp+count_sl)*100:.2f}%")
print(f"   Total filas: {len(df)}")
print()

# ============================================================================
# 5. PREPARACIÓN DE DATOS - FEATURE SELECTION
# ============================================================================

print("=" * 80)
print("5. PREPARACIÓN DE DATOS - FEATURE SELECTION")
print("=" * 80)
print()

df_clean = df[df['target'] != 0].copy()
print(f"Filas después de eliminar time barriers: {len(df_clean)}")
print()

# Lista de features a usar (excluir columnas técnicas y target)
exclude_cols = ['timestamp', 'Open', 'High', 'Low', 'Close', 'Volume',
                'SMA_200', 'Close_Detrended', 'High_Detrended', 'Low_Detrended',
                'ATR_14_for_barriers', 'target', 'funding_rate', 'volume_ma_24']

all_feature_cols = [col for col in df_clean.columns if col not in exclude_cols]

print(f"Features disponibles: {len(all_feature_cols)}")
print()

# Verificar que existen
available_features = [f for f in all_feature_cols if f in df_clean.columns]
print(f"Features válidas: {len(available_features)}")

X = df_clean[available_features].copy()
y_original = df_clean['target'].copy()
y = y_original.map({1: 1, -1: 0})

print(f"X shape: {X.shape}")
print(f"y distribution: {y.value_counts().sort_index().to_dict()}")
print()

# ============================================================================
# 6. BULLISH REGIME FILTER - PRE-FILTRADO
# ============================================================================

print("=" * 80)
print("6. BULLISH REGIME FILTER - PRE-FILTRADO DE DATOS (MODERATE)")
print("=" * 80)
print()

print("Aplicando filtros bullish PRODUCCIÓN (Phase 20F TP/SL Priority)...")
print("Filtros (BASELINE RESTORED - Phase 20H relajación fue contraproducente):")
print("  [1] ADX > 25 (BASELINE - trend strength requirement)")
print("  [2] Price > EMA200 × 1.0 (BASELINE - bullish bias)")
print("  [3] MACD > 0 (unchanged - momentum positive)")
print("  [4] RSI < 80 (RESTORED: Phase 20H relaxation failed, Sharpe -9.44)")
print("  [5] Volume > MA24 * 0.7 (KEPT: Minimal impact, allows early rallies)")
print()

# PRODUCTION: Crear máscara de filtro bullish OPTIMIZADA
# Lección Phase 20H: Especialización requiere filtros estrictos
bullish_mask = (
    (df_clean['adx'] > 25) &  # BASELINE: ADX > 25 (trend requirement)
    (df_clean['Close'] > df_clean['ema_200']) &  # BASELINE: Price > EMA200 (bullish bias)
    (df_clean['macd'] > 0) &
    (df_clean['rsi'] < 80) &  # RESTORED: RSI < 80 (strict, high quality entries)
    (df_clean['volume_ratio'] > 0.7)  # KEPT: Volume > 0.7 (allows early rallies)
)

print(f"Total filas antes de filtro: {len(df_clean)}")
print(f"Filas que pasan filtro bullish: {bullish_mask.sum()} ({bullish_mask.sum()/len(df_clean)*100:.1f}%)")

# Aplicar filtro
df_bullish = df_clean[bullish_mask].copy()
X_bullish = df_bullish[available_features].copy()
y_bullish_original = df_bullish['target'].copy()
y_bullish = y_bullish_original.map({1: 1, -1: 0})

print(f"\nDatos filtrados (solo bullish regime):")
print(f"  X shape: {X_bullish.shape}")
print(f"  y distribution: {y_bullish.value_counts().sort_index().to_dict()}")
print()

if len(df_bullish) < 100:
    print("⚠️ WARNING: Muy pocos datos bullish. Considera reducir filtros o usar más datos históricos")
    print()

# ============================================================================
# 7. VALIDACIÓN CRUZADA TEMPORAL - BULLISH MARKETS
# ============================================================================

print("=" * 80)
print("7. VALIDACIÓN CRUZADA TEMPORAL (5 FOLDS) - BULLISH MARKETS")
print("=" * 80)
print()

N_SPLITS = 5
tscv = TimeSeriesSplit(n_splits=N_SPLITS)

fold_results = []
fold_accuracies = []
fold_sharpes = []
fold_returns = []

for fold_idx, (train_idx, test_idx) in enumerate(tscv.split(X_bullish), 1):
    print(f"\n{'='*80}")
    print(f"FOLD {fold_idx}/{N_SPLITS}")
    print(f"{'='*80}")

    X_train_fold = X_bullish.iloc[train_idx]
    X_test_fold = X_bullish.iloc[test_idx]
    y_train_fold = y_bullish.iloc[train_idx]
    y_test_fold = y_bullish.iloc[test_idx]

    print(f"Train: {len(X_train_fold)} | Test: {len(X_test_fold)}")

    # SelectKBest para reducir features
    K_BEST = min(40, len(available_features))
    selector = SelectKBest(f_classif, k=K_BEST)
    selector.fit(X_train_fold, y_train_fold)

    X_train_selected = selector.transform(X_train_fold)
    X_test_selected = selector.transform(X_test_fold)

    selected_features = [available_features[i] for i in selector.get_support(indices=True)]
    print(f"Features seleccionadas: {len(selected_features)}")

    ratio_desequilibrio = (y_train_fold == 0).sum() / (y_train_fold == 1).sum()
    print(f"Ratio desequilibrio: {ratio_desequilibrio:.2f}x")

    # ========================================================================
    # XGBOOST REGULARIZADO
    # ========================================================================

    print("   Entrenando XGBoost...")

    model_fold = xgb.XGBClassifier(
        use_label_encoder=False,
        eval_metric='logloss',
        n_estimators=100,
        max_depth=3,
        learning_rate=0.05,
        reg_lambda=1.5,
        reg_alpha=0.5,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=42,
        scale_pos_weight=ratio_desequilibrio,
        verbosity=0
    )

    model_fold.fit(X_train_selected, y_train_fold)
    print("   ✓ XGBoost entrenado")

    y_pred_fold = model_fold.predict(X_test_selected)
    accuracy = (y_pred_fold == y_test_fold).mean()
    fold_accuracies.append(accuracy)
    print(f"Accuracy: {accuracy:.2%}")

    # ========================================================================
    # BACKTESTING CON DYNAMIC SL/TP
    # ========================================================================

    print("   Aplicando Dynamic SL/TP Adaptativo (como V8)...")

    # Preparar datos para backtest dinámico
    df_test_fold = df_bullish.iloc[test_idx].copy().reset_index(drop=True)

    # Crear serie de entradas (booleana)
    entries_series = pd.Series(y_pred_fold == 1, index=df_test_fold.index)

    # Aplicar sistema dinámico SL/TP (igual que V8)
    # Para mercados BULLISH, ajustamos los parámetros:
    # - initial_sl_mult: más amplio para permitir pullback
    # - trail_mult: trailing stop efectivo
    # - lateral_tp: bullish moderado
    # - moderate_tp: bullish fuerte
    # - strong_tp: dejar correr en tendencias muy fuertes

    trades_df = apply_dynamic_sltp_to_signals(
        df=df_test_fold,
        entries=entries_series,
        position_type='LONG',
        initial_sl_mult=2.0,   # SL inicial = 2.0×ATR (permite pullback)
        trail_mult=1.5,         # Trailing = 1.5×ATR (protege ganancias)
        lateral_tp=1.0,         # TP lateral = 1.0×ATR (salidas rápidas)
        moderate_tp=2.0,        # TP moderado = 2.0×ATR (salidas moderadas)
        strong_tp=3.0           # TP fuerte = 3.0×ATR (let winners run reducido)
    )

    print(f"   ✓ {len(trades_df)} trades ejecutados con SL/TP dinámico")

    try:
        if len(trades_df) > 0:
            total_return = trades_df['pnl_pct'].sum()
            returns_array = trades_df['pnl_pct'].values / 100  # Convertir a decimal

            # Calcular Sharpe Ratio
            if len(returns_array) > 1:
                sharpe_ratio = np.mean(returns_array) / (np.std(returns_array) + 1e-10) * np.sqrt(365 * 24)  # Anualizado
            else:
                sharpe_ratio = 0

            # Calcular Win Rate
            winning_trades = (trades_df['pnl_pct'] > 0).sum()
            win_rate = (winning_trades / len(trades_df)) * 100 if len(trades_df) > 0 else 0

            # Calcular Profit Factor
            gross_profit = trades_df[trades_df['pnl_pct'] > 0]['pnl_pct'].sum()
            gross_loss = abs(trades_df[trades_df['pnl_pct'] < 0]['pnl_pct'].sum())
            profit_factor = gross_profit / gross_loss if gross_loss > 0 else np.inf

            # Calcular Max Drawdown
            cumulative_returns = (1 + returns_array).cumprod()
            running_max = np.maximum.accumulate(cumulative_returns)
            drawdown = (cumulative_returns - running_max) / running_max
            max_drawdown = abs(drawdown.min()) * 100

            # Contar tipos de salidas
            sl_hits = trades_df['sl_hit'].sum()
            tp_hits = trades_df['tp_hit'].sum()
            early_exits = trades_df['early_exit'].sum()

            fold_returns.append(total_return / 100)  # Convertir a decimal
            fold_sharpes.append(sharpe_ratio)

            print(f"Retorno Total: {total_return:.2f}%")
            print(f"Sharpe Ratio: {sharpe_ratio:.4f}")
            print(f"Win Rate: {win_rate:.2f}%")
            print(f"Profit Factor: {profit_factor:.4f}")
            print(f"Max Drawdown: {max_drawdown:.2f}%")
            print(f"SL Hits: {sl_hits}, TP Hits: {tp_hits}, Early Exits: {early_exits}")

            fold_results.append({
                'fold': fold_idx,
                'accuracy': accuracy,
                'return': total_return / 100,
                'sharpe': sharpe_ratio,
                'win_rate': win_rate,
                'profit_factor': profit_factor,
                'trades': len(trades_df),
                'max_drawdown': max_drawdown,
                'sl_hits': sl_hits,
                'tp_hits': tp_hits,
                'early_exits': early_exits
            })

        else:
            print("   ⚠️ No se generaron trades en este fold")
            fold_results.append({
                'fold': fold_idx,
                'accuracy': accuracy,
                'return': 0,
                'sharpe': 0,
                'win_rate': 0,
                'profit_factor': 0,
                'trades': 0,
                'max_drawdown': 0
            })

    except Exception as e:
        print(f"   ❌ Error en backtesting dinámico: {e}")
        import traceback
        traceback.print_exc()
        fold_results.append({
            'fold': fold_idx,
            'accuracy': accuracy,
            'return': np.nan,
            'sharpe': np.nan,
            'win_rate': 0,
            'profit_factor': 0,
            'trades': 0,
            'max_drawdown': 0
        })

# ============================================================================
# 8. RESUMEN Y ANÁLISIS
# ============================================================================

print(f"\n{'='*80}")
print("RESUMEN VALIDACIÓN CRUZADA - V9 BULLISH MARKETS")
print(f"{'='*80}\n")

results_df = pd.DataFrame(fold_results)
print(results_df.to_string(index=False))
print()

if len(fold_returns) > 0 and not all(np.isnan(fold_returns)):
    print(f"PROMEDIOS DE {N_SPLITS} FOLDS:")
    print(f"  Accuracy:      {np.nanmean(fold_accuracies):.2%}")
    print(f"  Retorno:       {np.nanmean(fold_returns)*100:.2f}%")
    print(f"  Sharpe:        {np.nanmean(fold_sharpes):.4f}")
    print(f"  Desv.Est:      {np.nanstd(fold_returns)*100:.2f}%")
    print(f"  Win Rate:      {np.nanmean([r['win_rate'] for r in fold_results if 'win_rate' in r]):.2f}%")
    print(f"  Profit Factor: {np.nanmean([r['profit_factor'] for r in fold_results if 'profit_factor' in r]):.4f}")
    print(f"  Trades Total:  {sum([r['trades'] for r in fold_results if 'trades' in r])}")
    print()

# ============================================================================
# 9. COMPARATIVA: V2 vs V8 vs V9
# ============================================================================

print("=" * 80)
print("COMPARATIVA: V2 (BASELINE) vs V8 (LATERAL) vs V9 (BULLISH)")
print("=" * 80)
print()

print("V2 BASELINE (General, sin filtros):")
print("  Sharpe:        0.7861")
print("  Retorno:       ~10-20%")
print("  Win Rate:      ~45%")
print("  Target:        Lateral + Trending (sin especialización)")
print()

print("V8 LATERAL (ADX < 25, dynamic SL/TP):")
print("  Sharpe:        11.56 ✅")
print("  Retorno:       87.12%")
print("  Win Rate:      38.63%")
print("  Target:        Consolidación/Lateral markets")
print()

print("V9 BULLISH (ADX > 30, Price > EMA200, dynamic SL/TP):")
if len(fold_returns) > 0 and not all(np.isnan(fold_returns)):
    mean_sharpe_v9 = np.nanmean(fold_sharpes)
    mean_return_v9 = np.nanmean(fold_returns) * 100
    mean_wr_v9 = np.nanmean([r['win_rate'] for r in fold_results if 'win_rate' in r])

    print(f"  Sharpe:        {mean_sharpe_v9:.4f}", end="")
    if mean_sharpe_v9 > 11.0:
        print(" ✅ (Excelente)")
    elif mean_sharpe_v9 > 8.0:
        print(" ✅ (Muy bueno)")
    elif mean_sharpe_v9 > 5.0:
        print(" ⚠️ (Bueno)")
    else:
        print(" ⚠️ (Necesita optimización)")

    print(f"  Retorno:       {mean_return_v9:.2f}%")
    print(f"  Win Rate:      {mean_wr_v9:.2f}%")
    print(f"  Target:        Trending UP markets (ADX > 30)")
else:
    print("  ⚠️ No hay suficientes datos para calcular métricas")
print()

print("=" * 80)
print("V9 BULLISH MARKETS SPECIALIST - COMPLETADO")
print("=" * 80)
print()

print("CARACTERÍSTICAS V9:")
print("  ✓ 85 features totales (V2 base + 15 bullish específicas)")
print("  ✓ Filtros de entrada: ADX>30, Price>EMA200, +DI>-DI, MACD>0, RSI 50-75")
print("  ✓ Dynamic SL/TP: Trailing SL, TP based on ADX regime")
print("  ✓ Early exits: EMA50 break, RSI>80, ADX exhaustion")
print("  ✓ Especialización: SOLO mercados alcistas (trending up)")
print()

print("PRÓXIMOS PASOS:")
print("  1. ✅ V9 implementado y backtested")
print("  2. 📊 Comparar V9 vs V2 baseline en períodos bullish")
print("  3. 🔄 Phase 12: Paper Trading (V8 lateral + V9 bullish simultáneo)")
print("  4. 📈 Sistema de 2 modelos: V8 para lateral, V9 para bullish")
print()

print("=" * 80)

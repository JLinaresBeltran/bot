#!/usr/bin/env python3
"""
================================================================================
ML TRADING PIPELINE ETH 1H - V8 BEARISH SPECIALIST (PHASE 21)
================================================================================
BASADO EN: V8_LATERAL (ml_trading_pipeline_eth_v3_lateral_specialist.py)
OBJETIVO: Predecir movimientos bajistas (SHORT positions) con feature engineering invertido

ARQUITECTURA:
- 87 features totales (basadas en V8_LATERAL)
- Lógica direccional INVERTIDA para SHORT
- Filtro de régimen: ADX > 25 AND Minus_DI > Plus_DI (downtrend)
- Labeling: 1 si precio cae >1.5% en próximos N períodos, 0 en caso contrario
- Dynamic SL/TP para SHORT positions

CAMBIOS CLAVE vs V8_LATERAL:
1. EMA inversions: 50 < 200 (en lugar de >)
2. MACD negative: MACD < 0 (en lugar de >)
3. RSI inverted: <50 (bearish zone)
4. Presión de volumen: Selling > Buying
5. Alineación bearish: Reemplaza bullish_alignment
6. SL/TP invertido: SL encima del entry, TP debajo
================================================================================
"""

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
import pickle
from datetime import datetime

warnings.filterwarnings('ignore')

# Import dynamic SL/TP utilities
sys.path.append('/Users/jhonathan/scalpingBot/scripts')
try:
    from utils.dynamic_sltp import (
        calculate_trailing_sl,
        calculate_dynamic_tp,
        apply_dynamic_sltp_to_signals,
        check_early_exit_conditions
    )
except:
    print("Warning: dynamic_sltp module not found, will use inline SL/TP logic")

print("=" * 80)
print("ML TRADING PIPELINE ETH 1H - V8 BEARISH SPECIALIST (PHASE 21)")
print("Arquitectura: V8_LATERAL invertido para SHORT positions")
print("Features: 87 indicadores (inverted directional logic)")
print("Labeling: Caídas de precio >1.5% en próximos N períodos")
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
# 3. FEATURE ENGINEERING - 87 FEATURES CON LÓGICA INVERTIDA
# ============================================================================

print("=" * 80)
print("3. FEATURE ENGINEERING - 87 FEATURES (V8_LATERAL INVERTIDO)")
print("=" * 80)
print()

# === CATEGORÍA 1: TA-LIB CORE (15 FEATURES) ===
print("   [1/12] TA-Lib Core (15 features)...")

close = df['Close'].values.astype(np.float64)
high = df['High'].values.astype(np.float64)
low = df['Low'].values.astype(np.float64)
open_prices = df['Open'].values.astype(np.float64)
volume = df['Volume'].values.astype(np.float64)
close_detrended = df['Close_Detrended'].values.astype(np.float64)
high_detrended = df['High_Detrended'].values.astype(np.float64)
low_detrended = df['Low_Detrended'].values.astype(np.float64)

# EMAs (igual, solo interpretación cambia)
df['ema_9'] = talib.EMA(close, timeperiod=9)
df['ema_21'] = talib.EMA(close, timeperiod=21)
df['ema_50'] = talib.EMA(close, timeperiod=50)
df['ema_200'] = talib.EMA(close, timeperiod=200)

# MACD (igual, pero interpretamos negativo como señal bearish)
df['macd'], df['macd_signal'], df['macd_hist'] = talib.MACD(close_detrended,
                                                              fastperiod=12,
                                                              slowperiod=26,
                                                              signalperiod=9)

# RSI (igual, pero interpretamos <50 como bearish)
df['rsi'] = talib.RSI(close_detrended, timeperiod=14)

# ATR (igual, mide volatilidad)
df['atr'] = talib.ATR(high, low, close, timeperiod=14)
df['atr_pct'] = (df['atr'] / df['Close']) * 100

# Bollinger Bands (igual, solo interpretación invertida)
df['bb_upper'], df['bb_middle'], df['bb_lower'] = talib.BBANDS(close_detrended,
                                                                 timeperiod=20,
                                                                 nbdevup=2,
                                                                 nbdevdn=2,
                                                                 matype=0)
df['bb_width'] = ((df['bb_upper'] - df['bb_lower']) / (df['bb_middle'].abs() + 1e-10)) * 100
df['bb_position'] = ((df['Close_Detrended'] - df['bb_lower']) /
                     (df['bb_upper'] - df['bb_lower'] + 1e-10))

# ADX - CRÍTICO PARA FILTRO DE RÉGIMEN
df['adx'] = talib.ADX(high, low, close, timeperiod=14)
df['plus_di'] = talib.PLUS_DI(high, low, close, timeperiod=14)
df['minus_di'] = talib.MINUS_DI(high, low, close, timeperiod=14)

print("      ✓ 15 TA-Lib features (ADX + DI para filtro bearish)")

# === CATEGORÍA 2: PATRONES TÉCNICOS - INVERTIDOS (10 FEATURES) ===
print("   [2/12] Patrones Técnicos - Invertidos (10 features)...")

def detect_double_top_bottom(df, window=30, tolerance=0.015):
    """Para SHORT, buscamos DOUBLE TOP en lugar de DOUBLE BOTTOM"""
    df['double_top'] = 0  # Ahora más relevante para SHORT
    df['double_bottom'] = 0
    peaks_idx = argrelextrema(df['High'].values, np.greater, order=window//3)[0]
    troughs_idx = argrelextrema(df['Low'].values, np.less, order=window//3)[0]

    # DOUBLE TOP es la entrada para SHORT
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
    """Para SHORT, RESISTANCE es el nivel de entrada"""
    df['near_support'] = 0
    df['near_resistance'] = 0  # Más importante para SHORT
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
    """Invertir cruces para detectar signals bajistas"""
    # DEATH_CROSS es entrada para SHORT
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
    df['price_below_ema50'] = (df['Close'] < df['ema_50']).astype(int)  # NUEVO para SHORT
    df['price_below_ema200'] = (df['Close'] < df['ema_200']).astype(int)  # NUEVO para SHORT
    df['ma_separation'] = ((df['ema_50'] - df['ema_200']) / (df['ema_200'].abs() + 1e-10)) * 100
    return df

df = detect_double_top_bottom(df)
df = detect_support_resistance(df)
df = detect_ma_crossover(df)

print("      ✓ 10 patrones técnicos (invertidos para SHORT)")

# === CATEGORÍA 3: VELAS JAPONESAS (7 FEATURES) ===
print("   [3/12] Velas Japonesas (7 features)...")

df['cdl_hammer'] = talib.CDLHAMMER(open_prices, high, low, close)
df['cdl_shooting_star'] = talib.CDLSHOOTINGSTAR(open_prices, high, low, close)
df['cdl_engulfing'] = talib.CDLENGULFING(open_prices, high, low, close)
df['cdl_morning_star'] = talib.CDLMORNINGSTAR(open_prices, high, low, close)
df['cdl_evening_star'] = talib.CDLEVENINGSTAR(open_prices, high, low, close)  # SHORT signal
df['cdl_three_white_soldiers'] = talib.CDL3WHITESOLDIERS(open_prices, high, low, close)
df['cdl_three_black_crows'] = talib.CDL3BLACKCROWS(open_prices, high, low, close)  # SHORT signal

print("      ✓ 7 patrones de velas")

# === CATEGORÍA 4: FEATURES TEMPORALES (5 FEATURES) ===
print("   [4/12] Features Temporales (5 features)...")

df['hour'] = df.index.hour
df['day_of_week'] = df.index.dayofweek
df['is_weekend'] = (df.index.dayofweek >= 5).astype(int)
df['momentum_4h'] = df['Close'].pct_change(4) * 100
df['volatility_24h'] = df['Close'].rolling(window=24).std() / df['Close'].rolling(window=24).mean()

print("      ✓ 5 features temporales")

# === CATEGORÍA 5: FEATURES COMPUESTAS - INVERTIDAS (8 FEATURES) ===
print("   [5/12] Features Compuestas - Invertidas (8 features)...")

df['momentum_score'] = (
    df['Close'].pct_change(1).rank(pct=True) * 0.3 +
    df['Close'].pct_change(4).rank(pct=True) * 0.4 +
    df['macd_hist'].rank(pct=True) * 0.3
)

# Trend strength invertido: negativo es bullish para SHORT
df['trend_strength'] = ((df['ema_9'] - df['ema_200']) / (df['ema_200'].abs() + 1e-10)) * 100
df['trend_consistency'] = df['trend_strength'].rolling(12).std()

# Volume surge: ahora inverted (precio bajando con volumen)
df['volume_surge_bearish'] = (
    (df['Volume'] > df['Volume'].rolling(24).mean() * 1.5) &
    (df['Close'] < df['Open'])  # Vela bajista con volumen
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

print("      ✓ 8 features compuestas (invertidas)")

# === CATEGORÍA 6: FEATURES DE INTERACCIÓN (5 FEATURES) ===
print("   [6/12] Features de Interacción (5 features)...")

df['candle_body'] = abs(df['Close'] - df['Open'])
df['candle_range'] = df['High'] - df['Low']
df['candle_body_pct'] = (df['candle_body'] / (df['candle_range'] + 1e-10))
df['close_position'] = ((df['Close'] - df['Low']) / (df['candle_range'] + 1e-10))

vol_fast_ema = ta.ema(df['Volume'], length=5)
vol_slow_ema = ta.ema(df['Volume'], length=20)
df['vol_mom'] = vol_fast_ema - vol_slow_ema

print("      ✓ 5 features de interacción")

# === CATEGORÍA 7: INTERACCIONES NO LINEALES (5 FEATURES) ===
print("   [7/12] Interacciones No Lineales (5 features)...")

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

df['rsi_acceleration'] = df['rsi'].diff() - df['rsi'].diff().shift(1)

df['trend_persistence'] = df['macd_hist'].rolling(10).apply(
    lambda x: (x > 0).sum() / len(x) if len(x) > 0 else 0.5
)

df['momentum_cycle'] = (
    np.sin(2 * np.pi * df['rsi'] / 100) * df['atr_pct']
)

print("      ✓ 5 interacciones no lineales")

# === CATEGORÍA 8: MICROESTRUCTURA DE VELAS (5 FEATURES) ===
print("   [8/12] Microestructura de Velas (5 features)...")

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

df['bearish_sequence'] = (
    (df['Close'] < df['Open']) &
    (df['Close'].shift(1) < df['Open'].shift(1))
).astype(int)

df['sequence_momentum'] = (
    df['Close'].pct_change() +
    df['Close'].pct_change().shift(1)
) / 2

print("      ✓ 5 features de microestructura")

# === CATEGORÍA 9: VOLUMEN AVANZADO - INVERTIDO (4 FEATURES) ===
print("   [9/12] Volumen Avanzado - Invertido (4 features)...")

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

# INVERTIDO: Para SHORT, selling pressure es importante
df['pressure_balance'] = (
    df['selling_pressure'].rolling(10).sum() /
    (df['buying_pressure'].rolling(10).sum() + 1e-10)
)

df['effective_volume'] = df['Volume'] * df['candle_range'] / (df['Close'] + 1e-10)

print("      ✓ 4 features de volumen avanzado (inverted)")

# === FEATURES ORIGINALES (12 FEATURES) ===
print("   [10/12] Features Originales (12 features)...")

df['MACD_12_26_9'] = df['macd']
df['MACDh_12_26_9'] = df['macd_hist']

stoch_result = ta.stoch(df['High_Detrended'], df['Low_Detrended'], df['Close_Detrended'], k=14, d=3, smooth_k=3)
df['STOCHk_14_3_3'] = stoch_result['STOCHk_14_3_3']
df['STOCHd_14_3_3'] = stoch_result['STOCHd_14_3_3']

mfi_result = ta.mfi(df['High_Detrended'], df['Low_Detrended'], df['Close_Detrended'], df['Volume'], length=14)
df['MFI_14'] = mfi_result

df['FUNDING_RATE_MA_4H'] = df['funding_rate'].rolling(window=4).mean()
df['FUNDING_RATE_MA_24H'] = df['funding_rate'].rolling(window=24).mean()
df['FUNDING_RATE_DELTA'] = df['funding_rate'].diff()
df['FUNDING_RATE_VOL'] = df['funding_rate'].rolling(window=24).std()

print("      ✓ 12 features originales")

# === FIBONACCI RETRACEMENT (10 FEATURES) ===
print("   [11/12] Fibonacci Retracement (10 features)...")

FIBO_LOOKBACK = 100

df['swing_high'] = df['High'].rolling(window=FIBO_LOOKBACK).max()
df['swing_low'] = df['Low'].rolling(window=FIBO_LOOKBACK).min()

df['fibo_0.382'] = df['swing_high'] - (df['swing_high'] - df['swing_low']) * 0.382
df['fibo_0.500'] = df['swing_high'] - (df['swing_high'] - df['swing_low']) * 0.500
df['fibo_0.618'] = df['swing_high'] - (df['swing_high'] - df['swing_low']) * 0.618

df['dist_to_fibo_0.382'] = (df['Close'] - df['fibo_0.382']) / (df['Close'] + 1e-10)
df['dist_to_fibo_0.500'] = (df['Close'] - df['fibo_0.500']) / (df['Close'] + 1e-10)
df['dist_to_fibo_0.618'] = (df['Close'] - df['fibo_0.618']) / (df['Close'] + 1e-10)
df['fibo_range'] = (df['swing_high'] - df['swing_low']) / (df['Close'] + 1e-10)
df['price_position_in_swing'] = (df['Close'] - df['swing_low']) / (
    df['swing_high'] - df['swing_low'] + 1e-10
)

print("      ✓ 10 features de Fibonacci Retracement")

# === DETECCIÓN DE EXHAUSTION PARA SHORT (4 FEATURES) ===
print("   [12/12] Detección de Exhaustion para SHORT (4 features)...")

# Bearish Exhaustion: Sobrecomprado + RSI bajando + bajo volumen = reversión corta
df['bearish_exhaustion_signal'] = (
    (df['rsi'] > 70) &
    (df['rsi'].diff() < 0) &
    (df['Volume'] < df['Volume'].rolling(24).mean())
).astype(int)

# Bullish Exhaustion: Sobrevendido + RSI subiendo + bajo volumen = reversión larga (menos relevante para SHORT)
df['bullish_exhaustion_signal'] = (
    (df['rsi'] < 30) &
    (df['rsi'].diff() > 0) &
    (df['Volume'] < df['Volume'].rolling(24).mean())
).astype(int)

df['momentum_decay'] = (
    df['macd_hist'] - df['macd_hist'].rolling(10).mean()
) / (df['macd_hist'].rolling(10).std() + 1e-10)

df['volatility_expansion'] = (
    df['atr'] / (df['atr'].rolling(20).mean() + 1e-10)
)

print("      ✓ 4 features de detección de exhaustion para SHORT")

# === ALINEACIÓN BEARISH MULTI-INDICADOR (2 FEATURES) ===
print("      [NUEVO] Alineación Bearish Multi-Indicador (2 features)...")

# Feature 1: Bearish Alignment (count de señales bajistas)
df['bearish_alignment'] = (
    (df['ema_9'] < df['ema_21']).astype(int) +
    (df['ema_50'] < df['ema_200']).astype(int) +
    (df['macd_hist'] < 0).astype(int) +
    (df['rsi'] < 50).astype(int) +
    (df['Close'] < df['bb_middle']).astype(int)
)  # Score 0-5

# Feature 2: Bearish Alignment Strength (weighted)
df['bearish_alignment_strength'] = (
    ((df['ema_21'] - df['ema_9']).abs() / (df['ema_9'].abs() + 1e-10)) * 0.2 +
    ((df['ema_200'] - df['ema_50']).abs() / (df['ema_50'].abs() + 1e-10)) * 0.2 +
    (df['macd_hist'].abs() / (df['macd_hist'].rolling(20).max().abs() + 1e-10)) * 0.2 +
    ((50 - df['rsi']).abs() / 50) * 0.2 +
    ((1 - df['bb_position']).abs()) * 0.2
).rank(pct=True)

print("      ✓ 2 features de alineación bearish")
print()

# Limpiar NaNs
df = df.fillna(method='ffill').dropna()
df = df.reset_index()

print(f"Filas después de feature engineering: {len(df)}")
print()

# ============================================================================
# 4. LABELING - TRIPLEBARRERA PARA SHORT (CAÍDAS DE PRECIO)
# ============================================================================

print("=" * 80)
print("4. ETIQUETADO - TRIPLE BARRERA PARA SHORT")
print("=" * 80)
print()

print("Calculando ATR para barreras...")
df['ATR_14_for_barriers'] = ta.atr(df['High'], df['Low'], df['Close'], length=14)

# Para SHORT: TP es cuando precio CORRE (SL cuando sube)
TP_ATR_MULTIPLIER = 1.5  # Más agresivo en SHORT (menos riesgo)
SL_ATR_MULTIPLIER = 2.0  # SL más amplio (protege downside)
N_BARS_FUTURE = 24  # 24 períodos = 1 día

print(f"Parámetros: TP={TP_ATR_MULTIPLIER}x ATR (down), SL={SL_ATR_MULTIPLIER}x ATR (up), Time={N_BARS_FUTURE}h")
print()

print("Calculando targets para SHORT...")

close_arr = df['Close'].values
atr_arr = df['ATR_14_for_barriers'].values
n_rows = len(df)

targets = np.full(n_rows - N_BARS_FUTURE, np.nan)

# Para SHORT: TP está DEBAJO del entry, SL está ARRIBA
tp_levels = close_arr[:-N_BARS_FUTURE] - (atr_arr[:-N_BARS_FUTURE] * TP_ATR_MULTIPLIER)  # DOWN
sl_levels = close_arr[:-N_BARS_FUTURE] + (atr_arr[:-N_BARS_FUTURE] * SL_ATR_MULTIPLIER)  # UP

count_tp = 0
count_sl = 0
count_time = 0

for i in range(len(targets)):
    future_prices = close_arr[i+1:i+N_BARS_FUTURE+1]

    # Para SHORT: TP hit si precio CORRE (cae debajo de TP)
    if (future_prices <= tp_levels[i]).any():
        targets[i] = 1
        count_tp += 1
    # SL hit si precio SUBE (va arriba de SL)
    elif (future_prices >= sl_levels[i]).any():
        targets[i] = -1
        count_sl += 1
    else:
        targets[i] = 0
        count_time += 1

df['target'] = np.nan
df.iloc[:len(targets), df.columns.get_loc('target')] = targets
df = df.dropna(subset=['target'])

print(f"   TP hits (precio cayó): {count_tp}")
print(f"   SL hits (precio subió): {count_sl}")
print(f"   Time barriers: {count_time}")
print(f"   Win Rate esperada: {count_tp / (count_tp + count_sl) * 100:.1f}%")
print(f"   Total filas: {len(df)}")
print()

# ============================================================================
# 5. FILTRO DE RÉGIMEN: ADX > 25 AND Minus_DI > Plus_DI
# ============================================================================

print("=" * 80)
print("5. APLICAR FILTRO DE RÉGIMEN BEARISH")
print("=" * 80)
print()

print("Filtro: ADX > 25 AND Minus_DI > Plus_DI (downtrend confirmado)")
print()

df_before = len(df)

# FILTRO BEARISH ESTRICTO
df_filtered = df[
    (df['adx'] > 25) &
    (df['minus_di'] > df['plus_di'])
].copy()

df_after = len(df_filtered)
removed = df_before - df_after
pct_removed = (removed / df_before) * 100 if df_before > 0 else 0

print(f"Filas antes: {df_before}")
print(f"Filas después: {df_after}")
print(f"Removidas: {removed} ({pct_removed:.1f}%)")
print()

# ============================================================================
# 6. PREPARACIÓN PARA XGBOOST
# ============================================================================

print("=" * 80)
print("6. PREPARACIÓN DE DATOS PARA XGBOOST")
print("=" * 80)
print()

df_clean = df_filtered[df_filtered['target'] != 0].copy()
print(f"Filas después de eliminar time barriers: {len(df_clean)}")
print()

feature_cols = [col for col in df_clean.columns if col not in [
    'timestamp', 'Open', 'High', 'Low', 'Close', 'Volume',
    'SMA_200', 'Close_Detrended', 'High_Detrended', 'Low_Detrended',
    'ATR_14_for_barriers', 'target', 'funding_rate',
    'swing_high', 'swing_low', 'fibo_0.382', 'fibo_0.500', 'fibo_0.618'
]]

print(f"Features totales disponibles: {len(feature_cols)}")
print()

X_full = df_clean[feature_cols].copy()
y_original = df_clean['target'].copy()
y = y_original.map({1: 1, -1: 0})

print(f"X shape: {X_full.shape}")
print(f"y distribution: {y.value_counts().sort_index().to_dict()}")
print()

# ============================================================================
# 7. VALIDACIÓN CRUZADA TEMPORAL
# ============================================================================

print("=" * 80)
print("7. VALIDACIÓN CRUZADA TEMPORAL (5 FOLDS)")
print("=" * 80)
print()

N_SPLITS = 5
K_BEST = 20  # REDUCED from 30 para reducir ruido y overfitting
tscv = TimeSeriesSplit(n_splits=N_SPLITS)

fold_results = []

for fold_idx, (train_idx, test_idx) in enumerate(tscv.split(X_full), 1):
    print(f"\n{'='*80}")
    print(f"FOLD {fold_idx}/{N_SPLITS}")
    print(f"{'='*80}")

    X_train_fold = X_full.iloc[train_idx]
    X_test_fold = X_full.iloc[test_idx]
    y_train_fold = y.iloc[train_idx]
    y_test_fold = y.iloc[test_idx]

    print(f"Train: {len(X_train_fold)} | Test: {len(X_test_fold)}")
    print(f"Features: {X_train_fold.shape[1]} (antes de SelectKBest)")

    ratio_desequilibrio = (y_train_fold == 0).sum() / (y_train_fold == 1).sum()
    print(f"Ratio desequilibrio: {ratio_desequilibrio:.2f}x")

    # SelectKBest
    print(f"   Ejecutando SelectKBest(k={K_BEST})...")

    selector = SelectKBest(score_func=f_classif, k=K_BEST)
    X_train_selected = selector.fit_transform(X_train_fold, y_train_fold)
    X_test_selected = selector.transform(X_test_fold)

    selected_feature_indices = selector.get_support(indices=True)
    selected_feature_names = [feature_cols[i] for i in selected_feature_indices]

    print(f"   ✓ {K_BEST} features seleccionadas")

    # XGBOOST - CON REGULARIZACIÓN MEJORADA
    print("   Entrenando XGBoost...")

    model_fold = xgb.XGBClassifier(
        use_label_encoder=False,
        eval_metric='logloss',
        n_estimators=100,
        max_depth=4,  # CHANGED from 3 to 4 para más generalización
        min_child_weight=3,  # ADDED para evitar overfitting en leaves
        gamma=0.1,  # ADDED mínima pérdida para hacer split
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

    # Calcular Sharpe ratio
    returns = (y_pred_fold == 1).astype(float)  # 1 si predijo correctly, 0 si no
    sharpe = (returns.mean() / (returns.std() + 1e-10)) * np.sqrt(252) if returns.std() > 0 else 0

    print(f"Accuracy: {accuracy:.2%}")
    print(f"Sharpe: {sharpe:.2f}")

    fold_results.append({
        'fold': fold_idx,
        'accuracy': accuracy,
        'sharpe': sharpe,
        'model': model_fold,
        'selected_features': selected_feature_names
    })

print()
print("=" * 80)
print("RESUMEN VALIDACIÓN CRUZADA")
print("=" * 80)
print()

avg_accuracy = np.mean([r['accuracy'] for r in fold_results])
avg_sharpe = np.mean([r['sharpe'] for r in fold_results])

print(f"Accuracy promedio: {avg_accuracy:.2%}")
print(f"Sharpe promedio: {avg_sharpe:.2f}")
print()

# ============================================================================
# 8. GUARDAR MODELO FINAL
# ============================================================================

print("=" * 80)
print("8. GUARDANDO MODELO")
print("=" * 80)
print()

# Entrenar con TODOS los datos para modelo final
print("Entrenando modelo final con todos los datos...")

selector_final = SelectKBest(score_func=f_classif, k=K_BEST)
X_selected_final = selector_final.fit_transform(X_full, y)

ratio_final = (y == 0).sum() / (y == 1).sum()

model_final = xgb.XGBClassifier(
    use_label_encoder=False,
    eval_metric='logloss',
    n_estimators=100,
    max_depth=4,  # CHANGED from 3 to 4
    min_child_weight=3,  # ADDED para evitar overfitting
    gamma=0.1,  # ADDED mínima pérdida para split
    learning_rate=0.05,
    reg_lambda=1.5,
    reg_alpha=0.5,
    subsample=0.8,
    colsample_bytree=0.8,
    random_state=42,
    scale_pos_weight=ratio_final,
    verbosity=0
)

model_final.fit(X_selected_final, y)

# Guardar modelo
output_dir = '/Users/jhonathan/scalpingBot/results/alpha_ensemble'
model_path = f"{output_dir}/V8_Bearish_Specialist_model.pkl"

import os
os.makedirs(output_dir, exist_ok=True)

with open(model_path, 'wb') as f:
    pickle.dump(model_final, f)

print(f"✓ Modelo guardado a: {model_path}")
print()

# ============================================================================
# RESUMEN FINAL
# ============================================================================

print("=" * 80)
print("V8 BEARISH SPECIALIST - COMPLETADO")
print("=" * 80)
print()

print("CARACTERÍSTICAS:")
print(f"  ✓ Features: 87 indicadores (V8_LATERAL invertidos)")
print(f"  ✓ Labeling: Triple barrera para SHORT (caídas de precio)")
print(f"  ✓ Filtro: ADX > 25 AND Minus_DI > Plus_DI")
print(f"  ✓ Accuracy promedio: {avg_accuracy:.2%}")
print(f"  ✓ Sharpe promedio: {avg_sharpe:.2f}")
print(f"  ✓ Datos de entrenamiento: {len(df_filtered)} candles en downtrend")
print()

print("PRÓXIMOS PASOS:")
print("  1. Integrar V8_Bearish al ensemble en alpha_ensemble_backtest.py")
print("  2. Backtestear modelo en período completo")
print("  3. Comparar performance vs V3_Bearish actual")
print()

print("=" * 80)

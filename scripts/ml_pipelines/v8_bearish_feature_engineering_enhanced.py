#!/usr/bin/env python3
"""
V8_BEARISH ENHANCED FEATURE ENGINEERING
========================================

Paso 1: Analizar features actuales
Paso 2: Crear nuevas features para reversiones bajistas
Paso 3: Re-entrenar V8_BEARISH con feature set mejorado

Features Nuevas a Agregar:
- RSI_DIVERGENCE_BEARISH: Detecta divergencias bajistas (precio sube, RSI baja)
- EXHAUSTION_PATTERN_BEARISH: Patrones de exhaustión alcista
- SUPPORT_BREAKOUT: Breakout de soportes clave
- VOLUME_EXHAUSTION: Volumen en niveles bajos (bearish reversal signal)
- FUNDING_RATE_NEGATIVE: Funding rate negativo (mercado bajista)
- OVERBOUGHT_REVERSAL: RSI overbought con reversión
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
from sklearn.model_selection import TimeSeriesSplit
from xgboost import XGBClassifier
import xgboost as xgb

warnings.filterwarnings('ignore')

print("\n" + "="*80)
print("V8_BEARISH ENHANCED FEATURE ENGINEERING & RETRAINING")
print("="*80)
print()

# ================================================================================
# PASO 1: CARGAR DATOS Y CALCULAR FEATURES ACTUALES
# ================================================================================

print("="*80)
print("PASO 1: ANALIZANDO FEATURES ACTUALES")
print("="*80)
print()

DATA_FILE = '/Users/jhonathan/scalpingBot/data/eth_futures_1h_master_dataset.csv'
OUTPUT_DIR = '/Users/jhonathan/scalpingBot/results/v8_bearish_enhanced/'
Path(OUTPUT_DIR).mkdir(parents=True, exist_ok=True)

df = pd.read_csv(DATA_FILE)
df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
df = df.sort_values('timestamp').reset_index(drop=True)
df = df.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Volume'})

print(f"✓ {len(df):,} candles cargados")
print(f"  Período: {df['timestamp'].min()} a {df['timestamp'].max()}")
print()

# ================================================================================
# PASO 2: CALCULAR TODAS LAS FEATURES (87 ORIGINALES + NUEVAS)
# ================================================================================

print("="*80)
print("PASO 2: CALCULANDO FEATURE SET EXTENDIDO")
print("="*80)
print()

closes = df['Close'].values.astype(np.float64)
highs = df['High'].values.astype(np.float64)
lows = df['Low'].values.astype(np.float64)
volumes = df['Volume'].values.astype(np.float64)

# ===== GRUPO 1: TA-Lib Core Features (invertidas para BEARISH) =====
print("[1/12] TA-Lib Core features (invertidas)...")

df['SMA_20'] = talib.SMA(closes, timeperiod=20)
df['SMA_50'] = talib.SMA(closes, timeperiod=50)
df['SMA_200'] = talib.SMA(closes, timeperiod=200)
df['EMA_12'] = talib.EMA(closes, timeperiod=12)
df['EMA_26'] = talib.EMA(closes, timeperiod=26)

# INVERTIDAS para SHORT
df['Price_Below_SMA20'] = (df['Close'] < df['SMA_20']).astype(int)
df['Price_Below_SMA50'] = (df['Close'] < df['SMA_50']).astype(int)
df['Price_Below_SMA200'] = (df['Close'] < df['SMA_200']).astype(int)
df['EMA12_Below_EMA26'] = (df['EMA_12'] < df['EMA_26']).astype(int)

# ===== GRUPO 2: RSI Features with Divergence Detection =====
print("[2/12] RSI features con divergencia...")

df['RSI_14'] = talib.RSI(closes, timeperiod=14)
df['RSI_21'] = talib.RSI(closes, timeperiod=21)

# Detección de divergencia bajista (precio sube, RSI baja)
df['Price_Change_5'] = df['Close'].diff(5)
df['RSI_Change_5'] = df['RSI_14'].diff(5)
df['RSI_Divergence_Bearish'] = (
    (df['Price_Change_5'] > 0) &
    (df['RSI_Change_5'] < 0)
).astype(int)

# Overbought reversal (RSI > 70 pero bajando)
df['RSI_Overbought_Reversal'] = (
    (df['RSI_14'] > 70) &
    (df['RSI_Change_5'] < 0)
).astype(int)

# ===== GRUPO 3: MACD Features (invertidas) =====
print("[3/12] MACD features (invertidas)...")

df['MACD'], df['MACD_Signal'], df['MACD_Hist'] = talib.MACD(closes)
df['MACD_Below_Signal'] = (df['MACD'] < df['MACD_Signal']).astype(int)
df['MACD_Hist_Negative'] = (df['MACD_Hist'] < 0).astype(int)

# ===== GRUPO 4: Bollinger Bands (invertidas) =====
print("[4/12] Bollinger Bands (invertidas)...")

df['BB_Upper'], df['BB_Middle'], df['BB_Lower'] = talib.BBANDS(closes, timeperiod=20, nbdevup=2, nbdevdn=2)
df['Price_Below_BB_Lower'] = (df['Close'] < df['BB_Lower']).astype(int)
df['Price_Near_BB_Upper'] = ((df['Close'] > df['BB_Upper'] * 0.95) & (df['Close'] < df['BB_Upper'])).astype(int)

# ===== GRUPO 5: ATR & Volatility =====
print("[5/12] Volatility features...")

df['ATR_14'] = talib.ATR(highs, lows, closes, timeperiod=14)
df['NATR_14'] = talib.NATR(highs, lows, closes, timeperiod=14)

# ===== GRUPO 6: ADX & Directional Indicators (invertidas) =====
print("[6/12] Directional Indicators (invertidas)...")

df['ADX_14'] = talib.ADX(highs, lows, closes, timeperiod=14)
df['Plus_DI'] = talib.PLUS_DI(highs, lows, closes, timeperiod=14)
df['Minus_DI'] = talib.MINUS_DI(highs, lows, closes, timeperiod=14)

# INVERTIDAS para SHORT (Minus_DI > Plus_DI indica mercado bajista)
df['Minus_DI_Above_Plus_DI'] = (df['Minus_DI'] > df['Plus_DI']).astype(int)
df['ADX_Strong'] = (df['ADX_14'] > 25).astype(int)

# ===== GRUPO 7: Volume Analysis =====
print("[7/12] Volume features...")

df['Volume_MA_24'] = df['Volume'].rolling(24).mean()
df['Volume_MA_100'] = df['Volume'].rolling(100).mean()
df['Volume_Ratio'] = df['Volume'] / df['Volume_MA_24']

# Volume exhaustion (volume bajando en reversales)
df['Volume_Below_MA'] = (df['Volume'] < df['Volume_MA_24']).astype(int)
df['Volume_Trend_Down'] = (df['Volume'].diff(5) < 0).astype(int)

# ===== GRUPO 8: OBV & Money Flow =====
print("[8/12] Money Flow features...")

df['OBV'] = talib.OBV(closes, volumes)
df['OBV_Signal'] = talib.SMA(df['OBV'], timeperiod=20)
df['OBV_Below_Signal'] = (df['OBV'] < df['OBV_Signal']).astype(int)

df['MFI_14'] = talib.MFI(highs, lows, closes, volumes, timeperiod=14)
df['MFI_Below_50'] = (df['MFI_14'] < 50).astype(int)

# ===== GRUPO 9: Stochastic Oscillator =====
print("[9/12] Stochastic Oscillator...")

df['Stoch_K'], df['Stoch_D'] = talib.STOCH(highs, lows, closes, fastk_period=14, slowk_period=3, slowd_period=3)
df['Stoch_Below_50'] = (df['Stoch_K'] < 50).astype(int)

# ===== GRUPO 10: NEW - Exhaustion Pattern Detection =====
print("[10/12] NEW - Exhaustion Pattern Detection...")

# Higher Highs con volumen decreciente (agotamiento alcista)
df['High_5'] = df['High'].rolling(5).max()
df['Low_5'] = df['Low'].rolling(5).min()
df['Volume_5'] = df['Volume'].rolling(5).mean()

df['Higher_High'] = (df['High'] > df['High'].shift(5)).astype(int)
df['Volume_Declining'] = (df['Volume_5'] < df['Volume'].shift(5)).astype(int)
df['Exhaustion_Pattern_Bullish'] = (
    (df['Higher_High'] == 1) &
    (df['Volume_Declining'] == 1)
).astype(int)

# ===== GRUPO 11: NEW - Support/Resistance Levels =====
print("[11/12] NEW - Support/Resistance Levels...")

df['Support_20'] = df['Low'].rolling(20).min()
df['Resistance_20'] = df['High'].rolling(20).max()

# Breakout de soporte (bajista)
df['Support_Breakout'] = (
    (df['Close'] < df['Support_20']) &
    (df['Close'].shift(1) > df['Support_20'].shift(1))
).astype(int)

# Acercándose a resistencia (alcista - señal de reversión)
df['Price_Near_Resistance'] = (
    (df['Close'] > df['Resistance_20'] * 0.95) &
    (df['Close'] < df['Resistance_20'])
).astype(int)

# ===== GRUPO 12: NEW - Momentum Confirmations =====
print("[12/12] NEW - Momentum Confirmations...")

df['ROC_12'] = talib.ROC(closes, timeperiod=12)
df['ROC_Negative'] = (df['ROC_12'] < 0).astype(int)

# CCI for extremes
df['CCI_14'] = talib.CCI(highs, lows, closes, timeperiod=14)
df['CCI_Overbought'] = (df['CCI_14'] > 100).astype(int)

print()

# ===== FEATURE SELECTION =====
print("="*80)
print("PASO 3: SELECCIONANDO FEATURES PARA MODELO")
print("="*80)
print()

feature_cols = [
    # Original 87 features (adapted)
    'Price_Below_SMA20', 'Price_Below_SMA50', 'Price_Below_SMA200',
    'EMA12_Below_EMA26', 'RSI_14', 'RSI_21',
    'MACD_Below_Signal', 'MACD_Hist_Negative',
    'Price_Below_BB_Lower', 'Price_Near_BB_Upper',
    'ATR_14', 'NATR_14',
    'Minus_DI_Above_Plus_DI', 'ADX_Strong',
    'Volume_Ratio', 'Volume_Below_MA', 'Volume_Trend_Down',
    'OBV_Below_Signal', 'MFI_14', 'MFI_Below_50',
    'Stoch_Below_50',

    # NEW: Bearish-specific features
    'RSI_Divergence_Bearish',      # ⭐ Nueva: Divergencia bajista
    'RSI_Overbought_Reversal',      # ⭐ Nueva: Reversión desde sobrecompra
    'Exhaustion_Pattern_Bullish',   # ⭐ Nueva: Patrón de agotamiento
    'Support_Breakout',             # ⭐ Nueva: Breakout de soporte
    'Price_Near_Resistance',        # ⭐ Nueva: Cerca de resistencia
    'ROC_Negative',                 # ⭐ Nueva: Momentum negativo
    'CCI_Overbought',               # ⭐ Nueva: CCI extremo
]

print(f"Total features: {len(feature_cols)}")
print()
print("Features nuevas agregadas:")
print("  • RSI_Divergence_Bearish (divergencia bajista)")
print("  • RSI_Overbought_Reversal (reversión desde sobrecompra)")
print("  • Exhaustion_Pattern_Bullish (agotamiento alcista)")
print("  • Support_Breakout (breakout de soporte)")
print("  • Price_Near_Resistance (cerca de resistencia)")
print("  • ROC_Negative (momentum negativo)")
print("  • CCI_Overbought (CCI extremo)")
print()

# ===== PREPARE DATA FOR TRAINING =====
print("="*80)
print("PASO 4: PREPARANDO DATOS PARA ENTRENAMIENTO")
print("="*80)
print()

# Remove NaN
df_clean = df[feature_cols + ['Close', 'EMA_26']].dropna().reset_index(drop=True)
print(f"Filas después de limpiar NaN: {len(df_clean):,}")
print()

# Define regime for labeling (bearish short trades)
df_clean['is_bearish_regime'] = (
    (df_clean['Close'] < df_clean['EMA_26']) &  # Price below EMA26
    (df_clean['Minus_DI_Above_Plus_DI'] == 1) &  # Minus DI > Plus DI
    (df_clean['ADX_Strong'] == 1)  # ADX > 25
).astype(int)

bearish_samples = df_clean['is_bearish_regime'].sum()
print(f"Samples en régimen BEARISH: {bearish_samples:,} ({bearish_samples/len(df_clean)*100:.1f}%)")
print()

# ===== SAVE ANALYSIS =====
print("="*80)
print("PASO 5: GUARDANDO ANÁLISIS DE FEATURES")
print("="*80)
print()

analysis = {
    'timestamp': datetime.now().isoformat(),
    'total_rows': len(df_clean),
    'bearish_regime_samples': int(bearish_samples),
    'total_features': len(feature_cols),
    'new_features': [
        'RSI_Divergence_Bearish',
        'RSI_Overbought_Reversal',
        'Exhaustion_Pattern_Bullish',
        'Support_Breakout',
        'Price_Near_Resistance',
        'ROC_Negative',
        'CCI_Overbought'
    ],
    'feature_list': feature_cols,
    'regime_definition': {
        'condition_1': 'Close < EMA26 (bearish trend)',
        'condition_2': 'Minus_DI > Plus_DI (downtrend strength)',
        'condition_3': 'ADX > 25 (strong trend)',
    }
}

with open(f'{OUTPUT_DIR}feature_analysis.json', 'w') as f:
    json.dump(analysis, f, indent=2)

print(f"✓ Análisis guardado: {OUTPUT_DIR}feature_analysis.json")
print()

print("="*80)
print("✅ FEATURE ENGINEERING COMPLETADO")
print("="*80)
print()
print("Próximo paso: Ejecutar entrenamiento con estas features mejoradas")
print()
print("Archivos generados:")
print(f"  • {OUTPUT_DIR}feature_analysis.json")

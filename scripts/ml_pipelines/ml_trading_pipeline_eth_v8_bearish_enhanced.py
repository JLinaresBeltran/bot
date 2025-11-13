#!/usr/bin/env python3
"""
V8_BEARISH ENHANCED MODEL TRAINING
===================================

Re-entrena V8_BEARISH con features mejoradas para SHORT trading:
- 28 features especializadas para reversiones bajistas
- Incluye nuevas features: RSI divergence, exhaustion, support breakout
- Triple barrier labeling optimizado para SHORT
- 5-fold TimeSeriesSplit cross-validation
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
print("V8_BEARISH ENHANCED MODEL TRAINING (28 Optimized Features)")
print("="*80)
print()

# ================================================================================
# PASO 1: CARGAR Y PREPARAR DATOS
# ================================================================================

print("="*80)
print("PASO 1: PREPARANDO DATOS")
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

# ================================================================================
# PASO 2: FEATURE ENGINEERING
# ================================================================================

print("\n" + "="*80)
print("PASO 2: FEATURE ENGINEERING (28 Features Optimizadas)")
print("="*80)
print()

closes = df['Close'].values.astype(np.float64)
highs = df['High'].values.astype(np.float64)
lows = df['Low'].values.astype(np.float64)
volumes = df['Volume'].values.astype(np.float64)

# Core features
df['SMA_20'] = talib.SMA(closes, timeperiod=20)
df['SMA_50'] = talib.SMA(closes, timeperiod=50)
df['SMA_200'] = talib.SMA(closes, timeperiod=200)
df['EMA_12'] = talib.EMA(closes, timeperiod=12)
df['EMA_26'] = talib.EMA(closes, timeperiod=26)

df['Price_Below_SMA20'] = (df['Close'] < df['SMA_20']).astype(int)
df['Price_Below_SMA50'] = (df['Close'] < df['SMA_50']).astype(int)
df['Price_Below_SMA200'] = (df['Close'] < df['SMA_200']).astype(int)
df['EMA12_Below_EMA26'] = (df['EMA_12'] < df['EMA_26']).astype(int)

# RSI with divergence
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

# MACD
df['MACD'], df['MACD_Signal'], df['MACD_Hist'] = talib.MACD(closes)
df['MACD_Below_Signal'] = (df['MACD'] < df['MACD_Signal']).astype(int)
df['MACD_Hist_Negative'] = (df['MACD_Hist'] < 0).astype(int)

# Bollinger Bands
df['BB_Upper'], df['BB_Middle'], df['BB_Lower'] = talib.BBANDS(closes, timeperiod=20, nbdevup=2, nbdevdn=2)
df['Price_Below_BB_Lower'] = (df['Close'] < df['BB_Lower']).astype(int)
df['Price_Near_BB_Upper'] = ((df['Close'] > df['BB_Upper'] * 0.95) & (df['Close'] < df['BB_Upper'])).astype(int)

# Volatility & ADX
df['ATR_14'] = talib.ATR(highs, lows, closes, timeperiod=14)
df['NATR_14'] = talib.NATR(highs, lows, closes, timeperiod=14)

df['ADX_14'] = talib.ADX(highs, lows, closes, timeperiod=14)
df['Plus_DI'] = talib.PLUS_DI(highs, lows, closes, timeperiod=14)
df['Minus_DI'] = talib.MINUS_DI(highs, lows, closes, timeperiod=14)

df['Minus_DI_Above_Plus_DI'] = (df['Minus_DI'] > df['Plus_DI']).astype(int)
df['ADX_Strong'] = (df['ADX_14'] > 25).astype(int)

# Volume
df['Volume_MA_24'] = df['Volume'].rolling(24).mean()
df['Volume_MA_100'] = df['Volume'].rolling(100).mean()
df['Volume_Ratio'] = df['Volume'] / df['Volume_MA_24']
df['Volume_Below_MA'] = (df['Volume'] < df['Volume_MA_24']).astype(int)
df['Volume_Trend_Down'] = (df['Volume'].diff(5) < 0).astype(int)

# OBV & Money Flow
df['OBV'] = talib.OBV(closes, volumes)
df['OBV_Signal'] = talib.SMA(df['OBV'], timeperiod=20)
df['OBV_Below_Signal'] = (df['OBV'] < df['OBV_Signal']).astype(int)

df['MFI_14'] = talib.MFI(highs, lows, closes, volumes, timeperiod=14)
df['MFI_Below_50'] = (df['MFI_14'] < 50).astype(int)

# Stochastic
df['Stoch_K'], df['Stoch_D'] = talib.STOCH(highs, lows, closes, fastk_period=14, slowk_period=3, slowd_period=3)
df['Stoch_Below_50'] = (df['Stoch_K'] < 50).astype(int)

# NEW: Exhaustion Pattern
df['High_5'] = df['High'].rolling(5).max()
df['Low_5'] = df['Low'].rolling(5).min()
df['Volume_5'] = df['Volume'].rolling(5).mean()

df['Higher_High'] = (df['High'] > df['High'].shift(5)).astype(int)
df['Volume_Declining'] = (df['Volume_5'] < df['Volume'].shift(5)).astype(int)
df['Exhaustion_Pattern_Bullish'] = (
    (df['Higher_High'] == 1) &
    (df['Volume_Declining'] == 1)
).astype(int)

# NEW: Support/Resistance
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

# NEW: Momentum
df['ROC_12'] = talib.ROC(closes, timeperiod=12)
df['ROC_Negative'] = (df['ROC_12'] < 0).astype(int)

df['CCI_14'] = talib.CCI(highs, lows, closes, timeperiod=14)
df['CCI_Overbought'] = (df['CCI_14'] > 100).astype(int)

print("✓ 28 features calculadas (21 originales + 7 nuevas)")
print()

# ================================================================================
# PASO 3: TRIPLE BARRIER LABELING PARA SHORT
# ================================================================================

print("="*80)
print("PASO 3: TRIPLE BARRIER LABELING (SHORT)")
print("="*80)
print()

# Parámetros para SHORT
TP_MULT_SHORT = 1.0   # Take profit agresivo
SL_MULT_SHORT = 3.0   # Stop loss amplio
N_BARS_FUTURE = 10    # Barras futuras

def create_short_labels(df, tp_mult=1.0, sl_mult=3.0, n_bars=10):
    """Crea labels para trades SHORT usando triple barrier"""
    labels = []

    for i in range(len(df) - n_bars):
        entry_price = df.iloc[i]['Close']
        atr = df.iloc[i]['ATR_14']

        if pd.isna(atr) or atr == 0:
            labels.append(0)
            continue

        tp_price = entry_price - (atr * tp_mult)  # DOWN para SHORT
        sl_price = entry_price + (atr * sl_mult)  # UP para SHORT

        # Mira forward n_bars para ver qué pasa
        future_prices = df.iloc[i+1:i+n_bars+1]['Close'].values

        # Verifica qué barrier se toca primero
        tp_hit = (future_prices <= tp_price).any()
        sl_hit = (future_prices >= sl_price).any()

        if tp_hit and not sl_hit:
            labels.append(1)  # TP hit (ganancia)
        elif sl_hit and not tp_hit:
            labels.append(-1)  # SL hit (pérdida)
        else:
            labels.append(0)  # Ninguno o ambos (ambiguo)

    # Pad con ceros para últimas filas
    labels += [0] * n_bars
    return labels

y = create_short_labels(df, tp_mult=TP_MULT_SHORT, sl_mult=SL_MULT_SHORT, n_bars=N_BARS_FUTURE)
df['label'] = y

# Estadísticas de labels
label_dist = pd.Series(y).value_counts()
print(f"Distribución de labels:")
print(f"  TP_HIT (1):    {label_dist.get(1, 0):,} ({label_dist.get(1, 0)/len(y)*100:.1f}%)")
print(f"  SL_HIT (-1):   {label_dist.get(-1, 0):,} ({label_dist.get(-1, 0)/len(y)*100:.1f}%)")
print(f"  AMBIGUO (0):   {label_dist.get(0, 0):,} ({label_dist.get(0, 0)/len(y)*100:.1f}%)")
print()

# ================================================================================
# PASO 4: PREPARAR FEATURES PARA ENTRENAMIENTO
# ================================================================================

print("="*80)
print("PASO 4: PREPARACIÓN PARA ENTRENAMIENTO XGBoost")
print("="*80)
print()

feature_cols = [
    'Price_Below_SMA20', 'Price_Below_SMA50', 'Price_Below_SMA200',
    'EMA12_Below_EMA26', 'RSI_14', 'RSI_21',
    'MACD_Below_Signal', 'MACD_Hist_Negative',
    'Price_Below_BB_Lower', 'Price_Near_BB_Upper',
    'ATR_14', 'NATR_14',
    'Minus_DI_Above_Plus_DI', 'ADX_Strong',
    'Volume_Ratio', 'Volume_Below_MA', 'Volume_Trend_Down',
    'OBV_Below_Signal', 'MFI_14', 'MFI_Below_50',
    'Stoch_Below_50',
    # NEW
    'RSI_Divergence_Bearish',
    'RSI_Overbought_Reversal',
    'Exhaustion_Pattern_Bullish',
    'Support_Breakout',
    'Price_Near_Resistance',
    'ROC_Negative',
    'CCI_Overbought'
]

X = df[feature_cols].dropna()
y_aligned = df.loc[X.index, 'label'].values

# Remover ambiguos (label == 0)
mask = y_aligned != 0
X = X[mask].reset_index(drop=True)
y = y_aligned[mask]

# Convertir -1 a 0 para clasificación binaria
y_binary = pd.Series((y == 1).astype(int)).reset_index(drop=True)

print(f"Samples para entrenamiento: {len(X):,}")
print(f"  Positivos (TP_HIT): {(y_binary == 1).sum()}")
print(f"  Negativos (SL_HIT): {(y_binary == 0).sum()}")
print(f"  Ratio: {(y_binary == 1).sum() / (y_binary == 0).sum():.2f}")
print()

# ================================================================================
# PASO 5: CROSS-VALIDATION (5-Fold TimeSeriesSplit)
# ================================================================================

print("="*80)
print("PASO 5: ENTRENAMIENTO (5-Fold TimeSeriesSplit)")
print("="*80)
print()

tscv = TimeSeriesSplit(n_splits=5)
fold_results = []

for fold, (train_idx, test_idx) in enumerate(tscv.split(X), 1):
    print(f"Fold {fold}/5...")

    X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
    y_train, y_test = y_binary.iloc[train_idx], y_binary.iloc[test_idx]

    # Scale features
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    # Class balance
    ratio = (y_train == 0).sum() / (y_train == 1).sum()

    # Train XGBoost
    model = XGBClassifier(
        n_estimators=100,
        max_depth=4,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        min_child_weight=3,
        gamma=0.1,
        scale_pos_weight=ratio,
        random_state=42,
        verbosity=0
    )

    model.fit(X_train_scaled, y_train, eval_set=[(X_test_scaled, y_test)], verbose=False)

    # Evaluate
    train_score = model.score(X_train_scaled, y_train)
    test_score = model.score(X_test_scaled, y_test)

    fold_results.append({
        'fold': fold,
        'train_score': train_score,
        'test_score': test_score,
        'train_samples': len(train_idx),
        'test_samples': len(test_idx)
    })

    print(f"  Train Accuracy: {train_score:.4f}")
    print(f"  Test Accuracy:  {test_score:.4f}")
    print()

# ================================================================================
# PASO 6: ENTRENAR MODELO FINAL
# ================================================================================

print("="*80)
print("PASO 6: ENTRENANDO MODELO FINAL")
print("="*80)
print()

# Scale all data
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

# Class balance
ratio = (y_binary == 0).sum() / (y_binary == 1).sum()

# Train final model
final_model = XGBClassifier(
    n_estimators=150,
    max_depth=4,
    learning_rate=0.05,
    subsample=0.8,
    colsample_bytree=0.8,
    min_child_weight=3,
    gamma=0.1,
    scale_pos_weight=ratio,
    random_state=42,
    verbosity=0
)

final_model.fit(X_scaled, y_binary)

print("✓ Modelo entrenado exitosamente")
print()

# ================================================================================
# PASO 7: GUARDAR RESULTADOS
# ================================================================================

print("="*80)
print("PASO 7: GUARDANDO RESULTADOS")
print("="*80)
print()

# Save model
with open(f'{OUTPUT_DIR}V8_Bearish_Enhanced_model.pkl', 'wb') as f:
    pickle.dump({
        'model': final_model,
        'scaler': scaler,
        'features': feature_cols
    }, f)
print(f"✓ Modelo guardado: {OUTPUT_DIR}V8_Bearish_Enhanced_model.pkl")

# Save feature importance
importance_df = pd.DataFrame({
    'feature': feature_cols,
    'importance': final_model.feature_importances_
}).sort_values('importance', ascending=False)

importance_df.to_csv(f'{OUTPUT_DIR}feature_importance.csv', index=False)
print(f"✓ Feature importance guardado")

# Save metrics
metrics = {
    'timestamp': datetime.now().isoformat(),
    'model_name': 'V8_Bearish_Enhanced',
    'total_features': len(feature_cols),
    'new_features': 7,
    'training_samples': len(X),
    'positive_samples': int((y_binary == 1).sum()),
    'negative_samples': int((y_binary == 0).sum()),
    'fold_results': fold_results,
    'feature_list': feature_cols,
    'top_10_features': importance_df.head(10).to_dict('records')
}

with open(f'{OUTPUT_DIR}training_metrics.json', 'w') as f:
    json.dump(metrics, f, indent=2)
print(f"✓ Métricas guardadas")

print()
print("="*80)
print("✅ V8_BEARISH ENHANCED MODEL TRAINING COMPLETADO")
print("="*80)
print()
print("Top 10 Features por importancia:")
for idx, row in importance_df.head(10).iterrows():
    print(f"  {row['feature']:<35} {row['importance']:.4f}")

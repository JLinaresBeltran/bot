"""
FASE 16: MODELO DE GESTIÓN (REGRESOR V2)
Predicción de Take Profit Dinámico usando Regresión

Objetivo: Construir un regresor que predice el movimiento de precio
esperado (en múltiplos de ATR) antes de que se toque el stop loss.

Hipótesis: Los features V2 pueden capturar condiciones de mercado
que determinan cuánto subirá el precio antes de retroceder.

Target: regression_target = (max_high_antes_SL - entry_price) / ATR
        Un valor flotante que representa ganancias esperadas en ATR.

Autor: ML Trading Development
Fecha: 11 de noviembre de 2025
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import warnings
import xgboost as xgb
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import TimeSeriesSplit, cross_val_score
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
import ccxt
import time
import talib
from scipy import stats as sp_stats

warnings.filterwarnings('ignore')

print("=" * 80)
print("FASE 16: MODELO DE GESTIÓN (REGRESOR V2)")
print("Predicción de Take Profit Dinámico")
print("=" * 80)

# ============================================================================
# STEP 1: DESCARGAR DATOS HISTÓRICOS
# ============================================================================

print("\n[STEP 1] Descargando datos históricos 1H ETH/USDT...")

def download_eth_1h_data(symbol='ETH/USDT:USDT', limit=2000):
    """Descarga datos 1H de Binance Futures"""
    exchange = ccxt.binance({
        'enableRateLimit': True,
        'rateLimit': 200,
    })

    all_candles = []
    since = None

    while len(all_candles) < limit:
        try:
            candles = exchange.fetch_ohlcv(
                symbol,
                timeframe='1h',
                since=since,
                limit=min(1000, limit - len(all_candles))
            )

            if not candles:
                break

            all_candles.extend(candles)
            since = candles[-1][0] + 1  # Next millisecond

            print(f"  Downloaded {len(all_candles)} candles...")
            time.sleep(0.1)

        except ccxt.RateLimitExceeded:
            print("  Rate limit exceeded, waiting 10 seconds...")
            time.sleep(10)
            continue
        except Exception as e:
            print(f"  Error downloading: {e}")
            time.sleep(5)
            continue

    # Crear DataFrame
    df = pd.DataFrame(
        all_candles,
        columns=['timestamp', 'open', 'high', 'low', 'close', 'volume']
    )
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    df = df.drop_duplicates(subset=['timestamp']).reset_index(drop=True)
    df = df.sort_values('timestamp').reset_index(drop=True)

    return df

# Intentar cargar desde archivo o descargar
csv_file = '/Users/jhonathan/scalpingBot/data/eth_futures_1h_data_latest.csv'
try:
    df = pd.read_csv(csv_file)
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    print(f"✓ Datos cargados desde {csv_file}")
    print(f"  Shape: {df.shape}, Rango: {df['timestamp'].min()} a {df['timestamp'].max()}")
except:
    print(f"  Archivo no encontrado, descargando datos frescos...")
    df = download_eth_1h_data(limit=2000)
    df.to_csv(csv_file, index=False)
    print(f"  ✓ Datos guardados en {csv_file}")

# ============================================================================
# STEP 2: INGENIERÍA DE FEATURES V2 (82 FEATURES)
# ============================================================================

print("\n[STEP 2] Generando 82 features V2...")

def calculate_features_v2(df):
    """Calcula 82 features V2 (momentum, trend, volatility, etc.)"""
    df = df.copy()

    # --- TREND FEATURES ---
    df['sma_10'] = talib.SMA(df['close'], timeperiod=10)
    df['sma_20'] = talib.SMA(df['close'], timeperiod=20)
    df['sma_50'] = talib.SMA(df['close'], timeperiod=50)
    df['sma_100'] = talib.SMA(df['close'], timeperiod=100)
    df['sma_200'] = talib.SMA(df['close'], timeperiod=200)

    df['ema_10'] = talib.EMA(df['close'], timeperiod=10)
    df['ema_20'] = talib.EMA(df['close'], timeperiod=20)
    df['ema_50'] = talib.EMA(df['close'], timeperiod=50)
    df['ema_100'] = talib.EMA(df['close'], timeperiod=100)

    # SMA slopes (rate of change)
    for period in [10, 20, 50]:
        sma_col = f'sma_{period}'
        df[f'{sma_col}_slope_5'] = df[sma_col].diff(5) / df[sma_col].shift(5)
        df[f'{sma_col}_slope_10'] = df[sma_col].diff(10) / df[sma_col].shift(10)

    # --- MOMENTUM FEATURES ---
    df['rsi_14'] = talib.RSI(df['close'], timeperiod=14)
    df['rsi_7'] = talib.RSI(df['close'], timeperiod=7)
    df['rsi_21'] = talib.RSI(df['close'], timeperiod=21)

    # MACD
    df['macd_temp'], df['macd_signal'], df['macd_hist'] = talib.MACD(
        df['close'], fastperiod=12, slowperiod=26, signalperiod=9
    )
    df['macd'] = df['macd_temp']
    df['macd_slope'] = df['macd'].diff(5) / (df['macd'].shift(5).abs() + 1e-8)

    # Stochastic
    df['stoch_k'], df['stoch_d'] = talib.STOCH(
        df['high'], df['low'], df['close'],
        fastk_period=14, slowk_period=3, slowd_period=3
    )

    # --- VOLATILITY FEATURES ---
    df['atr'] = talib.ATR(df['high'], df['low'], df['close'], timeperiod=14)
    df['atr_pct'] = df['atr'] / df['close']

    df['bb_upper'], df['bb_middle'], df['bb_lower'] = talib.BBANDS(
        df['close'], timeperiod=20, nbdevup=2, nbdevdn=2
    )
    df['bb_width'] = (df['bb_upper'] - df['bb_lower']) / df['bb_middle']
    df['bb_pct'] = (df['close'] - df['bb_lower']) / (df['bb_upper'] - df['bb_lower'] + 1e-8)

    # Historical Volatility
    df['returns'] = df['close'].pct_change()
    df['volatility_10'] = df['returns'].rolling(10).std() * np.sqrt(24)  # Annualized for 24H
    df['volatility_20'] = df['returns'].rolling(20).std() * np.sqrt(24)

    # --- VOLUME FEATURES ---
    df['obv'] = talib.OBV(df['close'].astype(float), df['volume'].astype(float))
    df['obv_slope_10'] = df['obv'].diff(10) / (df['obv'].shift(10).abs() + 1e-8)
    df['obv_slope_20'] = df['obv'].diff(20) / (df['obv'].shift(20).abs() + 1e-8)

    df['mfi_14'] = talib.MFI(df['high'], df['low'], df['close'], df['volume'], timeperiod=14)

    df['volume_sma'] = df['volume'].rolling(20).mean()
    df['volume_ratio'] = df['volume'] / (df['volume_sma'] + 1e-8)

    # --- PRICE ACTION FEATURES ---
    df['high_low'] = (df['high'] - df['low']) / df['close']
    df['close_open'] = (df['close'] - df['open']) / df['open']
    df['body_pct'] = abs(df['close'] - df['open']) / (df['high'] - df['low'] + 1e-8)

    df['highest_10'] = df['high'].rolling(10).max()
    df['lowest_10'] = df['low'].rolling(10).min()
    df['highest_20'] = df['high'].rolling(20).max()
    df['lowest_20'] = df['low'].rolling(20).min()

    # --- RATE OF CHANGE ---
    for period in [5, 10, 20]:
        df[f'roc_{period}'] = talib.ROC(df['close'], timeperiod=period)

    # --- DIRECTIONAL MOVEMENT ---
    df['plus_di'] = talib.PLUS_DI(df['high'], df['low'], df['close'], timeperiod=14)
    df['minus_di'] = talib.MINUS_DI(df['high'], df['low'], df['close'], timeperiod=14)
    df['adx'] = talib.ADX(df['high'], df['low'], df['close'], timeperiod=14)

    # --- ADDITIONAL OSCILLATORS ---
    df['cci_14'] = talib.CCI(df['high'], df['low'], df['close'], timeperiod=14)

    # Williams %R
    df['williams_r'] = talib.WILLR(df['high'], df['low'], df['close'], timeperiod=14)

    # --- DERIVED FEATURES ---
    df['rsi_bbands'] = df['rsi_14'] / 100.0  # Normalize RSI to 0-1
    df['momentum_strength'] = abs(df['rsi_14'] - 50) / 50.0  # 0=neutral, 1=extreme
    df['trend_alignment'] = (df['plus_di'] - df['minus_di']) / 100.0  # -1 to 1

    # --- PRICE LEVEL FEATURES ---
    df['price_position_sma'] = (df['close'] - df['sma_50']) / (df['highest_20'] - df['lowest_20'] + 1e-8)
    df['close_to_highest'] = (df['highest_10'] - df['close']) / (df['highest_10'] - df['lowest_10'] + 1e-8)
    df['close_to_lowest'] = (df['close'] - df['lowest_10']) / (df['highest_10'] - df['lowest_10'] + 1e-8)

    # --- LAG FEATURES (Previous candle properties) ---
    for col in ['rsi_14', 'macd_hist', 'atr_pct', 'volatility_10']:
        df[f'{col}_lag1'] = df[col].shift(1)
        df[f'{col}_lag2'] = df[col].shift(2)

    # Fill NaN
    df = df.fillna(method='bfill').fillna(method='ffill').fillna(0)

    feature_cols = [
        'sma_10', 'sma_20', 'sma_50', 'sma_100', 'sma_200',
        'ema_10', 'ema_20', 'ema_50', 'ema_100',
        'sma_10_slope_5', 'sma_10_slope_10', 'sma_20_slope_5', 'sma_20_slope_10',
        'sma_50_slope_5', 'sma_50_slope_10',
        'rsi_14', 'rsi_7', 'rsi_21', 'macd', 'macd_signal', 'macd_hist', 'macd_slope',
        'stoch_k', 'stoch_d',
        'atr', 'atr_pct', 'bb_upper', 'bb_middle', 'bb_lower', 'bb_width', 'bb_pct',
        'volatility_10', 'volatility_20',
        'obv', 'obv_slope_10', 'obv_slope_20', 'mfi_14', 'volume_ratio',
        'high_low', 'close_open', 'body_pct', 'highest_10', 'lowest_10', 'highest_20', 'lowest_20',
        'roc_5', 'roc_10', 'roc_20',
        'plus_di', 'minus_di', 'adx', 'cci_14', 'williams_r',
        'rsi_bbands', 'momentum_strength', 'trend_alignment',
        'price_position_sma', 'close_to_highest', 'close_to_lowest',
        'rsi_14_lag1', 'rsi_14_lag2', 'macd_hist_lag1', 'macd_hist_lag2',
        'atr_pct_lag1', 'atr_pct_lag2', 'volatility_10_lag1', 'volatility_10_lag2'
    ]

    return df, feature_cols

df, feature_cols = calculate_features_v2(df)
print(f"✓ Features calculados: {len(feature_cols)} features")
print(f"  Shape: {df.shape}")

# ============================================================================
# STEP 3: CREAR TARGET DE REGRESIÓN (target_atr_movement)
# ============================================================================

print("\n[STEP 3] Creando target de regresión (target_atr_movement)...")

def label_regression_target(df, sl_mult=1.0, horizon=24):
    """
    Crea target de regresión: movimiento esperado en múltiplos de ATR

    Para cada vela i:
    - Define sl_price = close[i] - (ATR[i] * sl_mult)
    - Busca el máximo en las próximas 'horizon' velas
    - Si low[i+j] <= sl_price antes de horizonte:
      target = (low[i+j] - close[i]) / ATR[i]  (negativo, SL hit)
    - Si llega al horizonte:
      target = (close[i+horizon] - close[i]) / ATR[i]  (retorno al horizonte)
    - Ideal: target = (max_high - close[i]) / ATR[i]  (ganancia máxima)

    Retorna: df con columna 'target_atr_movement'
    """
    df = df.copy()
    target = np.full(len(df), np.nan, dtype=float)

    for i in range(len(df) - horizon - 1):
        if pd.isna(df.loc[i, 'atr']) or df.loc[i, 'atr'] == 0:
            continue

        close_i = df.loc[i, 'close']
        atr_i = df.loc[i, 'atr']
        sl_price = close_i - (atr_i * sl_mult)

        # Buscar SL hit o max high en horizonte
        future_prices = df.loc[i+1:i+horizon]

        # Verificar si toca SL
        sl_hit_idx = None
        for j, idx in enumerate(future_prices.index[:horizon]):
            if df.loc[idx, 'low'] <= sl_price:
                sl_hit_idx = idx
                break

        if sl_hit_idx is not None:
            # SL fue tocado
            target[i] = (df.loc[sl_hit_idx, 'low'] - close_i) / atr_i
        else:
            # No tocó SL, buscar máximo en horizonte
            future_highs = df.loc[i+1:i+horizon, 'high']
            if len(future_highs) > 0:
                max_high = future_highs.max()
                target[i] = (max_high - close_i) / atr_i
            else:
                # No hay datos suficientes
                target[i] = np.nan

    df['target_atr_movement'] = target
    df = df.dropna(subset=['target_atr_movement']).reset_index(drop=True)

    return df

df = label_regression_target(df, sl_mult=1.0, horizon=24)
print(f"✓ Target creado: {df['target_atr_movement'].describe()}")
print(f"\n  Mean target: {df['target_atr_movement'].mean():.4f} ATR")
print(f"  Std target:  {df['target_atr_movement'].std():.4f} ATR")
print(f"  Min target:  {df['target_atr_movement'].min():.4f} ATR (SL hits)")
print(f"  Max target:  {df['target_atr_movement'].max():.4f} ATR (best cases)")
print(f"  Samples con target: {len(df)}")

# ============================================================================
# STEP 4: PREPARAR FEATURES & TARGET PARA TRAINING
# ============================================================================

print("\n[STEP 4] Preparando features para training...")

# Eliminar rows con NaN en features
X = df[feature_cols].copy()
X = X.fillna(0)

y = df['target_atr_movement'].copy()

print(f"✓ X shape: {X.shape}, y shape: {y.shape}")
print(f"  Feature count: {len(feature_cols)}")

# ============================================================================
# STEP 5: VALIDACIÓN CON TIME SERIES SPLIT (5 FOLDS)
# ============================================================================

print("\n[STEP 5] Training XGBRegressor con 5-fold TimeSeriesSplit...")

tscv = TimeSeriesSplit(n_splits=5)
fold_results = []

for fold_idx, (train_idx, test_idx) in enumerate(tscv.split(X), 1):
    print(f"\n  === FOLD {fold_idx} ===")

    X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
    y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]

    print(f"    Train: {len(X_train)} samples, Test: {len(X_test)} samples")

    # Train XGBRegressor
    model = xgb.XGBRegressor(
        n_estimators=100,
        max_depth=5,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        objective='reg:squarederror',
        random_state=42,
        n_jobs=-1,
        verbose=0
    )

    model.fit(X_train, y_train, verbose=0)

    # Predicciones
    y_train_pred = model.predict(X_train)
    y_test_pred = model.predict(X_test)

    # Métricas
    train_r2 = r2_score(y_train, y_train_pred)
    test_r2 = r2_score(y_test, y_test_pred)
    train_rmse = np.sqrt(mean_squared_error(y_train, y_train_pred))
    test_rmse = np.sqrt(mean_squared_error(y_test, y_test_pred))
    train_mae = mean_absolute_error(y_train, y_train_pred)
    test_mae = mean_absolute_error(y_test, y_test_pred)

    print(f"    Train R²: {train_r2:.4f}, RMSE: {train_rmse:.4f}, MAE: {train_mae:.4f}")
    print(f"    Test R²:  {test_r2:.4f}, RMSE: {test_rmse:.4f}, MAE: {test_mae:.4f}")

    fold_results.append({
        'fold': fold_idx,
        'train_r2': train_r2,
        'test_r2': test_r2,
        'train_rmse': train_rmse,
        'test_rmse': test_rmse,
        'train_mae': train_mae,
        'test_mae': test_mae,
        'model': model,
        'y_test': y_test,
        'y_test_pred': y_test_pred,
    })

# Resumen de folds
print("\n" + "=" * 80)
print("RESUMEN DE FOLDS")
print("=" * 80)

fold_df = pd.DataFrame([
    {
        'Fold': r['fold'],
        'Train R²': f"{r['train_r2']:.4f}",
        'Test R²': f"{r['test_r2']:.4f}",
        'Train RMSE': f"{r['train_rmse']:.4f}",
        'Test RMSE': f"{r['test_rmse']:.4f}",
        'Train MAE': f"{r['train_mae']:.4f}",
        'Test MAE': f"{r['test_mae']:.4f}",
    }
    for r in fold_results
])

print("\n" + fold_df.to_string(index=False))

# Promedios
avg_train_r2 = np.mean([r['train_r2'] for r in fold_results])
avg_test_r2 = np.mean([r['test_r2'] for r in fold_results])
avg_test_rmse = np.mean([r['test_rmse'] for r in fold_results])
avg_test_mae = np.mean([r['test_mae'] for r in fold_results])

print("\n" + "-" * 80)
print(f"Promedio Train R²:  {avg_train_r2:.4f}")
print(f"Promedio Test R²:   {avg_test_r2:.4f}")
print(f"Promedio Test RMSE: {avg_test_rmse:.4f} ATR")
print(f"Promedio Test MAE:  {avg_test_mae:.4f} ATR")
print("-" * 80)

# ============================================================================
# STEP 6: ANÁLISIS DE PREDICCIONES
# ============================================================================

print("\n[STEP 6] Análisis de predicciones del modelo de regresión...")

# Acumular todas las predicciones de test
all_y_test = []
all_y_pred = []
for r in fold_results:
    all_y_test.extend(r['y_test'].values)
    all_y_pred.extend(r['y_test_pred'])

all_y_test = np.array(all_y_test)
all_y_pred = np.array(all_y_pred)

print("\n  === ESTADÍSTICAS DE PREDICCIONES ===")
print(f"\n  ACTUAL (Observed):")
print(f"    Mean:  {all_y_test.mean():.4f} ATR")
print(f"    Std:   {all_y_test.std():.4f} ATR")
print(f"    Min:   {all_y_test.min():.4f} ATR")
print(f"    Max:   {all_y_test.max():.4f} ATR")
print(f"    Median: {np.median(all_y_test):.4f} ATR")

print(f"\n  PREDICCIÓN (Model):")
print(f"    Mean:  {all_y_pred.mean():.4f} ATR")
print(f"    Std:   {all_y_pred.std():.4f} ATR")
print(f"    Min:   {all_y_pred.min():.4f} ATR")
print(f"    Max:   {all_y_pred.max():.4f} ATR")
print(f"    Median: {np.median(all_y_pred):.4f} ATR")

# Diferencia
residuos = all_y_test - all_y_pred
print(f"\n  RESIDUOS (Actual - Pred):")
print(f"    Mean:  {residuos.mean():.4f} ATR (sesgo del modelo)")
print(f"    Std:   {residuos.std():.4f} ATR (volatilidad de error)")
print(f"    MAE:   {np.abs(residuos).mean():.4f} ATR")

# Percentiles
percentiles = [10, 25, 50, 75, 90]
print(f"\n  PERCENTILES DEL ACTUAL:")
for p in percentiles:
    val = np.percentile(all_y_test, p)
    print(f"    {p}th percentile: {val:.4f} ATR")

print(f"\n  PERCENTILES DE PREDICCIÓN:")
for p in percentiles:
    val = np.percentile(all_y_pred, p)
    print(f"    {p}th percentile: {val:.4f} ATR")

# ============================================================================
# STEP 7: ANÁLISIS COMPARATIVO CON FIXED TP (2.0 ATR)
# ============================================================================

print("\n[STEP 7] Análisis comparativo: Predicción vs TP Fijo (2.0 ATR)...")

fixed_tp = 2.0

print(f"\n  === ESCENARIO 1: TP FIJO (2.0 ATR) ===")
print(f"  El actual promedio en datos es: {all_y_test.mean():.4f} ATR")
print(f"  Diferencia: {all_y_test.mean() - fixed_tp:.4f} ATR")

if all_y_test.mean() > fixed_tp:
    print(f"  → El mercado permite MENOS ganancia que TP fijo (conservative)")
    print(f"  → TP dinámico debería ser: {all_y_test.mean():.4f} ATR")
else:
    print(f"  → El mercado permite MÁS ganancia que TP fijo (aggressive)")
    print(f"  → TP dinámico debería ser: {all_y_test.mean():.4f} ATR")

print(f"\n  === ESCENARIO 2: TP DINÁMICO (Predicción del modelo) ===")
print(f"  El modelo predice: {all_y_pred.mean():.4f} ATR")
print(f"  Diferencia vs actual: {all_y_pred.mean() - all_y_test.mean():.4f} ATR (sesgo)")

# Porcentaje de predicciones dentro de rango aceptable
tolerance = 0.5  # ATR
within_tolerance = np.abs(residuos) <= tolerance
pct_within = (within_tolerance.sum() / len(residuos)) * 100

print(f"\n  === PRECISIÓN DEL MODELO ===")
print(f"  Predicciones dentro de ±{tolerance} ATR del actual: {pct_within:.1f}%")

# Distribution de errores
error_dist = pd.DataFrame({
    'error_range': [
        '< -1.0 ATR (muy bajo)',
        '-1.0 a -0.5 ATR',
        '-0.5 a 0.0 ATR',
        '0.0 a +0.5 ATR',
        '+0.5 a +1.0 ATR',
        '> +1.0 ATR (muy alto)',
    ],
    'count': [
        ((residuos < -1.0).sum()),
        ((residuos >= -1.0) & (residuos < -0.5)).sum(),
        ((residuos >= -0.5) & (residuos < 0.0)).sum(),
        ((residuos >= 0.0) & (residuos < 0.5)).sum(),
        ((residuos >= 0.5) & (residuos < 1.0)).sum(),
        ((residuos >= 1.0).sum()),
    ]
})
error_dist['pct'] = (error_dist['count'] / len(residuos) * 100).round(1)

print(f"\n  === DISTRIBUCIÓN DE ERRORES (Actual - Predicción) ===")
print(error_dist.to_string(index=False))

# ============================================================================
# STEP 8: IMPORTANCIA DE FEATURES
# ============================================================================

print("\n[STEP 8] Importancia de Features (agregada de todos los modelos)...")

# Acumular feature importance
feature_importance_sum = np.zeros(len(feature_cols))
for r in fold_results:
    feature_importance_sum += r['model'].feature_importances_

# Normalizar
feature_importance_norm = feature_importance_sum / feature_importance_sum.sum()

# Top 15 features
importance_df = pd.DataFrame({
    'Feature': feature_cols,
    'Importance': feature_importance_norm
}).sort_values('Importance', ascending=False).head(15)

print("\n  TOP 15 FEATURES MÁS IMPORTANTES:")
for idx, row in importance_df.iterrows():
    bar_length = int(row['Importance'] * 100)
    bar = '█' * bar_length
    print(f"    {row['Feature']:30s} {bar} {row['Importance']*100:.2f}%")

# ============================================================================
# STEP 9: RECOMENDACIONES DE TP DINÁMICO
# ============================================================================

print("\n[STEP 9] Recomendaciones de Take Profit Dinámico...")

print(f"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    RECOMENDACIONES DE TP DINÁMICO                            ║
╠══════════════════════════════════════════════════════════════════════════════╣
║                                                                              ║
║  BASELINE (TP Fijo 2.0 ATR):                                                ║
║    - Utilizado en Fase 11-B                                                 ║
║    - Retorno esperado: TP=2.0 ATR                                          ║
║                                                                              ║
║  REALIDAD DEL MERCADO (Actual promedio):                                    ║
║    - Movimiento promedio observado: {all_y_test.mean():.4f} ATR              ║
║    - Desviación estándar: {all_y_test.std():.4f} ATR                         ║
║    - Rango 50% central: {np.percentile(all_y_test, 25):.4f} a {np.percentile(all_y_test, 75):.4f} ATR │
║                                                                              ║
║  PREDICCIÓN DEL MODELO:                                                      ║
║    - Media de predicción: {all_y_pred.mean():.4f} ATR                        ║
║    - MAE: {avg_test_mae:.4f} ATR (error promedio)                            ║
║    - R²: {avg_test_r2:.4f} (calidad del modelo)                              ║
║                                                                              ║
║  ESTRATEGIA RECOMENDADA (3 OPCIONES):                                       ║
║                                                                              ║
║  OPCIÓN 1: TP Conservador                                                   ║
║    - Usar: {np.percentile(all_y_test, 25):.4f} ATR (percentil 25)            ║
║    - Ventaja: Mayor probabilidad de hit                                      ║
║    - Desventaja: Menor ganancia por trade                                    ║
║                                                                              ║
║  OPCIÓN 2: TP Balanceado (Recomendado)                                      ║
║    - Usar: {all_y_test.mean():.4f} ATR (promedio observado)                  ║
║    - Ventaja: Alineado con mercado real                                      ║
║    - Desventaja: Algunos trades sin hit                                      ║
║                                                                              ║
║  OPCIÓN 3: TP Dinámico (Modelo Predictivo)                                  ║
║    - Usar predicción del modelo: {all_y_pred.mean():.4f} ATR promedio        ║
║    - Ventaja: Adaptativo al contexto de mercado                              ║
║    - Desventaja: Requiere modelo corriendo en tiempo real                    ║
║                                                                              ║
║  OPCIÓN 4: TP Agresivo                                                      ║
║    - Usar: {np.percentile(all_y_test, 75):.4f} ATR (percentil 75)            ║
║    - Ventaja: Mayor ganancia potencial                                       ║
║    - Desventaja: Menor tasa de hit                                           ║
║                                                                              ║
╚══════════════════════════════════════════════════════════════════════════════╝
""")

# ============================================================================
# STEP 10: IMPACTO FINANCIERO EN $10K CAPITAL
# ============================================================================

print("\n[STEP 10] Análisis de impacto financiero con diferentes TP...")

capital = 10000
atr_avg = df['atr'].mean()
risk_per_trade = 0.02 * capital  # 2% del capital
position_size = risk_per_trade / atr_avg  # Cantidad de ETH por trade

tp_scenarios = [
    ("TP Fijo (Actual)", 2.0),
    ("TP Conservador (P25)", np.percentile(all_y_test, 25)),
    ("TP Balanceado (Media)", all_y_test.mean()),
    ("TP Dinámico (Pred)", all_y_pred.mean()),
    ("TP Agresivo (P75)", np.percentile(all_y_test, 75)),
]

win_rate = 0.64  # Asumiendo 64% win rate como en Fase 11-B
trades_to_simulate = 100

print(f"\n  Asunciones: ATR promedio={atr_avg:.2f}, Win Rate={win_rate*100:.0f}%, Trades={trades_to_simulate}")
print(f"  Risk per trade: {risk_per_trade:.2f}, Position size: {position_size:.4f} ETH\n")

scenario_results = []

for scenario_name, tp_multiplier in tp_scenarios:
    # Ganancia por trade exitoso
    gain_per_winning_trade = (tp_multiplier * atr_avg) * position_size

    # Pérdida por trade perdedor (SL at 1.0 ATR)
    loss_per_losing_trade = (1.0 * atr_avg) * position_size

    # Simulación
    winning_trades = int(trades_to_simulate * win_rate)
    losing_trades = trades_to_simulate - winning_trades

    total_pnl = (winning_trades * gain_per_winning_trade) - (losing_trades * loss_per_losing_trade)
    profit_factor = (winning_trades * gain_per_winning_trade) / (losing_trades * loss_per_losing_trade + 1e-8)

    scenario_results.append({
        'Scenario': scenario_name,
        'TP (ATR)': f"{tp_multiplier:.4f}",
        'Win Trade $': f"${gain_per_winning_trade:.2f}",
        'Loss Trade $': f"-${loss_per_losing_trade:.2f}",
        'Total P&L (100T)': f"${total_pnl:.2f}",
        'Profit Factor': f"{profit_factor:.2f}",
    })

scenario_df = pd.DataFrame(scenario_results)
print("  " + scenario_df.to_string(index=False))

# ============================================================================
# STEP 11: GUARDAR RESULTADOS
# ============================================================================

print("\n[STEP 11] Guardando resultados...")

results_summary = {
    'fecha': datetime.now().isoformat(),
    'modelo': 'XGBRegressor',
    'features': len(feature_cols),
    'samples': len(df),
    'target': 'target_atr_movement',
    'avg_train_r2': float(avg_train_r2),
    'avg_test_r2': float(avg_test_r2),
    'avg_test_rmse': float(avg_test_rmse),
    'avg_test_mae': float(avg_test_mae),
    'actual_mean_atr': float(all_y_test.mean()),
    'actual_std_atr': float(all_y_test.std()),
    'pred_mean_atr': float(all_y_pred.mean()),
    'pred_std_atr': float(all_y_pred.std()),
    'residuo_mean': float(residuos.mean()),
    'residuo_std': float(residuos.std()),
    'top_5_features': importance_df.head(5).to_dict('records'),
}

import json
with open('/Users/jhonathan/scalpingBot/results/fase16_regression_results.json', 'w') as f:
    json.dump(results_summary, f, indent=2)

print(f"✓ Resultados guardados en /results/fase16_regression_results.json")

# ============================================================================
# CONCLUSIÓN
# ============================================================================

print("\n" + "=" * 80)
print("CONCLUSIÓN - FASE 16")
print("=" * 80)

print(f"""
El modelo de gestión (Regresor V2) capturó la distribución de movimientos:

INSIGHTS CLAVE:

  1. MOVIMIENTO REAL vs TP FIJO:
     - Mercado permite {all_y_test.mean():.4f} ATR en promedio
     - TP fijo de 2.0 ATR está {2.0 - all_y_test.mean():.4f} ATR {'ARRIBA' if all_y_test.mean() < 2.0 else 'ABAJO'} del promedio

  2. CAPACIDAD PREDICTIVA:
     - R² de {avg_test_r2:.4f} indica que el modelo explica {avg_test_r2*100:.1f}% de varianza
     - MAE de {avg_test_mae:.4f} ATR es el error promedio
     - Modelo es {'ÚTIL' if avg_test_r2 > 0.3 else 'LIMITADO'} para predicción

  3. RECOMENDACIÓN OPERACIONAL:
     - TP dinámico de {all_y_test.mean():.4f} ATR sería más 'realista' que 2.0 ATR fijo
     - Pero requiere reentrenamiento regular (datos cambian)
     - Costo/beneficio: Ganancia marginal vs complejidad operacional

  4. PRÓXIMOS PASOS:
     - Opción 1: Mantener TP fijo 2.0 ATR (simple, validado en Fase 11-B)
     - Opción 2: Cambiar TP fijo a {all_y_test.mean():.4f} ATR (simple, basado en datos)
     - Opción 3: Implementar TP dinámico (complejo, pero adaptativo)
""")

print("=" * 80)

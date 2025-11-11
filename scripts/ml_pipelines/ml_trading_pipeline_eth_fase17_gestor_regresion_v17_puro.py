"""
FASE 17: MODELO DE GESTIÓN (REGRESOR V17-PURO)
Predicción de Take Profit Dinámico usando Features Curado

Objetivo: Probar hipótesis de que Regresor de Fase 16 falló por
contaminación de 82 features V2. Usar solo 10 features curado V17.

Hipótesis: Features específicamente diseñadas para magnitud de movimiento
(volatilidad, distribución, momentum extremo) PUEDEN predecir
target_atr_movement mejor que 82 features genéricos.

Target: Idéntico a Fase 16
  regression_target = (max_high_antes_SL - entry_price) / ATR
  Un valor flotante que representa ganancias esperadas en ATR.

Features V17-Puro (10 features):
  1. ATR_14 (volatilidad absoluta)
  2. RSI_14 (momentum general)
  3. BBands_bandwidth (amplitud de volatilidad)
  4. BBands_percent (posición relativa en bandas)
  5. MACD_hist (momentum histórico)
  6. MFI_14 (flujo de dinero)
  7. CCI_14 (canal commodity)
  8. ADX_14 (fuerza de tendencia)
  9. ATR_5 (volatilidad corta)
  10. RSI_7 (momentum corta)

Comparación:
  Fase 16 (V2 - 67 features): Train R² 0.96, Test R² -2.42, MAE 3.84 ATR
  Fase 17 (V17 - 10 features): ? (prueba de hipótesis)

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

warnings.filterwarnings('ignore')

print("=" * 80)
print("FASE 17: MODELO DE GESTIÓN (REGRESOR V17-PURO)")
print("Features Curado para Predicción de Magnitud de Movimiento")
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
            since = candles[-1][0] + 1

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
# STEP 2: INGENIERÍA DE FEATURES V17-PURO (10 FEATURES)
# ============================================================================

print("\n[STEP 2] Generando 10 features V17-Puro (curado para magnitud)...")

def calculate_features_v17_puro(df):
    """
    Calcula 10 features V17-Puro específicamente diseñados para
    predecir magnitud de movimiento (target_atr_movement)

    Criterio de Selección:
    - Features que capturan volatilidad (ATR, BBands)
    - Features que capturan momentum extremo (RSI, MACD)
    - Features que capturan presión de compra/venta (MFI, CCI)
    - Features que capturan fuerza de tendencia (ADX)
    - Versiones short-term para capturar micro-volatilidad
    """
    df = df.copy()

    # 1. ATR_14 (volatilidad general de 14 períodos)
    df['ATR_14'] = talib.ATR(df['high'], df['low'], df['close'], timeperiod=14)

    # 2. RSI_14 (momentum general de 14 períodos)
    df['RSI_14'] = talib.RSI(df['close'], timeperiod=14)

    # 3. BBands_bandwidth (ancho de Bollinger Bands como % del precio medio)
    bb_upper, bb_middle, bb_lower = talib.BBANDS(
        df['close'], timeperiod=20, nbdevup=2, nbdevdn=2
    )
    df['BBands_bandwidth'] = ((bb_upper - bb_lower) / (bb_middle + 1e-8)) * 100

    # 4. BBands_percent (posición % dentro de Bollinger Bands)
    df['BBands_percent'] = ((df['close'] - bb_lower) /
                             ((bb_upper - bb_lower) + 1e-8))

    # 5. MACD_hist (histogram del MACD, momentum histórico)
    macd_temp, macd_signal, macd_hist = talib.MACD(
        df['close'], fastperiod=12, slowperiod=26, signalperiod=9
    )
    df['MACD_hist'] = macd_hist

    # 6. MFI_14 (Money Flow Index, presión compra/venta)
    df['MFI_14'] = talib.MFI(df['high'], df['low'], df['close'],
                              df['volume'], timeperiod=14)

    # 7. CCI_14 (Commodity Channel Index)
    df['CCI_14'] = talib.CCI(df['high'], df['low'], df['close'], timeperiod=14)

    # 8. ADX_14 (Average Directional Index, fuerza de tendencia)
    df['ADX_14'] = talib.ADX(df['high'], df['low'], df['close'], timeperiod=14)

    # 9. ATR_5 (volatilidad corta de 5 períodos)
    df['ATR_5'] = talib.ATR(df['high'], df['low'], df['close'], timeperiod=5)

    # 10. RSI_7 (momentum corta de 7 períodos)
    df['RSI_7'] = talib.RSI(df['close'], timeperiod=7)

    # Fill NaN
    df = df.fillna(method='bfill').fillna(method='ffill').fillna(0)

    feature_cols = [
        'ATR_14', 'RSI_14', 'BBands_bandwidth', 'BBands_percent',
        'MACD_hist', 'MFI_14', 'CCI_14', 'ADX_14', 'ATR_5', 'RSI_7'
    ]

    return df, feature_cols

df, feature_cols = calculate_features_v17_puro(df)
print(f"✓ Features V17-Puro calculados: {len(feature_cols)} features")
print(f"  Features: {', '.join(feature_cols)}")
print(f"  Shape: {df.shape}")

# ============================================================================
# STEP 3: CREAR TARGET DE REGRESIÓN (IDÉNTICO A FASE 16)
# ============================================================================

print("\n[STEP 3] Creando target de regresión (target_atr_movement)...")

def label_regression_target(df, sl_mult=1.0, horizon=24):
    """
    Idéntico a Fase 16: Crea target de regresión para movimiento esperado

    Para cada vela i:
    - Define sl_price = close[i] - (ATR[i] * sl_mult)
    - Busca el máximo en las próximas 'horizon' velas
    - Si low[i+j] <= sl_price: target = (low[i+j] - close[i]) / ATR[i]
    - Si llega al horizonte: target = (max_high - close[i]) / ATR[i]
    """
    df = df.copy()
    target = np.full(len(df), np.nan, dtype=float)

    for i in range(len(df) - horizon - 1):
        if pd.isna(df.loc[i, 'ATR_14']) or df.loc[i, 'ATR_14'] == 0:
            continue

        close_i = df.loc[i, 'close']
        atr_i = df.loc[i, 'ATR_14']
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
                target[i] = np.nan

    df['target_atr_movement'] = target
    df = df.dropna(subset=['target_atr_movement']).reset_index(drop=True)

    return df

df = label_regression_target(df, sl_mult=1.0, horizon=24)
print(f"✓ Target creado: {df['target_atr_movement'].describe()}")
print(f"\n  Mean target: {df['target_atr_movement'].mean():.4f} ATR")
print(f"  Std target:  {df['target_atr_movement'].std():.4f} ATR")
print(f"  Min target:  {df['target_atr_movement'].min():.4f} ATR")
print(f"  Max target:  {df['target_atr_movement'].max():.4f} ATR")
print(f"  Samples con target: {len(df)}")

# ============================================================================
# STEP 4: PREPARAR FEATURES & TARGET PARA TRAINING
# ============================================================================

print("\n[STEP 4] Preparando features V17-Puro para training...")

# Eliminar rows con NaN en features
X = df[feature_cols].copy()
X = X.fillna(0)

y = df['target_atr_movement'].copy()

print(f"✓ X shape: {X.shape}, y shape: {y.shape}")
print(f"  Feature count: {len(feature_cols)}")
print(f"  Feature statistics:")
for col in feature_cols:
    print(f"    {col:20s} Mean: {X[col].mean():8.2f}, Std: {X[col].std():8.2f}")

# ============================================================================
# STEP 5: VALIDACIÓN CON TIME SERIES SPLIT (5 FOLDS)
# ============================================================================

print("\n[STEP 5] Training XGBRegressor V17-Puro con 5-fold TimeSeriesSplit...")

tscv = TimeSeriesSplit(n_splits=5)
fold_results = []

for fold_idx, (train_idx, test_idx) in enumerate(tscv.split(X), 1):
    print(f"\n  === FOLD {fold_idx} ===")

    X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
    y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]

    print(f"    Train: {len(X_train)} samples, Test: {len(X_test)} samples")

    # Train XGBRegressor con parámetros más simples (menos overfitting)
    model = xgb.XGBRegressor(
        n_estimators=100,
        max_depth=3,  # Reducido de 5 a 3 (menos overfitting)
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
print("RESUMEN DE FOLDS - FASE 17 V17-PURO")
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
# STEP 6: COMPARATIVA FASE 16 vs FASE 17
# ============================================================================

print("\n[STEP 6] Comparativa: Fase 16 (V2) vs Fase 17 (V17-Puro)...")

print(f"""
╔══════════════════════════════════════════════════════════════════════════════╗
║              COMPARATIVA FASE 16 (V2) vs FASE 17 (V17-PURO)                 ║
╠══════════════════════════════════════════════════════════════════════════════╣
║                                                                              ║
║  MÉTRICA              │ FASE 16 (V2 67F) │ FASE 17 (V17 10F) │ Mejora        ║
║  ─────────────────────┼──────────────────┼──────────────────┼────────────── ║
║  Train R²             │    0.9598        │    {avg_train_r2:6.4f}         │ {avg_train_r2 - 0.9598:+6.4f}     ║
║  Test R²              │   -2.4223        │    {avg_test_r2:6.4f}         │ {avg_test_r2 - (-2.4223):+6.4f}   ║
║  Test MAE             │    3.8354 ATR    │    {avg_test_mae:6.4f} ATR    │ {avg_test_mae - 3.8354:+6.4f}     ║
║  Test RMSE            │    4.6337 ATR    │    {avg_test_rmse:6.4f} ATR    │ {avg_test_rmse - 4.6337:+6.4f}    ║
║  Features             │    67             │    10              │ -57 (85%)     ║
║  Overfitting Gap      │    3.38           │    {avg_train_r2 - avg_test_r2:6.4f}         │ {(avg_train_r2 - avg_test_r2) - 3.38:+6.4f}    ║
║                       │                  │                  │               ║
║  VIABILIDAD           │   ❌ Inutilizable │   ? (Evaluar)    │ ?             ║
║                       │                  │                  │               ║
╚══════════════════════════════════════════════════════════════════════════════╝
""")

# ============================================================================
# STEP 7: ANÁLISIS DE PREDICCIONES V17-PURO
# ============================================================================

print("\n[STEP 7] Análisis de predicciones V17-Puro...")

# Acumular todas las predicciones de test
all_y_test = []
all_y_pred = []
for r in fold_results:
    all_y_test.extend(r['y_test'].values)
    all_y_pred.extend(r['y_test_pred'])

all_y_test = np.array(all_y_test)
all_y_pred = np.array(all_y_pred)

print("\n  === ESTADÍSTICAS DE PREDICCIONES V17 ===")
print(f"\n  ACTUAL (Observed):")
print(f"    Mean:  {all_y_test.mean():.4f} ATR")
print(f"    Std:   {all_y_test.std():.4f} ATR")
print(f"    Min:   {all_y_test.min():.4f} ATR")
print(f"    Max:   {all_y_test.max():.4f} ATR")
print(f"    Median: {np.median(all_y_test):.4f} ATR")

print(f"\n  PREDICCIÓN V17 (Model):")
print(f"    Mean:  {all_y_pred.mean():.4f} ATR")
print(f"    Std:   {all_y_pred.std():.4f} ATR")
print(f"    Min:   {all_y_pred.min():.4f} ATR")
print(f"    Max:   {all_y_pred.max():.4f} ATR")
print(f"    Median: {np.median(all_y_pred):.4f} ATR")

# Diferencia
residuos = all_y_test - all_y_pred
print(f"\n  RESIDUOS V17 (Actual - Pred):")
print(f"    Mean:  {residuos.mean():.4f} ATR (sesgo del modelo)")
print(f"    Std:   {residuos.std():.4f} ATR (volatilidad de error)")
print(f"    MAE:   {np.abs(residuos).mean():.4f} ATR")

# Comparación de sesgo
print(f"\n  === COMPARATIVA DE SESGO ===")
print(f"  Fase 16 sesgo: +2.7887 ATR (predice 2.79 arriba del actual)")
print(f"  Fase 17 sesgo: {residuos.mean():+.4f} ATR")
if residuos.mean() < 2.7887:
    print(f"  → MEJORA: {2.7887 - residuos.mean():.4f} ATR (sesgo reducido)")
else:
    print(f"  → EMPEORA: {residuos.mean() - 2.7887:.4f} ATR (sesgo aumentado)")

# ============================================================================
# STEP 8: IMPORTANCIA DE FEATURES V17
# ============================================================================

print("\n[STEP 8] Importancia de Features V17-Puro...")

# Acumular feature importance
feature_importance_sum = np.zeros(len(feature_cols))
for r in fold_results:
    feature_importance_sum += r['model'].feature_importances_

# Normalizar
feature_importance_norm = feature_importance_sum / feature_importance_sum.sum()

# Todas las features (solo 10)
importance_df = pd.DataFrame({
    'Feature': feature_cols,
    'Importance': feature_importance_norm
}).sort_values('Importance', ascending=False)

print("\n  IMPORTANCIA DE 10 FEATURES V17:")
for idx, row in importance_df.iterrows():
    bar_length = int(row['Importance'] * 100)
    bar = '█' * bar_length
    print(f"    {row['Feature']:20s} {bar} {row['Importance']*100:.2f}%")

print(f"\n  Top 3 features más importantes:")
for idx, (i, row) in enumerate(importance_df.head(3).iterrows(), 1):
    print(f"    {idx}. {row['Feature']:20s} {row['Importance']*100:.2f}%")

# ============================================================================
# STEP 9: EVALUACIÓN DE VIABILIDAD
# ============================================================================

print("\n[STEP 9] Evaluación de viabilidad V17-Puro...")

viability_text = f"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    EVALUACIÓN DE VIABILIDAD V17-PURO                         ║
╠══════════════════════════════════════════════════════════════════════════════╣
║                                                                              ║
║  R² TEST SCORE:                                                              ║
║    Fase 16:  -2.4223 (inutilizable, peor que promedio)                      ║
║    Fase 17:  {avg_test_r2:+7.4f} {'✅ MEJORADO' if avg_test_r2 > -2.4223 else '❌ EMPEORADO'}                        ║
║                                                                              ║
║  MEJORA ABSOLUTA: {avg_test_r2 - (-2.4223):+.4f} R² {'✅' if avg_test_r2 > -2.4223 else '❌'}                             ║
║                                                                              ║
║  MAE (ERROR PROMEDIO):                                                       ║
║    Fase 16:  3.8354 ATR (muy alto)                                           ║
║    Fase 17:  {avg_test_mae:7.4f} ATR {'✅ REDUCIDO' if avg_test_mae < 3.8354 else '❌ AUMENTADO'}                      ║
║                                                                              ║
║  SESGO DEL MODELO:                                                           ║
║    Fase 16:  +2.7887 ATR (optimista)                                         ║
║    Fase 17:  {residuos.mean():+7.4f} ATR {'✅ MEJOR' if abs(residuos.mean()) < abs(2.7887) else '❌ PEOR'}                       ║
║                                                                              ║
║  ANÁLISIS:                                                                   ║
"""

# Evaluación lógica
if avg_test_r2 > -0.5:
    viability_text += f"║    ✅ R² mejoró significativamente (>-0.5)                          ║\n"
elif avg_test_r2 > -2.4223:
    viability_text += f"║    ⚠️  R² mejoró vs Fase 16 pero aún negativo                       ║\n"
else:
    viability_text += f"║    ❌ R² empeoró vs Fase 16                                         ║\n"

if avg_test_mae < 3.0:
    viability_text += f"║    ✅ MAE < 3.0 ATR (razonable para target)                        ║\n"
elif avg_test_mae < 3.8354:
    viability_text += f"║    ⚠️  MAE mejoró vs Fase 16                                        ║\n"
else:
    viability_text += f"║    ❌ MAE empeoró vs Fase 16                                        ║\n"

if abs(residuos.mean()) < 1.0:
    viability_text += f"║    ✅ Sesgo < 1.0 ATR (muy bajo, modelo centrado)                  ║\n"
elif abs(residuos.mean()) < abs(2.7887):
    viability_text += f"║    ⚠️  Sesgo mejorado vs Fase 16                                    ║\n"
else:
    viability_text += f"║    ❌ Sesgo empeorado vs Fase 16                                    ║\n"

if avg_test_r2 > 0.1 and avg_test_mae < 2.0:
    viability_text += f"║                                                                              ║\n"
    viability_text += f"║  RECOMENDACIÓN: ✅ CONSIDERAR USAR V17-PURO PARA TP DINÁMICO               ║\n"
elif avg_test_r2 > -1.0 and avg_test_mae < 3.0:
    viability_text += f"║                                                                              ║\n"
    viability_text += f"║  RECOMENDACIÓN: ⚠️  MARGINAL - MEJORADO VS F16 PERO AÚN LIMITADO            ║\n"
else:
    viability_text += f"║                                                                              ║\n"
    viability_text += f"║  RECOMENDACIÓN: ❌ SIGUE NO SIENDO VIABLE (R² NEGATIVO O MAE ALTO)          ║\n"

viability_text += f"""║                                                                              ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

print(viability_text)

# ============================================================================
# STEP 10: RESUMEN FINAL
# ============================================================================

print("\n[STEP 10] Resumen final...")

summary_stats = {
    'fase': 17,
    'modelo': 'XGBRegressor V17-Puro',
    'features': len(feature_cols),
    'samples': len(df),
    'target': 'target_atr_movement',
    'avg_train_r2': float(avg_train_r2),
    'avg_test_r2': float(avg_test_r2),
    'avg_test_mae': float(avg_test_mae),
    'avg_test_rmse': float(avg_test_rmse),
    'actual_mean': float(all_y_test.mean()),
    'pred_mean': float(all_y_pred.mean()),
    'sesgo': float(residuos.mean()),
    'fecha': datetime.now().isoformat(),
}

import json
with open('/Users/jhonathan/scalpingBot/results/fase17_regression_v17_results.json', 'w') as f:
    json.dump(summary_stats, f, indent=2)

print(f"✓ Resultados guardados en /results/fase17_regression_v17_results.json")

# ============================================================================
# CONCLUSIÓN
# ============================================================================

print("\n" + "=" * 80)
print("CONCLUSIÓN - FASE 17 V17-PURO")
print("=" * 80)

conclusion_text = f"""
HIPÓTESIS TESTEADA:
  "Features V2 (67) contaminan regresor. Features V17-Puro (10)
   específicamente diseñados para magnitud predicen mejor."

RESULTADOS:
  Fase 16 (V2-67F):    Train R² 0.9598 → Test R² -2.4223, MAE 3.84 ATR
  Fase 17 (V17-10F):   Train R² {avg_train_r2:.4f} → Test R² {avg_test_r2:.4f}, MAE {avg_test_mae:.4f} ATR

CAMBIO DE PERFORMANCE:
  R² cambió de -2.4223 a {avg_test_r2:.4f} ({avg_test_r2 - (-2.4223):+.4f})
  MAE cambió de 3.8354 a {avg_test_mae:.4f} ({avg_test_mae - 3.8354:+.4f})
  Sesgo cambió de +2.7887 a {residuos.mean():+.4f} ({residuos.mean() - 2.7887:+.4f})

INTERPRETACIÓN:
"""

if avg_test_r2 > -2.4223:
    conclusion_text += f"  ✅ HIPÓTESIS PARCIALMENTE CONFIRMADA\n"
    conclusion_text += f"     Features V17-Puro generaron MEJORA vs V2\n"
    if avg_test_r2 > 0:
        conclusion_text += f"     R² es ahora POSITIVO - modelo es útil\n"
    elif avg_test_r2 > -1:
        conclusion_text += f"     R² mejoró significativamente pero aún negativo\n"
    else:
        conclusion_text += f"     R² mejoró pero sigue siendo negativo\n"
else:
    conclusion_text += f"  ❌ HIPÓTESIS REFUTADA\n"
    conclusion_text += f"     Features V17-Puro generaron EMPEORA vs V2\n"
    conclusion_text += f"     Contaminación de V2 no era el problema\n"

conclusion_text += f"""
PRÓXIMOS PASOS:
  1. Si R² > 0.1 y MAE < 2.0:
     → USAR V17-Puro para TP dinámico en Fase 11-B
     → Esperado: Aumento de Sharpe vs TP fijo 2.0 ATR

  2. Si -1.0 < R² < 0.1:
     → Mejorado pero aún limitado
     → Podría ser útil con engineering adicional
     → Mantener TP fijo 2.0 ATR como fallback

  3. Si R² < -1.0:
     → Modelo sigue siendo inutilizable
     → Target es fundamentalmente impredecible
     → MANTENER TP FIJO 2.0 ATR SIN CAMBIOS
"""

print(conclusion_text)

print("=" * 80)

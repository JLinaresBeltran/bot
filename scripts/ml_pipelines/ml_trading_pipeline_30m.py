import pandas as pd
import numpy as np
import pandas_ta as ta
import xgboost as xgb
import vectorbt as vbt
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import classification_report
import warnings
warnings.filterwarnings('ignore')

# ============================================================================
# 1. CARGA Y COMBINACIÓN DE DATOS (FUTUROS + SPOT)
# ============================================================================

print("=" * 80)
print("1. CARGANDO Y COMBINANDO DATOS (FUTUROS + SPOT)")
print("=" * 80)
print()

# Archivos de entrada (7 años - 30M - Datos Completos)
futures_file = '/Users/jhonathan/scalpingBot/eth_futures_30m_data_7y.csv'
spot_file = '/Users/jhonathan/scalpingBot/eth_spot_30m_data_7y.csv'

# 1.1 Cargar DataFrames
print("1.1 Cargando archivos CSV...")
df_futures = pd.read_csv(futures_file)

# Intentar cargar Spot, si no existe usar Futuros (para testing preliminar)
try:
    df_spot = pd.read_csv(spot_file)
    print(f"   ✓ Futuros: {len(df_futures)} filas")
    print(f"   ✓ Spot: {len(df_spot)} filas")
    use_spot = True
except FileNotFoundError:
    print(f"   ✓ Futuros: {len(df_futures)} filas")
    print(f"   ⚠ Spot no disponible aún - usando volumen de Futuros para análisis preliminar")
    use_spot = False
print()

# 1.2 Convertir timestamps a datetime e indexar
print("1.2 Procesando índices (timestamps)...")
df_futures['timestamp'] = pd.to_datetime(df_futures['timestamp'], unit='ms')

df_futures = df_futures.set_index('timestamp')

print(f"   ✓ Índices de timestamps creados")
print(f"   Futuros: {df_futures.index[0]} a {df_futures.index[-1]}")

if use_spot:
    df_spot['timestamp'] = pd.to_datetime(df_spot['timestamp'], unit='ms')
    df_spot = df_spot.set_index('timestamp')
    print(f"   Spot:    {df_spot.index[0]} a {df_spot.index[-1]}")
print()

# 1.3 Crear dataset maestro (Precios de Futuros + Volumen de Spot)
print("1.3 Fusionando datasets...")
if use_spot:
    df_spot_volume = df_spot[['volume']].rename(columns={'volume': 'spot_volume'})
    df = df_futures.join(df_spot_volume, how='inner')

    print(f"   ✓ Merge completado (inner join)")
    print(f"   Total de filas después del merge: {len(df)}")
    print()

    # 1.4 Reemplazar volumen de futuros por volumen de spot
    print("1.4 Reemplazando volumen...")
    df['volume'] = df['spot_volume']
    df.drop(columns=['spot_volume'], inplace=True)
else:
    df = df_futures.copy()
    print(f"   ✓ Usando volumen de Futuros (análisis preliminar)")
    print(f"   Total de filas: {len(df)}")
    print()
    print("1.4 Volumen usando datos de Futuros...")

if use_spot:
    print(f"   ✓ Columna 'volume' ahora contiene datos de Spot")
else:
    print(f"   ✓ Columna 'volume' contiene datos de Futuros (análisis preliminar)")
print()

# Renombrar columnas a minúsculas para consistencia con el resto del script
df = df.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Volume'})

print("1.5 Información del Dataset Maestro (Futuros + Spot):")
print(f"   Filas: {len(df)}")
print(f"   Rango de precios (Futuros): ${df['Close'].min():.2f} - ${df['Close'].max():.2f}")
print(f"   Rango de volumen (Spot): {df['Volume'].min():.2f} - {df['Volume'].max():.2f}")
print(f"   Columnas: {list(df.columns)}")
print()

# ============================================================================
# 2. FEATURE ENGINEERING (INDICADORES TÉCNICOS)
# ============================================================================

print("=" * 80)
print("2. FEATURE ENGINEERING - CREANDO INDICADORES")
print("=" * 80)

# RSI (14 periodos)
df['RSI_14'] = ta.rsi(df['Close'], length=14)

# ATR (14 periodos)
df['ATR_14'] = ta.atr(df['High'], df['Low'], df['Close'], length=14)

# MACD (12, 26, 9)
macd_result = ta.macd(df['Close'], fast=12, slow=26, signal=9)
df['MACD_12_26_9'] = macd_result['MACD_12_26_9']
df['MACDh_12_26_9'] = macd_result['MACDh_12_26_9']

# Bandas de Bollinger (20 periodos, 2 std dev)
bb_result = ta.bbands(df['Close'], length=20, std=2)
df['BBL_20_2'] = bb_result[bb_result.columns[0]]  # Lower band
df['BBM_20_2'] = bb_result[bb_result.columns[1]]  # Middle band
df['BBU_20_2'] = bb_result[bb_result.columns[2]]  # Upper band

# Stochastic (14, 3, 3)
stoch_result = ta.stoch(df['High'], df['Low'], df['Close'], k=14, d=3, smooth_k=3)
df['STOCHk_14_3_3'] = stoch_result['STOCHk_14_3_3']
df['STOCHd_14_3_3'] = stoch_result['STOCHd_14_3_3']

# OBV (On-Balance Volume) - INDICADOR CON VOLUMEN
print("   Agregando indicadores de volumen...")
obv_result = ta.obv(df['Close'], df['Volume'])
df['OBV'] = obv_result

# MFI (Money Flow Index) 14 periodos - INDICADOR CON VOLUMEN
mfi_result = ta.mfi(df['High'], df['Low'], df['Close'], df['Volume'], length=14)
df['MFI_14'] = mfi_result

# VWAP (Volume-Weighted Average Price) - INDICADOR CON VOLUMEN
vwap_result = ta.vwap(df['High'], df['Low'], df['Close'], df['Volume'])
df['VWAP'] = vwap_result

# Volume Momentum (Fast EMA - Slow EMA de volumen)
# Alternativa a VOSC que no existe en pandas_ta
vol_fast_ema = ta.ema(df['Volume'], length=5)
vol_slow_ema = ta.ema(df['Volume'], length=20)
df['VOL_MOM'] = vol_fast_ema - vol_slow_ema

print(f"   ✓ OBV agregado")
print(f"   ✓ MFI_14 agregado")
print(f"   ✓ VWAP agregado")
print(f"   ✓ VOL_MOM (Volume Momentum) agregado")

# Rellenar NaN al inicio y eliminar filas restantes
df = df.fillna(method='ffill').dropna()

print(f"Indicadores creados. Filas después de eliminar NaN: {len(df)}")
print(f"Columnas de features: {[col for col in df.columns if col not in ['Open', 'High', 'Low', 'Close', 'Volume']]}")
print()

# ============================================================================
# 3. ETIQUETADO - CLASIFICACIÓN DE DIRECCIÓN CON FILTRO DE RUIDO
# ============================================================================

print("=" * 80)
print("3. ETIQUETADO - CLASIFICACIÓN DE DIRECCIÓN CON FILTRO DE RUIDO")
print("=" * 80)

# Parámetros de etiquetado
HORIZON = 24  # Mirar 24 velas de 30M hacia el futuro (12 horas)
THRESHOLD_MULTIPLIER = 0.2  # 20% del ATR como filtro de ruido

# Calcular threshold dinámico basado en ATR
atr_threshold = df['ATR_14'] * THRESHOLD_MULTIPLIER

# Obtener precio futuro (shift negativo = futuro)
future_price = df['Close'].shift(-HORIZON)

# Lógica de etiquetado: 1 (alcista), -1 (bajista), 0 (ruido)
conditions = [
    (future_price > df['Close'] + atr_threshold),  # Precio sube más que threshold
    (future_price < df['Close'] - atr_threshold)   # Precio baja más que threshold
]
choices = [1, -1]
df['target'] = np.select(conditions, choices, default=0)

# Limpiar NaNs creados por shift
df = df.dropna()

# Estadísticas de etiquetado
label_counts = df['target'].value_counts().sort_index()
total_labels = len(df)
print(f"Labels generados. Distribución:")
for label, count in label_counts.items():
    if label == 1:
        print(f"   1 (Alcista):  {count:6d} ({count/total_labels*100:.2f}%)")
    elif label == -1:
        print(f"  -1 (Bajista):  {count:6d} ({count/total_labels*100:.2f}%)")
    else:
        print(f"   0 (Ruido):    {count:6d} ({count/total_labels*100:.2f}%)")
print()

# ============================================================================
# 4. PREPARACIÓN DEL MODELO (XGBOOST)
# ============================================================================

print("=" * 80)
print("4. PREPARACIÓN DEL MODELO - XGBOOST")
print("=" * 80)

# Filtrar el ruido (target == 0)
df_clean = df[df['target'] != 0].copy()
print(f"Filas después de eliminar ruido (target == 0): {len(df_clean)}")

# Definir features
feature_cols = ['RSI_14', 'ATR_14', 'MACD_12_26_9', 'MACDh_12_26_9',
                'BBL_20_2', 'BBM_20_2', 'BBU_20_2', 'STOCHk_14_3_3', 'STOCHd_14_3_3',
                'OBV', 'MFI_14', 'VWAP', 'VOL_MOM']

X = df_clean[feature_cols].copy()
y_original = df_clean['target'].copy()

# Mapeo de clases para XGBoost: 1 (Alcista) -> 1, -1 (Bajista) -> 0
y = y_original.map({1: 1, -1: 0})

print(f"X shape: {X.shape}")
print(f"y distribution (0=Bajista, 1=Alcista): {y.value_counts().sort_index().to_dict()}")
print()

# ============================================================================
# 5. VALIDACIÓN CRUZADA TEMPORAL (TIME SERIES K-FOLD)
# ============================================================================

print("=" * 80)
print("5. VALIDACIÓN CRUZADA TEMPORAL (TIME SERIES K-FOLD)")
print("=" * 80)
print()

# Configurar TimeSeriesSplit con 5 folds
N_SPLITS = 5
tscv = TimeSeriesSplit(n_splits=N_SPLITS)

# Listas para guardar métricas de cada fold
fold_results = []
fold_accuracies = []
fold_sharpes = []
fold_returns = []

# *** NUEVO: Listas para guardar las predicciones OOS (out-of-sample) ***
all_oos_predictions = []
all_oos_timestamps = []

# Iterar sobre cada fold
for fold_idx, (train_idx, test_idx) in enumerate(tscv.split(X), 1):
    print(f"\n{'='*80}")
    print(f"FOLD {fold_idx}/{N_SPLITS}")
    print(f"{'='*80}")

    # Dividir datos para este fold
    X_train_fold = X.iloc[train_idx]
    X_test_fold = X.iloc[test_idx]
    y_train_fold = y.iloc[train_idx]
    y_test_fold = y.iloc[test_idx]

    print(f"Train: {len(X_train_fold)} muestras | Test: {len(X_test_fold)} muestras")

    # *** MANEJO DEL DESEQUILIBRIO DE CLASES (calculado SOLO en train) ***
    ratio_desequilibrio = (y_train_fold == 0).sum() / (y_train_fold == 1).sum()
    print(f"Ratio desequilibrio en train: {ratio_desequilibrio:.2f}x")

    # Entrenar modelo XGBoost
    model_fold = xgb.XGBClassifier(
        use_label_encoder=False,
        eval_metric='logloss',
        n_estimators=100,
        max_depth=5,
        learning_rate=0.1,
        random_state=42,
        scale_pos_weight=ratio_desequilibrio
    )

    model_fold.fit(X_train_fold, y_train_fold)

    # Evaluar en test fold
    y_pred_fold = model_fold.predict(X_test_fold)
    accuracy = (y_pred_fold == y_test_fold).mean()
    fold_accuracies.append(accuracy)
    print(f"Accuracy en test: {accuracy:.2%}")

    # *** NUEVO: Guardar predicciones OOS (índices del test fold) ***
    test_timestamps = df_clean.index[test_idx]
    all_oos_predictions.extend(y_pred_fold)
    all_oos_timestamps.extend(test_timestamps)

    # Obtener precios para backtesting (del df_clean)
    close_test_fold = df_clean['Close'].iloc[test_idx].values

    # Crear señales basadas en predicciones
    # entries: compra cuando modelo predice 1 (alcista)
    # exits: cierra cuando modelo predice 0 (bajista)
    entries_fold = (y_pred_fold == 1)
    exits_fold = (y_pred_fold == 0)

    # Backtesting con vectorbt para este fold
    try:
        portfolio_fold = vbt.Portfolio.from_signals(
            close=close_test_fold,
            entries=entries_fold,
            exits=exits_fold,
            init_cash=10000,
            freq='30T',
            fees=0.0006  # 0.06% comisión (2x Binance taker)
        )

        stats_fold = portfolio_fold.stats()
        total_return = stats_fold['Total Return [%]'] / 100
        sharpe_ratio = stats_fold['Sharpe Ratio']

        fold_returns.append(total_return)
        fold_sharpes.append(sharpe_ratio)

        print(f"Retorno Total: {stats_fold['Total Return [%]']:.2f}%")
        print(f"Sharpe Ratio: {sharpe_ratio:.4f}")
        print(f"Win Rate: {stats_fold['Win Rate [%]']:.2f}%")
        print(f"Profit Factor: {stats_fold['Profit Factor']:.4f}")

        fold_results.append({
            'fold': fold_idx,
            'accuracy': accuracy,
            'return': total_return,
            'sharpe': sharpe_ratio,
            'win_rate': stats_fold['Win Rate [%]'],
            'profit_factor': stats_fold['Profit Factor'],
            'trades': int(stats_fold['Total Trades']),
            'max_drawdown': stats_fold['Max Drawdown [%]']
        })

    except Exception as e:
        print(f"Error en backtesting fold {fold_idx}: {e}")
        fold_results.append({
            'fold': fold_idx,
            'accuracy': accuracy,
            'return': np.nan,
            'sharpe': np.nan,
            'error': str(e)
        })

# ============================================================================
# *** NUEVO: GUARDAR PREDICCIONES OOS A ARCHIVO CSV ***
# ============================================================================

print(f"\n{'='*80}")
print("GUARDANDO PREDICCIONES OOS (OUT-OF-SAMPLE)")
print(f"{'='*80}\n")

# Crear DataFrame con timestamps y predicciones
oos_df = pd.DataFrame({
    'timestamp': all_oos_timestamps,
    'oos_signal': all_oos_predictions
})

# Convertir timestamps de vuelta a milisegundos para consistencia
oos_df['timestamp_ms'] = oos_df['timestamp'].astype(np.int64) // 10**6

# Guardar a CSV
output_file = '/Users/jhonathan/scalpingBot/oos_signals_30m.csv'
oos_df[['timestamp_ms', 'oos_signal']].to_csv(output_file, index=False)

print(f"✓ Predicciones OOS guardadas: {output_file}")
print(f"  Total de predicciones: {len(oos_df)}")
print(f"  Distribución de señales OOS:")
print(oos_df['oos_signal'].value_counts().to_string())
print()

# ============================================================================
# RESUMEN DE VALIDACIÓN CRUZADA
# ============================================================================

print(f"\n{'='*80}")
print("RESUMEN DE VALIDACIÓN CRUZADA (WALK-FORWARD)")
print(f"{'='*80}\n")

# Crear DataFrame con resultados
results_df = pd.DataFrame(fold_results)
print(results_df.to_string(index=False))
print()

# Estadísticas agregadas
if len(fold_returns) > 0:
    print(f"PROMEDIOS DE {N_SPLITS} FOLDS:")
    print(f"  Accuracy promedio:     {np.mean(fold_accuracies):.2%}")
    print(f"  Retorno promedio:      {np.mean(fold_returns)*100:.2f}%")
    print(f"  Sharpe Ratio promedio: {np.mean(fold_sharpes):.4f}")
    print(f"  Desv. Est. Retorno:    {np.std(fold_returns)*100:.2f}%")
    print(f"  Desv. Est. Sharpe:     {np.std(fold_sharpes):.4f}")
else:
    print("No hay resultados de backtesting para mostrar.")
print()

# Usar el último modelo entrenado para mostrar feature importance
print("TOP 10 FEATURES MÁS IMPORTANTES (del último fold):")
feature_importance = pd.DataFrame({
    'feature': feature_cols,
    'importance': model_fold.feature_importances_
}).sort_values('importance', ascending=False)
print(feature_importance.head(10))
print()

# ============================================================================
# 6. CONCLUSIÓN Y REPORTE FINAL
# ============================================================================

print("=" * 80)
print("CONCLUSIÓN FINAL")
print("=" * 80)
print()

# Análisis de robustez
if len(fold_returns) > 0:
    best_fold = fold_results[np.argmax(fold_sharpes)]
    worst_fold = fold_results[np.argmin(fold_sharpes)]

    print(f"Mejor Fold: #{best_fold['fold']} (Sharpe={best_fold['sharpe']:.4f}, Retorno={best_fold['return']*100:.2f}%)")
    print(f"Peor Fold:  #{worst_fold['fold']} (Sharpe={worst_fold['sharpe']:.4f}, Retorno={worst_fold['return']*100:.2f}%)")
    print()

    # Análisis de consistencia
    mean_return = np.mean(fold_returns)
    std_return = np.std(fold_returns)
    if mean_return != 0:
        consistency = std_return / abs(mean_return)
    else:
        consistency = float('inf')

    print(f"Consistencia (Desv.Est./Media): {consistency:.2f}")

    if np.mean(fold_sharpes) > 0:
        print("✓ Estrategia VIABLE: Sharpe Ratio positivo en promedio")
    else:
        print("✗ Estrategia NO VIABLE: Sharpe Ratio negativo en promedio")

print()
print("=" * 80)
print("SCRIPT COMPLETADO EXITOSAMENTE")
print("=" * 80)
print()
print("Notas:")
print("  - Este análisis utiliza CLASIFICACIÓN DE DIRECCIÓN (no Triple Barrera)")
print("  - Filtro de ruido: solo etiqueta movimientos > 20% ATR")
print("  - Horizon: 24 velas de 30M = 720 minutos = 12 horas")
print("  - Período: 7 años de datos (2018-2025)")
print("  - TIME SERIES K-FOLD VALIDATION para evitar overfitting")
print("  - Cada fold representa un período temporal diferente (walk-forward analysis)")
print("  - NUEVO: Predicciones OOS guardadas en oos_signals_30m.csv")
print("=" * 80)

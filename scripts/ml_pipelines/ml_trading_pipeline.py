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

# Archivos de entrada (90 días - Datos Completos)
futures_file = '/Users/jhonathan/scalpingBot/eth_usdt_1m_data.csv'
spot_file = '/Users/jhonathan/scalpingBot/eth_spot_1m_data.csv'

# 1.1 Cargar DataFrames
print("1.1 Cargando archivos CSV...")
df_futures = pd.read_csv(futures_file)
df_spot = pd.read_csv(spot_file)

print(f"   ✓ Futuros: {len(df_futures)} filas")
print(f"   ✓ Spot: {len(df_spot)} filas")
print()

# 1.2 Convertir timestamps a datetime e indexar
print("1.2 Procesando índices (timestamps)...")
df_futures['timestamp'] = pd.to_datetime(df_futures['timestamp'], unit='ms')
df_spot['timestamp'] = pd.to_datetime(df_spot['timestamp'], unit='ms')

df_futures = df_futures.set_index('timestamp')
df_spot = df_spot.set_index('timestamp')

print(f"   ✓ Índices de timestamps creados")
print(f"   Futuros: {df_futures.index[0]} a {df_futures.index[-1]}")
print(f"   Spot:    {df_spot.index[0]} a {df_spot.index[-1]}")
print()

# 1.3 Crear dataset maestro (Precios de Futuros + Volumen de Spot)
print("1.3 Fusionando datasets...")
df_spot_volume = df_spot[['volume']].rename(columns={'volume': 'spot_volume'})
df = df_futures.join(df_spot_volume, how='inner')

print(f"   ✓ Merge completado (inner join)")
print(f"   Total de filas después del merge: {len(df)}")
print()

# 1.4 Reemplazar volumen de futuros por volumen de spot
print("1.4 Reemplazando volumen...")
df['volume'] = df['spot_volume']
df.drop(columns=['spot_volume'], inplace=True)

print(f"   ✓ Columna 'volume' ahora contiene datos de Spot")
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
# 3. ETIQUETADO - MÉTODO DE TRIPLE BARRERA
# ============================================================================

print("=" * 80)
print("3. ETIQUETADO - TRIPLE BARRERA")
print("=" * 80)

def get_triple_barrier_labels_adaptive(df, n_bars_future=30, tp_atr_multiplier=2.0, sl_atr_multiplier=1.0):
    """
    Genera etiquetas usando el método de triple barrera ADAPTATIVO basado en ATR.

    Parámetros:
    - df: DataFrame con columnas 'Close', 'High', 'Low', 'ATR_14'
    - n_bars_future: número de velas futuras a analizar (barrera de tiempo)
    - tp_atr_multiplier: múltiplo de ATR para Take Profit (ej: 2.0 = 2*ATR)
    - sl_atr_multiplier: múltiplo de ATR para Stop Loss (ej: 1.0 = 1*ATR)

    Retorna:
    - Series con etiquetas: 1 (TP), -1 (SL), 0 (tiempo)
    """
    labels = []
    close_prices = df['Close'].values
    high_prices = df['High'].values
    low_prices = df['Low'].values
    atr_values = df['ATR_14'].values

    for i in range(len(df) - n_bars_future):
        entry_price = close_prices[i]
        atr_actual = atr_values[i]

        # Barreras ADAPTATIVAS basadas en ATR
        tp_barrier = entry_price + (atr_actual * tp_atr_multiplier)
        sl_barrier = entry_price - (atr_actual * sl_atr_multiplier)

        # Buscar en las próximas n_bars_future velas
        label = 0  # Por defecto: tocó la barrera de tiempo
        for j in range(1, n_bars_future + 1):
            if high_prices[i + j] >= tp_barrier:
                label = 1  # Take Profit
                break
            elif low_prices[i + j] <= sl_barrier:
                label = -1  # Stop Loss
                break

        labels.append(label)

    # Las últimas n_bars_future filas no tienen etiqueta (no hay futuro para analizar)
    # Se excluyen automáticamente
    return pd.Series(labels, index=df.index[:-n_bars_future])

# Aplicar triple barrera ADAPTATIVA (basada en ATR)
# CAMBIO: Probar R:R 1:1 en lugar de 2:1
n_bars_future = 30
tp_atr_multiplier = 1.0  # TP = Precio + 1*ATR (CAMBIADO de 2.0)
sl_atr_multiplier = 1.0  # SL = Precio - 1*ATR

target_series = get_triple_barrier_labels_adaptive(
    df,
    n_bars_future=n_bars_future,
    tp_atr_multiplier=tp_atr_multiplier,
    sl_atr_multiplier=sl_atr_multiplier
)
df = df[:-n_bars_future].copy()
df['target'] = target_series.values

print(f"Labels generadas. Distribución:")
print(df['target'].value_counts().sort_index())
print(f"  1 (TP): {(df['target'] == 1).sum()} operaciones ganadoras")
print(f" -1 (SL): {(df['target'] == -1).sum()} operaciones perdedoras")
print(f"  0 (Tiempo): {(df['target'] == 0).sum()} operaciones sin resultado")
print()

# ============================================================================
# 4. PREPARACIÓN DEL MODELO (XGBOOST)
# ============================================================================

print("=" * 80)
print("4. PREPARACIÓN DEL MODELO - XGBOOST")
print("=" * 80)

# Eliminar filas donde target == 0 (señales ambiguas)
df_clean = df[df['target'] != 0].copy()
print(f"Filas después de eliminar target == 0: {len(df_clean)}")

# Definir features e y (incluyendo indicadores de volumen: OBV, MFI, VWAP, VOL_MOM)
feature_cols = ['RSI_14', 'ATR_14', 'MACD_12_26_9', 'MACDh_12_26_9',
                'BBL_20_2', 'BBM_20_2', 'BBU_20_2', 'STOCHk_14_3_3', 'STOCHd_14_3_3',
                'OBV', 'MFI_14', 'VWAP', 'VOL_MOM']

X = df_clean[feature_cols].copy()
y = df_clean['target'].copy()

# Mapear target: 1 (TP) -> 1, -1 (SL) -> 0
y = y.map({1: 1, -1: 0})

print(f"X shape: {X.shape}")
print(f"y distribution: {y.value_counts().sort_index().to_dict()}")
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

    # Obtener precios para backtesting (del df_clean)
    close_test_fold = df_clean['Close'].iloc[test_idx].values

    # Crear señales basadas en predicciones
    entries_fold = (y_pred_fold == 1)
    exits_fold = (y_pred_fold == 0)

    # Backtesting con vectorbt para este fold
    try:
        portfolio_fold = vbt.Portfolio.from_signals(
            close=close_test_fold,
            entries=entries_fold,
            exits=exits_fold,
            init_cash=10000,
            freq='1T',
            fees=0.0006,  # 0.06% comisión
            sl_stop=0.005,  # 0.5% Stop Loss
            tp_stop=0.01    # 1.0% Take Profit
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
print(f"PROMEDIOS DE {N_SPLITS} FOLDS:")
print(f"  Accuracy promedio:     {np.mean(fold_accuracies):.2%}")
print(f"  Retorno promedio:      {np.mean(fold_returns)*100:.2f}%")
print(f"  Sharpe Ratio promedio: {np.mean(fold_sharpes):.4f}")
print(f"  Desv. Est. Retorno:    {np.std(fold_returns)*100:.2f}%")
print(f"  Desv. Est. Sharpe:     {np.std(fold_sharpes):.4f}")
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
    consistent = np.std(fold_returns) / (np.mean(fold_returns) + 0.001)  # Ratio Sharpe-like
    print(f"Consistencia (Desv.Est./Media): {consistent:.2f}")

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
print("  - Este análisis utiliza TIME SERIES K-FOLD VALIDATION para evitar overfitting")
print("  - Cada fold representa un período temporal diferente (walk-forward analysis)")
print("  - Las barreras TP/SL son ADAPTATIVAS (basadas en ATR), no fijas")
print("  - Los modelos se entrenan solo en datos históricos y se prueban en datos futuros")
print("=" * 80)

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
# ML TRADING PIPELINE 1H - ULTRA CLEAN
# ============================================================================
# EXPERIMENTO DEFINITIVO: ¿TIENE ALPHA EL FUNDING RATE EN 1H?
# Solo features que pasaron el test de correlación
# ============================================================================

print("=" * 80)
print("ML TRADING PIPELINE 1H - ULTRA CLEAN (EXPERIMENTO DEFINITIVO)")
print("=" * 80)
print()

# ============================================================================
# 1. CARGA DE DATOS
# ============================================================================

print("=" * 80)
print("1. CARGANDO DATOS CON FUNDING RATE")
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

# Dropear open_interest inmediatamente (no disponible)
if 'open_interest' in df.columns:
    df = df.drop('open_interest', axis=1)
    print("   ✓ open_interest eliminado (no disponible históricamente)")
    print()

df = df.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Volume'})

# ============================================================================
# 2. DETRENDING COMPLETO
# ============================================================================

print("=" * 80)
print("2. DETRENDING ESTRICTO - OHLC DESTRENDADOS")
print("=" * 80)
print()

print("Calculando SMA 200...")
df['SMA_200'] = df['Close'].rolling(window=200).mean()

print("Creando precios destrendados:")
df['Close_Detrended'] = df['Close'] - df['SMA_200']
df['High_Detrended'] = df['High'] - df['SMA_200']
df['Low_Detrended'] = df['Low'] - df['SMA_200']

print(f"   ✓ Close_Detrended")
print(f"   ✓ High_Detrended")
print(f"   ✓ Low_Detrended")
print()

# ============================================================================
# 3. FEATURE ENGINEERING - SOLO FEATURES NEUTRALES
# ============================================================================

print("=" * 80)
print("3. FEATURE ENGINEERING - SOLO OSCILADORES NEUTRALES")
print("=" * 80)
print()

print("Calculando SOLO features que pasaron el test de correlación...")

# RSI sobre Close_Detrended (pasó: r=-0.025)
df['RSI_14'] = ta.rsi(df['Close_Detrended'], length=14)

# MACD sobre Close_Detrended (pasó: r=-0.035, r=-0.0004)
macd_result = ta.macd(df['Close_Detrended'], fast=12, slow=26, signal=9)
df['MACD_12_26_9'] = macd_result['MACD_12_26_9']
df['MACDh_12_26_9'] = macd_result['MACDh_12_26_9']

# Stochastic sobre precios detrended (pasó: r=-0.0017, r=-0.0019)
stoch_result = ta.stoch(df['High_Detrended'], df['Low_Detrended'], df['Close_Detrended'], k=14, d=3, smooth_k=3)
df['STOCHk_14_3_3'] = stoch_result['STOCHk_14_3_3']
df['STOCHd_14_3_3'] = stoch_result['STOCHd_14_3_3']

# MFI sobre precios detrended (pasó: r=0.011)
mfi_result = ta.mfi(df['High_Detrended'], df['Low_Detrended'], df['Close_Detrended'], df['Volume'], length=14)
df['MFI_14'] = mfi_result

# Volume Momentum (pasó: r=0.0006)
vol_fast_ema = ta.ema(df['Volume'], length=5)
vol_slow_ema = ta.ema(df['Volume'], length=20)
df['VOL_MOM'] = vol_fast_ema - vol_slow_ema

print(f"   ✓ RSI_14 (neutral: r=-0.025)")
print(f"   ✓ MACD_12_26_9 (neutral: r=-0.035)")
print(f"   ✓ MACDh_12_26_9 (neutral: r=-0.0004)")
print(f"   ✓ STOCHk_14_3_3 (neutral: r=-0.0017)")
print(f"   ✓ STOCHd_14_3_3 (neutral: r=-0.0019)")
print(f"   ✓ MFI_14 (neutral: r=0.011)")
print(f"   ✓ VOL_MOM (neutral: r=0.0006)")
print()

print("Features ELIMINADAS (correlacionadas con tendencia):")
print(f"   ✗ ATR_14 (r=0.68)")
print(f"   ✗ OBV (r=-0.70)")
print(f"   ✗ VWAP_Detrended (r=-0.9996)")
print(f"   ✗ BBL_20_2 (r=-0.19)")
print(f"   ✗ BBM_20_2 (r=-0.025)")
print(f"   ✗ BBU_20_2 (r=0.16)")
print()

# Funding Rate features (ajustadas para 1H)
print("Agregando features de Funding Rate (ajustadas para 1H)...")

df['FUNDING_RATE_MA_4H'] = df['funding_rate'].rolling(window=4).mean()
df['FUNDING_RATE_MA_24H'] = df['funding_rate'].rolling(window=24).mean()
df['FUNDING_RATE_DELTA'] = df['funding_rate'].diff()
df['FUNDING_RATE_VOL'] = df['funding_rate'].rolling(window=24).std()

print(f"   ✓ funding_rate")
print(f"   ✓ FUNDING_RATE_MA_4H (4 velas = 4H)")
print(f"   ✓ FUNDING_RATE_MA_24H (24 velas = 24H)")
print(f"   ✓ FUNDING_RATE_DELTA")
print(f"   ✓ FUNDING_RATE_VOL (24 velas)")
print()

# Limpiar NaNs
df = df.fillna(method='ffill').dropna()
df = df.reset_index()

print(f"Filas después de limpiar NaNs: {len(df)}")
print()

# ============================================================================
# 4. TRIPLE BARRERA ADAPTATIVA (NECESITAMOS ATR PARA ESTO)
# ============================================================================

print("=" * 80)
print("4. ETIQUETADO - TRIPLE BARRERA ADAPTATIVA")
print("=" * 80)
print()

# NOTA: Necesitamos ATR para las barreras, pero NO lo usaremos como feature
print("Calculando ATR solo para las barreras (NO será feature)...")
df['ATR_14_for_barriers'] = ta.atr(df['High'], df['Low'], df['Close'], length=14)

TP_ATR_MULTIPLIER = 2.0
SL_ATR_MULTIPLIER = 1.0
N_BARS_FUTURE = 24

print(f"Parámetros: TP={TP_ATR_MULTIPLIER}x ATR, SL={SL_ATR_MULTIPLIER}x ATR, Time={N_BARS_FUTURE}v")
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
print(f"   Total filas: {len(df)}")
print()

# ============================================================================
# 5. PREPARACIÓN DEL MODELO - ULTRA CLEAN
# ============================================================================

print("=" * 80)
print("5. PREPARACIÓN DEL MODELO - ULTRA CLEAN FEATURES")
print("=" * 80)
print()

df_clean = df[df['target'] != 0].copy()
print(f"Filas después de eliminar time barriers: {len(df_clean)}")
print()

# Features ULTRA LIMPIAS: SOLO osciladores neutrales + Funding Rate
feature_cols = [
    # Osciladores neutrales (7)
    'RSI_14', 'MACD_12_26_9', 'MACDh_12_26_9',
    'STOCHk_14_3_3', 'STOCHd_14_3_3',
    'MFI_14', 'VOL_MOM',
    # Funding Rate (5)
    'funding_rate', 'FUNDING_RATE_MA_4H', 'FUNDING_RATE_MA_24H',
    'FUNDING_RATE_DELTA', 'FUNDING_RATE_VOL'
]

X = df_clean[feature_cols].copy()
y_original = df_clean['target'].copy()
y = y_original.map({1: 1, -1: 0})

print(f"X shape: {X.shape}")
print(f"Features ULTRA CLEAN: {len(feature_cols)}")
print(f"  - Osciladores neutrales: 7")
print(f"  - Funding-based: 5")
print()
print("Features incluidas:")
for i, f in enumerate(feature_cols, 1):
    print(f"  {i:2d}. {f}")
print()
print(f"y distribution: {y.value_counts().sort_index().to_dict()}")
print()

# ============================================================================
# 6. VALIDACIÓN CRUZADA TEMPORAL
# ============================================================================

print("=" * 80)
print("6. VALIDACIÓN CRUZADA TEMPORAL (5 FOLDS)")
print("=" * 80)
print()
print("Este es el experimento DEFINITIVO:")
print("  - Si Fold #1 sigue siendo outlier (+100%), Funding Rate NO tiene alpha")
print("  - Si todos los folds son similares, Funding Rate SÍ tiene alpha")
print("  - Si Sharpe promedio > 0, hemos encontrado alpha real")
print()

N_SPLITS = 5
tscv = TimeSeriesSplit(n_splits=N_SPLITS)

fold_results = []
fold_accuracies = []
fold_sharpes = []
fold_returns = []

for fold_idx, (train_idx, test_idx) in enumerate(tscv.split(X), 1):
    print(f"\n{'='*80}")
    print(f"FOLD {fold_idx}/{N_SPLITS}")
    print(f"{'='*80}")

    X_train_fold = X.iloc[train_idx]
    X_test_fold = X.iloc[test_idx]
    y_train_fold = y.iloc[train_idx]
    y_test_fold = y.iloc[test_idx]

    print(f"Train: {len(X_train_fold)} | Test: {len(X_test_fold)}")

    ratio_desequilibrio = (y_train_fold == 0).sum() / (y_train_fold == 1).sum()
    print(f"Ratio desequilibrio: {ratio_desequilibrio:.2f}x")

    model_fold = xgb.XGBClassifier(
        use_label_encoder=False,
        eval_metric='logloss',
        n_estimators=100,
        max_depth=5,
        learning_rate=0.1,
        random_state=42,
        scale_pos_weight=ratio_desequilibrio,
        verbosity=0
    )

    model_fold.fit(X_train_fold, y_train_fold)

    y_pred_fold = model_fold.predict(X_test_fold)
    accuracy = (y_pred_fold == y_test_fold).mean()
    fold_accuracies.append(accuracy)
    print(f"Accuracy: {accuracy:.2%}")

    close_test_fold = df_clean['Close'].iloc[test_idx].values

    entries_fold = (y_pred_fold == 1)
    exits_fold = (y_pred_fold == 0)

    try:
        portfolio_fold = vbt.Portfolio.from_signals(
            close=close_test_fold,
            entries=entries_fold,
            exits=exits_fold,
            init_cash=10000,
            freq='1H',
            fees=0.0006
        )

        stats_fold = portfolio_fold.stats()
        total_return = stats_fold['Total Return [%]'] / 100
        sharpe_ratio = stats_fold['Sharpe Ratio']

        fold_returns.append(total_return)
        fold_sharpes.append(sharpe_ratio)

        print(f"Retorno: {stats_fold['Total Return [%]']:.2f}%")
        print(f"Sharpe: {sharpe_ratio:.4f}")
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
        print(f"Error en backtesting: {e}")
        fold_results.append({
            'fold': fold_idx,
            'accuracy': accuracy,
            'return': np.nan,
            'sharpe': np.nan
        })

# ============================================================================
# 7. RESUMEN Y ANÁLISIS CRÍTICO
# ============================================================================

print(f"\n{'='*80}")
print("RESUMEN DE VALIDACIÓN CRUZADA")
print(f"{'='*80}\n")

results_df = pd.DataFrame(fold_results)
print(results_df.to_string(index=False))
print()

if len(fold_returns) > 0:
    print(f"PROMEDIOS DE {N_SPLITS} FOLDS:")
    print(f"  Accuracy: {np.mean(fold_accuracies):.2%}")
    print(f"  Retorno:  {np.mean(fold_returns)*100:.2f}%")
    print(f"  Sharpe:   {np.mean(fold_sharpes):.4f}")
    print(f"  Desv.Est: {np.std(fold_returns)*100:.2f}%")
    print()

print("TOP 12 FEATURES (TODAS):")
feature_importance = pd.DataFrame({
    'feature': feature_cols,
    'importance': model_fold.feature_importances_
}).sort_values('importance', ascending=False)
print(feature_importance.to_string(index=False))
print()

# ============================================================================
# 8. ANÁLISIS DEFINITIVO
# ============================================================================

print("=" * 80)
print("ANÁLISIS DEFINITIVO - ¿TIENE ALPHA EL FUNDING RATE EN 1H?")
print("=" * 80)
print()

# Contar cuántas features de funding están en top 5
top_5_features = feature_importance.head(5)['feature'].tolist()
funding_features = ['funding_rate', 'FUNDING_RATE_MA_4H', 'FUNDING_RATE_MA_24H', 'FUNDING_RATE_DELTA', 'FUNDING_RATE_VOL']
funding_in_top5 = sum(1 for f in top_5_features if f in funding_features)

print(f"Features de Funding Rate en TOP 5: {funding_in_top5} de 5")
print()

if funding_in_top5 >= 3:
    print("✓ Funding Rate domina la importancia")
else:
    print("✗ Osciladores neutrales siguen siendo más importantes")

print()

if len(fold_returns) > 0:
    best_fold = fold_results[np.argmax(fold_sharpes)]
    worst_fold = fold_results[np.argmin(fold_sharpes)]

    print(f"Mejor Fold: #{best_fold['fold']} (Sharpe={best_fold['sharpe']:.4f}, Retorno={best_fold['return']*100:.2f}%)")
    print(f"Peor Fold:  #{worst_fold['fold']} (Sharpe={worst_fold['sharpe']:.4f}, Retorno={worst_fold['return']*100:.2f}%)")
    print()

    # Análisis de outliers
    mean_sharpe = np.mean(fold_sharpes)
    std_sharpe = np.std(fold_sharpes)

    print("Análisis de outliers:")
    for res in fold_results:
        z_score = (res['sharpe'] - mean_sharpe) / std_sharpe if std_sharpe > 0 else 0
        outlier = " ⚠️  OUTLIER" if abs(z_score) > 2 else ""
        print(f"  Fold #{res['fold']}: Sharpe={res['sharpe']:7.4f}, Z-score={z_score:6.2f}{outlier}")

    print()

    # Veredicto final
    print("=" * 80)
    print("VEREDICTO FINAL")
    print("=" * 80)
    print()

    if np.mean(fold_sharpes) > 0.5:
        print("✓✓✓ FUNDING RATE TIENE ALPHA REAL EN 1H")
        print("    Sharpe positivo consistente - estrategia VIABLE")
    elif np.mean(fold_sharpes) > 0:
        print("⚠️  FUNDING RATE TIENE ALGO DE ALPHA EN 1H")
        print("    Sharpe ligeramente positivo - estrategia MARGINAL")
    elif np.mean(fold_sharpes) > -0.5:
        print("⚠️  RESULTADOS MIXTOS EN 1H")
        print("    Sharpe cerca de cero - NO hay alpha consistente")
    else:
        print("✗✗✗ FUNDING RATE NO TIENE ALPHA EN 1H")
        print("    Sharpe fuertemente negativo - estrategia NO VIABLE")

    # Análisis específico de Fold #1
    fold_1_result = fold_results[0]
    fold_1_z_score = (fold_1_result['sharpe'] - mean_sharpe) / std_sharpe if std_sharpe > 0 else 0

    print()
    print(f"Análisis de Fold #1:")
    print(f"  Sharpe: {fold_1_result['sharpe']:.4f}")
    print(f"  Z-score: {fold_1_z_score:.2f}")

    if abs(fold_1_z_score) > 2:
        print(f"  ✗ Fold #1 es un OUTLIER ESTADÍSTICO")
        print(f"     El resultado NO es representativo del alpha real")
    else:
        print(f"  ✓ Fold #1 NO es outlier")
        print(f"     Los resultados son consistentes entre períodos")

print()
print("=" * 80)
print("EXPERIMENTO COMPLETADO")
print("=" * 80)
print()
print("Configuración final:")
print("  - Features: 12 (7 osciladores neutrales + 5 funding)")
print("  - Eliminadas: ATR, OBV, VWAP, Bollinger (correlacionadas con tendencia)")
print("  - Dataset: 1H (eth_futures_1h_master_dataset.csv)")
print("  - Validación: TimeSeriesSplit 5-fold (walk-forward)")
print("  - Comisiones: 0.06% (2x Binance taker)")
print("=" * 80)
print()

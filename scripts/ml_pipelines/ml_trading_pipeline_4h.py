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
# ML TRADING PIPELINE 4H - ULTRA CLEAN
# ============================================================================
# PIVOT A MACRO: FR como señal de reversión lenta (8H) en timeframe 4H
# Este es el experimento decisivo
# ============================================================================

print("=" * 80)
print("ML TRADING PIPELINE 4H - ULTRA CLEAN (PIVOT A MACRO)")
print("=" * 80)
print()
print("Hipótesis: Funding Rate (señal 8H) tiene alpha como reversión lenta en 4H")
print()

# ============================================================================
# 1. CARGA DE DATOS Y REMUESTREO A 4H
# ============================================================================

print("=" * 80)
print("1. CARGANDO DATOS 1H Y REMUESTRANDO A 4H")
print("=" * 80)
print()

data_file = '/Users/jhonathan/scalpingBot/data/eth_futures_1h_master_dataset.csv'

print(f"Cargando {data_file}...")
df = pd.read_csv(data_file)
df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')

print(f"   ✓ {len(df)} velas de 1H")
print(f"   Período: {df.index[0]} a {df.index[-1]}")
print()

# Dropear open_interest
if 'open_interest' in df.columns:
    df = df.drop('open_interest', axis=1)
    print("   ✓ open_interest eliminado")

print()
print("Remuestrando a 4H...")

# Remuestreo a 4H
df_4h = df.set_index('timestamp').resample('4H').agg({
    'open': 'first',
    'high': 'max',
    'low': 'min',
    'close': 'last',
    'volume': 'sum',
    'funding_rate': 'last'
}).dropna()

df_4h = df_4h.reset_index()

print(f"   ✓ {len(df_4h)} velas de 4H")
print(f"   Período: {df_4h['timestamp'].iloc[0]} a {df_4h['timestamp'].iloc[-1]}")
print()

df = df_4h.copy()
df = df.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Volume'})

# ============================================================================
# 2. DETRENDING COMPLETO (4H)
# ============================================================================

print("=" * 80)
print("2. DETRENDING ESTRICTO - OHLC DESTRENDADOS (4H)")
print("=" * 80)
print()

print("Calculando SMA 200 (en velas de 4H)...")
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
# 3. FEATURE ENGINEERING - OSCILADORES NEUTRALES (4H)
# ============================================================================

print("=" * 80)
print("3. FEATURE ENGINEERING - SOLO OSCILADORES NEUTRALES (4H)")
print("=" * 80)
print()

print("Calculando osciladores sobre precios destrendados...")

# RSI sobre Close_Detrended
df['RSI_14'] = ta.rsi(df['Close_Detrended'], length=14)

# MACD sobre Close_Detrended
macd_result = ta.macd(df['Close_Detrended'], fast=12, slow=26, signal=9)
df['MACD_12_26_9'] = macd_result['MACD_12_26_9']
df['MACDh_12_26_9'] = macd_result['MACDh_12_26_9']

# Stochastic sobre precios detrended
stoch_result = ta.stoch(df['High_Detrended'], df['Low_Detrended'], df['Close_Detrended'], k=14, d=3, smooth_k=3)
df['STOCHk_14_3_3'] = stoch_result['STOCHk_14_3_3']
df['STOCHd_14_3_3'] = stoch_result['STOCHd_14_3_3']

# MFI sobre precios detrended
mfi_result = ta.mfi(df['High_Detrended'], df['Low_Detrended'], df['Close_Detrended'], df['Volume'], length=14)
df['MFI_14'] = mfi_result

# Volume Momentum
vol_fast_ema = ta.ema(df['Volume'], length=5)
vol_slow_ema = ta.ema(df['Volume'], length=20)
df['VOL_MOM'] = vol_fast_ema - vol_slow_ema

print(f"   ✓ RSI_14")
print(f"   ✓ MACD_12_26_9")
print(f"   ✓ MACDh_12_26_9")
print(f"   ✓ STOCHk_14_3_3")
print(f"   ✓ STOCHd_14_3_3")
print(f"   ✓ MFI_14")
print(f"   ✓ VOL_MOM")
print()

print("Features ELIMINADAS (contaminadas con tendencia):")
print(f"   ✗ ATR_14")
print(f"   ✗ OBV")
print(f"   ✗ VWAP")
print(f"   ✗ Bollinger Bands")
print()

# ============================================================================
# 4. FUNDING RATE FEATURES (AJUSTADAS PARA 4H)
# ============================================================================

print("=" * 80)
print("4. FUNDING RATE FEATURES (AJUSTADAS PARA 4H)")
print("=" * 80)
print()

print("Calculando features de Funding Rate ajustadas para 4H...")
print("   (FR es una señal de ~8H, así que:")
print("    - MA 24H: 6 velas de 4H")
print("    - MA 8H: 2 velas de 4H)")
print()

df['FUNDING_RATE_MA_8H'] = df['funding_rate'].rolling(window=2).mean()
df['FUNDING_RATE_MA_24H'] = df['funding_rate'].rolling(window=6).mean()
df['FUNDING_RATE_DELTA'] = df['funding_rate'].diff()
df['FUNDING_RATE_VOL'] = df['funding_rate'].rolling(window=6).std()

print(f"   ✓ funding_rate")
print(f"   ✓ FUNDING_RATE_MA_8H (2 velas = 8H)")
print(f"   ✓ FUNDING_RATE_MA_24H (6 velas = 24H)")
print(f"   ✓ FUNDING_RATE_DELTA")
print(f"   ✓ FUNDING_RATE_VOL (6 velas = 24H)")
print()

# Limpiar NaNs
df = df.fillna(method='ffill').dropna()
df = df.reset_index(drop=True)

print(f"Filas después de limpiar NaNs: {len(df)}")
print()

# ============================================================================
# 5. TRIPLE BARRERA ADAPTATIVA (4H)
# ============================================================================

print("=" * 80)
print("5. ETIQUETADO - TRIPLE BARRERA ADAPTATIVA (4H)")
print("=" * 80)
print()

print("Calculando ATR solo para las barreras (NO será feature)...")
df['ATR_14_for_barriers'] = ta.atr(df['High'], df['Low'], df['Close'], length=14)

TP_ATR_MULTIPLIER = 2.0
SL_ATR_MULTIPLIER = 1.0
N_BARS_FUTURE = 6  # 6 velas de 4H = 24H

print(f"Parámetros: TP={TP_ATR_MULTIPLIER}x ATR, SL={SL_ATR_MULTIPLIER}x ATR, Time={N_BARS_FUTURE}v (24H)")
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
# 6. PREPARACIÓN DEL MODELO - ULTRA CLEAN
# ============================================================================

print("=" * 80)
print("6. PREPARACIÓN DEL MODELO - ULTRA CLEAN FEATURES (4H)")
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
    'funding_rate', 'FUNDING_RATE_MA_8H', 'FUNDING_RATE_MA_24H',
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
# 7. VALIDACIÓN CRUZADA TEMPORAL
# ============================================================================

print("=" * 80)
print("7. VALIDACIÓN CRUZADA TEMPORAL (5 FOLDS)")
print("=" * 80)
print()
print("Experimento decisivo:")
print("  - Si Sharpe > 0.5 → FR tiene alpha como señal macro en 4H")
print("  - Si Sharpe ~ 0 → FR sigue sin alpha")
print("  - Si folds son consistentes → señal es robusta")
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
            freq='4H',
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
# 8. RESUMEN Y ANÁLISIS CRÍTICO
# ============================================================================

print(f"\n{'='*80}")
print("RESUMEN DE VALIDACIÓN CRUZADA (4H)")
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
# 9. ANÁLISIS DEFINITIVO - PIVOT A MACRO
# ============================================================================

print("=" * 80)
print("ANÁLISIS DEFINITIVO - ¿TIENE ALPHA EL FUNDING RATE EN 4H?")
print("=" * 80)
print()

# Contar cuántas features de funding están en top 5
top_5_features = feature_importance.head(5)['feature'].tolist()
funding_features = ['funding_rate', 'FUNDING_RATE_MA_8H', 'FUNDING_RATE_MA_24H', 'FUNDING_RATE_DELTA', 'FUNDING_RATE_VOL']
funding_in_top5 = sum(1 for f in top_5_features if f in funding_features)

print(f"Features de Funding Rate en TOP 5: {funding_in_top5} de 5")
print()

if funding_in_top5 >= 3:
    print("✓ Funding Rate domina la importancia en 4H")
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
    print("VEREDICTO FINAL - PIVOT A MACRO")
    print("=" * 80)
    print()

    if np.mean(fold_sharpes) > 0.5:
        print("✓✓✓ FUNDING RATE TIENE ALPHA REAL EN 4H")
        print("    Sharpe positivo consistente - estrategia VIABLE")
        print("    La hipótesis del PIVOT A MACRO se CONFIRMA")
    elif np.mean(fold_sharpes) > 0:
        print("⚠️  FUNDING RATE TIENE ALGO DE ALPHA EN 4H")
        print("    Sharpe ligeramente positivo - estrategia MARGINAL")
        print("    Posible mejora respecto a 1H/30m")
    elif np.mean(fold_sharpes) > -0.5:
        print("⚠️  RESULTADOS MIXTOS EN 4H")
        print("    Sharpe cerca de cero - NO hay alpha consistente")
        print("    El PIVOT A MACRO no resolvió el problema")
    else:
        print("✗✗✗ FUNDING RATE NO TIENE ALPHA EN 4H")
        print("    Sharpe fuertemente negativo - estrategia NO VIABLE")
        print("    El FR NO tiene alpha en ningún timeframe probado")

    # Comparativa implícita
    print()
    print("Comparativa de hipótesis probadas:")
    print(f"  30m: Sharpe = -0.91 (RECHAZADA)")
    print(f"  1H:  Sharpe = -0.85 (RECHAZADA)")
    print(f"  4H:  Sharpe = {np.mean(fold_sharpes):.2f} (", end="")
    if np.mean(fold_sharpes) > 0:
        print("✓ VIABLE)" )
    else:
        print("✗ INVIABLE)")

print()
print("=" * 80)
print("EXPERIMENTO MACRO COMPLETADO")
print("=" * 80)
print()
print("Configuración final:")
print("  - Datos: Remuestreados de 1H a 4H")
print("  - Features: 12 (7 osciladores neutrales + 5 funding)")
print("  - Ventanas FR: 8H (2v) y 24H (6v)")
print("  - Eliminadas: ATR, OBV, VWAP, Bollinger")
print("  - Etiquetado: Triple Barrera (24H time barrier)")
print("  - Validación: TimeSeriesSplit 5-fold (walk-forward)")
print("  - Comisiones: 0.06% (2x Binance taker)")
print("=" * 80)
print()

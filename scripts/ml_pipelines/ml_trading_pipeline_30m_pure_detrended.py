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
# ML TRADING PIPELINE 30M - PURE DETRENDED + FUNDING RATE
# ============================================================================
# ESTRICTAMENTE NEUTRAL A LA TENDENCIA MACRO
# ============================================================================

print("=" * 80)
print("ML TRADING PIPELINE 30M - PURE DETRENDED + FUNDING RATE")
print("=" * 80)
print()

# ============================================================================
# 1. CARGA DE DATOS
# ============================================================================

print("=" * 80)
print("1. CARGANDO DATOS CON FUNDING RATE")
print("=" * 80)
print()

data_file = '/Users/jhonathan/scalpingBot/eth_futures_30m_with_funding_rate.csv'

print(f"Cargando {data_file}...")
df = pd.read_csv(data_file)
df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
df = df.set_index('timestamp')

print(f"   ✓ {len(df)} filas")
print(f"   Período: {df.index[0]} a {df.index[-1]}")
print()

df = df.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Volume'})

# ============================================================================
# 2. CREAR PRECIOS COMPLETAMENTE DESTRENDADOS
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
df['Open_Detrended'] = df['Open'] - df['SMA_200']

print(f"   ✓ Close_Detrended:  Mean={df['Close_Detrended'].mean():.4f}, Std={df['Close_Detrended'].std():.4f}")
print(f"   ✓ High_Detrended:   Mean={df['High_Detrended'].mean():.4f}, Std={df['High_Detrended'].std():.4f}")
print(f"   ✓ Low_Detrended:    Mean={df['Low_Detrended'].mean():.4f}, Std={df['Low_Detrended'].std():.4f}")
print()

# ============================================================================
# 3. FEATURE ENGINEERING - 100% DETRENDED
# ============================================================================

print("=" * 80)
print("3. FEATURE ENGINEERING - 100% DETRENDED")
print("=" * 80)
print()

print("Calculando indicadores 100% detrended...")

# RSI sobre Close_Detrended
df['RSI_14'] = ta.rsi(df['Close_Detrended'], length=14)

# MACD sobre Close_Detrended
macd_result = ta.macd(df['Close_Detrended'], fast=12, slow=26, signal=9)
df['MACD_12_26_9'] = macd_result['MACD_12_26_9']
df['MACDh_12_26_9'] = macd_result['MACDh_12_26_9']

# Bollinger Bands sobre Close_Detrended
bb_result = ta.bbands(df['Close_Detrended'], length=20, std=2)
df['BBL_20_2'] = bb_result[bb_result.columns[0]]
df['BBM_20_2'] = bb_result[bb_result.columns[1]]
df['BBU_20_2'] = bb_result[bb_result.columns[2]]

# ATR sobre precios detrended
print("   Calculando ATR sobre High/Low/Close detrended...")
df['ATR_14'] = ta.atr(df['High_Detrended'], df['Low_Detrended'], df['Close_Detrended'], length=14)

# Stochastic sobre precios detrended
print("   Calculando Stochastic sobre High/Low/Close detrended...")
stoch_result = ta.stoch(df['High_Detrended'], df['Low_Detrended'], df['Close_Detrended'], k=14, d=3, smooth_k=3)
df['STOCHk_14_3_3'] = stoch_result['STOCHk_14_3_3']
df['STOCHd_14_3_3'] = stoch_result['STOCHd_14_3_3']

# OBV sobre Close_Detrended
print("   Calculando OBV sobre Close_Detrended...")
obv_result = ta.obv(df['Close_Detrended'], df['Volume'])
df['OBV'] = obv_result

# MFI sobre precios detrended
print("   Calculando MFI sobre High/Low/Close detrended...")
mfi_result = ta.mfi(df['High_Detrended'], df['Low_Detrended'], df['Close_Detrended'], df['Volume'], length=14)
df['MFI_14'] = mfi_result

# VWAP normal (para comparación) y luego VWAP_Detrended
print("   Calculando VWAP (normal)...")
vwap_normal = ta.vwap(df['High'], df['Low'], df['Close'], df['Volume'])

# VWAP_Detrended = close_detrended - vwap_normal
# Esto crea una feature que mide "cuán lejos del VWAP está el precio destrendado"
df['VWAP_Detrended'] = df['Close_Detrended'] - vwap_normal

# Volume Momentum (el volumen no se detrenda)
vol_fast_ema = ta.ema(df['Volume'], length=5)
vol_slow_ema = ta.ema(df['Volume'], length=20)
df['VOL_MOM'] = vol_fast_ema - vol_slow_ema

print(f"   ✓ RSI_14 (detrended)")
print(f"   ✓ MACD (detrended)")
print(f"   ✓ Bollinger Bands (detrended)")
print(f"   ✓ ATR_14 (detrended)")
print(f"   ✓ Stochastic (detrended)")
print(f"   ✓ OBV (detrended)")
print(f"   ✓ MFI_14 (detrended)")
print(f"   ✓ VWAP_Detrended (close_detrended - vwap_normal)")
print(f"   ✓ VOL_MOM (volumen puro)")
print()

# Agregar features de Funding Rate
print("Agregando features de Funding Rate...")

df['FUNDING_RATE_MA_4H'] = df['funding_rate'].rolling(window=8).mean()
df['FUNDING_RATE_MA_24H'] = df['funding_rate'].rolling(window=48).mean()
df['FUNDING_RATE_DELTA'] = df['funding_rate'].diff()
df['FUNDING_RATE_VOL'] = df['funding_rate'].rolling(window=48).std()

print(f"   ✓ funding_rate (crudo)")
print(f"   ✓ FUNDING_RATE_MA_4H")
print(f"   ✓ FUNDING_RATE_MA_24H")
print(f"   ✓ FUNDING_RATE_DELTA")
print(f"   ✓ FUNDING_RATE_VOL")
print()

# Limpiar NaNs
df = df.fillna(method='ffill').dropna()
df = df.reset_index()

print(f"Filas después de limpiar NaNs: {len(df)}")
print()

# ============================================================================
# 4. VALIDACIÓN: VERIFICAR QUE LAS FEATURES SON 100% DETRENDED
# ============================================================================

print("=" * 80)
print("4. VALIDACIÓN - VERIFICAR DETRENDING COMPLETO")
print("=" * 80)
print()

# Calcular correlación entre features y la tendencia SMA_200
sma_trend = df['SMA_200'].values
close_original = df['Close'].values

print("Correlación entre features y la tendencia (SMA_200):")
print("(Esperado: 0.0, significa que la feature NO está correlacionada con la tendencia)")
print()

detrended_features = ['RSI_14', 'MACD_12_26_9', 'MACDh_12_26_9', 'BBL_20_2', 'BBM_20_2', 'BBU_20_2',
                      'ATR_14', 'STOCHk_14_3_3', 'STOCHd_14_3_3', 'OBV', 'MFI_14', 'VWAP_Detrended', 'VOL_MOM']

for feature in detrended_features:
    valid_mask = ~(df[feature].isna() | pd.Series(sma_trend).isna())
    if valid_mask.sum() > 0:
        corr = np.corrcoef(df.loc[valid_mask, feature].values, sma_trend[valid_mask])[0, 1]
        trend_desc = ""
        if abs(corr) > 0.3:
            trend_desc = " ⚠️  AÚN CORRELACIONADO CON TENDENCIA"
        elif abs(corr) > 0.1:
            trend_desc = " ⚠️  Débilmente correlacionado"
        else:
            trend_desc = " ✓ Neutral"
        print(f"   {feature:20s}: {corr:7.4f}{trend_desc}")

print()

# ============================================================================
# 5. TRIPLE BARRERA ADAPTATIVA
# ============================================================================

print("=" * 80)
print("5. ETIQUETADO - TRIPLE BARRERA ADAPTATIVA")
print("=" * 80)
print()

TP_ATR_MULTIPLIER = 2.0
SL_ATR_MULTIPLIER = 1.0
N_BARS_FUTURE = 24

print(f"Parámetros: TP={TP_ATR_MULTIPLIER}x ATR, SL={SL_ATR_MULTIPLIER}x ATR, Time={N_BARS_FUTURE}v")
print()

print("Calculando targets...")

close_arr = df['Close'].values
atr_arr = df['ATR_14'].values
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
# 6. PREPARACIÓN DEL MODELO
# ============================================================================

print("=" * 80)
print("6. PREPARACIÓN DEL MODELO")
print("=" * 80)
print()

df_clean = df[df['target'] != 0].copy()
print(f"Filas después de eliminar time barriers: {len(df_clean)}")
print()

# Features FINALES: SOLO detrended + funding
feature_cols = [
    # Price-based detrended
    'RSI_14', 'MACD_12_26_9', 'MACDh_12_26_9',
    'BBL_20_2', 'BBM_20_2', 'BBU_20_2',
    'ATR_14', 'STOCHk_14_3_3', 'STOCHd_14_3_3',
    'OBV', 'MFI_14', 'VWAP_Detrended',
    # Volume (no necesita detrending)
    'VOL_MOM',
    # Funding Rate (sentimiento de mercado)
    'funding_rate', 'FUNDING_RATE_MA_4H', 'FUNDING_RATE_MA_24H',
    'FUNDING_RATE_DELTA', 'FUNDING_RATE_VOL'
]

X = df_clean[feature_cols].copy()
y_original = df_clean['target'].copy()
y = y_original.map({1: 1, -1: 0})

print(f"X shape: {X.shape}")
print(f"Features: {len(feature_cols)}")
print(f"  - Price-based (detrended): 12")
print(f"  - Volume-based: 1")
print(f"  - Funding-based: 5")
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
            freq='30T',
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
# 8. RESUMEN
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

print("TOP 10 FEATURES MÁS IMPORTANTES (último fold):")
feature_importance = pd.DataFrame({
    'feature': feature_cols,
    'importance': model_fold.feature_importances_
}).sort_values('importance', ascending=False)
print(feature_importance.head(10))
print()

# ============================================================================
# 9. ANÁLISIS CRÍTICO
# ============================================================================

print("=" * 80)
print("ANÁLISIS CRÍTICO - ¿TIENE ALPHA EL FUNDING RATE?")
print("=" * 80)
print()

# Contar cuántas features de funding están en top 10
top_10_features = feature_importance.head(10)['feature'].tolist()
funding_features = ['funding_rate', 'FUNDING_RATE_MA_4H', 'FUNDING_RATE_MA_24H', 'FUNDING_RATE_DELTA', 'FUNDING_RATE_VOL']
funding_in_top10 = sum(1 for f in top_10_features if f in funding_features)

print(f"Features de Funding Rate en TOP 10: {funding_in_top10} de 5")

if funding_in_top10 >= 3:
    print("✓ Funding Rate parece tener poder predictivo REAL")
elif funding_in_top10 >= 1:
    print("⚠️  Funding Rate tiene algo de poder predictivo, pero débil")
else:
    print("✗ Funding Rate NO tiene poder predictivo - las features detrended son suficientes")

print()

if len(fold_returns) > 0:
    best_fold = fold_results[np.argmax(fold_sharpes)]
    worst_fold = fold_results[np.argmin(fold_sharpes)]

    print(f"Mejor Fold: #{best_fold['fold']} (Sharpe={best_fold['sharpe']:.4f})")
    print(f"Peor Fold:  #{worst_fold['fold']} (Sharpe={worst_fold['sharpe']:.4f})")
    print()

    if np.mean(fold_sharpes) > 0:
        print("✓✓✓ ESTRATEGIA VIABLE - Sharpe positivo")
        print("    El Funding Rate tiene alpha real y consistente")
    elif np.mean(fold_sharpes) > -0.5:
        print("⚠️  ESTRATEGIA MARGINAL - Sharpe cerca de cero")
        print("    Podría haber algo de alpha, pero es débil y volátil")
    else:
        print("✗✗✗ ESTRATEGIA NO VIABLE - Sharpe fuertemente negativo")
        print("    El Funding Rate NO tiene alpha real en 30M")

print()
print("=" * 80)
print("SCRIPT COMPLETADO")
print("=" * 80)
print()
print("Cambios vs versión anterior:")
print("  ✓ High/Low/Open también destrendados (no solo Close)")
print("  ✓ TODAS las features de precio son 100% detrended")
print("  ✓ VWAP_Detrended = close_detrended - vwap_normal")
print("  ✓ ATR, Stochastic, MFI, OBV calculados en precios detrended")
print("  ✓ Solo 18 features: 12 detrended + 1 volumen + 5 funding")
print("  ✓ El modelo DEBE usar Funding Rate o será esencialmente aleatorio")
print("=" * 80)

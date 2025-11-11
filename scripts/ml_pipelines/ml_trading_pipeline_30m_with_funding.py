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
# ML TRADING PIPELINE 30M CON FUNDING RATE
# (Detrended Features + Funding Rate como predictores)
# ============================================================================

print("=" * 80)
print("ML TRADING PIPELINE 30M - CON FUNDING RATE")
print("=" * 80)
print()

# ============================================================================
# 1. CARGA DE DATOS CON FUNDING RATE
# ============================================================================

print("=" * 80)
print("1. CARGANDO DATOS CON FUNDING RATE")
print("=" * 80)
print()

data_file = '/Users/jhonathan/scalpingBot/eth_futures_30m_with_funding_rate.csv'

print(f"1.1 Cargando {data_file}...")
df = pd.read_csv(data_file)
df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
df = df.set_index('timestamp')

print(f"   ✓ Cargado: {len(df)} filas")
print(f"   Período: {df.index[0]} a {df.index[-1]}")
print(f"   Columnas: {list(df.columns)}")
print()

# Renombrar para consistencia
df = df.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Volume'})

# ============================================================================
# 2. DETRENDING (MISMO QUE ANTES)
# ============================================================================

print("=" * 80)
print("2. DETRENDING - PRECIO NEUTRAL A LA TENDENCIA")
print("=" * 80)
print()

print("Calculando SMA 200...")
df['SMA_200'] = df['Close'].rolling(window=200).mean()
df['Close_Detrended'] = df['Close'] - df['SMA_200']

print(f"   ✓ Detrending completado")
print(f"   Close_Detrended: Mean={df['Close_Detrended'].mean():.4f}, Std={df['Close_Detrended'].std():.4f}")
print()

# ============================================================================
# 3. FEATURE ENGINEERING (MISMO QUE ANTES + FUNDING RATE)
# ============================================================================

print("=" * 80)
print("3. FEATURE ENGINEERING - INDICADORES + FUNDING RATE")
print("=" * 80)
print()

print("Calculando indicadores técnicos...")

# RSI en precio destrendado
df['RSI_14'] = ta.rsi(df['Close_Detrended'], length=14)

# ATR en precios normales
df['ATR_14'] = ta.atr(df['High'], df['Low'], df['Close'], length=14)

# MACD en precio destrendado
macd_result = ta.macd(df['Close_Detrended'], fast=12, slow=26, signal=9)
df['MACD_12_26_9'] = macd_result['MACD_12_26_9']
df['MACDh_12_26_9'] = macd_result['MACDh_12_26_9']

# Bollinger Bands en precio destrendado
bb_result = ta.bbands(df['Close_Detrended'], length=20, std=2)
df['BBL_20_2'] = bb_result[bb_result.columns[0]]
df['BBM_20_2'] = bb_result[bb_result.columns[1]]
df['BBU_20_2'] = bb_result[bb_result.columns[2]]

# Stochastic en precios normales
stoch_result = ta.stoch(df['High'], df['Low'], df['Close'], k=14, d=3, smooth_k=3)
df['STOCHk_14_3_3'] = stoch_result['STOCHk_14_3_3']
df['STOCHd_14_3_3'] = stoch_result['STOCHd_14_3_3']

# OBV en precio destrendado
obv_result = ta.obv(df['Close_Detrended'], df['Volume'])
df['OBV'] = obv_result

# MFI en precios normales
mfi_result = ta.mfi(df['High'], df['Low'], df['Close'], df['Volume'], length=14)
df['MFI_14'] = mfi_result

# VWAP en precios normales
vwap_result = ta.vwap(df['High'], df['Low'], df['Close'], df['Volume'])
df['VWAP'] = vwap_result

# Volume Momentum
vol_fast_ema = ta.ema(df['Volume'], length=5)
vol_slow_ema = ta.ema(df['Volume'], length=20)
df['VOL_MOM'] = vol_fast_ema - vol_slow_ema

# ** NUEVO: Crear features derivadas del Funding Rate **
print("   Agregando features derivados del Funding Rate...")

# Rolling average de funding rate (últimas 8 velas = 4 horas)
df['FUNDING_RATE_MA_4H'] = df['funding_rate'].rolling(window=8).mean()

# Rolling average a 24h
df['FUNDING_RATE_MA_24H'] = df['funding_rate'].rolling(window=48).mean()

# Cambio en funding rate
df['FUNDING_RATE_DELTA'] = df['funding_rate'].diff()

# Rolling volatility del funding rate (últimas 24h)
df['FUNDING_RATE_VOL'] = df['funding_rate'].rolling(window=48).std()

print(f"   ✓ Indicadores técnicos calculados")
print(f"   ✓ Features de Funding Rate agregados")
print()

# Limpiar NaNs
df = df.fillna(method='ffill').dropna()
df = df.reset_index()

print(f"   Filas después de limpiar NaNs: {len(df)}")
print()

# ============================================================================
# 4. TRIPLE BARRERA ADAPTATIVA
# ============================================================================

print("=" * 80)
print("4. ETIQUETADO - TRIPLE BARRERA ADAPTATIVA")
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
print(f"   Total filas con target: {len(df)}")
print()

# ============================================================================
# 5. PREPARACIÓN DEL MODELO
# ============================================================================

print("=" * 80)
print("5. PREPARACIÓN DEL MODELO")
print("=" * 80)
print()

df_clean = df[df['target'] != 0].copy()
print(f"Filas después de eliminar time barriers: {len(df_clean)}")
print()

# Features
feature_cols = ['RSI_14', 'ATR_14', 'MACD_12_26_9', 'MACDh_12_26_9',
                'BBL_20_2', 'BBM_20_2', 'BBU_20_2', 'STOCHk_14_3_3', 'STOCHd_14_3_3',
                'OBV', 'MFI_14', 'VWAP', 'VOL_MOM',
                'funding_rate', 'FUNDING_RATE_MA_4H', 'FUNDING_RATE_MA_24H',
                'FUNDING_RATE_DELTA', 'FUNDING_RATE_VOL']

X = df_clean[feature_cols].copy()
y_original = df_clean['target'].copy()
y = y_original.map({1: 1, -1: 0})

print(f"X shape: {X.shape}")
print(f"y distribution: {y.value_counts().sort_index().to_dict()}")
print()

# ============================================================================
# 6. VALIDACIÓN CRUZADA TEMPORAL
# ============================================================================

print("=" * 80)
print("6. VALIDACIÓN CRUZADA TEMPORAL (5 FOLDS)")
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
# 7. RESUMEN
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
# 8. CONCLUSIÓN
# ============================================================================

print("=" * 80)
print("CONCLUSIÓN FINAL")
print("=" * 80)
print()

if len(fold_returns) > 0:
    best_fold = fold_results[np.argmax(fold_sharpes)]
    worst_fold = fold_results[np.argmin(fold_sharpes)]

    print(f"Mejor Fold: #{best_fold['fold']} (Sharpe={best_fold['sharpe']:.4f}, Retorno={best_fold['return']*100:.2f}%)")
    print(f"Peor Fold:  #{worst_fold['fold']} (Sharpe={worst_fold['sharpe']:.4f}, Retorno={worst_fold['return']*100:.2f}%)")
    print()

    if np.mean(fold_sharpes) > 0:
        print("✓ ESTRATEGIA MEJORADA: Sharpe Ratio positivo con Funding Rate")
    else:
        print("⚠ ESTRATEGIA AÚN NO VIABLE")

print()
print("=" * 80)
print("SCRIPT COMPLETADO")
print("=" * 80)
print()
print("Cambios vs versión anterior:")
print("  ✓ Agregados: funding_rate, FUNDING_RATE_MA_4H, FUNDING_RATE_MA_24H")
print("  ✓ Agregados: FUNDING_RATE_DELTA, FUNDING_RATE_VOL")
print("  ✓ Total features: 18 (13 técnicos + 5 funding-based)")
print("=" * 80)

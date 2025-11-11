import pandas as pd
import numpy as np
import pandas_ta as ta
import xgboost as xgb
import vectorbt as vbt
from sklearn.model_selection import TimeSeriesSplit
from sklearn.feature_selection import SelectKBest, mutual_info_classif
from sklearn.metrics import classification_report
from scipy.signal import argrelextrema
from scipy.stats import linregress
import talib
import warnings
warnings.filterwarnings('ignore')

# ============================================================================
# FASE 15: ESPECIALISTA BAJISTA - PURE V15 FEATURES (NO V2 CONTAMINATION)
# ============================================================================
# ARQUITECTURA: V15 Features Puro Bajista (20 features, sin V2)
# MEJORA: Eliminar "contaminación alcista" del set V2
# Selector: mutual_info_classif (no-lineal) con k=15
# Filter: (ADX > 25) & (MINUS_DI > PLUS_DI) & (ADX > ADX.shift(1))
# Target: Triple Barrera SHORT (TP: Close - 2.0×ATR, SL: Close + 1.0×ATR) - R:R 2:1
# ============================================================================

print("=" * 80)
print("FASE 15: ESPECIALISTA BAJISTA - PURE V15 FEATURES (SIN V2)")
print("Arquitectura: V15 Features Puro Bajista (~20 features)")
print("Selector: mutual_info_classif (no-lineal, k=15)")
print("Pre-Filtro: DOWN TREND + ADX Acceleration")
print("Target: Triple Barrera SHORT (TP: Close - 2.0×ATR, SL: Close + 1.0×ATR)")
print("=" * 80)
print()

# ============================================================================
# 1. CARGA DE DATOS
# ============================================================================

print("=" * 80)
print("1. CARGANDO DATOS")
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

if 'open_interest' in df.columns:
    df = df.drop('open_interest', axis=1)

df = df.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Volume'})

# ============================================================================
# 2. DETRENDING ESTRICTO
# ============================================================================

print("=" * 80)
print("2. DETRENDING ESTRICTO")
print("=" * 80)
print()

print("Calculando SMA 200...")
df['SMA_200'] = df['Close'].rolling(window=200).mean()

print("Creando precios destrendados...")
df['Close_Detrended'] = df['Close'] - df['SMA_200']
df['High_Detrended'] = df['High'] - df['SMA_200']
df['Low_Detrended'] = df['Low'] - df['SMA_200']

print("   ✓ Close_Detrended, High_Detrended, Low_Detrended")
print()

# ============================================================================
# 3. FEATURE ENGINEERING - V15 PURE BEARISH (20 FEATURES SOLO)
# ============================================================================

print("=" * 80)
print("3. FEATURE ENGINEERING - V15 PURE BEARISH (~20 FEATURES)")
print("=" * 80)
print()

close = df['Close'].values.astype(np.float64)
high = df['High'].values.astype(np.float64)
low = df['Low'].values.astype(np.float64)
open_prices = df['Open'].values.astype(np.float64)
volume = df['Volume'].values.astype(np.float64)
close_detrended = df['Close_Detrended'].values.astype(np.float64)
high_detrended = df['High_Detrended'].values.astype(np.float64)
low_detrended = df['Low_Detrended'].values.astype(np.float64)

# === CORE FILTERING/TARGET FEATURES (4 features) ===
print("   [1/7] Core Filtering Features (ADX, DMI, ATR)...")

df['ema_50'] = talib.EMA(close, timeperiod=50)
df['ema_200'] = talib.EMA(close, timeperiod=200)

# ADX y DMI (requeridas para pre-filtro y análisis)
df['adx'] = talib.ADX(high, low, close, timeperiod=14)
df['plus_di'] = talib.PLUS_DI(high, low, close, timeperiod=14)
df['minus_di'] = talib.MINUS_DI(high, low, close, timeperiod=14)

# ATR (para análisis de volatilidad)
df['atr'] = talib.ATR(high, low, close, timeperiod=14)
df['atr_pct'] = (df['atr'] / df['Close']) * 100

print("      ✓ 4 core features (ADX, PLUS_DI, MINUS_DI, ATR)")

# === V13 BEARISH PROVEN FEATURES (5 features) ===
print("   [2/7] V13-Bearish Proven Features...")

df['dist_from_EMA_100'] = df['Close'] - ta.ema(df['Close'], 100)
df['dist_from_EMA_50'] = df['Close'] - df['ema_50']
df['RSI_is_bearish'] = (talib.RSI(close_detrended, timeperiod=14) < 40).astype(int)

obv_values = ta.obv(df['Close'], df['Volume'])
obv_slope = []
for i in range(len(df)):
    if i >= 10:
        x = np.arange(10)
        y = obv_values.iloc[i-10:i].values
        if len(y) == 10:
            slope, _, _, _, _ = linregress(x, y)
            obv_slope.append(slope)
        else:
            obv_slope.append(0)
    else:
        obv_slope.append(0)
df['OBV_slope_10'] = obv_slope

# Bearish engulfing detection
def detect_bearish_engulfing(df):
    df['is_bearish_engulfing'] = 0
    for i in range(1, len(df)):
        body = abs(df['Close'].iloc[i] - df['Open'].iloc[i])
        if i > 0:
            prev_body = abs(df['Close'].iloc[i-1] - df['Open'].iloc[i-1])
            if (df['Open'].iloc[i] > df['Close'].iloc[i-1] and
                df['Close'].iloc[i] < df['Open'].iloc[i-1] and
                body > prev_body and df['Close'].iloc[i] < df['Open'].iloc[i]):
                df.loc[df.index[i], 'is_bearish_engulfing'] = 1
    return df

detect_bearish_engulfing(df)

print("      ✓ 5 V13-bearish features (EMA distances, RSI, OBV slope, engulfing)")

# === RAW OSCILLATORS (4 features) ===
print("   [3/7] Raw Oscillators (RSI, MFI, CCI)...")

df['RSI_14'] = talib.RSI(close_detrended, timeperiod=14)

mfi_result = ta.mfi(df['High_Detrended'], df['Low_Detrended'], df['Close_Detrended'], df['Volume'], length=14)
df['MFI_14'] = mfi_result

cci_result = ta.cci(df['High'], df['Low'], df['Close'], length=14)
df['CCI_14'] = cci_result if cci_result is not None else 0

print("      ✓ 4 raw oscillators (RSI, MFI, CCI + MACD next)")

# === MOMENTUM (1 feature) ===
print("   [4/7] Momentum Features...")

df['macd_temp'], df['macd_signal_temp'], df['MACD_hist'] = talib.MACD(close_detrended, fastperiod=12, slowperiod=26, signalperiod=9)

print("      ✓ 1 momentum feature (MACD histogram)")

# === VOLATILITY (2 features) ===
print("   [5/7] Volatility Features...")

df['bb_upper'], df['bb_middle'], df['bb_lower'] = talib.BBANDS(close_detrended, timeperiod=20, nbdevup=2, nbdevdn=2, matype=0)
df['BBands_bandwidth'] = ((df['bb_upper'] - df['bb_lower']) / (df['bb_middle'].abs() + 1e-10)) * 100
df['BBands_percent'] = ((close_detrended - df['bb_lower']) / (df['bb_upper'] - df['bb_lower'] + 1e-10))

print("      ✓ 2 volatility features (Bollinger Bands width & percent)")

# === BEARISH CANDLESTICK PATTERNS (2 features) ===
print("   [6/7] Bearish Candlestick Patterns...")

# Shooting Star: Upper long wick, small body near bottom
df['shooting_star'] = 0
for i in range(len(df)):
    candle_range = df['High'].iloc[i] - df['Low'].iloc[i]
    body = abs(df['Close'].iloc[i] - df['Open'].iloc[i])
    upper_wick = df['High'].iloc[i] - max(df['Close'].iloc[i], df['Open'].iloc[i])
    lower_wick = min(df['Close'].iloc[i], df['Open'].iloc[i]) - df['Low'].iloc[i]

    # Shooting star: long upper wick, small body, small lower wick
    if upper_wick > body * 2 and lower_wick < body * 0.5 and body < candle_range * 0.3:
        df.loc[df.index[i], 'shooting_star'] = 1

# Three Black Crows: 3 consecutive red candles each lower
df['three_black_crows'] = 0
for i in range(2, len(df)):
    if (df['Close'].iloc[i] < df['Open'].iloc[i] and  # Red candle
        df['Close'].iloc[i-1] < df['Open'].iloc[i-1] and
        df['Close'].iloc[i-2] < df['Open'].iloc[i-2] and
        df['Close'].iloc[i] < df['Close'].iloc[i-1] and  # Each lower
        df['Close'].iloc[i-1] < df['Close'].iloc[i-2]):
        df.loc[df.index[i], 'three_black_crows'] = 1

print("      ✓ 2 bearish candlestick patterns (Shooting Star, Three Black Crows)")

# === DISTRIBUTION (1 feature) ===
print("   [7/7] Distribution Features...")

ad_line = ta.ad(df['High'], df['Low'], df['Close'], df['Volume'])
df['ad_line'] = ad_line if ad_line is not None else 0

print("      ✓ 1 distribution feature (Chaikin A/D Line)")

print()
print(f"   ✅ TOTAL: ~20 FEATURES V15 PURE BEARISH (SIN V2 CONTAMINATION)")
print()

df = df.fillna(method='ffill').dropna()
df = df.reset_index()

print(f"Filas después de limpiar NaNs: {len(df)}")
print()

# ============================================================================
# 4. ETIQUETADO - TRIPLE BARRERA SHORT (R:R 2:1)
# ============================================================================

print("=" * 80)
print("4. ETIQUETADO - TRIPLE BARRERA FASE 15 (SHORT - R:R 2:1)")
print("=" * 80)
print()

print("Calculando ATR para barreras...")
df['ATR_14_for_barriers'] = ta.atr(df['High'], df['Low'], df['Close'], length=14)

TP_ATR_MULTIPLIER = 2.0
SL_ATR_MULTIPLIER = 1.0
N_BARS_FUTURE = 24

print(f"Parámetros Fase 15: TP={TP_ATR_MULTIPLIER}x ATR, SL={SL_ATR_MULTIPLIER}x ATR (R:R 2:1)")
print(f"                   Time barrier={N_BARS_FUTURE} velas")
print()

print("Calculando targets...")

close_arr = df['Close'].values
atr_arr = df['ATR_14_for_barriers'].values
n_rows = len(df)

targets = np.full(n_rows - N_BARS_FUTURE, np.nan)

tp_levels = close_arr[:-N_BARS_FUTURE] - (atr_arr[:-N_BARS_FUTURE] * TP_ATR_MULTIPLIER)
sl_levels = close_arr[:-N_BARS_FUTURE] + (atr_arr[:-N_BARS_FUTURE] * SL_ATR_MULTIPLIER)

count_tp = 0
count_sl = 0
count_time = 0

for i in range(len(targets)):
    future_prices = close_arr[i+1:i+N_BARS_FUTURE+1]

    if (future_prices <= tp_levels[i]).any():
        targets[i] = 1
        count_tp += 1
    elif (future_prices >= sl_levels[i]).any():
        targets[i] = -1
        count_sl += 1
    else:
        targets[i] = 0
        count_time += 1

df['target'] = np.nan
df.iloc[:len(targets), df.columns.get_loc('target')] = targets
df = df.dropna(subset=['target'])

print(f"   TP hits (Ganancias): {count_tp}")
print(f"   SL hits (Pérdidas):  {count_sl}")
print(f"   Time barriers:       {count_time}")
print(f"   Total filas:         {len(df)}")
print()

# ============================================================================
# 5. PRE-FILTRADO CON ADX ACCELERATION (ANTI-WHIPSAW)
# ============================================================================

print("=" * 80)
print("5. PRE-FILTRADO CON ADX ACCELERATION (ANTI-WHIPSAW)")
print("=" * 80)
print()

ADX_THRESHOLD = 25

df['adx_prev'] = df['adx'].shift(1)

print(f"Condición de Pre-Filtro:")
print(f"  (ADX > {ADX_THRESHOLD}) & (MINUS_DI > PLUS_DI) & (ADX > ADX.shift(1))")
print(f"  ↓")
print(f"  Detecta tendencias bajistas EN FORTALECIMIENTO (no agotamiento)")
print()

bearish_regime_mask = (
    (df['adx'] > ADX_THRESHOLD) &
    (df['minus_di'] > df['plus_di']) &
    (df['adx'] > df['adx_prev'])
)

total_rows = len(df)
bearish_rows = bearish_regime_mask.sum()
neutral_rows = total_rows - bearish_rows

print(f"Filas totales:                    {total_rows}")
print(f"Filas con DOWN TREND (base):      ~{int(total_rows * 0.22)} (estimado 22%)")
print(f"Filas con DOWN TREND + ACELERACIÓN: {bearish_rows} ({bearish_rows/total_rows*100:.1f}%)")
print(f"Filas filtradas por aceleración:  {neutral_rows} ({neutral_rows/total_rows*100:.1f}%)")
print()

df_bearish = df[bearish_regime_mask].copy()

print(f"Dataset después de pre-filtrar: {len(df_bearish)} filas")
print()

df_clean = df_bearish[df_bearish['target'] != 0].copy()

print(f"Filas después de eliminar time barriers: {len(df_clean)}")

tp_count = (df_clean['target'] == 1).sum()
sl_count = (df_clean['target'] == -1).sum()
print(f"  TP (Ganancias): {tp_count}")
print(f"  SL (Pérdidas):  {sl_count}")
if tp_count > 0:
    print(f"  Ratio SL/TP: {sl_count/tp_count:.2f}x")
print()

# ============================================================================
# 6. PREPARACIÓN DE DATOS - V15 PURE (20 FEATURES SOLO)
# ============================================================================

print("=" * 80)
print("6. PREPARACIÓN DE DATOS - V15 PURE BEARISH (~20 FEATURES)")
print("=" * 80)
print()

# List of V15 features (no V2 contamination)
v15_features = [
    # Core (4)
    'adx', 'plus_di', 'minus_di', 'atr',
    # V13-Bearish Proven (5)
    'dist_from_EMA_100', 'dist_from_EMA_50', 'RSI_is_bearish', 'OBV_slope_10', 'is_bearish_engulfing',
    # Raw Oscillators (4)
    'RSI_14', 'MFI_14', 'CCI_14',
    # Momentum (1)
    'MACD_hist',
    # Volatility (2)
    'BBands_bandwidth', 'BBands_percent',
    # Bearish Candlestick Patterns (2)
    'shooting_star', 'three_black_crows',
    # Distribution (1)
    'ad_line'
]

feature_cols = [col for col in v15_features if col in df_clean.columns]

print(f"Features V15 seleccionadas: {len(feature_cols)}")
print(f"  ✓ Core: 4 features")
print(f"  ✓ V13-Bearish Proven: 5 features")
print(f"  ✓ Raw Oscillators: 4 features")
print(f"  ✓ Momentum: 1 feature")
print(f"  ✓ Volatility: 2 features")
print(f"  ✓ Bearish Candlestick Patterns: 2 features")
print(f"  ✓ Distribution: 1 feature")
print(f"  Total: {len(feature_cols)} features (Pure V15 Bearish)")
print()

X_full = df_clean[feature_cols].copy()
y_original = df_clean['target'].copy()
y = y_original.map({1: 1, -1: 0})

print(f"X shape: {X_full.shape}")
print(f"y distribution: {y.value_counts().sort_index().to_dict()}")
print()

# ============================================================================
# 7. VALIDACIÓN CRUZADA TEMPORAL - V15 PURE + mutual_info (k=15)
# ============================================================================

print("=" * 80)
print("7. VALIDACIÓN CRUZADA TEMPORAL (5 FOLDS) - V15 PURE BEARISH")
print("   Usando ~20 Features V15 → SelectKBest(mutual_info, k=15) → XGBoost")
print("   Training/Testing SOLO en DOWN TREND con aceleración ADX")
print("=" * 80)
print()

N_SPLITS = 5
K_BEST = min(15, len(feature_cols))  # k=15 or less if fewer features available
tscv = TimeSeriesSplit(n_splits=N_SPLITS)

fold_results = []
fold_accuracies = []
fold_sharpes = []
fold_returns = []
all_selected_features = []

for fold_idx, (train_idx, test_idx) in enumerate(tscv.split(X_full), 1):
    print(f"\n{'='*80}")
    print(f"FOLD {fold_idx}/{N_SPLITS}")
    print(f"{'='*80}")

    X_train_fold = X_full.iloc[train_idx]
    X_test_fold = X_full.iloc[test_idx]
    y_train_fold = y.iloc[train_idx]
    y_test_fold = y.iloc[test_idx]

    print(f"Train: {len(X_train_fold)} | Test: {len(X_test_fold)}")
    print(f"Features: {X_train_fold.shape[1]} (antes de SelectKBest)")

    tp_train = (y_train_fold == 1).sum()
    sl_train = (y_train_fold == 0).sum()

    if tp_train > 0:
        ratio_desequilibrio = sl_train / tp_train
    else:
        ratio_desequilibrio = 1.0

    print(f"Train distribution - TP: {tp_train}, SL: {sl_train}")
    print(f"Ratio desequilibrio (SL/TP): {ratio_desequilibrio:.2f}x")
    print()

    print(f"   Ejecutando SelectKBest(k={K_BEST}, score_func=mutual_info_classif)...")

    selector = SelectKBest(score_func=mutual_info_classif, k=K_BEST)
    X_train_selected = selector.fit_transform(X_train_fold, y_train_fold)
    X_test_selected = selector.transform(X_test_fold)

    selected_feature_indices = selector.get_support(indices=True)
    selected_feature_names = [feature_cols[i] for i in selected_feature_indices]
    all_selected_features.append(selected_feature_names)

    print(f"   ✓ {K_BEST} features seleccionadas de {len(feature_cols)}")
    print(f"      Seleccionadas: {', '.join(selected_feature_names[:5])}..." if len(selected_feature_names) > 5 else f"      Seleccionadas: {', '.join(selected_feature_names)}")

    print("   Entrenando XGBoost con scale_pos_weight ajustado...")

    model_fold = xgb.XGBClassifier(
        use_label_encoder=False,
        eval_metric='logloss',
        n_estimators=100,
        max_depth=3,
        learning_rate=0.05,
        reg_lambda=1.5,
        reg_alpha=0.5,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=42,
        scale_pos_weight=ratio_desequilibrio,
        verbosity=0
    )

    model_fold.fit(X_train_selected, y_train_fold)
    print("   ✓ XGBoost entrenado")

    y_pred_fold = model_fold.predict(X_test_selected)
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
        print(f"Total Trades: {stats_fold['Total Trades']}")
        print(f"Max Drawdown: {stats_fold['Max Drawdown [%]']:.2f}%")

        fold_results.append({
            'fold': fold_idx,
            'accuracy': accuracy,
            'return': stats_fold['Total Return [%]'],
            'sharpe': sharpe_ratio,
            'win_rate': stats_fold['Win Rate [%]'],
            'profit_factor': stats_fold['Profit Factor'],
            'trades': stats_fold['Total Trades'],
            'max_drawdown': stats_fold['Max Drawdown [%]']
        })

    except Exception as e:
        print(f"   Error en vectorbt: {e}")
        fold_results.append({
            'fold': fold_idx,
            'accuracy': accuracy,
            'return': 0,
            'sharpe': 0,
            'win_rate': 0,
            'profit_factor': 0,
            'trades': 0,
            'max_drawdown': 0
        })

print()

# ============================================================================
# 8. RESUMEN DE RESULTADOS
# ============================================================================

print("=" * 80)
print("RESUMEN DE VALIDACIÓN CRUZADA - FASE 15 PURE BEARISH V15")
print("=" * 80)
print()

results_df = pd.DataFrame(fold_results)
print(results_df.to_string(index=False))
print()

avg_accuracy = results_df['accuracy'].mean()
avg_return = results_df['return'].mean()
avg_sharpe = results_df['sharpe'].mean()
avg_win_rate = results_df['win_rate'].mean()
avg_profit_factor = results_df['profit_factor'].mean()
avg_trades = results_df['trades'].mean()
avg_drawdown = results_df['max_drawdown'].mean()
std_return = results_df['return'].std()

print("PROMEDIOS DE 5 FOLDS (V15 PURE BEARISH):")
print(f"  Accuracy:           {avg_accuracy:.2%}")
print(f"  Retorno Total:      {avg_return:.2f}%")
print(f"  Sharpe Ratio:       {avg_sharpe:.4f}")
print(f"  Desviación Estándar:{std_return:.2f}%")
print(f"  Total Trades (avg): {avg_trades:.0f}")
print(f"  Max Drawdown (avg): {avg_drawdown:.2f}%")
print()

print("=" * 80)
print("COMPARATIVA: FASE 14 (V2+V13 con mutual_info) vs FASE 15 (V15 Pure)")
print("=" * 80)
print()

print(f"FASE 14 (V2+V13, mutual_info, k=30):")
print(f"  Sharpe:     -1.0488 ❌")
print(f"  Retorno:    -0.17% ❌")
print(f"  Win Rate:   39.70% ❌")
print(f"  Drawdown:   -17.13% ⚠️")
print()

print(f"FASE 15 (V15 Pure Bearish, mutual_info, k=15):")
print(f"  Sharpe:     {avg_sharpe:.4f} {'✅' if avg_sharpe > 0 else '❌'}")
print(f"  Retorno:    {avg_return:.2f}% {'✅' if avg_return > 0 else '❌'}")
print(f"  Win Rate:   {avg_win_rate:.2f}% {'✅' if avg_win_rate > 50 else '❌'}")
print(f"  Drawdown:   {avg_drawdown:.2f}% {'✅' if avg_drawdown > -15 else '⚠️'}")
print()

improvement_sharpe = avg_sharpe - (-1.0488)
improvement_return = avg_return - (-0.17)

print(f"MEJORA vs FASE 14:")
print(f"  Sharpe: {improvement_sharpe:+.4f} ({improvement_sharpe/(-1.0488)*100:+.1f}%)")
print(f"  Retorno: {improvement_return:+.2f}% ({improvement_return/(-0.17)*100:+.1f}% if -0.17 != 0 else 'N/A')")
print()

print("=" * 80)
print("FASE 15: ESPECIALISTA BAJISTA - PURE V15 FEATURES - COMPLETADA")
print("=" * 80)
print()

print("Arquitectura Fase 15 (Pure V15 Bearish):")
print("  • Features Base: V15 Pure (~20 features, SIN V2 contamination)")
print("  • Selector: mutual_info_classif (no-lineal, k=15)")
print("  • Filtro BASE: (ADX > 25) & (MINUS_DI > PLUS_DI)")
print("  • Filtro ANTI-WHIPSAW: (ADX > ADX.shift(1))")
print("  • Target: Triple Barrera SHORT (TP: Close - 2.0x ATR, SL: Close + 1.0x ATR)")
print()

print("Set V15 Pure Bearish Composition:")
print("  • Core (4): ADX, PLUS_DI, MINUS_DI, ATR")
print("  • V13-Bearish Proven (5): EMA distances, RSI bearish, OBV slope, engulfing")
print("  • Raw Oscillators (4): RSI, MFI, CCI")
print("  • Momentum (1): MACD histogram")
print("  • Volatility (2): Bollinger Bands width & percent")
print("  • Bearish Candlestick Patterns (2): Shooting Star, Three Black Crows")
print("  • Distribution (1): Chaikin A/D Line")
print(f"  Total: {len(feature_cols)} features")
print()

print("Hipótesis Probada:")
print("  HIPÓTESIS: V2 (82 features) contamina especialista bajista")
print("  FASE 14: V2 + V13 con mutual_info = Sharpe -1.05")
print("  FASE 15: V15 Pure (sin V2) = Sharpe " + f"{avg_sharpe:.4f}")
print("  Resultado: {'✅ V15 Pure es mejor' if avg_sharpe > -1.0488 else '❌ V15 Pure no mejoró'}")
print()

print("Métricas Finales (Fase 15 - Pure V15 Bearish):")
print(f"  Sharpe:     {avg_sharpe:.4f}")
print(f"  Retorno:    {avg_return:.2f}%")
print(f"  Win Rate:   {avg_win_rate:.2f}%")
print(f"  Drawdown:   {avg_drawdown:.2f}%")
print(f"  Trades:     {avg_trades:.0f}")
print()

print("=" * 80)

import pandas as pd
import numpy as np
import pandas_ta as ta
import xgboost as xgb
import vectorbt as vbt
from sklearn.model_selection import TimeSeriesSplit
from sklearn.feature_selection import RFE
from scipy.signal import argrelextrema
import talib
import warnings
warnings.filterwarnings('ignore')

# ============================================================================
# ML TRADING PIPELINE ETH 1H - OPTIMIZED (FASE 1 + RFE)
# ============================================================================
# Arquitectura: 70 Features + RFE(30) + Triple Barrera Original + XGBoost
# Objetivo: Estabilizar Sharpe +0.54 eliminando ruido con RFE
# ============================================================================

print("=" * 80)
print("ML TRADING PIPELINE ETH 1H - OPTIMIZED (FASE 1 + RFE)")
print("Arquitectura: 70 Features → RFE(30) + Triple Barrera Original + XGBoost")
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
    print("   ✓ open_interest eliminado")
    print()

df = df.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Volume'})

# ============================================================================
# 2. DETRENDING
# ============================================================================

print("=" * 80)
print("2. DETRENDING - OHLC DESTRENDADOS")
print("=" * 80)
print()

df['SMA_200'] = df['Close'].rolling(window=200).mean()
df['Close_Detrended'] = df['Close'] - df['SMA_200']
df['High_Detrended'] = df['High'] - df['SMA_200']
df['Low_Detrended'] = df['Low'] - df['SMA_200']

print(f"   ✓ Precios destrendados (SMA 200)")
print()

# ============================================================================
# 3. FEATURE ENGINEERING - 70 FEATURES
# ============================================================================

print("=" * 80)
print("3. FEATURE ENGINEERING - 70 FEATURES")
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

# TA-LIB CORE
print("   [1/9] TA-Lib Core...")
df['ema_9'] = talib.EMA(close, timeperiod=9)
df['ema_21'] = talib.EMA(close, timeperiod=21)
df['ema_50'] = talib.EMA(close, timeperiod=50)
df['ema_200'] = talib.EMA(close, timeperiod=200)
df['macd'], df['macd_signal'], df['macd_hist'] = talib.MACD(close_detrended, fastperiod=12, slowperiod=26, signalperiod=9)
df['rsi'] = talib.RSI(close_detrended, timeperiod=14)
df['atr'] = talib.ATR(high, low, close, timeperiod=14)
df['atr_pct'] = (df['atr'] / df['Close']) * 100
df['bb_upper'], df['bb_middle'], df['bb_lower'] = talib.BBANDS(close_detrended, timeperiod=20, nbdevup=2, nbdevdn=2, matype=0)
df['bb_width'] = ((df['bb_upper'] - df['bb_lower']) / (df['bb_middle'].abs() + 1e-10)) * 100
df['bb_position'] = ((df['Close_Detrended'] - df['bb_lower']) / (df['bb_upper'] - df['bb_lower'] + 1e-10))
df['adx'] = talib.ADX(high, low, close, timeperiod=14)
df['plus_di'] = talib.PLUS_DI(high, low, close, timeperiod=14)
df['minus_di'] = talib.MINUS_DI(high, low, close, timeperiod=14)

# PATRONES TÉCNICOS
print("   [2/9] Patrones Técnicos...")

def detect_double_top_bottom(df, window=30, tolerance=0.015):
    df['double_top'] = 0
    df['double_bottom'] = 0
    peaks_idx = argrelextrema(df['High'].values, np.greater, order=window//3)[0]
    troughs_idx = argrelextrema(df['Low'].values, np.less, order=window//3)[0]
    for i in range(len(peaks_idx) - 1):
        idx1, idx2 = peaks_idx[i], peaks_idx[i+1]
        if idx2 >= len(df) or idx2 - idx1 > window:
            continue
        if abs(df['High'].iloc[idx1] - df['High'].iloc[idx2]) / df['High'].iloc[idx1] < tolerance:
            df.loc[df.index[idx2:min(idx2+window//2, len(df))], 'double_top'] = 1
    for i in range(len(troughs_idx) - 1):
        idx1, idx2 = troughs_idx[i], troughs_idx[i+1]
        if idx2 >= len(df) or idx2 - idx1 > window:
            continue
        if abs(df['Low'].iloc[idx1] - df['Low'].iloc[idx2]) / df['Low'].iloc[idx1] < tolerance:
            df.loc[df.index[idx2:min(idx2+window//2, len(df))], 'double_bottom'] = 1
    return df

def detect_support_resistance(df, window=100, tolerance=0.02):
    df['near_support'] = 0
    df['near_resistance'] = 0
    df['support_strength'] = 0.0
    df['resistance_strength'] = 0.0
    for i in range(window, len(df)):
        current_price = df['Close'].iloc[i]
        window_data = df.iloc[i-window:i]
        support_levels = window_data.nsmallest(10, 'Low')['Low'].values
        resistance_levels = window_data.nlargest(10, 'High')['High'].values
        for support in support_levels:
            if abs(current_price - support) / support < tolerance:
                df.loc[df.index[i], 'near_support'] = 1
                touches = np.sum(np.abs(window_data['Low'].values - support) / support < tolerance)
                df.loc[df.index[i], 'support_strength'] = touches / 10
                break
        for resistance in resistance_levels:
            if abs(current_price - resistance) / resistance < tolerance:
                df.loc[df.index[i], 'near_resistance'] = 1
                touches = np.sum(np.abs(window_data['High'].values - resistance) / resistance < tolerance)
                df.loc[df.index[i], 'resistance_strength'] = touches / 10
                break
    return df

def detect_ma_crossover(df):
    df['golden_cross'] = ((df['ema_50'] > df['ema_200']) & (df['ema_50'].shift(1) <= df['ema_200'].shift(1))).astype(int)
    df['death_cross'] = ((df['ema_50'] < df['ema_200']) & (df['ema_50'].shift(1) >= df['ema_200'].shift(1))).astype(int)
    df['ma_cross_short_bull'] = ((df['ema_9'] > df['ema_21']) & (df['ema_9'].shift(1) <= df['ema_21'].shift(1))).astype(int)
    df['ma_cross_short_bear'] = ((df['ema_9'] < df['ema_21']) & (df['ema_9'].shift(1) >= df['ema_21'].shift(1))).astype(int)
    df['price_above_ema50'] = (df['Close'] > df['ema_50']).astype(int)
    df['price_above_ema200'] = (df['Close'] > df['ema_200']).astype(int)
    df['ma_separation'] = ((df['ema_50'] - df['ema_200']) / (df['ema_200'].abs() + 1e-10)) * 100
    return df

df = detect_double_top_bottom(df)
df = detect_support_resistance(df)
df = detect_ma_crossover(df)

# VELAS JAPONESAS
print("   [3/9] Velas Japonesas...")
df['cdl_hammer'] = talib.CDLHAMMER(open_prices, high, low, close)
df['cdl_shooting_star'] = talib.CDLSHOOTINGSTAR(open_prices, high, low, close)
df['cdl_engulfing'] = talib.CDLENGULFING(open_prices, high, low, close)
df['cdl_morning_star'] = talib.CDLMORNINGSTAR(open_prices, high, low, close)
df['cdl_evening_star'] = talib.CDLEVENINGSTAR(open_prices, high, low, close)
df['cdl_three_white_soldiers'] = talib.CDL3WHITESOLDIERS(open_prices, high, low, close)
df['cdl_three_black_crows'] = talib.CDL3BLACKCROWS(open_prices, high, low, close)

# FEATURES COMPUESTAS Y AVANZADAS
print("   [4/9] Features Temporales...")
df['hour'] = df.index.hour
df['day_of_week'] = df.index.dayofweek
df['is_weekend'] = (df.index.dayofweek >= 5).astype(int)
df['momentum_4h'] = df['Close'].pct_change(4) * 100
df['volatility_24h'] = df['Close'].rolling(window=24).std() / df['Close'].rolling(window=24).mean()

print("   [5/9] Features Compuestas...")
df['momentum_score'] = (df['Close'].pct_change(1).rank(pct=True) * 0.3 + df['Close'].pct_change(4).rank(pct=True) * 0.4 + df['macd_hist'].rank(pct=True) * 0.3)
df['trend_strength'] = ((df['ema_9'] - df['ema_200']) / (df['ema_200'].abs() + 1e-10)) * 100
df['trend_consistency'] = df['trend_strength'].rolling(12).std()
df['volume_surge'] = ((df['Volume'] > df['Volume'].rolling(24).mean() * 1.5) & (df['Close'] > df['Open'])).astype(int)
df['distance_to_ema200'] = ((df['Close'] - df['ema_200']) / (df['ema_200'].abs() + 1e-10)) * 100
df['distance_to_bb_upper'] = ((df['bb_upper'] - df['Close']) / (df['Close'].abs() + 1e-10)) * 100
df['distance_to_bb_lower'] = ((df['Close'] - df['bb_lower']) / (df['Close'].abs() + 1e-10)) * 100
df['volatility_regime'] = pd.qcut(df['atr_pct'], q=3, labels=[0, 1, 2], duplicates='drop').astype(float).fillna(1.0)

print("   [6/9] Features de Interacción...")
df['candle_body'] = abs(df['Close'] - df['Open'])
df['candle_range'] = df['High'] - df['Low']
df['candle_body_pct'] = (df['candle_body'] / (df['candle_range'] + 1e-10))
df['close_position'] = ((df['Close'] - df['Low']) / (df['candle_range'] + 1e-10))
vol_fast_ema = ta.ema(df['Volume'], length=5)
vol_slow_ema = ta.ema(df['Volume'], length=20)
df['vol_mom'] = vol_fast_ema - vol_slow_ema

print("   [7/9] Interacciones No Lineales...")
df['volume_ma_24'] = df['Volume'].rolling(24).mean()
df['volume_ratio'] = df['Volume'] / (df['volume_ma_24'] + 1e-10)
df['momentum_volatility_adjusted'] = (df['rsi'] * df['atr_pct'] * df['volume_ratio']).rank(pct=True)
df['trend_volume_power'] = (np.sign(df['macd_hist']) * np.abs(df['macd_hist']) ** 0.5 * df['volume_ratio'] ** 0.3)
df['rsi_acceleration'] = (df['rsi'].diff() - df['rsi'].diff().shift(1))
df['trend_persistence'] = df['macd_hist'].rolling(10).apply(lambda x: (x > 0).sum() / len(x) if len(x) > 0 else 0.5)
df['momentum_cycle'] = (np.sin(2 * np.pi * df['rsi'] / 100) * df['atr_pct'])

print("   [8/9] Microestructura...")
df['body_to_upper_wick'] = (df['candle_body'] / (df['High'] - df[['Open', 'Close']].max(axis=1) + 1e-10))
df['body_to_lower_wick'] = (df['candle_body'] / (df[['Open', 'Close']].min(axis=1) - df['Low'] + 1e-10))
df['candle_symmetry'] = 1 - abs((df['High'] - df['Close']) - (df['Close'] - df['Low'])) / (df['candle_range'] + 1e-10)
df['bullish_sequence'] = ((df['Close'] > df['Open']) & (df['Close'].shift(1) > df['Open'].shift(1))).astype(int)
df['sequence_momentum'] = (df['Close'].pct_change() + df['Close'].pct_change().shift(1)) / 2
df['buying_pressure'] = np.where(df['Close'] > df['Open'], df['Volume'] * (df['Close'] - df['Open']) / (df['candle_range'] + 1e-10), 0)
df['selling_pressure'] = np.where(df['Close'] < df['Open'], df['Volume'] * (df['Open'] - df['Close']) / (df['candle_range'] + 1e-10), 0)
df['pressure_balance'] = (df['buying_pressure'].rolling(10).sum() / (df['selling_pressure'].rolling(10).sum() + 1e-10))
df['effective_volume'] = df['Volume'] * df['candle_range'] / (df['Close'] + 1e-10)

bullish_signals = [df['rsi'] > 50, df['macd_hist'] > 0, df['Close'] > df['ema_50'], df['adx'] > 25, df['volume_ratio'] > 1]
df['bullish_alignment'] = sum(bullish_signals)
df['alignment_strength'] = ((df['rsi'] - 50) / 50 * 0.2 + df['macd_hist'].rank(pct=True) * 0.3 + ((df['Close'] / df['ema_50']) - 1) * 100 * 0.2 + (df['adx'] / 100) * 0.15 + (df['volume_ratio'] - 1) * 0.15)
df['bullish_exhaustion'] = ((df['rsi'] > 70) & (df['rsi'].diff() < 0) & (df['volume_ratio'] < 1)).astype(int)
df['momentum_decay'] = ((df['macd_hist'] - df['macd_hist'].rolling(3).mean()) / (df['macd_hist'].rolling(10).std() + 1e-10))

print("   [9/9] Funding Rate y Stochastic...")
df['FUNDING_RATE_MA_4H'] = df['funding_rate'].rolling(window=4).mean()
df['FUNDING_RATE_MA_24H'] = df['funding_rate'].rolling(window=24).mean()
df['FUNDING_RATE_DELTA'] = df['funding_rate'].diff()
df['FUNDING_RATE_VOL'] = df['funding_rate'].rolling(window=24).std()
stoch_result = ta.stoch(df['High_Detrended'], df['Low_Detrended'], df['Close_Detrended'], k=14, d=3, smooth_k=3)
df['STOCHk_14_3_3'] = stoch_result['STOCHk_14_3_3']
df['STOCHd_14_3_3'] = stoch_result['STOCHd_14_3_3']
mfi_result = ta.mfi(df['High_Detrended'], df['Low_Detrended'], df['Close_Detrended'], df['Volume'], length=14)
df['MFI_14'] = mfi_result

df = df.fillna(method='ffill').dropna()
print(f"   ✓ 70+ Features creadas")
print()

# ============================================================================
# 4. TRIPLE BARRERA ORIGINAL (REVERTIDO)
# ============================================================================

print("=" * 80)
print("4. ETIQUETADO - TRIPLE BARRERA ORIGINAL (REVERTIDO A FASE 1)")
print("=" * 80)
print()

df['ATR_14_for_barriers'] = ta.atr(df['High'], df['Low'], df['Close'], length=14)

TP_ATR_MULTIPLIER = 2.0
SL_ATR_MULTIPLIER = 1.0
N_BARS_FUTURE = 24

print(f"Parámetros: TP={TP_ATR_MULTIPLIER}x ATR, SL={SL_ATR_MULTIPLIER}x ATR, Time={N_BARS_FUTURE}v")
print()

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
# 5. PREPARACIÓN - RFE FEATURE SELECTION
# ============================================================================

print("=" * 80)
print("5. PREPARACIÓN - RFE FEATURE SELECTION")
print("=" * 80)
print()

all_feature_cols = [col for col in df.columns if col not in ['timestamp', 'Open', 'High', 'Low', 'Close', 'Volume', 'SMA_200', 'Close_Detrended', 'High_Detrended', 'Low_Detrended', 'ATR_14_for_barriers', 'target', 'signal_strength']]

available_features = [f for f in all_feature_cols if f in df.columns]
available_features = list(dict.fromkeys(available_features))

X_all = df[available_features].copy()
y_all = df['target'].copy().map({1: 1, -1: 0})

# Limpiar NaNs
valid_idx = y_all.notna()
X_all = X_all[valid_idx]
y_all = y_all[valid_idx]

print(f"Features disponibles: {len(available_features)}")
print(f"y distribution: {y_all.value_counts().to_dict()}")
print()

# ============================================================================
# 6. VALIDACIÓN CRUZADA TEMPORAL CON RFE
# ============================================================================

print("=" * 80)
print("6. VALIDACIÓN CRUZADA TEMPORAL (5 FOLDS) CON RFE")
print("=" * 80)
print()
print("Arquitectura: RFE(XGBoost, 30 features) + XGBoost final")
print()

N_SPLITS = 5
tscv = TimeSeriesSplit(n_splits=N_SPLITS)

fold_results = []
fold_accuracies = []
fold_sharpes = []
fold_returns = []

for fold_idx, (train_idx, test_idx) in enumerate(tscv.split(X_all), 1):
    print(f"\n{'='*80}")
    print(f"FOLD {fold_idx}/{N_SPLITS}")
    print(f"{'='*80}")

    X_train_all = X_all.iloc[train_idx]
    X_test_all = X_all.iloc[test_idx]
    y_train = y_all.iloc[train_idx]
    y_test = y_all.iloc[test_idx]

    print(f"Train: {len(X_train_all)} | Test: {len(X_test_all)}")
    print(f"y_train distribution: {y_train.value_counts().to_dict()}")

    # === RFE: Usa XGBoost para encontrar las mejores 30 features ===
    print("   Ejecutando RFE(XGBoost, n_features=30)...")

    ratio_desequilibrio = (y_train == 0).sum() / ((y_train == 1).sum() + 1e-10)

    xgb_rfe = xgb.XGBClassifier(
        use_label_encoder=False,
        eval_metric='logloss',
        n_estimators=100,
        max_depth=5,
        learning_rate=0.1,
        random_state=42,
        scale_pos_weight=ratio_desequilibrio,
        verbosity=0
    )

    selector = RFE(estimator=xgb_rfe, n_features_to_select=30, step=0.1)
    selector.fit(X_train_all, y_train)

    X_train_selected = selector.transform(X_train_all)
    X_test_selected = selector.transform(X_test_all)

    selected_feature_names = np.array(available_features)[selector.get_support()].tolist()
    print(f"   ✓ Features seleccionadas: {len(selected_feature_names)}")
    print(f"      {', '.join(selected_feature_names[:5])}...")

    # === MODELO FINAL: XGBoost en features seleccionadas ===
    print("   Entrenando XGBoost en features seleccionadas...")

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

    model_fold.fit(X_train_selected, y_train)

    y_pred_fold = model_fold.predict(X_test_selected)
    accuracy = (y_pred_fold == y_test).mean()
    fold_accuracies.append(accuracy)
    print(f"Accuracy: {accuracy:.2%}")

    close_test_fold = df['Close'].iloc[test_idx].values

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
# 7. RESUMEN FINAL
# ============================================================================

print(f"\n{'='*80}")
print("RESUMEN FINAL - FASE 1 + RFE")
print(f"{'='*80}\n")

results_df = pd.DataFrame(fold_results)
print(results_df.to_string(index=False))
print()

if len(fold_returns) > 0:
    mean_sharpe = np.mean(fold_sharpes)
    std_sharpe = np.std(fold_sharpes)
    mean_return = np.mean(fold_returns)
    std_return = np.std(fold_returns)
    mean_wr = np.mean([r['win_rate'] for r in fold_results if 'win_rate' in r])

    print(f"PROMEDIOS DE {N_SPLITS} FOLDS:")
    print(f"  Accuracy: {np.mean(fold_accuracies):.2%}")
    print(f"  Retorno:  {mean_return*100:.2f}% (±{std_return*100:.2f}%)")
    print(f"  Sharpe:   {mean_sharpe:.4f} (±{std_sharpe:.4f})")
    print(f"  Win Rate: {mean_wr:.1f}%")
    print()

print("=" * 80)
print("COMPARATIVA: FASE 1 vs FASE 1+RFE")
print("=" * 80)
print()
print("Fase 1 (70 features sin selección):")
print("  Sharpe:     +0.5382")
print("  Retorno:    -2.37%")
print("  Desv.Est:   15.93%")
print("  Win Rate:   53.4%")
print()
print("Fase 1+RFE (30 features seleccionadas con RFE):")
print(f"  Sharpe:     {mean_sharpe:.4f}", end="")
if mean_sharpe > 0.5382:
    print(" ✅ (MEJORA SOBRE FASE 1)")
elif mean_sharpe > 0.4:
    print(" ⚠️ (ligeramente menor que Fase 1)")
else:
    print(" ❌ (empeoramiento)")
print(f"  Retorno:    {mean_return*100:.2f}%")
print(f"  Desv.Est:   {std_return*100:.2f}%", end="")
if std_return*100 < 15.93:
    print(" ✅ (VARIANZA REDUCIDA)")
else:
    print(" ⚠️ (varianza no mejoró)")
print(f"  Win Rate:   {mean_wr:.1f}%")
print()

mejora_sharpe = mean_sharpe - 0.5382
reduccion_varianza = 15.93 - (std_return*100)

if mejora_sharpe > 0.1:
    print("✅ RFE EXITOSO: Mejora de Sharpe + features más relevantes")
elif mejora_sharpe > -0.1 and reduccion_varianza > 2:
    print("✅ RFE EXITOSO: Estabilización sin pérdida de Sharpe")
elif mejora_sharpe > -0.2:
    print("⚠️ RFE PARCIAL: Pequeña degradación pero mejor generalización")
else:
    print("❌ RFE FALLIDO: Pérdida significativa de Sharpe")

print()
print("=" * 80)
print("PIPELINE FASE 1 + RFE COMPLETADO")
print("=" * 80)
print()

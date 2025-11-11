import pandas as pd
import numpy as np
import pandas_ta as ta
import xgboost as xgb
import vectorbt as vbt
from sklearn.model_selection import TimeSeriesSplit
from sklearn.feature_selection import SelectKBest, f_classif
from scipy.signal import argrelextrema
import talib
import warnings
warnings.filterwarnings('ignore')

# ============================================================================
# ML TRADING PIPELINE ETH 1H - FINAL (FASES 1+3+4)
# ============================================================================
# Arquitectura: 70 Features + XGBoost + Target Adaptativo + SelectKBest
# Objetivo: Estabilizar Sharpe de +0.54 a +0.75 mediante Target + Feature Selection
# ============================================================================

print("=" * 80)
print("ML TRADING PIPELINE ETH 1H - FINAL (FASES 1+3+4)")
print("Arquitectura: 70 Features → SelectKBest(30) + Target Adaptativo + XGBoost")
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

# Dropear open_interest
if 'open_interest' in df.columns:
    df = df.drop('open_interest', axis=1)
    print("   ✓ open_interest eliminado")
    print()

df = df.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Volume'})

# ============================================================================
# 2. DETRENDING ESTRICTO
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

print(f"   ✓ Close_Detrended, High_Detrended, Low_Detrended")
print()

# ============================================================================
# 3. FEATURE ENGINEERING - 70 FEATURES
# ============================================================================

print("=" * 80)
print("3. FEATURE ENGINEERING - 70 FEATURES AVANZADAS")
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

# === CATEGORÍA 1: TA-LIB CORE (15 FEATURES) ===
print("   Calculando TA-Lib Core (15)...")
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

# === CATEGORÍA 2: PATRONES TÉCNICOS (10 FEATURES) ===
print("   Calculando Patrones Técnicos (10)...")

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

# === CATEGORÍA 3: VELAS JAPONESAS (7 FEATURES) ===
print("   Calculando Velas Japonesas (7)...")
df['cdl_hammer'] = talib.CDLHAMMER(open_prices, high, low, close)
df['cdl_shooting_star'] = talib.CDLSHOOTINGSTAR(open_prices, high, low, close)
df['cdl_engulfing'] = talib.CDLENGULFING(open_prices, high, low, close)
df['cdl_morning_star'] = talib.CDLMORNINGSTAR(open_prices, high, low, close)
df['cdl_evening_star'] = talib.CDLEVENINGSTAR(open_prices, high, low, close)
df['cdl_three_white_soldiers'] = talib.CDL3WHITESOLDIERS(open_prices, high, low, close)
df['cdl_three_black_crows'] = talib.CDL3BLACKCROWS(open_prices, high, low, close)

# === CATEGORÍA 4-9: FEATURES COMPUESTAS Y AVANZADAS ===
print("   Calculando Features Compuestas y Avanzadas (44)...")

# Temporales
df['hour'] = df.index.hour
df['day_of_week'] = df.index.dayofweek
df['is_weekend'] = (df.index.dayofweek >= 5).astype(int)
df['momentum_4h'] = df['Close'].pct_change(4) * 100
df['volatility_24h'] = df['Close'].rolling(window=24).std() / df['Close'].rolling(window=24).mean()

# Compuestas
df['momentum_score'] = (df['Close'].pct_change(1).rank(pct=True) * 0.3 + df['Close'].pct_change(4).rank(pct=True) * 0.4 + df['macd_hist'].rank(pct=True) * 0.3)
df['trend_strength'] = ((df['ema_9'] - df['ema_200']) / (df['ema_200'].abs() + 1e-10)) * 100
df['trend_consistency'] = df['trend_strength'].rolling(12).std()
df['volume_surge'] = ((df['Volume'] > df['Volume'].rolling(24).mean() * 1.5) & (df['Close'] > df['Open'])).astype(int)
df['distance_to_ema200'] = ((df['Close'] - df['ema_200']) / (df['ema_200'].abs() + 1e-10)) * 100
df['distance_to_bb_upper'] = ((df['bb_upper'] - df['Close']) / (df['Close'].abs() + 1e-10)) * 100
df['distance_to_bb_lower'] = ((df['Close'] - df['bb_lower']) / (df['Close'].abs() + 1e-10)) * 100
df['volatility_regime'] = pd.qcut(df['atr_pct'], q=3, labels=[0, 1, 2], duplicates='drop').astype(float).fillna(1.0)

# Interacción
df['candle_body'] = abs(df['Close'] - df['Open'])
df['candle_range'] = df['High'] - df['Low']
df['candle_body_pct'] = (df['candle_body'] / (df['candle_range'] + 1e-10))
df['close_position'] = ((df['Close'] - df['Low']) / (df['candle_range'] + 1e-10))
vol_fast_ema = ta.ema(df['Volume'], length=5)
vol_slow_ema = ta.ema(df['Volume'], length=20)
df['vol_mom'] = vol_fast_ema - vol_slow_ema

# Avanzadas V6.0.1
df['volume_ma_24'] = df['Volume'].rolling(24).mean()
df['volume_ratio'] = df['Volume'] / (df['volume_ma_24'] + 1e-10)
df['momentum_volatility_adjusted'] = (df['rsi'] * df['atr_pct'] * df['volume_ratio']).rank(pct=True)
df['trend_volume_power'] = (np.sign(df['macd_hist']) * np.abs(df['macd_hist']) ** 0.5 * df['volume_ratio'] ** 0.3)
df['rsi_acceleration'] = (df['rsi'].diff() - df['rsi'].diff().shift(1))
df['trend_persistence'] = df['macd_hist'].rolling(10).apply(lambda x: (x > 0).sum() / len(x) if len(x) > 0 else 0.5)
df['momentum_cycle'] = (np.sin(2 * np.pi * df['rsi'] / 100) * df['atr_pct'])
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

# Funding Rate
df['FUNDING_RATE_MA_4H'] = df['funding_rate'].rolling(window=4).mean()
df['FUNDING_RATE_MA_24H'] = df['funding_rate'].rolling(window=24).mean()
df['FUNDING_RATE_DELTA'] = df['funding_rate'].diff()
df['FUNDING_RATE_VOL'] = df['funding_rate'].rolling(window=24).std()

# Stochastic y MFI
stoch_result = ta.stoch(df['High_Detrended'], df['Low_Detrended'], df['Close_Detrended'], k=14, d=3, smooth_k=3)
df['STOCHk_14_3_3'] = stoch_result['STOCHk_14_3_3']
df['STOCHd_14_3_3'] = stoch_result['STOCHd_14_3_3']
mfi_result = ta.mfi(df['High_Detrended'], df['Low_Detrended'], df['Close_Detrended'], df['Volume'], length=14)
df['MFI_14'] = mfi_result

print("   ✓ 70 Features creadas")
print()

# Limpiar NaNs
df = df.fillna(method='ffill').dropna()

# ============================================================================
# 4. TRIPLE BARRERA ADAPTATIVA CON FILTRO DE SEÑAL DÉBIL (FASE 3)
# ============================================================================

print("=" * 80)
print("4. ETIQUETADO - TARGET ADAPTATIVO + FILTRO DÉBIL (FASE 3)")
print("=" * 80)
print()

print("Calculando ATR para las barreras...")
df['ATR_14_for_barriers'] = ta.atr(df['High'], df['Low'], df['Close'], length=14)

# === FASE 3: THRESHOLD ADAPTATIVO ===
print("Implementando target adaptativo (umbral = ATR * 0.30)...")

threshold_dynamic = df['ATR_14_for_barriers'] * 0.30  # 30% del ATR
price_change = df['Close'].shift(-24) - df['Close']  # Próximas 24 velas

# Target inicial: sube más de 30% ATR
df['target'] = (price_change > threshold_dynamic).astype(int)

# Signal strength
df['signal_strength'] = np.abs(price_change) / (threshold_dynamic + 1e-10)

# Filtro de señal débil: si signal < 1.2, marcar como 0 (no operar)
df.loc[df['signal_strength'] < 1.2, 'target'] = 0

target_original = (price_change > 0).astype(int).sum()
target_adaptive = (df['target'] == 1).sum()
target_neutral = (df['target'] == 0).sum()

print(f"   Original (sube/baja): {target_original}")
print(f"   Adaptativo (>30% ATR): {target_adaptive}")
print(f"   Filtrado (débil): {target_neutral}")
print()

df = df.dropna(subset=['target'])
df = df.reset_index(drop=True)

print(f"Filas finales: {len(df)}")
print(f"Distribución target: {df['target'].value_counts().to_dict()}")
print()

# ============================================================================
# 5. PREPARACIÓN DEL MODELO - SELECTKBEST (FASE 4)
# ============================================================================

print("=" * 80)
print("5. PREPARACIÓN - SELECTKBEST FEATURE SELECTION (FASE 4)")
print("=" * 80)
print()

all_feature_cols = [
    'ema_9', 'ema_21', 'ema_50', 'ema_200', 'macd', 'macd_signal', 'macd_hist',
    'rsi', 'atr', 'atr_pct', 'bb_upper', 'bb_middle', 'bb_lower', 'bb_width', 'bb_position',
    'adx', 'plus_di', 'minus_di', 'double_top', 'double_bottom', 'near_support', 'near_resistance',
    'support_strength', 'resistance_strength', 'golden_cross', 'death_cross', 'ma_cross_short_bull',
    'ma_cross_short_bear', 'price_above_ema50', 'price_above_ema200', 'ma_separation',
    'cdl_hammer', 'cdl_shooting_star', 'cdl_engulfing', 'cdl_morning_star', 'cdl_evening_star',
    'cdl_three_white_soldiers', 'cdl_three_black_crows', 'hour', 'day_of_week', 'is_weekend',
    'momentum_4h', 'volatility_24h', 'momentum_score', 'trend_strength', 'trend_consistency',
    'volume_surge', 'distance_to_ema200', 'distance_to_bb_upper', 'distance_to_bb_lower',
    'volatility_regime', 'candle_body_pct', 'close_position', 'vol_mom', 'momentum_volatility_adjusted',
    'trend_volume_power', 'rsi_acceleration', 'trend_persistence', 'momentum_cycle',
    'body_to_upper_wick', 'body_to_lower_wick', 'candle_symmetry', 'bullish_sequence',
    'sequence_momentum', 'buying_pressure', 'selling_pressure', 'pressure_balance', 'effective_volume',
    'bullish_alignment', 'alignment_strength', 'bullish_exhaustion', 'momentum_decay',
    'STOCHk_14_3_3', 'STOCHd_14_3_3', 'MFI_14',
    'funding_rate', 'FUNDING_RATE_MA_4H', 'FUNDING_RATE_MA_24H', 'FUNDING_RATE_DELTA', 'FUNDING_RATE_VOL'
]

available_features = [f for f in all_feature_cols if f in df.columns]
available_features = list(dict.fromkeys(available_features))

X_all = df[available_features].copy()
y_all = df['target'].copy()

print(f"Features disponibles: {len(available_features)}")
print(f"y distribution: {y_all.value_counts().to_dict()}")
print()

# ============================================================================
# 6. VALIDACIÓN CRUZADA TEMPORAL CON SELECTKBEST
# ============================================================================

print("=" * 80)
print("6. VALIDACIÓN CRUZADA TEMPORAL (5 FOLDS)")
print("=" * 80)
print()
print("Arquitectura: SelectKBest(30) + XGBoost (dentro de cada fold)")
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

    # === FASE 4: SELECTKBEST (dentro del fold para evitar lookahead bias) ===
    print("   Ejecutando SelectKBest(k=30)...")
    selector = SelectKBest(f_classif, k=30)
    X_train_selected = selector.fit_transform(X_train_all, y_train)
    X_test_selected = selector.transform(X_test_all)

    selected_feature_names = np.array(available_features)[selector.get_support()].tolist()
    print(f"   ✓ Features seleccionadas: {len(selected_feature_names)}")

    # === MODELO: XGBoost ===
    ratio_desequilibrio = (y_train == 0).sum() / ((y_train == 1).sum() + 1e-10)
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
print("RESUMEN FINAL - FASES 1+3+4 COMPLETADAS")
print(f"{'='*80}\n")

results_df = pd.DataFrame(fold_results)
print(results_df.to_string(index=False))
print()

if len(fold_returns) > 0:
    print(f"PROMEDIOS DE {N_SPLITS} FOLDS:")
    mean_sharpe = np.mean(fold_sharpes)
    std_sharpe = np.std(fold_sharpes)
    mean_return = np.mean(fold_returns)
    std_return = np.std(fold_returns)

    print(f"  Accuracy: {np.mean(fold_accuracies):.2%}")
    print(f"  Retorno:  {mean_return*100:.2f}% (±{std_return*100:.2f}%)")
    print(f"  Sharpe:   {mean_sharpe:.4f} (±{std_sharpe:.4f})")
    print(f"  Win Rate: {np.mean([r['win_rate'] for r in fold_results if 'win_rate' in r]):.1f}%")
    print()

print("=" * 80)
print("COMPARATIVA: FASE 1 vs FASES 1+3+4")
print("=" * 80)
print()
print("Fase 1 (70 features + XGBoost):")
print("  Sharpe:     +0.5382")
print("  Retorno:    -2.37%")
print("  Desv.Est:   15.93%")
print("  Win Rate:   53.4%")
print()
print("Fases 1+3+4 (Target Adaptativo + SelectKBest):")
print(f"  Sharpe:     {mean_sharpe:.4f}", end="")
if mean_sharpe > 0.75:
    print(" ✅ (OBJETIVO ALCANZADO)")
elif mean_sharpe > 0.54:
    print(" ✅ (MEJORA)")
else:
    print(" ⚠️ (SIN MEJORA)")
print(f"  Retorno:    {mean_return*100:.2f}%")
print(f"  Desv.Est:   {std_return*100:.2f}%", end="")
if std_return*100 < 15.93:
    print(" ✅ (VARIANZA REDUCIDA)")
else:
    print(" ⚠️ (varianza no mejoró)")
print(f"  Win Rate:   {np.mean([r['win_rate'] for r in fold_results if 'win_rate' in r]):.1f}%")
print()

mejora_sharpe = mean_sharpe - 0.5382
reduccion_varianza = ((15.93 - (std_return*100)) / 15.93) * 100

if mean_sharpe > 0.75:
    print("✅ EXPERIMENTO EXITOSO: Objetivo alcanzado")
elif mean_sharpe > 0.54 and std_return*100 < 15:
    print("✅ EXPERIMENTO EXITOSO: Mejora + reducción de varianza")
elif mejora_sharpe > 0.2:
    print("⚠️ EXPERIMENTO PARCIAL: Mejora moderada")
else:
    print("❌ EXPERIMENTO SIN MEJORA SIGNIFICATIVA")

print()
print("=" * 80)
print("PIPELINE FASES 1+3+4 COMPLETADO")
print("=" * 80)
print()

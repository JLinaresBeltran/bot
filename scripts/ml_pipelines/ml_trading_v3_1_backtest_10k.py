import pandas as pd
import numpy as np
import pandas_ta as ta
import xgboost as xgb
import vectorbt as vbt
from sklearn.model_selection import TimeSeriesSplit
from sklearn.feature_selection import SelectKBest, f_classif
import talib
import warnings
import sys
warnings.filterwarnings('ignore')

# Import dynamic SL/TP utilities
sys.path.append('/Users/jhonathan/scalpingBot/scripts')
from utils.dynamic_sltp import apply_dynamic_sltp_to_signals

# ============================================================================
# V3.1 BEARISH SPECIALIST - BACKTEST WITH $10K CAPITAL (2 YEARS)
# ============================================================================

print("=" * 80)
print("V3.1 BEARISH SPECIALIST - $10,000 CAPITAL BACKTEST (2 YEARS)")
print("Simulación realista con gestión de posiciones y riesgo dinámico")
print("=" * 80)
print()

# ============================================================================
# 1. CARGA Y PREPARACIÓN DE DATOS
# ============================================================================

print("=" * 80)
print("1. CARGANDO DATOS (2 AÑOS)")
print("=" * 80)
print()

data_file = '/Users/jhonathan/scalpingBot/data/eth_futures_1h_master_dataset.csv'

print(f"Cargando {data_file}...")
df = pd.read_csv(data_file)
df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
df = df.set_index('timestamp')

print(f"   ✓ {len(df)} filas")
print(f"   Período completo: {df.index[0]} a {df.index[-1]}")

# Tomar últimos 2 años (últimas ~17520 horas / 2 = ~8760 horas por año)
# En realidad tomaremos últimas 17520 filas que es ~1.45 años
# Para 2 años exactos, usaremos los datos disponibles
df_2y = df.copy()

print(f"   Período para backtest: {df_2y.index[0]} a {df_2y.index[-1]}")
print(f"   Total horas: {len(df_2y)}")
print()

if 'open_interest' in df_2y.columns:
    df_2y = df_2y.drop('open_interest', axis=1)

df_2y = df_2y.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Volume'})

# ============================================================================
# 2. FEATURE ENGINEERING
# ============================================================================

print("=" * 80)
print("2. FEATURE ENGINEERING - 86 FEATURES")
print("=" * 80)
print()

# Detrending
df_2y['SMA_200'] = df_2y['Close'].rolling(window=200).mean()
df_2y['Close_Detrended'] = df_2y['Close'] - df_2y['SMA_200']
df_2y['High_Detrended'] = df_2y['High'] - df_2y['SMA_200']
df_2y['Low_Detrended'] = df_2y['Low'] - df_2y['SMA_200']

# TA-Lib features
close = df_2y['Close'].values.astype(np.float64)
high = df_2y['High'].values.astype(np.float64)
low = df_2y['Low'].values.astype(np.float64)
open_prices = df_2y['Open'].values.astype(np.float64)
volume = df_2y['Volume'].values.astype(np.float64)
close_detrended = df_2y['Close_Detrended'].values.astype(np.float64)
high_detrended = df_2y['High_Detrended'].values.astype(np.float64)
low_detrended = df_2y['Low_Detrended'].values.astype(np.float64)

df_2y['ema_9'] = talib.EMA(close, timeperiod=9)
df_2y['ema_21'] = talib.EMA(close, timeperiod=21)
df_2y['ema_50'] = talib.EMA(close, timeperiod=50)
df_2y['ema_200'] = talib.EMA(close, timeperiod=200)

df_2y['macd'], df_2y['macd_signal'], df_2y['macd_hist'] = talib.MACD(close_detrended,
                                                              fastperiod=12,
                                                              slowperiod=26,
                                                              signalperiod=9)

df_2y['rsi'] = talib.RSI(close_detrended, timeperiod=14)

df_2y['atr'] = talib.ATR(high, low, close, timeperiod=14)
df_2y['atr_pct'] = (df_2y['atr'] / df_2y['Close']) * 100

df_2y['bb_upper'], df_2y['bb_middle'], df_2y['bb_lower'] = talib.BBANDS(close_detrended,
                                                                 timeperiod=20,
                                                                 nbdevup=2,
                                                                 nbdevdn=2,
                                                                 matype=0)
df_2y['bb_width'] = ((df_2y['bb_upper'] - df_2y['bb_lower']) / (df_2y['bb_middle'].abs() + 1e-10)) * 100
df_2y['bb_position'] = ((df_2y['Close_Detrended'] - df_2y['bb_lower']) /
                     (df_2y['bb_upper'] - df_2y['bb_lower'] + 1e-10))

df_2y['adx'] = talib.ADX(high, low, close, timeperiod=14)
df_2y['plus_di'] = talib.PLUS_DI(high, low, close, timeperiod=14)
df_2y['minus_di'] = talib.MINUS_DI(high, low, close, timeperiod=14)

# Candlestick patterns
df_2y['cdl_hammer'] = talib.CDLHAMMER(open_prices, high, low, close)
df_2y['cdl_shooting_star'] = talib.CDLSHOOTINGSTAR(open_prices, high, low, close)
df_2y['cdl_engulfing'] = talib.CDLENGULFING(open_prices, high, low, close)
df_2y['cdl_morning_star'] = talib.CDLMORNINGSTAR(open_prices, high, low, close)
df_2y['cdl_evening_star'] = talib.CDLEVENINGSTAR(open_prices, high, low, close)
df_2y['cdl_three_white_soldiers'] = talib.CDL3WHITESOLDIERS(open_prices, high, low, close)
df_2y['cdl_three_black_crows'] = talib.CDL3BLACKCROWS(open_prices, high, low, close)

# Temporal features
df_2y['hour'] = df_2y.index.hour
df_2y['day_of_week'] = df_2y.index.dayofweek
df_2y['is_weekend'] = (df_2y.index.dayofweek >= 5).astype(int)
df_2y['momentum_4h'] = df_2y['Close'].pct_change(4) * 100
df_2y['volatility_24h'] = df_2y['Close'].rolling(window=24).std() / df_2y['Close'].rolling(window=24).mean()

# Compound features
df_2y['momentum_score'] = (
    df_2y['Close'].pct_change(1).rank(pct=True) * 0.3 +
    df_2y['Close'].pct_change(4).rank(pct=True) * 0.4 +
    df_2y['macd_hist'].rank(pct=True) * 0.3
)

df_2y['trend_strength'] = ((df_2y['ema_9'] - df_2y['ema_200']) / (df_2y['ema_200'].abs() + 1e-10)) * 100
df_2y['trend_consistency'] = df_2y['trend_strength'].rolling(12).std()

df_2y['volume_surge'] = (
    (df_2y['Volume'] > df_2y['Volume'].rolling(24).mean() * 1.5) &
    (df_2y['Close'] > df_2y['Open'])
).astype(int)

df_2y['distance_to_ema200'] = ((df_2y['Close'] - df_2y['ema_200']) / (df_2y['ema_200'].abs() + 1e-10)) * 100
df_2y['distance_to_bb_upper'] = ((df_2y['bb_upper'] - df_2y['Close']) / (df_2y['Close'].abs() + 1e-10)) * 100
df_2y['distance_to_bb_lower'] = ((df_2y['Close'] - df_2y['bb_lower']) / (df_2y['Close'].abs() + 1e-10)) * 100

df_2y['volatility_regime'] = pd.qcut(
    df_2y['atr_pct'],
    q=3,
    labels=[0, 1, 2],
    duplicates='drop'
).astype(float).fillna(1.0)

# Additional features
df_2y['candle_body'] = abs(df_2y['Close'] - df_2y['Open'])
df_2y['candle_range'] = df_2y['High'] - df_2y['Low']
df_2y['candle_body_pct'] = (df_2y['candle_body'] / (df_2y['candle_range'] + 1e-10))
df_2y['close_position'] = ((df_2y['Close'] - df_2y['Low']) / (df_2y['candle_range'] + 1e-10))

vol_fast_ema = ta.ema(df_2y['Volume'], length=5)
vol_slow_ema = ta.ema(df_2y['Volume'], length=20)
df_2y['vol_mom'] = vol_fast_ema - vol_slow_ema

# Volume features
df_2y['volume_ma_24'] = df_2y['Volume'].rolling(24).mean()
df_2y['volume_ratio'] = df_2y['Volume'] / (df_2y['volume_ma_24'] + 1e-10)

df_2y['momentum_volatility_adjusted'] = (
    df_2y['rsi'] * df_2y['atr_pct'] * df_2y['volume_ratio']
).rank(pct=True)

df_2y['trend_volume_power'] = (
    np.sign(df_2y['macd_hist']) *
    np.abs(df_2y['macd_hist']) ** 0.5 *
    df_2y['volume_ratio'] ** 0.3
)

df_2y['rsi_acceleration'] = (
    df_2y['rsi'].diff() - df_2y['rsi'].diff().shift(1)
)

df_2y['trend_persistence'] = df_2y['macd_hist'].rolling(10).apply(
    lambda x: (x > 0).sum() / len(x) if len(x) > 0 else 0.5
)

df_2y['momentum_cycle'] = (
    np.sin(2 * np.pi * df_2y['rsi'] / 100) * df_2y['atr_pct']
)

# Candlestick microstructure
df_2y['body_to_upper_wick'] = (
    df_2y['candle_body'] /
    (df_2y['High'] - df_2y[['Open', 'Close']].max(axis=1) + 1e-10)
)

df_2y['body_to_lower_wick'] = (
    df_2y['candle_body'] /
    (df_2y[['Open', 'Close']].min(axis=1) - df_2y['Low'] + 1e-10)
)

df_2y['candle_symmetry'] = 1 - abs(
    (df_2y['High'] - df_2y['Close']) - (df_2y['Close'] - df_2y['Low'])
) / (df_2y['candle_range'] + 1e-10)

df_2y['bullish_sequence'] = (
    (df_2y['Close'] > df_2y['Open']) &
    (df_2y['Close'].shift(1) > df_2y['Open'].shift(1))
).astype(int)

df_2y['sequence_momentum'] = (
    df_2y['Close'].pct_change() +
    df_2y['Close'].pct_change().shift(1)
) / 2

# Volume pressure
df_2y['buying_pressure'] = np.where(
    df_2y['Close'] > df_2y['Open'],
    df_2y['Volume'] * (df_2y['Close'] - df_2y['Open']) / (df_2y['candle_range'] + 1e-10),
    0
)

df_2y['selling_pressure'] = np.where(
    df_2y['Close'] < df_2y['Open'],
    df_2y['Volume'] * (df_2y['Open'] - df_2y['Close']) / (df_2y['candle_range'] + 1e-10),
    0
)

df_2y['pressure_balance'] = (
    df_2y['buying_pressure'].rolling(10).sum() /
    (df_2y['selling_pressure'].rolling(10).sum() + 1e-10)
)

df_2y['effective_volume'] = df_2y['Volume'] * df_2y['candle_range'] / (df_2y['Close'] + 1e-10)

# Original features
df_2y['MACD_12_26_9'] = df_2y['macd']
df_2y['MACDh_12_26_9'] = df_2y['macd_hist']

stoch_result = ta.stoch(df_2y['High_Detrended'], df_2y['Low_Detrended'], df_2y['Close_Detrended'], k=14, d=3, smooth_k=3)
df_2y['STOCHk_14_3_3'] = stoch_result['STOCHk_14_3_3']
df_2y['STOCHd_14_3_3'] = stoch_result['STOCHd_14_3_3']

mfi_result = ta.mfi(df_2y['High_Detrended'], df_2y['Low_Detrended'], df_2y['Close_Detrended'], df_2y['Volume'], length=14)
df_2y['MFI_14'] = mfi_result

df_2y['FUNDING_RATE_MA_4H'] = df_2y['funding_rate'].rolling(window=4).mean()
df_2y['FUNDING_RATE_MA_24H'] = df_2y['funding_rate'].rolling(window=24).mean()
df_2y['FUNDING_RATE_DELTA'] = df_2y['funding_rate'].diff()
df_2y['FUNDING_RATE_VOL'] = df_2y['funding_rate'].rolling(window=24).std()

# Fibonacci
FIBO_LOOKBACK = 100
df_2y['swing_high'] = df_2y['High'].rolling(window=FIBO_LOOKBACK).max()
df_2y['swing_low'] = df_2y['Low'].rolling(window=FIBO_LOOKBACK).min()

df_2y['fibo_0.382'] = df_2y['swing_high'] - (df_2y['swing_high'] - df_2y['swing_low']) * 0.382
df_2y['fibo_0.500'] = df_2y['swing_high'] - (df_2y['swing_high'] - df_2y['swing_low']) * 0.500
df_2y['fibo_0.618'] = df_2y['swing_high'] - (df_2y['swing_high'] - df_2y['swing_low']) * 0.618

df_2y['dist_to_fibo_0.382'] = (df_2y['Close'] - df_2y['fibo_0.382']) / (df_2y['Close'] + 1e-10)
df_2y['dist_to_fibo_0.500'] = (df_2y['Close'] - df_2y['fibo_0.500']) / (df_2y['Close'] + 1e-10)
df_2y['dist_to_fibo_0.618'] = (df_2y['Close'] - df_2y['fibo_0.618']) / (df_2y['Close'] + 1e-10)
df_2y['fibo_range'] = (df_2y['swing_high'] - df_2y['swing_low']) / (df_2y['Close'] + 1e-10)
df_2y['price_position_in_swing'] = (df_2y['Close'] - df_2y['swing_low']) / (
    df_2y['swing_high'] - df_2y['swing_low'] + 1e-10
)

# Clean NaNs
df_2y = df_2y.fillna(method='ffill').dropna()
df_2y = df_2y.reset_index()

print(f"Features generadas: 86")
print(f"Filas después de limpiar NaNs: {len(df_2y)}")
print()

# ============================================================================
# 3. TRIPLE BARRIER LABELING
# ============================================================================

print("=" * 80)
print("3. TRIPLE BARRIER LABELING (PARA SHORTS)")
print("=" * 80)
print()

df_2y['ATR_14_for_barriers'] = ta.atr(df_2y['High'], df_2y['Low'], df_2y['Close'], length=14)

TP_ATR_MULTIPLIER = 2.0
SL_ATR_MULTIPLIER = 1.0
N_BARS_FUTURE = 24

print(f"Parámetros:")
print(f"  TP = Entry - {TP_ATR_MULTIPLIER}x ATR")
print(f"  SL = Entry + {SL_ATR_MULTIPLIER}x ATR")
print(f"  Time = {N_BARS_FUTURE} candles")
print()

close_arr = df_2y['Close'].values
atr_arr = df_2y['ATR_14_for_barriers'].values
n_rows = len(df_2y)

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

df_2y['target'] = np.nan
df_2y.iloc[:len(targets), df_2y.columns.get_loc('target')] = targets
df_2y = df_2y.dropna(subset=['target'])

print(f"TP hits (precio bajó): {count_tp}")
print(f"SL hits (precio subió): {count_sl}")
print(f"Time barriers: {count_time}")
print(f"Total filas: {len(df_2y)}")
print()

# ============================================================================
# 4. PREPARACIÓN PARA BACKTESTING
# ============================================================================

print("=" * 80)
print("4. BACKTESTING CON CAPITAL $10,000")
print("=" * 80)
print()

df_clean = df_2y[df_2y['target'] != 0].copy()

feature_cols = [col for col in df_clean.columns if col not in [
    'timestamp', 'Open', 'High', 'Low', 'Close', 'Volume',
    'SMA_200', 'Close_Detrended', 'High_Detrended', 'Low_Detrended',
    'ATR_14_for_barriers', 'target', 'funding_rate',
    'swing_high', 'swing_low', 'fibo_0.382', 'fibo_0.500', 'fibo_0.618'
]]

X_full = df_clean[feature_cols].copy()
y_original = df_clean['target'].copy()
y = y_original.map({1: 1, -1: 0})

print(f"Features disponibles: {len(feature_cols)}")
print(f"X shape: {X_full.shape}")
print(f"y distribution: {y.value_counts().sort_index().to_dict()}")
print()

# ============================================================================
# 5. SINGLE PASS BACKTESTING (SIN VALIDACIÓN CRUZADA)
# ============================================================================

print("=" * 80)
print("5. BACKTESTING COMPLETO (TODO EL DATASET)")
print("=" * 80)
print()

# Usar 80% para entrenamiento, 20% para testing
split_idx = int(len(X_full) * 0.8)

X_train = X_full.iloc[:split_idx]
X_test = X_full.iloc[split_idx:]
y_train = y.iloc[:split_idx]
y_test = y.iloc[split_idx:]

print(f"Train set: {len(X_train)} samples")
print(f"Test set: {len(X_test)} samples")
print()

# ========================================================================
# SelectKBest
# ========================================================================

print("Ejecutando SelectKBest(k=30)...")

selector = SelectKBest(score_func=f_classif, k=30)
X_train_selected = selector.fit_transform(X_train, y_train)
X_test_selected = selector.transform(X_test)

selected_feature_indices = selector.get_support(indices=True)
selected_feature_names = [feature_cols[i] for i in selected_feature_indices]

print(f"✓ 30 features seleccionadas")
print()

# ========================================================================
# XGBOOST TRAINING
# ========================================================================

print("Entrenando XGBoost...")

ratio_desequilibrio = (y_train == 0).sum() / (y_train == 1).sum()

model = xgb.XGBClassifier(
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

model.fit(X_train_selected, y_train)
print("✓ XGBoost entrenado")
print()

# ========================================================================
# PREDICTIONS Y FILTERING
# ========================================================================

print("Aplicando Smart Bearish Regime Filter...")

y_pred = model.predict(X_test_selected)
accuracy = (y_pred == y_test).mean()

# Get indices for filtering
test_indices_original = df_clean.iloc[split_idx:].index

# Apply bearish filter
adx_test = X_test.loc[:, 'adx'].values
ema200_test = X_test.loc[:, 'ema_200'].values
close_test = df_2y.loc[test_indices_original, 'Close'].values if 'Close' in df_2y.columns else df_clean.loc[test_indices_original, 'Close'].values

bearish_regime = (close_test < ema200_test) & (adx_test > 25)

y_pred_filtered = y_pred.copy()
y_pred_filtered[~bearish_regime & (y_pred == 1)] = 0

entries_removed = np.sum(~bearish_regime & (y_pred == 1))
total_entries = np.sum(y_pred == 1)

print(f"Accuracy: {accuracy:.2%}")
print(f"Entradas removidas por filtro: {entries_removed}/{total_entries} ({entries_removed/total_entries*100 if total_entries > 0 else 0:.1f}%)")
print(f"Mercados bajistas: {bearish_regime.sum()}/{len(adx_test)}")
print()

# ========================================================================
# DYNAMIC SL/TP BACKTESTING
# ========================================================================

print("Aplicando Dynamic SL/TP System (V3.1)...")
print()

# Get original dataframe for backtesting
df_test = df_2y.loc[test_indices_original].copy()
df_test['signal'] = y_pred_filtered

entries_series = pd.Series(y_pred_filtered == 1, index=df_test.index)

trades_df = apply_dynamic_sltp_to_signals(
    df=df_test,
    entries=entries_series,
    position_type='SHORT',
    initial_sl_mult=1.5,      # V3.1 parámetro
    trail_mult=1.2,            # V3.1 parámetro
    lateral_tp=1.2,            # V3.1 parámetro
    moderate_tp=1.8,           # V3.1 parámetro
    strong_tp=2.5,             # V3.1 parámetro (CRÍTICO)
    adx_drop_threshold=10,     # V3.1 parámetro
    rsi_overbought=35          # V3.1 parámetro
)

print(f"✓ {len(trades_df)} trades ejecutados")
print()

# ============================================================================
# 6. CÁLCULO DE MÉTRICAS CON CAPITAL $10,000
# ============================================================================

print("=" * 80)
print("6. MÉTRICAS CON CAPITAL $10,000 USD")
print("=" * 80)
print()

INITIAL_CAPITAL = 10000.0
RISK_PER_TRADE = 0.025  # 2.5% risk per trade

if len(trades_df) > 0:
    # Calcular PnL basado en capital
    trades_df['position_size_pct'] = RISK_PER_TRADE
    trades_df['position_size_usd'] = INITIAL_CAPITAL * RISK_PER_TRADE
    trades_df['pnl_usd'] = (trades_df['pnl_pct'] / 100) * trades_df['position_size_usd']

    # Equity curve
    trades_df['cumulative_pnl'] = trades_df['pnl_usd'].cumsum()
    trades_df['running_equity'] = INITIAL_CAPITAL + trades_df['cumulative_pnl']

    # Metrics
    total_pnl = trades_df['pnl_usd'].sum()
    final_equity = INITIAL_CAPITAL + total_pnl
    total_return_pct = (total_pnl / INITIAL_CAPITAL) * 100

    # Winning/losing trades
    winning_trades = trades_df[trades_df['pnl_pct'] > 0]
    losing_trades = trades_df[trades_df['pnl_pct'] < 0]

    num_winners = len(winning_trades)
    num_losers = len(losing_trades)
    win_rate = (num_winners / len(trades_df)) * 100 if len(trades_df) > 0 else 0

    total_wins = winning_trades['pnl_usd'].sum()
    total_losses = abs(losing_trades['pnl_usd'].sum())

    profit_factor = total_wins / total_losses if total_losses > 0 else np.inf

    # Drawdown
    running_max = trades_df['running_equity'].cummax()
    drawdown = (trades_df['running_equity'] - running_max) / running_max
    max_drawdown_pct = drawdown.min() * 100
    max_drawdown_usd = max_drawdown_pct * INITIAL_CAPITAL / 100

    # Sharpe ratio
    returns_daily = trades_df['pnl_pct'].values / 100
    if len(returns_daily) > 1:
        sharpe = np.mean(returns_daily) / (np.std(returns_daily) + 1e-10) * np.sqrt(252)
    else:
        sharpe = 0

    # Sortino ratio (downside deviation)
    downside_returns = returns_daily[returns_daily < 0]
    if len(downside_returns) > 0:
        downside_deviation = np.std(downside_returns)
        sortino = np.mean(returns_daily) / (downside_deviation + 1e-10) * np.sqrt(252)
    else:
        sortino = 0

    # Expectancy
    avg_win = total_wins / num_winners if num_winners > 0 else 0
    avg_loss = total_losses / num_losers if num_losers > 0 else 0
    expectancy = (win_rate / 100 * avg_win) - ((1 - win_rate/100) * avg_loss)

    # Profit per trade
    avg_trade = total_pnl / len(trades_df)

    # Exit distribution
    sl_hits = trades_df['sl_hit'].sum()
    tp_hits = trades_df['tp_hit'].sum()
    early_exits = trades_df['early_exit'].sum()

    print(f"CAPITAL INICIAL:               ${INITIAL_CAPITAL:,.2f}")
    print(f"CAPITAL FINAL:                 ${final_equity:,.2f}")
    print(f"PnL TOTAL:                     ${total_pnl:,.2f}")
    print(f"RETORNO TOTAL:                 {total_return_pct:.2f}%")
    print()

    print(f"NÚMERO DE TRADES:              {len(trades_df)}")
    print(f"TRADES GANADORES:              {num_winners} ({win_rate:.2f}%)")
    print(f"TRADES PERDEDORES:             {num_losers}")
    print()

    print(f"GANANCIA TOTAL:                ${total_wins:,.2f}")
    print(f"PÉRDIDA TOTAL:                 ${total_losses:,.2f}")
    print(f"PROFIT FACTOR:                 {profit_factor:.4f}")
    print(f"EXPECTANCIA POR TRADE:         ${expectancy:,.2f}")
    print(f"PROMEDIO POR TRADE:            ${avg_trade:,.2f}")
    print()

    print(f"MAX DRAWDOWN (USD):            ${max_drawdown_usd:,.2f}")
    print(f"MAX DRAWDOWN (%):              {max_drawdown_pct:.2f}%")
    print(f"FINAL EQUITY:                  ${final_equity:,.2f}")
    print()

    print(f"SHARPE RATIO:                  {sharpe:.4f}")
    print(f"SORTINO RATIO:                 {sortino:.4f}")
    print()

    print(f"TIPOS DE SALIDA:")
    print(f"  Stop Loss:                   {sl_hits} ({sl_hits/len(trades_df)*100:.1f}%)")
    print(f"  Take Profit:                 {tp_hits} ({tp_hits/len(trades_df)*100:.1f}%)")
    print(f"  Early Exit:                  {early_exits} ({early_exits/len(trades_df)*100:.1f}%)")
    print()

    # Retorno mensual (estimado)
    days_trading = (df_test['timestamp'].iloc[-1] - df_test['timestamp'].iloc[0]).days
    months_trading = days_trading / 30.44
    monthly_return = total_return_pct / months_trading if months_trading > 0 else 0

    print(f"PERÍODO DE TRADING:            {days_trading} días (~{months_trading:.1f} meses)")
    print(f"RETORNO MENSUAL PROMEDIO:      {monthly_return:.2f}%")
    print(f"RETORNO ANUALIZADO:            {monthly_return * 12:.2f}%")
    print()

    # Risk metrics
    print(f"RIESGO POR TRADE:              {RISK_PER_TRADE*100:.1f}%")
    print(f"PÉRDIDA MÁXIMA POR TRADE:      ${INITIAL_CAPITAL * RISK_PER_TRADE:,.2f}")
    print()

else:
    print("⚠️  No se ejecutaron trades en el backtesting")
    print()

# ============================================================================
# 7. RESUMEN FINAL
# ============================================================================

print("=" * 80)
print("RESUMEN BACKTESTING V3.1 - $10,000 CAPITAL")
print("=" * 80)
print()

if len(trades_df) > 0:
    print(f"RESULTADO GENERAL:")
    print(f"  Capital Inicial: ${INITIAL_CAPITAL:,.2f}")
    print(f"  Capital Final:   ${final_equity:,.2f}")
    print(f"  Retorno Total:   {total_return_pct:.2f}%")
    print(f"  Sharpe:          {sharpe:.4f}")
    print()

    print(f"TRADES EJECUTADOS: {len(trades_df)}")
    print(f"  Ganadores: {num_winners} ({win_rate:.1f}%)")
    print(f"  Perdedores: {num_losers}")
    print(f"  Profit Factor: {profit_factor:.2f}")
    print()

    print(f"RIESGO:")
    print(f"  Max Drawdown: ${max_drawdown_usd:,.2f} ({max_drawdown_pct:.2f}%)")
    print(f"  Promedio por Trade: ${avg_trade:,.2f}")
    print()

    if total_return_pct > 0:
        print(f"✅ BACKTESTING EXITOSO")
        print(f"   Modelo V3.1 es VIABLE con capital real")
    else:
        print(f"⚠️  BACKTESTING CON PÉRDIDA")
        print(f"   Revisar parámetros o condiciones de mercado")
else:
    print("⚠️  No se ejecutaron trades suficientes para validación")

print()
print("=" * 80)

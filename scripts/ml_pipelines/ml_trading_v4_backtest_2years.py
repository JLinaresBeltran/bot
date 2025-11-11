import pandas as pd
import numpy as np
import pandas_ta as ta
import xgboost as xgb
from sklearn.feature_selection import SelectKBest, f_classif
from scipy.signal import argrelextrema
import talib
import warnings
import sys
warnings.filterwarnings('ignore')

sys.path.append('/Users/jhonathan/scalpingBot/scripts')
from utils.dynamic_sltp import apply_dynamic_sltp_to_signals, check_early_exit_conditions

print("=" * 80)
print("V4 PURIFIER BEARISH SPECIALIST - 2-YEAR BACKTEST (80/20 TRAIN/TEST)")
print("Strict Regime Blocker + Advanced Features (Fibonacci, RSI)")
print("=" * 80)
print()

# Load data
data_file = '/Users/jhonathan/scalpingBot/data/eth_futures_1h_master_dataset.csv'
print(f"Loading {data_file}...")
df = pd.read_csv(data_file)
df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
df = df.set_index('timestamp')

print(f"   ✓ {len(df)} rows loaded")
df_2y = df.tail(17520).copy()
print(f"   Using 2 years: {df_2y.index[0]} to {df_2y.index[-1]}")
print()

if 'open_interest' in df_2y.columns:
    df_2y = df_2y.drop('open_interest', axis=1)

df_2y = df_2y.rename(columns={
    'open': 'Open', 'high': 'High', 'low': 'Low',
    'close': 'Close', 'volume': 'Volume'
})

# Detrending
print("Detrending with SMA200...")
df_2y['SMA_200'] = df_2y['Close'].rolling(window=200).mean()
df_2y['Close_Detrended'] = df_2y['Close'] - df_2y['SMA_200']
df_2y['High_Detrended'] = df_2y['High'] - df_2y['SMA_200']
df_2y['Low_Detrended'] = df_2y['Low'] - df_2y['SMA_200']

# Feature engineering
print("Engineering V4 Purifier features...")
close = df_2y['Close'].values.astype(np.float64)
high = df_2y['High'].values.astype(np.float64)
low = df_2y['Low'].values.astype(np.float64)
open_prices = df_2y['Open'].values.astype(np.float64)
volume = df_2y['Volume'].values.astype(np.float64)
close_detrended = df_2y['Close_Detrended'].values.astype(np.float64)
high_detrended = df_2y['High_Detrended'].values.astype(np.float64)
low_detrended = df_2y['Low_Detrended'].values.astype(np.float64)

# Context features
df_2y['ema_9'] = talib.EMA(close, timeperiod=9)
df_2y['ema_21'] = talib.EMA(close, timeperiod=21)
df_2y['ema_50'] = talib.EMA(close, timeperiod=50)
df_2y['ema_200'] = talib.EMA(close, timeperiod=200)

df_2y['adx'] = talib.ADX(high, low, close, timeperiod=14)
df_2y['plus_di'] = talib.PLUS_DI(high, low, close, timeperiod=14)
df_2y['minus_di'] = talib.MINUS_DI(high, low, close, timeperiod=14)

df_2y['atr'] = talib.ATR(high, low, close, timeperiod=14)
df_2y['atr_pct'] = (df_2y['atr'] / df_2y['Close']) * 100

df_2y['is_weekend'] = (df_2y.index.dayofweek >= 5).astype(int)
df_2y['volatility_regime'] = pd.qcut(
    df_2y['atr_pct'],
    q=3,
    labels=[0, 1, 2],
    duplicates='drop'
).astype(float).fillna(1.0)

# Resistance features
df_2y['bb_upper'], df_2y['bb_middle'], df_2y['bb_lower'] = talib.BBANDS(close_detrended,
                                                                         timeperiod=20,
                                                                         nbdevup=2,
                                                                         nbdevdn=2,
                                                                         matype=0)
df_2y['bb_width'] = ((df_2y['bb_upper'] - df_2y['bb_lower']) / (df_2y['bb_middle'].abs() + 1e-10)) * 100
df_2y['distance_to_bb_upper'] = ((df_2y['bb_upper'] - df_2y['Close']) / (df_2y['Close'].abs() + 1e-10)) * 100

df_2y['rsi'] = talib.RSI(close_detrended, timeperiod=14)

# Double top
def detect_double_top_v4(df, window=30, tolerance=0.015):
    df['double_top'] = 0
    peaks_idx = argrelextrema(df['High'].values, np.greater, order=window//3)[0]
    for i in range(len(peaks_idx) - 1):
        idx1, idx2 = peaks_idx[i], peaks_idx[i+1]
        if idx2 >= len(df) or idx2 - idx1 > window:
            continue
        if abs(df['High'].iloc[idx1] - df['High'].iloc[idx2]) / df['High'].iloc[idx1] < tolerance:
            df.loc[df.index[idx2:min(idx2+window//2, len(df))], 'double_top'] = 1
    return df

def detect_head_and_shoulders_v4(df, window=40, tolerance=0.02):
    df['head_and_shoulders'] = 0
    peaks_idx = argrelextrema(df['High'].values, np.greater, order=window//3)[0]
    if len(peaks_idx) >= 3:
        for i in range(len(peaks_idx) - 2):
            left_shoulder = df['High'].iloc[peaks_idx[i]]
            head = df['High'].iloc[peaks_idx[i+1]]
            right_shoulder = df['High'].iloc[peaks_idx[i+2]]
            if head > left_shoulder and head > right_shoulder:
                if abs(left_shoulder - right_shoulder) / left_shoulder < tolerance:
                    df.loc[df.index[peaks_idx[i+2]:min(peaks_idx[i+2]+window//2, len(df))], 'head_and_shoulders'] = 1
    return df

def detect_resistance_v4(df, window=100, tolerance=0.02):
    df['near_resistance'] = 0
    df['resistance_strength'] = 0.0
    for i in range(window, len(df)):
        current_price = df['Close'].iloc[i]
        window_data = df.iloc[i-window:i]
        resistance_levels = window_data.nlargest(10, 'High')['High'].values
        for resistance in resistance_levels:
            if abs(current_price - resistance) / resistance < tolerance:
                df.loc[df.index[i], 'near_resistance'] = 1
                touches = np.sum(np.abs(window_data['High'].values - resistance) / resistance < tolerance)
                df.loc[df.index[i], 'resistance_strength'] = touches / 10
                break
    return df

df_2y = detect_double_top_v4(df_2y)
df_2y = detect_head_and_shoulders_v4(df_2y)
df_2y = detect_resistance_v4(df_2y)

# Fibonacci
FIBO_LOOKBACK = 100
df_2y['swing_high'] = df_2y['High'].rolling(window=FIBO_LOOKBACK).max()
df_2y['swing_low'] = df_2y['Low'].rolling(window=FIBO_LOOKBACK).min()

df_2y['fibo_0.382'] = df_2y['swing_high'] - (df_2y['swing_high'] - df_2y['swing_low']) * 0.382
df_2y['fibo_0.500'] = df_2y['swing_high'] - (df_2y['swing_high'] - df_2y['swing_low']) * 0.500
df_2y['fibo_0.618'] = df_2y['swing_high'] - (df_2y['swing_high'] - df_2y['swing_low']) * 0.618

df_2y['dist_to_fibo_0.382'] = (df_2y['Close'] - df_2y['fibo_0.382']) / (df_2y['Close'].abs() + 1e-10)
df_2y['dist_to_fibo_0.500'] = (df_2y['Close'] - df_2y['fibo_0.500']) / (df_2y['Close'].abs() + 1e-10)
df_2y['dist_to_fibo_0.618'] = (df_2y['Close'] - df_2y['fibo_0.618']) / (df_2y['Close'].abs() + 1e-10)

df_2y['fibo_range'] = (df_2y['swing_high'] - df_2y['swing_low']) / (df_2y['Close'].abs() + 1e-10)

df_2y['is_touching_fibo_level'] = (
    ((df_2y['Close'] - df_2y['fibo_0.382']).abs() / df_2y['Close'] < 0.01) |
    ((df_2y['Close'] - df_2y['fibo_0.500']).abs() / df_2y['Close'] < 0.01) |
    ((df_2y['Close'] - df_2y['fibo_0.618']).abs() / df_2y['Close'] < 0.01)
).astype(int)

# Composite features
df_2y['macd'], df_2y['macd_signal'], df_2y['macd_hist'] = talib.MACD(
    close_detrended, fastperiod=12, slowperiod=26, signalperiod=9)

df_2y['distance_to_ema200'] = ((df_2y['Close'] - df_2y['ema_200']) / (df_2y['ema_200'].abs() + 1e-10)) * 100
df_2y['ema_50_ema_200_gap'] = ((df_2y['ema_50'] - df_2y['ema_200']) / (df_2y['ema_200'].abs() + 1e-10)) * 100

df_2y['momentum_4h'] = df_2y['Close'].pct_change(4) * 100
df_2y['momentum_score'] = (
    df_2y['Close'].pct_change(1).rank(pct=True) * 0.3 +
    df_2y['Close'].pct_change(4).rank(pct=True) * 0.4 +
    df_2y['macd_hist'].rank(pct=True) * 0.3
)

df_2y['candle_body'] = abs(df_2y['Close'] - df_2y['Open'])
df_2y['candle_range'] = df_2y['High'] - df_2y['Low']
df_2y['candle_body_pct'] = (df_2y['candle_body'] / (df_2y['candle_range'] + 1e-10))

df_2y['volume_ma_24'] = df_2y['Volume'].rolling(24).mean()
df_2y['volume_ratio'] = df_2y['Volume'] / (df_2y['volume_ma_24'] + 1e-10)

df_2y['trend_strength'] = ((df_2y['ema_9'] - df_2y['ema_200']) / (df_2y['ema_200'].abs() + 1e-10)) * 100
df_2y['trend_consistency'] = df_2y['trend_strength'].rolling(12).std()

df_2y['momentum_volatility_adjusted'] = (
    df_2y['rsi'] * df_2y['atr_pct'] * df_2y['volume_ratio']
).rank(pct=True)

df_2y['close_position'] = ((df_2y['Close'] - df_2y['Low']) / (df_2y['candle_range'] + 1e-10))

print("   ✓ Features created")
print()

# Triple barrier labeling
print("Labeling triple barrier...")
TP_ATR_MULTIPLIER = 2.0
SL_ATR_MULTIPLIER = 1.0
N_BARS_FUTURE = 24

close_arr = df_2y['Close'].values
atr_arr = df_2y['atr'].values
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

print(f"   TP: {count_tp}, SL: {count_sl}, Time: {count_time}")
print()

# Data preparation
print("Preparing data...")
df_clean = df_2y[df_2y['target'] != 0].copy()

feature_cols = [col for col in df_clean.columns if col not in [
    'timestamp', 'Open', 'High', 'Low', 'Close', 'Volume',
    'SMA_200', 'Close_Detrended', 'High_Detrended', 'Low_Detrended',
    'atr', 'target', 'funding_rate', 'swing_high', 'swing_low',
    'fibo_0.382', 'fibo_0.500', 'fibo_0.618'
]]

X_full = df_clean[feature_cols].copy()
X_full = X_full.fillna(X_full.mean())
y = df_clean['target'].copy().map({1: 1, -1: 0})

print(f"   Features: {len(feature_cols)}")
print()

# Train/test split
print("Splitting 80/20...")
split_idx = int(len(X_full) * 0.8)

X_train = X_full.iloc[:split_idx]
X_test = X_full.iloc[split_idx:]
y_train = y.iloc[:split_idx]
y_test = y.iloc[split_idx:]

print(f"   Train: {len(X_train)} | Test: {len(X_test)}")
print()

# Feature selection
print("Feature selection...")
selector = SelectKBest(score_func=f_classif, k=min(30, len(feature_cols)))
X_train_selected = selector.fit_transform(X_train, y_train)
X_test_selected = selector.transform(X_test)
print(f"   ✓ Features selected")
print()

# XGBoost
print("Training XGBoost...")
ratio = (y_train == 0).sum() / (y_train == 1).sum()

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
    scale_pos_weight=ratio,
    verbosity=0
)

model.fit(X_train_selected, y_train)

y_pred_test = model.predict(X_test_selected)
test_acc = (y_pred_test == y_test).mean()

print(f"   ✓ XGBoost trained (test accuracy: {test_acc:.2%})")
print()

# Apply V4 Purifier Blocker
print("Applying V4 Purifier Blocker (Strict Regime Filter)...")
df_test = df_2y.loc[X_test.index].copy()
df_test['signal'] = y_pred_test

# V4 BLOCKER: ALL THREE CONDITIONS
blocker_mask = (df_test['Close'] < df_test['ema_200']) & \
               (df_test['ema_50'] < df_test['ema_200']) & \
               (df_test['adx'] > 25)

filtered_signals = df_test['signal'] * blocker_mask.astype(int)

entries_kept = (filtered_signals == 1).sum()
print(f"   ✓ {entries_kept} entry signals after blocker")
print(f"   Blocker efficiency: {blocker_mask.sum()}/{len(blocker_mask)} ({blocker_mask.sum()/len(blocker_mask)*100:.1f}%)")
print()

# Backtesting
print("Backtesting with V4 Purifier parameters...")
entries_series = pd.Series(filtered_signals == 1, index=df_test.index)

trades_df = apply_dynamic_sltp_to_signals(
    df=df_test,
    entries=entries_series,
    position_type='SHORT',
    initial_sl_mult=1.5,
    trail_mult=1.2,
    lateral_tp=1.2,
    moderate_tp=1.8,
    strong_tp=2.5,
    adx_drop_threshold=10,
    rsi_overbought=35
)

print(f"   ✓ {len(trades_df)} trades executed")
print()

# Capital simulation
print("=" * 80)
print("CAPITAL SIMULATION - $10,000 USD")
print("=" * 80)
print()

INITIAL_CAPITAL = 10000
capital = INITIAL_CAPITAL
equity_curve = [capital]
trade_pnls = []

for idx, trade in trades_df.iterrows():
    pnl_pct = trade['pnl_pct'] / 100
    trade_pnl_usd = capital * pnl_pct
    capital = capital + trade_pnl_usd
    equity_curve.append(capital)
    trade_pnls.append(pnl_pct)

final_capital = capital
total_pnl = final_capital - INITIAL_CAPITAL
total_return_pct = (total_pnl / INITIAL_CAPITAL) * 100

if len(trade_pnls) > 0:
    winning_trades = len([p for p in trade_pnls if p > 0])
    losing_trades = len([p for p in trade_pnls if p < 0])
    win_rate = (winning_trades / len(trade_pnls)) * 100

    if len(trade_pnls) > 1:
        returns_array = np.array(trade_pnls)
        sharpe = np.mean(returns_array) / (np.std(returns_array) + 1e-10) * np.sqrt(365 * 24)
    else:
        sharpe = 0

    cumulative = np.array(equity_curve)
    running_max = np.maximum.accumulate(cumulative)
    drawdown = (cumulative - running_max) / running_max
    max_drawdown_pct = drawdown.min() * 100

    gross_profit = sum([p for p in trade_pnls if p > 0])
    gross_loss = abs(sum([p for p in trade_pnls if p < 0]))
    profit_factor = gross_profit / gross_loss if gross_loss > 0 else np.inf

    sl_hits = trades_df['sl_hit'].sum()
    tp_hits = trades_df['tp_hit'].sum()
    early_exits = trades_df['early_exit'].sum()
else:
    winning_trades = 0
    losing_trades = 0
    win_rate = 0
    sharpe = 0
    max_drawdown_pct = 0
    profit_factor = 0
    sl_hits = 0
    tp_hits = 0
    early_exits = 0

print(f"Initial Capital:     ${INITIAL_CAPITAL:,.2f}")
print(f"Final Capital:       ${final_capital:,.2f}")
print(f"Total P&L:           ${total_pnl:,.2f}")
print(f"Return:              {total_return_pct:+.2f}%")
print()

print(f"Total Trades:        {len(trades_df)}")
print(f"Winning Trades:      {winning_trades} ({win_rate:.1f}%)")
print(f"Losing Trades:       {losing_trades}")
print(f"Profit Factor:       {profit_factor:.4f}")
print()

print(f"Sharpe Ratio:        {sharpe:.4f}")
print(f"Max Drawdown:        {max_drawdown_pct:.2f}%")
print()

if len(trades_df) > 0:
    print(f"SL Hits:             {sl_hits} ({sl_hits/len(trades_df)*100:.1f}%)")
    print(f"TP Hits:             {tp_hits} ({tp_hits/len(trades_df)*100:.1f}%)")
    print(f"Early Exits:         {early_exits} ({early_exits/len(trades_df)*100:.1f}%)")
else:
    print(f"SL Hits:             0 (N/A)")
    print(f"TP Hits:             0 (N/A)")
    print(f"Early Exits:         0 (N/A)")
print()

print("=" * 80)
print(f"V4 PURIFIER 2-YEAR BACKTEST: {total_return_pct:+.2f}% RETURN | SHARPE {sharpe:.4f}")
print("=" * 80)

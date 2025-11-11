import pandas as pd
import numpy as np
import pandas_ta as ta
import xgboost as xgb
from sklearn.feature_selection import SelectKBest, f_classif
import talib
import warnings
import sys
warnings.filterwarnings('ignore')

sys.path.append('/Users/jhonathan/scalpingBot/scripts')
from utils.dynamic_sltp import apply_dynamic_sltp_to_signals, check_early_exit_conditions

print("=" * 80)
print("V3.3 STRICT - 2-YEAR BACKTEST (80/20 TRAIN/TEST)")
print("Enhanced Regime Filter: EMA50 < EMA200 AND Price < EMA200 AND ADX > 25")
print("Analysis: Testing strict EMA50/EMA200 crossover as anti-bullish shield")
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
print("Engineering 86 features...")
close = df_2y['Close'].values.astype(np.float64)
high = df_2y['High'].values.astype(np.float64)
low = df_2y['Low'].values.astype(np.float64)
open_prices = df_2y['Open'].values.astype(np.float64)
volume = df_2y['Volume'].values.astype(np.float64)
close_detrended = df_2y['Close_Detrended'].values.astype(np.float64)

df_2y['ema_9'] = talib.EMA(close, timeperiod=9)
df_2y['ema_21'] = talib.EMA(close, timeperiod=21)
df_2y['ema_50'] = talib.EMA(close, timeperiod=50)
df_2y['ema_200'] = talib.EMA(close, timeperiod=200)

df_2y['macd'], df_2y['macd_signal'], df_2y['macd_hist'] = talib.MACD(
    close_detrended, fastperiod=12, slowperiod=26, signalperiod=9)

df_2y['rsi'] = talib.RSI(close_detrended, timeperiod=14)
df_2y['atr'] = talib.ATR(high, low, close, timeperiod=14)
df_2y['atr_pct'] = (df_2y['atr'] / df_2y['Close']) * 100

df_2y['adx'] = talib.ADX(high, low, close, timeperiod=14)

df_2y['bb_upper'], df_2y['bb_middle'], df_2y['bb_lower'] = talib.BBANDS(
    close_detrended, timeperiod=20, nbdevup=2, nbdevdn=2)

df_2y['momentum'] = df_2y['Close'].pct_change(10)
df_2y['volatility'] = df_2y['Close'].pct_change().rolling(20).std()
df_2y['volume_ma'] = df_2y['Volume'].rolling(20).mean()
df_2y['volume_ratio'] = df_2y['Volume'] / (df_2y['volume_ma'] + 1e-10)

print("   ✓ Features created")
print()

# Triple barrier labeling (INVERTED FOR SHORTS)
print("Labeling triple barrier (inverted for SHORT)...")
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
    'atr', 'target', 'funding_rate'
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

# Apply bearish filter with STRICT REGIME CHECK (V3.3 STRICT)
print("Applying V3.3 STRICT bearish regime filter...")
df_test = df_2y.loc[X_test.index].copy()
df_test['signal'] = y_pred_test

# V3.3 STRICT FILTER - Diagnostic Mode:
# Split into two regimes and track separately
ema50_below_ema200 = df_test['ema_50'] < df_test['ema_200']
ema50_above_ema200 = df_test['ema_50'] >= df_test['ema_200']

price_below_ema200 = df_test['Close'] < df_test['ema_200']
adx_strong = df_test['adx'] > 25

# Strict filter: all three conditions
filter_mask_strict = price_below_ema200 & adx_strong & ema50_below_ema200

# Count by regime
print(f"\n   Regime Breakdown (Test period only):")
print(f"   ├─ EMA50 > EMA200 (bullish): {ema50_above_ema200.sum()} candles ({ema50_above_ema200.sum()/len(df_test)*100:.1f}%)")
print(f"   └─ EMA50 < EMA200 (bearish): {ema50_below_ema200.sum()} candles ({ema50_below_ema200.sum()/len(df_test)*100:.1f}%)")

filtered_signals = df_test['signal'] * filter_mask_strict.astype(int)

entries_kept = (filtered_signals == 1).sum()
print(f"\n   Entry signals after V3.3 STRICT filter: {entries_kept}")
print(f"   Regime compliance: {filter_mask_strict.sum()}/{len(filter_mask_strict)} ({filter_mask_strict.sum()/len(filter_mask_strict)*100:.1f}%)")
print()

# Backtesting
print("Backtesting with V3.3 parameters...")
entries_series = pd.Series(filtered_signals == 1, index=df_test.index)

trades_df = apply_dynamic_sltp_to_signals(
    df=df_test,
    entries=entries_series,
    position_type='SHORT',
    initial_sl_mult=1.5,    # V3.1 parameter
    trail_mult=1.2,         # V3.1 parameter
    lateral_tp=1.2,         # V3.1 parameter
    moderate_tp=1.8,        # V3.1 parameter
    strong_tp=2.5,          # V3.1 parameter
    adx_drop_threshold=10,  # V3.1 parameter
    rsi_overbought=35       # V3.1 parameter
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
print(f"V3.3 STRICT 2-YEAR BACKTEST: {total_return_pct:+.2f}% RETURN | SHARPE {sharpe:.4f}")
print("=" * 80)

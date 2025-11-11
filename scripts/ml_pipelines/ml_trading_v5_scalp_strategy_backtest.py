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
from utils.dynamic_sltp import apply_dynamic_sltp_to_signals

print("=" * 80)
print("V5 SCALPER - AGGRESSIVE SCALPING STRATEGY - 2-YEAR BACKTEST")
print("Short Trades (3-5 candles) + Aggressive Position Sizing (5-10% risk)")
print("=" * 80)
print()

# Load data
data_file = '/Users/jhonathan/scalpingBot/data/eth_futures_1h_master_dataset.csv'
print(f"Loading data...")
df = pd.read_csv(data_file)
df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
df = df.set_index('timestamp')

print(f"   ✓ {len(df)} rows loaded")
df_2y = df.tail(17520).copy()
print(f"   Period: {df_2y.index[0]} to {df_2y.index[-1]}")
print()

if 'open_interest' in df_2y.columns:
    df_2y = df_2y.drop('open_interest', axis=1)

df_2y = df_2y.rename(columns={
    'open': 'Open', 'high': 'High', 'low': 'Low',
    'close': 'Close', 'volume': 'Volume'
})

# Feature engineering
print("Engineering features...")
df_2y['SMA_200'] = df_2y['Close'].rolling(window=200).mean()
df_2y['Close_Detrended'] = df_2y['Close'] - df_2y['SMA_200']
df_2y['High_Detrended'] = df_2y['High'] - df_2y['SMA_200']
df_2y['Low_Detrended'] = df_2y['Low'] - df_2y['SMA_200']

close = df_2y['Close'].values.astype(np.float64)
high = df_2y['High'].values.astype(np.float64)
low = df_2y['Low'].values.astype(np.float64)
open_prices = df_2y['Open'].values.astype(np.float64)
volume = df_2y['Volume'].values.astype(np.float64)
close_detrended = df_2y['Close_Detrended'].values.astype(np.float64)
high_detrended = df_2y['High_Detrended'].values.astype(np.float64)
low_detrended = df_2y['Low_Detrended'].values.astype(np.float64)

# Core features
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
df_2y['volatility_regime'] = pd.qcut(df_2y['atr_pct'], q=3, labels=[0, 1, 2], duplicates='drop').astype(float).fillna(1.0)

# Resistance features
df_2y['bb_upper'], df_2y['bb_middle'], df_2y['bb_lower'] = talib.BBANDS(close_detrended, timeperiod=20, nbdevup=2, nbdevdn=2, matype=0)
df_2y['bb_width'] = ((df_2y['bb_upper'] - df_2y['bb_lower']) / (df_2y['bb_middle'].abs() + 1e-10)) * 100
df_2y['distance_to_bb_upper'] = ((df_2y['bb_upper'] - df_2y['Close']) / (df_2y['Close'].abs() + 1e-10)) * 100
df_2y['rsi'] = talib.RSI(close_detrended, timeperiod=14)

# Patterns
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

# V4.2 OPTIMIZATION: WEIGHTED FIBONACCI DISTANCES
# 0.500 is the sweet spot for entries in SHORT - double weight it
df_2y['dist_to_fibo_0.382'] = (df_2y['Close'] - df_2y['fibo_0.382']) / (df_2y['Close'].abs() + 1e-10)
df_2y['dist_to_fibo_0.500'] = (df_2y['Close'] - df_2y['fibo_0.500']) / (df_2y['Close'].abs() + 1e-10) * 2.0  # DOUBLE WEIGHT - optimal level
df_2y['dist_to_fibo_0.618'] = (df_2y['Close'] - df_2y['fibo_0.618']) / (df_2y['Close'].abs() + 1e-10)

df_2y['fibo_range'] = (df_2y['swing_high'] - df_2y['swing_low']) / (df_2y['Close'].abs() + 1e-10)

# V4.2: SEPARATE TOUCHING FEATURES WITH BONUS FOR 0.500
df_2y['is_touching_fibo_0.382'] = ((df_2y['Close'] - df_2y['fibo_0.382']).abs() / df_2y['Close'] < 0.01).astype(int)
df_2y['is_touching_fibo_0.500'] = ((df_2y['Close'] - df_2y['fibo_0.500']).abs() / df_2y['Close'] < 0.01).astype(int) * 1.5  # BONUS WEIGHT
df_2y['is_touching_fibo_0.618'] = ((df_2y['Close'] - df_2y['fibo_0.618']).abs() / df_2y['Close'] < 0.01).astype(int)

# Combined touching (for backward compatibility)
df_2y['is_touching_fibo_level'] = (
    (df_2y['is_touching_fibo_0.382'] > 0) |
    (df_2y['is_touching_fibo_0.500'] > 0) |
    (df_2y['is_touching_fibo_0.618'] > 0)
).astype(int)

# Composite features
df_2y['macd'], df_2y['macd_signal'], df_2y['macd_hist'] = talib.MACD(close_detrended, fastperiod=12, slowperiod=26, signalperiod=9)
df_2y['distance_to_ema200'] = ((df_2y['Close'] - df_2y['ema_200']) / (df_2y['ema_200'].abs() + 1e-10)) * 100
df_2y['ema_50_ema_200_gap'] = ((df_2y['ema_50'] - df_2y['ema_200']) / (df_2y['ema_200'].abs() + 1e-10)) * 100
df_2y['momentum_4h'] = df_2y['Close'].pct_change(4) * 100
df_2y['momentum_score'] = (df_2y['Close'].pct_change(1).rank(pct=True) * 0.3 + df_2y['Close'].pct_change(4).rank(pct=True) * 0.4 + df_2y['macd_hist'].rank(pct=True) * 0.3)
df_2y['candle_body'] = abs(df_2y['Close'] - df_2y['Open'])
df_2y['candle_range'] = df_2y['High'] - df_2y['Low']
df_2y['candle_body_pct'] = (df_2y['candle_body'] / (df_2y['candle_range'] + 1e-10))
df_2y['volume_ma_24'] = df_2y['Volume'].rolling(24).mean()
df_2y['volume_ratio'] = df_2y['Volume'] / (df_2y['volume_ma_24'] + 1e-10)
df_2y['trend_strength'] = ((df_2y['ema_9'] - df_2y['ema_200']) / (df_2y['ema_200'].abs() + 1e-10)) * 100
df_2y['trend_consistency'] = df_2y['trend_strength'].rolling(12).std()
df_2y['momentum_volatility_adjusted'] = (df_2y['rsi'] * df_2y['atr_pct'] * df_2y['volume_ratio']).rank(pct=True)
df_2y['close_position'] = ((df_2y['Close'] - df_2y['Low']) / (df_2y['candle_range'] + 1e-10))

print("   ✓ Features engineered")
print()

# Triple barrier labeling - V5 SCALP AGGRESSIVE
# Shorter timeframe = quick profits
print("Labeling...")
TP_ATR_MULTIPLIER = 2.0  # Same TP for profits
SL_ATR_MULTIPLIER = 1.0  # Same SL for protection
N_BARS_FUTURE = 12  # V5: 12 candles (BALANCED) - short but not too short

close_arr = df_2y['Close'].values
atr_arr = df_2y['atr'].values
n_rows = len(df_2y)

targets = np.full(n_rows - N_BARS_FUTURE, np.nan)
tp_levels = close_arr[:-N_BARS_FUTURE] - (atr_arr[:-N_BARS_FUTURE] * TP_ATR_MULTIPLIER)
sl_levels = close_arr[:-N_BARS_FUTURE] + (atr_arr[:-N_BARS_FUTURE] * SL_ATR_MULTIPLIER)

for i in range(len(targets)):
    future_prices = close_arr[i+1:i+N_BARS_FUTURE+1]
    if (future_prices <= tp_levels[i]).any():
        targets[i] = 1
    elif (future_prices >= sl_levels[i]).any():
        targets[i] = -1
    else:
        targets[i] = 0

df_2y['target'] = np.nan
df_2y.iloc[:len(targets), df_2y.columns.get_loc('target')] = targets
df_2y = df_2y.dropna(subset=['target'])

print(f"   ✓ Labels created")
print()

# Data prep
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

# Train/test split
split_idx = int(len(X_full) * 0.8)
X_train = X_full.iloc[:split_idx]
X_test = X_full.iloc[split_idx:]
y_train = y.iloc[:split_idx]
y_test = y.iloc[split_idx:]

# Feature selection
print("Training model...")
selector = SelectKBest(score_func=f_classif, k=min(30, len(feature_cols)))
X_train_selected = selector.fit_transform(X_train, y_train)
X_test_selected = selector.transform(X_test)

# XGBoost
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
print(f"   ✓ Model trained (accuracy: {(y_pred_test == y_test).mean():.2%})")
print()

# ============================================================================
# V4.1: DYNAMIC POSITION SIZING BASED ON CONFIDENCE (predict_proba)
# ============================================================================

print("Applying V4 Blocker + V4.1 Dynamic Sizing...")

# GET CONFIDENCE SCORES (predict_proba)
probas = model.predict_proba(X_test_selected)[:, 1]
print(f"   Confidence (predict_proba) statistics:")
print(f"   ├─ Min: {probas.min():.4f}")
print(f"   ├─ Max: {probas.max():.4f}")
print(f"   ├─ Mean: {probas.mean():.4f}")
print(f"   └─ Std: {probas.std():.4f}")
print()

# Apply V4 Blocker
df_test = df_2y.loc[X_test.index].copy()
df_test['signal'] = y_pred_test
df_test['confidence'] = probas

blocker_mask = (df_test['Close'] < df_test['ema_200']) & \
               (df_test['ema_50'] < df_test['ema_200']) & \
               (df_test['adx'] > 25)

filtered_signals = df_test['signal'] * blocker_mask.astype(int)
filtered_confidence = df_test['confidence'] * blocker_mask.astype(int)

print(f"Applying blocker...")
print(f"   ✓ Blocker applied ({blocker_mask.sum()}/{len(blocker_mask)} = {blocker_mask.sum()/len(blocker_mask)*100:.1f}%)")
print()

# V4.1 DYNAMIC POSITION SIZING LOGIC
print("Mapping confidence to position sizes (V4.1)...")

# Position size multipliers based on confidence
conditions = [
    (filtered_confidence > 0.75),
    (filtered_confidence > 0.65),
    (filtered_confidence > 0.55),
    (filtered_confidence <= 0.55)
]

choices = [
    4.0,   # V5 AGGRESSIVE: 4.0x risk for > 75% confidence (10.0% risk!)
    2.5,   # 2.5x risk for 65%-75% (6.25%)
    1.5,   # 1.5x risk for 55%-65% (3.75%)
    1.0    # 1.0x risk for < 55% (2.5%)
]

dynamic_multipliers = np.select(conditions, choices, default=0.0)

# Base risk per trade is 2.5% (as decimal 0.025)
BASE_RISK = 0.025

# Convert multipliers to actual position sizes (in decimal form)
# These multipliers scale the base 2.5% risk
dynamic_position_sizes = dynamic_multipliers * BASE_RISK

# Only apply position size where we have entries
position_size_array = np.where(filtered_signals == 1, dynamic_position_sizes, 0.0)

print(f"Position size distribution:")
entry_indices = np.where(filtered_signals == 1)[0]
if len(entry_indices) > 0:
    entry_sizes = position_size_array[entry_indices] * 100
    print(f"   ├─ Min: {entry_sizes.min():.2f}%")
    print(f"   ├─ Max: {entry_sizes.max():.2f}%")
    print(f"   ├─ Mean: {entry_sizes.mean():.2f}%")
    print(f"   ├─ Median: {np.median(entry_sizes):.2f}%")
    print(f"   └─ Total entries with dynamic sizing: {len(entry_indices)}")
print()

# Backtesting with dynamic sizing
print("Executing trades with dynamic position sizing...")
entries_series = pd.Series(filtered_signals == 1, index=df_test.index)

trades_df = apply_dynamic_sltp_to_signals(
    df=df_test,
    entries=entries_series,
    position_type='SHORT',
    # V5 SCALP STRATEGY - AGGRESSIVE SL/TP FOR SHORT DURATION
    # Target: Quick scalps (3-5 candles), higher risk/reward
    initial_sl_mult=1.5,     # Tight SL for scalps (was 2.0, now tighter)
    trail_mult=1.0,          # Aggressive trailing (was 1.5, now tighter for quick exits)
    lateral_tp=1.0,          # SCALP TP: 1.0 × ATR (quick 1-2% target)
    moderate_tp=1.5,         # SCALP TP: 1.5 × ATR (medium 2-3% target)
    strong_tp=2.0,           # SCALP TP: 2.0 × ATR (strong 3-4% target)
    adx_drop_threshold=15,   # Exit if ADX drops (regime change - scalp exit signal)
    rsi_overbought=40        # More aggressive overbought detection
)

print(f"   ✓ {len(trades_df)} trades executed")
print()

# ============================================================================
# CAPITAL SIMULATION WITH DYNAMIC SIZING
# ============================================================================

print("=" * 80)
print("CAPITAL SIMULATION RESULTS - $10,000 USD (V4.1 Dynamic Sizing)")
print("=" * 80)
print()

INITIAL_CAPITAL = 10000
capital = INITIAL_CAPITAL
equity_curve = [capital]
trade_pnls = []
trade_details = []

# CRITICAL: Apply dynamic position sizing to each trade
# trades_df has 'entry_idx' which is the position in df_test
for idx, (trade_row_idx, trade) in enumerate(trades_df.iterrows(), 1):
    # Get the entry index from the trade
    entry_idx = int(trade['entry_idx'])

    # Use entry_idx to look up the position multiplier
    if entry_idx < len(position_size_array):
        position_multiplier = position_size_array[entry_idx]
    else:
        position_multiplier = 1.0

    # If no position multiplier (shouldn't happen, but safety check)
    if position_multiplier <= 0:
        position_multiplier = 1.0  # Fall back to base 1.0x

    # Apply position sizing to PnL
    # Original pnl_pct is based on 2.5% risk
    # We scale it by the multiplier
    pnl_pct_base = (trade['pnl_pct'] / 100) * position_multiplier

    trade_pnl_usd = capital * pnl_pct_base
    capital = capital + trade_pnl_usd
    equity_curve.append(capital)
    trade_pnls.append(pnl_pct_base)

    trade_details.append({
        'trade': idx,
        'entry_idx': entry_idx,
        'position_mult': position_multiplier,
        'pnl_pct_orig': trade['pnl_pct'],
        'pnl_pct_adjusted': pnl_pct_base * 100,
        'pnl_usd': trade_pnl_usd,
        'capital_after': capital,
        'exit_type': 'SL' if trade['sl_hit'] else ('TP' if trade['tp_hit'] else 'Early Exit')
    })

final_capital = capital
total_pnl = final_capital - INITIAL_CAPITAL
total_return_pct = (total_pnl / INITIAL_CAPITAL) * 100

# Metrics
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
    max_drawdown_usd = running_max[np.argmin(drawdown)] + (running_max[np.argmin(drawdown)] * drawdown.min())

    gross_profit = sum([p for p in trade_pnls if p > 0])
    gross_loss = abs(sum([p for p in trade_pnls if p < 0]))
    profit_factor = gross_profit / gross_loss if gross_loss > 0 else np.inf

    avg_win = np.mean([p for p in trade_pnls if p > 0]) * 100 if winning_trades > 0 else 0
    avg_loss = np.mean([p for p in trade_pnls if p < 0]) * 100 if losing_trades > 0 else 0

    sl_hits = trades_df['sl_hit'].sum()
    tp_hits = trades_df['tp_hit'].sum()
    early_exits = trades_df['early_exit'].sum()
else:
    winning_trades = 0
    losing_trades = 0
    win_rate = 0
    sharpe = 0
    max_drawdown_pct = 0
    max_drawdown_usd = 0
    profit_factor = 0
    avg_win = 0
    avg_loss = 0
    sl_hits = 0
    tp_hits = 0
    early_exits = 0

# Print results
print(f"INITIAL CAPITAL:           ${INITIAL_CAPITAL:>12,.2f}")
print(f"FINAL CAPITAL:             ${final_capital:>12,.2f}")
print(f"TOTAL P&L:                 ${total_pnl:>12,.2f}")
print(f"RETURN:                    {total_return_pct:>11.2f}%")
print()

print(f"TRADES SUMMARY:")
print(f"├─ Total Trades:           {len(trades_df):>12}")
print(f"├─ Winning Trades:         {winning_trades:>12} ({win_rate:.1f}%)")
print(f"├─ Losing Trades:          {losing_trades:>12} ({100-win_rate:.1f}%)")
print(f"├─ Avg Win (% per trade):  {avg_win:>12.2f}%")
print(f"├─ Avg Loss (% per trade): {avg_loss:>12.2f}%")
print(f"└─ Profit Factor:          {profit_factor:>12.4f}")
print()

print(f"RISK METRICS:")
print(f"├─ Sharpe Ratio:           {sharpe:>12.4f}")
print(f"├─ Max Drawdown:           {max_drawdown_pct:>12.2f}%")
print(f"├─ Max DD in USD:          ${max_drawdown_usd:>11,.2f}")
print(f"└─ Volatility (std):       {np.std(trade_pnls)*100 if len(trade_pnls) > 1 else 0:>12.2f}%")
print()

print(f"EXIT BREAKDOWN:")
print(f"├─ SL Hits:                {sl_hits:>12} ({sl_hits/len(trades_df)*100:.1f}%)")
print(f"├─ TP Hits:                {tp_hits:>12} ({tp_hits/len(trades_df)*100:.1f}%)")
print(f"└─ Early Exits:            {early_exits:>12} ({early_exits/len(trades_df)*100:.1f}%)")
print()

print("=" * 80)
print(f"V4.1 DYNAMIC SIZING 2-YEAR BACKTEST: {total_return_pct:+.2f}% RETURN | SHARPE {sharpe:.4f}")
print("=" * 80)
print()

# Comparison with V4
print("=" * 80)
print("COMPARISON: V4 vs V4.1")
print("=" * 80)
print()
print(f"{'Metric':<30} {'V4 (Fixed)':<20} {'V4.1 (Dynamic)':<20} {'Improvement':<15}")
print("-" * 85)
print(f"{'Return':<30} {'-1.93%':<20} {total_return_pct:+.2f}%{'':<15} {total_return_pct - (-1.93):+.2f}pp")
print(f"{'Sharpe':<30} {'-0.0462':<20} {sharpe:.4f}{'':<15} {sharpe - (-0.0462):+.4f}")
print(f"{'Trades':<30} {'174':<20} {len(trades_df):<20} {len(trades_df) - 174}")
print(f"{'Win Rate':<30} {'32.8%':<20} {win_rate:.1f}%{'':<15} {win_rate - 32.8:+.1f}pp")
print(f"{'Profit Factor':<30} {'0.9985':<20} {profit_factor:.4f}{'':<15} {profit_factor - 0.9985:+.4f}")
print(f"{'Max Drawdown':<30} {'-18.49%':<20} {max_drawdown_pct:.2f}%{'':<15} {max_drawdown_pct - (-18.49):+.2f}pp")
print()

# ============================================================================
# TOP TRADES ANALYSIS
# ============================================================================

print("=" * 100)
print("TOP 5 WINNING TRADES")
print("=" * 100)
trade_details_sorted_win = sorted(trade_details, key=lambda x: x['pnl_usd'], reverse=True)[:5]
for i, trade in enumerate(trade_details_sorted_win, 1):
    print(f"{i}. Trade {trade['trade']:3d} | Entry Idx: {trade['entry_idx']:5d} | "
          f"Orig PnL: {trade['pnl_pct_orig']:+7.2f}% | "
          f"Mult: {trade['position_mult']:.2f}x | "
          f"Adjusted PnL: {trade['pnl_pct_adjusted']:+7.2f}% | "
          f"USD Gain: ${trade['pnl_usd']:+8.2f} | "
          f"Exit: {trade['exit_type']}")
print()

print("=" * 100)
print("TOP 5 LOSING TRADES")
print("=" * 100)
trade_details_sorted_loss = sorted(trade_details, key=lambda x: x['pnl_usd'])[:5]
for i, trade in enumerate(trade_details_sorted_loss, 1):
    print(f"{i}. Trade {trade['trade']:3d} | Entry Idx: {trade['entry_idx']:5d} | "
          f"Orig PnL: {trade['pnl_pct_orig']:+7.2f}% | "
          f"Mult: {trade['position_mult']:.2f}x | "
          f"Adjusted PnL: {trade['pnl_pct_adjusted']:+7.2f}% | "
          f"USD Loss: ${trade['pnl_usd']:+8.2f} | "
          f"Exit: {trade['exit_type']}")
print()

print("=" * 100)
print("POSITION SIZING DISTRIBUTION ANALYSIS")
print("=" * 100)

multiplier_1_0x = len([t for t in trade_details if t['position_mult'] == 1.0])
multiplier_1_5x = len([t for t in trade_details if t['position_mult'] == 1.5])
multiplier_2_0x = len([t for t in trade_details if t['position_mult'] == 2.0])
multiplier_0_5x = len([t for t in trade_details if t['position_mult'] == 0.5])

print(f"Trades at 0.5x (1.25% risk, <55% confidence):  {multiplier_0_5x:3d} trades")
print(f"Trades at 1.0x (2.50% risk, 55-65% confidence): {multiplier_1_0x:3d} trades")
print(f"Trades at 1.5x (3.75% risk, 65-75% confidence): {multiplier_1_5x:3d} trades")
print(f"Trades at 2.0x (5.00% risk, >75% confidence):   {multiplier_2_0x:3d} trades")
print()

# Win rate by sizing tier
def get_win_rate_by_multiplier(mult_value):
    trades_at_mult = [t for t in trade_details if t['position_mult'] == mult_value]
    if not trades_at_mult:
        return 0, 0
    wins = len([t for t in trades_at_mult if t['pnl_usd'] > 0])
    win_rate = (wins / len(trades_at_mult)) * 100
    return win_rate, len(trades_at_mult)

print("Win Rate by Position Size Tier:")
for mult, label in [(0.5, "0.5x"), (1.0, "1.0x"), (1.5, "1.5x"), (2.0, "2.0x")]:
    wr, count = get_win_rate_by_multiplier(mult)
    print(f"  {label}: {wr:.1f}% win rate ({int(wr * count / 100)}/{count} trades)")
print()

print("=" * 100)
print("EQUITY CURVE SUMMARY")
print("=" * 100)
print(f"Starting Capital:     ${INITIAL_CAPITAL:>12,.2f}")
print(f"Peak Capital:         ${max(equity_curve):>12,.2f}")
print(f"Final Capital:        ${final_capital:>12,.2f}")
print(f"Total Profit:         ${total_pnl:>12,.2f}")
print(f"Return %:             {total_return_pct:>12.2f}%")
print()

# Drawdown phases
max_eq = max(equity_curve)
dd_from_peak = [(max_eq - eq) / max_eq * 100 for eq in equity_curve]
print(f"Current Drawdown:     {dd_from_peak[-1]:>12.2f}%")
print(f"Deepest Drawdown:     {min(dd_from_peak):>12.2f}%")
print()

print("=" * 100)
print("✅ V4.1 DYNAMIC SIZING BACKTEST COMPLETE - $10,000 USD CAPITAL")
print("=" * 100)

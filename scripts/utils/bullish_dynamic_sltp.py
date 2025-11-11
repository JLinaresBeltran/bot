"""
BULLISH DYNAMIC SL/TP MODULE
============================
Specialized dynamic stop loss and take profit logic for bullish markets

Key Differences from Lateral Markets (V8):
- TIGHTER Stop Loss (protect losses quickly in breaks)
- WIDER Take Profit (let winners run in trends)
- ADX-dependent TP multipliers (higher ADX = wider TP)
- Early exit signals tailored for trend exhaustion
"""

import numpy as np
import pandas as pd
import warnings
warnings.filterwarnings('ignore')


def calculate_bullish_trailing_sl(entry_price, current_price, current_atr,
                                   trail_multiplier=2.0, min_protection_pct=0.025):
    """
    Calculate trailing stop loss for bullish trades.

    For bullish: SL should trail upward with price but never move down.
    Tighter than lateral to protect against sudden reversals.

    Parameters:
    -----------
    entry_price : float
        Price where we entered
    current_price : float
        Current market price
    current_atr : float
        Current ATR value
    trail_multiplier : float
        How many ATRs below current price (default 2.0 for bullish)
    min_protection_pct : float
        Minimum % protection below entry (default 2.5%)

    Returns:
    --------
    float : Stop loss level (always moves up, never down)
    """

    # SL is always current_price - (ATR × multiplier)
    # But never lower than minimum protection
    trailing_sl = current_price - (current_atr * trail_multiplier)
    min_sl = entry_price * (1 - min_protection_pct)

    # Return max: never let SL go below entry minus protection
    return max(min_sl, trailing_sl)


def calculate_bullish_dynamic_tp(entry_price, current_atr, adx, rsi,
                                position_type='LONG',
                                weak_tp=2.5,
                                moderate_tp=4.0,
                                strong_tp=6.0,
                                very_strong_tp=8.0,
                                adx_moderate=30,
                                adx_strong=40,
                                adx_very_strong=50):
    """
    Calculate dynamic take profit for bullish trades.

    Bullish TP strategy: More aggressive than lateral
    - Weak trend (ADX 25-30): 2.5×ATR
    - Moderate trend (ADX 30-40): 4.0×ATR
    - Strong trend (ADX 40-50): 6.0×ATR
    - Very strong (ADX 50+): 8.0×ATR

    Parameters:
    -----------
    entry_price : float
        Entry price
    current_atr : float
        Current ATR
    adx : float
        Current ADX value
    rsi : float
        Current RSI (to reduce TP if overbought)
    position_type : str
        'LONG' or 'SHORT'
    weak_tp, moderate_tp, strong_tp, very_strong_tp : float
        ATR multipliers for each trend strength

    Returns:
    --------
    float : Take profit level
    """

    # Determine TP multiplier based on ADX
    if adx >= adx_very_strong:
        tp_multiplier = very_strong_tp
    elif adx >= adx_strong:
        tp_multiplier = strong_tp
    elif adx >= adx_moderate:
        tp_multiplier = moderate_tp
    else:
        tp_multiplier = weak_tp

    # Reduce TP if RSI is very overbought (avoid getting caught in reversals)
    if rsi > 80:
        tp_multiplier *= 0.8  # Reduce by 20%

    if position_type == 'LONG':
        return entry_price + (current_atr * tp_multiplier)
    else:
        return entry_price - (current_atr * tp_multiplier)


def check_bullish_early_exit(df, idx, position_type='LONG',
                             adx_exhaustion_threshold=50,
                             adx_drop_threshold=8,
                             rsi_overbought=80,
                             rsi_persistence=2,
                             volume_ratio_threshold=0.8):
    """
    Check for early exit signals specific to bullish trades.

    Exit conditions for bullish:
    1. Support break: Price closes below EMA50
    2. ADX exhaustion: ADX > 50 then drops > threshold
    3. Overbought exhaustion: RSI > 80 for 2+ consecutive candles
    4. Volume divergence: Price up but volume down
    5. Momentum shift: MACD histogram turned negative

    Parameters:
    -----------
    df : pd.DataFrame
        Full dataframe with OHLCV and indicators
    idx : int
        Current candle index
    position_type : str
        'LONG' or 'SHORT'
    ... : various thresholds

    Returns:
    --------
    bool, str : (should_exit, reason)
    """

    if idx >= len(df) or idx < 1:
        return False, "Index out of bounds"

    current = df.iloc[idx]
    previous = df.iloc[idx-1]

    # EXIT 1: Support break (HARD STOP for bullish)
    if position_type == 'LONG':
        if 'ema_50' in current.index:
            if current['Close'] < current['ema_50']:
                return True, "Exit1_LongSupport_EMA50_break"

    # EXIT 2: ADX exhaustion
    if 'adx' in current.index and 'adx' in previous.index:
        if (current['adx'] > adx_exhaustion_threshold and
            current['adx'] - previous['adx'] < -adx_drop_threshold):
            return True, "Exit2_ADX_exhaustion"

    # EXIT 3: Overbought persistence (RSI > 80 for 2+ candles)
    if 'rsi' in current.index and 'rsi' in previous.index:
        if idx >= 2:
            candle_minus_2 = df.iloc[idx-2]
            if ('rsi' in candle_minus_2.index and
                current['rsi'] > rsi_overbought and
                previous['rsi'] > rsi_overbought):
                return True, "Exit3_Overbought_persistent"

    # EXIT 4: Volume divergence (price up, volume down)
    if 'Volume' in current.index and 'volume_ma_24' in current.index:
        if position_type == 'LONG':
            if (current['Close'] > previous['Close'] and
                current['Volume'] < current['volume_ma_24'] * volume_ratio_threshold):
                return True, "Exit4_Volume_divergence"

    # EXIT 5: MACD histogram turned negative
    if 'macd_hist' in current.index and 'macd_hist' in previous.index:
        if previous['macd_hist'] > 0 and current['macd_hist'] < 0:
            return True, "Exit5_MACD_histogram_negative"

    return False, "No_early_exit"


def apply_bullish_dynamic_sltp(df, entries, position_type='LONG',
                               initial_sl_mult=2.0, trail_mult=2.0,
                               weak_tp=2.5, moderate_tp=4.0, strong_tp=6.0, very_strong_tp=8.0,
                               adx_moderate=30, adx_strong=40, adx_very_strong=50,
                               adx_drop_threshold=8, rsi_overbought=80):
    """
    Apply bullish dynamic SL/TP to entry signals.

    Simulates trading from entry to exit with dynamic management.

    Parameters:
    -----------
    df : pd.DataFrame
        Full dataframe with OHLCV and indicators
    entries : array-like or pd.Series
        Boolean array or Series where True = entry signal
    position_type : str
        'LONG' or 'SHORT'
    ... : various parameters

    Returns:
    --------
    pd.DataFrame : Results with entry, exit, PnL, etc.
    """

    trades = []

    for i in range(len(df)):
        # Handle both numpy array and pandas Series with iloc
        if isinstance(entries, pd.Series):
            entry_signal = entries.iloc[i]
        else:
            entry_signal = entries[i]

        if entry_signal == False or not entry_signal:
            continue

        # Entry
        entry_idx = i
        entry_price = df['Close'].iloc[entry_idx]
        entry_atr = df.get('atr', pd.Series([1.0]*len(df))).iloc[entry_idx]
        entry_adx = df.get('adx', pd.Series([25.0]*len(df))).iloc[entry_idx]

        # Initialize SL and TP
        current_price = entry_price
        sl = entry_price - (entry_atr * initial_sl_mult)
        tp = calculate_bullish_dynamic_tp(entry_price, entry_atr, entry_adx,
                                         df.get('rsi', pd.Series([50.0]*len(df))).iloc[entry_idx],
                                         position_type, weak_tp, moderate_tp, strong_tp, very_strong_tp,
                                         adx_moderate, adx_strong, adx_very_strong)

        exit_price = None
        exit_idx = None
        exit_reason = "Time_barrier"
        pnl = 0.0

        # Walk through future candles
        for j in range(entry_idx + 1, min(entry_idx + 25, len(df))):
            current_price = df['Close'].iloc[j]
            current_atr = df.get('atr', pd.Series([1.0]*len(df))).iloc[j]
            current_adx = df.get('adx', pd.Series([25.0]*len(df))).iloc[j]
            current_rsi = df.get('rsi', pd.Series([50.0]*len(df))).iloc[j]

            # Update trailing SL
            sl = calculate_bullish_trailing_sl(entry_price, current_price, current_atr, trail_mult)

            # Update TP based on current conditions
            tp = calculate_bullish_dynamic_tp(entry_price, current_atr, current_adx, current_rsi,
                                             position_type, weak_tp, moderate_tp, strong_tp, very_strong_tp,
                                             adx_moderate, adx_strong, adx_very_strong)

            # Check exit conditions
            if position_type == 'LONG':
                # SL hit
                if df['Low'].iloc[j] < sl:
                    exit_price = sl
                    exit_idx = j
                    exit_reason = "Stop_loss_hit"
                    pnl = (exit_price - entry_price) / entry_price
                    break

                # TP hit
                if df['High'].iloc[j] > tp:
                    exit_price = tp
                    exit_idx = j
                    exit_reason = "Take_profit_hit"
                    pnl = (exit_price - entry_price) / entry_price
                    break

                # Early exit
                should_exit, reason = check_bullish_early_exit(df, j, position_type, adx_drop_threshold=adx_drop_threshold,
                                                               rsi_overbought=rsi_overbought)
                if should_exit:
                    exit_price = current_price
                    exit_idx = j
                    exit_reason = reason
                    pnl = (exit_price - entry_price) / entry_price
                    break

            # Default: exit at time barrier
            if j == min(entry_idx + 24, len(df) - 1):
                exit_price = current_price
                exit_idx = j
                exit_reason = "Time_barrier"
                pnl = (exit_price - entry_price) / entry_price

        # Record trade
        if exit_price is not None:
            trades.append({
                'entry_idx': entry_idx,
                'exit_idx': exit_idx,
                'entry_price': entry_price,
                'exit_price': exit_price,
                'entry_date': df.index[entry_idx] if hasattr(df.index, '__getitem__') else entry_idx,
                'exit_date': df.index[exit_idx] if hasattr(df.index, '__getitem__') else exit_idx,
                'pnl': pnl,
                'exit_reason': exit_reason,
                'winning': 1 if pnl > 0 else 0,
            })

    return pd.DataFrame(trades)


if __name__ == "__main__":
    print("Bullish Dynamic SL/TP Module")
    print("This module is designed to be imported into ML pipelines")
    print()
    print("Usage:")
    print("  from scripts.utils.bullish_dynamic_sltp import apply_bullish_dynamic_sltp")
    print("  trades_df = apply_bullish_dynamic_sltp(df, entries, ...)")

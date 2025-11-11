"""
Dynamic Stop Loss and Take Profit Utilities

This module provides functions for calculating dynamic SL/TP levels
based on market conditions (ATR, ADX, Fibonacci levels).

Author: Trading Bot V8
Date: 2025-11-10
"""

import numpy as np
import pandas as pd


def calculate_trailing_sl(entry_price, current_price, current_atr,
                          position_type='LONG', trail_multiplier=1.5,
                          min_protection_pct=0.02):
    """
    Calculate trailing stop loss based on ATR.

    The SL moves in favor of the trade as price moves favorably,
    but never moves against the trade.

    Parameters:
    -----------
    entry_price : float
        Price at which position was entered
    current_price : float
        Current market price
    current_atr : float
        Current Average True Range
    position_type : str
        'LONG' or 'SHORT'
    trail_multiplier : float
        ATR multiplier for trailing distance (default 1.5)
    min_protection_pct : float
        Minimum protection as percentage of entry (default 0.02 = 2%)

    Returns:
    --------
    float : New stop loss level
    """
    if position_type == 'LONG':
        # SL below current price
        new_sl = current_price - (current_atr * trail_multiplier)
        # Minimum protection: at least 2% below entry
        min_sl = entry_price * (1 - min_protection_pct)
        return max(min_sl, new_sl)

    else:  # SHORT
        # SL above current price
        new_sl = current_price + (current_atr * trail_multiplier)
        # Minimum protection: at least 2% above entry
        max_sl = entry_price * (1 + min_protection_pct)
        return min(max_sl, new_sl)


def calculate_dynamic_tp(entry_price, current_atr, adx,
                        position_type='LONG',
                        lateral_mult=1.0, moderate_mult=2.0, strong_mult=3.0,
                        adx_lateral=25, adx_strong=35):
    """
    Calculate dynamic take profit based on market regime (ADX).

    - Lateral market (low ADX): Closer TP to capture quick profits
    - Moderate trend: Medium TP
    - Strong trend (high ADX): Farther TP to let winners run

    Parameters:
    -----------
    entry_price : float
        Price at which position was entered
    current_atr : float
        Current Average True Range
    adx : float
        Current ADX value
    position_type : str
        'LONG' or 'SHORT'
    lateral_mult : float
        TP multiplier for lateral markets (default 1.5)
    moderate_mult : float
        TP multiplier for moderate trends (default 2.5)
    strong_mult : float
        TP multiplier for strong trends (default 4.0)
    adx_lateral : float
        ADX threshold for lateral market (default 25)
    adx_strong : float
        ADX threshold for strong trend (default 35)

    Returns:
    --------
    float : Take profit level
    """
    # Determine regime and multiplier
    if adx < adx_lateral:
        # Lateral market - quick profits
        tp_multiplier = lateral_mult
    elif adx < adx_strong:
        # Moderate trend
        tp_multiplier = moderate_mult
    else:
        # Strong trend - let it run
        tp_multiplier = strong_mult

    # Calculate TP
    if position_type == 'LONG':
        return entry_price + (current_atr * tp_multiplier)
    else:  # SHORT
        return entry_price - (current_atr * tp_multiplier)


def snap_to_fibonacci(target_price, fibo_levels, direction='up', tolerance=0.002):
    """
    Adjust target price to nearest Fibonacci level if within tolerance.

    Parameters:
    -----------
    target_price : float
        Original target price
    fibo_levels : dict
        Dictionary with keys like 'fibo_0_382', 'fibo_0_500', 'fibo_0_618'
    direction : str
        'up' to snap to higher fibo, 'down' to snap to lower fibo
    tolerance : float
        Maximum distance as percentage (default 0.002 = 0.2%)

    Returns:
    --------
    float : Adjusted target price (or original if no fibo nearby)
    """
    if not fibo_levels or pd.isna(target_price):
        return target_price

    # Extract fibo values
    fibo_values = []
    for key in ['fibo_0_382', 'fibo_0_500', 'fibo_0_618']:
        if key in fibo_levels and not pd.isna(fibo_levels[key]):
            fibo_values.append(fibo_levels[key])

    if not fibo_values:
        return target_price

    # Find nearest fibo level
    fibo_array = np.array(fibo_values)
    distances = np.abs(fibo_array - target_price) / target_price

    # Check if any fibo is within tolerance
    min_idx = np.argmin(distances)
    min_distance = distances[min_idx]

    if min_distance <= tolerance:
        nearest_fibo = fibo_array[min_idx]

        # Apply direction preference
        if direction == 'up' and nearest_fibo > target_price:
            return nearest_fibo
        elif direction == 'down' and nearest_fibo < target_price:
            return nearest_fibo

    return target_price


def check_early_exit_conditions(df, idx, position_type='LONG',
                                adx_threshold=30, rsi_overbought=70, rsi_oversold=30,
                                adx_drop_threshold=10):
    """
    Check if early exit conditions are met (before SL/TP).

    Conditions:
    1. Overbought/Oversold + Strong Trend (reversal risk)
    2. Regime change (ADX drops significantly)
    3. Fibonacci target + RSI divergence

    Parameters:
    -----------
    df : pd.DataFrame
        DataFrame with technical indicators
    idx : int
        Current index in dataframe
    position_type : str
        'LONG' or 'SHORT'
    adx_threshold : float
        ADX level considered strong trend
    rsi_overbought : float
        RSI level considered overbought
    rsi_oversold : float
        RSI level considered oversold
    adx_drop_threshold : float
        Minimum ADX drop to signal regime change

    Returns:
    --------
    tuple : (should_exit: bool, exit_reason: str)
    """
    if idx < 2:  # Need at least 2 candles of history
        return False, None

    # Detect column case
    adx_col = 'ADX' if 'ADX' in df.columns else 'adx'
    rsi_col = 'RSI' if 'RSI' in df.columns else 'rsi'

    current = df.iloc[idx]
    prev = df.iloc[idx - 1]

    # Check if columns exist
    if adx_col not in df.columns or rsi_col not in df.columns:
        return False, None

    # Condition 1: Overbought/Oversold + Strong Trend
    if position_type == 'LONG':
        if current[adx_col] > adx_threshold and current[rsi_col] > rsi_overbought:
            return True, 'Overbought + Strong Trend Reversal Risk'
    else:  # SHORT
        if current[adx_col] > adx_threshold and current[rsi_col] < rsi_oversold:
            return True, 'Oversold + Strong Trend Reversal Risk'

    # Condition 2: Regime Change (ADX drops significantly)
    if prev[adx_col] > adx_threshold and current[adx_col] < (prev[adx_col] - adx_drop_threshold):
        return True, 'Regime Change - ADX Drop'

    # Condition 3: Fibonacci + RSI divergence
    # Check if price reached fibo 0.618 and RSI shows divergence
    if position_type == 'LONG':
        if (not pd.isna(current.get('dist_to_fibo_0.618', np.nan)) and
            current.get('dist_to_fibo_0.618', float('inf')) < 0.005 and  # Within 0.5% of fibo
            current[rsi_col] < prev[rsi_col]):  # RSI divergence (price up, RSI down)
            return True, 'Fibonacci 0.618 + RSI Divergence'
    else:  # SHORT
        if (not pd.isna(current.get('dist_to_fibo_0.618', np.nan)) and
            current.get('dist_to_fibo_0.618', float('inf')) < 0.005 and
            current[rsi_col] > prev[rsi_col]):  # RSI divergence (price down, RSI up)
            return True, 'Fibonacci 0.618 + RSI Divergence'

    return False, None


def apply_dynamic_sltp_to_signals(df, entries, position_type='LONG',
                                  initial_sl_mult=2.0, trail_mult=1.5,
                                  lateral_tp=1.0, moderate_tp=2.0, strong_tp=3.0,
                                  adx_drop_threshold=10, rsi_overbought=70):
    """
    Apply dynamic SL/TP logic to a series of entry signals.

    This function simulates position management with:
    - Initial SL based on entry ATR
    - Trailing SL that moves with price
    - Dynamic TP based on ADX regime
    - Early exit conditions

    Parameters:
    -----------
    df : pd.DataFrame
        DataFrame with OHLC, ATR, ADX, RSI, Fibonacci features
    entries : pd.Series
        Boolean series indicating entry signals
    position_type : str
        'LONG' or 'SHORT'
    initial_sl_mult : float
        Initial SL multiplier (ATR)
    trail_mult : float
        Trailing SL multiplier (ATR)
    lateral_tp : float
        TP multiplier for lateral markets
    moderate_tp : float
        TP multiplier for moderate trends
    strong_tp : float
        TP multiplier for strong trends
    adx_drop_threshold : float
        Minimum ADX drop to signal regime change (default 10)
    rsi_overbought : float
        RSI level considered overbought (default 70)

    Returns:
    --------
    pd.DataFrame : DataFrame with columns:
        - entry_idx: Index where position opened
        - exit_idx: Index where position closed
        - entry_price: Entry price
        - exit_price: Exit price
        - sl_hit: Boolean if SL was hit
        - tp_hit: Boolean if TP was hit
        - early_exit: Boolean if early exit triggered
        - exit_reason: Reason for exit
        - pnl_pct: Profit/Loss percentage
    """
    results = []
    in_position = False
    entry_idx = None
    entry_price = None
    current_sl = None
    current_tp = None

    # Detect column case (Close vs close)
    close_col = 'Close' if 'Close' in df.columns else 'close'
    atr_col = 'ATR' if 'ATR' in df.columns else 'atr'
    adx_col = 'ADX' if 'ADX' in df.columns else 'adx'
    rsi_col = 'RSI' if 'RSI' in df.columns else 'rsi'

    for i in range(len(df)):
        # Check for new entry
        if not in_position and entries.iloc[i]:
            in_position = True
            entry_idx = i
            entry_price = df[close_col].iloc[i]

            # Calculate initial SL and TP
            atr = df[atr_col].iloc[i]
            adx = df[adx_col].iloc[i]

            if position_type == 'LONG':
                current_sl = entry_price - (atr * initial_sl_mult)
                current_tp = calculate_dynamic_tp(entry_price, atr, adx, 'LONG',
                                                 lateral_tp, moderate_tp, strong_tp)
            else:
                current_sl = entry_price + (atr * initial_sl_mult)
                current_tp = calculate_dynamic_tp(entry_price, atr, adx, 'SHORT',
                                                 lateral_tp, moderate_tp, strong_tp)

            continue

        # Check for exit conditions if in position
        if in_position:
            current_price = df[close_col].iloc[i]
            current_atr = df[atr_col].iloc[i]

            # Update trailing SL
            new_sl = calculate_trailing_sl(entry_price, current_price, current_atr,
                                           position_type, trail_mult)

            # SL only moves in favorable direction
            if position_type == 'LONG':
                current_sl = max(current_sl, new_sl)
            else:
                current_sl = min(current_sl, new_sl)

            # Check exit conditions
            sl_hit = False
            tp_hit = False
            early_exit = False
            exit_reason = None

            # Check SL
            if position_type == 'LONG' and current_price <= current_sl:
                sl_hit = True
                exit_reason = 'Stop Loss Hit'
            elif position_type == 'SHORT' and current_price >= current_sl:
                sl_hit = True
                exit_reason = 'Stop Loss Hit'

            # Check TP
            elif position_type == 'LONG' and current_price >= current_tp:
                tp_hit = True
                exit_reason = 'Take Profit Hit'
            elif position_type == 'SHORT' and current_price <= current_tp:
                tp_hit = True
                exit_reason = 'Take Profit Hit'

            # Check early exit
            else:
                early_exit, exit_reason = check_early_exit_conditions(
                    df, i, position_type,
                    adx_drop_threshold=adx_drop_threshold,
                    rsi_overbought=rsi_overbought
                )

            # Exit if any condition met
            if sl_hit or tp_hit or early_exit:
                exit_price = current_price

                # Calculate PnL
                if position_type == 'LONG':
                    pnl_pct = ((exit_price - entry_price) / entry_price) * 100
                else:
                    pnl_pct = ((entry_price - exit_price) / entry_price) * 100

                results.append({
                    'entry_idx': entry_idx,
                    'exit_idx': i,
                    'entry_price': entry_price,
                    'exit_price': exit_price,
                    'sl_hit': sl_hit,
                    'tp_hit': tp_hit,
                    'early_exit': early_exit,
                    'exit_reason': exit_reason,
                    'pnl_pct': pnl_pct
                })

                # Reset position
                in_position = False
                entry_idx = None
                entry_price = None
                current_sl = None
                current_tp = None

    return pd.DataFrame(results)


def get_adaptive_risk_parameters(entry_row, is_high_volatility_col='is_high_volatility',
                                 normal_sl_mult=1.5, normal_trail_mult=1.2,
                                 high_vol_sl_mult=2.0, high_vol_trail_mult=1.5):
    """
    Get adaptive risk parameters based on volatility regime.

    In high volatility periods (like Fold 5), use wider stops (V3 params).
    In normal periods (Folds 1-4), use tight stops (V3.1 params).

    Parameters:
    -----------
    entry_row : pd.Series
        Row from DataFrame containing is_high_volatility flag
    is_high_volatility_col : str
        Column name for volatility flag
    normal_sl_mult : float
        SL multiplier in normal volatility (V3.1: 1.5)
    normal_trail_mult : float
        Trail multiplier in normal volatility (V3.1: 1.2)
    high_vol_sl_mult : float
        SL multiplier in high volatility (V3: 2.0)
    high_vol_trail_mult : float
        Trail multiplier in high volatility (V3: 1.5)

    Returns:
    --------
    dict : {sl_mult, trail_mult}
    """
    try:
        is_high_vol = entry_row.get(is_high_volatility_col, False)
    except:
        is_high_vol = False

    if is_high_vol:
        return {
            'sl_mult': high_vol_sl_mult,
            'trail_mult': high_vol_trail_mult,
            'regime': 'HIGH_VOLATILITY'
        }
    else:
        return {
            'sl_mult': normal_sl_mult,
            'trail_mult': normal_trail_mult,
            'regime': 'NORMAL'
        }


def apply_dynamic_sltp_to_signals_v3_2_revised(df, entries, position_type='LONG',
                                               lateral_sl_mult=1.5, lateral_trail_mult=1.2,
                                               strong_sl_mult=2.0, strong_trail_mult=1.5,
                                               lateral_tp=1.2, moderate_tp=1.8, strong_tp=2.5,
                                               adx_threshold=35,
                                               adx_drop_threshold=10, rsi_overbought=70):
    """
    Apply dynamic SL/TP logic with ADX-based risk parameters (V3.2 REVISED).

    This version adapts BOTH SL and TP based on ADX regime at entry:
    - ADX < 35 (Lateral/Moderate): Uses V3.1 tight params (SL 1.5x, Trail 1.2x)
    - ADX >= 35 (Strong/Volatile): Uses V3 wide params (SL 2.0x, Trail 1.5x)
    - TP always uses V3.1 multipliers for better balance (1.2, 1.8, 2.5)

    This is the CORRECT approach: Use what worked in each regime,
    not abstract volatility detection.

    Parameters:
    -----------
    df : pd.DataFrame
        DataFrame with OHLC, ATR, ADX, RSI columns
    entries : pd.Series
        Boolean series indicating entry signals
    position_type : str
        'LONG' or 'SHORT'
    lateral_sl_mult : float
        SL multiplier when ADX < 35 (V3.1: 1.5)
    lateral_trail_mult : float
        Trail multiplier when ADX < 35 (V3.1: 1.2)
    strong_sl_mult : float
        SL multiplier when ADX >= 35 (V3: 2.0)
    strong_trail_mult : float
        Trail multiplier when ADX >= 35 (V3: 1.5)
    lateral_tp, moderate_tp, strong_tp : float
        TP multipliers (use V3.1 values for all regimes)
    adx_threshold : float
        ADX level separating lateral (< threshold) from strong (>= threshold)
    adx_drop_threshold : float
        ADX drop threshold for early exit
    rsi_overbought : float
        RSI level for early exit

    Returns:
    --------
    pd.DataFrame : Trades with columns including 'adx_regime'
    """
    results = []
    in_position = False
    entry_idx = None
    entry_price = None
    current_sl = None
    current_tp = None
    entry_adx_regime = None

    # Detect column case
    close_col = 'Close' if 'Close' in df.columns else 'close'
    atr_col = 'ATR' if 'ATR' in df.columns else 'atr'
    adx_col = 'ADX' if 'ADX' in df.columns else 'adx'
    rsi_col = 'RSI' if 'RSI' in df.columns else 'rsi'

    for i in range(len(df)):
        # Check for new entry
        if not in_position and entries.iloc[i]:
            in_position = True
            entry_idx = i
            entry_price = df[close_col].iloc[i]

            # Get ADX-based risk parameters at entry
            atr = df[atr_col].iloc[i]
            adx = df[adx_col].iloc[i]

            # Determine regime and multipliers based on ADX
            if adx < adx_threshold:
                # LATERAL/MODERATE regime (ADX < 35): Use V3.1 tight parameters
                current_sl_mult = lateral_sl_mult
                current_trail_mult = lateral_trail_mult
                entry_adx_regime = 'LATERAL'
            else:
                # STRONG/VOLATILE regime (ADX >= 35): Use V3 wide parameters
                current_sl_mult = strong_sl_mult
                current_trail_mult = strong_trail_mult
                entry_adx_regime = 'STRONG'

            # Calculate initial SL and TP
            if position_type == 'LONG':
                current_sl = entry_price - (atr * current_sl_mult)
                current_tp = calculate_dynamic_tp(entry_price, atr, adx, 'LONG',
                                                 lateral_tp, moderate_tp, strong_tp)
            else:  # SHORT
                current_sl = entry_price + (atr * current_sl_mult)
                current_tp = calculate_dynamic_tp(entry_price, atr, adx, 'SHORT',
                                                 lateral_tp, moderate_tp, strong_tp)

            continue

        # Check for exit conditions if in position
        if in_position:
            current_price = df[close_col].iloc[i]
            current_atr = df[atr_col].iloc[i]

            # Update trailing SL using the multiplier from entry regime
            new_sl = calculate_trailing_sl(entry_price, current_price, current_atr,
                                           position_type, current_trail_mult)

            # SL only moves in favorable direction
            if position_type == 'LONG':
                current_sl = max(current_sl, new_sl)
            else:
                current_sl = min(current_sl, new_sl)

            # Check exit conditions
            sl_hit = False
            tp_hit = False
            early_exit = False
            exit_reason = None

            # Check SL
            if position_type == 'LONG' and current_price <= current_sl:
                sl_hit = True
                exit_reason = 'Stop Loss Hit'
            elif position_type == 'SHORT' and current_price >= current_sl:
                sl_hit = True
                exit_reason = 'Stop Loss Hit'

            # Check TP if SL not hit
            if not sl_hit:
                if position_type == 'LONG' and current_price >= current_tp:
                    tp_hit = True
                    exit_reason = 'Take Profit Hit'
                elif position_type == 'SHORT' and current_price <= current_tp:
                    tp_hit = True
                    exit_reason = 'Take Profit Hit'

            # Check early exit conditions
            if not (sl_hit or tp_hit):
                is_early_exit, early_exit_reason = check_early_exit_conditions(
                    df, i, position_type,
                    adx_threshold=25,
                    adx_drop_threshold=adx_drop_threshold,
                    rsi_overbought=rsi_overbought
                )
                if is_early_exit:
                    early_exit = True
                    exit_reason = early_exit_reason

            # Close position if any exit condition met
            if sl_hit or tp_hit or early_exit:
                exit_price = current_price
                if position_type == 'LONG':
                    pnl_pct = ((exit_price - entry_price) / entry_price) * 100
                else:  # SHORT
                    pnl_pct = ((entry_price - exit_price) / entry_price) * 100

                results.append({
                    'entry_idx': entry_idx,
                    'exit_idx': i,
                    'entry_price': entry_price,
                    'exit_price': exit_price,
                    'sl_hit': sl_hit,
                    'tp_hit': tp_hit,
                    'early_exit': early_exit,
                    'exit_reason': exit_reason,
                    'pnl_pct': pnl_pct,
                    'adx_regime': entry_adx_regime
                })

                # Reset position
                in_position = False
                entry_idx = None
                entry_price = None
                current_sl = None
                current_tp = None
                entry_adx_regime = None

    return pd.DataFrame(results)

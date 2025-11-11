"""
BULLISH FEATURES MODULE
=======================
15-20 bullish-specific features for V9 bullish market model

Features are organized in 6 groups:
1. Trend Confirmation (3 features)
2. Momentum Persistence (3 features)
3. Pullback Quality (3 features)
4. Volume Confirmation (3 features)
5. Breakout Confirmation (3 features)
6. Overbought Management (2 features)

Total: 17 new features to be added to V9 pipeline
"""

import numpy as np
import pandas as pd
import pandas_ta as ta
import warnings
warnings.filterwarnings('ignore')


def create_bullish_features(df):
    """
    Create 17 bullish-specific features for bullish market detection

    Parameters:
    -----------
    df : pd.DataFrame
        DataFrame with OHLCV data and calculated indicators
        Must include: Close, High, Low, Open, Volume, adx, plus_di, minus_di,
                     macd, macd_signal, macd_hist, rsi, ema_50, ema_200,
                     atr, buying_pressure, selling_pressure, obv

    Returns:
    --------
    df : pd.DataFrame
        DataFrame with 17 new bullish features added
    """

    print("=" * 80)
    print("CREATING BULLISH FEATURES (17 TOTAL)")
    print("=" * 80)
    print()

    # ========================================================================
    # GROUP 1: TREND CONFIRMATION (3 FEATURES)
    # ========================================================================
    print("[1/6] Trend Confirmation Features...")

    # Feature 1: ADX Direction (boolean: +DI > -DI)
    df['adx_direction'] = (df['plus_di'] > df['minus_di']).astype(int)

    # Feature 2: ADX Strength Level (0-1 normalized)
    df['adx_strength_level'] = np.minimum(df['adx'] / 100, 1.0)

    # Feature 3: Trend Confirmation Score (composite)
    # (ADX strength + MA alignment + MACD direction) / 3
    ma_alignment = (df['ema_50'] > df['ema_200']).astype(int)
    macd_sign = ((df['macd'] > df['macd_signal']).astype(int) * 0.5) + 0.5  # Convert to 0-1

    df['trend_confirmation_score'] = (
        (df['adx'] / 100) +
        ma_alignment +
        macd_sign
    ) / 3

    print("   ✓ 3 trend confirmation features")

    # ========================================================================
    # GROUP 2: MOMENTUM PERSISTENCE (3 FEATURES)
    # ========================================================================
    print("[2/6] Momentum Persistence Features...")

    # Feature 4: MACD Histogram Persistence (% of last 5 candles MACD > 0)
    df['macd_histogram_persistence'] = (
        (df['macd_hist'] > 0).rolling(window=5).sum() / 5
    ).fillna(0.5)

    # Feature 5: RSI Zone (0=oversold, 1=overbought normalized)
    df['rsi_zone'] = np.clip((df['rsi'] - 30) / 40, 0, 1)

    # Feature 6: Momentum Acceleration (change in MACD histogram slope)
    df['momentum_acceleration'] = df['macd_hist'].diff().fillna(0)

    print("   ✓ 3 momentum persistence features")

    # ========================================================================
    # GROUP 3: PULLBACK QUALITY (3 FEATURES)
    # ========================================================================
    print("[3/6] Pullback Quality Features...")

    # Feature 7: Distance to EMA50 normalized by ATR
    df['pullback_to_ema50'] = (
        np.abs(df['Close'] - df['ema_50']) / (df['atr'] + 1e-10)
    ).fillna(0)

    # Feature 8: EMA50 vs EMA200 Separation (% distance)
    df['ema50_ema200_separation'] = (
        (df['ema_50'] - df['ema_200']) / (df['ema_200'].abs() + 1e-10) * 100
    ).fillna(0)

    # Feature 9: Distance to EMA50 as % of price (for entry quality)
    df['distance_to_ema50_pct'] = (
        (df['Close'] - df['ema_50']) / (df['Close'] + 1e-10) * 100
    ).fillna(0)

    print("   ✓ 3 pullback quality features")

    # ========================================================================
    # GROUP 4: VOLUME CONFIRMATION (3 FEATURES)
    # ========================================================================
    print("[4/6] Volume Confirmation Features...")

    # Feature 10: Volume on Up Move (volume ratio when close > open)
    volume_ma_24 = df['Volume'].rolling(24).mean()
    df['volume_on_up_move'] = pd.Series(
        np.where(
            df['Close'] > df['Open'],
            df['Volume'] / (volume_ma_24 + 1e-10),
            0
        ),
        index=df.index
    ).fillna(1.0)

    # Feature 11: OBV Trend (OBV momentum)
    try:
        obv = ta.obv(df['Close'], df['Volume'])
        df['obv_trend'] = obv.diff().fillna(0)
        # Normalize OBV trend
        obv_std = df['obv_trend'].rolling(20).std()
        df['obv_trend_normalized'] = df['obv_trend'] / (obv_std + 1e-10)
    except:
        # If OBV calculation fails, use MFI as proxy
        df['obv_trend_normalized'] = 0.0

    # Feature 12: Buying Pressure Strength (buying vs selling pressure)
    total_pressure = df['buying_pressure'] + df['selling_pressure']
    df['buying_pressure_strength'] = (
        df['buying_pressure'] / (total_pressure + 1e-10)
    ).fillna(0.5)

    print("   ✓ 3 volume confirmation features")

    # ========================================================================
    # GROUP 5: BREAKOUT CONFIRMATION (3 FEATURES)
    # ========================================================================
    print("[5/6] Breakout Confirmation Features...")

    # Feature 13: Recent Resistance Breakout (broke high of last 20 candles)
    rolling_high = df['High'].shift(1).rolling(window=20).max()
    df['resistance_breakout'] = (df['Close'] > rolling_high).astype(int)

    # Feature 14: Breakout Volume (volume on breakout normalized)
    df['breakout_volume'] = pd.Series(
        np.where(
            df['resistance_breakout'] == 1,
            df['Volume'] / (volume_ma_24 + 1e-10),
            0
        ),
        index=df.index
    ).fillna(1.0)

    # Feature 15: Price Momentum 3-bar (short-term acceleration)
    df['price_momentum_3bar'] = df['Close'].pct_change(3).fillna(0)

    print("   ✓ 3 breakout confirmation features")

    # ========================================================================
    # GROUP 6: OVERBOUGHT MANAGEMENT (2 FEATURES)
    # ========================================================================
    print("[6/6] Overbought Management Features...")

    # Feature 16: RSI Excess Overbought (how much above 70)
    df['rsi_excess_overbought'] = pd.Series(
        np.where(
            df['rsi'] > 70,
            df['rsi'] - 70,
            0
        ),
        index=df.index
    )

    # Feature 17: Stochastic K Level (0-1 normalized)
    try:
        if 'STOCHk_14_3_3' in df.columns:
            df['stoch_k_level'] = df['STOCHk_14_3_3'] / 100
            df['stoch_k_level'] = np.clip(df['stoch_k_level'], 0, 1)
        else:
            df['stoch_k_level'] = 0.5
    except:
        df['stoch_k_level'] = 0.5

    print("   ✓ 2 overbought management features")
    print()

    # ========================================================================
    # VALIDATION & CLEANUP
    # ========================================================================

    print("=" * 80)
    print("VALIDATION")
    print("=" * 80)

    bullish_features = [
        'adx_direction',
        'adx_strength_level',
        'trend_confirmation_score',
        'macd_histogram_persistence',
        'rsi_zone',
        'momentum_acceleration',
        'pullback_to_ema50',
        'ema50_ema200_separation',
        'distance_to_ema50_pct',
        'volume_on_up_move',
        'obv_trend_normalized',
        'buying_pressure_strength',
        'resistance_breakout',
        'breakout_volume',
        'price_momentum_3bar',
        'rsi_excess_overbought',
        'stoch_k_level'
    ]

    print(f"✓ Created {len(bullish_features)} bullish features")
    print()

    # Check for NaN values
    nan_counts = df[bullish_features].isna().sum()
    print("NaN values per feature:")
    for feature, count in nan_counts.items():
        if count > 0:
            print(f"  {feature}: {count} NaN values")
    print()

    # Fill remaining NaN with forward fill then backward fill
    df[bullish_features] = df[bullish_features].fillna(method='ffill').fillna(method='bfill')

    # Check ranges
    print("Feature ranges (should be reasonable):")
    for feature in bullish_features[:5]:  # Show first 5 as examples
        min_val = df[feature].min()
        max_val = df[feature].max()
        mean_val = df[feature].mean()
        print(f"  {feature}: [{min_val:.4f}, {max_val:.4f}], mean={mean_val:.4f}")
    print()

    print("=" * 80)
    print("✅ BULLISH FEATURES CREATION COMPLETE")
    print("=" * 80)
    print()

    return df


def get_bullish_entry_filters():
    """
    Return the 5 entry gates for bullish markets

    Returns:
    --------
    dict : Configuration for entry gates with thresholds
    """
    return {
        'gate_1_adx_min': 30,  # ADX > 30 (strong trend)
        'gate_2_price_above_ema200': True,  # Price > EMA200 (bullish alignment)
        'gate_3_plus_di_above_minus_di': True,  # +DI > -DI (bullish pressure)
        'gate_4_macd_positive': True,  # MACD > Signal (momentum positive)
        'gate_5_rsi_max': 75,  # RSI < 75 (not too overbought)
    }


def can_enter_bullish(df, idx):
    """
    Check if all 5 entry gates pass for bullish entry

    Parameters:
    -----------
    df : pd.DataFrame
        DataFrame with all required indicators
    idx : int
        Current candle index

    Returns:
    --------
    can_enter : bool
        True if all 5 gates pass
    reason : str
        Reason if any gate fails
    """

    if idx >= len(df):
        return False, "Index out of bounds"

    current = df.iloc[idx]

    # GATE 1: ADX > 30 (Trend Strength)
    if current['adx'] < 30:
        return False, f"Gate1_ADX_below_30 (ADX={current['adx']:.1f})"

    # GATE 2: Price > EMA200 (Bullish Alignment)
    if current['Close'] < current['ema_200']:
        return False, "Gate2_Price_below_EMA200"

    # GATE 3: +DI > -DI (Directional Strength)
    if current['plus_di'] <= current['minus_di']:
        return False, f"Gate3_Plus_DI_not_above_Minus_DI"

    # GATE 4: MACD > Signal (Momentum Positive)
    if current['macd'] < current['macd_signal']:
        return False, "Gate4_MACD_below_Signal"

    # GATE 5: RSI < 75 (Not Too Overbought)
    if current['rsi'] > 75:
        return False, f"Gate5_RSI_too_high (RSI={current['rsi']:.1f})"

    return True, "All_gates_passed"


def get_bullish_exit_signal(df, idx):
    """
    Check for 5 exit conditions in bullish trades

    Parameters:
    -----------
    df : pd.DataFrame
        DataFrame with all required indicators
    idx : int
        Current candle index

    Returns:
    --------
    exit_signal : bool
        True if any exit condition triggered
    exit_reason : str
        Description of exit trigger
    """

    if idx >= len(df) or idx < 1:
        return False, "No_exit_signal"

    current = df.iloc[idx]
    previous = df.iloc[idx-1]

    # EXIT 1: Support Break (HARD STOP - Close below EMA50)
    if current['Close'] < current['ema_50']:
        return True, "Exit1_Support_broken_EMA50"

    # EXIT 2: ADX Exhaustion (ADX > 50 then drops > 5)
    if current['adx'] > 50 and (current['adx'] - previous['adx']) < -5:
        return True, "Exit2_ADX_exhaustion"

    # EXIT 3: Strong Overbought (RSI > 80 for 2+ consecutive candles)
    if current['rsi'] > 80 and previous['rsi'] > 80:
        return True, "Exit3_Overbought_2bars"

    # EXIT 4: Volume Divergence (Price up but volume down)
    if (current['Close'] > previous['Close'] and
        current['Volume'] < current['volume_ma_24']):
        return True, "Exit4_Volume_divergence"

    # EXIT 5: Momentum Shift (MACD histogram turned negative)
    if (previous['macd_hist'] > 0 and current['macd_hist'] < 0):
        return True, "Exit5_MACD_histogram_turned_negative"

    return False, "No_exit_signal"


def calculate_bullish_position_size(df, idx, base_size=1.0):
    """
    Calculate position size for bullish entry based on market conditions

    Parameters:
    -----------
    df : pd.DataFrame
        DataFrame with all required indicators
    idx : int
        Current candle index
    base_size : float
        Base position size (default 1.0)

    Returns:
    --------
    position_size : float
        Adjusted position size based on:
        - ADX strength (higher ADX = bigger position)
        - RSI zone (overbought = smaller)
        - Distance to EMA50 (pullback quality)
    """

    if idx >= len(df):
        return base_size

    current = df.iloc[idx]

    # Factor 1: ADX Strength (0-1.5x multiplier)
    # ADX 30-40 = normal, ADX 40+ = very strong
    adx_factor = np.clip(current['adx'] / 40, 0.5, 1.5)

    # Factor 2: RSI Zone (0.7-1.0x multiplier)
    # RSI < 70 = normal, RSI 70-75 = slightly reduced
    rsi_factor = 1.0 if current['rsi'] < 70 else (1.0 - (current['rsi'] - 70) / 50 * 0.3)

    # Factor 3: Pullback Quality (0.8-1.0x multiplier)
    # Distance to EMA50 < 2×ATR = good pullback = normal size
    # Distance > 2×ATR = far from support = reduced size
    pullback_distance = np.abs(current['Close'] - current['ema_50']) / current['atr']
    pullback_factor = 1.0 if pullback_distance < 2 else (1.0 - min((pullback_distance - 2) / 5, 0.2))

    position_size = base_size * adx_factor * rsi_factor * pullback_factor

    return position_size


if __name__ == "__main__":
    """
    Test the module with sample data
    """
    print("Bullish Features Module Test")
    print("This module is designed to be imported into ML pipelines")
    print("It is not meant to be run standalone")
    print()
    print("Usage:")
    print("  from scripts.features.bullish_features import create_bullish_features")
    print("  df = create_bullish_features(df)")

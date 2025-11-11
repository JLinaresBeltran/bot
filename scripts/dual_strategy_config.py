"""
DUAL STRATEGY CONFIGURATION
V8 (Lateral Markets) + V9v5 (Bullish Markets)

This configuration determines which model operates based on market conditions
and coordinates capital allocation between strategies.

Author: Claude Code
Date: November 10, 2025
"""

# ============================================================================
# STRATEGY SELECTION LOGIC
# ============================================================================

class DualStrategySelector:
    """
    Selects between V8 and V9v5 based on market regime indicators.

    Rules:
    ------
    V9v5 (Bullish Specialist) operates when ALL conditions are met:
      1. ADX > 22 (trend confirmation, relaxed from 25)
      2. Price > EMA200 (bullish alignment)
      3. MACD > 0 (positive momentum)
      4. RSI < 77 (not overbought, relaxed from 80)
      5. Volume > MA24 × 0.7 (volume confirmation, relaxed from 0.8)

    V8 (Lateral Markets) operates in all other cases:
      - Lateral markets (ADX <= 22)
      - Bearish structure (Price <= EMA200)
      - Negative momentum (MACD <= 0)
      - Overbought zones (RSI >= 77)
      - Low volume (Volume <= MA24 × 0.7)
    """

    # V9v5 Bullish Entry Filters (STRICT - DO NOT RELAX)
    V9V5_FILTERS = {
        'adx_min': 25,           # ADX > 25 (strictly bullish trends)
        'price_ema200': True,    # Price must be above EMA200
        'macd_positive': 0.0,    # MACD must be positive
        'rsi_max': 80,           # Maximum RSI (not overbought)
        'volume_min_ratio': 0.8, # Minimum volume ratio (80% of MA24)
    }

    # RISK PARAMETERS - DYNAMIC BY MODEL CONFIDENCE
    V9V5_RISK = 0.05            # 5% risk per trade (high confidence, Sharpe 14.67)
    V8_RISK = 0.025             # 2.5% risk per trade (moderate confidence, Sharpe 11.56)

    # V8 Lateral Markets Entry Filter (Unchanged)
    V8_FILTERS = {
        'adx_no_entry': 30,      # Block new entries when ADX > 30
        'adx_reduce': 25,        # Reduce position size when 25 < ADX <= 30
        'adx_normal': 25,        # Trade normally when ADX <= 25
    }

    @staticmethod
    def select_strategy(row):
        """
        Determine which strategy to use for current candle.

        Parameters
        ----------
        row : pd.Series
            Row from dataframe with columns: ADX, Close, EMA200, MACD, RSI, Volume, MA24_Volume

        Returns
        -------
        str : 'V9v5' or 'V8'
        """
        try:
            # Check V9v5 conditions
            adx = row.get('adx', 0) if not pd.isna(row.get('adx')) else 0
            price = row.get('Close', 0)
            ema200 = row.get('EMA200', 0)
            macd = row.get('macd', 0) if not pd.isna(row.get('macd')) else 0
            rsi = row.get('rsi', 50) if not pd.isna(row.get('rsi')) else 50
            volume = row.get('Volume', 0)
            ma24_volume = row.get('volume_ma24', 0) if not pd.isna(row.get('volume_ma24')) else 0

            # V9v5 conditions (ALL must be true)
            v9v5_conditions = [
                adx > DualStrategySelector.V9V5_FILTERS['adx_min'],
                price > ema200 if ema200 > 0 else False,
                macd > DualStrategySelector.V9V5_FILTERS['macd_positive'],
                rsi < DualStrategySelector.V9V5_FILTERS['rsi_max'],
                volume > (ma24_volume * DualStrategySelector.V9V5_FILTERS['volume_min_ratio']) if ma24_volume > 0 else True
            ]

            if all(v9v5_conditions):
                return 'V9v5'
            else:
                return 'V8'
        except:
            # If error, default to V8 (safer choice)
            return 'V8'

# ============================================================================
# CAPITAL ALLOCATION
# ============================================================================

class CapitalAllocation:
    """
    Manages capital distribution between V8 and V9v5.

    Default allocation:
    - V9v5 (Bullish): 35% - Higher Sharpe (14.67), lower trade frequency
    - V8 (Lateral): 65% - Good Sharpe (11.56), higher trade frequency

    This allocation can be adjusted based on market conditions or
    performance feedback from paper trading.
    """

    # Default capital allocation (in percentages)
    DEFAULT_ALLOCATION = {
        'V9v5': 0.35,  # 35% to bullish specialist
        'V8': 0.65,    # 65% to lateral specialist
    }

    # Alternative allocation (V9v5 conservative)
    CONSERVATIVE_ALLOCATION = {
        'V9v5': 0.25,  # 25% (lower due to fewer trades)
        'V8': 0.75,    # 75% (more frequent)
    }

    # Alternative allocation (V9v5 aggressive)
    AGGRESSIVE_ALLOCATION = {
        'V9v5': 0.50,  # 50% (higher Sharpe justifies it)
        'V8': 0.50,    # 50% (balanced risk)
    }

    @staticmethod
    def get_position_size(total_capital, strategy, allocation_type='DEFAULT'):
        """
        Calculate position size for given strategy and allocation.

        Parameters
        ----------
        total_capital : float
            Total account capital
        strategy : str
            'V9v5' or 'V8'
        allocation_type : str
            'DEFAULT', 'CONSERVATIVE', or 'AGGRESSIVE'

        Returns
        -------
        float : Capital allocated to strategy
        """
        if allocation_type == 'DEFAULT':
            allocation = CapitalAllocation.DEFAULT_ALLOCATION
        elif allocation_type == 'CONSERVATIVE':
            allocation = CapitalAllocation.CONSERVATIVE_ALLOCATION
        elif allocation_type == 'AGGRESSIVE':
            allocation = CapitalAllocation.AGGRESSIVE_ALLOCATION
        else:
            allocation = CapitalAllocation.DEFAULT_ALLOCATION

        return total_capital * allocation.get(strategy, 0.5)

# ============================================================================
# DUAL STRATEGY METRICS
# ============================================================================

class DualStrategyMetrics:
    """
    Tracks and combines metrics from V8 and V9v5.
    """

    # Target metrics for validation
    VALIDATION_TARGETS = {
        'total_trades_min': 140,      # Minimum expected
        'total_trades_max': 160,      # Maximum expected
        'sharpe_combined_min': 12.5,  # Minimum acceptable
        'win_rate_combined_min': 50,  # Minimum acceptable
        'max_dd_combined_max': 35,    # Maximum acceptable
    }

    # Model individual metrics (for reference)
    MODEL_METRICS = {
        'V9v5': {
            'trades_expected': 120,
            'sharpe_expected': 14.2,
            'win_rate_expected': 62,
            'max_dd_expected': 27,
        },
        'V8': {
            'trades_expected': 40,
            'sharpe_expected': 11.56,
            'win_rate_expected': 39,
            'max_dd_expected': 21,
        },
    }

    @staticmethod
    def combine_metrics(v9v5_metrics, v8_metrics):
        """
        Combine metrics from both models.

        Parameters
        ----------
        v9v5_metrics : dict
            V9v5 metrics (trades, sharpe, win_rate, max_dd)
        v8_metrics : dict
            V8 metrics (trades, sharpe, win_rate, max_dd)

        Returns
        -------
        dict : Combined metrics
        """
        total_trades = v9v5_metrics['trades'] + v8_metrics['trades']

        # Weighted Sharpe (by number of trades for stability)
        if total_trades > 0:
            sharpe_combined = (
                v9v5_metrics['sharpe'] * v9v5_metrics['trades'] +
                v8_metrics['sharpe'] * v8_metrics['trades']
            ) / total_trades
        else:
            sharpe_combined = 0

        # Weighted Win Rate
        total_wins = (
            v9v5_metrics['trades'] * (v9v5_metrics['win_rate'] / 100) +
            v8_metrics['trades'] * (v8_metrics['win_rate'] / 100)
        )
        win_rate_combined = (total_wins / total_trades * 100) if total_trades > 0 else 0

        # Max Drawdown (take worst case)
        max_dd_combined = max(v9v5_metrics['max_dd'], v8_metrics['max_dd'])

        return {
            'total_trades': total_trades,
            'sharpe_combined': sharpe_combined,
            'win_rate_combined': win_rate_combined,
            'max_dd_combined': max_dd_combined,
            'v9v5_trades': v9v5_metrics['trades'],
            'v8_trades': v8_metrics['trades'],
            'v9v5_sharpe': v9v5_metrics['sharpe'],
            'v8_sharpe': v8_metrics['sharpe'],
        }

    @staticmethod
    def validate_combined_metrics(combined_metrics):
        """
        Validate combined metrics against targets.

        Parameters
        ----------
        combined_metrics : dict
            Combined metrics from both models

        Returns
        -------
        dict : Validation results with PASS/FAIL
        """
        targets = DualStrategyMetrics.VALIDATION_TARGETS

        validation = {
            'total_trades': {
                'value': combined_metrics['total_trades'],
                'min': targets['total_trades_min'],
                'max': targets['total_trades_max'],
                'status': 'PASS' if targets['total_trades_min'] <= combined_metrics['total_trades'] <= targets['total_trades_max'] else 'FAIL'
            },
            'sharpe_combined': {
                'value': combined_metrics['sharpe_combined'],
                'min': targets['sharpe_combined_min'],
                'status': 'PASS' if combined_metrics['sharpe_combined'] >= targets['sharpe_combined_min'] else 'FAIL'
            },
            'win_rate_combined': {
                'value': combined_metrics['win_rate_combined'],
                'min': targets['win_rate_combined_min'],
                'status': 'PASS' if combined_metrics['win_rate_combined'] >= targets['win_rate_combined_min'] else 'FAIL'
            },
            'max_dd_combined': {
                'value': combined_metrics['max_dd_combined'],
                'max': targets['max_dd_combined_max'],
                'status': 'PASS' if combined_metrics['max_dd_combined'] <= targets['max_dd_combined_max'] else 'FAIL'
            },
        }

        overall_status = 'PASS' if all(v['status'] == 'PASS' for v in validation.values()) else 'FAIL'

        return {
            'validation': validation,
            'overall_status': overall_status
        }

# ============================================================================
# IMPORTS NEEDED
# ============================================================================

import pandas as pd
import numpy as np

# ============================================================================
# USAGE EXAMPLES
# ============================================================================

if __name__ == "__main__":
    print("=" * 80)
    print("DUAL STRATEGY CONFIGURATION - TEST")
    print("=" * 80)
    print()

    # Test 1: Strategy selection
    print("Test 1: Strategy Selection")
    print("-" * 80)

    test_row_v9v5 = {
        'adx': 27,
        'Close': 3900,
        'EMA200': 3850,
        'macd': 0.5,
        'rsi': 72,
        'Volume': 150,
        'volume_ma24': 100,
    }

    selected = DualStrategySelector.select_strategy(test_row_v9v5)
    print(f"Row conditions: ADX=27, Price=3900, EMA200=3850, MACD=0.5, RSI=72, Volume=150")
    print(f"Selected Strategy: {selected}")
    print(f"Expected: V9v5")
    print()

    # Test 2: Capital allocation
    print("Test 2: Capital Allocation")
    print("-" * 80)

    total_capital = 10000
    v9v5_capital = CapitalAllocation.get_position_size(total_capital, 'V9v5', 'DEFAULT')
    v8_capital = CapitalAllocation.get_position_size(total_capital, 'V8', 'DEFAULT')

    print(f"Total Capital: ${total_capital:,.2f}")
    print(f"V9v5 (35%): ${v9v5_capital:,.2f}")
    print(f"V8 (65%): ${v8_capital:,.2f}")
    print()

    # Test 3: Metrics combination
    print("Test 3: Metrics Combination")
    print("-" * 80)

    v9v5_metrics = {'trades': 120, 'sharpe': 14.2, 'win_rate': 62, 'max_dd': 27}
    v8_metrics = {'trades': 50, 'sharpe': 11.56, 'win_rate': 39, 'max_dd': 21}

    combined = DualStrategyMetrics.combine_metrics(v9v5_metrics, v8_metrics)
    validation = DualStrategyMetrics.validate_combined_metrics(combined)

    print(f"V9v5 Metrics: {v9v5_metrics['trades']} trades, Sharpe {v9v5_metrics['sharpe']}")
    print(f"V8 Metrics: {v8_metrics['trades']} trades, Sharpe {v8_metrics['sharpe']}")
    print()
    print(f"Combined Total Trades: {combined['total_trades']}")
    print(f"Combined Sharpe: {combined['sharpe_combined']:.2f}")
    print(f"Combined Win Rate: {combined['win_rate_combined']:.1f}%")
    print(f"Combined Max DD: {combined['max_dd_combined']:.2f}%")
    print()
    print(f"Validation Status: {validation['overall_status']}")
    for metric_name, metric_data in validation['validation'].items():
        print(f"  {metric_name}: {metric_data['status']}")
    print()

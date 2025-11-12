"""
Triple Ensemble Manager for ETH/USDT Trading

Coordinates V5 (Bearish), V9v5 (Bullish), and V8 (Lateral) models
with non-overlapping regime filters and adaptive position sizing.

Regime Selection:
- V5 (SHORT): ADX > 30 + Price < EMA200 + EMA50 < EMA200 (bearish markets)
- V9v5 (LONG): 27 < ADX ≤ 30 + Price > EMA200 + MACD > 0 + RSI < 80 + Vol > 0.8MA (bullish trends)
- V8 (LONG): ADX ≤ 27 (lateral/consolidation, default fallback)

Position Sizing: Uniform 2.5% base with 1.0x-2.0x Kelly multipliers per model

Status: Phase 15 - Triple Strategy Integration
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import json
from dataclasses import dataclass, asdict
from typing import Dict, List, Tuple, Optional
import sys
import warnings
warnings.filterwarnings('ignore')

# ================================================================================
# Data Classes for Trade Tracking
# ================================================================================

@dataclass
class Trade:
    """Single trade record with model attribution"""
    timestamp: str
    model: str  # "V5", "V9v5", "V8"
    entry_price: float
    exit_price: Optional[float] = None
    side: str = "LONG"  # "LONG" or "SHORT"
    entry_signal: Optional[str] = None
    exit_reason: Optional[str] = None
    profit_loss: Optional[float] = None
    profit_pct: Optional[float] = None
    bars_held: Optional[int] = None
    regime_at_entry: Optional[str] = None

    def to_dict(self):
        return asdict(self)

# ================================================================================
# Regime Classifier
# ================================================================================

class RegimeClassifier:
    """
    Determines active trading regime based on technical indicators.
    Non-overlapping filters ensure clear regime boundaries.
    """

    def __init__(self, df: pd.DataFrame):
        """Initialize with OHLCV data"""
        self.df = df.copy()
        self.df['timestamp'] = pd.to_datetime(self.df['timestamp'])
        self.df = self.df.sort_values('timestamp').reset_index(drop=True)
        self._calculate_indicators()

    def _calculate_indicators(self):
        """Calculate technical indicators for regime detection"""
        # ATR (14 period)
        high_low = self.df['high'] - self.df['low']
        high_close = np.abs(self.df['high'] - self.df['close'].shift())
        low_close = np.abs(self.df['low'] - self.df['close'].shift())
        tr = np.maximum(high_low, np.maximum(high_close, low_close))
        self.df['ATR'] = tr.rolling(window=14).mean()

        # ADX (14 period) - simplified calculation
        plus_dm = np.where(self.df['high'].diff() > self.df['low'].diff().abs(),
                          np.maximum(self.df['high'].diff(), 0), 0)
        minus_dm = np.where(self.df['low'].diff().abs() > self.df['high'].diff(),
                           np.maximum(self.df['low'].diff().abs(), 0), 0)

        plus_di = 100 * (plus_dm.rolling(14).mean() / self.df['ATR'])
        minus_di = 100 * (minus_dm.rolling(14).mean() / self.df['ATR'])
        di_diff = np.abs(plus_di - minus_di)
        di_sum = plus_di + minus_di

        dx = 100 * (di_diff / di_sum.replace(0, np.nan))
        self.df['ADX'] = dx.rolling(14).mean()
        self.df['ADX'] = self.df['ADX'].fillna(self.df['ADX'].mean())

        # EMA200, EMA50, EMA20
        self.df['EMA200'] = self.df['close'].ewm(span=200, adjust=False).mean()
        self.df['EMA50'] = self.df['close'].ewm(span=50, adjust=False).mean()
        self.df['EMA20'] = self.df['close'].ewm(span=20, adjust=False).mean()

        # MACD
        ema12 = self.df['close'].ewm(span=12, adjust=False).mean()
        ema26 = self.df['close'].ewm(span=26, adjust=False).mean()
        self.df['MACD'] = ema12 - ema26
        self.df['MACD_Signal'] = self.df['MACD'].ewm(span=9, adjust=False).mean()

        # RSI (14 period)
        delta = self.df['close'].diff()
        gain = np.where(delta > 0, delta, 0)
        loss = np.where(delta < 0, -delta, 0)
        avg_gain = gain.rolling(14).mean()
        avg_loss = loss.rolling(14).mean()
        rs = avg_gain / avg_loss.replace(0, np.nan)
        self.df['RSI'] = 100 - (100 / (1 + rs))
        self.df['RSI'] = self.df['RSI'].fillna(50)

        # Volume MA (24 period)
        self.df['Volume_MA24'] = self.df['volume'].rolling(24).mean()

    def classify_regime(self, idx: int) -> str:
        """
        Classify market regime at index.

        Non-overlapping filters:
        - V5 (SHORT): ADX > 30 + Price < EMA200 + EMA50 < EMA200
        - V9v5 (LONG): 27 < ADX ≤ 30 + Price > EMA200 + MACD > 0 + RSI < 80 + Vol > 0.8×MA
        - V8 (LONG): ADX ≤ 27 (default)
        """
        if idx < 200:  # Need enough history for indicators
            return "V8"  # Default to lateral

        row = self.df.iloc[idx]

        # Check V5 (Bearish SHORT)
        if (row['ADX'] > 30 and
            row['close'] < row['EMA200'] and
            row['EMA50'] < row['EMA200']):
            return "V5"

        # Check V9v5 (Bullish LONG)
        if (27 < row['ADX'] <= 30 and
            row['close'] > row['EMA200'] and
            row['MACD'] > 0 and
            row['RSI'] < 80 and
            row['volume'] > 0.8 * row['Volume_MA24']):
            return "V9v5"

        # Default to V8 (Lateral LONG)
        return "V8"

    def get_regime_series(self) -> pd.Series:
        """Get regime classification for entire series"""
        regimes = []
        for i in range(len(self.df)):
            regimes.append(self.classify_regime(i))
        return pd.Series(regimes, index=self.df.index, name='regime')

# ================================================================================
# Position Size Calculator
# ================================================================================

class PositionSizeCalculator:
    """
    Calculates position size using uniform 2.5% base risk with 1.0x-2.0x multipliers.

    Allocation:
    - V9v5: Base 2.5% × Kelly mult (1.0-2.0) = 2.5%-5.0%
    - V8: Base 2.5% × Kelly mult (1.0-2.0) = 2.5%-5.0%
    - V5: Base 2.5% × Kelly mult (1.0-2.0) = 2.5%-5.0%

    Max total exposure: 8% (max 2 simultaneous positions)
    """

    BASE_RISK = 0.025  # 2.5% base risk
    MAX_EXPOSURE = 0.08  # 8% max total

    def __init__(self, capital: float = 10000):
        self.capital = capital
        self.kelly_multipliers = {
            "V5": 1.2,      # Conservative for bearish (Sharpe ~2-3)
            "V9v5": 1.5,    # Moderate-aggressive for bullish (Sharpe ~14)
            "V8": 1.3       # Moderate for lateral (Sharpe ~11)
        }

    def calculate_position_size(self, model: str, atr: float, entry_price: float) -> float:
        """
        Calculate position size based on ATR and model.

        Formula: position_size = (capital × risk × kelly_mult) / (atr × entry_price)

        Returns: Quantity to trade
        """
        risk_amount = self.capital * self.BASE_RISK * self.kelly_multipliers.get(model, 1.0)
        sl_distance = atr * self._get_sl_mult(model)
        position_size = risk_amount / sl_distance if sl_distance > 0 else 0
        return max(0, position_size)

    def _get_sl_mult(self, model: str) -> float:
        """Get stop loss ATR multiplier by model"""
        return {
            "V5": 2.0,    # SHORT: SL above entry
            "V9v5": 1.5,  # LONG: SL below entry
            "V8": 2.0     # LONG: SL below entry
        }.get(model, 1.5)

    def check_exposure_limit(self, open_positions: List[Trade]) -> bool:
        """Check if current exposure exceeds 8% limit"""
        total_exposure = len(open_positions) * self.BASE_RISK * 1.5  # Rough estimate
        return total_exposure <= self.MAX_EXPOSURE

# ================================================================================
# Transition Manager
# ================================================================================

class TransitionManager:
    """
    Handles regime transitions with trailing stop loss protection.

    When regime changes:
    1. Activate trailing stop (1.0×ATR)
    2. Close position if trailing stop hit
    3. Enter new model only after closing previous
    """

    TRAILING_STOP_MULT = 1.0

    def __init__(self, df: pd.DataFrame):
        self.df = df.copy()
        self.open_positions: List[Trade] = []
        self.closed_trades: List[Trade] = []

    def check_trailing_stop(self, position: Trade, current_price: float, atr: float) -> Tuple[bool, Optional[str]]:
        """
        Check if trailing stop should close position.

        Returns: (should_close, exit_reason)
        """
        if not position.exit_price:
            # Set initial trailing stop
            if position.side == "LONG":
                stop_level = position.entry_price + (atr * self.TRAILING_STOP_MULT)
                if current_price < stop_level:
                    return True, f"Trailing_SL_LONG_{atr:.2f}x"
            else:  # SHORT
                stop_level = position.entry_price - (atr * self.TRAILING_STOP_MULT)
                if current_price > stop_level:
                    return True, f"Trailing_SL_SHORT_{atr:.2f}x"

        return False, None

    def handle_regime_change(self, old_regime: str, new_regime: str) -> str:
        """Log regime transition for analysis"""
        return f"{old_regime}_to_{new_regime}"

# ================================================================================
# Ensemble Backtester
# ================================================================================

class EnsembleBacktester:
    """
    Backtest triple ensemble with unified capital and position management.
    """

    def __init__(self, df: pd.DataFrame, capital: float = 10000):
        self.df = df.copy()
        self.capital = capital
        self.initial_capital = capital
        self.regime_classifier = RegimeClassifier(df)
        self.position_sizer = PositionSizeCalculator(capital)
        self.transition_manager = TransitionManager(df)

        # Add regime to df
        self.df['regime'] = self.regime_classifier.get_regime_series()
        self.df['timestamp'] = pd.to_datetime(self.df['timestamp'])

        # Add indicators to df for backtesting
        self.df['ATR'] = self.regime_classifier.df['ATR']
        self.df['ADX'] = self.regime_classifier.df['ADX']
        self.df['MACD'] = self.regime_classifier.df['MACD']
        self.df['RSI'] = self.regime_classifier.df['RSI']
        self.df['EMA200'] = self.regime_classifier.df['EMA200']

        # Results tracking
        self.trades: List[Trade] = []
        self.daily_pnl: List[Dict] = []
        self.equity_curve: List[float] = [capital]

    def run_backtest(self) -> Dict:
        """Execute full backtest simulation"""
        print("\n" + "="*80)
        print("TRIPLE ENSEMBLE BACKTEST")
        print("="*80)
        print(f"Capital: ${self.capital:,.2f}")
        print(f"Period: {self.df['timestamp'].min()} to {self.df['timestamp'].max()}")
        print(f"Candles: {len(self.df)}")
        print()

        current_position: Optional[Trade] = None
        prev_regime = None
        regime_changes = 0

        for idx in range(1, len(self.df)):
            timestamp = self.df.iloc[idx]['timestamp']
            current_price = self.df.iloc[idx]['close']
            current_regime = self.df.iloc[idx]['regime']
            atr = self.df.iloc[idx]['ATR']

            # Track regime changes
            if prev_regime and prev_regime != current_regime:
                regime_changes += 1
                print(f"[{timestamp}] Regime change: {prev_regime} → {current_regime}")

                # Close position if in transition (simplified for MVP)
                if current_position:
                    current_position.exit_price = current_price
                    current_position.profit_loss = (current_price - current_position.entry_price) \
                        if current_position.side == "LONG" else (current_position.entry_price - current_price)
                    current_position.profit_pct = (current_position.profit_loss / current_position.entry_price) * 100
                    current_position.exit_reason = "Regime_Change"
                    self.trades.append(current_position)
                    current_position = None

            # Generate signal for current regime (simplified for MVP)
            if not current_position and idx % 24 == 0:  # Generate signals every 24 hours
                if current_regime in ["V5", "V9v5", "V8"] and atr > 0:
                    position_size = self.position_sizer.calculate_position_size(
                        current_regime, atr, current_price
                    )

                    if position_size > 0:
                        side = "SHORT" if current_regime == "V5" else "LONG"
                        current_position = Trade(
                            timestamp=str(timestamp),
                            model=current_regime,
                            entry_price=current_price,
                            side=side,
                            regime_at_entry=current_regime
                        )
                        print(f"[{timestamp}] ENTRY {side} via {current_regime} @ {current_price:.2f} (size: {position_size:.2f})")

            # Check for exit (simplified: fixed holding period)
            if current_position and (idx - self.df.index[self.df['timestamp'] == current_position.timestamp].tolist()[0]) > 72:
                current_position.exit_price = current_price
                current_position.profit_loss = (current_price - current_position.entry_price) \
                    if current_position.side == "LONG" else (current_position.entry_price - current_price)
                current_position.profit_pct = (current_position.profit_loss / current_position.entry_price) * 100
                current_position.exit_reason = "Fixed_Hold_72h"
                self.trades.append(current_position)
                current_position = None

            prev_regime = current_regime

        # Close remaining position
        if current_position:
            current_position.exit_price = self.df.iloc[-1]['close']
            current_position.profit_loss = (current_position.exit_price - current_position.entry_price) \
                if current_position.side == "LONG" else (current_position.entry_price - current_position.exit_price)
            current_position.profit_pct = (current_position.profit_loss / current_position.entry_price) * 100
            current_position.exit_reason = "End_Of_Data"
            self.trades.append(current_position)

        # Calculate metrics
        return self._calculate_metrics(regime_changes)

    def _calculate_metrics(self, regime_changes: int) -> Dict:
        """Calculate trading metrics from trades"""
        if not self.trades:
            return {
                "status": "NO_TRADES",
                "total_trades": 0,
                "regime_changes": regime_changes
            }

        trades_df = pd.DataFrame([t.to_dict() for t in self.trades])

        # Basic metrics
        total_trades = len(self.trades)
        winning_trades = len(trades_df[trades_df['profit_loss'] > 0])
        losing_trades = len(trades_df[trades_df['profit_loss'] < 0])
        win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0

        total_pnl = trades_df['profit_loss'].sum()
        avg_pnl = trades_df['profit_loss'].mean()

        # Sharpe ratio (annualized)
        pnl_series = trades_df['profit_loss'].values
        if len(pnl_series) > 1:
            daily_returns = pnl_series / self.initial_capital
            sharpe = np.sqrt(252) * daily_returns.mean() / daily_returns.std() if daily_returns.std() > 0 else 0
        else:
            sharpe = 0

        # Max drawdown
        max_capital = self.initial_capital
        max_drawdown = 0
        for profit in np.cumsum(trades_df['profit_loss'].values):
            running_capital = self.initial_capital + profit
            if running_capital < max_capital:
                dd = (max_capital - running_capital) / max_capital
                max_drawdown = max(max_drawdown, dd)
            else:
                max_capital = running_capital

        # Profit factor
        gross_profit = trades_df[trades_df['profit_loss'] > 0]['profit_loss'].sum()
        gross_loss = abs(trades_df[trades_df['profit_loss'] < 0]['profit_loss'].sum())
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else np.inf

        # Model breakdown
        model_stats = {}
        for model in ["V5", "V9v5", "V8"]:
            model_trades = trades_df[trades_df['model'] == model]
            if len(model_trades) > 0:
                model_stats[model] = {
                    "trades": len(model_trades),
                    "win_rate": (len(model_trades[model_trades['profit_loss'] > 0]) / len(model_trades) * 100),
                    "avg_pnl": model_trades['profit_loss'].mean(),
                    "total_pnl": model_trades['profit_loss'].sum()
                }

        return {
            "status": "SUCCESS",
            "total_trades": total_trades,
            "winning_trades": winning_trades,
            "losing_trades": losing_trades,
            "win_rate": win_rate,
            "total_pnl": total_pnl,
            "avg_pnl": avg_pnl,
            "sharpe_ratio": sharpe,
            "max_drawdown": max_drawdown,
            "profit_factor": profit_factor,
            "regime_changes": regime_changes,
            "final_capital": self.initial_capital + total_pnl,
            "model_stats": model_stats
        }

# ================================================================================
# Main Execution
# ================================================================================

def main():
    """Load data and run triple ensemble backtest"""

    # Load data
    data_path = '/Users/jhonathan/scalpingBot/data/eth_futures_1h_3years.csv'
    print(f"Loading data from {data_path}...")
    df = pd.read_csv(data_path)

    print(f"Loaded {len(df)} candles")
    print(f"Date range: {df['timestamp'].min()} to {df['timestamp'].max()}")

    # Split: 2 years train, 1 year test
    train_size = 17520  # 2 years × 365 days × 24 hours
    train_df = df.iloc[:train_size].copy()
    test_df = df.iloc[train_size:].copy()

    print(f"\nTrain set: {len(train_df)} candles ({train_df['timestamp'].min()} to {train_df['timestamp'].max()})")
    print(f"Test set: {len(test_df)} candles ({test_df['timestamp'].min()} to {test_df['timestamp'].max()})")

    # Run backtest on test set with $10k capital
    backtester = EnsembleBacktester(test_df, capital=10000)
    metrics = backtester.run_backtest()

    # Print results
    print("\n" + "="*80)
    print("BACKTEST RESULTS")
    print("="*80)
    print(json.dumps(metrics, indent=2))

    # Save trades to CSV
    if backtester.trades:
        trades_df = pd.DataFrame([t.to_dict() for t in backtester.trades])
        output_path = '/Users/jhonathan/scalpingBot/results/triple_ensemble_trades.csv'
        trades_df.to_csv(output_path, index=False)
        print(f"\nTrades saved to {output_path}")

if __name__ == '__main__':
    main()

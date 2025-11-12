# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 🎯 PROJECT STATUS SUMMARY (November 12, 2025)

### Current Phase: Phase 16 - Trazabilidad Implementation & Testing ✅

```
COMPLETED MILESTONES:
✅ Phase 5-7:   Lateral Markets Foundation (V7B, Sharpe +42%)
✅ Phase 8-9:   V8 Production Model (Dynamic SL/TP, 87% return)
✅ Phase 11:    V9v5 Bullish Specialist (Sharpe 14.67)
✅ Phase 12:    Dual Strategy Architecture & Optimization
✅ Phase 13:    Dual Strategy Paper Trading Preparation
✅ Phase 14:    V3 Bearish Specialist Implementation (Sharpe 4.11)
✅ Phase 15:    V3 Optimization (V3.1 & V3.2 Implementation)
✅ Phase 16:    Trazabilidad Implementation & Project Organization ← CURRENT

FINAL PRODUCTION MODELS - TRIPLE STRATEGY:
├─ V9v5 (Bullish Specialist): ADX > 25, Price > EMA200, MACD > 0, RSI < 80, Vol > 0.8×MA24
│  ├─ Features: 85 (V2 base + 15 bullish-specific)
│  ├─ Performance: 9.14% return, 63.24% win rate, Sharpe 14.67 ⭐⭐⭐⭐⭐
│  ├─ Trades: 90 in 1.45 years (~62 annually)
│  ├─ Max Drawdown: -12.56%
│  ├─ Profit Factor: 1.84
│  ├─ Status: ✅ PRODUCTION READY
│  └─ Dynamic SL/TP: SL=1.5×ATR, TP=1.5-3.0×ATR (based on ADX)
│
├─ V8 (Lateral Specialist): ADX ≤ 25, Smart ADX Filter blocks entries when ADX > 30
│  ├─ Features: 87 (V2 base + 12 additional + 5 Fibonacci)
│  ├─ Performance: 14.08% return, 38.63% win rate, Sharpe 11.56 ⭐⭐⭐⭐⭐
│  ├─ Trades: 761 in 1.45 years (~525 annually)
│  ├─ Max Drawdown: -13.37%
│  ├─ Profit Factor: 1.35
│  ├─ Status: ✅ PRODUCTION READY
│  └─ Dynamic SL/TP: SL=2.0×ATR, TP=1.5-4.0×ATR (based on ADX), 57% early exits
│
└─ V3.1 (Bearish Specialist - OPTIMIZED): Price < EMA200 AND ADX > 25 (SHORT positions)
   ├─ Features: 86 (V8 adapted for bearish patterns)
   ├─ Performance: 4.96% return, 39.1% win rate, Sharpe 5.84 ⭐⭐⭐⭐ (42.2% improvement)
   ├─ Trades: 114 per fold (~572 total in 1.45 years)
   ├─ Max Drawdown: -10.03% (best risk control)
   ├─ Profit Factor: 1.19
   ├─ TP Hits: 7.2% (140% improvement from V3 3.0%)
   ├─ Early Exits: 83.0% (better balanced)
   ├─ Status: ✅ APPROVED FOR PHASE 15 PAPER TRADING
   ├─ V3.1 Parameters:
   │  ├─ initial_sl_mult: 1.5 (reduced from 2.0)
   │  ├─ trail_mult: 1.2 (reduced from 1.5)
   │  ├─ lateral_tp: 1.2 (reduced from 1.5)
   │  ├─ moderate_tp: 1.8 (reduced from 2.5)
   │  ├─ strong_tp: 2.5 (reduced from 4.0 - CRITICAL)
   │  ├─ adx_drop_threshold: 10 (increased from 5)
   │  └─ rsi_overbought: 35 (relaxed from 20)
   └─ Dynamic SL/TP: SL=1.5×ATR (above entry), TP=(ATR×1.2-2.5) below entry, 83% early exits

   ⚠️ V3.2 (Bearish Specialist - Adaptive Risk) - REJECTED
   ├─ Attempted: Volatility-adaptive parameters (SL 2.0x in HIGH_VOL, 1.5x in NORMAL)
   ├─ Result: Sharpe 4.46 (-23.7% degradation vs V3.1)
   ├─ Failed Objective: Fold 5 worsened (-1.61 → -3.43 Sharpe)
   ├─ Status: ❌ DISCARDED (Simpler V3.1 outperforms complex V3.2)
   └─ Lesson: Adaptive parameterization requires deeper analysis than volatility detection

TRIPLE STRATEGY COMBINED:
├─ Total Trades: ~690 annually (62 V9v5 + 525 V8 + 103 V3)
├─ Expected Sharpe: ~11.0 (weighted average)
├─ Market Coverage: 100% (bullish + lateral + bearish) ← COMPLETE
├─ Capital Allocation: V9v5 35% (5% risk), V8 40% (2.5% risk), V3 25% (2.5% risk)
├─ Expected Return: ~23% annually (30.83% dual + V3 contribution)
└─ Status: ✅ READY FOR PHASE 15 PAPER TRADING
```

### Key Discoveries (Phase 8-12):

1. **Specialization Beats Generalization**
   - V2 (general): Sharpe 0.82 (weak)
   - V9v5 (bullish): Sharpe 14.67 (17.9× better)
   - V8 (lateral): Sharpe 11.56 (14× better)
   - **Conclusion:** Specialized models >> single general model

2. **Filters Define Regime, Not Restrict**
   - Initial attempt: Relax V9v5 filters (ADX 25→22, RSI 80→77, Vol 0.8→0.7)
   - Result: CATASTROPHIC (Sharpe 14.67 → -7.32)
   - **Lesson:** Filters define the market regime where model has expertise
   - **Solution:** Change models, not filters

3. **Dynamic Risk Allocation Optimizes Returns**
   - Fixed 2% risk: +8.61% return
   - Dynamic risk (5% V9v5, 2.5% V8): +30.83% return (+258% improvement)
   - **Key:** More capital to high-Sharpe model (V9v5)

4. **Dual Strategy Architecture**
   - Selection Logic: if (ADX>25 AND Price>EMA200 AND MACD>0 AND RSI<80 AND Vol>0.8MA) → V9v5, else V8
   - No conflicts: Clear regime separation at ADX=25 threshold
   - Early exits critical: V8 uses 57% early exits for regime changes

---

## Project Overview

This is an **algorithmic trading pipeline for ETH/USDT on Binance** that combines market data downloading, technical feature engineering, and machine learning-based signal generation. The project focuses on scalping strategies using XGBoost classification models with adaptive triple-barrier labeling.

## Architecture

### Core Pipeline Stages

1. **Data Collection** → Download OHLCV data from Binance Futures and Spot markets
2. **Feature Engineering** → Generate 13+ technical indicators from price and volume
3. **Labeling** → Apply adaptive triple-barrier method based on ATR
4. **Model Training** → Train XGBoost with time-series k-fold validation
5. **Backtesting** → Evaluate profitability using vectorbt

### Key Components

**Data Layer:**
- `scripts/download/download_binance_futures.py` - Download 90 days of 1-minute futures data
- `scripts/download/download_binance_dual_markets.py` - Simultaneous futures + spot download for correlation analysis
- `scripts/download/download_binance_spot_90days.py` - Single market spot data

**ML Layer (PRODUCTION - TRIPLE STRATEGY MODELS):**

1. `scripts/ml_pipelines/ml_trading_pipeline_eth_v9_bullish_dynamic_v5.py` ⭐⭐⭐ - **V9v5 BULLISH SPECIALIST**
   - **Features:** 85 (V2 base 70 + 15 bullish-specific)
   - **Status:** ✅ VALIDATED & PRODUCTION READY
   - **Filters:** ADX > 25, Price > EMA200, MACD > 0, RSI < 80, Volume > 0.8×MA24
   - **Performance:** Sharpe 14.67, Win Rate 63.24%, Return 9.14%
   - **SL/TP:** Dynamic (SL=1.5×ATR, TP=1.5-3.0×ATR based on ADX)
   - **Market:** Bullish trends (ADX > 25, Price > EMA200)
   - **Risk per Trade:** 5% (high confidence model)

2. `scripts/ml_pipelines/ml_trading_pipeline_eth_final_v8_dynamic_sltp.py` ⭐⭐⭐ - **V8 LATERAL SPECIALIST**
   - **Features:** 87 (V2 base 70 + 12 additional + 5 Fibonacci)
   - **Status:** ✅ VALIDATED & PRODUCTION READY
   - **Smart ADX Filter:** Blocks entries when ADX > 30, allows when ADX ≤ 25
   - **Performance:** Sharpe 11.56, Win Rate 38.63%, Return 14.08%
   - **SL/TP:** Dynamic (SL=2.0×ATR, TP=1.5-4.0×ATR based on ADX)
   - **Early Exits:** 57% of trades (regime changes, divergences, overbought/oversold)
   - **Market:** Lateral/consolidation markets (ADX < 25)
   - **Risk per Trade:** 2.5% (moderate confidence, high volume)

3. `scripts/ml_pipelines/ml_trading_pipeline_eth_v3_bearish_dynamic.py` ⭐⭐⭐ - **V3 BEARISH SPECIALIST** ← NEW
   - **Features:** 86 (V8 base adapted for bearish - BB_Upper, Double_Top, Distance to Resistance)
   - **Status:** ✅ VALIDATED & PRODUCTION READY
   - **Smart Bearish Filter:** Requires Price < EMA200 AND ADX > 25 (clear downtrend)
   - **Performance:** Sharpe 4.11, Win Rate 39.0%, Return 4.75%
   - **SL/TP:** INVERTED (SL=2.0×ATR above entry, TP=(1.5-4.0)×ATR below entry)
   - **Early Exits:** 88% of trades (sobrevendido extremo, caída ADX, divergencias)
   - **Market:** Bearish trends (ADX > 25, Price < EMA200)
   - **Risk per Trade:** 2.5% (conservative, strong downtrend requirement)

4. `scripts/ml_pipelines/ml_trading_dual_strategy_integrated.py` - **TRIPLE STRATEGY INTEGRATOR** (to be updated)
   - Selects V9v5, V8, or V3 based on market regime
   - Applies dynamic risk allocation (5% V9v5, 2.5% V8, 2.5% V3)
   - Expected return: ~23% annually with 100% market coverage

**ML Layer (Reference Models):**
- `scripts/ml_pipelines/ml_trading_pipeline_eth_final_v2.py` - V2 BASELINE (10 Core Alpha features, Sharpe 0.82, general model)
- `scripts/ml_pipelines/ml_trading_pipeline_eth_final_v5_fibonacci.py` - V5 FIBONACCI (87 features, Sharpe 1.09, Fibonacci retracement)

**Triple Ensemble Infrastructure:**
- `scripts/ml_pipelines/triple_ensemble_training.py` - Train all three models (V9v5, V8, V3)
- `scripts/ml_pipelines/triple_ensemble_manager.py` - Real-time model selection and trading
- `scripts/ml_pipelines/triple_ensemble_backtest.py` - Complete ensemble backtesting

**Analysis Layer:**
- `scripts/analysis/analyze_funding_rate.py` - Funding rate analysis
- `scripts/analysis/regime_filter_dataset_builder.py` - Market regime detection
- `scripts/analysis/train_regime_filter_model.py` - Regime filter model training

**Feature Engineering:**
- Price-based: RSI, ATR, MACD, Bollinger Bands, Stochastic
- Volume-based: OBV, MFI, VWAP, Volume Momentum
- Data fusion: Futures prices + Spot volume

### Data Flow

```
Raw CSV Data (futures + spot)
    ↓
Combine & align by timestamp
    ↓
Generate technical indicators
    ↓
Adaptive triple-barrier labels (based on ATR)
    ↓
TimeSeriesSplit validation
    ↓
Train XGBoost per fold
    ↓
Backtest with vectorbt
    ↓
Output metrics & feature importance
```

## Common Commands

### Setup & Activation
```bash
# Activate virtual environment
source venv/bin/activate

# Check Python version (should be 3.13.7)
python3 --version

# Install/update dependencies
pip install -r requirements.txt  # If requirements.txt exists
# Key packages: ccxt, pandas, pandas-ta, xgboost, vectorbt, scikit-learn
```

### Data Download
```bash
# Quick test (7 days of 1-minute data)
python3 scripts/download/download_binance_dual_markets_demo.py

# Full download (90 days of 1-minute data)
python3 scripts/download/download_binance_dual_markets.py

# 15-minute candles (4 years)
python3 scripts/download/download_binance_dual_markets_15m_4y.py

# 30-minute candles (7 years)
python3 scripts/download/download_binance_dual_markets_30m_7y.py
```

### Training & Analysis
```bash
# Train all three production models (Triple Ensemble)
python3 scripts/ml_pipelines/triple_ensemble_training.py

# Run real-time trading with model selection
python3 scripts/ml_pipelines/triple_ensemble_manager.py

# Backtest complete ensemble strategy
python3 scripts/ml_pipelines/triple_ensemble_backtest.py

# Analyze funding rate
python3 scripts/analysis/analyze_funding_rate.py
```

### Individual Model Training (Reference)
```bash
# Train V2 Baseline (10 Core Alpha features)
python3 scripts/ml_pipelines/ml_trading_pipeline_eth_final_v2.py

# Train V5 Fibonacci (87 features with Fibonacci retracement)
python3 scripts/ml_pipelines/ml_trading_pipeline_eth_final_v5_fibonacci.py

# Train V8 Lateral Specialist (87 features, ADX < 25 markets)
python3 scripts/ml_pipelines/ml_trading_pipeline_eth_final_v8_dynamic_sltp.py

# Train V9v5 Bullish Specialist (85 features, ADX > 25 + trend filters)
python3 scripts/ml_pipelines/ml_trading_pipeline_eth_v9_bullish_dynamic_v5.py

# Train V3 Bearish Specialist (86 features, SHORT positions)
python3 scripts/ml_pipelines/ml_trading_pipeline_eth_v3_bearish_dynamic.py
```

## Important Concepts

### Triple Barrier Method
The labeling approach uses adaptive barriers:
- **Take Profit (TP):** Entry price + (ATR × `tp_atr_multiplier`)
- **Stop Loss (SL):** Entry price - (ATR × `sl_atr_multiplier`)
- **Time Barrier:** Fixed number of future candles (`n_bars_future`)

Labels: 1 (TP hit), -1 (SL hit), 0 (time barrier/neither hit)

In pipelines, target == 0 is often excluded as "ambiguous" signals. See `scripts/ml_pipelines/ml_trading_pipeline.py:216`.

### Class Imbalance Handling
The pipelines calculate the imbalance ratio from training data only:
```python
ratio_desequilibrio = (y_train == 0).sum() / (y_train == 1).sum()
# Passed as scale_pos_weight to XGBoost to weight minority class
```

This prevents the model from being biased toward the majority class (more SL than TP).

### Time Series Validation
Uses `TimeSeriesSplit` from sklearn (walk-forward analysis):
- Each fold trains on historical data and tests on future data
- No data leakage between folds
- Default: 5 splits, results reported for each fold

### Data Sources
- **Binance Futures (USDT-M):** `ETH/USDT:USDT` format for CCXT
- **Binance Spot:** `ETH/USDT` format
- **No API key required** for public historical data
- **Rate limiting:** CCXT handles automatically; scripts use 100ms delays

## File Organization

```
scalpingBot/
├── data/                          # Market data (CSV files)
│   ├── eth_futures_15m_data_4y.csv
│   ├── eth_futures_1h_master_dataset.csv
│   ├── eth_futures_30m_data_7y.csv
│   ├── eth_futures_30m_with_funding_rate.csv
│   ├── eth_spot_15m_data_4y.csv
│   └── eth_spot_30m_data_7y.csv
│
├── scripts/                       # Python scripts (CLEANED - Phase 15)
│   ├── download/                  # Data collection scripts (10 files)
│   │   ├── download_binance_futures.py
│   │   ├── download_binance_dual_markets.py
│   │   ├── download_binance_dual_markets_demo.py
│   │   ├── download_binance_dual_markets_15m_4y.py
│   │   ├── download_binance_dual_markets_30m_7y.py
│   │   └── ... (5 more)
│   │
│   ├── ml_pipelines/              # Production models (8 files)
│   │   ├── ml_trading_pipeline_eth_final_v2.py (V2 BASELINE)
│   │   ├── ml_trading_pipeline_eth_final_v5_fibonacci.py (V5)
│   │   ├── ml_trading_pipeline_eth_final_v8_dynamic_sltp.py (V8)
│   │   ├── ml_trading_pipeline_eth_v9_bullish_dynamic_v5.py (V9v5)
│   │   ├── ml_trading_pipeline_eth_v3_bearish_dynamic.py (V3)
│   │   ├── triple_ensemble_training.py (ENSEMBLE)
│   │   ├── triple_ensemble_manager.py (ENSEMBLE)
│   │   ├── ml_trading_dual_strategy_integrated.py
│   │   └── triple_ensemble_backtest.py (ENSEMBLE)
│   │
│   ├── analysis/                  # Analysis scripts (4 files)
│   │   ├── analyze_funding_rate.py
│   │   ├── regime_filter_dataset_builder.py
│   │   ├── train_regime_filter_model.py
│   │   └── diagnose_regime_features.py
│   │
│   └── visualization/             # Visualization (2 files - Phase 15)
│       ├── plot_triple_ensemble.py
│       └── plot_triple_ensemble_interactive.py
│
├── docs/                          # Documentation (core only - Phase 15)
│   ├── TRIPLE_ENSEMBLE_PHASE15_RESULTS.md ⭐ (latest results)
│   ├── PHASE_14_V3_BEARISH_SPECIALIST.md (V3 guide)
│   ├── V3_QUICK_REFERENCE.md (V3 reference)
│   ├── BACKTESTING_INDIVIDUAL_MODELS.md (V9v5 + V8)
│   ├── TRADING_METRICS_DETAILED.md (metrics analysis)
│   ├── PHASE_13_FINAL_CONFIGURATION.md (final config)
│   ├── PHASE_13_SETUP_INSTRUCTIONS.md (execution guide)
│   ├── PHASE_13_BACKTESTING_REPORT.md (validation)
│   ├── FINAL_REPORT_V7B.md (V7B historical)
│   └── ... (13 more core docs)
│
├── results/                       # Generated results (Phase 15)
│   ├── triple_ensemble/           # Trained models + metrics
│   │   ├── V2_model.pkl
│   │   ├── V5_model.pkl
│   │   ├── V8_model.pkl
│   │   ├── V9v5_model.pkl
│   │   └── V3_model.pkl
│   │
│   ├── triple_ensemble_backtest/  # Backtest results
│   │   ├── trades.csv
│   │   └── metrics.json
│   │
│   ├── triple_ensemble_visualization.png
│   ├── triple_ensemble_statistics.png
│   ├── INDEX_INTERACTIVE_CHARTS.html
│   ├── interactive_metrics.html
│   ├── interactive_trades.html
│   ├── interactive_regime_distribution.html
│   └── interactive_trades_table.html
│
├── CLAUDE.md                      # This file (project guidance)
├── training_log.txt               # Recent training log
└── venv/                          # Python 3.13.7 virtual environment
```

**Note:** Phase 15 cleanup removed 112 obsolete files (65% of codebase), keeping only:
- 5 production models (V2, V5, V8, V9v5, V3)
- Triple ensemble infrastructure
- 10 download scripts
- 4 analysis scripts
- 2 visualization scripts
- 23 core documentation files

## Key Dependencies

- **ccxt 4.5.17** - Cryptocurrency exchange APIs
- **pandas** - Data manipulation
- **pandas-ta** - Technical analysis indicators
- **xgboost** - Gradient boosting classification
- **vectorbt** - Portfolio backtesting
- **scikit-learn** - TimeSeriesSplit, metrics
- **numpy** - Numerical computing

## Important Notes

### CSV Format
All CSV outputs follow this structure:
```
timestamp,open,high,low,close,volume
1761950880000,3857.49,3857.49,3856.32,3856.82,183.109
```
- `timestamp`: Unix milliseconds
- `volume`: USDT for Futures, ETH for Spot (different units!)

### Volume Handling
In dual-market pipelines, **Spot volume** replaces Futures volume because:
- Futures volume is in USDT (monto transaccionado)
- Spot volume is in ETH (cantidad transaccionada)
- Spot volume is more appropriate for OBV, MFI, VWAP

See `scripts/ml_pipelines/ml_trading_pipeline.py:46-61` for implementation.

### Typical Runtime
- Demo download (7 days): 2-3 minutes
- Full download (90 days): 15-20 minutes
- 15m 4-year download: ~10-15 minutes
- ML pipeline: 5-10 minutes (includes all folds)

### Error Handling
Scripts implement automatic retry logic for:
- `RateLimitExceeded`: Waits 10 seconds and retries
- `NetworkError`: Waits 5 seconds and retries
- Keyboard interrupt (Ctrl+C): Graceful exit

## Development Tips

1. **Testing models:** Use demo scripts first (`*_demo.py`) to verify pipeline logic before full runs
2. **Feature experiments:** Modify `feature_cols` in step 4 of ML pipeline to test new indicators
3. **Labeling tuning:** Adjust `tp_atr_multiplier` and `sl_atr_multiplier` to test different risk/reward ratios
4. **Validation strategy:** Default 5 folds; reduce to 3 for faster iteration
5. **Output analysis:** Check feature importance from `model_fold.feature_importances_` (step 6)

## Project Structure

The project is organized into functional directories:

- **data/** - All downloaded market data (CSV files) organized by timeframe and market type
- **scripts/download/** - Scripts for downloading data from Binance Futures and Spot markets
- **scripts/ml_pipelines/** - ML training pipelines with different timeframes and variations
- **scripts/analysis/** - Analysis scripts for funding rates and market regime detection
- **docs/** - Documentation including this file, guides, and analysis summaries
- **results/** - Generated output files including signals and datasets for backtesting
- **venv/** - Python 3.13.7 virtual environment with all dependencies

## Latest Research & Development (Phases 5-7)

### Phase 5: Fibonacci Retracement Features ✅
- **5 New Features:** `dist_to_fibo_0.382`, `dist_to_fibo_0.500`, `dist_to_fibo_0.618`, `fibo_range`, `price_position_in_swing`
- **Lookback Period:** 100 candles for swing high/low detection
- **Impact:** Sharpe +0.3062 (0.7861 → 1.0923, +39% improvement)
- **All 5 features** selected by SelectKBest in multiple folds
- **File:** `ml_trading_pipeline_eth_final_v5_fibonacci.py`
- **Docs:** `docs/PHASE5_FIBONACCI_ANALYSIS.md`

### Phase 7: Smart ADX Regime Filter ✅
- **Concept:** Block entries (not exits) when ADX > 30 (trending markets)
- **Logic:** Only filter ENTRADAS nuevas, allow normal SALIDAS to close existing positions
- **Threshold:** ADX_NO_ENTRY = 30 (strong trend = skip trading)
- **Protection:** Reduces drawdown -38% to -41% in trending markets (Folds 2-3)
- **Result:** Sharpe +0.0245 vs V5 (+1.1168 final, more stable)
- **File:** `ml_trading_pipeline_eth_final_v7b_regime_filter_smart.py`
- **Docs:** `docs/PHASE7_REGIME_FILTER_ANALYSIS.md`

### Final Architecture: V7B (Production-Ready) ✅
```
87 Features Total:
├─ 70 Original Features (TA-Lib, Patterns, Candles, etc.)
├─ 12 Additional Features (MACD, Stoch, MFI, Funding Rate)
└─ 5 Fibonacci Retracement Features ⭐
         ↓
   SelectKBest(k=30) - Feature Selection
         ↓
   XGBoost Regularized (max_depth=3, lr=0.05)
         ↓
   Smart ADX Regime Filter
         ↓
   Vectorbt Backtesting
```

**Key Metrics (V7B - Final):**
- **Sharpe Ratio:** 1.1168 ✅ (+42% vs baseline V2)
- **Retorno Promedio:** 6.34% (+26.81% compuesto en 1.45 años)
- **Desv.Est:** 17.91% (33.6% más estable que V5)
- **Total Trades:** 291 en 530 días (0.55/día)
- **Mayor Drawdown:** -21.46% (-$2,146 con $10k capital)
- **Win Rate:** 52.4% (balanced)
- **Profit Factor:** 1.54 (excelente, >1.5)
- **Período:** 1.45 años backtested (2023-11-09 a 2025-11-08)

## Historical Baseline Progression

```
V2 (Original):       Sharpe 0.7861  |████░░░░░░░
V5 (Fibonacci):      Sharpe 1.0923  |███████░░░░  (+39%)
V7B (Smart Filter):  Sharpe 1.1168  |███████░░░░  (+42% vs V2)
```

## Recent Improvements (Cumulative)

### Phase 8-9: Lateral Markets (COMPLETE ✅)
- ✅ **V8 Production Model:** Dynamic SL/TP + Smart ADX Filter = 87% return
- ✅ Implemented trailing stop loss (adaptive to ATR)
- ✅ Implemented dynamic take profit (based on ADX regime)
- ✅ Implemented early exit conditions (regime change detection)
- ✅ Tested V8B (high win rate) - not viable (14% return)
- ✅ Tested V8C (balanced params) - not viable (12.93% return)
- ✅ **CONCLUSION:** V8 is optimal for lateral markets
- ✅ **Next Phase:** Paper Trading V8 (Phase 10)

### Phase 5-7: Lateral Markets Foundation
- ✅ Added Fibonacci Retracement features (5 new indicators)
- ✅ Implemented Smart ADX Regime Filter (protects against trending)
- ✅ Achieved 42% Sharpe improvement over baseline (0.7861 → 1.1168)
- ✅ Reduced volatility by 33.6% (26.99% → 17.91% std dev)
- ✅ Walk-forward validation (5-fold TimeSeriesSplit, no leakage)
- ✅ Validated 761 trades across 2 years of data
- ✅ OBV, MFI, VWAP, and Volume Momentum indicators
- ✅ Adaptive ATR-based triple barriers
- ✅ Class imbalance handling with scale_pos_weight
- ✅ Dual-market fusion: Futures prices + Spot volume
- ✅ Reorganized codebase into functional directories

### Phase 11-12: Bullish Markets & Dual Strategy (COMPLETE ✅)
- ✅ Analyzed V2 baseline (70 features, 10 Core Alpha consistent)
- ✅ Implemented V9v5 Bullish Specialist (85 features)
- ✅ Validated 5-fold cross-validation: Sharpe 14.67, Win Rate 63.24%
- ✅ Entry filters (5 mandatory): ADX > 25, Price > EMA200, MACD > 0, RSI < 80, Vol > 0.8×MA24
- ✅ Exit conditions: Dynamic SL/TP, Early exits on regime changes
- ✅ Position sizing based on ATR (risk-based)
- ✅ **V9v5 COMPLETE:** Sharpe 14.67 (17.9× better than V2)
- ✅ **Dual Strategy Architecture:** Selection logic by market regime
- ✅ **Dynamic Risk Allocation:** 5% V9v5, 2.5% V8 (+258% improvement)
- ✅ **Backtesting:** +30.83% return, Sharpe 8.48, Win Rate 61.04%
- ✅ **Status:** Ready for Phase 13 Paper Trading
- **Docs:** `BACKTESTING_V2_BASELINE.md` (V2 analysis)
- **Docs:** `BACKTESTING_INDIVIDUAL_MODELS.md` (V9v5 + V8 detailed)
- **Docs:** `PHASE_13_FINAL_CONFIGURATION.md` (final params)

---

## 🎯 FINAL PRODUCTION MODELS - QUICK REFERENCE

### V9v5 - BULLISH MARKETS SPECIALIST

**When to Use:** ADX > 25 AND Price > EMA200 AND MACD > 0 AND RSI < 80 AND Volume > 0.8×MA24

**Key Metrics:**
- Sharpe Ratio: 14.67 (excellent)
- Win Rate: 63.24% (very high)
- Profit Factor: 1.84 (good)
- Annual Trades: ~62
- Max Drawdown: -12.56%

**Position Management:**
- Risk per Trade: 5% (high confidence)
- SL: Entry - 1.5 × ATR (fixed)
- TP: Entry + 1.5-3.0 × ATR (dynamic by ADX)
- Trailing: 1.5 × ATR (protects profits)

**File:** `scripts/ml_pipelines/ml_trading_pipeline_eth_v9_bullish_dynamic_v5.py`

---

### V8 - LATERAL MARKETS SPECIALIST

**When to Use:** ADX ≤ 25 (when V9v5 filters NOT met)

**Key Metrics:**
- Sharpe Ratio: 11.56 (excellent)
- Win Rate: 38.63% (but high volume compensates)
- Profit Factor: 1.35 (good)
- Annual Trades: ~525 (very high)
- Max Drawdown: -13.37%

**Position Management:**
- Risk per Trade: 2.5% (moderate confidence)
- SL: Entry - 2.0 × ATR (fixed)
- TP: Entry + 1.5-4.0 × ATR (dynamic by ADX)
- Trailing: 1.5 × ATR (protects profits)
- Early Exits: 57% of trades (regime changes, divergences)

**File:** `scripts/ml_pipelines/ml_trading_pipeline_eth_final_v8_dynamic_sltp.py`

---

### V3 - BEARISH MARKETS SPECIALIST

**When to Use:** Price < EMA200 AND ADX > 25 (when both V9v5 and V8 filters NOT met)

**Key Metrics:**
- Sharpe Ratio: 4.11 (positive, specialized)
- Win Rate: 39.0% (low, but with good ratio)
- Profit Factor: 1.18 (good)
- Annual Trades: ~500 (estimated)
- Max Drawdown: -10.42% (best control)

**Position Management:**
- Risk per Trade: 2.5% (conservative, strong requirement)
- SL: Entry + 2.0 × ATR (above entry for SHORT)
- TP: Entry - (1.5-4.0) × ATR (below entry, dynamic by ADX)
- Trailing: 1.5 × ATR (protects profits as price falls)
- Early Exits: 88% of trades (extreme oversold, ADX drops, divergences)

**File:** `scripts/ml_pipelines/ml_trading_pipeline_eth_v3_bearish_dynamic.py`

---

### Triple Strategy Selection

```python
if (ADX > 25 AND
    Price > EMA200 AND
    MACD > 0 AND
    RSI < 80 AND
    Volume > MA24 × 0.8):
    use_v9v5()  # Bullish specialist (5% risk)
elif (Price < EMA200 AND ADX > 25):
    use_v3()    # Bearish specialist (2.5% risk)
else:
    use_v8()    # Lateral specialist (2.5% risk)
```

**Expected Combined Performance:**
- Total Trades: ~690 annually (62 V9v5 + 525 V8 + 103 V3)
- Sharpe Combined: ~11.0 (weighted)
- Market Coverage: 100% (bullish + lateral + bearish)
- Expected Return: ~23% annually

**Files:**
- `scripts/ml_pipelines/ml_trading_dual_strategy_integrated.py` (current, to be updated)
- `scripts/ml_pipelines/ml_trading_triple_strategy_integrated.py` (new, Phase 15)

---

## 📚 DOCUMENTATION FILES

**Model Documentation (Phase 14 - V3 Added):**
- `BACKTESTING_V2_BASELINE.md` - V2 baseline model (10 features, Sharpe 0.82)
- `BACKTESTING_INDIVIDUAL_MODELS.md` - V9v5 (Sharpe 14.67) + V8 (Sharpe 11.56) detailed
- `PHASE_14_V3_BEARISH_SPECIALIST.md` - ⭐ NEW: Complete V3 analysis (Sharpe 4.11)
- `V3_QUICK_REFERENCE.md` - ⭐ NEW: Quick reference guide for V3 usage
- `PHASE_13_FINAL_CONFIGURATION.md` - Final configuration and parameters
- `PHASE_13_SETUP_INSTRUCTIONS.md` - Daily/weekly execution procedures
- `PHASE_13_BACKTESTING_REPORT.md` - Complete backtesting validation

**Key Reports:**
- `DUAL_STRATEGY_FINAL_REPORT.md` - Architecture and validation (to be updated)
- `RESUMEN_EJECUTIVO_DUAL_STRATEGY.md` - Executive summary (Spanish)
- `ANALISIS_RELAJACION_FILTROS_V9v5.md` - Lessons learned on filter relaxation

---

## 📊 PHASE 16 - TRAZABILIDAD IMPLEMENTATION

### Simple Trazabilidad Structure (November 12, 2025) ✅

Implemented a lightweight, scalable testing and traceability system for all 5 production models:

**Structure per Model:**
```
results/models/[MODEL]/
├── README.md                    (Model documentation)
├── CHANGELOG.md ✅ NEW          (Daily record of releases, tests, decisions)
├── current/                     ✅ NEW (Production version)
│   ├── model.pkl                (Trained model)
│   ├── metrics.json             (Performance metrics)
│   └── config.json              (Model parameters)
└── tests/                       ✅ NEW (Test history)
    ├── TEST_INDEX.md ✅ NEW     (Summary table of all tests)
    └── [YYYY-MM-DD_test_name]/  (Individual test folders)
        ├── config.json          (Parameters tested)
        ├── results.json         (Results obtained)
        └── conclusion.txt       (Approved/Rejected + lesson)
```

**Models Organized:**
- ✅ V2_Alpha_Baseline (Sharpe 0.82, baseline reference)
- ✅ V5_Fibonacci (Sharpe 1.09, +32% improvement)
- ✅ V8_Lateral_Specialist (Sharpe 11.56, 14× vs V2)
- ✅ V9v5_Bullish_Specialist (Sharpe 14.67, 17.9× vs V2)
- ✅ V3_Bearish_Specialist (Sharpe 4.11-5.84, 5-7× vs V2)

**Key Features:**
- ✅ **Simple:** Only 3 files per test (config, results, conclusion)
- ✅ **Traceable:** Each test dated and named descriptively
- ✅ **Comparable:** TEST_INDEX.md provides summary table
- ✅ **Reproducible:** config.json preserves exact parameters
- ✅ **Scalable:** Same pattern for all models
- ✅ **Auditabl:** CHANGELOG.md records all decisions

**Files Created:**
- 5 × CHANGELOG.md (one per model)
- 5 × TEST_INDEX.md (one per model)
- 10 × Directories (current/ + tests/ per model)
- 3 × Model files reorganized to current/

**Git Commits (Phase 16):**
1. `8a7e70e` - Implement simple trazabilidad structure for all 5 production models
2. `3e60ddc` - Add TRAZABILIDAD_IMPLEMENTATION.md documentation
3. `568fa31` - Remove TRAZABILIDAD_Y_TESTING_STRATEGY.md (complex version)

**References:**
- `results/models/TRAZABILIDAD_SIMPLE.md` - Guide for simple structure
- `results/models/TRAZABILIDAD_IMPLEMENTATION.md` - Implementation documentation
- `results/models/INDEX.md` - Central navigation hub for all models
- `results/models/COMPARATIVE_ANALYSIS.md` - Comparison table of all models

### How to Create New Tests

For each new test of any model:

1. **Create test folder:** `results/models/[MODEL]/tests/2025-MM-DD_test_name/`

2. **Create config.json:**
   ```json
   {
     "test_name": "Brief description",
     "date": "2025-MM-DD",
     "changes": {"parameter": {"from": X, "to": Y}}
   }
   ```

3. **Create results.json:**
   ```json
   {
     "sharpe": 14.2,
     "change_vs_current": "+2.1%",
     "win_rate": 62.5,
     "trades": 58
   }
   ```

4. **Create conclusion.txt:**
   ```
   RESULTADO: ✅ APROBADO / ❌ RECHAZADO
   RAZÓN: Why it worked/failed
   LECCIÓN: What you learned
   ACCIÓN: Next step
   ```

5. **Update TEST_INDEX.md** - Add row to summary table

6. **Update CHANGELOG.md** - Add entry with date and result

7. **git commit** - Commit with descriptive message

### Accessing Test History

- **View all tests:** Check `TEST_INDEX.md` (summary table)
- **Daily decisions:** Check `CHANGELOG.md` (daily record)
- **Compare models:** Check `COMPARATIVE_ANALYSIS.md`
- **Model details:** Check `README.md` in each model folder
- **Implementation guide:** Check `TRAZABILIDAD_IMPLEMENTATION.md`

---

# PHASE 13 SETUP INSTRUCTIONS - DUAL STRATEGY PAPER TRADING

**Status:** Ready to Execute
**Date:** November 10, 2025
**Duration:** 4 weeks
**Capital:** $10,000 (simulated or Testnet)

---

## 🚀 PRE-LAUNCH CHECKLIST

Before starting Phase 13, verify:

```
✅ V9v5 model: scripts/ml_pipelines/ml_trading_pipeline_eth_v9_bullish_dynamic_v5.py
   └─ Filters: ADX > 25, Price > EMA200, MACD > 0, RSI < 80, Volume > 0.8
   └─ Expected: Sharpe 14.67, 90 trades/2y, Win Rate 63.24%

✅ V8 model: scripts/ml_pipelines/ml_trading_pipeline_eth_final_v8_dynamic_sltp.py
   └─ Smart Filter: ADX > 30 blocks new entries
   └─ Expected: Sharpe 11.56, 200+ trades/2y, Win Rate 38.63%

✅ Dual Strategy Config: scripts/dual_strategy_config.py
   └─ DualStrategySelector class ready
   └─ CapitalAllocation defined
   └─ DualStrategyMetrics ready

✅ Documentation:
   └─ DUAL_STRATEGY_FINAL_REPORT.md
   └─ PAPER_TRADING_JOURNAL_TEMPLATE.md
   └─ FASE_13_INSTRUCCIONES_PAPER_TRADING.md
```

---

## 📋 DAILY EXECUTION ROUTINE

### 09:00 UTC - Signal Generation

```bash
#!/bin/bash
# daily_signal_generation.sh

source /Users/jhonathan/scalpingBot/venv/bin/activate

# Get latest market data
python3 scripts/download/download_binance_futures.py

# Generate signals for both models
echo "=== SIGNAL GENERATION $(date) ==="

# Check current regime
CURRENT_ADX=$(python3 -c "
import pandas as pd
df = pd.read_csv('data/eth_futures_1h_master_dataset.csv')
print(f'ADX: {df[\"adx\"].iloc[-1]:.1f}')
")

echo "Current Market: $CURRENT_ADX"

# Generate V9v5 signals
python3 scripts/ml_pipelines/ml_trading_pipeline_eth_v9_bullish_dynamic_v5.py > logs/v9v5_$(date +%Y%m%d).log

# Generate V8 signals
python3 scripts/ml_pipelines/ml_trading_pipeline_eth_final_v8_dynamic_sltp.py > logs/v8_$(date +%Y%m%d).log

# Determine which model to use
python3 -c "
from scripts.dual_strategy_config import DualStrategySelector
import pandas as pd

df = pd.read_csv('data/eth_futures_1h_master_dataset.csv')
latest = df.iloc[-1]

strategy = DualStrategySelector.select_strategy(latest)
print(f'Strategy to use: {strategy}')

# Log for reference
with open(f'logs/daily_strategy_{pd.Timestamp.now().strftime(\"%Y%m%d\")}.txt', 'w') as f:
    f.write(f'ADX: {latest.get(\"adx\", 0):.1f}\n')
    f.write(f'Strategy: {strategy}\n')
"

echo "Signal generation complete."
```

### 09:30 UTC - Entry Execution (Testnet/Paper)

```
1. Check signal from chosen model
2. Generate entry signal (LONG only)
3. Execute on Testnet account
4. Record in PAPER_TRADING_JOURNAL_TEMPLATE.md:
   ├─ Timestamp
   ├─ Entry Price
   ├─ Position Size (2% risk)
   ├─ Strategy (V9v5 or V8)
   ├─ TP Target
   └─ SL Target
```

### Throughout Day - Monitoring

```
Every 1-2 hours during trading hours (09:00 - 17:00 UTC):

1. Check open positions
2. Verify TP/SL levels
3. Monitor early exit conditions
4. Note any regime changes
5. Update journal if any changes
```

### 17:00 UTC - Daily Close

```
1. Close any open positions
2. Record exit price and reason
3. Calculate daily P&L
4. Update journal with exit details
5. Log observations for the day
```

### 18:00 UTC - Daily Review

```
1. Calculate daily metrics:
   ├─ Total trades
   ├─ Wins/Losses
   ├─ Win rate
   ├─ Total P&L
   └─ Drawdown from peak

2. Compare vs backtest expectations
3. Note any anomalies
4. Update tracking spreadsheet
```

---

## 📊 WEEKLY REVIEW ROUTINE (Every Friday)

```
End of Week Tasks:

1. Calculate weekly metrics:
   ├─ Total trades (target: 4-6)
   ├─ Win rate (target: 50-60%)
   ├─ Sharpe ratio (target: > 8)
   ├─ Max drawdown (target: < -15% weekly)
   └─ Profit factor (target: > 1.3)

2. Compare vs backtest:
   ├─ V9v5 trades: Expected ~2 per week
   ├─ V8 trades: Expected ~3-4 per week
   └─ Combined: Expected 5-6 per week

3. Analyze regime switching:
   ├─ Which model was active?
   ├─ Did ADX correctly trigger switches?
   ├─ Any conflicts between models?
   └─ Record observations

4. Update weekly report:
   └─ PAPER_TRADING_JOURNAL_TEMPLATE.md

5. Decision: Continue or pause?
   └─ Check RED FLAGS (see below)
```

---

## 🚨 RED FLAGS - STOP PAPER TRADING IF:

### Flag 1: Win Rate Falls Below 45%

```
Action: INVESTIGATE
└─ Last 10 trades analysis
└─ Check if backtest metrics still valid
└─ Consider: Model parameters, market regime, slippage

If persists > 2 days: PAUSE paper trading
```

### Flag 2: Sharpe Ratio Falls Below 5

```
Action: INVESTIGATE
└─ Check volatility of recent trades
└─ Verify position sizing (2% risk still valid?)
└─ Check for unexpected slippage

If persists > 3 days: PAUSE paper trading
```

### Flag 3: Drawdown Exceeds -35%

```
Action: STOP IMMEDIATELY
└─ This is 35% worse than expected max DD of -26.63%
└─ Indicates something fundamentally wrong
└─ Review all trade logic before resuming

Decision: Need to debug before continuing
```

### Flag 4: Profit Factor Falls Below 1.2

```
Action: INVESTIGATE
└─ Gross wins vs gross losses ratio
└─ If losses > wins by more than 20%
└─ Indicates systematic issue

If persists > 1 week: PAUSE and investigate
```

### Flag 5: Models Conflicting

```
Examples:
- Both V9v5 and V8 generate overlapping signals
- One closes position while other wants to enter
- TP/SL from different models conflict

Action: PAUSE and debug switching logic
```

### Flag 6: Slippage > 0.5% Average

```
Action: ADJUST
└─ Backtesting assumed 0.05% slippage
└─ If actual > 0.5%, position size probably too large
└─ Reduce position size or recalibrate expected returns

Impact: May need to lower expectations or adjust capital
```

---

## 📁 DIRECTORY STRUCTURE FOR PHASE 13

```
scalpingBot/
├── logs/
│   ├── v9v5_20251117.log
│   ├── v8_20251117.log
│   └── daily_strategy_20251117.txt
│
├── data/
│   └── eth_futures_1h_master_dataset.csv (updated daily)
│
├── paper_trading_results/
│   ├── daily_trades_week1.csv
│   ├── daily_trades_week2.csv
│   ├── daily_trades_week3.csv
│   ├── daily_trades_week4.csv
│   └── summary.txt
│
└── scripts/
    ├── ml_pipelines/
    │   ├── ml_trading_pipeline_eth_v9_bullish_dynamic_v5.py
    │   └── ml_trading_pipeline_eth_final_v8_dynamic_sltp.py
    ├── dual_strategy_config.py
    └── utils/
        └── dynamic_sltp.py
```

---

## 🎯 PAPER TRADING SUCCESS CRITERIA

### All Criteria Must Be Met

```
After 4 weeks (Day 28):

Criterion 1: Trade Volume
├─ Minimum: 20 trades (vs expected 24-28)
├─ Maximum: 40 trades (vs expected 24-28)
├─ Status: PASS if between 20-40

Criterion 2: Win Rate
├─ Minimum: 48% (vs backtest 50-55%)
├─ Threshold: 45% is RED FLAG
├─ Status: PASS if >= 48%

Criterion 3: Sharpe Ratio
├─ Target: > 8 (vs backtest 12.81)
├─ Threshold: < 5 is RED FLAG
├─ Status: PASS if >= 8

Criterion 4: Max Drawdown
├─ Target: < -30% (vs backtest -26.63%)
├─ Threshold: > -35% is RED FLAG
├─ Status: PASS if < -30%

Criterion 5: Profit Factor
├─ Target: > 1.3 (vs backtest 1.7+)
├─ Threshold: < 1.2 is RED FLAG
├─ Status: PASS if > 1.3

Criterion 6: Model Behavior
├─ V9v5 should trade ~8-10 times
├─ V8 should trade ~12-18 times
├─ No conflicts detected
├─ Status: PASS if no issues

Overall Decision:
  └─ PASS ALL CRITERIA: ✅ APPROVE LIVE TRADING
  └─ FAIL ANY CRITERION: ⚠️ INVESTIGATE & ADJUST
  └─ FAIL MULTIPLE: ❌ DO NOT GO LIVE YET
```

---

## 📞 TROUBLESHOOTING

### Problem: No V9v5 Signals Generated

```
Cause: ADX < 25 most of the time
       Means market is in lateral/bear trend
       This is NORMAL, not a problem

Action:
  - Expect V9v5 to be inactive most weeks
  - V8 should be generating signals instead
  - This indicates market regime correctly detected

Verdict: EXPECTED BEHAVIOR
```

### Problem: V9v5 and V8 Both Generate Signals

```
Cause: Possible overlap at ADX boundary (24-26 range)
       Or both models independently signal

Action:
  - Check ADX value exactly
  - If ADX > 25.0: V9v5 priority (it's specialist)
  - If conflict: V9v5 takes precedence

Verdict: NORMAL, manage with priority logic
```

### Problem: Higher Slippage Than Expected

```
Cause: Position size might be too large
       Testnet fills different than Binance spot

Action:
  - Log actual slippage per trade
  - If average > 0.3%: reduce position size 20%
  - Recalculate expected returns

Verdict: ADJUST AND CONTINUE
```

### Problem: Sharpe Falls to 5

```
Cause: Small sample size (4-week paper trading)
       Backtest Sharpe is 5-year sample
       2-3 bad trades can significantly impact

Action:
  - Only RED FLAG if < 5 for 2+ consecutive weeks
  - Not actionable on 1 bad day
  - Continue monitoring

Verdict: EXPECTED VARIANCE, CONTINUE
```

---

## 📈 TRACKING SPREADSHEET TEMPLATE

```
Date       | V9v5 | V8 | Entry | Exit | PnL  | Win? | Drawdown | Sharpe | Notes
-----------|------|-----|-------|------|------|------|----------|--------|--------
2025-11-17 | -    | ✓   | 3850  | 3862 | +$34 | YES  | -0.5%    | 12.5   | Normal
2025-11-18 | ✓    | -   | 3870  | 3855 | -$42 | NO   | -2.1%    | 8.3    | ADX>25
2025-11-19 | -    | ✓   | 3875  | 3888 | +$52 | YES  | +1.2%    | 10.1   | Good trade
...        | ...  | ... | ...   | ...  | ...  | ...  | ...      | ...    | ...
```

---

## ✅ FINAL CHECKLIST - READY TO LAUNCH

- [ ] V9v5 model parameters verified
- [ ] V8 model parameters verified
- [ ] Dual strategy config reviewed
- [ ] Testnet/Paper account prepared
- [ ] Journal template printed/ready
- [ ] Logging directory created
- [ ] Daily routine documented
- [ ] Red flags understood
- [ ] Success criteria documented
- [ ] Troubleshooting guide reviewed

---

## 🚀 GO/NO-GO DECISION

**Phase 13 Paper Trading: APPROVED FOR LAUNCH**

Status: ✅ READY

Confidence: HIGH

Launch Date: [To be scheduled - as soon as possible]

Duration: 4 weeks

Expected Outcome: Validation of dual strategy in real conditions

Next Decision Point: End of Week 4

---

**Generated by:** Claude Code
**Date:** November 10, 2025
**Status:** Ready to Execute Phase 13

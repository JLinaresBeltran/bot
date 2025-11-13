# V9v5 Bullish Specialist - Test Index

**Model:** V9v5_Bullish_Specialist
**Status:** ⚠️ Needs Optimization (Currently -$31 PnL in sideways market)
**Last Updated:** 2025-11-12

---

## Test Summary Table

| Date | Test Name | Type | Result | Bullish Trades | Win Rate | PnL | Sharpe | Notes |
|------|-----------|------|--------|-----------------|----------|-----|--------|-------|
| 2025-11-12 | Phase 20A: Three-Phase Optimization | Filter + Features | ❌ REJECTED | 23 | 43.5% | -$31 | N/A | Market regime mismatch (7.9% bullish candles) |
| TBD | Phase 20B: Market Regime Decision | Strategy Selection | PENDING | TBD | TBD | TBD | TBD | Options: A) Disable, B) Reduce size, C) Redesign, D) Wait |
| TBD | Phase 21: Bull Market Validation | Backtest | PENDING | TBD | TBD | TBD | TBD | Test V9v5 in actual bull market conditions |

---

## Test Details

### Phase 20A: Three-Phase Optimization (2025-11-12)

**Objective:**
Improve V9v5 bullish model from -$31 PnL and 43.5% win rate to +$150-450 PnL and 48%+ win rate.

**Approach:**
1. **FASE 1:** Relax filters (ADX 25→20, Price >0.98×EMA200, RSI <85, Volume >0.6×MA24)
2. **FASE 2:** Add Fibonacci retracement features (5 new)
3. **FASE 3:** Add Exhaustion + Alignment detection (4 new)

**Results:**
- ❌ Zero improvement (identical to Phase 18 baseline)
- Bullish trades: 23 (expected 50+)
- Win rate: 43.5% (expected 48%+)
- PnL: -$31.08 (expected +$150-450)
- Ensemble return: 14.93% (no change)

**Root Cause:**
Market regime mismatch. ETH market was 67.6% lateral, only 7.9% bullish. Filter relaxation cannot create bullish opportunities that don't exist in market data.

**Recommendation:**
Proceed to Phase 20B strategy selection (Options A-D provided).

**Files:**
- `/tests/2025-11-12_phase_20a_optimization/config.json`
- `/tests/2025-11-12_phase_20a_optimization/results.json`
- `/tests/2025-11-12_phase_20a_optimization/conclusion.txt`

---

## Model Performance History

### Baseline (Phase 18 - H2 Entry Filter)
```
Trades:      23
Win Rate:    43.5%
Total PnL:  -$31.08
Sharpe:      N/A (too few trades)
Position:    -2.1% of ensemble PnL (net-negative)
```

### Phase 20A (Three-Phase Optimization)
```
Trades:      23 (NO CHANGE)
Win Rate:    43.5% (NO CHANGE)
Total PnL:  -$31.08 (NO CHANGE)
Sharpe:      N/A
Position:    -2.1% of ensemble PnL (NO CHANGE)
```

### Analysis
**Zero improvement despite:**
- ✅ 4 filter parameter changes (ADX, Price, RSI, Volume)
- ✅ 5 Fibonacci features added
- ✅ 4 Exhaustion + Alignment features added
- ✅ Expanded from 85 to 94 features
- ✅ Full re-training with TimeSeriesSplit

**Conclusion:** Problem is fundamental market regime mismatch, not model design.

---

## Key Insights

### What We Learned
1. **Specialization matters more than optimization:**
   - V8 (Lateral): +$822 PnL in lateral market
   - V3 (Bearish): +$702 PnL in bearish market
   - V9v5 (Bullish): -$31 PnL in bullish market (7.9% of candles)

2. **Filter relaxation has limits:**
   - Cannot create market conditions that don't exist
   - ADX > 25 defines "trending market" - if market isn't trending, relaxing to ADX > 20 won't help
   - Price > EMA200 defines "bullish bias" - if price stays below EMA200 most of time, won't help

3. **Feature engineering is secondary to market regime:**
   - 9 new features had zero impact
   - SelectKBest filtered them out as non-predictive
   - Root cause: Sparse bullish regime (7.9%) makes correlation analysis weak

### What Works
- ✅ Specialization to specific market regimes
- ✅ Simple regime detection rules (ADX, EMA200 thresholds)
- ✅ Dynamic position sizing (risk allocation)
- ✅ Multi-model ensemble (diverse approaches)

### What Doesn't Work
- ❌ Forcing models to work in unsuitable market regimes
- ❌ Assuming filter relaxation creates opportunities
- ❌ Assuming feature engineering fixes fundamental misalignment

---

## Phase 20B Recommendations

### Option A: Disable V9v5 (Simplest)
- Remove V9v5 from ensemble
- Keep V8 + V3 only
- Result: Same 14.93% return, simpler system
- Status: **RECOMMENDED** for near-term profit optimization

### Option B: Reduce Position Size
- Allocate 10% to V9v5 instead of 35%
- Keep 50% for V8, 40% for V3
- Result: Minimize negative impact
- Status: Conservative approach

### Option C: Redesign V9v5
- Make adaptive (long in uptrends, short in downtrends)
- Operate in wider market conditions
- Result: Potentially +20-25% return
- Risk: Higher complexity, needs validation

### Option D: Wait for Bull Market
- Keep V9v5 ready, deploy on bullish signals
- Trigger: ADX > 25 + Price > EMA200 for 10+ candles
- Result: Optimal for future bull markets
- Risk: May miss initial move

---

## Next Steps

1. **Review Phase 20B options** (A-D above)
2. **Select implementation strategy** for Phase 20B
3. **Test selected option** with same backtest methodology
4. **Document results** in new test folder
5. **Iterate if needed** based on results

---

## Files in This Model

- **README.md** - Model overview and specifications
- **CHANGELOG.md** - Release history and decisions
- **TEST_INDEX.md** - This file (test summary)
- **/current/** - Production model version
  - model.pkl - Trained model
  - metrics.json - Performance metrics
  - config.json - Model parameters
- **/tests/** - Test history
  - 2025-11-12_phase_20a_optimization/ - Latest test

---

**Last Updated:** 2025-11-12
**Test Count:** 1 (Phase 20A)
**Status:** Awaiting Phase 20B Direction
**Next Review:** After Phase 20B decision


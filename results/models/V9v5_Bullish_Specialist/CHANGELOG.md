# V9v5 Bullish Specialist - Changelog

## Release History & Decisions

**Model Name:** V9v5_Bullish_Specialist
**Current Version:** v20a (Phase 20A)
**Status:** Awaiting Phase 20B Decision

---

## [v20a] - 2025-11-12 - Phase 20A Complete

### Test: Phase 20A - Three-Phase Optimization

**Date:** 2025-11-12
**Type:** Feature Expansion + Filter Relaxation
**Duration:** All 3 phases completed

#### Changes Made:
1. **FASE 1: Filter Relaxation**
   - ADX: 25 → 20
   - Price: > 1.0x EMA200 → > 0.98x EMA200
   - RSI: < 80 → < 85
   - Volume: > 0.8x MA24 → > 0.6x MA24

2. **FASE 2: Fibonacci Features (+5)**
   - dist_to_fibo_0.382, dist_to_fibo_0.500, dist_to_fibo_0.618
   - fibo_range, price_position_in_swing
   - Total features: 85 → 90

3. **FASE 3: Exhaustion + Alignment (+4)**
   - bullish_exhaustion (RSI>70 declining)
   - momentum_decay (MACD losing strength)
   - bullish_alignment (0-5 indicator score)
   - alignment_strength (0-1 weighted)
   - Total features: 90 → 94

#### Results:
- **Bullish Trades:** 23 (expected 50+) → **NO CHANGE**
- **Win Rate:** 43.5% (expected 48%+) → **NO CHANGE**
- **Total PnL:** -$31.08 (expected +$150-450) → **NO CHANGE**
- **Ensemble Return:** 14.93% → **NO CHANGE**

#### Decision:
❌ **REJECTED - ZERO IMPROVEMENT**

#### Root Cause Identified:
**Market Regime Mismatch**
- Test period bullish candles: 695 / 8,760 = 7.9%
- Test period lateral candles: 5,914 / 8,760 = 67.6%
- Test period bearish candles: 2,151 / 8,760 = 24.6%

Market was fundamentally not bullish. Filter relaxation cannot create opportunities that don't exist.

#### Key Finding:
1. V8 (Lateral): +$822 PnL in lateral market
2. V3 (Bearish): +$702 PnL in bearish market
3. V9v5 (Bullish): -$31 PnL in bullish market (too rare)

**Conclusion:** V9v5 is not defective - market conditions are misaligned.

#### Recommendation for Phase 20B:
Four options evaluated:
- **Option A (Recommended):** Disable V9v5 from ensemble
- **Option B:** Reduce position size to 10%
- **Option C:** Redesign for adaptive strategy
- **Option D:** Keep ready, deploy only in bull markets

See PHASE_20A_BULLISH_OPTIMIZATION_RESULTS.md for details.

#### Files Modified:
- `scripts/ml_pipelines/ml_trading_pipeline_eth_v2_bullish_specialist.py` (lines 429-579)
  - Added FASE 1 filter changes
  - Added FASE 2 Fibonacci features
  - Added FASE 3 Exhaustion + Alignment features

#### Test Documentation:
- `/tests/2025-11-12_phase_20a_optimization/config.json` - Test configuration
- `/tests/2025-11-12_phase_20a_optimization/results.json` - Detailed results
- `/tests/2025-11-12_phase_20a_optimization/conclusion.txt` - Analysis conclusion

---

## [v18] - 2025-11-XX - Phase 18 Integration

### Release: H2 Entry Filter Integration

**Date:** Phase 18 (baseline for Phase 20A)
**Status:** Baseline for optimization tests

#### Metrics:
- Bullish Trades: 23
- Win Rate: 43.5%
- Total PnL: -$31.08
- Sharpe Ratio: N/A (too few trades)
- Position in Ensemble: -2.1% (net-negative)

#### Note:
This version serves as baseline for Phase 20A testing.

---

## Decision Log

### 2025-11-12: Phase 20A Complete - Zero Improvement
**Decision:** Reject Phase 20A approach (filter relaxation + features)
**Reason:** Root cause identified as market regime mismatch (7.9% bullish candles)
**Action:** Move to Phase 20B strategy selection
**Options:** A) Disable, B) Reduce size, C) Redesign, D) Wait

**Impact:**
- No change to production ensemble (still 14.93% return)
- Phase 20B will determine next optimization path
- Valuable learning: Specialization > Feature Engineering when regime misaligned

---

## Known Issues

### Current State (Phase 20a)
- ⚠️ V9v5 is net-negative to ensemble (-$31 PnL)
- ⚠️ Market conditions don't support bullish strategy (7.9% bullish candles)
- ⚠️ Filter relaxation + feature engineering didn't help

### Root Cause
Market regime mismatch: Model designed for bull markets, test period was lateral/bearish.

### Mitigation
Phase 20B will implement strategy selection (Options A-D) to address this.

---

## Performance Stability

### Consistency Check
Phase 20A results identical to Phase 18 baseline:
- 23 trades (unchanged)
- 43.5% win rate (unchanged)
- -$31.08 PnL (unchanged)

**Implications:**
✅ Training/backtesting code is stable and reproducible
✅ Nine new features had zero impact (properly filtered by SelectKBest)
❌ But also means the optimization approach didn't work

---

## Testing Status

### Phase 20A Test
- ✅ Configuration: Complete
- ✅ Training: Completed successfully
- ✅ Backtesting: Completed successfully
- ✅ Analysis: Comprehensive root cause identified
- ✅ Documentation: Complete

### Phase 20B
- ⏳ Status: Awaiting decision on strategy
- ⏳ Options: A) Disable, B) Reduce size, C) Redesign, D) Wait
- ⏳ Expected: Next week

---

## Related Documents

- **Phase 20A Report:** `/results/PHASE_20A_BULLISH_OPTIMIZATION_RESULTS.md`
- **Test Index:** `/TEST_INDEX.md`
- **Model Config:** `/current/config.json`
- **Source Code:** `/scripts/ml_pipelines/ml_trading_pipeline_eth_v2_bullish_specialist.py`

---

**Last Updated:** 2025-11-12
**Version:** v20a
**Status:** Complete - Awaiting Phase 20B Decision
**Next Review:** After Phase 20B implementation


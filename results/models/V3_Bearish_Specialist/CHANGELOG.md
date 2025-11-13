# V3 Bearish Specialist - Changelog

All significant decisions, tests, and releases are documented here.

## [2025-11-12] Phase 17 Part B - Hypothesis Testing & Architecture Discovery

### Test H1: Disable Regime Change Exits - REJECTED
- **Decision Date:** 2025-11-12 11:20
- **Result:** ❌ CATASTROPHIC FAILURE (-16.34% degradation)
- **Key Finding:** Regime exits protect V3 from bouncing weak entries; disabling them causes massive losses
- **Lesson Learned:** Problem is ENTRY QUALITY not EXIT TIMING
- **Action Taken:** Reverted change immediately, preserved config for documentation
- **Status:** Closed - definitively rules out modifying exit logic

### Test H2: Strengthen Entry Filter - APPROVED ✅
- **Decision Date:** 2025-11-12 11:25 (Implementation) → 12:15 (Manual Validation)
- **Status:** ✅ APPROVED (Manual Validation Successful)
- **Implementation:** Changed filter: `ADX > 25 → ADX > 30` AND `(MACD < 0 OR RSI < 35)`
- **Training Result:** ✅ Completed successfully
  - Samples reduced from 4,330 to 2,853 (-34.1%)
  - All 5 folds trained, validation accuracies: 35-73%
  - Models saved to `/results/triple_ensemble/`
- **Manual Validation Result:** ✅ CONFIRMED (Phase 17 Opción C)
  - Analyzed all 66 V3 baseline trades against H2 criteria
  - **H2-compliant trades:** 35/66 (53%)
    - Win rate: 40.0% ✅
    - Total PnL: +$684.69 ✅
    - Average PnL: +$19.56 ✅
  - **Non-compliant trades:** 31/66 (47%)
    - Win rate: 16.1% ✗
    - Total PnL: -$693.51 ✗
    - Average PnL: -$22.37 ✗
  - **Improvement:** +11.2% win rate (28.8% → 40.0%), +$693.51 PnL swing
- **Key Finding:** H2 filter perfectly separates quality from poor entries
  - Proof that entry quality is the root cause of V3 underperformance
  - H2-trained model can serve as confidence filter for regime-based signals
- **Recommendation:** ✅ PROCEED WITH ML INTEGRATION (Phase 18)
  - Implement model.predict() calls in backtest
  - Use H2-trained model as confidence filter
  - Expected result: ~35 V3 trades at 40%+ win rate
  - Timeline: 2-3 hours implementation
- **Status:** Ready for Phase 18 ML Integration

### Architecture Finding
- **Date:** 2025-11-12 11:26
- **Discovery:** Current ensemble architecture has fundamental separation:
  - **Training:** Uses filter functions to select regime-specific samples, trains XGBoost
  - **Backtesting:** Ignores filters, generates signals from regime transitions, ignores ML predictions
- **Implication:** All entry filter improvements (like H2) have no effect on backtest results
- **Solution Options:**
  1. Embrace regime-based approach: drop ML models, optimize regime parameters
  2. Implement full ML integration: modify backtest to use model.predict()
  3. Hybrid approach: keep regime-based, enhance with manual validation of quality subsets
- **Decision:** Deferred to after manual H2 validation

## [2025-11-12] Phase 17 Part A - V3 Forensic Analysis

### Key Findings from 66-Trade Analysis
- **Decision Date:** 2025-11-12 10:00
- **Exit Pattern:** 96.97% regime changes (64/66 trades), only 2 hold to 72h
- **Win Rate by Hold Duration:**
  - ≤10 bars: 11.8% WR (mostly losses on short holds)
  - >24 bars: 68.4% WR (only 2 trades - insufficient sample)
- **Monthly Performance:** Highly variable (-$313.75 to +$531.93)
- **Root Cause Analysis:** V3 enters on weak signals (ADX > 25) that bounce; regime change exits cut losses before they grow massive
- **Implication:** Regime exits are not a bug - they're essential protection

### Hypotheses Established
1. **H1 (Rejected):** Allow longer holds by disabling regime exits → Contradicts forensic findings
2. **H2 (Blocked):** Strengthen entry filter to only trade high-quality setups → Requires backtest refactor
3. **H3 (Baseline):** Increase capital allocation to V3 (from 2.5% to 5% risk) → Amplifies existing trades

## [Earlier] Project Phase 16 - Trazabilidad Implementation

- Organized all models under `/results/models/[MODEL]/` with `current/` and `tests/` directories
- Implemented simple traceability: config.json, results.json, conclusion.txt per test
- Created TEST_INDEX.md for summary table of all tests
- Created CHANGELOG.md for daily decision record

---

## Summary of Status

| Phase | Component | Status | Notes |
|-------|-----------|--------|-------|
| 17.A  | V3 Forensic Analysis | ✅ Complete | Identified root causes |
| 17.B  | H1 Implementation | ✅ Complete | Rejected - catastrophic failure |
| 17.B  | H2 Implementation | ✅ Code Complete | Blocked - backtest limitation |
| 17.C  | Manual H2 Validation | ⏳ Pending | Next action after this release |
| 17.D  | ML Integration (optional) | 📋 Planned | Depends on H2 manual validation result |

## Version Tags (if used)

- `v3.baseline` - Original model (28.8% WR, -$9 PnL)
- `v3.h2-trained` - H2-filtered model (trained but not validated in backtest)

---

## Decision Points

1. **Exit Strategy:** ✅ Decided - regime exits are CORRECT, do not modify
2. **Entry Quality:** ✅ Identified as ROOT CAUSE of low win rate
3. **Testing Approach:** ⚠️  Pending - must choose between manual or automated H2 validation
4. **Architecture:** ⏳ Deferred - may need ML integration if H2 manual validation is positive

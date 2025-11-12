# Changelog - V3_Bearish_Specialist

## 2025-11-12
- ✅ **V3.1 Optimized - APROBADO PARA PAPER TRADING PHASE 15**
  - Optimizaciones de SL/TP (reducción de parámetros agresivos)
  - Sharpe: 4.11 → 5.84 (+42.2% mejora) ⭐⭐⭐⭐
  - Win Rate: 39.1%, Profit Factor: 1.19
  - TP Hits: 7.2% (140% mejora vs V3 original 3.0%)
  - Early Exits: 83.0% (mejor balanceado)
  - Max Drawdown: -10.03% (MEJOR del portfolio)
  - Trades: ~114 per fold (~572 en 1.45 años)
  - Risk per trade: 2.5% (conservador)
  - Status: ✅ PRODUCCIÓN LISTA

### Optimizaciones V3.1
```
initial_sl_mult:    2.0 → 1.5 (reducido)
trail_mult:         1.5 → 1.2 (reducido)
lateral_tp:         1.5 → 1.2 (reducido)
moderate_tp:        2.5 → 1.8 (reducido)
strong_tp:          4.0 → 2.5 (CRÍTICO)
adx_drop_threshold: 5   → 10 (aumentado)
rsi_overbought:     20  → 35 (relajado)
```

## 2025-11-11
- ❌ **V3.2 Adaptive Risk - RECHAZADO**
  - Intento: Parámetros volatility-adaptive
  - HIGH_VOL: SL 2.0× ATR
  - NORMAL: SL 1.5× ATR
  - Resultado: DEGRADACIÓN
    - Sharpe V3.1: 5.84
    - Sharpe V3.2: 4.46 (-23.7%)
    - Fold 5: -1.61 → -3.43 (peor)
  - **LECCIÓN:** Parameterización adaptive requiere análisis más profundo
  - Conclusión: V3.1 simple > V3.2 compleja

## 2025-11-10
- ✅ **V3 Base Release - APROBADO**
  - Especialización en mercados bajistas (SHORT)
  - 86 features (V8 adaptado para patterns bearish)
  - Sharpe: 4.11 (5× vs V2 baseline)
  - Win Rate: 39.0%
  - Profit Factor: 1.18
  - Max Drawdown: -10.42%
  - Único modelo con cobertura SHORT
  - Status: ✅ APROBADO PARA ENSEMBLE

## 2025-11-09
- 📝 V3 Development Complete
  - Especialización en mercados bajistas (Price < EMA200, ADX > 25)
  - INVERTED SL/TP (SL arriba, TP abajo de entrada)
  - 88% early exits (sobrevendido, ADX drop, divergencias)
  - Risk per trade: 2.5%

## 2025-11-08
- 📋 V3 Validation Phase
  - 5-fold cross-validation
  - Market regime validation (downtrends)
  - Feature importance analysis
  - Drawdown analysis

## Contexto

V3 es especialista en mercados bajistas:
- **Fortaleza:** Mejor control de drawdown (-10.03%), único SHORT
- **Complementa:** V9v5 (bullish) + V8 (lateral)
- **Ensemble:** 25% del capital del triple strategy
- **Régimen:** Price < EMA200 AND ADX > 25 (downtrends claros)

### Lecciones Clave

1. **Especialización + Downtrends** - V3 es 5× mejor que V2 en su régimen
2. **Drawdown Control** - Mejor protección en crisis del portfolio
3. **SHORT Expertise** - Único modelo con cobertura bajista
4. **Simple > Complex** - V3.1 supera V3.2 a pesar de ser más simple
5. **Volatility-Adaptive No Garantiza Mejora** - Requiere calibración profunda

---

**Mantenido:** 12 Noviembre, 2025

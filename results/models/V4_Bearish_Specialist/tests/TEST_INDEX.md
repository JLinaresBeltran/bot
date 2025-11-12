# TEST_INDEX - V3_Bearish_Specialist

## Resumen de Pruebas

| Fecha | Test | Cambios | Sharpe | Win Rate | Resultado | Notas |
|-------|------|---------|--------|----------|-----------|-------|
| 2025-11-12 | V3.1 Optimized | SL/TP reducidos, trail_mult y adx_drop mejorados | 5.84 | 39.1% | ✅ PRODUCCIÓN | +42.2% mejora vs V3 original |
| 2025-11-11 | V3.2 Adaptive Risk | Parámetros volatility-adaptive | 4.46 | N/A | ❌ RECHAZADO | -23.7% degradación |
| 2025-11-10 | V3 Release | Modelo base bearish | 4.11 | 39.0% | ✅ APROBADO | 5x vs V2 baseline |

## Detalles

### Versión Final: V3.1 Optimized (2025-11-12)
- **Características:** 86 (V8 adaptado para patterns bearish)
- **Sharpe Ratio:** 5.84 (muy bueno)
- **Win Rate:** 39.1% (baja, pero con Profit Factor > 1)
- **Profit Factor:** 1.19 (bueno)
- **Trades Anuales:** ~114 per fold (~572 en 1.45 años)
- **Max Drawdown:** -10.03% (MEJOR control de riesgo)
- **TP Hits:** 7.2% (140% mejora vs V3 original 3.0%)
- **Early Exits:** 83.0% (mejor balanceado)
- **Risk per Trade:** 2.5% (conservador)
- **Status:** ✅ PRODUCCIÓN LISTA - APROBADO PARA PAPER TRADING PHASE 15

### Optimizaciones V3.1
```
Parámetro                    V3 Original  →  V3.1 Optimized
initial_sl_mult              2.0          →  1.5 (reducido)
trail_mult                   1.5          →  1.2 (reducido)
lateral_tp                   1.5          →  1.2 (reducido)
moderate_tp                  2.5          →  1.8 (reducido)
strong_tp                    4.0          →  2.5 (CRÍTICO)
adx_drop_threshold          5            →  10 (aumentado)
rsi_overbought              20           →  35 (relajado)
```

### SL/TP Dinámico (INVERTIDO para SHORT)
- **SL:** Entry + 1.5 × ATR (ARRIBA de entrada para SHORT)
- **TP:** Entry - (1.2-2.5) × ATR (ABAJO de entrada)
- **Trailing:** 1.5 × ATR (protege ganancias mientras cae)
- **Early Exits:** 83% de trades (sobrevendido extremo, caída ADX, divergencias)

### Mercado Target
- **Régimen:** Price < EMA200 AND ADX > 25 (downtrends claros)
- **Posiciones:** SHORT (ventas, no compras)
- **Características:** Mejor control de drawdown, protección en crisis
- **Fortaleza:** Único modelo con cobertura bajista

## Pruebas Rechazadas

### V3.2 - Adaptive Risk (2025-11-11)
- **Intento:** Parámetros volatility-adaptive
  - HIGH_VOL: SL 2.0× ATR
  - NORMAL: SL 1.5× ATR
- **Objetivo:** Mejorar Sharpe mediante adaptación
- **Resultado:** RECHAZADO
  - Sharpe V3.1: 5.84
  - Sharpe V3.2: 4.46 (-23.7% degradación)
  - Fold 5: -1.61 → -3.43 Sharpe (peor)
- **Lección:** Parameterización adaptive requiere análisis más profundo
- **Conclusión:** La V3.1 más simple es superior a V3.2 compleja

## Notas de Versión

- V3.1 es especialista en mercados bajistas (SHORT)
- El único modelo del ensemble con cobertura bearish
- El mejor control de drawdown (-10.03%) del portfolio
- Las optimizaciones de V3.1 fueron cuidadosamente calibradas
- V3.2 demostró que "simple es mejor" - no todo lo complejo es mejor

---

**Actualización:** 12 Noviembre, 2025

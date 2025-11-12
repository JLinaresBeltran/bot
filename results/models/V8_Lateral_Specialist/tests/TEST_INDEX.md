# TEST_INDEX - V8_Lateral_Specialist

## Resumen de Pruebas

| Fecha | Test | Cambios | Sharpe | Win Rate | Resultado | Notas |
|-------|------|---------|--------|----------|-----------|-------|
| 2025-11-12 | V8 Production | 87 features + Smart ADX Filter | 11.56 | 38.63% | ✅ PRODUCCIÓN | 14x vs V2 baseline |
| 2025-11-11 | V8C Balanced | Parámetros balanceados | 12.93% | 38.2% | ❌ RECHAZADO | Retorno insuficiente |
| 2025-11-10 | V8B High Win Rate | Win rate optimization | N/A | N/A | ❌ RECHAZADO | 14% retorno (no viable) |

## Detalles

### Versión Final: V8 Production (2025-11-12)
- **Características:** 87 (70 base + 12 adicionales + 5 Fibonacci)
- **Smart ADX Filter:** Bloquea entradas cuando ADX > 30 (mercados trending)
- **Sharpe Ratio:** 11.56 (excelente)
- **Win Rate:** 38.63% (baja, pero compensada por Profit Factor)
- **Profit Factor:** 1.35 (muy bueno)
- **Trades Anuales:** ~525 (alta frecuencia)
- **Max Drawdown:** -13.37%
- **Risk per Trade:** 2.5%
- **Status:** ✅ PRODUCCIÓN LISTA

### SL/TP Dinámico
- **SL:** Entry - 2.0 × ATR (fijo)
- **TP:** Entry + 1.5-4.0 × ATR (dinámico por ADX)
- **Trailing:** 1.5 × ATR (protege ganancias)
- **Early Exits:** 57% de trades (cambios de régimen, divergencias)

### Mercado Target
- **Régimen:** ADX ≤ 25 (mercados laterales/consolidación)
- **Características:** Alta frecuencia, múltiples oportunidades por día
- **Fortaleza:** Excelente en consolidaciones y laterales

## Pruebas Rechazadas

### V8C - Balanced (2025-11-11)
- **Intento:** Parámetros balanceados
- **Resultado:** 12.93% retorno (insuficiente)
- **Lección:** El modelo actual V8 es óptimo

### V8B - High Win Rate (2025-11-10)
- **Intento:** Optimización de win rate
- **Resultado:** 14% retorno (no viable)
- **Lección:** No mejorar compromiso entre win rate y Profit Factor

## Notas de Versión

- V8 es especialista en mercados laterales
- El Smart ADX Filter es crítico para evitar entradas en trends fuertes
- La alta frecuencia de trades (525/año) es fortaleza, no debilidad
- 57% early exits muestra adaptabilidad a cambios de régimen

---

**Actualización:** 12 Noviembre, 2025

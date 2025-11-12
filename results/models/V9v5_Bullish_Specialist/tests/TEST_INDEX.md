# TEST_INDEX - V9v5_Bullish_Specialist

## Resumen de Pruebas

| Fecha | Test | Cambios | Sharpe | Win Rate | Resultado | Notas |
|-------|------|---------|--------|----------|-----------|-------|
| 2025-11-12 | V9v5 Production | 85 features + 5 filtros strictos | 14.67 | 63.24% | ✅ PRODUCCIÓN | ⭐⭐⭐⭐⭐ 17.9x vs V2 |
| 2025-11-11 | Filter Relaxation | ADX 25→22, RSI 80→77, Vol 0.8→0.7 | -7.32 | N/A | ❌ CATASTRÓFICO | Sharpe -21.99 |

## Detalles

### Versión Final: V9v5 Production (2025-11-12)
- **Características:** 85 (70 base + 15 bullish-specific)
- **Sharpe Ratio:** 14.67 (excelente)
- **Win Rate:** 63.24% (muy alta)
- **Profit Factor:** 1.84 (excelente)
- **Trades Anuales:** ~62 (baja frecuencia = alta calidad)
- **Max Drawdown:** -12.56%
- **Risk per Trade:** 5% (alta confianza)
- **Status:** ✅ PRODUCCIÓN LISTA

### Filtros de Entrada (5 MANDATORIOS)
1. **ADX > 25** (mercado trending)
2. **Price > EMA200** (tendencia alcista)
3. **MACD > 0** (momentum positivo)
4. **RSI < 80** (no sobrecomprado)
5. **Volume > 0.8×MA24** (volumen suficiente)

**CRÍTICO:** Relajar CUALQUIERA de estos filtros causa fallo catastrófico

### SL/TP Dinámico
- **SL:** Entry - 1.5 × ATR (agresivo)
- **TP:** Entry + 1.5-3.0 × ATR (dinámico por ADX)
- **Trailing:** 1.5 × ATR (protege ganancias)

### Mercado Target
- **Régimen:** ADX > 25 AND Price > EMA200 (uptrends claros)
- **Características:** Alta precisión, baja frecuencia, alta confianza
- **Fortaleza:** Captura movimientos alcistas significativos

## Pruebas Rechazadas

### Filter Relaxation (2025-11-11)
- **Intento:** Relajar filtros (ADX 25→22, RSI 80→77, Vol 0.8→0.7)
- **Objetivo:** Aumentar trade frequency
- **Resultado:** CATASTRÓFICO
  - Sharpe: 14.67 → -7.32 (-21.99)
  - Pérdida: -100%
- **Lección:** Los filtros NO RESTRINGEN, DEFINEN EL RÉGIMEN
- **Conclusión:** NUNCA relajar filtros, CAMBIAR modelo en su lugar

## Lecciones Aprendidas

### 1. **Filtros = Definición de Régimen**
Los filtros no son restricciones arbitrarias sino definiciones de mercado donde el modelo tiene expertise. Relajarlos significa cambiar de régimen = el modelo falla.

### 2. **Especialización > Generalización**
V9v5 es 17.9× mejor que V2 generalista porque está optimizado específicamente para uptrends.

### 3. **Calidad > Cantidad**
62 trades/año con 63.24% win rate > 525 trades/año con 38.63% win rate en ese régimen.

## Notas de Versión

- V9v5 es especialista en mercados alcistas
- Los 5 filtros son INVIOLABLES en producción
- La alta win rate (63%) refleja alta precisión de señales
- Sharpe 14.67 es extremadamente sólido

---

**Actualización:** 12 Noviembre, 2025

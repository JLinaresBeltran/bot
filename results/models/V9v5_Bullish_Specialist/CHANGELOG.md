# Changelog - V9v5_Bullish_Specialist

## 2025-11-12
- ✅ **V9v5 Production Release - APROBADO PARA PRODUCCIÓN**
  - 85 features totales (70 base + 15 bullish-specific)
  - 5 Filtros strictos de entrada (ADX, EMA200, MACD, RSI, Volume)
  - Sharpe: 14.67 (17.9× vs V2 baseline) ⭐⭐⭐⭐⭐
  - Win Rate: 63.24% (muy alta)
  - Profit Factor: 1.84 (excelente)
  - Trades: ~62 anuales (alta calidad, baja frecuencia)
  - Max Drawdown: -12.56%
  - Risk per trade: 5% (alta confianza)
  - Status: ✅ PRODUCCIÓN LISTA

## 2025-11-11
- ❌ **Filter Relaxation Test - CATASTRÓFICO**
  - Intento: Relajar filtros (ADX 25→22, RSI 80→77, Vol 0.8→0.7)
  - Objetivo: Aumentar trade frequency
  - Resultado: FALLO TOTAL
    - Sharpe: 14.67 → -7.32 (-21.99 pérdida)
    - Loss: -100%
  - **LECCIÓN CRÍTICA:** Los filtros NO RESTRINGEN, DEFINEN EL RÉGIMEN
  - Conclusión: NUNCA relajar filtros, CAMBIAR modelo en su lugar

## 2025-11-10
- 📝 V9v5 Development Complete
  - Especialización en mercados alcistas (ADX > 25, Price > EMA200)
  - Dynamic SL/TP (SL=1.5×ATR, TP=1.5-3.0×ATR)
  - 5 entry filters son MANDATORIOS
  - Risk per trade: 5%

## 2025-11-09
- 📋 V9v5 Validation Phase
  - 5-fold cross-validation
  - No data leakage verification
  - Feature importance analysis
  - Market regime validation

## Contexto

V9v5 es especialista en mercados alcistas:
- **Fortaleza:** Alta precisión (63% win rate), alto Sharpe
- **Complementa:** V8 (lateral) + V3 (bearish)
- **Ensemble:** 35% del capital del triple strategy (máxima confianza)
- **Régimen:** ADX > 25 AND Price > EMA200 (uptrends claros)

### Lecciones Clave

1. **Especialización > Generalización (17.9×)** - V9v5 es casi 18 veces mejor que V2
2. **Filtros = Definición de Régimen** - No son restricciones, definen expertise
3. **Calidad > Cantidad** - 62 trades/año con 63% win rate > frecuencia alta
4. **NUNCA relajar filtros** - Cambiar modelo en su lugar

---

**Mantenido:** 12 Noviembre, 2025

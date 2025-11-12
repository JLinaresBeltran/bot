# V2 - ALPHA BASELINE MODEL

## 📋 Overview

**V2** es el modelo baseline original del proyecto, desarrollado con 10 "Core Alpha" features. Sirve como punto de referencia histórico para evaluar mejoras en otros modelos especializados.

```
Status:        📚 REFERENCIA HISTÓRICA
Sharpe Ratio:  0.82
Features:      10 (Core Alpha)
Model File:    ml_trading_pipeline_eth_final_v2.py
```

---

## 📊 MÉTRICAS PRINCIPALES

| Métrica | Valor | Notas |
|---------|-------|-------|
| Sharpe Ratio | 0.82 | Baseline débil |
| Features | 10 | Core Alpha seleccionadas |
| Modelo | Generalista | No especializado |
| Status | ✅ Validado | Pero superado por V5, V8, V9v5, V3 |

---

## 🎯 FEATURES - CORE ALPHA (10)

V2 usa 10 características fundamentales de análisis técnico consideradas "core alpha" en trading cuantitativo:

1. **RSI** - Relative Strength Index (momentum)
2. **MACD** - Moving Average Convergence Divergence (trend)
3. **ATR** - Average True Range (volatility)
4. **SMA/EMA** - Moving averages (trend)
5. **Bollinger Bands** - Volatility bands (extremos)
6. **Stochastic** - Oscillator (overbought/oversold)
7. **ADX** - Average Directional Index (trend strength)
8. **OBV** - On-Balance Volume (accumulation)
9. **MFI** - Money Flow Index (volume-weighted momentum)
10. **Pattern Recognition** - Candlestick patterns

---

## 🏗️ ARQUITECTURA

```
Raw Data (OHLCV)
    ↓
10 Core Alpha Features
    ↓
XGBoost Classifier
    ↓
Triple-Barrier Labels
    ↓
Predictions (UP/DOWN/FLAT)
```

---

## 📈 HALLAZGOS CLAVE

### ✅ Lo que funciona:
- Características robustas y ampliamente validadas
- Base sólida para extensión
- Computacionalmente eficiente (10 features)

### ❌ Lo que no funciona:
- **Generalista:** Sin especialización por régimen de mercado
- **Débil Sharpe:** 0.82 (comparado con 11.56 en V8, 14.67 en V9v5)
- **Sin Specialización:** 1 modelo para todos los regímenes

---

## 🔍 COMPARACIÓN vs OTROS MODELOS

```
V2 (Baseline):      0.82  |█░░░░░░░░░░░░░░░░  (Débil)
V5 (Fibonacci):     1.09  |█░░░░░░░░░░░░░░░░  (+32% vs V2)
V8 (Lateral):      11.56  |██████████░░░░░░░  (14x mejor)
V9v5 (Bullish):    14.67  |██████████░░░░░░░  (17.9x mejor)
V3 (Bearish):       4.11  |████░░░░░░░░░░░░░  (5x mejor)
```

---

## 💡 LECCIONES APRENDIDAS

### 1. **Generalización Falla**
V2 intenta ser "buen modelo para todo" resultando en rendimiento débil.

### 2. **Especialización Gana**
Crear modelos especializados por régimen de mercado (bullish, lateral, bearish) produce 14-17x mejor Sharpe.

### 3. **Core Alpha es Base, No Solución**
Las 10 features de V2 son sólidas pero no suficientes. Se necesita:
- Características especializadas por régimen
- Features adicionales (Fibonacci, VWAP, etc.)
- Dynamic SL/TP adaptativo

---

## 🚀 CÓMO V2 LLEVÓ A MEJORAS

**V2 → V5:** Agregamos features Fibonacci
- Resultado: +32% Sharpe (0.82 → 1.09)

**V5 → V7B:** Agregamos Smart ADX Filter
- Resultado: +36% Sharpe (1.09 → 1.48 estimado)

**V7B → V8:** Especializado para mercados laterales
- Resultado: 14x mejor Sharpe (11.56 vs 0.82)

**Paralelo → V9v5:** Especializado para mercados alcistas
- Resultado: 17.9x mejor Sharpe (14.67 vs 0.82)

---

## 📁 ARCHIVOS RELACIONADOS

| Archivo | Descripción |
|---------|-------------|
| `scripts/ml_pipelines/ml_trading_pipeline_eth_final_v2.py` | Código del modelo |
| `BACKTESTING_V2_BASELINE.md` | Análisis completo de V2 (docs/) |
| `results/models/V5_Fibonacci/` | Siguiente iteración |

---

## 🎓 CONCLUSIÓN

**V2 es valiosa como punto de referencia histórico**, demostrando:

✅ Cómo empezó el proyecto
✅ Base sólida pero insuficiente
✅ Importancia de la especialización
✅ Valor de features especializadas

**Para trading en producción, usar V9v5 + V8 + V3 (Triple Ensemble)**, no V2.

---

**Última actualización:** 12 de Noviembre, 2025 (Phase 15)

**Status:** 📚 Modelo de referencia histórica - Ver V8, V9v5, V3 para producción

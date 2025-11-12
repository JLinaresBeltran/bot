# V5 - FIBONACCI RETRACEMENT MODEL

## 📋 Overview

**V5** es una versión mejorada de V2 que incorpora 5 características de retracement Fibonacci. Representa un primer avance significativo en la incorporación de features especializadas, con un +32% mejora en Sharpe.

```
Status:        📚 REFERENCIA HISTÓRICA (Foundation para V8)
Sharpe Ratio:  1.09
Features:      87 total (70 base + 12 adicionales + 5 Fibonacci)
Model File:    ml_trading_pipeline_eth_final_v5_fibonacci.py
```

---

## 📊 MÉTRICAS PRINCIPALES

| Métrica | Valor |
|---------|-------|
| Sharpe Ratio | 1.09 |
| Win Rate | ~52% |
| Max Drawdown | -21.46% |
| Volatility (Std Dev) | 17.91% |
| Profit Factor | 1.54 |
| Período Backtested | 1.45 años (530 días) |
| Total Trades | 291 |
| Improvement vs V2 | +32% Sharpe |

---

## 🎯 FEATURES - FIBONACCI RETRACEMENT (5 NUEVAS)

### Características Fibonacci Agregadas:

1. **dist_to_fibo_0.382** - Distancia al nivel Fibonacci 38.2%
2. **dist_to_fibo_0.500** - Distancia al nivel Fibonacci 50%
3. **dist_to_fibo_0.618** - Distancia al nivel Fibonacci 61.8%
4. **fibo_range** - Rango entre swing high y swing low
5. **price_position_in_swing** - Posición del precio dentro del swing

### Parámetros:
- **Lookback Period:** 100 candles (para identificar swing highs/lows)
- **Fibonacci Levels:** 0.382, 0.500, 0.618 (estándares)
- **Feature Selection:** SelectKBest(k=30) - Todas las 5 Fibonacci features fueron seleccionadas

---

## 🏗️ ARQUITECTURA

```
Raw Data (OHLCV)
    ↓
70 Core Features (V2 base)
    ↓
12 Características Adicionales
    ↓
5 Features Fibonacci Retracement ⭐ NEW
    ↓
SelectKBest(k=30) Feature Selection
    ↓
XGBoost Classifier (Regularizado)
    ↓
Triple-Barrier Labels (ATR-based)
    ↓
Predictions (UP/DOWN/FLAT)
```

---

## 📈 HALLAZGOS CLAVE

### ✅ Lo que funciona:

1. **Fibonacci es Significativo:** Todas las 5 features Fibonacci fueron seleccionadas por SelectKBest
   - Validación: Consistentemente presente en múltiples folds
   - Implicación: Retracement levels tienen valor predictivo real

2. **Swing Detection Robusto:** Lookback de 100 candles efectivo
   - Captura patrones locales pero no noise
   - Equilibrio entre sensibilidad y estabilidad

3. **Mejora Incremental:** +32% Sharpe sobre V2
   - Modesto pero validado
   - Proporciona base para V8 y V9v5

### ⚠️ Limitaciones:

1. **Sin Especialización por Régimen:** Un modelo para todos los mercados
   - No diferencia mercados alcistas vs laterales vs bajistas
   - Rendimiento subóptimo en cada régimen

2. **Sharpe 1.09 aún débil:** Comparado con modelos especializados
   - V8: 11.56 (10.6x mejor)
   - V9v5: 14.67 (13.5x mejor)

---

## 🔍 COMPARACIÓN: V2 vs V5

```
                 V2        V5      Cambio    % Mejora
Sharpe:         0.82      1.09     +0.27     +32%
Win Rate:       N/A      ~52%      N/A       N/A
Features:        10       87       +77       +770%
Profit Factor:   N/A      1.54     N/A       N/A
```

**Insight:** Agregar features especializadas (Fibonacci) + más features base (V2 70 → V5 87) genera mejora de 32%, pero aún insuficiente sin especialización por régimen.

---

## 💡 IMPACTO EN DESARROLLO FUTURO

### 1. **Foundation para V8:**
- V8 toma la arquitectura de 87 features de V5
- V8 agrega especialización para mercados laterales (ADX < 25)
- Resultado: 10.6x mejor Sharpe (1.09 → 11.56)

### 2. **Patrón de Mejora Identificado:**
```
Features + Feature Engineering = Modest Improvement (32%)
                                 ↓
Features + Specialization = Dramatic Improvement (10-14x)
```

### 3. **Key Lesson:**
**Especialización > Generalización**
- V5: Mejora modesta con más features
- V8: Mejora dramática con especialización por régimen

---

## 🎯 FIBONACCI RETRACEMENT - TEORÍA

### Por qué Fibonacci funciona en mercados:

1. **Niveles de Soporte/Resistencia:** Fibonacci (38.2%, 50%, 61.8%) son puntos de interés
2. **Market Memory:** Traders mundiales usan estos niveles
3. **Self-Fulfilling Prophecy:** Si muchos traders usan Fibonacci, actúan como support/resistance reales
4. **Price Action:** En una corrección, esperar reversión en estos niveles

### Fibonacci en V5:

- **38.2%:** "Corrección Menor" - reversión probable pero débil
- **50%:** "Corrección Moderada" - nivel equilibrio perfecto
- **61.8%:** "Corrección Fuerte" - reversión muy probable

### Lookback de 100 candles:

- **Por qué 100?** Captura swings de 1-5 horas en timeframe 1m
  - 100 candles = ~1.67 horas en 1-min
  - Relevante para scalping intraday
  - Evita noise de movimientos muy cortos

---

## 📁 ARCHIVOS RELACIONADOS

| Archivo | Descripción |
|---------|-------------|
| `scripts/ml_pipelines/ml_trading_pipeline_eth_final_v5_fibonacci.py` | Código del modelo |
| `docs/PHASE5_FIBONACCI_ANALYSIS.md` | Análisis detallado de Fibonacci (docs/) |
| `results/models/V8_Lateral_Specialist/` | Versión especializada (basada en V5) |
| `results/models/V9v5_Bullish_Specialist/` | Versión especializada (basada en V5) |

---

## 🚀 CÓMO USAR V5

### Entrenar modelo:
```bash
python3 scripts/ml_pipelines/ml_trading_pipeline_eth_final_v5_fibonacci.py
```

### Características clave a monitorear:
1. **Fibonacci ratios:** ¿Qué nivel es más predictivo?
2. **Swing detection:** ¿100 candles es óptimo?
3. **Feature importance:** ¿Cuál de las 5 Fibonacci features es más importante?

---

## 📊 RECOMENDACIONES

### ✅ Para aprender sobre features especializadas:
V5 es excelente punto de partida para entender cómo agregar features especializadas.

### ❌ Para trading en producción:
Usar V9v5 (bullish) + V8 (lateral) + V3 (bearish) en su lugar.

---

## 🎓 CONCLUSIÓN

**V5 es importante en la historia de desarrollo del proyecto:**

✅ Demuestra que features especializadas ayudan
✅ Identifica que Fibonacci tiene valor predictivo real
✅ Proporciona arquitectura base para V8 y V9v5
✅ Muestra que specialización por régimen es clave

**Para producción:** Ver **V8 (Lateral Specialist)** y **V9v5 (Bullish Specialist)**.

---

**Última actualización:** 12 de Noviembre, 2025 (Phase 15)

**Status:** 📚 Modelo de referencia - Foundation para V8/V9v5 - Ver esos modelos para producción

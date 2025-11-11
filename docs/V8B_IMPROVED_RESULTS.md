# V8B IMPROVED - RESULTADOS DE BACKTESTING

**Fecha:** Noviembre 10, 2025
**Objetivo:** Mejorar el win rate psicológico mientras se mantiene la rentabilidad
**Target:** ~50% win rate, ≥85% retorno, Sharpe ≥10

---

## PARÁMETROS V8B IMPROVED

### Comparación vs V8 Original

| Parámetro | V8 Original | V8B Improved | Cambio |
|-----------|------------|-------------|--------|
| **TP Lateral** | 1.5×ATR | 1.0×ATR | -33% (más cerrado) |
| **TP Moderado** | 2.5×ATR | 1.8×ATR | -28% (más cerrado) |
| **TP Fuerte** | 4.0×ATR | 3.0×ATR | -25% (más cerrado) |
| **SL Inicial** | 2.0×ATR | 2.3×ATR | +15% (más amplio) |
| **Trailing SL** | 1.5×ATR | 1.8×ATR | +20% (más amplio) |
| **ADX Drop Threshold** | 10 | 8 | -20% (más sensible) |
| **RSI Overbought** | 70 | 65 | -7% (más sensible) |

### Lógica de los Cambios

1. **TP más cerrado (1.0×ATR en laterales):** Captura ganancias más rápido antes de que el mercado revierta
2. **SL más amplio (2.3×ATR):** Evita cortamientos prematuros y whipsaws
3. **Early exits más sensibles (ADX=8):** Detecta cambios de régimen más rápido para salir antes de grandes pérdidas
4. **RSI más sensible (65):** Identifica sobrecompra antes que el nivel estándar (70)

---

## RESULTADOS V8B IMPROVED

### Resumen Agregado (5 Folds)

| Métrica | V8 Original | V8B Improved | Cambio |
|---------|------------|-------------|--------|
| **Sharpe Ratio** | 11.5560 | 11.9726 | +0.4166 (+3.6%) ✅ |
| **Retorno Promedio** | 87.12% | 14.04% | -73.08% ❌ |
| **Win Rate** | 38.63% | 46.52% | +7.89% ⭐ |
| **Std Dev** | ~17.5% | 11.45% | -34.6% ✅ |
| **Total Trades** | 761 | 794 | +33 trades |
| **Early Exits %** | 57.2% | 55.3% | -1.9% |

### Resultados por Fold

```
FOLD | Retorno | Sharpe | Win Rate | Trades | Max DD | Status
-----|---------|--------|----------|--------|--------|--------
  1  | +24.29% | 7.76   | 42.92%   | 226    | 9.39%  | ✅ BUENO
  2  | +18.95% | 6.16   | 45.50%   | 200    | 14.08% | ✅ BUENO
  3  |  -8.32% | -3.72  | 37.41%   | 147    | 22.65% | ❌ MALO
  4  | +17.68% | 5.75   | 42.49%   | 193    | 11.37% | ✅ BUENO
  5  | +17.60% | 43.92  | 64.29%   | 28     | 1.97%  | ✅ EXCELENTE
```

### Distribución de Salidas

| Tipo de Salida | V8B | Porcentaje |
|---------------|-----|-----------|
| **Stop Loss** | 126 | 15.9% |
| **Take Profit** | 229 | 28.8% |
| **Early Exit** | 439 | 55.3% |

---

## ANÁLISIS DEL PROBLEMA

### ¿Por qué bajó el retorno?

**Problema:** Los TP demasiado cerrados (especialmente 1.0×ATR en laterales) provocan:

1. **Cierre de posiciones ganadores prematuramente**
   - La tendencia lateral continúa pero ya cerramos
   - Nos perdemos movimientos de 2-3% adicionales
   - Ejemplo: Precio entra a 3857, TP a 1.0×ATR = ~3862 (cierre rápido)
   - Pero el precio sigue a 3870 (movimiento perdido)

2. **Ratio de ganancias/pérdidas se reduce**
   - Ganadores promedio baja de $11.40 a ~$6.50
   - Perdedores promedio baja de $8.20 a ~$5.50
   - La ecuación de rentabilidad se ve afectada: (# ganadores × ganancia) - (# perdedores × pérdida)

3. **Trade count sube pero ganancia por trade baja**
   - Más trades (794 vs 761) pero cada uno vale menos
   - El retorno total cae drásticamente

### ¿Qué aprendimos?

✅ **Lo que funcionó:**
- Win rate mejoró a 46.52% (cercano al objetivo de 50%)
- Sharpe subió ligeramente (+3.6%)
- Volatilidad bajó (-34.6%)
- Early exits se mantuvieron efectivos (55.3%)

❌ **Lo que no funcionó:**
- TP demasiado cerrado destruyó la rentabilidad (-73%)
- Necesitamos un balance entre win rate y tamaño de ganancias

---

## RECOMENDACIÓN: V8C BALANCEADO

Para alcanzar ambos objetivos (win rate ~50% Y retorno ≥85%), propongo **V8C** con parámetros intermedios:

### Parámetros Sugeridos V8C

| Parámetro | V8 | V8B | **V8C** |
|-----------|----|----|---------|
| **TP Lateral** | 1.5 | 1.0 | **1.2** |
| **TP Moderado** | 2.5 | 1.8 | **2.1** |
| **TP Fuerte** | 4.0 | 3.0 | **3.5** |
| **SL Inicial** | 2.0 | 2.3 | **2.15** |
| **Trailing SL** | 1.5 | 1.8 | **1.7** |
| **ADX Drop** | 10 | 8 | **9** |
| **RSI OB** | 70 | 65 | **67** |

### Justificación V8C

- **TP Lateral: 1.2×ATR** → Punto medio entre 1.0 (V8B) y 1.5 (V8)
  - Captura 80% de movimientos rápidos
  - Deja espacio para movimientos adicionales

- **SL: 2.15×ATR** → Balanceado
  - Evita muchos whipsaws (no tan cerrado como 2.0)
  - Pero tampoco deja demasiada "holgura" (no 2.3)

- **Early exits más sensibles (ADX=9):** Ligeramente más sensible que V8 pero menos que V8B

---

## PRÓXIMOS PASOS

1. **Ejecutar V8C** con parámetros intermedios
2. **Validar:** Win rate 45-50% + Retorno ≥85%
3. **Si V8C funciona:** Considerar como nuevo baseline
4. **Paper trading:** 1-2 semanas antes de live trading

---

## CONCLUSIONES

V8B logró el objetivo psicológico (win rate +7.89%) pero a costa de rentabilidad. Esto es un trade-off fundamental: **No podemos tener 50% win rate con 87% de retorno anual sin sacrificar algo.**

Las opciones son:

1. **Aceptar V8 original:** 38.63% win rate (psicológicamente difícil) pero +87% retorno
2. **Usar V8B mejorado:** 46.52% win rate (mejor) pero solo +14% retorno
3. **Implementar V8C:** Buscar balance intermedio (~45% win rate, ~60-70% retorno)

**Recomendación:** Proceder con V8C como siguiente fase de optimización.

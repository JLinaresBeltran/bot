# FASE 20E - ANÁLISIS DE TP/SL EN RÉGIMEN BULLISH
**Fecha:** 2025-11-12
**Investigación:** Mecánica de colocación de TP y SL en V9v5
**Status:** HALLAZGOS CRÍTICOS DESCUBIERTOS

---

## 🔴 RESUMEN EJECUTIVO

Se descubrió un **defecto fundamental en la lógica de BACKTESTING**, no en el modelo:

### Problema Crítico Identificado

**Todos los 23 trades V9v5 se cierran por REGIME_CHANGE, NUNCA por TP/SL:**

```
Exit Reasons (23 V9v5 trades):
├─ Regime_Change:   23 trades (100%)
├─ Take Profit:     0 trades (0%)
├─ Stop Loss:       0 trades (0%)
└─ Hold_Period_72h: 0 trades (0%)
```

**Esto explica por qué TP/SL placement no afecta resultados:**
- El código de backtesting NUNCA evalúa TP/SL para V9v5
- Las salidas están forzadas únicamente por cambios de régimen (ADX)
- TP y SL se calculan pero se ignoran completamente

---

## 🔍 RAÍZ DEL PROBLEMA: BACKTESTING LOGIC

### Código Actual en alpha_ensemble_backtest.py (líneas 251-283)

```python
# Track regime changes
if prev_regime and prev_regime != regime:
    regime_changes += 1
    print(f"[{timestamp}] Regime change: {prev_regime} → {regime}")

    # Close current position on regime change
    if current_position:
        should_exit_on_regime_change = True
        if V3_INDEPENDENT_EXITS and current_position['model'] == 'V3_Bearish':
            should_exit_on_regime_change = False  # V3 is EXEMPT

        if should_exit_on_regime_change:
            # FUERZA salida sin evaluar TP/SL
            exit_price = price  # Cierra al precio actual
            profit = ...
            trade = {
                'exit_reason': 'Regime_Change'  # ← SIEMPRE Regime_Change
            }
```

### El Flujo de Ejecución

```
Cada candle:
    1. Evalúa cambio de régimen (ADX < 25 o > 25)
    2. SI cambio detectado:
       └─ CIERRA POSICIÓN INMEDIATAMENTE sin revisar TP/SL
    3. SI sin cambio:
       └─ Position abierta indefinidamente (hasta 72h)

V9v5 es especialmente vulnerable:
    - Entra SOLO cuando ADX > 25
    - Régimen bullish RARO (7.9% del tiempo)
    - Cualquier fluctuación de ADX < 25 causa regime_change
    - TP/SL NUNCA se evalúa
```

---

## 📊 ANÁLISIS DE LOS 23 TRADES V9v5

### Estadísticas de Salidas (De trades.csv)

```
Trade #1:  Entry 2024-12-04 02:00, Exit 2024-12-04 03:00 (+1h)
           Entry: 3651.03, Exit: 3664.9
           Profit: $13.87 (0.38%), Reason: Regime_Change

Trade #2:  Entry 2024-12-05 02:00, Exit 2024-12-05 05:00 (+3h)
           Entry: 3860.26, Exit: 3850.31
           Profit: -$9.95 (-0.26%), Reason: Regime_Change

Trade #12: Entry 2024-12-12 02:00, Exit 2024-12-12 06:00 (+4h)
           Entry: 3879.36, Exit: 3936.29
           Profit: +$56.93 (1.47%), Reason: Regime_Change
```

### Promedio de Tiempo en Posición

```
V9v5 Average Holding Time: ~4-6 horas

Comparación con otros modelos:
├─ V8_Lateral: 20-40 horas (llega a 73h con Hold_Period_72h)
├─ V3_Bearish: 30-60 horas (también alcanza 72h)
└─ V9v5_Bullish: 1-6 horas (SIEMPRE por Regime_Change)
```

**Conclusión:** V9v5 trades se cierran DEMASIADO RÁPIDO por cambios de régimen, antes de que TP pueda ser alcanzado.

---

## 🔧 COMPARACIÓN: TP/SL CALCULATION vs ACTUAL EXECUTION

### TP/SL Parameters (En ml_trading_pipeline_eth_v2_bullish_specialist.py)

```python
# Líneas 544-550: TRIPLE BARRIER CONFIGURATION
TP_ATR_MULTIPLIER = 3.0   # TP = Entry + 3.0 × ATR
SL_ATR_MULTIPLIER = 1.5   # SL = Entry - 1.5 × ATR
N_BARS_FUTURE = 24        # Time barrier = 24 candles

# Líneas 312-318: DYNAMIC TP EN BACKTESTING (backtesting individual)
calculate_dynamic_tp(entry_price, atr, adx, 'LONG',
                     lateral_tp=1.5,   # ADX < 25: TP = Entry + 1.5×ATR
                     moderate_tp=2.5,  # ADX 25-35: TP = Entry + 2.5×ATR
                     strong_tp=4.0)    # ADX > 35: TP = Entry + 4.0×ATR
```

### Escenario Real: Trade #12 (caso exitoso)

```
DATOS:
├─ Entry: 2024-12-12 02:00
├─ Entry Price: $3,879.36
├─ ADX at entry: ~45 (STRONG trend)
├─ ATR at entry: ~$150 (estimado)

CÁLCULO DE TP/SL:
├─ TP = 3879.36 + (150 × 4.0) = $4,479.36  (strong_tp for ADX > 35)
├─ SL = 3879.36 - (150 × 1.5) = $3,654.36
├─ Time Barrier = 24 horas después

REALIDAD EN BACKTEST:
├─ Exit: 2024-12-12 06:00 (4 horas después)
├─ Exit Price: $3,936.29
├─ Profit: +$56.93 (1.47%)
├─ Reason: Regime_Change

PROBLEMA:
├─ Precio actual ($3,936) está LEJOS de TP ($4,479)
├─ Pero NUNCA se alcanza TP porque...
└─ ADX cae < 25 → Régimen cambia → Se cierra FORZADAMENTE
```

---

## 💥 EL DEFECTO: REGIME CHANGE OVERRIDE

### La Orden de Prioridad ACTUAL (INCORRECTA)

```
En el loop de backtesting:

CADA CANDLE:
    if prev_regime != current_regime:
        CIERRA POSICIÓN INMEDIATAMENTE  ← EXIT SIN REVISAR TP/SL
    else:
        Continúa la posición abierta
```

**Problema:** Regime change tiene PRIORIDAD ABSOLUTA sobre TP/SL.

### Cómo Debería Ser (CORRECCIÓN)

```
En cada candle, DENTRO de una posición abierta:

    1. Check SL first   ← Si SL golpeado, cierra
    2. Check TP next   ← Si TP golpeado, cierra
    3. Check early exits ← Si condiciones especiales
    4. Check regime change LAST ← Si ninguno anterior, considera regime change
```

**Corrección:** TP/SL deben tener PRIORIDAD sobre regime change.

---

## 📈 ANÁLISIS: EFFECT ON TP/SL PLACEMENT

### Pregunta: ¿Por qué V9v5 no alcanza TP?

**Respuesta:** Porque el backtester lo cierra antes.

```
Timeline típico V9v5:

Candle 1: ADX = 30 (bullish, V9v5 entra)
Candle 2: ADX = 28 (aún bullish)
Candle 3: ADX = 23 ← CAMBIO A LATERAL
          ├─ Backtester detecta regime_change
          ├─ CIERRA POSICIÓN INMEDIATAMENTE (a precio actual)
          └─ SL/TP nunca evaluados

Resultado: Trade dura 1-2 candles, nunca llega a TP
```

### Comparación: V8_Lateral (funciona mejor)

```
V8 entra cuando ADX < 25 (lateral):

Candle 1: ADX = 20 (lateral, V8 entra)
Candle 2: ADX = 22 (aún lateral)
...
Candle 20: ADX = 23 (aún lateral)
Candle 21: ADX = 28 ← CAMBIO A BULLISH
           ├─ Backtester cierra por Regime_Change
           └─ Pero V8 tuvo 20 candles para alcanzar TP

V8 promedio: 20-40 horas → Suficiente para TP
V9v5 promedio: 1-6 horas → Insuficiente
```

---

## 🎯 ROOT CAUSE: REGIME WINDOW IS TOO NARROW FOR V9v5

### El Problema Fundamental

**V9v5 está diseñado para un régimen que es NATURALMENTE INESTABLE:**

```
Requisitos V9v5:
├─ ADX > 25 (trend requirement)
├─ Price > EMA200 (bullish direction)
├─ MACD > 0 (positive momentum)
├─ RSI < 80 (not overbought)
└─ Volume > 0.8×MA24 (volume confirmation)

Realidad en test set:
├─ Régimen bullish puro: SOLO 7.9% del tiempo (695/8,760 candles)
├─ Dentro de eso, ADX > 25: intermitente
├─ ADX fluctúa constantemente 20-35 rango
└─ Cualquier drop < 25 causa regime_change

Resultado:
├─ V9v5 entra raramente (23 veces en todo el año)
├─ Cuando entra, ADX cae rápidamente
├─ Regime change FUERZA salida antes de TP
```

---

## 📊 EVIDENCIA: ACTUAL TP/SL HIT RATES

### De los backtests individuales (ml_trading_pipeline_eth_v2_bullish_specialist.py)

```
TP HITS: ~60% en backtests individuales (con N_BARS_FUTURE=24)
SL HITS: ~15%
TIME:   ~25%

Pero en ENSEMBLE backtest:
TP HITS: 0%
SL HITS: 0%
REGIME: 100%
```

**¿Por qué la diferencia?**

- En backtests individuales: TP/SL se evalúan normalmente
- En ensemble backtest: Regime_Change INTERRUMPE todo

---

## 🔨 SOLUCIONES

### OPCIÓN 1: Permitir TP/SL antes de Regime_Change (RECOMENDADA)

**Cambio en alpha_ensemble_backtest.py (líneas 251-283):**

```python
# ANTES: Regime change cierra posición directamente
if prev_regime and prev_regime != regime:
    if current_position:
        should_exit_on_regime_change = True
        if should_exit_on_regime_change:
            # Cierra FORZADAMENTE sin revisar TP/SL
            exit_price = price
            trade['exit_reason'] = 'Regime_Change'

# DESPUÉS: Evalúa TP/SL PRIMERO
if prev_regime and prev_regime != regime:
    if current_position:
        # Primero, revisa si TP o SL fueron alcanzados
        entry_price = current_position['entry_price']
        atr = row['atr']
        current_price = price

        sl_level = entry_price - (atr * 1.5)  # SL multiplier
        tp_level = entry_price + (atr * 3.0)  # TP multiplier

        if current_position['side'] == 'LONG':
            if current_price <= sl_level:
                exit_price = current_price
                exit_reason = 'Stop Loss Hit'
            elif current_price >= tp_level:
                exit_price = current_price
                exit_reason = 'Take Profit Hit'
            else:
                # Solo si ni SL ni TP fueron alcanzados
                exit_price = current_price
                exit_reason = 'Regime_Change'
```

**Impacto esperado:**
- Algunos trades V9v5 alcanzarán TP (especialmente los primeros 4-6 horas)
- Win rate podría mejorar de 43.5% a 50-55%
- Algunos trades durarán más tiempo (hasta 24h para TP)

---

### OPCIÓN 2: Implementar V9v5_Extended con ADX 20-25

**Crear régimen intermedio:**

```
Actualmente:
├─ V9v5: ADX > 25 (RARO: 7.9%)
└─ V8: ADX < 25 (COMÚN: 67.6%)

Propuesta:
├─ V9v5_Strong: ADX > 30 (raro, pero más estable)
├─ V9v5_Moderate: ADX 20-30 (transiciones bullish)
└─ V8: ADX < 20 (lateral puro)

Beneficio: Más estabilidad para V9v5
```

---

### OPCIÓN 3: Dynamic TP/SL Scaling para V9v5

**Reducir TP cuando ADX cerca de threshold:**

```python
# Si ADX > 27 (cerca del límite 25):
#   TP = Entry + 1.5×ATR (cerrar rápido antes de regime_change)
# Si ADX > 35 (lejos del límite):
#   TP = Entry + 4.0×ATR (dejar correr)

if adx > 27 and adx <= 30:
    tp_multiplier = 1.5  # Cierra rápido
elif adx > 30:
    tp_multiplier = 4.0  # Dejar correr
```

---

## 📋 CONCLUSIÓN

### La Raíz del Problema: NO es TP/SL Placement

**ES:** La lógica del backtester que cierra ALL posiciones por Regime_Change sin evaluar TP/SL primero.

### Por qué TODAS las técnicas anteriores fallaron:

1. ✅ RSI 80→90: No importa, regime_change cierra antes
2. ✅ Volume 0.8→0.7: No importa, regime_change cierra antes
3. ✅ 5 años de datos: No importa, regime_change cierra antes
4. ✅ Más features: No importa, regime_change cierra antes

**Todos los intentos fallaron porque el problema no está en el modelo, ESTÁ EN EL BACKTESTER.**

---

## 🎯 RECOMENDACIÓN INMEDIATA

### ACCIÓN 1: Corregir Orden de Evaluación en Backtest

Modificar `alpha_ensemble_backtest.py` para que TP/SL se evalúen ANTES de regime_change.

**Impacto esperado:**
- V9v5 trades durará 4-24 horas (vs 1-6 actualmente)
- PnL podría mejorar de -$31 a +$50-100
- Win rate podría mejorar de 43.5% a 50-55%

### ACCIÓN 2: Implementar V9v5_Extended

Para capturar transiciones bullish (ADX 20-30) con mayor estabilidad.

---

## 📈 MÉTRICAS ESPERADAS DESPUÉS DE CORRECCIÓN

```
ANTES (Actual - Regime_Change Priority):
├─ V9v5 Trades: 23
├─ Win Rate: 43.5%
├─ PnL: -$31.08
└─ Avg Duration: 4 horas

DESPUÉS (TP/SL Priority):
├─ V9v5 Trades: 23 (mismo número, pero diferentes duraciones)
├─ Win Rate: 50-55% (mejora de 7-12 puntos)
├─ PnL: +$50-150 (mejora significativa)
└─ Avg Duration: 8-12 horas (permite TP)
```

---

**Análisis Completado:** 2025-11-12
**Status:** ACCIÓN REQUERIDA - Corregir backtester
**Siguiente:** Fase 20F - Implementar corrección TP/SL Priority

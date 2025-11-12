# V4 Bearish Specialist - Quick Reference

## 🎯 En Una Línea

**Especialista en SHORT en mercados bajistas con Sharpe 4.11, entrada Price < EMA200 + ADX > 25**

---

## ⚡ Números Clave

```
Sharpe:          4.11 (positivo, especializado en bajistas)
Retorno:         4.75% por ciclo de 5 folds
Win Rate:        39% (bajo, compensado con ratio riesgo/ganancia)
Profit Factor:   1.18 (ganancia > pérdida)
Max Drawdown:    -10.42% (controlado)
Volatilidad:     6.03% (baja, predecible)
Trades/Ciclo:    561 (112 por fold)
Early Exits:     88% (conservador)
```

---

## 🔑 Entrada / Salida

### Condición de Entrada

```python
IF (Price < EMA200) AND (ADX > 25):
    ENTER_SHORT()
ELSE:
    BLOCK_ENTRY()
```

**En Español:**
- El precio está cotizando **por debajo** de su promedio móvil de 200 períodos
- **Y** hay una tendencia clara (ADX > 25)
- **Resultado:** SHORT SIGNAL ✅

### Condiciones de Salida

| Condición | Trigger | Acción |
|-----------|---------|--------|
| **TP Dinámico** | Precio cae a Entry - (ATR × multiplicador) | Take Profit |
| **SL Inicial** | Precio sube a Entry + (2.0 × ATR) | Stop Loss |
| **SL Trailing** | Precio sube a current_price + (1.5 × ATR) | Protect Gains |
| **Early Exit** | RSI < 20 OR ADX cae > 5 OR Fibo + Divergencia | Anticipate Reversal |

---

## 📐 Sistema de SL/TP

### Fórmulas Exáctas

```
Entry Price = Precio de entrada del SHORT

STOP LOSS:
  Initial:  Entry + (ATR × 2.0)
  Trailing: current_price + (ATR × 1.5)   [nunca baja]

TAKE PROFIT (dinámico por ADX):
  Si ADX < 25:       Entry - (ATR × 1.5)
  Si 25 ≤ ADX < 35:  Entry - (ATR × 2.5)
  Si ADX ≥ 35:       Entry - (ATR × 4.0)
```

### Ejemplo Real

```
Precio entrada SHORT:  $2,000
ATR actual:            $50

STOP LOSS:
  Initial:  $2,000 + (50 × 2.0) = $2,100
  Trailing: Se ajusta cada candle hacia arriba si precio baja
            (nunca baja)

TAKE PROFIT (si ADX = 30):
  TP = $2,000 - (50 × 2.5) = $1,875

SALIDA SI:
  - Precio alcanza $1,875 → TP HIT (ganancia)
  - Precio alcanza $2,100 → SL HIT (pérdida)
  - RSI < 20 + ADX > 30 → EARLY EXIT (protección)
```

---

## 🎛️ Parámetros Ajustables

```python
# RÉGIMEN (Lo que define si entra V3)
PRICE_BELOW_EMA200 = True          # Must have
ADX_THRESHOLD_MIN = 25             # Must be > this
ADX_THRESHOLD_MAX = 50             # Optional: block if > this

# RIESGO (Cuánto está en juego)
RISK_PER_TRADE = 2.5%              # % de capital en riesgo
MAX_SIMULTANEOUS = 3               # Máximo 3 SHORTs abiertos

# STOP LOSS & TAKE PROFIT
INITIAL_SL_MULT = 2.0              # 2 × ATR inicial
TRAIL_MULT = 1.5                   # 1.5 × ATR trailing
LATERAL_TP = 1.5                   # TP en ADX < 25
MODERATE_TP = 2.5                  # TP en 25 ≤ ADX < 35
STRONG_TP = 4.0                    # TP en ADX ≥ 35

# SALIDAS ANTICIPADAS
RSI_OVERSOLD_THRESHOLD = 20        # Si RSI < 20 + trend fuerte
ADX_DROP_THRESHOLD = 5             # Si ADX cae 5+ puntos
```

---

## 🧩 Integración Alpha Strategy

```
┌─ Obtener precio, EMA200, ADX, MACD, RSI actuales
│
├─ IF Price > EMA200 AND ADX > 25 AND MACD > 0:
│   USE V9v5 (Bullish) - 35% capital, 5% risk
│
├─ ELIF Price < EMA200 AND ADX > 25:
│   USE V3 (Bearish) - 25% capital, 2.5% risk  ← AQUI
│
└─ ELSE:
    USE V8 (Lateral) - 40% capital, 2.5% risk
```

---

## 📊 Cómo Interpretar Resultados

### Fold Excelente
```
Sharpe > 10 + Return > 8% + DD < 7%
⭐⭐⭐⭐⭐ Modelo está dominando su régimen
```

### Fold Bueno
```
Sharpe 3-10 + Return 3-8% + DD 7-12%
⭐⭐⭐ Rendimiento esperado, especializado
```

### Fold Problemático
```
Sharpe < -1 + Return < -2% + DD > 12%
⚠️ Investigar: ¿hubo reversión bajista? ¿volatilidad extrema?
```

---

## 🆚 V3 vs V8 - Quién Ganar

| Escenario | Ganador | Razón |
|-----------|--------|-------|
| Precio > EMA200, ADX creciente | **V9v5** | Tendencia alcista |
| 15 min consolidación, ADX < 25 | **V8** | Lateral = volumen alto |
| Precio < EMA200, ADX > 25 | **V3** | Bajista claro, vender |
| Volatilidad extrema, panic | **V3** | Mejor MM, menor DD |

---

## ⚙️ Execution en Producción

### Ejecución Manual

```bash
# Entrenar modelo con últimos datos
source venv/bin/activate
python3 scripts/ml_pipelines/ml_trading_pipeline_eth_v3_bearish_dynamic.py

# Analizar resultados (últimas líneas)
# ... Sharpe: 4.11 | Return: 4.75% | Max DD: -10.42%
```

### Señal para Trading

```python
# En tu sistema de trading:

# 1. Calcular Price, EMA200, ADX, ATR
# 2. Verificar: price < ema200 AND adx > 25
# 3. Si sí:
#    - Get V3 model prediction
#    - IF prediction == 1:
#      - Create SHORT limit order
#      - Set SL = entry + (atr × 2.0)
#      - Set TP = entry - (atr × tp_mult)
#    - Track trade
```

---

## 🚨 Warnings y Protecciones

```
❌ NO USAR V3 SI:
   - Price > EMA200 (bullish, usar V9v5)
   - ADX < 15 (sin tendencia clara)
   - RSI < 10 (oversold extremo, rebote inminente)
   - Volatilidad > 50% (pánico, esperar)

✅ USAR V3 SI:
   - Price < EMA200 AND ADX 25-45 (tendencia bajista clara)
   - RSI 30-50 (no extremo, hay movimiento)
   - Múltiples activos bajando (correlación negativa)
```

---

## 📈 Casos de Uso Típicos

### Caso 1: Mercado Bajista Claro

```
Escenario: BTC cae de $100k → $85k en 3 días
           Price < EMA200, ADX 35, MACD < 0

Acción: USAR V3 AGRESIVAMENTE
        Risk: 2.5-5% por trade (alta confianza)
        Esperado: Sharpe > 10 (especialista)

Resultado esperado: Atrapar el movimiento bajista
```

### Caso 2: Rebote en Tendencia Bajista

```
Escenario: BTC en bajista, pero rebota 5% de golpe
           Price sigue < EMA200, pero RSI > 50

Acción: USAR V3 CON EARLY EXITS ACTIVADOS
        Risk: 1.5% por trade (cuidado, rebote)
        Esperado: Sharpe 2-5 (defensive, protección)

Resultado esperado: Proteger capital en reversiones
```

### Caso 3: Transición Bajista → Alcista

```
Escenario: BTC empieza a subir, Price cruza EMA200
           ADX 25 pero cambiando de signo

Acción: CAMBIAR A V9v5 O V8 (Exit V3)
        Risk: Mover a modelo alcista

Resultado esperado: Seguimiento de nueva tendencia
```

---

## 🔬 Debug y Troubleshooting

### El modelo genera pocas señales

```
Síntoma: < 10 trades por fold
Causa probable: Mercado en fase alcista (Price > EMA200 casi siempre)

Soluciones:
  1. Reducir ADX threshold (25 → 20)
  2. Relajar EMA200 (< EMA200 → < EMA200 × 1.02)
  3. Combinar con V8 para capturar más volumen
```

### Muchos SL hits, pocos TP hits

```
Síntoma: SL 15% | TP 2% | Early 83%
Causa probable: TP muy lejano, SL muy cercano

Soluciones:
  1. Reduce INITIAL_SL_MULT (2.0 → 1.5)
  2. Reduce TP multipliers (Strong: 4.0 → 2.5)
  3. Aumentar MAX_POSITIONS para diversificar
```

### Volatilidad muy alta en algunos folds

```
Síntoma: Fold 5: Sharpe 2.6 | DD -16.14%
Causa probable: Período de volatilidad extrema en dataset

Soluciones:
  1. Usar volatility-adjusted position sizing
  2. Reducir RISK_PER_TRADE (2.5% → 1.5%)
  3. Tight SL en períodos volátiles
```

---

## 📚 Referencias

- Full Model Docs: `docs/PHASE_14_V3_BEARISH_SPECIALIST.md`
- V8 (Lateral):   `docs/BACKTESTING_INDIVIDUAL_MODELS.md`
- V9v5 (Bullish): `docs/BACKTESTING_INDIVIDUAL_MODELS.md`
- Dual Integration: `docs/PHASE_13_FINAL_CONFIGURATION.md`

---

**Última actualización:** 2025-11-11
**Versión:** V3 (Bearish Specialist)
**Status:** ✅ Production Ready

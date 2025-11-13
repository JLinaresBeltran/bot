# V8_LATERAL - INDICADORES QUICK REFERENCE

---

## 🎯 LOS 15 INDICADORES PRINCIPALES

```
V8 usa 87 indicadores totales, pero aquí están los PRINCIPALES:

MOMENTUM (Dirección):
├─ EMA9, EMA21, EMA50, EMA200
├─ MACD (línea + histograma)
├─ RSI (0-100)
└─ Estocástico (K%, D%)

VOLATILIDAD (Amplitud):
├─ ATR (Average True Range)
├─ Bollinger Bands (Upper, Middle, Lower)
└─ Desviación estándar

TENDENCIA (Fuerza):
├─ ADX (0-100, >25=trending)
├─ Plus DI / Minus DI
└─ EMA Separation

VOLUMEN (Confirmación):
├─ Buying Pressure
├─ Selling Pressure
├─ Volumen MA24
└─ Money Flow Index (MFI)

PATRONES (Setup):
├─ Soporte y Resistencia
├─ Fibonacci Retracement (38.2%, 50%, 61.8%)
├─ Patrones de Velas
└─ Double Top/Bottom

ESPECIALES:
├─ Exhaustion Detection
├─ Multi-indicator Alignment
└─ Funding Rate (Futures)
```

---

## 📊 CÓMO FUNCIONAN JUNTOS

### PARA LONG (Bullish) - V8 ACTUAL:

```
✅ SEÑAL POSITIVA si:
├─ EMA9 > EMA21 > EMA50 > EMA200 (alineadas alcistas)
├─ MACD > 0 e histograma positivo
├─ RSI entre 40-70 (bullish pero no extremo)
├─ ADX > 25 (tendencia fuerte)
├─ Volumen > MA24 (confirmación)
└─ Precio está cerca de Soporte (buen punto de entrada)

❌ SEÑAL NEGATIVA si:
├─ EMA50 < EMA200 (tendencia bajista)
├─ MACD < 0 (momentum negativo)
├─ RSI > 80 o < 20 (extremo, reversión probable)
├─ ADX > 30 (demasiado trending, especulative)
└─ Bullish Alignment < 2 (pocas confirmaciones)
```

### PARA SHORT (Bearish) - LO QUE NECESITAMOS CREAR:

```
✅ SEÑAL POSITIVA si:
├─ EMA9 < EMA21 < EMA50 < EMA200 (alineadas bajistas)
├─ MACD < 0 e histograma negativo
├─ RSI entre 30-60 (bearish pero no extremo)
├─ ADX > 25 (tendencia fuerte)
├─ Volumen > MA24 (confirmación)
└─ Precio está cerca de Resistencia (buen punto de entrada SHORT)

❌ SEÑAL NEGATIVA si:
├─ EMA50 > EMA200 (tendencia alcista)
├─ MACD > 0 (momentum positivo)
├─ RSI < 20 o > 80 (extremo, reversión probable)
├─ ADX > 30 (demasiado trending)
└─ Bullish Alignment > 3 (muchas señales alcistas)
```

---

## 🔄 CAMBIOS NECESARIOS PARA V8_BEARISH

### PASO 1: Invertir Indicadores Direccionales

```python
# ANTES (V8_LATERAL - LONG):
if (ema_9 > ema_21 and ema_21 > ema_50 and ema_50 > ema_200):
    signal = BUY

# DESPUÉS (V8_BEARISH - SHORT):
if (ema_9 < ema_21 and ema_21 < ema_50 and ema_50 < ema_200):
    signal = SELL
```

### PASO 2: Invertir MACD

```python
# ANTES:
if macd > 0:
    signal = BUY

# DESPUÉS:
if macd < 0:
    signal = SELL
```

### PASO 3: Invertir RSI

```python
# ANTES (bullish zone):
if 40 < rsi < 70:
    signal = BUY

# DESPUÉS (bearish zone):
if 30 < rsi < 60:
    signal = SELL
```

### PASO 4: Invertir Bullish Alignment

```python
# ANTES: Contar señales bullish
bullish_count = (ema9 > ema21) + (ema50 > ema200) + (macd > 0) + (rsi > 50)

# DESPUÉS: Contar señales BEARISH
bearish_count = (ema9 < ema21) + (ema50 < ema200) + (macd < 0) + (rsi < 50)
```

### PASO 5: Invertir Presión de Volumen

```python
# ANTES: Buying Pressure importante
# DESPUÉS: Selling Pressure importante

if selling_pressure > buying_pressure:
    signal = SELL (fuerte)
```

### PASO 6: Fibonacci para SHORT

```python
# ANTES: Soporte y Resistance "normal"
# DESPUÉS: Fibonacci apunta a RESISTENCIA (no soporte)

# Buscar SHORT cuando precio está cerca de Fibonacci 61.8% (resistencia)
```

---

## 📈 MÉTRICAS QUE DEFINIRÁN ÉXITO V8_BEARISH

```
Esperado (basado en V3_Bearish actual):
├─ Sharpe: 0.95
├─ Win Rate: 40%+
├─ Trades: ~100 por año
└─ PnL: $450-500

Objetivo mejorado:
├─ Sharpe: 1.2+ (mejor que V3)
├─ Win Rate: 45%+
├─ Trades: ~150 por año (más que V3)
└─ PnL: $600-700 (mejor que V3)
```

---

## ⚙️ INDICADORES QUE NO NECESITAN CAMBIAR

```
Estos funcionan igual en LONG y SHORT:

✅ ADX (mide fuerza de tendencia, igual)
✅ ATR (mide volatilidad, igual)
✅ Volumen (confirma movimiento, igual)
✅ Temporal Features (hora, día, igual)
✅ Fibonacci Levels (solo cambiar interpretación)
✅ Exhaustion Detection (adaptado)
✅ Patrones de Velas (invertidos)
```

---

## 🚀 PLAN IMPLEMENTACIÓN

### Archivo a crear:
`ml_trading_pipeline_eth_v8_bearish_specialist.py`

### Basado en:
`ml_trading_pipeline_eth_v3_lateral_specialist.py`

### Cambios principales:
1. Invertir todos los filtros EMA/MACD/RSI
2. Cambiar lado a SHORT (vender en lugar de comprar)
3. Ajustar SL/TP para SHORT:
   - SL: Entry + (ATR × multiplier) - encima del entry
   - TP: Entry - (ATR × multiplier) - debajo del entry
4. Adaptar dynamic exits para SHORT
5. Re-entrenar con mismos datos (modelo aprenderá patrones bearish)

---

**Documentación lista para implementación**

# V8_LATERAL - LISTA COMPLETA DE INDICADORES

**Archivo:** `ml_trading_pipeline_eth_v3_lateral_specialist.py`
**Estado:** Especialista en mercados laterales (ADX ≤ 25)
**Features totales:** 87 indicadores

---

## 📊 CATEGORÍAS Y INDICADORES (12 Categorías)

### CATEGORÍA 1: TA-LIB CORE (15 Indicadores)

**Media Móviles Exponenciales:**
- `ema_9` - EMA de 9 periodos (momentum corto plazo)
- `ema_21` - EMA de 21 periodos
- `ema_50` - EMA de 50 periodos
- `ema_200` - EMA de 200 periodos (tendencia largo plazo)

**Momentum:**
- `macd` - MACD (diferencia EMA12 - EMA26)
- `macd_signal` - Línea de señal MACD
- `macd_hist` - Histograma MACD

**Volatilidad:**
- `rsi` - RSI de 14 periodos (0-100, >70=overbought, <30=oversold)
- `atr` - Average True Range (volatilidad absoluta)
- `atr_pct` - ATR en porcentaje del precio

**Bandas:**
- `bb_upper` - Banda superior Bollinger
- `bb_middle` - Media móvil (Bollinger middle)
- `bb_lower` - Banda inferior Bollinger
- `bb_width` - Ancho de las bandas
- `bb_position` - Posición del precio dentro de las bandas

**Tendencia:**
- `adx` - Average Directional Index (fuerza de tendencia, 0-100)
- `plus_di` - Indicador direccional positivo
- `minus_di` - Indicador direccional negativo

---

### CATEGORÍA 2: PATRONES TÉCNICOS (10 Indicadores)

**Patrones de Velas:**
- `double_top` - Doble techo (reversión bajista)
- `double_bottom` - Doble fondo (reversión alcista)

**Soporte y Resistencia:**
- `near_support` - Precio cerca de soporte (0/1)
- `support_strength` - Fuerza del soporte (0-1)
- `near_resistance` - Precio cerca de resistencia (0/1)
- `resistance_strength` - Fuerza de la resistencia (0-1)

**Cruces de Media Móvil:**
- `golden_cross` - EMA50 cruza arriba EMA200
- `death_cross` - EMA50 cruza abajo EMA200
- `ma_cross_short_bull` - EMA9 cruza arriba EMA21
- `ma_cross_short_bear` - EMA9 cruza abajo EMA21
- `price_above_ema50` - Precio > EMA50
- `price_above_ema200` - Precio > EMA200
- `ma_separation` - Separación entre EMA50 y EMA200

---

### CATEGORÍA 3: PATRONES DE VELAS JAPONESAS (7 Indicadores)

- `cdl_hammer` - Martillo (reversión alcista)
- `cdl_shooting_star` - Estrella fugaz (reversión bajista)
- `cdl_engulfing` - Envolvente (reversión)
- `cdl_morning_star` - Estrella matutina (reversión alcista)
- `cdl_evening_star` - Estrella vespertina (reversión bajista)
- `cdl_three_white_soldiers` - Tres soldados blancos (alcista)
- `cdl_three_black_crows` - Tres cuervos negros (bajista)

---

### CATEGORÍA 4: FEATURES TEMPORALES (5 Indicadores)

- `hour` - Hora del día (0-23)
- `day_of_week` - Día de la semana (0=Lunes, 6=Domingo)
- `is_weekend` - Es fin de semana (0/1)
- `momentum_4h` - Momentum de 4 horas atrás
- `volatility_24h` - Volatilidad de las últimas 24 horas

---

### CATEGORÍA 5: FEATURES COMPUESTAS (8 Indicadores)

- `momentum_score` - Score compuesto de momentum (EMA+MACD)
- `trend_strength` - Fuerza de la tendencia (EMA9 vs EMA200)
- `trend_consistency` - Consistencia de la tendencia
- `volume_surge` - Surge de volumen con vela alcista
- `distance_to_ema200` - Distancia del precio a EMA200
- `distance_to_bb_upper` - Distancia a banda superior Bollinger
- `distance_to_bb_lower` - Distancia a banda inferior Bollinger
- `volatility_regime` - Régimen de volatilidad (0=baja, 1=media, 2=alta)

---

### CATEGORÍA 6: FEATURES DE INTERACCIÓN (4 Indicadores)

- `candle_body` - Tamaño del cuerpo de vela (Close - Open)
- `candle_range` - Rango total vela (High - Low)
- `candle_body_pct` - Porcentaje del cuerpo respecto al rango
- `close_position` - Posición del cierre dentro del rango
- `vol_mom` - Momentum del volumen (EMA5 - EMA20 de volumen)

---

### CATEGORÍA 7: INTERACCIONES NO LINEALES (5 Indicadores)

- `volume_ma_24` - Media móvil de volumen (24 periodos)
- `volume_ratio` - Volumen actual / Volumen MA24
- `momentum_volatility_adjusted` - Momentum ajustado por volatilidad
- `trend_volume_power` - Potencia de tendencia ajustada por volumen
- `rsi_acceleration` - Aceleración del RSI
- `trend_persistence` - Persistencia de la tendencia
- `momentum_cycle` - Ciclo de momentum (función sinusoidal)

---

### CATEGORÍA 8: MICROESTRUCTURA DE VELAS (5 Indicadores)

- `body_to_upper_wick` - Ratio cuerpo vs pabilo superior
- `body_to_lower_wick` - Ratio cuerpo vs pabilo inferior
- `candle_symmetry` - Simetría de la vela
- `bullish_sequence` - Secuencia de velas alcistas
- `sequence_momentum` - Momentum de secuencia

---

### CATEGORÍA 9: VOLUMEN AVANZADO (4 Indicadores)

- `buying_pressure` - Presión de compra ponderada por volumen
- `selling_pressure` - Presión de venta ponderada por volumen
- `pressure_balance` - Balance presión compra/venta
- `effective_volume` - Volumen efectivo (ajustado por rango)

---


### CATEGORÍA 10: FEATURES ORIGINALES (12 Indicadores)

- `MACD_12_26_9` - MACD estándar
- `MACDh_12_26_9` - Histograma MACD
- `STOCHk_14_3_3` - Stocástico %K
- `STOCHd_14_3_3` - Stocástico %D
- `MFI_14` - Money Flow Index
- `FUNDING_RATE_MA_4H` - Funding rate MA 4 horas
- `FUNDING_RATE_MA_24H` - Funding rate MA 24 horas
- `FUNDING_RATE_DELTA` - Cambio funding rate
- `FUNDING_RATE_VOL` - Volatilidad funding rate

---

### CATEGORÍA 11: FIBONACCI RETRACEMENT (5 Indicadores)

- `swing_high` - Máximo en ventana lookback (100 periodos)
- `swing_low` - Mínimo en ventana lookback
- `fibo_0.382` - Retracción Fibonacci 38.2%
- `fibo_0.500` - Retracción Fibonacci 50%
- `fibo_0.618` - Retracción Fibonacci 61.8%
- `dist_to_fibo_0.382` - Distancia a nivel 38.2%
- `dist_to_fibo_0.500` - Distancia a nivel 50%
- `dist_to_fibo_0.618` - Distancia a nivel 61.8%
- `fibo_range` - Rango total del swing Fibonacci
- `price_position_in_swing` - Posición del precio en el swing

---

### CATEGORÍA 12: DETECCIÓN DE EXHAUSTION (4 Indicadores)

- `bearish_exhaustion` - Detección: sobrevendido + RSI subiendo + volumen bajo
- `bullish_exhaustion` - Detección: sobrecomprado + RSI bajando + volumen bajo
- `momentum_decay` - Decaimiento de momentum
- `volatility_expansion` - Expansión de volatilidad (ATR vs media)

---

### CATEGORÍA 13: ALINEACIÓN MULTI-INDICADOR (2 Indicadores)

- `bullish_alignment` - Count de señales bullish (0-5)
  - EMA9 > EMA21
  - EMA50 > EMA200
  - MACD > 0
  - RSI > 50
  - Precio > Bollinger Media

- `alignment_strength` - Fuerza ponderada de alineación

---

## 🎯 INDICADORES CLAVE PARA ADAPTACIÓN A BEARISH

Para adaptar V8 a mercados bajistas, necesitamos INVERTIR estos indicadores:

### Indicadores que cambian de sentido en SHORT:

| Indicador | LONG (Bullish) | SHORT (Bearish) |
|-----------|---|---|
| **EMA50 vs EMA200** | 50 > 200 | 50 < 200 |
| **MACD** | > 0 | < 0 |
| **RSI** | > 50 (preferible 30-70) | < 50 (preferible 20-50) |
| **Precio vs EMA200** | > EMA200 | < EMA200 |
| **Bullish Alignment** | Alta (>3) | Baja (<2) |
| **Buying Pressure** | Alta | Baja |
| **Selling Pressure** | Baja | Alta |

### Indicadores que NO cambian:

| Indicador | Uso en SHORT |
|-----------|---|
| **ADX** | Igual (>25 = trending) |
| **ATR** | Igual (volatilidad) |
| **Bollinger Bands** | Invertido (vender en banda superior) |
| **Fibonacci** | Invertido (resistencia vs soporte) |
| **Volumen** | Igual (confirma movimiento) |

---

## 📈 RESUMEN DE LA ESTRUCTURA

```
V8_LATERAL (87 Features):
├─ Core Indicators (15):     EMAs, MACD, RSI, ATR, Bollinger, ADX
├─ Patterns (10):            Tops/Bottoms, Support/Resistance, Crossovers
├─ Candles (7):              Hammer, Engulfing, Stars, Soldiers, Crows
├─ Temporal (5):             Hour, Day, Momentum 4h, Volatility 24h
├─ Composite (8):            Momentum Score, Trend Strength, Distance
├─ Interaction (4):          Candle Body, Range, Volume Mom
├─ Non-linear (7):           Volume-adjusted Momentum, RSI Acceleration
├─ Microstructure (5):       Wick Ratios, Symmetry, Sequences
├─ Volume Advanced (4):      Buying/Selling Pressure, Balance
├─ Original (12):            Stoch, MFI, Funding Rate
├─ Fibonacci (10):           Retracements 38.2%, 50%, 61.8%
├─ Exhaustion (4):           Bearish/Bullish Exhaustion, Momentum Decay
└─ Multi-indicator (2):      Bullish Alignment, Alignment Strength
```

---

## 🚀 PRÓXIMO PASO

Para crear **V8_BEARISH**, necesitaremos:

1. **Invertir filtros direccionales:**
   - EMA50 < EMA200 (en lugar de >)
   - MACD < 0 (en lugar de >)
   - RSI < 50 (en lugar de >)
   - Close < EMA200 (en lugar de >)

2. **Mantener indicadores de volatilidad:**
   - ADX (igual)
   - ATR (igual)
   - Bollinger Bands (repositorizar para SHORT)

3. **Adaptar presión de volumen:**
   - Selling Pressure importante
   - Buying Pressure baja

4. **Invertir patrones:**
   - Double Top (en lugar de Bottom)
   - Death Cross (en lugar de Golden)
   - Evening Star (en lugar de Morning)

---

**Status:** Documentación lista para crear V8_BEARISH

# ANÁLISIS COMPLETO DEL BASELINE V2 PARA V9 (MERCADOS ALCISTAS)

**Fecha:** Noviembre 10, 2025
**Objetivo:** Extraer features útiles de V2 e identificar qué indicadores optimizar para mercados alcistas
**Estado:** ✅ ANÁLISIS COMPLETADO - LISTO PARA IMPLEMENTACIÓN V9

---

## RESUMEN EJECUTIVO

V2 es el **baseline original del proyecto**, contiene **70 features distribuidas en 9 categorías**, y fue diseñado para ser un modelo "general" sin especialización en regímenes específicos.

**Hallazgo Clave:** V2 usa **10 Core Alpha Features** que se seleccionan consistentemente en los 5 folds. Estas features forman la base sólida para construir V9.

```
V2 BASELINE:
├─ 70 Features Totales (9 categorías)
├─ SelectKBest reduce a ~30 features por fold
├─ 10 Core Alpha Features consistentes en 5/5 folds
├─ Diseño: Mercados LATERALES (ADX < 25)
└─ Performance: ~42-50% win rate (sistema general)
```

---

## ARQUITECTURA DE V2 (COMPLETA)

### CATEGORÍA 1: TA-LIB CORE (15 FEATURES)
Indicadores técnicos fundamentales usando TA-Lib:

| Feature | Propósito | Para Bullish |
|---------|-----------|--------------|
| `ema_9` | Momentum corto plazo | ✅ Útil (crossover signals) |
| `ema_21` | Trend medium plazo | ✅ Muy útil (pullback support) |
| `ema_50` | Soporte dinámico medio | ✅ CRÍTICO (EMA50 > EMA200 = bullish) |
| `ema_200` | Trend a largo plazo | ✅ CRÍTICO (Price > EMA200 = bullish filter) |
| `macd` | Momentum + Signal Line | ✅ Muy útil (MACD > 0 = bullish) |
| `macd_signal` | Signal line | ✅ Crossover logic |
| `macd_hist` | Histogram = MACD - Signal | ✅ CRÍTICO (persistence del momentum) |
| `rsi` | Momento 0-100 | ✅ Muy útil (RSI 50-70 = zona óptima) |
| `atr` | Volatilidad absoluta | ✅ Necesario (TP/SL sizing) |
| `atr_pct` | Volatilidad relativa | ✅ Normalización |
| `bb_upper` | Resistencia dinámica | ✅ Breakout signal |
| `bb_middle` | SMA 20 (base) | ✅ Referencia |
| `bb_lower` | Soporte dinámico | ✅ Pullback support |
| `bb_width` | Banda width % | ✅ Volatility regime |
| `bb_position` | Posición dentro bandas | ✅ Overbought/oversold |
| `adx` | Trend Strength 0-100 | ✅✅ CRÍTICO (ADX > 30 = strong trend) |
| `plus_di` | +DI bullish pressure | ✅✅ CRÍTICO (+DI > -DI = bullish) |
| `minus_di` | -DI bearish pressure | ✅ Para confirmar bearish shift |

**Bullish Applicability:** 18/18 features aplicables. ADX + DI + EMA200 son CRÍTICOS.

---

### CATEGORÍA 2: PATRONES TÉCNICOS (10 FEATURES)

```python
double_top          # Reversal a baja (NO usar en bullish)
double_bottom       # Reversal a alta (ÚTIL en bullish)
golden_cross        # EMA50 > EMA200 (CRÍTICO para bullish)
death_cross         # EMA50 < EMA200 (Señal de salida en bullish)
ma_cross_short_bull # EMA9 > EMA21 (Momentum corto plazo)
ma_cross_short_bear # EMA9 < EMA21 (Salida rápida)
price_above_ema50   # Filter (1 = bullish)
price_above_ema200  # Filter CRÍTICO (1 = strong bullish)
ma_separation       # (EMA50-EMA200)/EMA200 * 100 (trend strength)
near_support        # Precio cerca de soporte reciente
near_resistance     # Precio cerca de resistencia
support_strength    # Cantidad de toques del soporte
resistance_strength # Cantidad de toques de resistencia
```

**Bullish Applicability:**
- ✅✅ `golden_cross`, `price_above_ema200` - MUST HAVE
- ✅ `ma_cross_short_bull`, `double_bottom` - Muy útiles
- ❌ `death_cross`, `double_top` - Para salidas/confirmación de quiebre
- ⚠️ `near_resistance` - En bullish usamos como TP target

**Nueva Feature para V9:** `golden_cross_age` = cuántas velas hace que ocurrió (indica momentum persistence)

---

### CATEGORÍA 3: PATRONES DE VELAS JAPONESAS (7 FEATURES)

```python
cdl_hammer          # Reversión alcista desde baja
cdl_shooting_star   # Reversión bajista desde alta
cdl_engulfing       # Patrón de continuidad/reversión
cdl_morning_star    # Reversión alcista (3 velas)
cdl_evening_star    # Reversión bajista (3 velas)
cdl_three_white_soldiers  # 3 velas alcistas (muy bullish)
cdl_three_black_crows     # 3 velas bajistas (muy bearish)
```

**Bullish Applicability:**
- ✅✅ `cdl_hammer`, `cdl_morning_star`, `cdl_three_white_soldiers` - Entry confirmations
- ⚠️ `cdl_engulfing` - Puede ser entrada o salida según dirección
- ✅ `cdl_shooting_star`, `cdl_evening_star` - SALIDA signals (inverse logic)

**Limitación:** TA-Lib retorna valores booleanos (0/1), no scores graduales.

---

### CATEGORÍA 4: FEATURES TEMPORALES (5 FEATURES)

```python
hour           # Hora del día (0-23)
day_of_week    # Día semana (0=Lun, 4=Vier, 5-6=Fin)
is_weekend     # Boolean weekend
momentum_4h    # % cambio en 4 horas
volatility_24h # Volatilidad últimas 24h
```

**Bullish Applicability:**
- ⚠️ `hour` y `day_of_week` - Posible que mercados alcistas tengan patrones horarios
- ✅ `momentum_4h` - Confirma trend fuerte
- ⚠️ `volatility_24h` - En bullish queremos volatilidad moderada (no extrema)

---

### CATEGORÍA 5: FEATURES COMPUESTAS (8 FEATURES)

```python
momentum_score         # Promedio ponderado de momentum (1h, 4h, MACD)
trend_strength         # (EMA9 - EMA200) / EMA200 * 100
trend_consistency      # std(trend_strength) últimas 12 velas
volume_surge           # Volume > 1.5×MA24 Y Close > Open
distance_to_ema200     # (Close - EMA200) / EMA200 * 100
distance_to_bb_upper   # (BB_upper - Close) / Close * 100
distance_to_bb_lower   # (Close - BB_lower) / Close * 100
volatility_regime      # Terciles de ATR%: Low(0), Mid(1), High(2)
```

**Bullish Applicability:**
- ✅✅ `trend_strength` - CRÍTICO (>0 = bullish, >2% = strong)
- ✅ `volume_surge` - Confirma entrada (buying volume)
- ✅ `distance_to_ema200` - >0 es requirement, >2% es strong
- ⚠️ `distance_to_bb_upper` - En bullish, queremos estar LEJOS de upper band (room to run)
- ✅ `distance_to_bb_lower` - Pullback quality indicator
- ⚠️ `volatility_regime` - En bullish preferimos High volatility (trending) vs Low (choppy)

**Insight:** `trend_strength` debería ser uno de nuestros TOP features para bullish.

---

### CATEGORÍA 6: FEATURES DE INTERACCIÓN (5 FEATURES)

```python
candle_body          # |Close - Open|
candle_range         # High - Low
candle_body_pct      # candle_body / candle_range (0-1)
close_position       # (Close - Low) / candle_range (0-1)
vol_mom              # EMA5(Volume) - EMA20(Volume)
```

**Bullish Applicability:**
- ✅ `candle_body_pct` - Alto = vela fuerte (bullish si Close > Open)
- ✅ `close_position` - Close > 0.7 = precio en top = bullish strength
- ✅ `vol_mom` - Positive = volumen creciente (bullish)

---

### CATEGORÍA 7: INTERACCIONES NO LINEALES (5 FEATURES)

```python
volume_ma_24                  # Moving average de 24h
volume_ratio                  # Volume / MA24
momentum_volatility_adjusted  # RSI × ATR% × volume_ratio (normalized)
trend_volume_power            # sign(MACD_hist) × |MACD_hist|^0.5 × volume_ratio^0.3
rsi_acceleration              # Aceleración del RSI (2ª derivada)
trend_persistence             # % de últimas 10 velas con MACD > 0
momentum_cycle                # sin(RSI*2π/100) × ATR% (oscilador)
```

**Bullish Applicability:**
- ✅ `volume_ratio` - > 1 = buying pressure
- ✅ `trend_volume_power` - Positive + strong = bullish conviction
- ✅ `rsi_acceleration` - RSI acelerando up = momentum intensificándose
- ✅✅ `trend_persistence` - % de velas con MACD > 0 = CRÍTICO (>70% = bullish persistence)

**Nueva Feature para V9:** Usar `trend_persistence` como indicador de "momentum quality"

---

### CATEGORÍA 8: MICROESTRUCTURA DE VELAS (5 FEATURES)

```python
body_to_upper_wick      # candle_body / upper_wick
body_to_lower_wick      # candle_body / lower_wick
candle_symmetry         # 1 - |upper_wick - lower_wick| / candle_range
bullish_sequence        # Hoy close > open AND ayer close > open (1/0)
sequence_momentum       # (hoy %change + ayer %change) / 2
```

**Bullish Applicability:**
- ✅ `bullish_sequence` - Dos velas alcistas seguidas = momentum building
- ✅ `sequence_momentum` - Aceleración en últimas 2 velas
- ⚠️ `body_to_upper_wick` - En bullish, wick pequeño = precio rechazó abajo (buena señal)
- ⚠️ `body_to_lower_wick` - En bullish, wick pequeño = sin pullback (momentum limpio)

---

### CATEGORÍA 9: VOLUMEN AVANZADO (4 FEATURES)

```python
buying_pressure    # Volume × (Close-Open) / range si Close > Open
selling_pressure   # Volume × (Open-Close) / range si Close < Open
pressure_balance   # buying_pressure(10) / selling_pressure(10)
effective_volume   # Volume × range / Close
```

**Bullish Applicability:**
- ✅✅ `buying_pressure` - CRÍTICO (alto = institutional buying)
- ✅ `pressure_balance` - > 1 = más buying que selling
- ⚠️ `effective_volume` - Absolute measure vs relative

**Nueva Feature para V9:** `buying_pressure_accumulation` = suma rolling de buying_pressure (comprar acumulación)

---

### FEATURES ORIGINALES ADICIONALES (12 FEATURES)

```python
MACD_12_26_9            # Duplicate de macd
MACDh_12_26_9           # Duplicate de macd_hist
STOCHk_14_3_3           # Stochastic %K
STOCHd_14_3_3           # Stochastic %D (smoothed)
MFI_14                  # Money Flow Index (0-100)
FUNDING_RATE_MA_4H      # Funding rate 4h moving average
FUNDING_RATE_MA_24H     # Funding rate 24h moving average
FUNDING_RATE_DELTA      # Change in funding rate
FUNDING_RATE_VOL        # Volatilidad del funding rate
```

**Bullish Applicability:**
- ✅ `STOCHk_14_3_3` - Momentum confirmación (zona 50-70 para bullish)
- ✅ `MFI_14` - Confirmación de presión de compra institucional
- ⚠️ `FUNDING_RATE_*` - Útil para detectar extremos (alto funding = overbought en bullish)

---

## LAS 10 CORE ALPHA FEATURES DE V2

Estas son las features que aparecen en SelectKBest en **TODOS los 5 folds**:

```python
core_alpha_features = [
    'ema_200',                  # [1] Tendencia a largo plazo → BULLISH FILTER
    'atr',                      # [2] Volatilidad absoluta → POSITION SIZING
    'atr_pct',                  # [3] Volatilidad relativa → NORMALIZATION
    'bb_lower',                 # [4] Soporte dinámico → PULLBACK TARGET
    'double_bottom',            # [5] Patrón reversión → ENTRY CONFIRMATION
    'near_resistance',          # [6] Nivel clave → PULLBACK ENTRY
    'resistance_strength',      # [7] Fuerza de resistencia → SUPPORT QUALITY
    'is_weekend',               # [8] Ciclo temporal → MARKET MICROSTRUCTURE
    'distance_to_bb_lower',     # [9] Posición vs soporte → PULLBACK QUALITY
    'volatility_regime'         # [10] Régimen ATR → TRADE SIZING CONTEXT
]
```

**Análisis Crítico:**

✅ **Buenas para Bullish:**
- `ema_200` - Es requirement de filtro bullish
- `atr`, `atr_pct` - Necesarias para sizing
- `bb_lower` - Pullback support
- `distance_to_bb_lower` - Pullback quality
- `volatility_regime` - Trending (high) vs choppy (low)

⚠️ **Limitadas para Bullish:**
- `double_bottom` - Patrón reversión, pero bullish needs CONTINUACIÓN signals
- `near_resistance` - V2 usa como soporte, pero bullish usa como TP target
- `is_weekend` - No es específico de regímenes

❌ **Faltantes en V2 para Bullish Puro:**
- ADX/+DI/-DI - Necesarios para trend strength filtering
- RSI zona - Necesario para overbought management
- MACD histogram - Momentum persistence
- Stochastic %K - Overbought detection
- Price > EMA50 - Pullback support filter
- MACD > 0 - Momentum direction confirmation

---

## DIFERENCIAS: V2 (GENERAL) vs V8 (LATERAL) vs V9 (BULLISH)

### V2: Baseline General (~45-50% WR, ~10-20% return)

```
Filosofía: "Operar en cualquier régimen, dejar que el modelo decida"
Entrada:   Cualquier señal que pase SelectKBest
Filtros:   Mínimos (no hay regime filter)
SL:        1.0×ATR (tight para lateral)
TP:        2.0×ATR (reasonable)
Aplicación: Mejor en LATERAL (pero no optimizado)
```

### V8: Lateral Markets Optimizado (38.63% WR, 87.12% return)

```
Filosofía: "Explotar reversiones en consolidaciones"
Entrada:   Señales ML + ADX < 25 (choppy filter) + precio near S/R
Filtros:   ✅ Smart ADX filter (ADX < 25 para entrada)
SL:        2.0×ATR (wide, permite pullback)
TP:        1.5×ATR (lateral) | 2.5×ATR (moderate) | 4.0×ATR (strong trending)
Salidas:   Early exits en overbought (RSI>70) + ADX drop
Aplicación: LATERAL markets only
```

### V9: Bullish Markets (TARGET: 50-55% WR, 100%+ return)

```
Filosofía: "Dejar correr winners en tendencias, proteger con tight stops"
Entrada:   Señales ML + ADX > 30 + Price > EMA200 + MACD > 0 + RSI 50-70
Filtros:   ✅✅ Bullish regime filter (ADX > 30, Price > EMA200, +DI > -DI)
SL:        2.5×ATR (proteger pullback pero cerrar en break)
TP_1:      3.0×ATR (primera toma)
TP_2:      5.0×ATR (dejar correr)
TP_Trailing: 2.0×ATR (proteger ganancias)
Salidas:   Break bajo EMA50, ADX > 50 then drops, RSI > 80 x2 velas
Aplicación: BULLISH markets only (ADX > 30, Price > EMA200)
```

---

## FEATURES CANDIDATAS PARA V9 (DE V2)

### KEEP FROM V2 (20 features base)

**Necesarios:**
1. `ema_200` - Bullish filter
2. `ema_50` - Pullback support
3. `ema_21` - Short momentum
4. `adx` - Trend strength
5. `plus_di` - Bullish directional
6. `minus_di` - Bearish verification
7. `macd` - Momentum direction
8. `macd_hist` - Momentum persistence
9. `rsi` - Overbought/oversold
10. `atr` - Position sizing
11. `atr_pct` - Volatility normalization
12. `bb_lower` - Pullback support
13. `bb_upper` - Breakout resistance
14. `bb_position` - Position in bands
15. `golden_cross` - Bullish entry
16. `price_above_ema200` - Bullish filter
17. `ma_separation` - Trend strength %
18. `volume_surge` - Volume confirmation
19. `trend_strength` - (EMA9-EMA200)/EMA200
20. `buying_pressure` - Institutional buying

### ADD NEW FOR V9 (15-20 nuevas features)

```python
# 1. TREND CONFIRMATION (3 features)
adx_direction = plus_di > minus_di  # Boolean
adx_strength_level = ADX / 100  # Normalized 0-1
trend_confirmation_score = (ADX_score + MA_alignment + MACD_sign) / 3

# 2. MOMENTUM PERSISTENCE (3 features)
macd_histogram_persistence = % of last 5 candles MACD > 0
rsi_zone = (RSI - 30) / 40  # 0=oversold, 1=overbought
momentum_acceleration = slope(MACD_histogram, window=5)

# 3. PULLBACK QUALITY (3 features)
pullback_to_ema50 = distance_to_ema50 / ATR
support_proximity = distance_to_support / ATR
ema50_ema200_alignment = EMA50 > EMA200 (1/0)

# 4. VOLUME CONFIRMATION (3 features)
volume_on_up_move = volume_current / volume_ma24 (si Close > Open)
obv_trend = sign(OBV slope)
buying_pressure_strength = buying_pressure / total_pressure

# 5. BREAKOUT CONFIRMATION (3 features)
resistance_breakout = precio break recent resistance (1/0)
breakout_volume = volume_on_breakout / volume_ma24
initial_momentum = slope(price, window=3) after breakout

# 6. OVERBOUGHT MANAGEMENT (2 features)
rsi_from_overbought = RSI > 70 (consecutive candles count)
stoch_k_level = STOCHk / 100  # 0-1
```

---

## FILTROS DE ENTRADA PARA V9 (ALL MUST PASS)

```python
def can_enter_bullish(df, idx):
    """Check if conditions are right for bullish entry"""
    current = df.iloc[idx]

    # FILTER 1: Trend Strength (CRÍTICO)
    if current['ADX'] < 30:
        return False, "ADX < 30 (not strong trend)"

    # FILTER 2: Bullish Alignment (CRÍTICO)
    if current['Close'] < current['EMA200']:
        return False, "Price < EMA200 (not bullish)"

    # FILTER 3: Directional Strength (CRÍTICO)
    if current['plus_di'] <= current['minus_di']:
        return False, "+DI <= -DI (not bullish)"

    # FILTER 4: Momentum Positive (CRÍTICO)
    if current['MACD'] < current['MACD_Signal']:
        return False, "MACD negative (momentum down)"

    # FILTER 5: RSI Not Too Overbought (CRÍTICO)
    if current['RSI'] > 75:
        return False, "RSI > 75 (too overbought)"

    return True, "All filters passed"
```

---

## ESTRATEGIA DE POSITION SIZING PARA V9

```python
def calculate_bullish_position_size(df, idx, base_size=1.0):
    """Size positions based on trend strength"""
    current = df.iloc[idx]

    # Base on ADX strength (higher ADX = bigger size)
    adx_factor = min(current['ADX'] / 40, 1.5)  # 0-1.5x

    # Reduce if overbought
    rsi_factor = 1.0 if current['RSI'] < 70 else 0.7

    # Reduce if far from support
    pullback_factor = 1.0 if current['distance_to_support'] < 2*ATR else 0.8

    position_size = base_size * adx_factor * rsi_factor * pullback_factor
    return position_size
```

---

## CRITERIOS DE SALIDA PARA V9

### Salida 1: Break de Support (HARD STOP)
```
IF Price closes below EMA50:
    EXIT inmediatamente (trend breaking)
```

### Salida 2: Exhaustion del ADX
```
IF ADX > 50 AND ADX drops > 5 puntos:
    EXIT parcial (trend exhaustion)
```

### Salida 3: Overbought RSI
```
IF RSI > 80 por 2+ velas consecutivas:
    EXIT (price exhaustion)
```

### Salida 4: Volume Divergence
```
IF Price up pero Volume down:
    EXIT (distribution warning)
```

### Salida 5: MACD Histogram Turn
```
IF MACD_histogram cambia de positive a negative:
    EXIT (momentum shift)
```

---

## PERFORMANCE TARGETS PARA V9

```
Métrica           | V2 Baseline | V8 Lateral | V9 Bullish (Target)
------------------|-------------|------------|--------------------
Win Rate          | ~45%        | 38.63%     | 50-55%
Avg Trade Size    | 0.20%       | 0.114%     | 0.30-0.50%
Sharpe Ratio      | ~0.8        | 11.56      | 12.0-13.0
Retorno (Anual)   | ~20%        | 87%        | 100-150%
Max Drawdown      | ~20%        | ~15%       | 12-18%
Trades/Día        | ~0.5        | 1.04       | 0.4-0.6
Profit Factor     | ~1.3        | 1.54       | 1.6-1.8
```

---

## ROADMAP IMPLEMENTACIÓN V9

### Step 1: Análisis V2 Baseline ✅ (COMPLETADO HOY)
- [x] Leer código V2
- [x] Identificar 10 Core Alpha Features
- [x] Entender feature engineering completo
- [x] Mapear applicability para bullish

### Step 2: Feature Design para V9 (2 horas)
- [ ] Crear 15-20 nuevas features bullish-específicas
- [ ] Implementar trend strength calculations
- [ ] Agregar momentum persistence indicators
- [ ] Crear volume confirmation features
- [ ] Test de correlación para evitar redundancia

### Step 3: Filter Implementation (1 hora)
- [ ] Crear función `can_enter_bullish()`
- [ ] Implementar exit conditions
- [ ] Agregar position sizing logic
- [ ] Validar que filtros son mutuamente exclusivos con V8

### Step 4: V9 Pipeline Creation (2 horas)
- [ ] Copiar V8 como template
- [ ] Integrar 40-50 features (V2 base + bullish nuevas)
- [ ] Implementar SelectKBest para feature selection
- [ ] Modificar entry/exit logic
- [ ] Ajustar SL/TP para bullish

### Step 5: Backtesting V9 (1 hora)
- [ ] Run 5-fold validation
- [ ] Comparar a V2 baseline y V8
- [ ] Analizar fold-by-fold results
- [ ] Identificar problematic periods

### Step 6: Documentation & Analysis (1 hora)
- [ ] Documentar todos los cambios
- [ ] Crear V2 vs V8 vs V9 comparison
- [ ] Plan Phase 12 (paper trading both V8 + V9)

**Total Estimated Time:** 7-8 horas

---

## RESUMEN: QUÉ IMPORTA PARA BULLISH MARKETS

### ✅ CRITICAL FEATURES (MUST HAVE)
1. **ADX > 30** - Identifica tendencias fuertes
2. **+DI > -DI** - Confirma dirección bullish
3. **Price > EMA200** - Filtro de tendencia a largo plazo
4. **MACD > 0** - Confirmación de momentum
5. **EMA50 > EMA200** - Golden cross confirmation
6. **RSI 50-70** - Zona óptima sin overbought

### ✅✅ SECONDARY FEATURES (VERY USEFUL)
7. **MACD_histogram positive** - Momentum persiste
8. **Volume surge** - Institutional confirmation
9. **Distance to EMA50** - Pullback quality
10. **Trend strength %** - (EMA9-EMA200)/EMA200
11. **Buying pressure** - Volume weighted confirmation
12. **Stochastic %K** - Complementa RSI

### ⚠️ EXIT SIGNALS
- Price break below EMA50
- ADX > 50 then drops
- RSI > 80 x 2 velas
- Volume divergence
- MACD histogram turns negative

### ❌ AVOID IN BULLISH
- Double tops (reversión bajista)
- Shooting stars (top patterns)
- Resistance breakdown (es TP target, no warning)
- Low volatility regime (queremos trending, ADX>30)

---

## NEXT IMMEDIATE ACTION

**Seguir a Step 2 del roadmap:**
- Crear nuevas 15-20 features bullish-específicas
- Usar V2 como base
- Implementar V9 pipeline
- Backtest y validación

**Objetivo Final:** Tener V8 (lateral) + V9 (bullish) listos para Phase 12 (Paper Trading)

---

**Status:** ✅ V2 BASELINE ANALYSIS COMPLETED - READY FOR V9 IMPLEMENTATION


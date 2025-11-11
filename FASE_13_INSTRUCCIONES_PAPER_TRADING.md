# FASE 13: INSTRUCCIONES PAPER TRADING V9v5

**Estado:** Listo para implementar
**Duración:** 4 semanas
**Objetivo:** Validar V9v5 en condiciones reales antes de live trading

---

## 🎯 OBJETIVOS DE PHASE 13

1. **Validar Timing de Señales**
   - Confirmar que las entries se ejecutan en el momento correcto
   - Verificar que los exits ocurren según lo esperado

2. **Medir Slippage Real vs Simulado**
   - Backtesting asumió: +0.05%
   - Comparar con slippage real de Binance
   - Ajustar parámetros si es necesario

3. **Validar Comisiones**
   - Backtesting asumió: 0.06% (Binance Maker)
   - Verificar comisión real (Taker puede ser 0.10%)
   - Impacto en PnL

4. **Confirmar Consistencia**
   - ¿Paper trading replica backtest results?
   - ¿Win rate se mantiene entre 55-65%?
   - ¿Sharpe ratio > 10?

5. **Identificar Edge Cases**
   - Gap up/down markets
   - Volatile candles
   - Low volume periods
   - Market structure changes

---

## 🛠️ CONFIGURACIÓN PAPER TRADING

### Opción 1: Binance Testnet (Recomendado)
```python
# Usar ccxt con Binance Testnet
exchange = ccxt.binance({
    'apiKey': 'YOUR_TESTNET_API_KEY',
    'secret': 'YOUR_TESTNET_SECRET',
    'enableRateLimit': True,
    'testnet': True,  # ← Habilita testnet
})

# No hay dinero real, es simulación pura
# Datos en tiempo real, órdenes en tiempo real
# Sin comisiones testnet
```

### Opción 2: Paper Trading Manual
```
1. Generar signals V9v5 cada día (9:00 AM UTC)
2. Registrar en spreadsheet:
   - Timestamp
   - Entry price
   - Entry size (2% risk)
   - Target (TP calculado)
   - Stop (SL calculado)
3. Monitorear manualmente durante el día
4. Registrar exit:
   - Exit price
   - Exit reason (TP/SL/Early Exit)
   - PnL
5. Comparar con backtest
```

### Opción 3: Integración con TradingView Alerts (Ideal)
```
1. Crear strategy en TradingView con alerts V9v5
2. Alerts → Webhook → Python Logger
3. Registrar automáticamente todas las señales
4. Simulación sin dinero real
```

**Recomendación:** Opción 1 (Binance Testnet) - más cercano a live trading

---

## 📊 MÉTRICAS A TRACKEAR DIARIAMENTE

### Daily Scorecard (Mantener Excel con estos datos)

```
DATE          | TRADES | WINS | LOSS | WIN% | PnL_USD | SHARPE | NOTES
2025-11-17    |   1    |  1   |  0   | 100% |  +$42   | 2.5   | SL ajustado
2025-11-18    |   2    |  1   |  1   |  50% |   -$8   | -1.2  | Gap down
2025-11-19    |   3    |  2   |  1   |  67% | +$125   | 4.1   | Normal
```

### Weekly Summary

```
WEEK 1 (Nov 17-23):
- Total Trades: 8
- Wins: 5 (62.5%)
- Loss: 3 (37.5%)
- Total PnL: +$185
- Best Trade: +$52
- Worst Trade: -$28
- Avg Trade: +$23.13
- Max Drawdown: -$45 (from peak $250)
- Notes: On track, slightly better than expected
```

---

## 🚨 CRITERIOS DE ALERTA (Stop Paper Trading)

Si ocurre CUALQUIERA de estos eventos, pausar y investigar:

### Red Flag 1: Win Rate < 45%
```
Action: Analizar últimos 10 trades
Posible causa:
  - Cambio de régimen de mercado
  - Slippage mayor al esperado
  - Comisiones no contabilizadas
  - Bug en logic de entry/exit
```

### Red Flag 2: Sharpe Ratio < 5
```
Action: Revisar volatility de trades
Posible causa:
  - Posiciones muy grandes
  - Mercado más volátil de lo esperado
  - SL/TP needs adjustment
```

### Red Flag 3: Drawdown > -35%
```
Action: Detener inmediatamente
Backtest máximo: -26.63%
Exceder por >8% = señal de problema
Investigar antes de continuar
```

### Red Flag 4: Profit Factor < 1.2
```
Action: Pausar hasta entender causa
Si suma de pérdidas > suma de ganancias / 1.2
= Sistema es insostenible
```

### Red Flag 5: Slippage >1% en múltiples trades
```
Action: Cambiar entry/exit strategy
Backtesting asumió 0.05%
Si es >1% = no viable en live
Posible causa: position size muy grande
```

---

## ✅ CHECKLIST SEMANAL

Cada viernes revisar:

- [ ] Total trades ejecutados (target: 2-4 por día)
- [ ] Win rate (target: 55-65%)
- [ ] Sharpe ratio (target: >10, mínimo 5)
- [ ] Max drawdown (máximo -35%)
- [ ] Profit factor (target: >1.5, mínimo 1.2)
- [ ] Slippage promedio (target: <0.1%, máximo 0.5%)
- [ ] Comisiones totales (track real vs expected)
- [ ] Algún trade inusual? Investigar
- [ ] Mercado en régimen esperado? (Bullish con ADX>25?)

---

## 🔍 DEBUGGING DURANTE PAPER TRADING

### Problema: Fewer trades en paper trading
```python
# Verificar:
1. ¿Filtros demasiado estrictos?
   - Reducir ADX threshold 25 → 22
   - Relajar RSI < 80 → < 85

2. ¿Timing de evaluación correcto?
   - V9v5 evalúa al cierre de cada candle
   - ¿Se ejecuta exactamente en close?

3. ¿Mercado no está en régimen bullish?
   - Si ADX < 20 durante paper trading
   - Entonces muy pocos entries es NORMAL
   - Cambiar a V8 para esos períodos
```

### Problema: Slippage mayor del esperado
```python
# Soluciones:
1. Reducir position size
   - Backtesting: 2% risk per trade
   - Reducir a 1% si slippage >0.3%

2. Cambiar tipo de orden
   - De Market a Limit (pero más lento)
   - Esperar mejor precio

3. Cambiar horario de trading
   - Evitar 8am-9am GMT (alto volumen, spreads estrechos)
   - Tradear 14-18 GMT (volumen normal)
```

### Problema: Different results vs backtest
```python
# Posibles causas:
1. Parámetros V9v5 inconsistentes
   - Verificar: feature_cols, labeling params, SL/TP multipliers

2. Data quality
   - ¿Candles 1-min reales? (backtesting usó datos históricos)
   - ¿Misma exchange? (Binance Futures vs Spot)

3. Timing de señales
   - Backtest: señal al close
   - Live: puede haber micro-delay

4. Market conditions
   - Backtest: 2 años de data
   - Paper trading: 1 mes, diferente régimen
```

---

## 📈 PROYECCIÓN DE TRADES

### Frecuencia Esperada
```
Fold 1: 33 trades en 90 días = 0.37 trades/día
Fold 2: 11 trades en 90 días = 0.12 trades/día
Fold 3: 16 trades en 90 días = 0.18 trades/día
Fold 4: 21 trades en 90 días = 0.23 trades/día
Fold 5:  5 trades en 90 días = 0.06 trades/día

PROMEDIO: 0.19 trades/día = 1.35 trades/semana

ESPERADO EN 4 SEMANAS: 5-8 trades
(Si mercado está en régimen bullish)
```

---

## 💡 TIPS PARA ÉXITO

### 1. Consistencia
- Generar signals a la MISMA hora cada día
- Usar MISMOS parámetros que en backtesting
- No cambiar nada sin documentar

### 2. Documentación
- Registrar TODAS las trades, incluso pequeñas
- Capturar screenshots de setup
- Anotar condiciones de mercado (ADX, RSI, MACD)

### 3. Paciencia
- 4 semanas mínimo (5-8 trades esperadas)
- Muchas menos trades que backtesting (que promedió 86 en 2 años)
- 1-2 trades por semana es NORMAL

### 4. No Optimization Bias
- Resist the urge to change parameters
- Si algo no funciona, espera 1-2 semanas más
- Cambios deben ser solo si hay Red Flag

### 5. Dual Strategy During Paper Trading
```
Week 1-2: Ejecutar V9v5 (bullish)
         Si ADX < 20: También ejecutar V8 (lateral)

Week 3-4: Whichever works best, aumentar allocation
```

---

## 📋 PLAN DIARIO

### 09:00 AM UTC (Before trading hours)
1. Generar signals V9v5
2. Verificar setup:
   - ADX > 25? (bullish filter)
   - Price > EMA200?
   - MACD > 0?
3. Registrar entries en el log

### 18:00 PM UTC (After market close)
1. Registrar outcomes:
   - ¿TP hit? ¿SL hit? ¿Early exit?
   - PnL actual vs. esperado
   - Slippage observado
2. Actualizar daily metrics
3. Anotar observaciones / anomalías

### Viernes 17:00 PM UTC (End of week)
1. Calcular semana Sharpe/Win Rate
2. Comparar con targets
3. Actualizar weekly report
4. Decidir si continuar o hacer ajustes

---

## 🎓 EJEMPLO TRADE PAPER TRADING

### Trade #1: Nov 17, 2025

**ENTRY (09:30 UTC)**
- Signal: V9v5 LONG
- Entry Price: $3,850.25
- Position Size: 1.02 ETH (2% risk = $127.34)
- TP Target: $3,885.45 (1.91% risk:reward)
- SL Target: $3,817.91

**MARKET MOVEMENT**
- 10:00 UTC: $3,852.10 (small +)
- 11:00 UTC: $3,868.50 (approaching TP)
- 12:00 UTC: $3,882.10 (near TP)
- 13:00 UTC: $3,887.20 (TP HIT!)

**EXIT (13:15 UTC)**
- Exit Price: $3,886.95
- Exit Type: TP Hit
- Actual Slippage: -$2.50 (0.07%)
- Actual PnL: +$37.13
- Backtest Expected: +$42.20
- Variance: -12% (acceptable)

**OBSERVATION**
- Slippage lower than expected ✅
- Exit timing matched algorithm ✅
- Trade behavior = backtest ✅

---

## 🚀 TRANSICIÓN A LIVE TRADING

### Requisitos para Go-Live:
```
✅ Paper trading > 4 semanas completas
✅ Win rate 50-65% (en rango)
✅ Sharpe > 8 (vs backtest 14.84)
✅ Max drawdown < -30% (vs backtest -26.63%)
✅ Profit factor > 1.4 (vs backtest 1.87)
✅ Slippage real < 0.3% (vs assumed 0.05%)
✅ No Red Flags activadas
✅ Trader prepared psicológicamente
```

### Initial Live Capital
```
Recomendación: $1,000 USD

Justificación:
- 10% de total backtest capital
- Riesgo manejable para aprender
- Permite 2-3% drawdown = $200-300
- Suficiente para generar 5-15 trades/mes
- Escalar a $5k-10k después de 3 meses exitosos
```

---

## 📞 TROUBLESHOOTING RÁPIDO

| Problema | Solución Rápida |
|----------|-----------------|
| Muy pocas trades | Mercado lateral, cambiar a V8 |
| Win rate baja | Esperar 2 semanas más (muestra pequeña) |
| Slippage alto | Reducir position size 50% |
| SL hit frecuente | Aumentar SL multiplier 2.0 → 2.5 |
| TP nunca hit | Reducir TP multiplier 3.0 → 2.0 |
| Capital sube muy lento | NORMAL en paper trading (muestra pequeña) |

---

**Generado por:** Claude Code
**Fecha:** Noviembre 10, 2025
**Estado:** Listo para implementar

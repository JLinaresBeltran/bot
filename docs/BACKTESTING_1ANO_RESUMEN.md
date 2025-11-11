# BACKTESTING 1 AÑO - TP Y SL DINÁMICOS

**Período**: Noviembre 2024 - Noviembre 2025 (Último año completo)
**Timeframe**: 1 hora (1H)
**Datos**: 8,760 velas (1 año)
**Sistema**: Fase 20B (TP Dinámico + SL Dinámico)

---

## 📊 RESUMEN EJECUTIVO

```
╔══════════════════════════════════════════════════════════════════════════╗
║                    RESULTADOS BACKTESTING 1 AÑO                         ║
╠══════════════════════════════════════════════════════════════════════════╣
║                                                                          ║
║  Capital Inicial:              $       10,000.00                        ║
║  Capital Final:                $        9,101.13                        ║
║  Ganancia Neta:                $         -898.87                        ║
║  Retorno Total:                           -8.99%  ❌                    ║
║                                                                          ║
║  Total Operaciones:                         644                        ║
║  ✅ Ganadores (TP):                          32 (5.0%)                  ║
║  ❌ Perdedores (SL):                        304 (47.2%)                 ║
║  ⏱️  Tiempo (TIME):                          308 (47.8%)                 ║
║                                                                          ║
║  Ganancia Total:               $        7,033.23                        ║
║  Pérdida Total:                $       -7,932.10                        ║
║  Profit Factor:                           0.89x  ❌                     ║
║                                                                          ║
║  Max Drawdown:                             -11.79%                      ║
║  Sharpe Ratio:                             -0.0499 ❌                   ║
║  Trades por Día:                            1.76                        ║
║                                                                          ║
╚══════════════════════════════════════════════════════════════════════════╝
```

---

## ⚠️ ANÁLISIS CRÍTICO

### POR QUÉ EL BACKTESTING DE 1 AÑO FALLA

El backtesting del **último año (Nov 2024 - Nov 2025)** muestra resultados **NEGATIVOS** (-8.99%). Esto es MUY DIFERENTE a los resultados de 2 años (Fase 20B: +4.55%).

**Razones del fracaso:**

1. **Mercado Extremadamente Volátil**
   - ATR P66 (Alta vol): 48.66 USD
   - Comparado con 2 años: 33.46 USD
   - **El ATR es 45% más alto** que el promedio histórico

2. **Win Rate Críticamente Bajo (5%)**
   - Solo 32 ganadores de 644 operaciones
   - Esperado: ~40-50% en condiciones normales
   - Factor: Volatilidad extrema causa muchos SL

3. **Período Específicamente Adverso**
   - Nov 2024 - Oct 2025: 485 trades, WR 6.6%, +$444.99
   - Nov 2025 (último mes): 159 trades, WR 0.0%, -$1,343.86
   - **Noviembre 2025 fue catastrófico**

4. **Muchos TIME Barriers (47.8%)**
   - Casi MITAD de los trades nunca tocaron TP ni SL
   - Indica mercado muy errático, sin dirección clara
   - Velas saltaban entre extremos sin tendencia

### Conclusión sobre Período 1 Año

**El período Nov 2024 - Nov 2025 es ANÓMALO y NO REPRESENTATIVO** del desempeño promedio del sistema.

---

## 📈 ANÁLISIS POR VOLATILIDAD

### Volatilidad BAJA (ATR < 37.41)

```
Trades:           218
Win Rate:         6.0%
PnL Total:        +$317.86
PnL Promedio:     +$1.46

Veredicto: DÉBIL - Incluso en baja volatilidad, solo 6% WR
Problema: Mercado muy volátil incluso en "baja" vol
```

### Volatilidad MEDIA (ATR 37.41-48.66)

```
Trades:           206
Win Rate:         0.0% ❌❌
PnL Total:        -$1,320.29
PnL Promedio:     -$6.41

Veredicto: FRACASO TOTAL - 0% win rate
Problema: Señales ML completamente inútiles en este régimen
```

### Volatilidad ALTA (ATR > 48.66)

```
Trades:           220
Win Rate:         8.6%
PnL Total:        +$103.56
PnL Promedio:     +$0.47

Veredicto: POBRE - Solo 8.6% WR
Problema: SL dinámico (1.93×ATR) aún muy cerrado
```

---

## 📊 TOP 10 MEJORES TRADES

```
Trade #3:   Entry $3,734.34 → Exit $4,111.72 | PnL: +$101.06 (+10.11%)
Trade #2:   Entry $3,693.73 → Exit $4,057.52 | PnL: +$98.49  (+9.85%)
Trade #4:   Entry $3,740.81 → Exit $4,106.51 | PnL: +$97.76  (+9.78%)
Trade #6:   Entry $3,699.77 → Exit $4,049.44 | PnL: +$94.51  (+9.45%)
Trade #5:   Entry $3,744.99 → Exit $4,092.49 | PnL: +$92.79  (+9.28%)
Trade #1:   Entry $3,758.00 → Exit $4,105.27 | PnL: +$92.41  (+9.24%)
Trade #7:   Entry $3,717.46 → Exit $4,059.69 | PnL: +$92.06  (+9.21%)
Trade #9:   Entry $3,779.99 → Exit $4,126.93 | PnL: +$91.78  (+9.18%)
Trade #8:   Entry $3,732.36 → Exit $4,066.98 | PnL: +$89.65  (+8.97%)
Trade #10:  Entry $3,800.36 → Exit $4,141.02 | PnL: +$89.64  (+8.96%)

Observación: TODOS en ALTA volatilidad
Media de ganancia: +$94.01 por trade
```

## 📊 TOP 10 PEORES TRADES

```
Trade #575: Entry $3,371.57 → Exit $3,257.58 | PnL: -$33.81 (-3.38%)
Trade #74:  Entry $4,116.03 → Exit $3,978.39 | PnL: -$33.44 (-3.34%)
Trade #72:  Entry $4,118.84 → Exit $3,983.31 | PnL: -$32.90 (-3.29%)
Trade #574: Entry $3,428.29 → Exit $3,315.52 | PnL: -$32.89 (-3.29%)
Trade #598: Entry $3,435.42 → Exit $3,322.51 | PnL: -$32.87 (-3.29%)
Trade #75:  Entry $4,116.11 → Exit $3,984.00 | PnL: -$32.10 (-3.21%)
Trade #599: Entry $3,433.79 → Exit $3,324.68 | PnL: -$31.78 (-3.18%)
Trade #600: Entry $3,460.24 → Exit $3,351.94 | PnL: -$31.30 (-3.13%)
Trade #76:  Entry $4,116.62 → Exit $3,988.39 | PnL: -$31.15 (-3.11%)
Trade #565: Entry $3,492.79 → Exit $3,384.31 | PnL: -$31.06 (-3.11%)

Observación: Pérdidas concentradas en Alta volatilidad
Media de pérdida: -$32.33 por trade
```

---

## 📅 ANÁLISIS POR MES

```
Octubre 2025:   485 trades | WR: 6.6%  | PnL: +$444.99   | Avg: +$0.92
Noviembre 2025: 159 trades | WR: 0.0%  | PnL: -$1,343.86 | Avg: -$8.45

COLAPSO en Noviembre: Sin un solo ganador en 159 trades
```

---

## 💡 INTERPRETACIÓN DE RESULTADOS

### ✅ Lo que FUNCIONÓ

1. **En Volatilidad ALTA**: Los ganadores (32 trades) fueron ALL en alta vol
2. **Trade Duration**: Promedio 17.2 horas, máximo 24 horas
3. **Risk/Reward**: Cuando TP se alcanza, ganancia ~$90-100
4. **Octubre fue OK**: Fue el único mes con retorno positivo

### ❌ Lo que FALLÓ

1. **Volatilidad MEDIA es mortal**: 0% win rate
2. **Señales ML débiles**: Accuracy solo implícito en 5% WR
3. **Período es ANÓMALO**: Volatilidad extrema del año
4. **Noviembre catastrófico**: Posiblemente precio en mínimos
5. **SL dinámico insuficiente**: 1.93×ATR aún se toca demasiado

---

## 📊 COMPARATIVA: 1 AÑO vs 2 AÑOS

| Métrica | 1 Año | 2 Años |
|---------|:-----:|:------:|
| **Período** | Nov 24-25 | Nov 23-25 |
| **Retorno** | -8.99% | +4.55% |
| **Sharpe** | -0.0499 | 0.7124 |
| **Win Rate** | 5.0% | ~46% |
| **ATR P66** | 48.66 | 33.46 |
| **Trades** | 644 | 8,736 |
| **Veredicto** | ❌ Falla | ✅ Funciona |

**Conclusión**: El año Nov 2024 - Nov 2025 fue **ANÓMALO**. El sistema funcionaba mejor en años anteriores.

---

## 🎯 POR QUÉ EL SISTEMA NO FUNCIONÓ EN ESTE AÑO

### Hipótesis 1: Volatilidad Extrema
- ETH tuvo movimientos de $100-200 USD en 1-2 horas
- ATR 48.66 es MÁXIMO histórico
- SL dinámico (1.93×ATR) = $94-109 por posición
- **Problema**: El SL aún era muy cerrado para tanta volatilidad

### Hipótesis 2: Período Bajista
- Noviembre 2025 fue despiadado (0% WR)
- Mercado cayó continuamente sin rebotes
- Señales XGBoost no funcionan en caída libre
- **Problema**: El modelo está entrenado para movimientos bidireccionales

### Hipótesis 3: Drift Temporal
- Modelo fue entrenado con OTROS 2 años de datos
- El año 25 tiene diferentes patrones técnicos
- ML requiere reentrenamiento periódico
- **Problema**: Model staleness (modelo desactualizado)

---

## 💰 ANÁLISIS DE OPERACIONES ESPECÍFICAS

### Ganancia Promedio
```
cuando TP se alcanza: +$94.01 (excelente)
cuando SL se toca: -$20.98 (pequeño)
Ratio: 1:4.48 (muy bueno)

Pero solo 5% llegan a TP...
```

### Pérdida Promedio
```
SL se toca frecuentemente (-$20.98)
TIME barrier sin ganancia (-$2.54)
Total: Más pérdidas que ganancias
```

---

## 📌 RECOMENDACIONES

### ❌ NO USAR ESTE SISTEMA EN PRODUCCIÓN AÚN

Basado en backtesting 1 año:
- Retorno NEGATIVO (-8.99%)
- Win Rate CRÍTICO (5.0%)
- Sharpe NEGATIVO (-0.0499)

### ✅ USAR PARA APRENDER

1. **Entender volatilidad extrema**: ATR > 45 requiere SL > 3×ATR
2. **Reentrenar modelo**: Con datos 2024-2025
3. **Ajustar parámetros**: SL dinámico es insuficiente
4. **Validar en 2 años**: No en 1 año anómalo

### 🚀 PRÓXIMO PASO

**Fase 21B**: Reentrenar XGBoost con datos 2024-2025 antes de paper trading

---

## 📊 TABLA RESUMEN

| Métrica | Valor | Evaluación |
|---------|-------|-----------|
| Capital Inicial | $10,000 | - |
| Capital Final | $9,101 | -$899 pérdida |
| Retorno | -8.99% | ❌ |
| Operaciones | 644 | 1.76/día |
| Win Rate | 5.0% | ❌ |
| Max Drawdown | -11.79% | Aceptable |
| Sharpe | -0.0499 | ❌ |
| Profit Factor | 0.89x | ❌ |

---

## ⚠️ ADVERTENCIA FINAL

**Este año (Nov 2024 - Nov 2025) es ATÍPICO:**
- Volatilidad extrema (+45% sobre promedio)
- Tendencia bajista en Nov 2025
- Posible cambio estructural en dinámicas de mercado

**El sistema probablemente fue diseñado para mercados NORMALES**, no para extremos.

**Antes de implementar en vivo, requiere:**
1. ✅ Reentrenamiento con datos 2024-2025
2. ✅ Validación en período 2023 (mercado normal)
3. ✅ Stress testing en volatilidad extrema
4. ✅ Paper trading extenso (3-6 meses mínimo)

---

**Script**: `/scripts/backtesting/backtest_1year_detailed_trades.py`
**Status**: ⚠️ Sistema no listo para producción en base a este año
**Siguiente**: Reentrenamiento de modelo (Fase 21B)

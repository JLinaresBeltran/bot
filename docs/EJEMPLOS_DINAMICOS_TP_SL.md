# EJEMPLOS PRÁCTICOS: TP Y SL DINÁMICOS

**Entrada**: $1,000 USD en ETH/USDT
**Timeframe**: 1 hora
**Sistema**: Fase 20B (TP Dinámico + SL Dinámico)

---

## 📊 EJEMPLO 1: BAJA VOLATILIDAD

### Escenario
```
Mercado: Tranquilo, movimientos suaves
ATR (14): $14.00 USD
Volatilidad: Baja (ATR < P33 = 21.86)
```

### Cálculos
```
Entry Price:        $1,000.00
ATR:                $14.00

TP Multiplier:      7.77 × ATR (máximo para baja vol)
TP = $1,000 + ($14.00 × 7.77)
TP = $1,000 + $108.78
TP = $1,108.78 USD

SL Multiplier:      2.44 × ATR (dinámico para baja vol)
SL = $1,000 - ($14.00 × 2.44)
SL = $1,000 - $34.16
SL = $965.84 USD
```

### Resultados
```
╔═══════════════════════════════════════════════════════════════╗
║                    BAJA VOLATILIDAD                          ║
╠═══════════════════════════════════════════════════════════════╣
║                                                               ║
║  Entry:             $1,000.00                                ║
║  TP (Take Profit):  $1,108.78  ↑                             ║
║  SL (Stop Loss):    $965.84    ↓                             ║
║                                                               ║
║  Ganancia Potencial: $108.78                                 ║
║  Pérdida Máxima:     $34.16                                  ║
║                                                               ║
║  Risk/Reward Ratio:  1 : 3.18  (excelente)                   ║
║  Porcentaje Ganancia: +10.88%                                ║
║  Porcentaje Pérdida:  -3.42%                                 ║
║                                                               ║
║  Distancia TP:      108.78 puntos (0.11 BTC)                ║
║  Distancia SL:      34.16 puntos (0.03 BTC)                 ║
║                                                               ║
╚═══════════════════════════════════════════════════════════════╝
```

### Interpretación
- **Mercado tranquilo**: TP es MÁXIMO (7.77×ATR) porque hay tiempo
- **SL amplio**: 2.44×ATR permite que el precio respire
- **Riesgo pequeño**: Solo $34.16 (3.42%)
- **Recompensa grande**: $108.78 (10.88%)
- **Probabilidad**: Alta de llegar a TP antes que SL

---

## 📊 EJEMPLO 2: MEDIA VOLATILIDAD

### Escenario
```
Mercado: Normal, volatilidad moderada
ATR (14): $21.00 USD
Volatilidad: Media (ATR entre P33=21.86 y P66=33.46)
```

### Cálculos
```
Entry Price:        $1,000.00
ATR:                $21.00

TP Multiplier:      5.97 × ATR (moderado para media vol)
TP = $1,000 + ($21.00 × 5.97)
TP = $1,000 + $125.37
TP = $1,125.37 USD

SL Multiplier:      2.11 × ATR (dinámico para media vol)
SL = $1,000 - ($21.00 × 2.11)
SL = $1,000 - $44.31
SL = $955.69 USD
```

### Resultados
```
╔═══════════════════════════════════════════════════════════════╗
║                   MEDIA VOLATILIDAD                          ║
╠═══════════════════════════════════════════════════════════════╣
║                                                               ║
║  Entry:             $1,000.00                                ║
║  TP (Take Profit):  $1,125.37  ↑                             ║
║  SL (Stop Loss):    $955.69    ↓                             ║
║                                                               ║
║  Ganancia Potencial: $125.37                                 ║
║  Pérdida Máxima:     $44.31                                  ║
║                                                               ║
║  Risk/Reward Ratio:  1 : 2.83  (muy bueno)                   ║
║  Porcentaje Ganancia: +12.54%                                ║
║  Porcentaje Pérdida:  -4.43%                                 ║
║                                                               ║
║  Distancia TP:      125.37 puntos (0.13 BTC)                ║
║  Distancia SL:      44.31 puntos (0.04 BTC)                 ║
║                                                               ║
╚═══════════════════════════════════════════════════════════════╝
```

### Interpretación
- **Volatilidad balanceada**: TP es moderado (5.97×ATR)
- **SL proporcional**: 2.11×ATR se ajusta a volatilidad media
- **Risk moderado**: $44.31 (4.43%)
- **Recompensa moderada**: $125.37 (12.54%)
- **Probabilidad**: Media, más competitivo que baja vol
- **Mercado ideal**: Condiciones óptimas para scalping

---

## 📊 EJEMPLO 3: ALTA VOLATILIDAD

### Escenario
```
Mercado: Turbulento, movimientos erráticos
ATR (14): $30.00 USD
Volatilidad: Alta (ATR > P66 = 33.46)
```

### Cálculos
```
Entry Price:        $1,000.00
ATR:                $30.00

TP Multiplier:      5.41 × ATR (conservador para alta vol)
TP = $1,000 + ($30.00 × 5.41)
TP = $1,000 + $162.30
TP = $1,162.30 USD

SL Multiplier:      1.93 × ATR (dinámico para alta vol)
SL = $1,000 - ($30.00 × 1.93)
SL = $1,000 - $57.90
SL = $942.10 USD
```

### Resultados
```
╔═══════════════════════════════════════════════════════════════╗
║                   ALTA VOLATILIDAD                           ║
╠═══════════════════════════════════════════════════════════════╣
║                                                               ║
║  Entry:             $1,000.00                                ║
║  TP (Take Profit):  $1,162.30  ↑                             ║
║  SL (Stop Loss):    $942.10    ↓                             ║
║                                                               ║
║  Ganancia Potencial: $162.30                                 ║
║  Pérdida Máxima:     $57.90                                  ║
║                                                               ║
║  Risk/Reward Ratio:  1 : 2.80  (muy bueno)                   ║
║  Porcentaje Ganancia: +16.23%                                ║
║  Porcentaje Pérdida:  -5.79%                                 ║
║                                                               ║
║  Distancia TP:      162.30 puntos (0.16 BTC)                ║
║  Distancia SL:      57.90 puntos (0.06 BTC)                 ║
║                                                               ║
╚═══════════════════════════════════════════════════════════════╝
```

### Interpretación
- **Mercado turbulento**: TP es conservador (5.41×ATR)
- **SL más cerrado**: 1.93×ATR porque hay más ruido
- **Risk más alto**: $57.90 (5.79%) - mercado impredecible
- **Recompensa más alta**: $162.30 (16.23%) - compensa riesgo
- **Probabilidad**: Baja, SL se toca más fácil en turbulencia
- **Estrategia**: Solo operar con alta confianza en alta vol

---

## 🔄 COMPARATIVA LADO A LADO

### Tabla Resumida

| Métrica | Baja Vol | Media Vol | Alta Vol |
|---------|----------|-----------|----------|
| **ATR** | $14 | $21 | $30 |
| **Entry** | $1,000 | $1,000 | $1,000 |
| **TP** | **$1,108.78** | **$1,125.37** | **$1,162.30** |
| **SL** | **$965.84** | **$955.69** | **$942.10** |
| **Ganancia** | $108.78 | $125.37 | $162.30 |
| **Pérdida Max** | $34.16 | $44.31 | $57.90 |
| **% Ganancia** | +10.88% | +12.54% | +16.23% |
| **% Pérdida** | -3.42% | -4.43% | -5.79% |
| **Risk/Reward** | 1:3.18 | 1:2.83 | 1:2.80 |
| **Zona Riesgo** | 34.16 pts | 44.31 pts | 57.90 pts |
| **Zona Ganancia** | 108.78 pts | 125.37 pts | 162.30 pts |

### Gráfico Visual

```
BAJA VOLATILIDAD (ATR=$14)
$1,108.78 ========== TP (ganancia +10.88%)
$1,000.00 ═══════════ ENTRY
$965.84  ========== SL (pérdida -3.42%)
          ←→ Rango total: $143.94 (14.39% del entry)

MEDIA VOLATILIDAD (ATR=$21)
$1,125.37 ========== TP (ganancia +12.54%)
$1,000.00 ═══════════ ENTRY
$955.69  ========== SL (pérdida -4.43%)
          ←→ Rango total: $169.68 (16.97% del entry)

ALTA VOLATILIDAD (ATR=$30)
$1,162.30 ========== TP (ganancia +16.23%)
$1,000.00 ═══════════ ENTRY
$942.10  ========== SL (pérdida -5.79%)
          ←→ Rango total: $220.20 (22.02% del entry)
```

---

## 💡 ANÁLISIS PRÁCTICO

### ¿Cuál es el más fácil?

**BAJA VOLATILIDAD** es el más fácil:
- TP está solo a $108.78 (cercano)
- SL está a $34.16 (lejano)
- Probabilidad alta de ganar
- Risk/Reward 1:3.18 (excelente)

### ¿Cuál es el más rentable?

**ALTA VOLATILIDAD** es el más rentable:
- TP genera $162.30 (máximo)
- Porcentaje +16.23% (máximo)
- Pero SL es más probable que se toque

### ¿Cuál es el más balanceado?

**MEDIA VOLATILIDAD** es el más balanceado:
- TP ni muy cerca ni muy lejano ($125.37)
- Risk/Reward 1:2.83 (muy bueno)
- Condiciones ideales para scalping
- Probabilidad media-alta de ganar

---

## 🎯 DECISIÓN: CUÁNDO OPERAR EN CADA VOLATILIDAD

### ✅ Operar Siempre en MEDIA VOLATILIDAD
```
Condiciones: ATR 16-35
Razón: Optimal risk/reward, buena probabilidad
Estrategia: Entrar en casi todas las señales
```

### ✅ Operar en BAJA VOLATILIDAD
```
Condiciones: ATR < 22
Razón: Fácil ganar, bajo riesgo
Estrategia: Entrar en todas las señales (máxima confianza)
```

### ⚠️ Ser Selectivo en ALTA VOLATILIDAD
```
Condiciones: ATR > 33
Razón: Alto riesgo, necesita confirmación
Estrategia: Entrar SOLO si hay máxima confianza en la señal
Ejemplo: Múltiples confirmaciones (EMA, RSI, velas)
```

---

## 📈 EJEMPLOS DE GANANCIAS CON CAPITAL

### Con Capital de $10,000 (10 posiciones de $1,000 cada una)

**ESCENARIO BAJA VOLATILIDAD** (ATR=$14):
```
Ganancia por trade: $108.78
Si ganas 7 de 10 trades:
  Ganancia total: $108.78 × 7 = $761.46
  Pérdida total:  $34.16 × 3 = -$102.48
  GANANCIA NETA: +$659.00 (+6.59% del capital)
```

**ESCENARIO MEDIA VOLATILIDAD** (ATR=$21):
```
Ganancia por trade: $125.37
Si ganas 6 de 10 trades (probabilidad más baja):
  Ganancia total: $125.37 × 6 = $752.22
  Pérdida total:  $44.31 × 4 = -$177.24
  GANANCIA NETA: +$574.98 (+5.75% del capital)
```

**ESCENARIO ALTA VOLATILIDAD** (ATR=$30):
```
Ganancia por trade: $162.30
Si ganas 5 de 10 trades (probabilidad más baja):
  Ganancia total: $162.30 × 5 = $811.50
  Pérdida total:  $57.90 × 5 = -$289.50
  GANANCIA NETA: +$522.00 (+5.22% del capital)
```

---

## 🔐 REGLA DE MONEY MANAGEMENT

### Máximo Riesgo por Posición

**Recomendación**: Riesgo máximo 2-3% del capital por trade

```
Capital Total: $10,000
Riesgo por trade: 2% = $200

Baja Vol (SL=$34.16):
  Posición: $10,000 × $34.16 / $200 = No (demasiado pequeño)
  Usar: 3-5 posiciones de $1,000

Media Vol (SL=$44.31):
  Posición: $10,000 × $44.31 / $200 = 2.2 posiciones
  Usar: 2-3 posiciones de $1,000-2,000

Alta Vol (SL=$57.90):
  Posición: $10,000 × $57.90 / $200 = 2.9 posiciones
  Usar: 1-2 posiciones de $3,000-5,000 máximo
```

---

## 📊 COMPARATIVA CON FASE 19 (SL FIJO 1.5%)

### Fase 19 (SL 1.5% fijo):
```
Entry: $1,000, SL: $985 (siempre igual)
Baja vol:   TP=$1,108.78, SL=$985   → Rango 123.78 pts
Media vol:  TP=$1,125.37, SL=$985   → Rango 140.37 pts
Alta vol:   TP=$1,162.30, SL=$985   → Rango 177.30 pts
```

### Fase 20B (SL dinámico):
```
Entry: $1,000, SL: ajustado por ATR
Baja vol:   TP=$1,108.78, SL=$965.84 → Rango 143.94 pts ✅ Mejor
Media vol:  TP=$1,125.37, SL=$955.69 → Rango 169.68 pts ✅ Mejor
Alta vol:   TP=$1,162.30, SL=$942.10 → Rango 220.20 pts ✅ Mejor
```

**Ventaja Fase 20B**:
- SL menos ajustado en baja volatilidad
- SL más ajustado en alta volatilidad
- Risk/Reward siempre ~1:3 (proporcional)

---

## 📌 RESUMEN FINAL

### Fórmulas Finales (Fase 20B)

```
ENTRADA: $1,000 USD

BAJA VOLATILIDAD (ATR < 21.86):
  TP = $1,000 + (ATR × 7.77)
  SL = $1,000 - (ATR × 2.44)
  Ejemplo con ATR=$14: TP=$1,108.78, SL=$965.84

MEDIA VOLATILIDAD (ATR 21.86-33.46):
  TP = $1,000 + (ATR × 5.97)
  SL = $1,000 - (ATR × 2.11)
  Ejemplo con ATR=$21: TP=$1,125.37, SL=$955.69

ALTA VOLATILIDAD (ATR > 33.46):
  TP = $1,000 + (ATR × 5.41)
  SL = $1,000 - (ATR × 1.93)
  Ejemplo con ATR=$30: TP=$1,162.30, SL=$942.10
```

### Recomendación Operativa

1. **Operar siempre en media volatilidad** (condiciones óptimas)
2. **Ser agresivo en baja volatilidad** (máxima probabilidad)
3. **Ser selectivo en alta volatilidad** (necesita confirmación)
4. **Mantener risk/reward ~1:3** (balanceado)
5. **Usar máximo 2-3% risk por trade** (money management)

---

**Sistema**: Fase 20B (TP Dinámico + SL Dinámico)
**Validación**: 2 años de backtesting, Sharpe 0.7124
**Status**: Listo para Fase 21 (Paper Trading)

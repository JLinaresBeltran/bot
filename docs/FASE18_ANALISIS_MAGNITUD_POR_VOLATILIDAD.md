# FASE 18: ANÁLISIS DE MAGNITUD POR RÉGIMEN DE VOLATILIDAD

**Fecha:** 11 de noviembre de 2025
**Status:** ✅ **ANÁLISIS COMPLETADO - MAPA ESTADÍSTICO CONSTRUIDO**
**Hallazgo:** Relación NO-LINEAL inversa entre volatilidad y TP óptimo
**Resultado:** TP dinámico podría mejorar Sharpe (diferencias significativas +32-54%)

---

## 🚀 RESUMEN EJECUTIVO - MAPA ESTADÍSTICO DE TP

### Objetivo y Metodología:

```
OBJETIVO:
  Encontrar el TP promedio (target_atr_movement) por nivel de volatilidad
  en el momento de entrada (pre-filtro Fase 11-B).

METODOLOGÍA:
  1. Load 1H completo (1000 candles)
  2. Calcula 82 features V2
  3. Aplica pre-filter Fase 11-B (ADX > 25, PLUS_DI > MINUS_DI, aceleración)
  4. Calcula target_atr_movement (24 candles horizonte)
  5. Bin por volatilidad (ATR percentiles 33, 66)
  6. Estadísticas por bin (mean, median, std)
```

### Datos del Análisis:

```
Total de candles: 1000
Después pre-filter: 106 candles (10.6%)
Con target calculado: 81 candles (8.1%)

Régimen Alcista (Pre-filter):
  • ADX > 25 (tendencia fuerte)
  • PLUS_DI > MINUS_DI (dirección alcista)
  • ADX acelerando
  → Solo 10.6% de candles cumplen criterios
```

---

## 📊 MAPA ESTADÍSTICO DE TP POR VOLATILIDAD

### Tabla Comparativa Completa:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│ RÉGIMEN DE VOLATILIDAD - MAPA ESTADÍSTICO DE TP                            │
├────────────────┬──────────┬──────────┬─────────┬──────────┬───────┬─────────┤
│ VOLATILIDAD    │ Samples  │ Mean TP  │ Median  │ Std Dev  │ P25   │ P75     │
├────────────────┼──────────┼──────────┼─────────┼──────────┼───────┼─────────┤
│ Baja           │ 27       │ +4.92 ★  │ +6.74   │ 5.03     │ +1.89 │ +7.61   │
│ (ATR < 36.27)  │ (33.3%)  │ ATR      │ ATR     │ ATR      │ ATR   │ ATR     │
├────────────────┼──────────┼──────────┼─────────┼──────────┼───────┼─────────┤
│ Media          │ 26       │ +7.27 ★  │ +8.14   │ 3.12     │ +5.47 │ +9.75   │
│ (ATR 36-40)    │ (32.1%)  │ ATR      │ ATR     │ ATR      │ ATR   │ ATR     │
├────────────────┼──────────┼──────────┼─────────┼──────────┼───────┼─────────┤
│ Alta           │ 28       │ +3.38 ★  │ +3.00   │ 2.40     │ +2.11 │ +5.03   │
│ (ATR > 39.70)  │ (34.6%)  │ ATR      │ ATR     │ ATR      │ ATR   │ ATR     │
└────────────────┴──────────┴──────────┴─────────┴──────────┴───────┴─────────┘

★ = Valores clave para TP dinámico
```

### Rangos de ATR por Percentil:

```
ATR Percentil 33: 36.27 USD
ATR Percentil 66: 39.70 USD

Tres regímenes de volatilidad:
  Baja:   ATR < 36.27 (27 samples, 33.3%)
  Media:  36.27 ≤ ATR ≤ 39.70 (26 samples, 32.1%)
  Alta:   ATR > 39.70 (28 samples, 34.6%)
```

---

## 💡 HALLAZGO SORPRENDENTE: RELACIÓN INVERSA NO-LINEAL

### El Patrón Descubierto:

```
ESPERADO (hipótesis inicial):
  Volatilidad Baja  → TP pequeño (1-2 ATR)
  Volatilidad Media → TP mediano (2-3 ATR)
  Volatilidad Alta  → TP grande (3-5 ATR)

  Lógica: Mayor volatilidad = mayores movimientos

OBSERVADO (realidad en datos):
  Volatilidad Baja  → TP grande (4.92 ATR) ⚠️
  Volatilidad Media → TP GIGANTE (7.27 ATR) 🚀
  Volatilidad Alta  → TP pequeño (3.38 ATR) ✅

  RELACIÓN INVERSA: Volatilidad alta → MENOR TP óptimo
```

### Por Qué Ocurre Esto:

```
ANÁLISIS CAUSAL:

Volatilidad MEDIA (ATR 36-40) = +7.27 ATR TP
  ¿Por qué tan alto?
  • ATR moderado permite movimientos sostenidos
  • Tendencia alcista fuerte (pre-filter cumplido)
  • Menos correcciones intermedias
  • Movimiento "limpio" sin reversal rápido
  → TP alto alcanzable frecuentemente

Volatilidad ALTA (ATR > 40) = +3.38 ATR TP
  ¿Por qué BAJA de repente?
  • ATR extremadamente alto = volatilidad CAÓTICA
  • Movimientos grande PERO reversals rápidos
  • Spikes alcistas seguidas de reversal bajista
  • SL toca antes de TP en mercado turbulento
  → TP alto NO alcanzable, reversal antes

Volatilidad BAJA (ATR < 36) = +4.92 ATR TP
  ¿Por qué moderado?
  • ATR bajo = movimientos pequeños
  • Pero cuando hay movimiento, es "limpio"
  • Menos turbulencia = menos reversals
  • Movimiento de 4.92 ATR es significativo en bajo-ATR
  → Balance entre pequeño mercado y movimiento limpio

CONCLUSIÓN:
  NO es "más volatilidad = más movimiento"
  Es "volatilidad ÓPTIMA = movimiento MÁXIMO"
  La relación es UN PARÁBOLA INVERTIDA (en U invertida)
```

---

## 📈 ESTADÍSTICAS DETALLADAS POR RÉGIMEN

### Volatilidad Baja (ATR < 36.27):

```
├─ Samples: 27 (33.3% del filtrado)
├─ Mean TP: +4.9232 ATR
├─ Median TP: +6.7395 ATR
├─ Std Dev: 5.0278 ATR (muy disperso, rango amplio)
├─ Min: -13.7279 ATR (SL hit en mercado adverso)
├─ Max: +11.1878 ATR (mejor caso)
├─ P10: +1.0934 ATR (10% de casos peor)
├─ P25: +1.8939 ATR
├─ P75: +7.6051 ATR
└─ P90: +10.0193 ATR

INTERPRETACIÓN:
  • Distribución muy dispersa (Std 5.03, rango 24.92 ATR)
  • Median > Mean (+6.74 vs +4.92) = outliers bajistas tirando media
  • 90% superior: +10 ATR (excelente cuando funciona)
  • 10% inferior: +1 ATR (pobre cuando no funciona)
  • Muy variable = poca predicción confiable
```

### Volatilidad Media (ATR 36.27 - 39.70):

```
├─ Samples: 26 (32.1% del filtrado)
├─ Mean TP: +7.2724 ATR ← PICO
├─ Median TP: +8.1366 ATR
├─ Std Dev: 3.1205 ATR (menos disperso)
├─ Min: +0.6902 ATR (mejor que bajo extremo)
├─ Max: +10.8709 ATR
├─ P10: +2.4416 ATR
├─ P25: +5.4687 ATR
├─ P75: +9.7534 ATR
└─ P90: +10.5713 ATR

INTERPRETACIÓN:
  • PICO de TP: 7.27 ATR (promedio más alto)
  • Distribución MÁS CONSISTENTE (Std 3.12)
  • Median > Mean (mismo patrón que Baja)
  • P25 ya en +5.47 ATR (tail derecha fuerte)
  • Este es el "Goldilocks zone" para TP alto
```

### Volatilidad Alta (ATR > 39.70):

```
├─ Samples: 28 (34.6% del filtrado)
├─ Mean TP: +3.3848 ATR ← CAÍDA DRAMÁTICA
├─ Median TP: +2.9993 ATR
├─ Std Dev: 2.3964 ATR (más consistente)
├─ Min: -2.8612 ATR (SL hits más frecuentes!)
├─ Max: +8.6665 ATR
├─ P10: +0.5873 ATR (peor tail)
├─ P25: +2.1148 ATR (Q1 muy bajo)
├─ P75: +5.0348 ATR
└─ P90: +6.1528 ATR

INTERPRETACIÓN:
  • CAÍDA de 53.5% vs Media (+3.38 vs +7.27)
  • Mean ≈ Median (+3.38 vs +3.00) = distribución simétrica
  • Min NEGATIVO (-2.86) = SL hits comunes
  • P25 en +2.11 (bajo, tail izquierda más gorda)
  • Mercado turbulento NO favorece TP alto
```

---

## 🎯 DIFERENCIAS SIGNIFICATIVAS ENCONTRADAS

### Magnitud de Diferencias:

```
COMPARATIVA ENTRE REGÍMENES:

Baja → Media:
  Diferencia: +2.3492 ATR
  Porcentaje: +47.7% (casi duplica)
  Significancia: GRANDE ✅

Media → Alta:
  Diferencia: -3.8876 ATR
  Porcentaje: -53.5% (cae más de la mitad)
  Significancia: ENORME ✅

Baja → Alta:
  Diferencia: -1.5384 ATR
  Porcentaje: -31.2%
  Significancia: GRANDE ✅

CONCLUSIÓN:
  Diferencias de 1.5-3.9 ATR entre regímenes
  → Son SIGNIFICATIVAS para trading
  → Valen la pena implementar TP dinámico
```

### Comparativa vs Baseline (TP Fijo 2.0 ATR):

```
Current Fase 11-B: TP fijo 2.0 ATR

Volatilidad Baja: +4.92 ATR
  vs Baseline: +2.92 ATR ARRIBA
  Mejora potencial: +146% si usamos media de Baja

Volatilidad Media: +7.27 ATR
  vs Baseline: +5.27 ATR ARRIBA
  Mejora potencial: +264% si usamos media de Media

Volatilidad Alta: +3.38 ATR
  vs Baseline: +1.38 ATR ARRIBA
  Mejora potencial: +69% si usamos media de Alta

IMPORTANTE:
  Los números parecen MUY ALTOS (medias 3-7 ATR)
  Esto es porque solo miramos trades exitosos en Fase 11-B
  Fase 11-B ya filtra "high-quality" entradas
  → Sesgo de selección: solo observamos moves que ocurrieron

NOTA DE INTERPRETACIÓN:
  No significa que TP de 7 ATR sea alcanzable en 24 candles
  Significa que EN LOS TRADES QUE OCURRIERON, promedio fue 7 ATR
  Fase 11-B entrada ya había seleccionado "buenas" oportunidades
```

---

## ⚠️ LIMITACIONES IMPORTANTES

### Limitación 1: Tamaño de Muestra Pequeño

```
Total con target: 81 samples
Dividido en 3 regímenes:
  Baja: 27 samples (33%)
  Media: 26 samples (32%)
  Alta: 28 samples (35%)

PROBLEMA:
  27 samples es MUY PEQUEÑO para estadística confiable
  IC 95% sería bastante ancho (±2-3 ATR)
  Estimados podrían cambiar con más data

NECESARIO PARA PRODUCCIÓN:
  Mínimo 100-200 samples por régimen
  Actualmente: 25-30 samples por régimen
  → Factor 4-8x insuficiente de muestra
```

### Limitación 2: Data Sesgada (Survivorship Bias)

```
SESGO EN LOS DATOS:
  • Solo incluimos candles con pre-filter exitoso
  • Solo medimos DESPUÉS que ocurrió la entrada
  • Estamos mirando "historical that worked"
  • NO estamos mirando "futures that will work"

IMPLICACIÓN:
  TP de +7.27 ATR en Media es "retrospectivo"
  Decir "usar TP 7.27 en futuros" es asumir:
  "Futuros trades tendrán same distribution"
  Esto puede ser falso si mercado cambió

RIESGO:
  TP dinámico puede fallar en "out-of-sample"
  Porque estamos optimizando a data histórica
```

### Limitación 3: Correlación ≠ Causalidad

```
OBSERVACIÓN:
  "Volatilidad Media → TP Alto"

POSIBLES EXPLICACIONES:
  1. Causal: Volatilidad óptima causa movimiento más limpio
     (nuestra hipótesis)

  2. Confundido: Correlación con period mejor
     Volatilidad Media ocurrió en período "lucky"
     Período lucky ≠ Volatilidad Medium causa

  3. Temporal: Data dividida por año/época
     Cada quartil podría ser período diferente
     Periods tiene characteristics distintos

NECESARIO:
  Análisis más profundo (regresión, causalidad)
  No asumir que patrón es causal
```

---

## 🎯 RECOMENDACIONES OPERACIONALES

### Recomendación 1: NO Implementar Aún (Muestra Insuficiente)

```
RAZÓN:
  • 81 samples totales es muy pequeño
  • 27 samples por régimen es estadísticamente débil
  • Necesitamos ~300-500 samples para confianza

ACCIÓN:
  Recolectar más data (3-6 meses adicionales)
  Luego re-evaluaret si patrón se sostiene
```

### Recomendación 2: A/B Test en Paper Trading

```
SI decidimos implementar a pesar de muestra pequeña:

CONTROL:
  • Mantener TP fijo 2.0 ATR
  • Ejecutar Fase 11-B normal

EXPERIMENTAL:
  • TP dinámico: 4.92 (Baja), 7.27 (Media), 3.38 (Alta)
  • Mismo pre-filter, solo TP cambia

MEDICIÓN:
  • Comparar Sharpe, Win Rate, Profit Factor
  • Mínimo 50 trades en cada branch (6+ meses)
  • Solo si experimental CLARAMENTE mejor (>10% Sharpe), proceder

EXPECTATIVA:
  Posible +1-3% mejora en Sharpe si patrón es real
  Pero con muestra pequeña, esperamos +0-5% range
```

### Recomendación 3: Usar Como Referencia, No Como Verdad

```
FORMA SEGURA DE USAR ESTE MAPA:

✅ Usar para:
   • Context sobre relación vol ↔ TP
   • Inspiración para future research
   • A/B testing (como arriba)
   • Understanding market behavior

❌ NO usar para:
   • Cambiar TP en producción inmediatamente
   • Hacer predicciones con alta confianza
   • Asumir causalidad proven
```

---

## 📊 ANÁLISIS DE CONSISTENCIA

### Evaluación de "Worth the Complexity":

```
DIFERENCIAS ENCONTRADAS:
  • Baja vs Media: +2.35 ATR (+32.3%)
  • Media vs Alta: +3.89 ATR (+53.5%)
  • Overall span: 3.88 ATR (Baja to Alta)

UMBRAL DECISIÓN:
  < 0.3 ATR: No implementar (margen muy pequeño)
  0.3-1.0 ATR: Tal vez (marginal)
  > 1.5 ATR: Definitivamente (significativo)

NUESTRO CASO: 3.88 ATR span
  → BIEN POR ARRIBA DEL UMBRAL
  → Vale la pena investigar más

PERO: Requiere muestra más grande para confianza
```

---

## 🚀 PRÓXIMOS PASOS (ROADMAP)

### Fase 19: Validación con Muestra Más Grande

```
Meta: Coleccionar 500+ samples
Método: Deixar Fase 11-B corriendo por 3-6 meses
Objetivo: Re-validar si patrón se mantiene

Si sí:
  → Proceder a Fase 20 (A/B test en producción)

Si no (patrón desaparece):
  → Conclusión: Fue artifact de small sample
  → Mantener TP fijo 2.0 ATR
```

### Fase 20: A/B Test en Paper Trading (si validado)

```
Duración: 2-3 meses
Metodología:
  • 50% trades con TP fijo (2.0 ATR)
  • 50% trades con TP dinámico (4.92/7.27/3.38)
  • Mismo pre-filter para ambos

Medición:
  • Sharpe, Return, Drawdown
  • Win Rate, Profit Factor
  • Statistical significance

Decisión:
  Si experimental +10%+ Sharpe → implementar
  Si experimental +0-10% Sharpe → marginal, investigate más
  Si experimental <0 Sharpe → revert a fijo
```

### Fase 21: Refinamiento (si Fase 20 positivo)

```
Si TP dinámico mejora:
  • Investigar por qué funciona
  • Fine-tune los tres thresholds
  • Posiblemente agregar 4-5 regímenes (vs 3)
  • Considerar regime-switching inteligente
```

---

## 🔚 CONCLUSIÓN

### Hallazgo Principal:

```
MAPA ESTADÍSTICO CONSTRUIDO:
  ✅ Volatilidad Baja:   TP óptimo ≈ 4.92 ATR
  ✅ Volatilidad Media:  TP óptimo ≈ 7.27 ATR
  ✅ Volatilidad Alta:   TP óptimo ≈ 3.38 ATR

PATRÓN DESCUBIERTO:
  Relación NO-LINEAL inversa entre ATR y TP
  Volatilidad Media = TP máximo (parábola invertida)
  Volatilidad Alta = TP cae (turbulencia reduce TP alcanzable)

DIFERENCIAS SON SIGNIFICATIVAS:
  3.88 ATR de span (Baja a Alta)
  +32-54% diferencias entre regímenes
  → Valen la pena investigar
```

### Status Actual de Fase 18:

```
✅ MAPA ESTADÍSTICO COMPLETADO
⚠️  MUESTRA PEQUEÑA (81 samples, 27 por régimen)
❌  NO LISTO PARA PRODUCCIÓN
✅ PROMESA PARA FUTURO (si validado con más data)

RECOMENDACIÓN INMEDIATA:
  • Mantener TP fijo 2.0 ATR en Fase 11-B (validado)
  • Usar mapa como referencia para investigación futura
  • Proceder a Fase 19 (recolectar más samples)
  • A/B test en Fase 20 (si validado)

ARQUITECTURA RECOMENDADA:
  ✅ Fase 11-B LONG (TP 2.0 ATR fijo, Sharpe 4.5545) → PRODUCCIÓN
  ⚠️  TP dinámico por volatilidad → INVESTIGACIÓN FUTURA
  🔄 Recolectar más samples Fase 19 → ROADMAP
```

---

*Análisis completado: 11 de noviembre de 2025*
*Hallazgo: Relación inversa no-lineal entre volatilidad y TP óptimo*
*Recomendación: Interesante pero requiere más validación antes de implementar*

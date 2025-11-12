# TEST_INDEX - V5_Fibonacci

## Resumen de Pruebas

| Fecha | Test | Cambios | Sharpe | Resultado | Notas |
|-------|------|---------|--------|-----------|-------|
| 2025-11-12 | Fibonacci Features | +5 features Fibonacci | 1.09 | ✅ APROBADO | +32% vs V2 baseline |
| 2025-11-12 | Baseline Release | V5 (70 base + 5 Fibonacci) | 1.09 | ✅ REFERENCIA | Mejora significativa |

## Detalles

### Prueba: Fibonacci Features (2025-11-12)
- **Cambio:** Adición de 5 features de retracción Fibonacci
- **Features Nuevas:**
  - dist_to_fibo_0.382
  - dist_to_fibo_0.500
  - dist_to_fibo_0.618
  - fibo_range
  - price_position_in_swing
- **Lookback Period:** 100 candles para detectar swing high/low
- **Impacto:** Sharpe 0.82 → 1.09 (+32% vs V2)
- **Status:** ✅ Todas las 5 features seleccionadas en múltiples folds
- **Aprobado:** Versión final V5 con Fibonacci features

## Notas de Versión

- V5 fue el puente entre V2 baseline y los modelos especializados (V8, V9v5)
- Las 5 features de Fibonacci probaron ser consistentemente valiosas
- La adición de features sin sobreajuste fue la lección clave

---

**Actualización:** 12 Noviembre, 2025

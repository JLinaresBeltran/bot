# 📊 ESTRATEGIA DE TRAZABILIDAD Y TESTING - ESTRUCTURA PROPUESTA

## 🎯 Objetivo

Crear una estructura de carpetas y archivos que permita:
- ✅ Rastrear todas las pruebas/iteraciones de cada modelo
- ✅ Comparar fácilmente resultados entre versiones
- ✅ Histórico completo de optimizaciones
- ✅ Análisis detallado por fold, parámetro, feature
- ✅ Reproducibilidad de cualquier prueba anterior

---

## 📂 ESTRUCTURA PROPUESTA POR MODELO

```
results/models/[MODELO]/
├── README.md                              (Documentación principal)
├── FILTER_RELAXATION_ANALYSIS.md          (Análisis específico, si aplica)
├── backtest_10k_capital_results.csv       (Resultados backtest, si aplica)
│
├── model_metadata.json                    (NUEVO: Info del modelo actual)
├── training_log_latest.txt                (NUEVO: Log del último entrenamiento)
│
├── current/                               (NUEVA CARPETA: Versión en producción)
│   ├── V9v5_model.pkl                     (Modelo entrenado actual)
│   ├── V9v5_metrics.json                  (Métricas del modelo actual)
│   ├── feature_importance.json            (Importancia de features)
│   ├── training_config.json               (Parámetros usado en entrenamiento)
│   └── training_timestamp.txt             (Cuándo se entrenó)
│
├── versions/                              (NUEVA CARPETA: Histórico de versiones)
│   ├── v1_baseline/
│   │   ├── V9v5_model_v1.pkl
│   │   ├── metrics_v1.json
│   │   ├── feature_importance_v1.json
│   │   ├── config_v1.json
│   │   ├── CHANGES.md                     (Qué cambió de v0 a v1)
│   │   └── training_log_v1.txt
│   │
│   ├── v2_optimized_filters/
│   │   ├── V9v5_model_v2.pkl
│   │   ├── metrics_v2.json
│   │   ├── feature_importance_v2.json
│   │   ├── config_v2.json
│   │   ├── CHANGES.md
│   │   └── training_log_v2.txt
│   │
│   ├── v3_new_features/
│   │   ├── ... (mismo patrón)
│   │
│   └── VERSIONS_LOG.md                    (Índice de todas las versiones)
│
├── tests/                                 (NUEVA CARPETA: Resultados de tests)
│   ├── 2025-11-12_filter_relaxation/
│   │   ├── test_config.json               (Parámetros de la prueba)
│   │   ├── results.json                   (Métricas obtenidas)
│   │   ├── backtest_trades.csv            (Detalles de trades)
│   │   ├── analysis.md                    (Conclusiones)
│   │   └── timestamp.txt
│   │
│   ├── 2025-11-13_feature_selection/
│   │   ├── test_config.json
│   │   ├── results.json
│   │   ├── feature_importance.json
│   │   ├── analysis.md
│   │   └── timestamp.txt
│   │
│   └── TESTS_INDEX.md                     (Índice de todas las pruebas)
│
├── experiments/                           (NUEVA CARPETA: Experimentos fallidos/exploratorios)
│   ├── 2025-11-14_aggressive_filters/
│   │   ├── config.json
│   │   ├── results.json
│   │   ├── status.txt                     (REJECTED/IN_PROGRESS/PENDING)
│   │   ├── reason_rejected.md             (Por qué no funcionó)
│   │   └── lessons_learned.md
│   │
│   └── EXPERIMENTS_INDEX.md
│
├── analysis/                              (NUEVA CARPETA: Análisis profundos)
│   ├── fold_analysis.csv                  (Métricas por fold)
│   ├── feature_correlation.json           (Correlación entre features)
│   ├── parameter_sensitivity.md           (Sensibilidad a cambios de parámetros)
│   ├── backtest_detailed.csv              (Análisis detallado de trades)
│   └── README.md
│
└── changelog/                             (NUEVA CARPETA: Registro de cambios)
    ├── 2025-11-12.md                      (Cambios del día)
    ├── 2025-11-13.md
    └── FULL_CHANGELOG.md                  (Todos los cambios históricos)
```

---

## 📋 ARCHIVOS CLAVE EXPLICADOS

### 1. **model_metadata.json** (En cada carpeta de modelo)

```json
{
  "model_name": "V9v5",
  "version": "current",
  "description": "Bullish Specialist - ADX > 25, Price > EMA200",
  "created_date": "2025-11-11",
  "last_updated": "2025-11-12",
  "status": "production",
  "sharpe_ratio": 14.67,
  "win_rate": 0.6324,
  "features_count": 85,
  "filters": [
    "ADX > 25",
    "Price > EMA200",
    "MACD > 0",
    "RSI < 80",
    "Volume > 0.8×MA24"
  ],
  "hyperparameters": {
    "max_depth": 3,
    "learning_rate": 0.05,
    "n_estimators": 100
  },
  "data_period": {
    "start": "2022-11-13",
    "end": "2025-11-12",
    "days": 1095
  }
}
```

---

### 2. **current/** (Versión en producción actual)

Contiene el modelo deployado actualmente:
- Modelo entrenado (.pkl)
- Métricas de validación
- Importancia de features
- Configuración exacta usada
- Timestamp del entrenamiento

**Propósito**: Referencia rápida de qué está en producción.

---

### 3. **versions/** (Histórico de versiones)

Cada versión es un snapshots completo:
```
v1_baseline/
├── Modelo entrenado
├── Métricas
├── Features
├── Configuración
├── CHANGES.md (Qué cambió vs versión anterior)
└── training_log.txt (Log completo del entrenamiento)
```

**CHANGES.md ejemplo:**
```markdown
# v1 → v2: Optimized Filters

## Cambios:
- ADX threshold: 25 → 23
- RSI limit: 80 → 78
- Volume multiplier: 0.8 → 0.75

## Resultados:
- Sharpe: 14.67 → 15.23 (+3.8%)
- Win Rate: 63.24% → 64.10%
- Trades: 62 → 71 (+14% más trades)

## Conclusión:
✅ APROBADO - Mejora significativa, mantener en producción
```

---

### 4. **tests/** (Resultados de pruebas)

Cada prueba es un experimento controlado:

```
2025-11-12_filter_relaxation/
├── test_config.json           (Qué parámetros cambié)
├── results.json               (Qué pasó)
├── backtest_trades.csv        (Detalles de cada trade)
├── analysis.md                (Mi conclusión)
└── timestamp.txt              (Cuándo se corrió)
```

**test_config.json:**
```json
{
  "test_name": "Filter Relaxation - ADX Threshold",
  "test_date": "2025-11-12",
  "test_type": "parameter_optimization",
  "description": "Probar si ADX=22 funciona mejor que ADX=25",
  "base_model": "V9v5",
  "changes": {
    "adx_threshold": {
      "original": 25,
      "test": 22
    }
  },
  "methodology": "5-fold time series split",
  "expected_impact": "Aumentar trades sin degradar Sharpe"
}
```

**analysis.md:**
```markdown
# Test: Filter Relaxation (ADX 25 → 22)

## Hipótesis:
Relajar ADX threshold aumentará trades con solo pequeña degradación en Sharpe.

## Resultados:
- Sharpe: 14.67 → 12.43 (-15.3%) ❌
- Win Rate: 63.24% → 59.18% ❌
- Trades: 62 → 98 (+58%) ✅

## Conclusión:
❌ RECHAZADO - Degradación inaceptable de Sharpe
Lección: ADX=25 es el umbral óptimo, relajar causa overfitting

## Siguiente paso:
Probar optimización de SL/TP en su lugar
```

---

### 5. **experiments/** (Experimentos exploratorios)

Para ideas que no funcionan, pero queremos documentar:

```
2025-11-14_aggressive_filters/
├── config.json
├── results.json
├── status.txt (REJECTED)
├── reason_rejected.md
└── lessons_learned.md
```

**status.txt:**
```
Status: REJECTED
Reason: Sharpe degradation exceeds threshold (-25%)
Date Rejected: 2025-11-14
Next Steps: Try different approach
```

**lessons_learned.md:**
```markdown
# Lecciones Aprendidas

## Qué no funcionó:
- Aumentar número de filtros
- Agregar condiciones temporales

## Por qué no funcionó:
- Overfitting a datos históricos
- Reducción significativa de trades

## Aplicar esto en futuro:
- Mantener filtros simples
- Validar con walk-forward testing
- Monitorear degradación de Sharpe
```

---

### 6. **analysis/** (Análisis profundos)

Para entender el modelo internamente:

```
fold_analysis.csv:
fold,sharpe,win_rate,profit_factor,trades,max_dd
1,14.2,62%,1.8,15,12.5%
2,15.1,64%,1.9,16,11.2%
3,14.5,63%,1.85,15,13.1%
4,15.3,65%,1.88,16,10.8%
5,14.1,61%,1.75,14,13.5%

feature_correlation.json:
{
  "most_important": [
    {"feature": "RSI", "importance": 0.15},
    {"feature": "ADX", "importance": 0.13},
    {"feature": "MACD", "importance": 0.12}
  ]
}

parameter_sensitivity.md:
# Sensibilidad de parámetros

## ADX Threshold:
- 20: Sharpe 12.1 (muchos falsos positivos)
- 25: Sharpe 14.67 ✅ ÓPTIMO
- 30: Sharpe 13.5 (muy restrictivo)

## RSI Limit:
- 70: Sharpe 13.8 (muchos trades)
- 80: Sharpe 14.67 ✅ ÓPTIMO
- 90: Sharpe 14.2 (pocos trades)
```

---

### 7. **changelog/** (Registro histórico)

Captura cambios diarios:

```
2025-11-12.md:
# Cambios V9v5 - 2025-11-12

## Pruebas Realizadas:
- ✅ Filter relaxation test: RECHAZADO
- ✅ Feature selection optimization: EN_PROGRESO
- ⏳ Hyperparameter tuning: PENDIENTE

## Decisiones Tomadas:
- Mantener ADX=25 como threshold óptimo
- Investigar feature engineering alternativa

## Próximos Pasos:
- Finalizar feature selection
- Backtest con nuevas features
```

---

## 🔄 WORKFLOW DE TESTING PROPUESTO

### Paso 1: Documentar la Idea
```json
{
  "idea_name": "Parameter Optimization: ADX Threshold",
  "hypothesis": "ADX=22 podría mejorar Sharpe",
  "test_type": "parameter_optimization",
  "expected_outcome": "Sharpe > 15.0"
}
```

### Paso 2: Ejecutar Test
```bash
# Entreno con nuevos parámetros
python3 scripts/ml_pipelines/ml_trading_pipeline_eth_v9_bullish_dynamic_v5.py \
  --adx_threshold 22 \
  --output_dir results/models/V9v5_Bullish_Specialist/tests/2025-11-12_filter_relaxation/
```

### Paso 3: Guardar Resultados
```
tests/2025-11-12_filter_relaxation/
├── test_config.json (qué cambié)
├── results.json (qué pasó)
├── backtest_trades.csv (detalles)
└── analysis.md (conclusión)
```

### Paso 4: Analizar & Documentar
```markdown
# Analysis

## Resultados:
Sharpe 14.67 → 12.43 (-15.3%) ❌

## Conclusión:
RECHAZADO - Degradación inaceptable

## Lecciones:
Mantener ADX=25, no relajar
```

### Paso 5: Actualizar Changelog
```
2025-11-12.md:
- ❌ Filter relaxation (ADX 25→22): RECHAZADO
- Lección: ADX=25 es óptimo
```

---

## 📊 ÍNDICES CENTRALIZADOS

### VERSIONS_LOG.md (En cada carpeta modelo)
```markdown
# V9v5 - Histórico de Versiones

| Versión | Fecha | Sharpe | Status | Cambios |
|---------|-------|--------|--------|---------|
| v1 baseline | 2025-11-11 | 14.67 | CURRENT | Baseline inicial |
| v2 optimized | 2025-11-12 | 15.23 | TESTED | ADX=23 |
| v3 features | 2025-11-13 | 14.95 | TESTED | +5 features |

Ver details en: versions/[version]/CHANGES.md
```

### TESTS_INDEX.md (En cada carpeta modelo)
```markdown
# V9v5 - Índice de Tests

| Fecha | Test | Tipo | Status | Resultado |
|-------|------|------|--------|-----------|
| 2025-11-12 | Filter Relaxation | param_opt | ❌ REJECTED | Sharpe -15.3% |
| 2025-11-13 | Feature Selection | feature_eng | ✅ APPROVED | Sharpe +2.1% |
| 2025-11-14 | Hyperparameter | optimization | ⏳ PENDING | - |

Ver detalles en: tests/[date]_[name]/analysis.md
```

### EXPERIMENTS_INDEX.md (En cada carpeta modelo)
```markdown
# V9v5 - Índice de Experimentos

| Fecha | Experimento | Status | Razón Rechazo | Lecciones |
|-------|------------|--------|---------------|-----------|
| 2025-11-14 | Aggressive Filters | REJECTED | Overfitting | Mantener simple |
| 2025-11-15 | Temporal Filters | REJECTED | Reducción trades | No agregar restricciones |

Ver detalles en: experiments/[date]_[name]/
```

---

## 💾 ESTRUCTURA COMPLETA POR MODELO

```
results/models/V9v5_Bullish_Specialist/
│
├── 📄 Documentación
│   ├── README.md                           (Guía principal del modelo)
│   ├── FILTER_RELAXATION_ANALYSIS.md       (Análisis específico)
│   ├── model_metadata.json                 (Metadata del modelo)
│   └── training_log_latest.txt             (Último log)
│
├── 📦 current/ (En producción ahora)
│   ├── V9v5_model.pkl                     (Modelo .pkl)
│   ├── V9v5_metrics.json                  (Métricas)
│   ├── feature_importance.json            (Importancia features)
│   ├── training_config.json               (Configuración)
│   └── training_timestamp.txt             (Cuándo)
│
├── 📚 versions/ (Histórico)
│   ├── v1_baseline/
│   ├── v2_optimized_filters/
│   ├── v3_new_features/
│   └── VERSIONS_LOG.md                    (Índice)
│
├── 🧪 tests/ (Pruebas)
│   ├── 2025-11-12_filter_relaxation/
│   ├── 2025-11-13_feature_selection/
│   └── TESTS_INDEX.md                     (Índice)
│
├── 🔬 experiments/ (Experimentos)
│   ├── 2025-11-14_aggressive_filters/
│   ├── 2025-11-15_temporal_filters/
│   └── EXPERIMENTS_INDEX.md               (Índice)
│
├── 📊 analysis/ (Análisis profundos)
│   ├── fold_analysis.csv
│   ├── feature_correlation.json
│   ├── parameter_sensitivity.md
│   ├── backtest_detailed.csv
│   └── README.md
│
└── 📝 changelog/ (Registro diario)
    ├── 2025-11-12.md
    ├── 2025-11-13.md
    ├── 2025-11-14.md
    └── FULL_CHANGELOG.md
```

---

## 🎯 BENEFICIOS DE ESTA ESTRUCTURA

✅ **Trazabilidad completa**: Cada prueba documentada
✅ **Reproducibilidad**: Recuperar cualquier versión anterior
✅ **Análisis fácil**: Índices centralizados
✅ **Comparación**: Versiones lado a lado
✅ **Aprendizaje**: Lecciones documentadas
✅ **Escalabilidad**: Agregar nuevos modelos es simple
✅ **Debugging**: Logs históricos disponibles
✅ **Documentación**: Auto-documentada del proceso

---

## 🚀 IMPLEMENTACIÓN SUGERIDA

### Fase 1 (Inmediata):
```
1. Crear carpetas base: current/, versions/, tests/
2. Mover archivos actuales a current/
3. Crear model_metadata.json para cada modelo
4. Crear VERSIONS_LOG.md, TESTS_INDEX.md
```

### Fase 2 (Próximas pruebas):
```
1. Cada prueba nueva → tests/[fecha]_[nombre]/
2. Cada versión aprobada → versions/v[N]_[nombre]/
3. Actualizar FULL_CHANGELOG.md diariamente
```

### Fase 3 (Continuo):
```
1. Análisis profundos en analysis/
2. Experimentos fallidos en experiments/
3. Mantener índices actualizados
```

---

**Última actualización:** 12 de Noviembre, 2025 (Phase 15)

**Status:** 📋 Estrategia de trazabilidad propuesta - Listos para implementar

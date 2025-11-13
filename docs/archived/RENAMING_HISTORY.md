# 🔄 RENAMING HISTORY - MODEL NAMES MAPPING

## Renombramiento Completo (12 Noviembre, 2025)

Mapeo de antiguos nombres a nuevos nombres de modelos.

### MODELOS PRINCIPALES

| Nombre Antiguo | Nombre Nuevo | Propósito | Status |
|---|---|---|---|
| V2_Alpha_Baseline | V1_Alpha_Baseline | Baseline de referencia | Histórico |
| V9v5_Bullish_Specialist | V2_Bullish_Specialist | Especialista alcista (LONG) | ✅ Producción |
| V8_Lateral_Specialist | V3_Lateral_Specialist | Especialista lateral | ✅ Producción |
| V3_Bearish_Specialist | V4_Bearish_Specialist | Especialista bajista (SHORT) | ✅ Producción |
| Alpha_Combined | Alpha_Combined | Ensemble de 3 modelos | ✅ Producción |
| V5_Fibonacci | V5_Fibonacci | Legacy/Fundación | ✅ No cambia |

### DIRECTORIOS

**En results/models/:**
- `V2_Alpha_Baseline/` → `V1_Alpha_Baseline/`
- `V9v5_Bullish_Specialist/` → `V2_Bullish_Specialist/`
- `V8_Lateral_Specialist/` → `V3_Lateral_Specialist/`
- `V3_Bearish_Specialist/` → `V4_Bearish_Specialist/`
- `Alpha_Combined/` → `Alpha_Combined/`

**En results/:**
- `results/alpha_ensemble/` → `results/alpha_ensemble/`
- `results/alpha_ensemble_backtest/` → `results/alpha_ensemble_backtest/`

**En docs/LEGACY_ANALYSIS/:**
- `V3_SERIES/` → `V4_SERIES/`
- `V8_VARIANTS/` → `V3_VARIANTS/`

### ARCHIVOS PYTHON

**En scripts/ml_pipelines/:**
- `ml_trading_pipeline_eth_final_v2.py` → `ml_trading_pipeline_eth_v1_alpha_baseline.py`
- `ml_trading_pipeline_eth_v9_bullish_dynamic_v5.py` → `ml_trading_pipeline_eth_v2_bullish_specialist.py`
- `ml_trading_pipeline_eth_final_v8_dynamic_sltp.py` → `ml_trading_pipeline_eth_v3_lateral_specialist.py`
- `ml_trading_pipeline_eth_v3_bearish_dynamic.py` → `ml_trading_pipeline_eth_v4_bearish_specialist.py`
- `alpha_ensemble_training.py` → `alpha_ensemble_training.py`
- `alpha_ensemble_backtest.py` → `alpha_ensemble_backtest.py`
- `alpha_ensemble_manager.py` → `alpha_ensemble_manager.py`
- `ml_trading_alpha_strategy_integrated.py` → `ml_trading_alpha_strategy_integrated.py`

**En scripts/visualization/:**
- `plot_alpha_ensemble.py` → `plot_alpha_ensemble.py`
- `plot_alpha_ensemble_interactive.py` → `plot_alpha_ensemble_interactive.py`

### MODEL FILES

**En results/alpha_ensemble/:**
- `V9v5_model.pkl` → `V2_model.pkl`
- `V8_model.pkl` → `V3_model.pkl`
- `V9v5_metrics.json` → `V2_metrics.json`
- `V8_metrics.json` → `V3_metrics.json`
- (V5 archivos se mantienen como referencia histórica)

### IMAGES

**En results/:**
- `alpha_ensemble_visualization.png` → `alpha_ensemble_visualization.png`
- `alpha_ensemble_statistics.png` → `alpha_ensemble_statistics.png`

### DOCUMENTACIÓN

**Cambios de nombres en archivos:**
- `V8_ANALYSIS_SUMMARY.md` → `V3_ANALYSIS_SUMMARY.md`
- `V3_QUICK_REFERENCE.md` → `V4_QUICK_REFERENCE.md`
- `PHASE_14_V3_BEARISH_SPECIALIST.md` → `PHASE_14_V4_BEARISH_SPECIALIST.md`
- `ALPHA_PHASE15_RESULTS.md` → `ALPHA_PHASE15_RESULTS.md`
- `ALPHA_QUICK_SUMMARY.md` → `ALPHA_QUICK_SUMMARY.md`

**Cambios de contenido (string references):**
- `Alpha Strategy` → `Alpha Strategy`
- `Alpha Ensemble` → `Alpha` (o `Alpha Ensemble`)
- `alpha_ensemble` → `alpha_ensemble`
- `V1 Alpha Baseline` → `V1 Alpha Baseline`
- `V9v5 Bullish` → `V2 Bullish`
- `V3 Lateral` → `V3 Lateral`
- `V4 Bearish` → `V4 Bearish`

### PATRONES DE BÚSQUEDA Y REEMPLAZO

```
Buscar                  Reemplazar              Contexto
────────────────────────────────────────────────────────────────
\bV2\b                 V1                      (word boundary - evitar V2.x)
\bV9v5\b               V2                      (word boundary - exacto)
\bV8\b                 V3                      (word boundary - cuidado V8B, V8C)
\bV3\b                 V4                      (word boundary - cuidado V3.1, V3.2)
Triple.?Ensemble       Alpha                   (regex - manejo flexible espacios)
alpha_ensemble        alpha_ensemble          (case sensitive)
Alpha Strategy          Alpha Strategy          (display name)
Alpha strategy          Alpha strategy          (lowercase)
```

### ARCHIVOS CRÍTICOS CON MUCHAS REFERENCIAS

1. **CLAUDE.md** - ~80 referencias
2. **Python scripts** - ~50 referencias
3. **Documentation .md** - ~100 referencias en 40+ archivos
4. **HTML reports** - 5 archivos con referencias incrustadas
5. **training_log.txt** - Historial de ejecución

### GIT OPERATIONS

```bash
# Backup branch creado
git checkout -b pre-rename-backup

# Main branch después del renombramiento
git checkout main

# Commit único con todos los cambios
git commit -m "Rename models: V2→V1, V9v5→V2, V8→V3, V3→V4, Triple→Alpha"
```

### VERIFICACIÓN POST-RENOMBRAMIENTO

- [ ] Imports en Python funcionan
- [ ] Paths a archivos resuelven correctamente
- [ ] No hay referencias huérfanas a nombres antiguos
- [ ] Links en documentación funcionan
- [ ] HTML reports se generan correctamente

---

**Renombramiento iniciado:** 12 Noviembre, 2025
**Status:** En progreso
**Completado:** [Pendiente]

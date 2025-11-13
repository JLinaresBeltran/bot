# SCALPINGBOT - ESTRUCTURA DE PROYECTO FINAL

**Status:** ✅ LIMPIO Y ORGANIZADO
**Fecha:** 13 de Noviembre de 2025

---

## 📁 ESTRUCTURA DEL PROYECTO

```
scalpingBot/
│
├── 📄 CLAUDE.md                    ← ÚNICA GUÍA EN RAÍZ (Esencial)
│
├── 📁 data/
│   └── eth_futures_1h_3years.csv  ← Datos principales (26,280 candles)
│
├── 📁 scripts/
│   ├── download/                  ← Scripts de descarga de datos
│   │   ├── download_binance_futures.py
│   │   ├── download_binance_dual_markets.py
│   │   └── ... (8+ scripts)
│   │
│   ├── ml_pipelines/              ← PRODUCCIÓN: Modelos ML
│   │   ├── alpha_ensemble_backtest.py ← Principal
│   │   ├── alpha_ensemble_training.py ← Entrenamiento
│   │   ├── alpha_ensemble_manager.py ← Trading en vivo
│   │   ├── ml_trading_pipeline_eth_final_v8_dynamic_sltp.py (V8)
│   │   ├── ml_trading_pipeline_eth_v9_bullish_dynamic_v5.py (V9v5)
│   │   ├── ml_trading_pipeline_eth_v3_bearish_dynamic.py (V3)
│   │   └── ... (2+ scripts)
│   │
│   ├── analysis/                  ← Scripts de análisis
│   │   ├── analyze_funding_rate.py
│   │   ├── regime_filter_dataset_builder.py
│   │   └── ... (4+ scripts)
│   │
│   └── visualization/             ← Visualización de resultados
│       ├── plot_alpha_ensemble.py
│       └── plot_alpha_ensemble_interactive.py
│
├── 📁 results/                    ← BACKTESTS Y MODELOS
│   ├── alpha_ensemble/            ← Modelos entrenados (PRODUCCIÓN)
│   │   ├── V8_Lateral_model.pkl
│   │   ├── V9v5_Bullish_model.pkl
│   │   └── V3_Bearish_model.pkl
│   │
│   ├── alpha_ensemble_backtest/   ← Backtest principal (21.30% ROI)
│   │   ├── trades.csv
│   │   └── metrics.json
│   │
│   ├── triple_ensemble/           ← Ensemble de 3 modelos
│   │   ├── V8_Lateral_model.pkl
│   │   ├── V9v5_Bullish_model.pkl
│   │   └── V3_Bearish_model.pkl
│   │
│   ├── v3_bearish_dual_profit_taking/  ← Validación V3
│   │   ├── trades.csv
│   │   └── metrics.json
│   │
│   ├── individual_models_backtest/     ← Tests individuales
│   │   ├── trades.csv
│   │   └── metrics.json
│   │
│   ├── alpha_ensemble_backtest_profit_taking/  ← Dual PT tests
│   ├── alpha_ensemble_backtest_tsl/            ← TSL tests
│   ├── models/                                 ← Trazabilidad
│   │
│   └── [otros directorios de prueba...]
│
├── 📁 docs/                       ← DOCUMENTACIÓN
│   ├── FINAL_DECISION_ENSEMBLE_PURO.md ⭐ ACTUAL
│   │   └── Decisión final: Ensemble Puro, ROI 21.30%, Sharpe 1.56
│   │
│   ├── PHASE_23_COMPLETE_ENSEMBLE_VALIDATION.md
│   │   └── Validación completa de Dual PT en 3 modelos
│   │
│   ├── PHASE_23_INDIVIDUAL_MODELS_ANALYSIS.md
│   │   └── Análisis de V8, V9v5, V3 individuales
│   │
│   ├── PHASE_23_FINAL_STRATEGY_COMPARISON.md
│   │   └── Comparativa Original vs TSL Simple vs Dual PT
│   │
│   ├── PHASE_23_TSL_BREAKEVEN_FINAL_REPORT.md
│   │   └── Análisis TSL a Break-Even (rechazado)
│   │
│   ├── V3_BEARISH_DUAL_PROFIT_TAKING_REPORT.md
│   │   └── Validación específica de V3
│   │
│   ├── LEGACY_ANALYSIS/           ← Documentación histórica
│   │   └── [Análisis de fases anteriores]
│   │
│   └── archived/                  ← DOCUMENTACIÓN OBSOLETA
│       ├── HYBRID_ENSEMBLE_TEST_REPORT.md
│       ├── ML_FEATURES_VALIDATION_REPORT.md
│       ├── PHASE_22_EXECUTIVE_SUMMARY.txt
│       ├── PHASE_23B_SUMMARY.txt
│       ├── PHASE_23_EXECUTIVE_SUMMARY.md
│       ├── PURE_ML_BACKTEST_FINAL_REPORT.md
│       ├── RENAMING_HISTORY.md
│       ├── V8_BEARISH_ENHANCEMENT_FINAL_REPORT.md
│       ├── [Archivos .txt de logs]
│       └── [Scripts de prueba simulación]
│
├── 📁 paper_trading_results/      ← Resultados de paper trading
│
├── 📁 venv/                       ← Python 3.13.7 virtual environment
│
└── 📁 .claude/                    ← Claude Code settings
```

---

## 🎯 ARCHIVOS CRÍTICOS (PRODUCCIÓN)

### Modelos Entrenados
```
results/triple_ensemble/
├── V8_Lateral_model.pkl        ← Mercados laterales (52% tiempo)
├── V9v5_Bullish_model.pkl      ← Mercados alcistas (17% tiempo)
└── V3_Bearish_model.pkl        ← Mercados bajistas (25% tiempo)
```

### Scripts de Ejecución
```
scripts/ml_pipelines/
├── alpha_ensemble_backtest.py       ← Validación (backtesting)
├── alpha_ensemble_training.py       ← Entrenamiento (reentrenamiento)
└── alpha_ensemble_manager.py        ← Trading en vivo
```

### Datos
```
data/
└── eth_futures_1h_3years.csv  ← 26,280 candles (Nov 2022 - Nov 2025)
```

### Decisión Final
```
docs/
└── FINAL_DECISION_ENSEMBLE_PURO.md ⭐ GUÍA OPERATIVA
```

---

## 📊 CONFIGURACIÓN DE PRODUCCIÓN

### Estrategia Seleccionada
```
ENSEMBLE PURO (V8 + V9v5 + V3)

Componentes:
├─ V8_Lateral (Especialista en mercados laterales)
│  ├─ Régimen: ADX ≤ 25
│  ├─ ROI Individual: 12.57%
│  ├─ Capital Allocation: 40%
│  └─ Operación: 52.2% del tiempo
│
├─ V9v5_Bullish (Especialista en mercados alcistas)
│  ├─ Régimen: ADX > 25, Price > EMA200, MACD > 0, RSI < 80, Vol > 0.8×MA24
│  ├─ ROI Individual: 1.20%
│  ├─ Capital Allocation: 35%
│  └─ Operación: 16.9% del tiempo
│
└─ V3_Bearish (Especialista en mercados bajistas)
   ├─ Régimen: Price < EMA200, ADX > 25
   ├─ ROI Individual: 1.76%
   ├─ Capital Allocation: 25%
   └─ Operación: 24.6% del tiempo

Resultado Comprobado:
├─ ROI: 21.30%
├─ Sharpe: 1.56
├─ Drawdown: -5.16%
├─ Win Rate: 43.96%
├─ Trades/Año: 273
└─ Status: ✅ READY FOR PRODUCTION
```

---

## 🚀 FLUJO DE EJECUCIÓN

### 1. Entrenamiento
```bash
python3 scripts/ml_pipelines/alpha_ensemble_training.py
```
Salida: `results/triple_ensemble/*.pkl`

### 2. Backtesting
```bash
python3 scripts/ml_pipelines/alpha_ensemble_backtest.py
```
Salida: `results/alpha_ensemble_backtest/*.csv` y `*.json`

### 3. Paper Trading (Simulado)
```bash
python3 scripts/ml_pipelines/alpha_ensemble_manager.py --mode=paper
```
Salida: `paper_trading_results/`

### 4. Live Trading (Real)
```bash
python3 scripts/ml_pipelines/alpha_ensemble_manager.py --mode=live
```
Salida: Órdenes en Binance Futures

---

## 📋 CHECKLIST DE RAÍZ LIMPIA

✅ **RAÍZ DEL PROYECTO**
- [ ] CLAUDE.md (única guía, 30KB)
- [ ] Ningún otro archivo en raíz

✅ **DOCUMENTACIÓN**
- [ ] docs/ contiene archivos actuales
- [ ] docs/archived/ contiene archivos obsoletos
- [ ] Nada en raíz de documentación

✅ **SCRIPTS**
- [ ] Todos los .py en scripts/
- [ ] Ningún .py en raíz

✅ **LOGS Y TEMPORALES**
- [ ] Nada de .log en raíz
- [ ] Nada de .txt en raíz
- [ ] .DS_Store eliminado

✅ **DATOS Y RESULTADOS**
- [ ] data/ contiene .csv
- [ ] results/ contiene backtests y modelos

---

## 🎓 REFERENCIAS RÁPIDAS

### Para Ejecutar Backtest
```bash
cd /Users/jhonathan/scalpingBot
source venv/bin/activate
python3 scripts/ml_pipelines/alpha_ensemble_backtest.py
```

### Para Entrenar Modelos
```bash
python3 scripts/ml_pipelines/alpha_ensemble_training.py
```

### Para Paper Trading
```bash
python3 scripts/ml_pipelines/alpha_ensemble_manager.py
```

### Para Revisar Decisión Final
```bash
cat docs/FINAL_DECISION_ENSEMBLE_PURO.md
```

### Para Ver Documentación de Producción
```bash
ls -la docs/
```

---

## 📌 NOTAS IMPORTANTES

1. **CLAUDE.md es la única guía en raíz** - Todo lo demás está organizado en carpetas
2. **docs/archived/** contiene documentación obsoleta de fases anteriores
3. **Phase 24 fue completamente rechazada** - Todos los archivos de optimización eliminados
4. **Ensemble Puro es la estrategia seleccionada** - ROI 21.30%, Sharpe 1.56
5. **Listo para papel trading** - Validación completa en docs/

---

**Responsable:** Organización del Proyecto - Phase 24
**Status:** ✅ ESTRUCTURA LIMPIA Y LISTA PARA PRODUCCIÓN
**Último Update:** 13 de Noviembre de 2025

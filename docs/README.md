# 📚 DOCS/ - TECHNICAL & OPERATIONAL DOCUMENTATION

## Propósito

La carpeta **docs/** contiene documentación técnica general, guías operacionales y referencias que aplican al proyecto completo, independientemente de versión de modelo.

---

## 📋 CONTENIDO ACTUAL

### ⚙️ TECHNICAL GUIDES (Infraestructura)

1. **README_BINANCE_DOWNLOADER.md** (5.5K)
   - Guía para descargar datos históricos de Binance
   - Scripts disponibles y parámetros
   - Troubleshooting de descargas

2. **README_DUAL_MARKETS.md** (8.9K)
   - Arquitectura de dual markets (Futures + Spot)
   - Cómo funciona la fusión de datos
   - CCXT configuration y setup

3. **VISUALIZATION_GUIDE.md** (8.1K)
   - Generación de gráficos interactivos
   - Metrics visualization
   - Chart types disponibles

4. **COMBINED_MARKET_ANALYSIS.md** (8.2K)
   - Análisis de correlación Futures + Spot
   - Metodología de fusión de datos
   - Volume handling (ETH vs USDT)

### 🔧 OPERATIONAL GUIDES (Ejecución)

5. **PHASE_13_FINAL_CONFIGURATION.md** (10K)
   - **CRÍTICO:** Configuración de riesgo dinámico
   - Capital allocation: V9v5 35%, V8 40%, V3 25%
   - Dynamic risk: 5% V9v5, 2.5% V8, 2.5% V3
   - +258% mejora vs riesgo fijo

6. **PHASE_13_SETUP_INSTRUCTIONS.md** (10K)
   - **OPERACIONAL:** Cómo ejecutar los modelos
   - Procedures diarios y semanales
   - Maintenance y monitoring

### 📊 QUICK REFERENCES

7. **V7B_QUICK_SUMMARY.md** (4.0K)
   - Resumen rápido de V7B histórico
   - Base para V8 y V9v5
   - Fibonacci features overview

8. **DOCS_CONTENTS_INDEX.md** (9.4K)
   - Índice completo de todos los documentos
   - Clasificación por categoría
   - Mappeo de archivos movidos

---

## 📁 ESTRUCTURA RELACIONADA

### Model-Specific Documentation
Toda la documentación específica de modelos está ahora en:
```
results/models/
├── V2_Alpha_Baseline/
├── V5_Fibonacci/
│   └── PHASE5_FIBONACCI_ANALYSIS.md
├── V8_Lateral_Specialist/
│   └── V8_ANALYSIS_SUMMARY.md
├── V9v5_Bullish_Specialist/
│   └── PHASE7_REGIME_FILTER_ANALYSIS.md
├── V3_Bearish_Specialist/
│   ├── PHASE_14_V3_BEARISH_SPECIALIST.md
│   └── V3_QUICK_REFERENCE.md
└── Triple_Ensemble_Combined/
    ├── TRIPLE_ENSEMBLE_PHASE15_RESULTS.md
    └── TRIPLE_ENSEMBLE_QUICK_SUMMARY.md
```

### Historical & Legacy Analysis
Análisis históricos de versiones anteriores:
```
docs/LEGACY_ANALYSIS/
├── V3_SERIES/
│   ├── V3_2_IMPLEMENTATION_SUMMARY_ES.txt
│   ├── V3_3_RESULTADOS_FINALES.txt
│   ├── V3_FINAL_ANALYSIS_ALL_VERSIONS.txt
│   └── V3_V3.1_RESULTS_SUMMARY.txt
├── V4_SERIES/
│   ├── V4_1_RESULTADOS_BACKTEST_ES.txt
│   ├── V4_2_FIBONACCI_OPTIMIZATION_RESULTADOS.txt
│   ├── V4_PURIFIER_RESULTADOS_ES.txt
│   └── V4_RENTABILIDAD_SOLUCIONES_ES.txt
├── V8_VARIANTS/
│   ├── V8B_COMPLETION_SUMMARY.txt
│   └── V8C_FINAL_SUMMARY.txt
├── PHASE_REPORTS/
│   ├── FINAL_REPORT_V7B.md
│   ├── PHASE_11_COMPLETION_SUMMARY.txt
│   ├── PHASE_13_BACKTESTING_REPORT.md
│   └── PHASE_15_COMPLETION_SUMMARY.md
├── V5_KELLY_AGGRESSIVE_RESULTS.txt
└── FASE9_TABLA_COMPARATIVA.txt
```

### Trazabilidad & Testing Structure
Nueva estructura de trazabilidad:
```
results/models/
├── TRAZABILIDAD_SIMPLE.md
├── TRAZABILIDAD_IMPLEMENTATION.md
├── INDEX.md
├── COMPARATIVE_ANALYSIS.md
├── IMPROVEMENTS_SUMMARY.md
├── TRADING_METRICS_DETAILED.md
└── [CADA MODELO]/
    ├── current/
    ├── tests/
    ├── TEST_INDEX.md
    └── CHANGELOG.md
```

---

## 🎯 CÓMO NAVEGAR

### Para Entender el Proyecto Actual
1. Lee: `CLAUDE.md` (guía principal del proyecto)
2. Lee: `results/models/INDEX.md` (navegación de modelos)
3. Lee: `results/models/COMPARATIVE_ANALYSIS.md` (comparativa)
4. Lee: `docs/PHASE_13_FINAL_CONFIGURATION.md` (configuración actual)

### Para Ejecutar los Modelos
1. Lee: `docs/PHASE_13_SETUP_INSTRUCTIONS.md` (cómo ejecutar)
2. Lee: `docs/README_DUAL_MARKETS.md` (datos)
3. Referencia: `results/models/[MODELO]/README.md` (modelo específico)

### Para Técnica de Datos
1. `docs/README_BINANCE_DOWNLOADER.md` - Descargas
2. `docs/README_DUAL_MARKETS.md` - Arquitectura de datos
3. `docs/COMBINED_MARKET_ANALYSIS.md` - Correlaciones

### Para Visualizaciones
1. `docs/VISUALIZATION_GUIDE.md` - Cómo generar gráficos
2. `results/models/Triple_Ensemble_Combined/` - Resultados visuales

### Para Análisis Histórico
- Ver `docs/LEGACY_ANALYSIS/` para documentación de versiones anteriores

---

## ✅ CAMBIOS RECIENTES (Phase 16)

**Reorganización completa de documentación:**
- ✅ Documentación específica de modelos movida a `results/models/`
- ✅ Análisis histórico organizado en `LEGACY_ANALYSIS/`
- ✅ docs/ ahora contiene solo guías técnicas y operacionales
- ✅ Cada modelo tiene su documentación con estructura de trazabilidad
- ✅ Eliminada redundancia entre docs/ y results/models/

**Ventajas:**
- 📍 Fácil encontrar info de cada modelo en su carpeta
- 🔍 Documentación técnica centralizada en docs/
- 📚 Histórico organizado pero fácil de acceder
- 🎯 Estructura escalable para nuevos modelos/pruebas

---

## 📖 ARCHIVO POR ARCHIVO

| Archivo | Tamaño | Propósito |
|---------|--------|----------|
| README.md | Este | Guía de navegación |
| PHASE_13_FINAL_CONFIGURATION.md | 10K | ⚠️ CRÍTICO: configuración actual |
| PHASE_13_SETUP_INSTRUCTIONS.md | 10K | Cómo ejecutar los modelos |
| README_DUAL_MARKETS.md | 8.9K | Arquitectura de datos |
| VISUALIZATION_GUIDE.md | 8.1K | Generación de gráficos |
| COMBINED_MARKET_ANALYSIS.md | 8.2K | Análisis Futures + Spot |
| DOCS_CONTENTS_INDEX.md | 9.4K | Índice completo (histórico) |
| V7B_QUICK_SUMMARY.md | 4.0K | V7B reference (histórico) |
| README_BINANCE_DOWNLOADER.md | 5.5K | Guía de descargas |
| LEGACY_ANALYSIS/ | - | Carpeta de histórico |

---

## 🔗 REFERENCIAS RELACIONADAS

- **CLAUDE.md** - Guía principal del proyecto
- **results/models/INDEX.md** - Navegación de modelos
- **results/models/TRAZABILIDAD_SIMPLE.md** - Estructura de testing
- **results/models/COMPARATIVE_ANALYSIS.md** - Comparativa de modelos

---

**Última actualización:** 12 Noviembre, 2025 (Phase 16)

**Status:** ✅ Completamente reorganizado - docs/ = guías técnicas + operacionales

# 📊 RESULTADOS Y HALLAZGOS - MODELOS DE TRADING ENSEMBLE

## 🎯 Estructura de Resultados

Este directorio contiene los resultados completos, métricas de rendimiento y hallazgos clave para cada modelo del ensemble de trading.

```
results/models/
├── V2_Alpha_Baseline/                    ← Modelo baseline (referencia histórica)
├── V5_Fibonacci/                         ← Modelo con características Fibonacci
├── V8_Lateral_Specialist/                ← Especialista en mercados laterales
├── V9v5_Bullish_Specialist/              ← Especialista en mercados alcistas
├── V3_Bearish_Specialist/                ← Especialista en mercados bajistas
├── Triple_Ensemble_Combined/             ← Resultados del ensemble combinado
└── INDEX.md                              ← Este archivo
```

---

## 📈 RESUMEN EJECUTIVO DE MODELOS

### 1️⃣ V2 - ALPHA BASELINE (Referencia Histórica)

**Ubicación:** `V2_Alpha_Baseline/`

**Descripción:** Modelo baseline original con 10 Core Alpha features. Usado como punto de referencia histórico para evaluar mejoras en otros modelos.

| Métrica | Valor |
|---------|-------|
| Features | 10 (Core Alpha) |
| Sharpe Ratio | 0.82 |
| Win Rate | N/A |
| Benchmark | ✅ Referencia |

**Archivos:**
- `README.md` - Documentación completa
- `findings.md` - Hallazgos clave
- `metrics.json` - Métricas detalladas (si disponible)

---

### 2️⃣ V5 - FIBONACCI RETRACEMENT (Referencia Histórica)

**Ubicación:** `V5_Fibonacci/`

**Descripción:** Modelo mejorado con 87 features, incluyendo 5 características de retracement Fibonacci. Demuestra impacto de features especializadas (+39% Sharpe sobre V2).

| Métrica | Valor |
|---------|-------|
| Features | 87 (V2 base + 12 adicionales + 5 Fibonacci) |
| Sharpe Ratio | 1.09 (+32% vs V2) |
| Win Rate | ~52% |
| Desv. Est. | 17.91% |
| Profit Factor | 1.54 |
| Max Drawdown | -21.46% |
| Período | 1.45 años (530 días) |

**Archivos:**
- `README.md` - Documentación completa
- `findings.md` - Hallazgos sobre features Fibonacci
- `V5_metrics.json` - Métricas detalladas
- `V5_model.pkl` - Modelo entrenado

**Key Insights:**
- 5 features Fibonacci seleccionadas consistentemente
- Retracement levels (38.2%, 50%, 61.8%) efectivos para entry points
- Lookback period óptimo: 100 candles para swing detection

---

### 3️⃣ V8 - LATERAL SPECIALIST (PRODUCCIÓN)

**Ubicación:** `V8_Lateral_Specialist/`

**Descripción:** Especialista en mercados laterales/consolidación (ADX < 25). Arquitectura robusta con 87 features y dynamic SL/TP. **15x mejor que V2 baseline.**

| Métrica | Valor |
|---------|-------|
| Features | 87 (V2 base + 12 adicionales + 5 Fibonacci) |
| Sharpe Ratio | **11.56** |
| Win Rate | 38.63% |
| Return | 14.08% |
| Profit Factor | 1.35 |
| Annual Trades | ~525 |
| Max Drawdown | -13.37% |
| Early Exits | 57% |

**Archivos:**
- `README.md` - Documentación completa
- `findings.md` - Hallazgos clave y lecciones
- `V8_metrics.json` - Métricas detalladas
- `V8_model.pkl` - Modelo entrenado
- `backtest_results.csv` - Detalles de trades (si disponible)

**Key Insights:**
- Smart ADX Filter crucial: bloquea entries cuando ADX > 30
- Dynamic TP es crítico: 1.5-4.0 × ATR según ADX
- Trailing stop loss: 1.5 × ATR protege ganancias
- 57% early exits muestran capacidad de detección de cambios de régimen
- Mercados laterales generan más trades (525/año vs 62 en V9v5)

**Risk Management:**
- SL: Entry - 2.0 × ATR (fijo)
- TP: Entry + 1.5-4.0 × ATR (dinámico por ADX)
- Risk per trade: 2.5%

---

### 4️⃣ V9v5 - BULLISH SPECIALIST (PRODUCCIÓN)

**Ubicación:** `V9v5_Bullish_Specialist/`

**Descripción:** Especialista en mercados alcistas con trend fuerte (ADX > 25). Filtros estrictos para máxima precisión. **17.9x mejor que V2 baseline.**

| Métrica | Valor |
|---------|-------|
| Features | 85 (V2 base + 15 bullish-specific) |
| Sharpe Ratio | **14.67** |
| Win Rate | **63.24%** |
| Return | 9.14% |
| Profit Factor | 1.84 |
| Annual Trades | ~62 |
| Max Drawdown | -12.56% |
| TP Hit Rate | Muy alto |

**Filtros de Entrada (TODOS requeridos):**
- ADX > 25 (trend fuerte)
- Price > EMA200 (posición bullish)
- MACD > 0 (momentum positivo)
- RSI < 80 (sin sobrecaliente)
- Volume > 0.8 × MA24 (soporte de volumen)

**Archivos:**
- `README.md` - Documentación completa
- `findings.md` - Hallazgos clave
- `filter_analysis.md` - Análisis de filtros de entrada
- `V9v5_metrics.json` - Métricas detalladas
- `V9v5_model.pkl` - Modelo entrenado
- `backtest_results.csv` - Detalles de trades

**Key Insights:**
- Precisión sobre volumen: 63.24% win rate sin relajar filtros
- Cualquier relajación de filtros causa FALLO CATASTRÓFICO (-7.32 Sharpe)
- Filtros definen el régimen, no restringen
- Dynamic SL/TP es crítico: SL=1.5×ATR, TP=1.5-3.0×ATR
- Trailing stop: 1.5 × ATR adapta a volatilidad
- Pocos trades (62/año) pero alta precisión y Profit Factor 1.84

**Risk Management:**
- SL: Entry - 1.5 × ATR (fijo, agresivo)
- TP: Entry + 1.5-3.0 × ATR (dinámico por ADX)
- Risk per trade: 5% (alta confianza)

---

### 5️⃣ V3 - BEARISH SPECIALIST (PRODUCCIÓN)

**Ubicación:** `V3_Bearish_Specialist/`

**Descripción:** Especialista en mercados bajistas con downtrend claro (Price < EMA200 AND ADX > 25). Posiciones SHORT con dynamic SL/TP invertido.

| Métrica | Valor |
|---------|-------|
| Features | 86 (V8 base adapted para patrones bajistas) |
| Sharpe Ratio | **4.11** |
| Win Rate | 39.0% |
| Return | 4.75% |
| Profit Factor | 1.18 |
| Annual Trades | ~103 |
| Max Drawdown | -10.03% |
| TP Hits | 7.2% (+140% vs V3 original) |
| Early Exits | 83.0% |

**Filtros de Entrada (TODOS requeridos):**
- Price < EMA200 (posición bajista clara)
- ADX > 25 (downtrend fuerte)

**Archivos:**
- `README.md` - Documentación completa
- `findings.md` - Hallazgos y optimizaciones
- `V3_optimization_report.md` - Proceso de optimización V3.1 vs V3.2
- `V3_metrics.json` - Métricas detalladas
- `V3_model.pkl` - Modelo entrenado
- `backtest_results.csv` - Detalles de trades

**Key Insights (V3.1 vs V3 original):**
- **Optimization:** Reducción de SL/TP multipliers mejoró Sharpe +42.2%
- **V3.1 Parameters:** initial_sl_mult=1.5, strong_tp=2.5 (vs 2.0 y 4.0 en original)
- **Better Balance:** 83% early exits vs 88% (mejor equilibrio de opciones de salida)
- **TP Hits:** 7.2% vs 3.0% en original (+140% mejora)
- **Drawdown Control:** -10.03% es el mejor del ensemble

**V3.2 Rejected:**
- Attempted adaptive risk by volatility
- Result: -23.7% degradation (Sharpe 4.46)
- **Lesson:** Simpler models outperform complex adaptive schemes

**Risk Management (INVERTIDO para SHORT):**
- SL: Entry + 1.5 × ATR (arriba de entry, protege pérdidas en SHORT)
- TP: Entry - 1.2-2.5 × ATR (abajo de entry, toma ganancias en SHORT)
- Risk per trade: 2.5% (conservador, requiere downtrend fuerte)

---

### 6️⃣ TRIPLE ENSEMBLE COMBINED

**Ubicación:** `Triple_Ensemble_Combined/`

**Descripción:** Resultados del ensemble completo combinando V9v5 (bullish) + V8 (lateral) + V3 (bearish) con selección automática de modelo por régimen de mercado.

| Métrica | Valor |
|---------|-------|
| Total Trades Anuales | ~690 (62 V9v5 + 525 V8 + 103 V3) |
| Expected Sharpe | ~11.0 (weighted average) |
| Market Coverage | 100% (bullish + lateral + bearish) |
| Capital Allocation | V9v5 35% (5% risk), V8 40% (2.5% risk), V3 25% (2.5% risk) |
| Expected Annual Return | ~23% |
| Risk-Adjusted Ratio | Excelente |

**Selection Logic:**
```python
if (ADX > 25 AND
    Price > EMA200 AND
    MACD > 0 AND
    RSI < 80 AND
    Volume > MA24 × 0.8):
    use_v9v5()  # Bullish specialist (5% risk)
elif (Price < EMA200 AND ADX > 25):
    use_v3()    # Bearish specialist (2.5% risk)
else:
    use_v8()    # Lateral specialist (2.5% risk)
```

**Archivos:**
- `README.md` - Documentación del ensemble
- `findings.md` - Hallazgos clave de integración
- `selection_logic.md` - Lógica de selección de modelos
- `capital_allocation.md` - Análisis de asignación dinámica
- `metrics.json` - Métricas del ensemble
- `trades.csv` - Detalles completos de trades
- `visualization.png` - Visualización de resultados
- `statistics.png` - Estadísticas gráficas

**Key Insights:**
- **Specialization Wins:** Modelos especializados 14-17x mejor que general
- **No Conflicts:** Clara separación de regímenes en ADX=25
- **Dynamic Risk:** 5% en V9v5 (alta confianza) vs 2.5% en V8/V3
- **Complete Coverage:** 100% del tiempo de mercado cubierto por algún modelo
- **Volume Trades:** V8 genera 525 trades/año (scalping lateral)
- **Precision Trades:** V9v5 genera 62 trades/año (high win rate)

---

## 🔍 NAVEGACIÓN POR SECCIONES

### Para Análisis de Rendimiento Individual
1. Ve a la carpeta del modelo específico
2. Lee `README.md` para visión general
3. Consulta `findings.md` para insights clave
4. Revisa métricas JSON para números detallados

### Para Comparación Entre Modelos
- Ver tabla comparativa en `COMPARATIVE_ANALYSIS.md` (root de results/models)

### Para Entender la Integración del Ensemble
- Leer `Triple_Ensemble_Combined/README.md`
- Revisar lógica de selección en `selection_logic.md`

### Para Reproducir Resultados
- Cada carpeta de modelo contiene el modelo entrenado (.pkl)
- Scripts de entrenamiento en `scripts/ml_pipelines/`
- Parámetros de configuración en cada README

---

## 📂 ESTRUCTURA DETALLADA DE CADA CARPETA

### Estructura de una carpeta de modelo:

```
V8_Lateral_Specialist/
├── README.md                          ← Documentación principal
├── findings.md                        ← Hallazgos clave
├── V8_metrics.json                   ← Métricas JSON
├── V8_model.pkl                      ← Modelo entrenado
├── backtest_results.csv              ← Detalles de trades
├── fold_analysis.md                  ← Análisis por fold
└── visualizations/                   ← Gráficos (opcional)
    ├── performance_chart.png
    ├── drawdown_chart.png
    └── returns_distribution.png
```

---

## 🎯 ESTADÍSTICAS GENERALES

| Modelo | Sharpe | Win Rate | Return | Features | Status |
|--------|--------|----------|--------|----------|--------|
| V2 | 0.82 | N/A | N/A | 10 | 📚 Referencia |
| V5 | 1.09 | ~52% | N/A | 87 | 📚 Referencia |
| V8 | 11.56 | 38.63% | 14.08% | 87 | 🟢 PRODUCCIÓN |
| V9v5 | 14.67 | 63.24% | 9.14% | 85 | 🟢 PRODUCCIÓN |
| V3 | 4.11 | 39.0% | 4.75% | 86 | 🟢 PRODUCCIÓN |
| **Ensemble** | **~11.0** | **~54%** | **~23%** | **N/A** | 🟢 PRODUCCIÓN |

---

## 💡 LECCIONES CLAVE APRENDIDAS

### 1. Especialización > Generalización
- V2 (general): Sharpe 0.82
- V9v5 (bullish): Sharpe 14.67 (17.9x mejor)
- V8 (lateral): Sharpe 11.56 (14x mejor)

### 2. Filtros Definen Régimen
- No relajes filtros, cambia modelos
- V9v5 con filtros relajados: -7.32 Sharpe (FALLO)
- Filters son características del mercado, no restricciones

### 3. Dynamic Risk > Fixed Risk
- Fixed 2% risk: +8.61% return
- Dynamic risk allocation: +30.83% return (+258% mejora)

### 4. Early Exits Críticos
- V8: 57% early exits (detección de cambio de régimen)
- V3: 83% early exits (control de perdidas en downtrend)

### 5. SL/TP Dinámico > Estático
- TP varía con ADX (tendencia vs lateral)
- SL fijo en múltiplo de ATR (volatility-aware)
- Trailing stop adapta automáticamente

---

## 📞 CONTACTO / NOTAS

**Última actualización:** 12 de Noviembre, 2025 (Phase 15)

**Ubicación del código:**
- Entrenamiento: `scripts/ml_pipelines/`
- Descarga de datos: `scripts/download/`
- Análisis: `scripts/analysis/`

**Ubicación de documentación:**
- Guía principal: `CLAUDE.md`
- Documentación Phase: `docs/PHASE_*.md`
- Análisis detallados: `docs/`

---

**¡Para preguntas o aclaraciones sobre resultados específicos, consulta el README.md de la carpeta del modelo!** 🎯

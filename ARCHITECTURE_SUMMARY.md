# ARCHITECTURE SUMMARY - V9v5 COMPLETE SYSTEM

**Última Actualización:** Noviembre 10, 2025
**Estado:** ✅ PHASE 12 COMPLETO - LISTO PARA PAPER TRADING (PHASE 13)

---

## 🏗️ ARQUITECTURA GENERAL DEL PROYECTO

```
SCALPINGBOT PROJECT
├── 📊 DATA LAYER
│   ├── data/ (CSV files with OHLCV)
│   └── Raw data from Binance Futures & Spot
│
├── 🤖 ML LAYER
│   ├── V8: Production para Mercados Laterales (87% return, Sharpe 11.56)
│   ├── V9v5: Production para Mercados Alcistas (36% return, Sharpe 14.84) ⭐
│   └── V2 Baseline: 70 features originales
│
├── 🎯 EXECUTION LAYER
│   ├── Dynamic SL/TP Management
│   ├── Regime-based Position Sizing
│   └── Early Exit Conditions
│
└── 📈 BACKTESTING & VALIDATION
    ├── TimeSeriesSplit (5-fold)
    ├── Capital Simulation ($10k)
    └── Risk Metrics (Sharpe, Drawdown, Win Rate)
```

---

## 📁 ARCHIVOS CRÍTICOS POR FUNCIÓN

### 1. MODELOS PRINCIPALES

#### V9v5 DYNAMIC (Mercados Alcistas) ⭐ PRODUCTION
```
Archivo: scripts/ml_pipelines/ml_trading_pipeline_eth_v9_bullish_dynamic_v5.py

Características:
- Base: V2 baseline (70 features)
- Filtros Bullish (5 mandatorios):
  * ADX > 25 (confirma tendencia)
  * Price > EMA200 (alineación alcista)
  * +DI > -DI (momentum positivo)
  * MACD > 0 (positivo)
  * Volume > MA24 × 0.8
- Dynamic SL/TP (3 régimenes)
- Early exit conditions
- 86 trades validados en 2 años

Performance:
├─ Sharpe: 14.84 ⭐⭐⭐⭐⭐
├─ Win Rate: 61.75%
├─ Return: 9.38% (backtesting), 36.29% simulado ($10k)
├─ Max DD: -26.63%
└─ Folds Positivos: 5/5 (100%)

Comando:
$ source venv/bin/activate
$ python3 scripts/ml_pipelines/ml_trading_pipeline_eth_v9_bullish_dynamic_v5.py
```

#### V8 DYNAMIC (Mercados Laterales) ⭐ PRODUCTION
```
Archivo: scripts/ml_pipelines/ml_trading_pipeline_eth_final_v8_dynamic_sltp.py

Características:
- 87 features (V7B + Fibonacci + Dynamic SL/TP)
- Filtro Smart ADX (bloquea entries cuando ADX > 30)
- Trailing stop loss adaptativo
- Dynamic take profit
- Optimizado para consolidaciones

Performance:
├─ Sharpe: 11.56
├─ Win Rate: 38.63%
├─ Return: 87.12%
├─ Max DD: -21.46%
└─ Folds Positivos: 4/5

Comando:
$ source venv/bin/activate
$ python3 scripts/ml_pipelines/ml_trading_pipeline_eth_final_v8_dynamic_sltp.py
```

#### V2 BASELINE (Reference)
```
Archivo: scripts/ml_pipelines/ml_trading_pipeline.py

Características:
- 70 features originales
- Works all market conditions
- Sharpe: 0.7861 (baseline)
- Used for comparison & feature analysis
```

---

### 2. BACKTESTING & SIMULACIÓN

#### Backtesting Realista (V9v5 with $10k capital) ✅ CORRECTO
```
Archivo: scripts/backtesting/backtest_v9v5_realistic.py

Qué hace:
- Toma datos reales de cada fold del backtesting de V9v5
- Simula $10,000 USD capital inicial
- Aplica comisiones reales (0.06%) + slippage (0.05%)
- Calcula reinversión de ganancias (compounding)
- Genera evolución del capital fold por fold
- Calcula VaR, CVaR, Max Drawdown

Output:
├─ Capital Final: $13,629.03
├─ Retorno Total: +36.29% (+18.15% anualizado)
├─ Max Drawdown: -26.63%
└─ Conclusión: ✅ PROCEDER A PAPER TRADING

Comando:
$ source venv/bin/activate
$ python3 scripts/backtesting/backtest_v9v5_realistic.py
```

#### Backtesting Alternativo (Trade-by-trade simulation)
```
Archivo: scripts/backtesting/backtest_v9v5_capital.py

Nota: Este archivo intenta simular trades individuales
Status: ❌ NO UTILIZAR (resultados inconsistentes)
Usar: backtest_v9v5_realistic.py en su lugar
```

---

### 3. UTILIDADES CRÍTICAS

#### Dynamic SL/TP Module
```
Archivo: scripts/utils/dynamic_sltp.py

Funciones:
├─ calculate_trailing_sl()
│  └─ Trailing stop que sube con precio pero no baja
├─ calculate_dynamic_tp()
│  └─ TP régimen-dependiente según ADX
├─ check_early_exit_conditions()
│  └─ Detecta cambios de tendencia/regime
└─ apply_dynamic_sltp_to_signals()
   └─ Función principal para backtesting

Parámetros Estándar V9v5:
├─ initial_sl_mult=2.0 (SL = 2.0 × ATR)
├─ trail_mult=1.5 (Trailing = 1.5 × ATR)
├─ lateral_tp=2.0 (ADX < 25: TP = 2.0 × ATR)
├─ moderate_tp=3.0 (ADX 25-35: TP = 3.0 × ATR)
└─ strong_tp=5.0 (ADX > 35: TP = 5.0 × ATR)
```

---

### 4. DOCUMENTACIÓN PRINCIPAL

#### Resumen Ejecutivo (FASE 12)
```
Archivo: FASE_12_RESUMEN_EJECUTIVO_V9v5.md

Contenido:
- Resultados backtesting V9v5
- Métricas de rendimiento
- Análisis por fold
- Proyección paper trading
- Comparativa V8 vs V9v5
- Recomendación final: ✅ PAPER TRADING
```

#### Instrucciones Paper Trading (FASE 13)
```
Archivo: FASE_13_INSTRUCCIONES_PAPER_TRADING.md

Contenido:
- Setup opciones (Testnet, Manual, TradingView)
- Métricas diarias a trackear
- Criterios de alerta (Red Flags)
- Debugging tips
- Ejemplo trade real
- Transición a live trading

Duración: 4 semanas
Objetivo: Validar V9v5 en condiciones reales
```

#### Journal Template
```
Archivo: PAPER_TRADING_JOURNAL_TEMPLATE.md

Contenido:
- Template para 4 semanas
- Registro detallado por trade
- Daily log template
- Resumen final con criterios go-live
- Ready to print & fill manually
```

#### Explicación Técnica Completa
```
Archivo: EXPLICACION_V9v5_COMPLETA.md

Contenido:
- Explicación paso a paso de V9v5
- 5 filtros bullish con ejemplos reales
- Dynamic SL/TP con números
- Early exit conditions
- Escenarios: TP hit, SL hit, Early exit
```

---

## 🔄 FLUJO DE DATOS

### Data Pipeline
```
1. DESCARGAR DATOS
   └─ scripts/download/download_binance_*.py

2. PROCESAR & FEATURES
   └─ ml_trading_pipeline_eth_v9_bullish_dynamic_v5.py:
      ├─ Load raw OHLCV
      ├─ Calculate 70+ technical indicators
      ├─ Apply triple-barrier labeling
      └─ Output: training dataset

3. ENTRENAR & VALIDAR
   └─ XGBoost + 5-fold TimeSeriesSplit
      ├─ Fold 1: Train on 2023-11 a 2024-11
      ├─ Fold 2: Train on 2024-03 a 2025-02
      ├─ Fold 3: Train on 2024-06 a 2025-05
      ├─ Fold 4: Train on 2024-09 a 2025-08
      └─ Fold 5: Train on 2024-12 a 2025-11

4. GENERAR SEÑALES
   └─ Per fold:
      ├─ Predict on test data
      ├─ Apply bullish filters
      ├─ Generate entry signals
      └─ Apply dynamic SL/TP

5. BACKTEST
   └─ vectorbt backtesting:
      ├─ Execute entries/exits
      ├─ Calculate PnL per trade
      ├─ Aggregate metrics
      └─ Output: performance metrics

6. VALIDAR CAPITAL
   └─ backtest_v9v5_realistic.py:
      ├─ Simulate $10k initial
      ├─ Apply real commissions
      ├─ Track evolution per fold
      └─ Output: equity curve
```

---

## ⚙️ PARÁMETROS CLAVE

### Model Training (XGBoost)
```python
model_params = {
    'max_depth': 3,           # Evita overfitting
    'learning_rate': 0.05,    # Learning speed
    'n_estimators': 100,      # Num trees
    'random_state': 42,       # Reproducibility
    'scale_pos_weight': ratio_desequilibrio  # Class imbalance
}
```

### Triple Barrier Labeling
```python
tp_atr_multiplier = 3.0      # TP = 3.0 × ATR (for training)
sl_atr_multiplier = 1.5      # SL = 1.5 × ATR (for training)
n_bars_future = 24           # 24 hours lookahead
```

### Bullish Filters (Entry Rules)
```python
ADX_THRESHOLD = 25           # Must be > 25 for trend
RSI_THRESHOLD = 80           # Must be < 80 (not overbought)
VOLUME_THRESHOLD = 0.8       # Must be > 0.8 × MA24
# Additional: Price > EMA200, +DI > -DI, MACD > 0
```

### Dynamic SL/TP (Execution)
```python
initial_sl_mult = 2.0        # SL = 2.0 × ATR
trail_mult = 1.5             # Trailing = 1.5 × ATR
lateral_tp = 2.0             # ADX < 25: TP = 2.0 × ATR
moderate_tp = 3.0            # ADX 25-35: TP = 3.0 × ATR
strong_tp = 5.0              # ADX > 35: TP = 5.0 × ATR
```

### Risk Management
```python
RISK_PER_TRADE = 0.02        # 2% of account per trade
COMMISSION = 0.0006          # 0.06% Binance Maker
SLIPPAGE = 0.0005            # 0.05% assumed
INITIAL_CAPITAL = 10000      # $10k for simulation
```

---

## 🎯 WORKFLOW EJECUCIÓN

### Día 1: Backtesting Inicial
```bash
# Activar environment
source venv/bin/activate

# Ejecutar modelo V9v5
python3 scripts/ml_pipelines/ml_trading_pipeline_eth_v9_bullish_dynamic_v5.py
└─ Output: Métricas por fold, feature importance

# Simular con capital
python3 scripts/backtesting/backtest_v9v5_realistic.py
└─ Output: Evolución capital, PnL total, drawdown

# Resultado esperado:
├─ Sharpe: 14.84 ✅
├─ Return: 36.29% en 2 años ✅
├─ Folds+: 5/5 ✅
└─ Recomendación: Paper Trading ✅
```

### Semanas 1-4: Paper Trading (PHASE 13)
```
Día 1 (Nov 17):
├─ Generar signals V9v5 → 09:00 UTC
├─ Verificar setup (ADX, Price, MACD, RSI, Volume)
├─ Esperar entries
└─ Registrar en PAPER_TRADING_JOURNAL_TEMPLATE.md

Día 2-28 (Nov 18 - Dec 14):
├─ Repetir generación de signals
├─ Monitorear performance
├─ Registrar cada trade con slippage/comisiones reales
├─ Weekly review cada viernes
└─ Compilar journal final

Criterios Go-Live:
├─ ✅ Win rate 50-65%
├─ ✅ Sharpe > 8
├─ ✅ Max DD < -30%
├─ ✅ Profit Factor > 1.4
└─ ✅ No red flags
```

### Mes 2+: Live Trading (PHASE 14)
```
Si Phase 13 exitosa:
├─ Iniciar con $1,000 USD (10% of backtest capital)
├─ Usar mismos parámetros de paper trading
├─ Monitorear diariamente
├─ Escalar a $5k después de 3 meses positivos
└─ Dual strategy: V8 (laterales) + V9v5 (bullish)
```

---

## 📊 COMPARATIVA DE MODELOS

### Lateral Markets (V8)
```
Sharpe: 11.56
Win Rate: 38.63%
Return: 87.12%
Max DD: -21.46%
Best for: Consolidations (ADX < 30)
Strategy: Quick entries & exits, tight TP
```

### Bullish Markets (V9v5)
```
Sharpe: 14.84 ⭐
Win Rate: 61.75%
Return: 36.29% (simulated)
Max DD: -26.63%
Best for: Trends (ADX > 25)
Strategy: Let winners run, wider TP
```

### Dual Strategy Recommendation
```
IMPLEMENT:
├─ V8 when: ADX < 20 (lateral markets)
│  └─ Entry: Daily at 09:00 UTC
│  └─ Expected: 1-2 trades/week
│
└─ V9v5 when: ADX > 25 (bullish markets)
   └─ Entry: Daily at 09:00 UTC
   └─ Expected: 1-2 trades/week

RESULT: 2-4 trades/week diversified by regime
```

---

## ✅ CHECKLIST IMPLEMENTACIÓN

### ✅ FASE 12 (COMPLETADA)
- [x] V9 model development
- [x] Dynamic SL/TP implementation
- [x] 5-fold backtesting
- [x] Capital simulation ($10k)
- [x] Documentation completa
- [x] Performance validation (Sharpe 14.84)

### ⏳ FASE 13 (PAPER TRADING)
- [ ] Setup Binance Testnet OR manual tracking
- [ ] Generate signals diarios
- [ ] Monitor entry/exit execution
- [ ] Track slippage vs expected
- [ ] Weekly reviews
- [ ] Final go/no-go decision (Day 28)

### 📊 FASE 14 (LIVE TRADING)
- [ ] Approve paper trading results
- [ ] Deposit $1,000 USD
- [ ] Execute with V9v5
- [ ] Monitor closely
- [ ] Scale to $5k after 3 months

---

## 🔧 TROUBLESHOOTING RÁPIDO

| Problema | Causa | Solución |
|----------|-------|----------|
| ModuleNotFoundError | venv no activado | `source venv/bin/activate` |
| Pocas trades | ADX < 25 en paper trading | Cambiar a V8 o esperar trend |
| Slippage alto | Position size muy grande | Reducir a 1% risk per trade |
| SL hits frecuentes | SL multiplier muy bajo | Aumentar 2.0 → 2.5 |
| Different results vs backtest | Parámetros inconsistentes | Verificar feature_cols, labeling |

---

## 📞 CONTACTOS & REFERENCIAS

### Documentación Clave
```
1. FASE_12_RESUMEN_EJECUTIVO_V9v5.md
   └─ Lee primero: resultados ejecutivos

2. FASE_13_INSTRUCCIONES_PAPER_TRADING.md
   └─ Lee antes de FASE 13: instrucciones detalladas

3. EXPLICACION_V9v5_COMPLETA.md
   └─ Lee si necesitas entender la estrategia

4. PAPER_TRADING_JOURNAL_TEMPLATE.md
   └─ Usa para tracking durante FASE 13
```

### Código Referencia
```
V9v5 Model: scripts/ml_pipelines/ml_trading_pipeline_eth_v9_bullish_dynamic_v5.py
Dynamic SL/TP: scripts/utils/dynamic_sltp.py
Backtesting: scripts/backtesting/backtest_v9v5_realistic.py
```

---

**Generado por:** Claude Code
**Última Actualización:** Noviembre 10, 2025
**Status:** ✅ FASE 12 COMPLETO - LISTO PARA FASE 13

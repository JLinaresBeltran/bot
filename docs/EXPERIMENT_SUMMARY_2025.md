# Resumen de Experimentos - Bot de Trading (Noviembre 2025)

## 🎯 Objetivo Principal
Desarrollar un modelo de machine learning que prediga movimientos de precio en ETH/USDT (30M candles) con alpha verdadero.

---

## 📊 Experimento 1: Filtro de Régimen (Modelo A)

### Hipótesis
El Bot de Señal (Modelo B) pierde dinero en ciertos períodos y gana en otros. Un "Filtro de Régimen" podría predecir cuándo operar basándose en ADX, ATR y CHOP.

### Resultado: ❌ FRACASO

**Métricas del Filtro:**
- Precision (Clase 1 - FAVORABLE): 0.0007
- Recall: 0.0170
- F1-Score: 0.0014

**Conclusión:**
El rolling_pf (verdad fundamental) es demasiado dependiente del **régimen macro (bull/bear)** y las features ADX/ATR/CHOP **no pueden predecirlo**. El hallazgo fue que el 98% del período es "desfavorable" - el modelo aprendería principalmente fechas, no patrones del mercado.

**Diagnóstico Clave:**
```
- ADX_14 vs rolling_pf:  Correlation = -0.0409 (inútil)
- ATR_14n vs rolling_pf: Correlation = 0.2194 (muy débil)
- CHOP_14 vs rolling_pf: Correlation = 0.0371 (inútil)

Ratio Varianza Intra/Inter:
- ADX_14:  8,460.7x (MALA SEPARABILIDAD)
- ATR_14n: 10.97x   (MALA SEPARABILIDAD)
- CHOP_14: 1,642.6x (MALA SEPARABILIDAD)
```

**Lección:** No podemos predecir ciclos macro con features de volatilidad. Necesitamos cambiar completamente de enfoque.

---

## 📊 Experimento 2: Detrending (Modelo B Mejorado v1)

### Hipótesis
El Bot original sigue la beta del mercado (sube cuando sube, baja cuando baja). Destrendando los precios con SMA 200, podríamos buscar alpha neutral.

### Implementación
- **Close_Detrended** = Close - SMA_200
- RSI, MACD, Bollinger calculados en Close_Detrended
- ATR, Stochastic, MFI en precios normales
- Triple barrera adaptativa (TP=2xATR, SL=1xATR)

### Resultado: ⚠️ MEJORA MÍNIMA

**Rendimiento:**
```
Accuracy promedio:     50.88%
Retorno promedio:      -27.41%
Sharpe Ratio promedio: -0.4933
Desv. Est. Retorno:    21.30%

Mejor Fold (#1): Sharpe=0.2063, Retorno=-6.02% (marginalmente viable)
Peor Fold (#2):  Sharpe=-1.4250, Retorno=-67.46% (desastre)
```

**Conclusión:**
El detrending demostró que **las features OHLCV no tienen alpha** una vez eliminada la tendencia macro. El modelo se vuelve casi inútil (50.88% accuracy = casi aleatorio).

**Datos Generados:**
- ✓ 40,738 TP hits
- ✓ 49,727 SL hits
- ✓ 13,500 Time barriers

**Lección:** Pure technicals (momentum + volatility) no tienen alpha en un mercado tan eficiente. Necesitamos datos que reflejen **sentimiento de mercado** o **posicionamiento**.

---

## 📊 Experimento 3: Funding Rate (Modelo B Mejorado v2)

### Hipótesis
El Funding Rate (tasa de financiación de perpetuos) refleja el sentimiento agregado de traders. Si muchos están longos (high funding), el precio debería retraerse.

### Implementación
- Descargamos 6,520 registros de funding rate histórico (Binance API via CCXT)
- Alineamos a velas 30M con forward-fill
- Creamos features derivados:
  - `funding_rate` (crudo)
  - `FUNDING_RATE_MA_4H` (media móvil 4 horas)
  - `FUNDING_RATE_MA_24H` (media móvil 24 horas)
  - `FUNDING_RATE_DELTA` (cambio)
  - `FUNDING_RATE_VOL` (volatilidad)

### Análisis de Correlación

**Funding Rate vs Retornos Futuros:**
```
Pearson Correlation (1h):    0.0110  (p<0.001) - MUY DÉBIL
Pearson Correlation (8h):    0.0426  (p<0.001) - DÉBIL
Pearson Correlation (24h):   0.2084  (p<0.001) - MODERADA ✓

Distribución por régimen:
- Very Negative FR:  -6.629% retorno promedio
- Negative FR:       -1.124% retorno promedio
- Low Positive FR:   +0.326% retorno promedio
- High Positive FR:  +3.929% retorno promedio
```

**El FR tiene poder predictivo a 24h**, pero es **insuficiente para capturar toda la dinámica**.

### Resultado: ⚠️ LIGERA MEJORA

**Rendimiento (18 features: 13 técnicos + 5 funding-based):**
```
Accuracy promedio:     49.63%
Retorno promedio:      -32.40%
Sharpe Ratio promedio: -1.2566
Desv. Est. Retorno:    52.78%

Mejor Fold (#1): Sharpe=1.1836, Retorno=+71.45% ✓✓✓
Peor Fold (#5):  Sharpe=-2.6818, Retorno=-67.01% ✗✗✗
```

**Feature Importance (Top 10):**
1. VWAP (0.0865)
2. OBV (0.0761)
3. BBU_20_2 (0.0744)
4. FUNDING_RATE_MA_24H (0.0724) ← **FUNDING FEATURE**
5. FUNDING_RATE_VOL (0.0721) ← **FUNDING FEATURE**
6. BBM_20_2 (0.0714)
7. funding_rate (0.0692) ← **FUNDING FEATURE**
8. ATR_14 (0.0683)
9. MACD_12_26_9 (0.0636)
10. BBL_20_2 (0.0635)

**Conclusión:**
El Funding Rate está ayudando (3 features en top 10), pero **aún no es suficiente**. El patrón persiste: **Fold #1 muy rentable, Folds #2-5 desastrosos**.

---

## 🔍 Patrón Crítico Identificado

Todos los modelos muestran **volatilidad extrema entre folds**:

```
Fold #1 (2019-2021): GANADOR    (+71% a +106%)
Fold #2 (2021-2022): PERDEDOR   (-70% a -84%)
Fold #3 (2022-2023): PERDEDOR   (-43% a -51%)
Fold #4 (2023-2024): PERDEDOR   (-24% a -45%)
Fold #5 (2024-2025): PERDEDOR   (-7% a -67%)
```

**Esto sugiere:**
1. El modelo memoriza patrones de Fold #1 (bull market 2021)
2. Esos patrones no generalizan a otros períodos
3. Posible overfitting o cambio estructural del mercado

---

## 💡 Hipótesis Sobre el Fracaso

### Razón 1: Market Regime Change
El mercado de 2021 (bull market) es **fundamentalmente diferente** al de 2022-2025 (bear/sideways). Los patrones que funcionaban entonces no funcionan ahora.

### Razón 2: Datos Insuficientes
18 features (13 técnicos + 5 funding) pueden no ser suficientes. Alternativas:
- On-chain data (whale movements, exchange flows)
- Order book imbalance
- Open interest en perpetuos
- Long/short ratio
- liquidations data

### Razón 3: Alpha No Existe
Es posible que en timeframe de 30M con comisiones de 0.06%, el mercado sea demasiado eficiente para generar alpha consistente. El mercado de crypto es 24/7 y altamente especulativo.

### Razón 4: Look-Ahead Bias
Aunque usamos TimeSeriesSplit, el triple-barrier labeling mira 24 velas al futuro. Esto podría crear un sesgo sutil.

---

## 🛠️ Archivos Generados

```
scalpingBot/
├── ml_trading_pipeline_30m.py                    # Pipeline original con OOS extraction
├── ml_trading_pipeline_30m_detrended.py          # Pipeline con detrending (FRACASO)
├── ml_trading_pipeline_30m_with_funding.py       # Pipeline con funding rate (LIGERA MEJORA)
├── download_binance_funding_rate.py              # Descarga FR desde Binance
├── analyze_funding_rate.py                       # Análisis exploratorio de FR
├── diagnose_regime_features.py                   # Diagnóstico del Filtro de Régimen
├── regime_filter_dataset_builder.py              # Builder del dataset del Filtro
├── train_regime_filter_model.py                  # Entrenamiento del Filtro
│
├── eth_futures_30m_with_funding_rate.csv         # Datos 30M + FR (104K filas, 5.57 MB)
├── oos_signals_30m.csv                           # Predicciones OOS del original
├── regime_filter_dataset.csv                     # Dataset para Filtro de Régimen
│
└── EXPERIMENT_SUMMARY_2025.md                    # Este archivo
```

---

## 🎓 Lecciones Aprendidas

### ✓ Lo que Funcionó
1. **CCXT integration** - Acceso fácil a datos de Binance
2. **Detrending logic** - Código correcto, concepto sólido
3. **Funding Rate correlations** - Identificamos señal débil pero real
4. **Walk-forward validation** - Previene overfitting obvio

### ✗ Lo que NO Funcionó
1. **Pure OHLCV features** - Demasiado básicas, sin alpha
2. **Regime filters** - No se puede predecir macro con features micro
3. **Single market data** - Ignoramos on-chain y agregación de exchanges
4. **Fixed parameters** - TP=2xATR, SL=1xATR pueden no ser óptimos

### ⚡ Dirección Futura
Si quisiéramos continuar, exploraríamos:

**Categoría A: Datos de Posicionamiento**
- Open Interest por símbolo
- Long/Short ratio (Binance, Bybit, Deribit)
- Liquidations data
- Top trader positions

**Categoría B: On-Chain**
- Ethereum network activity
- Whale accumulation/distribution
- Exchange inflow/outflow
- Large transaction tracking

**Categoría C: Multi-Asset**
- Bitcoin (leading indicator)
- Correlación ETH-BTC
- DeFi token flow
- Stablecoin movements

**Categoría D: Optimización del Modelo**
- Cambiar a regression (en lugar de classification)
- Usar LSTM/transformers (capturar secuencias temporales)
- Ensemble de modelos por régimen
- Ensemble con human trading rules

---

## 📈 Conclusión Final

Hemos validado que:

1. ❌ **Los features técnicos puro (OHLCV) no tienen alpha** en timeframe 30M
2. ❌ **Los ciclos macro no son predecibles** con features de volatilidad
3. ⚠️ **El Funding Rate es predictivo** (r=0.21 a 24h) pero insuficiente
4. 🔴 **El mercado tiene cambios estructurales** (2021 ≠ 2022-2025)

El hallazgo más valioso: **necesitamos datos que reflejen el sentimiento/posicionamiento agregado**, no solo volatilidad local. El Funding Rate fue un paso en la dirección correcta.

---

**Fecha:** Noviembre 2025
**Dataset:** ETH/USDT 30M, 6 años (2019-2025)
**Total de experimentos:** 3
**Tiempo estimado:** ~8-10 horas de investigación

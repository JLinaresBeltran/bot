# Pivote de Estrategia: De 1M a 15M (Day Trading)

## Resumen Ejecutivo

Después de comprobar que las features técnicas **NO pueden predecir** movimientos de 1M con R:R 1:1 (Sharpe -85.91, Win Rate 20%), hemos pivotado a un timeframe más grande: **15 minutos (Day Trading)**.

La hipótesis es que en timeframes mayores:
1. Hay menos ruido de mercado
2. Mejor relación señal-a-ruido
3. Mayor predictibilidad con indicadores técnicos

---

## Cambios Implementados

### 1. **Datos Descargados**

```
Script: download_binance_dual_markets_15m_4y.py
Timeframe: 15M (15 minutos)
Período: 4 años (1460 días = ~140,000 velas)
Futuro: eth_futures_15m_data_4y.csv
Spot: eth_spot_15m_data_4y.csv
```

**Razón:** 4 años de datos proporciona suficiente historia para:
- Entrenar modelos robustos
- Validar en múltiples ciclos de mercado
- Evitar overfitting a períodos específicos

### 2. **Pipeline Modificado**

```
Original (ml_trading_pipeline.py):
  - Timeframe: 1M
  - Datos: 90 días
  - n_bars_future: 30 (30 minutos)
  - R:R: 1:1 (TP=ATR, SL=ATR)

Nuevo (ml_trading_pipeline_15m.py):
  - Timeframe: 15M
  - Datos: 4 años
  - n_bars_future: 96 (1440 minutos = 1 día)
  - R:R: 1:1 (TP=ATR, SL=ATR)
```

### 3. **Features Sin Cambios**

Se mantienen los 13 indicadores técnicos:
- RSI_14, ATR_14
- MACD_12_26_9, MACDh_12_26_9
- Bollinger Bands (BBL, BBM, BBU)
- Stochastic (STOCHk, STOCHd)
- Volumen: OBV, MFI_14, VWAP, VOL_MOM

### 4. **Validación Sin Cambios**

Se mantiene:
- TimeSeriesSplit con 5 folds (walk-forward)
- Desequilibrio de clases: scale_pos_weight
- XGBoost con parámetros idénticos
- Backtesting con vectorbt

---

## Parámetros Clave (15M)

### Triple Barrera Adaptativa

```python
n_bars_future = 96      # 96 velas * 15min = 1440min = 1 día
tp_atr_multiplier = 1.0 # TP = Precio + 1*ATR
sl_atr_multiplier = 1.0 # SL = Precio - 1*ATR
```

**Interpretación:**
- Horizonte: 1 día de trading (aproximadamente)
- Ganancia esperada: 1 ATR
- Pérdida máxima: 1 ATR
- R:R 1:1 (mismo riesgo y recompensa)

### Validación Temporal

```
TimeSeriesSplit(n_splits=5):
  Fold 1: Train en 20% primero, Test en siguiente 20%
  Fold 2: Train en 40% primero, Test en siguiente 20%
  Fold 3: Train en 60% primero, Test en siguiente 20%
  Fold 4: Train en 80% primero, Test en siguiente 20%
  Fold 5: Train en 100% primero, Test en todo (actualización)
```

---

## Hipótesis

### ¿Por qué 15M podría funcionar mejor?

1. **Menos Ruido**
   - 1M: Principalmente noise (bid-ask bounces)
   - 15M: Señales de corto plazo + tendencia intraday

2. **Mejor Predictibilidad de Indicadores**
   - RSI, MACD, Bollinger más confiables en 15M
   - ATR más estable (menos picos erráticos)

3. **Ciclos Más Claros**
   - Patrones de reversal más obvios
   - Soporte/resistencia más marcados

4. **Menos Ejecución de Órdenes**
   - 140,000 velas en 4 años ≈ 3,500 velas/año
   - Mucho más manejable que 50,000+/año en 1M

---

## Línea de Tiempo

### Fase 1: Descarga (En Progreso)
```
Status: Descargando 4 años de datos
Script: download_binance_dual_markets_15m_4y.py
Tiempo estimado: 8-12 horas
Background Shell ID: 42045a
```

### Fase 2: Procesamiento (Cuando termina Fase 1)
```
Script: ml_trading_pipeline_15m.py
Acciones:
  1. Cargar futures_15m_data_4y.csv + spot_15m_data_4y.csv
  2. Fusión inner join por timestamp
  3. Feature engineering (13 indicadores)
  4. Triple barrera adaptativa (96 velas, R:R 1:1)
  5. TimeSeriesSplit 5-fold validation
  6. Reporte final
Tiempo estimado: 30-60 minutos
```

### Fase 3: Análisis de Resultados
```
Métricas clave:
  - Sharpe Ratio promedio (debe ser > -20)
  - Win Rate (debe ser > 30%)
  - Profit Factor (debe ser > 0.5)
  - Consistencia entre folds
```

---

## Métricas de Éxito

### Objetivo: Mejorar respecto a 1M (R:R 1:1)

| Métrica | 1M Baseline | Objetivo 15M | Mejora |
|---------|---------|----------|--------|
| **Sharpe Ratio** | -85.91 | > -30 | 3.8x mejor |
| **Win Rate** | 20.04% | > 35% | 75% mejor |
| **Profit Factor** | 0.18 | > 0.50 | 2.8x mejor |
| **Accuracy** | 50.33% | > 55% | Ligera mejora |

Si conseguimos estas mejoras, la estrategia será viable.

---

## Comandos para Monitorear

### Ver progreso de descarga
```bash
BashOutput 42045a  # Shell ID de descarga
```

### Ver archivos descargados
```bash
ls -lh eth_futures_15m_data_4y.csv eth_spot_15m_data_4y.csv
```

### Ejecutar pipeline cuando esté lista
```bash
python3 ml_trading_pipeline_15m.py
```

---

## Archivo: Cambios en el Código

### download_binance_dual_markets_15m_4y.py (Nuevo)
```
TIMEFRAME = '15m'
DAYS_BACK = 1460
FUTURES_OUTPUT_FILE = 'eth_futures_15m_data_4y.csv'
SPOT_OUTPUT_FILE = 'eth_spot_15m_data_4y.csv'
```

### ml_trading_pipeline_15m.py (Copia modificada)
```
futures_file = 'eth_futures_15m_data_4y.csv'
spot_file = 'eth_spot_15m_data_4y.csv'
n_bars_future = 96  # (cambio de 30)
tp_atr_multiplier = 1.0
sl_atr_multiplier = 1.0
```

---

## Próximos Pasos

1. ✅ **Crear script de descarga** (completado)
2. ✅ **Iniciar descarga 4 años 15M** (en progreso, Shell 42045a)
3. ⏳ **Esperar a que termine descarga** (~8-12 horas)
4. ⏳ **Ejecutar ml_trading_pipeline_15m.py**
5. ⏳ **Analizar resultados y comparar con 1M**
6. ⏳ **Decidir si continuar o pivotar nuevamente**

---

## Notas

- Los datos están descargándose secuencialmente (Futuros primero, luego Spot)
- Cada pausa es de 5 segundos entre descargas para respetar rate limits
- Si la descarga falla, simplemente ejecutar nuevamente el script
- El pipeline 15M es idéntico al de 1M, solo cambian los datos de entrada

**Última actualización:** 2025-11-07 19:17 UTC
Tiempo estimado hasta resultados: 9-13 horas

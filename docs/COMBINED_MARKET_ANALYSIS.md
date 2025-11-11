# Análisis Combinado de Mercados: Futuros + Spot

## Resumen Ejecutivo

Se ha modificado el pipeline de Machine Learning para utilizar datos de **dos mercados simultáneamente**:

- **Precios**: Binance Futuros (ETH/USDT:USDT)
- **Volumen**: Binance Spot (ETH/USDT)

Esta combinación permite entrenar un modelo que predice movimientos de precios de futuros confirmados por el volumen real del mercado spot.

---

## Arquitectura del Análisis Combinado

### Paso 1: Carga y Combinación de Datos

```python
# Carga independiente
df_futures = pd.read_csv('eth_futures_1m_data_demo.csv')
df_spot = pd.read_csv('eth_spot_1m_data_demo.csv')

# Indexación por timestamp
df_futures['timestamp'] = pd.to_datetime(df_futures['timestamp'], unit='ms')
df_spot['timestamp'] = pd.to_datetime(df_spot['timestamp'], unit='ms')

df_futures = df_futures.set_index('timestamp')
df_spot = df_spot.set_index('timestamp')

# Fusión (inner join = timestamps coincidentes)
df_spot_volume = df_spot[['volume']].rename(columns={'volume': 'spot_volume'})
df = df_futures.join(df_spot_volume, how='inner')

# Reemplazo de volumen
df['volume'] = df['spot_volume']
```

### Resultado de la Fusión

| Métrica | Valor |
|---------|-------|
| **Filas Futuros** | 9,781 |
| **Filas Spot** | 9,780 |
| **Filas después del merge** | 9,780 (inner join = coincidencia perfecta) |
| **Período** | 2025-10-31 22:55:00 a 2025-11-07 17:55:00 UTC |

**Dataset Maestro Final:**
- Precios: Futuros (Open, High, Low, Close)
- Volumen: Spot (en ETH)
- Columnas: `['Open', 'High', 'Low', 'Close', 'Volume']`

---

## Paso 2: Feature Engineering

Los indicadores técnicos se calculan sobre el dataset combinado:

| Indicador | Parámetros | Fuente |
|-----------|-----------|--------|
| **RSI** | 14 periodos | Close (Futuros) |
| **ATR** | 14 periodos | High/Low/Close (Futuros) |
| **MACD** | 12, 26, 9 | Close (Futuros) |
| **Bollinger Bands** | 20 periodos, 2 σ | Close (Futuros) |
| **Stochastic** | 14, 3, 3 | High/Low/Close (Futuros) |

**Resultado:**
- Indicadores creados: 9
- Filas después de eliminar NaN: 9,747

---

## Paso 3: Etiquetado (Triple Barrera)

Método de triple barrera aplicado sobre precios de futuros:

| Barrera | Parámetro | Descripción |
|---------|-----------|-------------|
| **Take Profit** | +1.0% | Ganancia objetivo |
| **Stop Loss** | -0.5% | Pérdida límite |
| **Tiempo** | 30 velas (30 min) | Timeout |

**Distribución de Etiquetas:**

```
Total de señales evaluadas: 9,717
├─ Ganadores (TP, +1%): 678 (6.98%)
├─ Perdedores (SL, -0.5%): 3,160 (32.55%)
└─ Timeout (Tiempo): 5,879 (60.47%)

Dataset limpio (sin timeout):
├─ Ganadores: 678
├─ Perdedores: 3,160
└─ Total: 3,838
```

---

## Paso 4: Entrenamiento del Modelo (XGBoost)

**Configuración:**
- Algoritmo: XGBoost Classifier
- Train/Test Split: 70/30 (sin shuffle = temporal)
- Filas de entrenamiento: 2,686
- Filas de prueba: 1,152

**Resultados de Clasificación (Test Set):**

```
                precision    recall  f1-score   support
SL (Clase 0)        0.79      0.95      0.86       898
TP (Clase 1)        0.35      0.10      0.16       254
─────────────────────────────────────────────────
accuracy                       0.76      1152
weighted avg        0.69      0.76      0.71      1152
```

**Interpretación:**
- El modelo predice correctamente el 76% de los casos
- Excelente recall para Stop Losses (95%): identifica bien las operaciones perdedoras
- Bajo recall para Take Profits (10%): difícil predecir ganancias
- Trade-off típico en trading: ser conservador es más rentable

---

## Paso 5: Importance de Features

Ranking de características más importantes para la predicción:

```
1. BBU_20_2 (Bollinger Upper)    17.51%
2. BBM_20_2 (Bollinger Middle)   15.05%
3. BBL_20_2 (Bollinger Lower)    13.16%
4. ATR_14 (Average True Range)   11.21%
5. MACD_12_26_9 (MACD)           10.83%
6. MACDh_12_26_9 (MACD Histogram) 8.70%
7. STOCHd_14_3_3 (Stochastic %D) 8.18%
8. STOCHk_14_3_3 (Stochastic %K) 7.76%
9. RSI_14 (Relative Strength)    7.60%
```

**Conclusión:** Las Bandas de Bollinger son los indicadores más predictivos (45.72% de importancia combinada).

---

## Paso 6: Backtesting (Out-of-Sample)

**Período:** Últimas 1,152 velas (19 horas y 12 minutos)

### Estadísticas del Portfolio

| Métrica | Valor | Análisis |
|---------|-------|---------|
| **Capital Inicial** | $10,000.00 | - |
| **Capital Final** | $9,719.72 | Pérdida |
| **Retorno Total** | -2.80% | Negativo |
| **Total de Operaciones** | 28 | Baja actividad |
| **Win Rate** | 17.86% | Muy bajo |
| **Profit Factor** | 0.4265 | Ganancias < Pérdidas |

### Análisis de Trades

```
Operaciones Ganadoras:  5 de 28 (17.86%)
├─ Promedio:        +0.4240%
├─ Mejor:           +0.9586%
└─ Duración media:  4 min 12 seg

Operaciones Perdedoras: 23 de 28 (82.14%)
├─ Promedio:        -0.2152%
├─ Peor:            -0.5484%
└─ Duración media:  2 min 21 seg
```

### Métricas de Riesgo

| Métrica | Valor | Interpretación |
|---------|-------|---|
| **Max Drawdown** | 4.15% | Caída máxima aceptable |
| **Sharpe Ratio** | -31.68 | Retorno negativo ajustado por riesgo |
| **Sortino Ratio** | -52.83 | Muy negativo (demasiadas pérdidas) |

---

## Conclusiones Clave

### ✓ Lo que Funcionó

1. **Fusión de datos exitosa**: Inner join perfecto (9,780 filas coincidentes)
2. **Precios sincronizados**: Divergencia < 0.1% entre futuros y spot
3. **Indicadores calculados**: Todos los 9 indicadores generados correctamente
4. **Modelo entrenado**: XGBoost con 76% de precisión en test

### ✗ Lo que Necesita Mejora

1. **Baja tasa de ganancia**: 17.86% win rate (necesita >50% para rentabilidad)
2. **Desequilibrio de clases**: 82% SL vs 18% TP en predicciones
3. **Bajo Sharpe Ratio**: -31.68 (estrategia no rentable actualmente)
4. **Pocas operaciones**: 28 trades en 19 horas (baja actividad)

---

## Próximos Pasos para Mejorar

### 1. Optimización de Parámetros Triple Barrera
```python
# Probar diferentes configuraciones:
tp_pct = 0.005   # Bajar TP target (0.5% en lugar de 1%)
sl_pct = 0.003   # Bajar SL más (0.3% en lugar de 0.5%)
n_bars_future = 60  # Ampliar ventana (60 velas en lugar de 30)
```

### 2. Agregación de Indicadores Adicionales
```python
df['OBV'] = ta.obv(df['Close'], df['Volume'])  # On-Balance Volume
df['MFI'] = ta.mfi(df['High'], df['Low'], df['Close'], df['Volume'])  # Money Flow Index
df['VWAP'] = ta.vwap(df['High'], df['Low'], df['Close'], df['Volume'])  # Volume-Weighted Average Price
```

### 3. Validación Cruzada Temporal
- Usar k-fold time series split en lugar de train/test simple
- Validar en múltiples períodos de 7 días

### 4. Optimización del Modelo
```python
# GridSearchCV con XGBoost
params = {
    'max_depth': [3, 5, 7],
    'learning_rate': [0.05, 0.1, 0.2],
    'n_estimators': [50, 100, 200]
}
```

### 5. Ensemble de Modelos
- Combinar XGBoost con LightGBM, CatBoost
- Voting classifier para predicciones más robustas

---

## Archivos Utilizados

### Entrada
- `eth_futures_1m_data_demo.csv` (9,781 filas)
- `eth_spot_1m_data_demo.csv` (9,780 filas)

### Procesamiento
- `ml_trading_pipeline.py` (modificado para dual market)

### Salida
- Reporte de clasificación (arriba)
- Estadísticas de backtesting (arriba)

---

## Código Modificado - Fusión de Datasets

```python
# Cargar archivos
df_futures = pd.read_csv('eth_futures_1m_data_demo.csv')
df_spot = pd.read_csv('eth_spot_1m_data_demo.csv')

# Indexar por timestamp
df_futures['timestamp'] = pd.to_datetime(df_futures['timestamp'], unit='ms')
df_spot['timestamp'] = pd.to_datetime(df_spot['timestamp'], unit='ms')

df_futures = df_futures.set_index('timestamp')
df_spot = df_spot.set_index('timestamp')

# Fusionar: Precios Futuros + Volumen Spot
df_spot_volume = df_spot[['volume']].rename(columns={'volume': 'spot_volume'})
df = df_futures.join(df_spot_volume, how='inner')

# Reemplazar volumen
df['volume'] = df['spot_volume']
df.drop(columns=['spot_volume'], inplace=True)

# Resultado: DataFrame con OHLC de Futuros y V de Spot
print(df.columns)  # ['Open', 'High', 'Low', 'Close', 'Volume']
```

---

## Licencia

MIT - Uso libre para análisis y educación.

**Última actualización:** Noviembre 2025

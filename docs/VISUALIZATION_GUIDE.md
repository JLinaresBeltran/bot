# 🎨 TRIPLE ENSEMBLE PHASE 15 - VISUALIZATION GUIDE

## 📊 Gráficos Generados

Se han creado **5 visualizaciones interactivas** que puedes abrir en tu navegador web:

### 1. **INDEX_INTERACTIVE_CHARTS.html** ⭐ (ABRE ESTE PRIMERO)
**Ubicación**: `/results/INDEX_INTERACTIVE_CHARTS.html`

Este es el **panel principal** que agrupa todos los gráficos con:
- Resumen ejecutivo con 6 métricas principales
- 4 tarjetas de acceso a cada visualización
- Hallazgos clave por modelo
- Guía de características interactivas
- Recomendaciones para Phase 16

**Para abrir**: 
```bash
open /Users/jhonathan/scalpingBot/results/INDEX_INTERACTIVE_CHARTS.html
```

---

### 2. **interactive_trades.html**
**Ubicación**: `/results/interactive_trades.html`

**Contenido**:
```
┌─────────────────────────────────────────────────┐
│   ETH/USDT Price with Trading Signals           │
│   • Precio en negro                             │
│   • 🔴 V5 SHORT entries (triángulos rojos)     │
│   • 🟢 V9v5 LONG entries (triángulos verdes)   │
│   • 🔵 V8 LONG entries (triángulos azules)     │
└─────────────────────────────────────────────────┘
        
┌─────────────────────────────────────────────────┐
│   Equity Curve                                   │
│   • $10,000 → $11,210.77                        │
│   • Zona azul = acumulación de capital          │
└─────────────────────────────────────────────────┘
```

**Interacciones**:
- 🔍 **Zoom**: Scroll del mouse para ampliar/reducir
- 📍 **Pan**: Click izquierdo + arrastrar
- 💬 **Hover**: Pasa el mouse para ver detalles del trade
- 👁️ **Toggle**: Click en leyenda para mostrar/ocultar modelos
- 🔄 **Reset**: Doble click para volver al zoom original

---

### 3. **interactive_metrics.html**
**Ubicación**: `/results/interactive_metrics.html`

**4 Paneles simultáneamente**:

**Panel Superior Izquierda**: Drawdown Over Time
- Línea roja mostrando profundidad de pérdidas máximas
- Max DD: -13.03%

**Panel Superior Derecha**: Cumulative PnL by Model
- 3 líneas: V5 (rojo), V9v5 (verde), V8 (azul)
- Muestra ganancia acumulada de cada modelo a lo largo del tiempo

**Panel Inferior Izquierda**: Win Rate by Model
- Barras comparativas de tasas de ganancia
- V5: 48.5%, V9v5: 80%, V8: 48.4%

**Panel Inferior Derecha**: Trade Distribution Pie
- Gráfico circular mostrando % de trades por modelo
- V8: 76.5%, V5: 20.4%, V9v5: 3.1%

---

### 4. **interactive_regime_distribution.html**
**Ubicación**: `/results/interactive_regime_distribution.html`

**Contenido**: Gráfico de barras horizontal

```
V8 Lateral    ████████████████████████████ 84.6% (7,414 h)
V5 Bearish    ███ 13.9% (1,220 h)
V9v5 Bullish  ▌ 1.4% (126 h) ⚠️
```

**Insight**: Explica por qué V8 tuvo 124 trades vs V5 solo 33 trades

---

### 5. **interactive_trades_table.html**
**Ubicación**: `/results/interactive_trades_table.html`

**Tabla interactiva con 162 trades**:

| Fecha Entrada | Modelo | Lado | Precio Entrada | Precio Salida | PnL | % | Horas | Razón |
|---|---|---|---|---|---|---|---|---|
| 2024-11-21 02:00 | V8 | LONG | 3,057.75 | 3,382.33 | +$324.58 | +10.61% | 16h | Cambio Régimen |
| ... | ... | ... | ... | ... | ... | ... | ... | ... |

**Características**:
- ✓ Datos de todos los 162 trades
- ✓ Clickeable: ordena por cualquier columna
- ✓ Coloreado por modelo
- ✓ Scroll horizontal/vertical

---

## 🎮 CONTROLES INTERACTIVOS COMPLETOS

### En todos los gráficos Plotly:

| Acción | Resultado |
|--------|-----------|
| **Scroll mouse** | Zoom in/out |
| **Click + Arrastrar** | Pan (mover vista) |
| **Hover** | Muestra tooltip con detalles |
| **Click leyenda** | Toggle serie on/off |
| **Doble click** | Reset al zoom original |
| **Click ícono 📷** | Descarga PNG del gráfico |
| **Click 🏠** | Vuelve al zoom completo |

---

## 🔍 CÓMO ANALIZAR LOS GRÁFICOS

### Workflow recomendado:

1. **Abre INDEX_INTERACTIVE_CHARTS.html**
   - Lee el resumen ejecutivo
   - Observa las 6 métricas principales
   - Lee los "Key Findings"

2. **Ve a interactive_trades.html**
   - Zoom en enero 2025 (período de máxima volatilidad)
   - Observa qué modelos trading más
   - Nota cómo la equity curve sube/baja

3. **Ve a interactive_metrics.html**
   - Panel de drawdown: identifica worst case period (-13%)
   - Panel de PnL acumulado: ve cómo V5 acumula ganancia rápidamente
   - Panel de win rates: nota que V9v5 tiene mejor % pero menos trades

4. **Ve a interactive_regime_distribution.html**
   - Entiende por qué V9v5 solo 5 trades (régimen bullish es raro: 1.4%)
   - V8 cubre 85% del tiempo (es el estabilizador)

5. **Ve a interactive_trades_table.html**
   - Busca "V5" para ver sus 33 mejores trades
   - Filtra por "Bearish" para ver performance
   - Ordena por "profit_pct" para ver trades más rentables

---

## 📈 INTERPRETACIÓN VISUAL

### Qué buscar en interactive_trades.html:

**Triángulos Rojos (V5 SHORT)**:
- Pocos pero concentrados en mercados bajistas
- Generalmente abajo del precio (shorts)
- Bajo # de triángulos = selectivo = buena señal

**Triángulos Verdes (V9v5 LONG)**:
- MUY pocos (apenas visible)
- Razón: Filtro bullish (27<ADX≤30) es rare en este período
- Recomendación Phase 16: Relajar filtro

**Triángulos Azules (V8 LONG)**:
- Muchos, distribuidos uniformemente
- Cubre todos los períodos
- Es el "comodín" que siempre entra cuando no hay V5/V9v5

**Equity Curve (línea azul inferior)**:
- Sube de $10k a $11.2k
- Subida no es lineal (normal, con drawdowns)
- No colapsa nunca (buen risk management)

---

## 🎯 HALLAZGOS CLAVE VISIBLES EN GRÁFICOS

1. **V5 es el motor de ganancias**
   - En interactive_metrics.html Panel Superior Derecha
   - La línea roja sube dramáticamente y es la que contribuye +$1,064

2. **V8 es consistente pero bajo profit**
   - Línea azul sube lentamente
   - Muchos trades (+168 ganancia distribuida en 124 trades = $1.35/trade)

3. **V9v5 es demasiado raro**
   - En interactive_regime_distribution.html: apenas visible (1.4%)
   - En interactive_trades.html: casi no hay triángulos verdes
   - En interactive_trades_table.html: solo 5 filas

---

## 📋 COMPARACIÓN RÁPIDA

### Si quieres ver...

| Lo que quieres ver | Abre este gráfico |
|--------------------|-------------------|
| Precio + todas mis trades | interactive_trades.html |
| Cuánto gano/pierdo cada día | interactive_metrics.html (Panel PnL acumulado) |
| Si hay drawdowns grandes | interactive_metrics.html (Panel Drawdown) |
| Detalles de trade específico | interactive_trades_table.html |
| Por qué V9v5 tiene pocos trades | interactive_regime_distribution.html |
| Cuál modelo es mejor | interactive_metrics.html (Panel PnL acumulado) |

---

## 💡 TIPS PRO

1. **Zoom progresivo**: 
   - Primero ve full year
   - Luego zoom a cada trimestre
   - Luego zoom a periods específicos (ej: crash de marzo)

2. **Comparar modelos**:
   - En interactive_metrics.html
   - Toggle V5 off para ver V8+V9v5
   - Toggle V9v5 off para ver V5+V8

3. **Identificar correlación**:
   - Ve interactive_trades.html
   - Nota cómo triángulos rojos (V5) aparecen cuando precio cae
   - Nota cómo triángulos azules (V8) aparecen en consolidaciones

4. **Exportar para reportes**:
   - Click 📷 en cualquier gráfico
   - Descarga PNG
   - Usa en presentaciones o reportes

---

## 🚀 ACCESO RÁPIDO

```bash
# Abre el índice principal
open /Users/jhonathan/scalpingBot/results/INDEX_INTERACTIVE_CHARTS.html

# O abre directamente en navegador
# URL: file:///Users/jhonathan/scalpingBot/results/INDEX_INTERACTIVE_CHARTS.html
```

---

**Status**: ✅ Phase 15 Complete
**Próximo paso**: Phase 16 - Optimization (relax V9v5 filter, dynamic position sizing)


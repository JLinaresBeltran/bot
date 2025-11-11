"""
ANÁLISIS SL ÓPTIMO POR RÉGIMEN DE VOLATILIDAD
Similar a Fase 18 pero para Stop Loss en lugar de Take Profit

Objetivo:
- Usar misma metodología que Fase 18
- Calcular el SL promedio real que se necesitó en cada volatilidad
- Basado en movimientos históricos (ATR)
- Aplicar dinámicamente en Fase 20
"""

import pandas as pd
import numpy as np
import pandas_ta as ta
import talib
import warnings
warnings.filterwarnings('ignore')

print("=" * 100)
print("ANÁLISIS: SL ÓPTIMO POR RÉGIMEN DE VOLATILIDAD")
print("=" * 100)
print()

# ============================================================================
# 1. CARGA DE DATOS
# ============================================================================

print("1. CARGANDO DATOS...")
data_file = '/Users/jhonathan/scalpingBot/data/eth_futures_1h_master_dataset.csv'
df = pd.read_csv(data_file)
df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
df = df.set_index('timestamp')

print(f"   ✓ {len(df)} velas")
print(f"   Período: {df.index[0]} a {df.index[-1]}")
print()

if 'open_interest' in df.columns:
    df = df.drop('open_interest', axis=1)

df = df.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Volume'})

# ============================================================================
# 2. CALCULAR ATR Y REGÍMENES DE VOLATILIDAD
# ============================================================================

print("2. CALCULANDO ATR Y REGÍMENES...")

df['ATR_14'] = ta.atr(df['High'], df['Low'], df['Close'], length=14)
df = df.dropna()

# Calcular percentiles (P33 y P66)
atr_p33 = df['ATR_14'].quantile(0.33)
atr_p66 = df['ATR_14'].quantile(0.66)

print(f"   ATR P33 (límite baja/media): {atr_p33:.2f}")
print(f"   ATR P66 (límite media/alta): {atr_p66:.2f}")
print()

# Asignar régimen de volatilidad
df['volatility_regime'] = 'Media'
df.loc[df['ATR_14'] < atr_p33, 'volatility_regime'] = 'Baja'
df.loc[df['ATR_14'] > atr_p66, 'volatility_regime'] = 'Alta'

print(f"   Regímenes:")
print(f"   - Baja: {(df['volatility_regime'] == 'Baja').sum()} velas")
print(f"   - Media: {(df['volatility_regime'] == 'Media').sum()} velas")
print(f"   - Alta: {(df['volatility_regime'] == 'Alta').sum()} velas")
print()

# ============================================================================
# 3. CALCULAR MOVIMIENTO MÍNIMO REQUERIDO (SL) POR VOLATILIDAD
# ============================================================================

print("3. CALCULANDO SL ÓPTIMO POR VOLATILIDAD...")
print()

N_BARS_FUTURE = 24  # Mismo horizonte que Fase 19

close_arr = df['Close'].values
atr_arr = df['ATR_14'].values
regime_arr = df['volatility_regime'].values

# Para cada vela, ver cuál es el movimiento mínimo negativo en las próximas 24 velas
sl_movements = []  # En ATR units

for i in range(len(df) - N_BARS_FUTURE):
    entry_price = close_arr[i]
    future_prices = close_arr[i+1:i+N_BARS_FUTURE+1]

    min_price = future_prices.min()
    max_drawdown_points = entry_price - min_price  # Pérdida en puntos
    max_drawdown_atr = max_drawdown_points / atr_arr[i]  # En unidades ATR

    sl_movements.append({
        'regime': regime_arr[i],
        'atr': atr_arr[i],
        'drawdown_points': max_drawdown_points,
        'drawdown_atr': max_drawdown_atr
    })

sl_df = pd.DataFrame(sl_movements)

print("RESULTADOS DE ANÁLISIS (24 velas futuras):")
print()

# Análisis por régimen
for regime in ['Baja', 'Media', 'Alta']:
    regime_data = sl_df[sl_df['regime'] == regime]['drawdown_atr']

    if len(regime_data) > 0:
        mean_sl = regime_data.mean()
        median_sl = regime_data.median()
        std_sl = regime_data.std()
        p95_sl = regime_data.quantile(0.95)
        p99_sl = regime_data.quantile(0.99)

        print(f"{'='*80}")
        print(f"VOLATILIDAD {regime.upper()}")
        print(f"{'='*80}")
        print(f"Muestras: {len(regime_data)}")
        print(f"  Mean (promedio):      {mean_sl:.2f} × ATR")
        print(f"  Median (mediana):     {median_sl:.2f} × ATR")
        print(f"  Std Dev:              {std_sl:.2f} × ATR")
        print(f"  P95 (95th percentile):{p95_sl:.2f} × ATR")
        print(f"  P99 (99th percentile):{p99_sl:.2f} × ATR")
        print()

# ============================================================================
# 4. RECOMENDACIONES
# ============================================================================

print("=" * 100)
print("RECOMENDACIONES DE SL DINÁMICO")
print("=" * 100)
print()

print("OPCIÓN 1: Usar MEDIA (más agresivo)")
print("─" * 80)
for regime in ['Baja', 'Media', 'Alta']:
    regime_data = sl_df[sl_df['regime'] == regime]['drawdown_atr']
    mean_sl = regime_data.mean()
    print(f"  {regime} Volatilidad: SL = {mean_sl:.2f} × ATR")

print()
print("OPCIÓN 2: Usar MEDIANA (más conservador)")
print("─" * 80)
for regime in ['Baja', 'Media', 'Alta']:
    regime_data = sl_df[sl_df['regime'] == regime]['drawdown_atr']
    median_sl = regime_data.median()
    print(f"  {regime} Volatilidad: SL = {median_sl:.2f} × ATR")

print()
print("OPCIÓN 3: Usar P95 (muy conservador)")
print("─" * 80)
for regime in ['Baja', 'Media', 'Alta']:
    regime_data = sl_df[sl_df['regime'] == regime]['drawdown_atr']
    p95_sl = regime_data.quantile(0.95)
    print(f"  {regime} Volatilidad: SL = {p95_sl:.2f} × ATR")

print()
print("RECOMENDACIÓN FINAL: Usar MEDIANA")
print("─" * 80)
print("Razones:")
print("  - Balance entre agresividad (mean) y conservadurismo (P95)")
print("  - Menos afectada por outliers")
print("  - Refleja el movimiento típico, no extremo")
print()

# ============================================================================
# 5. COMPARATIVA CON FASE 19
# ============================================================================

print("=" * 100)
print("COMPARATIVA: FASE 19 (SL 1.5% fijo) vs FASE 20 (SL dinámico)")
print("=" * 100)
print()

# Calcular SL promedio en base a MEDIANA
sl_baja = sl_df[sl_df['regime'] == 'Baja']['drawdown_atr'].median()
sl_media = sl_df[sl_df['regime'] == 'Media']['drawdown_atr'].median()
sl_alta = sl_df[sl_df['regime'] == 'Alta']['drawdown_atr'].median()

print("FASE 19 (Actual):")
print("  SL = 1.5% fijo (independiente de volatilidad)")
print("  Problema: NO se adapta a volatilidad")
print()

print("FASE 20 (Propuesto):")
print(f"  Baja Volatilidad:  SL = {sl_baja:.2f} × ATR")
print(f"  Media Volatilidad: SL = {sl_media:.2f} × ATR")
print(f"  Alta Volatilidad:  SL = {sl_alta:.2f} × ATR")
print()

print("EJEMPLO CON ENTRADA $1,000 Y ATR $20:")
print()
print("Fase 19 (SL fijo 1.5%):")
print(f"  SL = $1,000 × 0.985 = $985 (siempre igual)")
print()
print("Fase 20 (SL dinámico):")
print(f"  Baja vol (ATR 20):  SL = $1,000 - (20 × {sl_baja:.2f}) = ${1000 - (20 * sl_baja):.2f}")
print(f"  Media vol (ATR 20): SL = $1,000 - (20 × {sl_media:.2f}) = ${1000 - (20 * sl_media):.2f}")
print(f"  Alta vol (ATR 20):  SL = $1,000 - (20 × {sl_alta:.2f}) = ${1000 - (20 * sl_alta):.2f}")
print()

print("=" * 100)
print("ANÁLISIS COMPLETADO")
print("=" * 100)

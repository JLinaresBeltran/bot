import pandas as pd
import numpy as np
from scipy.stats import pearsonr, spearmanr
import warnings
warnings.filterwarnings('ignore')

print("=" * 80)
print("ANÁLISIS EXPLORATORIO: FUNDING RATE Y SU PREDICTIBILIDAD")
print("=" * 80)
print()

# Cargar datos
df = pd.read_csv('/Users/jhonathan/scalpingBot/eth_futures_30m_with_funding_rate.csv')
df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')

print(f"Dataset cargado: {len(df)} filas, período {df['timestamp'].min()} a {df['timestamp'].max()}")
print()

# ============================================================================
# 1. ESTADÍSTICAS BÁSICAS DEL FUNDING RATE
# ============================================================================

print("=" * 80)
print("1. ESTADÍSTICAS DEL FUNDING RATE")
print("=" * 80)
print()

print("Distribución:")
print(df['funding_rate'].describe())
print()

print("Distribución por regímenes:")
print(f"  Negativo (shorting pressure): {(df['funding_rate'] < 0).sum()} ({(df['funding_rate'] < 0).sum()/len(df)*100:.2f}%)")
print(f"  Cero (neutral):              {(df['funding_rate'] == 0).sum()} ({(df['funding_rate'] == 0).sum()/len(df)*100:.2f}%)")
print(f"  Positivo (longing pressure): {(df['funding_rate'] > 0).sum()} ({(df['funding_rate'] > 0).sum()/len(df)*100:.2f}%)")
print()

# ============================================================================
# 2. CORRELACIÓN CON RETORNOS FUTURO S
# ============================================================================

print("=" * 80)
print("2. CORRELACIÓN: FUNDING RATE vs RETORNOS FUTUROS")
print("=" * 80)
print()

# Calcular retornos
df['returns_24h'] = df['close'].pct_change(48)  # 48 velas = 24h en 30M
df['returns_8h'] = df['close'].pct_change(16)   # 16 velas = 8h en 30M
df['returns_1h'] = df['close'].pct_change(2)    # 2 velas = 1h en 30M

# Correlaciones
print("Correlación Pearson (funding_rate vs retornos futuros):")
for col in ['returns_1h', 'returns_8h', 'returns_24h']:
    valid_mask = ~(df['funding_rate'].isna() | df[col].isna())
    if valid_mask.sum() > 0:
        corr, pval = pearsonr(df.loc[valid_mask, 'funding_rate'], df.loc[valid_mask, col])
        print(f"  {col:15s}: {corr:7.4f} (p-value: {pval:.6f})")

print()
print("Correlación Spearman (funding_rate vs retornos futuros):")
for col in ['returns_1h', 'returns_8h', 'returns_24h']:
    valid_mask = ~(df['funding_rate'].isna() | df[col].isna())
    if valid_mask.sum() > 0:
        corr, pval = spearmanr(df.loc[valid_mask, 'funding_rate'], df.loc[valid_mask, col])
        print(f"  {col:15s}: {corr:7.4f} (p-value: {pval:.6f})")

print()

# ============================================================================
# 3. ANÁLISIS DE REGÍMENES
# ============================================================================

print("=" * 80)
print("3. PERFORMANCE EN DIFERENTES REGÍMENES DE FUNDING RATE")
print("=" * 80)
print()

# Crear bins de funding rate
df['funding_regime'] = pd.cut(df['funding_rate'],
                              bins=[-np.inf, -0.001, 0, 0.001, np.inf],
                              labels=['Very Negative', 'Negative', 'Low Positive', 'High Positive'])

print("Retorno promedio por régimen (24h):")
for regime in ['Very Negative', 'Negative', 'Low Positive', 'High Positive']:
    subset = df[df['funding_regime'] == regime]['returns_24h'].dropna()
    if len(subset) > 0:
        print(f"  {regime:15s}: Mean={subset.mean()*100:7.3f}%, Std={subset.std()*100:7.3f}%, N={len(subset)}")

print()

# ============================================================================
# 4. ANÁLISIS TEMPORAL
# ============================================================================

print("=" * 80)
print("4. EVOLUCIÓN TEMPORAL DEL FUNDING RATE")
print("=" * 80)
print()

# Agrupar por mes
df['year_month'] = df['timestamp'].dt.to_period('M')

print("Top 10 meses con mayor Funding Rate promedio:")
monthly_avg = df.groupby('year_month')['funding_rate'].mean().nlargest(10)
for period, rate in monthly_avg.items():
    print(f"  {period}: {rate*100:7.4f}%")

print()
print("Top 10 meses con menor Funding Rate promedio:")
monthly_avg = df.groupby('year_month')['funding_rate'].mean().nsmallest(10)
for period, rate in monthly_avg.items():
    print(f"  {period}: {rate*100:7.4f}%")

print()

# ============================================================================
# 5. ANÁLISIS DE VOLATILITY
# ============================================================================

print("=" * 80)
print("5. VOLATILIDAD DEL FUNDING RATE")
print("=" * 80)
print()

# Rolling volatility
rolling_vol = df['funding_rate'].rolling(window=24*7).std()  # 7 días en velas 30M

print("Rolling volatility (7 días):")
print(f"  Mean: {rolling_vol.mean()*100:.4f}%")
print(f"  Std:  {rolling_vol.std()*100:.4f}%")
print(f"  Min:  {rolling_vol.min()*100:.4f}%")
print(f"  Max:  {rolling_vol.max()*100:.4f}%")
print()

# ============================================================================
# 6. CONCLUSIONES
# ============================================================================

print("=" * 80)
print("CONCLUSIONES PRELIMINARES")
print("=" * 80)
print()

print("El Funding Rate como predictor de retornos:")
print()

# Calcular correlación media
corr_values = []
for col in ['returns_1h', 'returns_8h', 'returns_24h']:
    valid_mask = ~(df['funding_rate'].isna() | df[col].isna())
    if valid_mask.sum() > 0:
        corr, _ = pearsonr(df.loc[valid_mask, 'funding_rate'], df.loc[valid_mask, col])
        corr_values.append(abs(corr))

avg_corr = np.mean(corr_values)

if avg_corr > 0.1:
    print(f"✓ CORRELACIÓN SIGNIFICATIVA (promedio: {avg_corr:.4f})")
    print("  El funding rate parece ser predictivo de retornos futuros")
elif avg_corr > 0.05:
    print(f"⚠ CORRELACIÓN DÉBIL (promedio: {avg_corr:.4f})")
    print("  Podría haber algo de poder predictivo, pero necesitamos más features")
else:
    print(f"✗ CORRELACIÓN MUY DÉBIL (promedio: {avg_corr:.4f})")
    print("  El funding rate solo puede NO es suficiente como único predictor")

print()

print("=" * 80)
print("SCRIPT COMPLETADO")
print("=" * 80)

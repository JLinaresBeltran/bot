import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy.stats import ttest_ind, ks_2samp
import warnings
warnings.filterwarnings('ignore')

print("=" * 80)
print("DIAGNÓSTICO: ANALIZAR PREDICTIBILIDAD DE FEATURES")
print("=" * 80)
print()

# Cargar dataset
df = pd.read_csv('/Users/jhonathan/scalpingBot/regime_filter_dataset.csv')
df['timestamp'] = pd.to_datetime(df['timestamp'])

print("1. CARGAR DATOS")
print("-" * 80)
print(f"Total de filas: {len(df)}")
print(f"Período: {df['timestamp'].min()} a {df['timestamp'].max()}")
print()

# Separar por target
favorable = df[df['regime_target'] == 1]
desfavorable = df[df['regime_target'] == 0]

print(f"FAVORABLE (target=1):   {len(favorable)} ({len(favorable)/len(df)*100:.2f}%)")
print(f"DESFAVORABLE (target=0): {len(desfavorable)} ({len(desfavorable)/len(df)*100:.2f}%)")
print()

# ============================================================================
# 2. COMPARAR DISTRIBUCIONES DE FEATURES
# ============================================================================

print("=" * 80)
print("2. COMPARACIÓN DE DISTRIBUCIONES POR TARGET")
print("=" * 80)
print()

features = ['ADX_14', 'ATR_14n', 'CHOP_14']

for feature in features:
    print(f"\n{feature}:")
    print("-" * 80)

    fav_vals = favorable[feature].dropna().values
    desfav_vals = desfavorable[feature].dropna().values

    print(f"  FAVORABLE:")
    print(f"    Mean: {fav_vals.mean():.4f}")
    print(f"    Std:  {fav_vals.std():.4f}")
    print(f"    Min:  {fav_vals.min():.4f}")
    print(f"    Max:  {fav_vals.max():.4f}")
    print(f"    Q1:   {np.percentile(fav_vals, 25):.4f}")
    print(f"    Q2:   {np.percentile(fav_vals, 50):.4f}")
    print(f"    Q3:   {np.percentile(fav_vals, 75):.4f}")

    print(f"\n  DESFAVORABLE:")
    print(f"    Mean: {desfav_vals.mean():.4f}")
    print(f"    Std:  {desfav_vals.std():.4f}")
    print(f"    Min:  {desfav_vals.min():.4f}")
    print(f"    Max:  {desfav_vals.max():.4f}")
    print(f"    Q1:   {np.percentile(desfav_vals, 25):.4f}")
    print(f"    Q2:   {np.percentile(desfav_vals, 50):.4f}")
    print(f"    Q3:   {np.percentile(desfav_vals, 75):.4f}")

    # Test t-student
    t_stat, p_value = ttest_ind(fav_vals, desfav_vals)
    print(f"\n  T-Test (diferencia de medias):")
    print(f"    t-statistic: {t_stat:.4f}")
    print(f"    p-value:     {p_value:.6f}")
    if p_value < 0.05:
        print(f"    ✓ Diferencia SIGNIFICATIVA")
    else:
        print(f"    ✗ Diferencia NO significativa")

    # Kolmogorov-Smirnov test
    ks_stat, ks_pvalue = ks_2samp(fav_vals, desfav_vals)
    print(f"\n  Kolmogorov-Smirnov (diferencia de distribuciones):")
    print(f"    KS-statistic: {ks_stat:.4f}")
    print(f"    p-value:      {ks_pvalue:.6f}")
    if ks_pvalue < 0.05:
        print(f"    ✓ Distribuciones DISTINTAS")
    else:
        print(f"    ✗ Distribuciones SIMILARES")

    print()

# ============================================================================
# 3. CORRELACIÓN CON ROLLING PF
# ============================================================================

print("=" * 80)
print("3. CORRELACIÓN DE FEATURES CON ROLLING_PF")
print("=" * 80)
print()

df_clean = df.dropna()

for feature in features:
    corr = df_clean[feature].corr(df_clean['rolling_pf'])
    print(f"{feature} vs rolling_pf:")
    print(f"  Correlation: {corr:.4f}")
    if abs(corr) > 0.3:
        print(f"  ✓ CORRELACIÓN MODERADA/FUERTE")
    else:
        print(f"  ✗ CORRELACIÓN DÉBIL")
    print()

# ============================================================================
# 4. ANÁLISIS TEMPORAL
# ============================================================================

print("=" * 80)
print("4. ANÁLISIS TEMPORAL (DISTRIBUCIÓN A LO LARGO DEL TIEMPO)")
print("=" * 80)
print()

# Dividir en períodos de tiempo
df_clean = df.dropna()
df_clean['year_month'] = df_clean['timestamp'].dt.to_period('M')

print("Distribución de FAVORABLE por período:")
print()

favorable_by_period = df_clean.groupby('year_month')['regime_target'].agg(['sum', 'count'])
favorable_by_period['pct'] = (favorable_by_period['sum'] / favorable_by_period['count']) * 100

# Mostrar los períodos con más regímenes favorables
print("Top 10 períodos con mayor % de FAVORABLE:")
top_periods = favorable_by_period.nlargest(10, 'pct')
for period, row in top_periods.iterrows():
    print(f"  {period}: {int(row['sum'])} / {int(row['count'])} ({row['pct']:.2f}%)")

print()
print("Top 10 períodos con menor % de FAVORABLE:")
bottom_periods = favorable_by_period.nsmallest(10, 'pct')
for period, row in bottom_periods.iterrows():
    print(f"  {period}: {int(row['sum'])} / {int(row['count'])} ({row['pct']:.2f}%)")

print()

# ============================================================================
# 5. ANÁLISIS DE CORRELACIÓN ROLLING PF
# ============================================================================

print("=" * 80)
print("5. ANÁLISIS DETALLADO DEL ROLLING_PF")
print("=" * 80)
print()

print(f"rolling_pf Statistics:")
print(f"  Mean:     {df_clean['rolling_pf'].mean():.4f}")
print(f"  Std:      {df_clean['rolling_pf'].std():.4f}")
print(f"  Min:      {df_clean['rolling_pf'].min():.4f}")
print(f"  Max:      {df_clean['rolling_pf'].max():.4f}")
print(f"  % > 1.2:  {(df_clean['rolling_pf'] > 1.2).sum() / len(df_clean) * 100:.2f}%")
print()

print("Distribución de rolling_pf:")
print(f"  < 0.8:  {(df_clean['rolling_pf'] < 0.8).sum()} filas ({(df_clean['rolling_pf'] < 0.8).sum()/len(df_clean)*100:.2f}%)")
print(f"  0.8-1.0: {((df_clean['rolling_pf'] >= 0.8) & (df_clean['rolling_pf'] < 1.0)).sum()} filas ({((df_clean['rolling_pf'] >= 0.8) & (df_clean['rolling_pf'] < 1.0)).sum()/len(df_clean)*100:.2f}%)")
print(f"  1.0-1.2: {((df_clean['rolling_pf'] >= 1.0) & (df_clean['rolling_pf'] < 1.2)).sum()} filas ({((df_clean['rolling_pf'] >= 1.0) & (df_clean['rolling_pf'] < 1.2)).sum()/len(df_clean)*100:.2f}%)")
print(f"  > 1.2:   {(df_clean['rolling_pf'] > 1.2).sum()} filas ({(df_clean['rolling_pf'] > 1.2).sum()/len(df_clean)*100:.2f}%)")
print()

# ============================================================================
# 6. ANÁLISIS DE RUIDO
# ============================================================================

print("=" * 80)
print("6. ANÁLISIS DE 'RUIDO' EN LAS CARACTERÍSTICAS")
print("=" * 80)
print()

print("Pregunta: ¿Son las features suficientemente informativas?")
print()

# Calcular el ratio de varianza intra-clase vs inter-clase
for feature in features:
    fav_vals = favorable[feature].dropna().values
    desfav_vals = desfavorable[feature].dropna().values

    # Varianza total
    var_total = df_clean[feature].var()

    # Varianza inter-clase (diferencia entre medias)
    mean_fav = fav_vals.mean()
    mean_desfav = desfav_vals.mean()
    mean_total = df_clean[feature].mean()

    var_inter = (len(fav_vals) * (mean_fav - mean_total)**2 +
                 len(desfav_vals) * (mean_desfav - mean_total)**2) / len(df_clean)

    # Varianza intra-clase (dentro de cada grupo)
    var_intra = (len(fav_vals) * fav_vals.var() + len(desfav_vals) * desfav_vals.var()) / len(df_clean)

    ratio = var_intra / var_inter if var_inter > 0 else np.inf

    print(f"{feature}:")
    print(f"  Varianza total:  {var_total:.4f}")
    print(f"  Varianza inter:  {var_inter:.4f}")
    print(f"  Varianza intra:  {var_intra:.4f}")
    print(f"  Ratio intra/inter: {ratio:.4f}")
    if ratio < 1:
        print(f"  ✓ BUENA SEPARABILIDAD (varianza entre clases > varianza dentro)")
    else:
        print(f"  ✗ MALA SEPARABILIDAD (mucho ruido dentro de cada clase)")
    print()

# ============================================================================
# 7. CONCLUSIONES
# ============================================================================

print("=" * 80)
print("CONCLUSIONES")
print("=" * 80)
print()

print("Hipótesis a investigar:")
print()
print("1. ¿El rolling_pf es DETERMINÍSTICO (predecible) o ESTOCÁSTICO (aleatorio)?")
print("   → Si es estocástico, las features de mercado no podrán predecirlo")
print()
print("2. ¿El desequilibrio extremo (1.87% favorable) es el problema?")
print("   → Sí, pero solo si las features son predictivas")
print("   → scale_pos_weight debería haber ayudado, pero no lo hizo")
print()
print("3. ¿Las features ADX, ATR, CHOP son las correctas?")
print("   → Podrían ser insuficientes para capturar la dinámica del rolling_pf")
print("   → Necesitamos features que correlacionen con rentabilidad futura")
print()
print("4. ¿El problema está en la definición de 'FAVORABLE'?")
print("   → rolling_pf > 1.2 es muy estricto")
print("   → Quizá debería ser rolling_pf > 1.0 o rolling_pf > 0.95")
print()

print("=" * 80)
print("SCRIPT COMPLETADO")
print("=" * 80)

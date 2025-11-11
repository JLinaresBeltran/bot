import pandas as pd
import numpy as np
import xgboost as xgb
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import classification_report, precision_score, recall_score, f1_score
import warnings
warnings.filterwarnings('ignore')

# ============================================================================
# ENTRENAMIENTO DEL FILTRO DE RÉGIMEN (MODELO A)
# ============================================================================

print("=" * 80)
print("ENTRENAMIENTO DEL FILTRO DE RÉGIMEN (MODELO A)")
print("=" * 80)
print()

# ============================================================================
# PASO 1: CARGAR DATOS
# ============================================================================

print("=" * 80)
print("PASO 1: CARGANDO DATOS")
print("=" * 80)
print()

print("1.1 Cargando regime_filter_dataset.csv...")
df = pd.read_csv('/Users/jhonathan/scalpingBot/regime_filter_dataset.csv')

# Convertir timestamp a datetime y setear como índice
df['timestamp'] = pd.to_datetime(df['timestamp'])
df = df.set_index('timestamp')

print(f"   ✓ Dataset cargado: {len(df)} filas")
print(f"   Período: {df.index[0]} a {df.index[-1]}")
print(f"   Columnas: {list(df.columns)}")
print()

# ============================================================================
# PASO 2: DEFINIR X / Y
# ============================================================================

print("=" * 80)
print("PASO 2: DEFINIENDO FEATURES (X) Y TARGET (Y)")
print("=" * 80)
print()

X = df[['ADX_14', 'ATR_14n', 'CHOP_14']].copy()
y = df['regime_target'].copy()

print(f"2.1 Features (X):")
print(f"    Shape: {X.shape}")
print(f"    Columnas: {list(X.columns)}")
print()

print(f"2.2 Target (y):")
print(f"    Shape: {y.shape}")
print(f"    Distribución:")
target_counts = y.value_counts().sort_index()
for label, count in target_counts.items():
    pct = (count / len(y)) * 100
    label_name = "FAVORABLE (1)" if label == 1 else "DESFAVORABLE (0)"
    print(f"      {label_name}: {count:6d} ({pct:5.2f}%)")
print()

# ============================================================================
# PASO 3: MANEJAR DESEQUILIBRIO DE CLASES
# ============================================================================

print("=" * 80)
print("PASO 3: MANEJANDO DESEQUILIBRIO DE CLASES")
print("=" * 80)
print()

# Calcular scale_pos_weight
ratio_desequilibrio = (y == 0).sum() / (y == 1).sum()

print(f"3.1 Calculando scale_pos_weight...")
print(f"    Clase 0 (Desfavorable): {(y == 0).sum()} muestras")
print(f"    Clase 1 (Favorable):    {(y == 1).sum()} muestras")
print(f"    Ratio: {ratio_desequilibrio:.2f}x")
print()

print(f"3.2 scale_pos_weight para XGBoost: {ratio_desequilibrio:.2f}")
print(f"    Esto pesará la clase minoritaria (1) {ratio_desequilibrio:.2f}x más durante el entrenamiento")
print()

# ============================================================================
# PASO 4: VALIDACIÓN WALK-FORWARD (TIME SERIES K-FOLD)
# ============================================================================

print("=" * 80)
print("PASO 4: VALIDACIÓN WALK-FORWARD (5 FOLDS)")
print("=" * 80)
print()

# Configurar TimeSeriesSplit
N_SPLITS = 5
tscv = TimeSeriesSplit(n_splits=N_SPLITS)

# Listas para almacenar métricas de cada fold
fold_results = []
fold_precisions_1 = []
fold_recalls_1 = []
fold_f1_scores_1 = []

# Iterar sobre cada fold
for fold_idx, (train_idx, test_idx) in enumerate(tscv.split(X), 1):
    print(f"\n{'='*80}")
    print(f"FOLD {fold_idx}/{N_SPLITS}")
    print(f"{'='*80}")

    # Dividir datos para este fold
    X_train_fold = X.iloc[train_idx]
    X_test_fold = X.iloc[test_idx]
    y_train_fold = y.iloc[train_idx]
    y_test_fold = y.iloc[test_idx]

    print(f"Tamaño del set de train: {len(X_train_fold)} muestras")
    print(f"Tamaño del set de test:  {len(X_test_fold)} muestras")
    print()

    # Mostrar distribución en el set de train (para confirmar que scale_pos_weight es correcto)
    print(f"Distribución en TRAIN:")
    train_counts = y_train_fold.value_counts().sort_index()
    for label, count in train_counts.items():
        pct = (count / len(y_train_fold)) * 100
        label_name = "FAVORABLE (1)" if label == 1 else "DESFAVORABLE (0)"
        print(f"  {label_name}: {count:6d} ({pct:5.2f}%)")
    print()

    # ========================================================================
    # INICIALIZAR Y ENTRENAR XGBClassifier
    # ========================================================================

    print(f"Inicializando XGBClassifier con scale_pos_weight={ratio_desequilibrio:.2f}...")

    model_fold = xgb.XGBClassifier(
        use_label_encoder=False,
        eval_metric='logloss',
        n_estimators=100,
        max_depth=5,
        learning_rate=0.1,
        random_state=42,
        scale_pos_weight=ratio_desequilibrio,  # CRÍTICO: Manejo del desequilibrio
        verbosity=0
    )

    print(f"Entrenando modelo...")
    model_fold.fit(X_train_fold, y_train_fold)
    print(f"✓ Modelo entrenado")
    print()

    # ========================================================================
    # GENERAR PREDICCIONES
    # ========================================================================

    print(f"Generando predicciones en el set de TEST...")
    y_pred_fold = model_fold.predict(X_test_fold)
    print(f"✓ Predicciones generadas")
    print()

    # ========================================================================
    # MÉTRICAS DE EVALUACIÓN (CLASSIFICATION REPORT)
    # ========================================================================

    print(f"MÉTRICAS DE EVALUACIÓN (Fold {fold_idx}):")
    print()

    # Imprimir classification report completo
    report = classification_report(y_test_fold, y_pred_fold, target_names=['DESFAVORABLE (0)', 'FAVORABLE (1)'])
    print(report)

    # Extraer métricas específicas para la clase 1 (Favorable)
    precision_1 = precision_score(y_test_fold, y_pred_fold, pos_label=1, zero_division=0)
    recall_1 = recall_score(y_test_fold, y_pred_fold, pos_label=1, zero_division=0)
    f1_1 = f1_score(y_test_fold, y_pred_fold, pos_label=1, zero_division=0)

    fold_precisions_1.append(precision_1)
    fold_recalls_1.append(recall_1)
    fold_f1_scores_1.append(f1_1)

    print(f"RESUMEN PARA CLASE 1 (FAVORABLE):")
    print(f"  Precision: {precision_1:.4f}")
    print(f"  Recall:    {recall_1:.4f}")
    print(f"  F1-Score:  {f1_1:.4f}")
    print()

    # Almacenar resultados del fold
    fold_results.append({
        'fold': fold_idx,
        'precision_class_1': precision_1,
        'recall_class_1': recall_1,
        'f1_score_class_1': f1_1
    })

# ============================================================================
# PASO 5: REPORTE FINAL
# ============================================================================

print()
print("=" * 80)
print("REPORTE FINAL DEL FILTRO DE RÉGIMEN")
print("=" * 80)
print()

# Crear DataFrame con resultados
results_df = pd.DataFrame(fold_results)
print("Métricas por Fold (Clase 1 - FAVORABLE):")
print()
print(results_df.to_string(index=False))
print()

# Calcular promedios
avg_precision = np.mean(fold_precisions_1)
avg_recall = np.mean(fold_recalls_1)
avg_f1 = np.mean(fold_f1_scores_1)

print("=" * 80)
print("PROMEDIOS FINALES (5 Folds)")
print("=" * 80)
print()
print(f"Precision (Clase 1 - FAVORABLE): {avg_precision:.4f}")
print(f"Recall    (Clase 1 - FAVORABLE): {avg_recall:.4f}")
print(f"F1-Score  (Clase 1 - FAVORABLE): {avg_f1:.4f}")
print()

# Desviación estándar
std_precision = np.std(fold_precisions_1)
std_recall = np.std(fold_recalls_1)
std_f1 = np.std(fold_f1_scores_1)

print("Desviación Estándar:")
print(f"Precision (Clase 1): {std_precision:.4f}")
print(f"Recall    (Clase 1): {std_recall:.4f}")
print(f"F1-Score  (Clase 1): {std_f1:.4f}")
print()

# ============================================================================
# ANÁLISIS DE RESULTADOS
# ============================================================================

print("=" * 80)
print("ANÁLISIS DE RESULTADOS")
print("=" * 80)
print()

print("Interpretación:")
print()
print(f"1. PRECISION ({avg_precision:.4f}):")
print(f"   → De los períodos que el modelo predice como FAVORABLE,")
print(f"   → el {avg_precision*100:.2f}% son realmente FAVORABLES")
print(f"   → Deseamos ALTA precisión para evitar falsos positivos")
print()

print(f"2. RECALL ({avg_recall:.4f}):")
print(f"   → De los períodos FAVORABLES reales,")
print(f"   → el modelo captura el {avg_recall*100:.2f}% de ellos")
print(f"   → Deseamos ALTO recall para no perder oportunidades")
print()

print(f"3. F1-Score ({avg_f1:.4f}):")
print(f"   → Media armónica de Precision y Recall")
print(f"   → Métrica equilibrada para clases desequilibradas")
print()

if avg_precision > 0.5:
    print(f"✓ PRECISIÓN ACEPTABLE: El filtro es selectivo (pocas falsas alarmas)")
else:
    print(f"⚠ PRECISIÓN BAJA: El filtro genera muchas falsas alarmas")

if avg_recall > 0.3:
    print(f"✓ RECALL ACEPTABLE: El filtro captura la mayoría de oportunidades")
else:
    print(f"⚠ RECALL BAJO: El filtro se pierde muchas oportunidades")

print()

# ============================================================================
# CONCLUSIÓN
# ============================================================================

print("=" * 80)
print("CONCLUSIÓN")
print("=" * 80)
print()

print("El Filtro de Régimen (Modelo A) está entrenado y evaluado.")
print()
print("Configuración:")
print(f"  - Dataset: 79,000 muestras (1.87% FAVORABLE, 98.13% DESFAVORABLE)")
print(f"  - Features: ADX_14, ATR_14n, CHOP_14")
print(f"  - Método: XGBoost con scale_pos_weight={ratio_desequilibrio:.2f}")
print(f"  - Validación: 5-Fold Time Series Split (walk-forward)")
print()

print("Rendimiento Promedio (Clase 1 - FAVORABLE):")
print(f"  - Precision: {avg_precision:.4f} ± {std_precision:.4f}")
print(f"  - Recall:    {avg_recall:.4f} ± {std_recall:.4f}")
print(f"  - F1-Score:  {avg_f1:.4f} ± {std_f1:.4f}")
print()

print("Próximo paso:")
print("  → Usar este Filtro como 'gatekeeper' para el Bot de Señal (Modelo B)")
print("  → Solo operar cuando Modelo A prediga FAVORABLE (regime_target = 1)")
print()

print("=" * 80)
print("SCRIPT COMPLETADO EXITOSAMENTE")
print("=" * 80)

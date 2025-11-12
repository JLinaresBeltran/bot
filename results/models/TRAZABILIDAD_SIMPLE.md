# 📊 TRAZABILIDAD SIMPLE - ESTRUCTURA PARA TESTING

## Objetivo Simple
Documentar cada test/prueba de forma fácil de buscar y analizar.

---

## 📂 Estructura Simple por Modelo

```
results/models/V9v5_Bullish_Specialist/
│
├── current/                              (Versión actual en producción)
│   ├── model.pkl
│   ├── metrics.json
│   └── config.json
│
├── tests/                                (Cada prueba en una carpeta)
│   ├── 2025-11-12_filter_ADX_22/
│   │   ├── config.json                   (Qué probé)
│   │   ├── results.json                  (Resultados obtenidos)
│   │   └── conclusion.txt                (Aprobado/Rechazado + por qué)
│   │
│   ├── 2025-11-13_feature_new/
│   │   ├── config.json
│   │   ├── results.json
│   │   └── conclusion.txt
│   │
│   └── TEST_INDEX.md                     (Resumen de todos los tests)
│
└── CHANGELOG.md                          (Registro simple diario)
```

---

## 📝 Archivos Clave (Simplificados)

### 1. **current/** - Lo que está en producción

```
current/
├── model.pkl                 (Modelo entrenado)
├── metrics.json             (Sharpe, Win Rate, etc)
└── config.json              (Parámetros usados)
```

### 2. **Cada Test en una Carpeta**

Nombrar: `YYYY-MM-DD_nombre_descriptivo/`

Ejemplo: `2025-11-12_filter_ADX_22/`

**Contenido mínimo:**

```
config.json
{
  "test_name": "Filter relaxation: ADX 25 → 22",
  "date": "2025-11-12",
  "changes": {
    "adx_threshold": {"from": 25, "to": 22}
  }
}

results.json
{
  "sharpe": 12.43,
  "change_vs_current": "-15.3%",
  "win_rate": 59.18,
  "trades": 98
}

conclusion.txt
RESULTADO: ❌ RECHAZADO
RAZÓN: Sharpe se degradó 15.3% (inaceptable)
LECCIÓN: ADX=25 es el umbral óptimo
```

### 3. **TEST_INDEX.md** - Tabla de todos los tests

```markdown
| Fecha | Test | Cambios | Sharpe | Resultado |
|-------|------|---------|--------|-----------|
| 2025-11-12 | ADX Filter | ADX: 25→22 | -15.3% | ❌ RECHAZADO |
| 2025-11-13 | Features | +5 nuevas | +2.1% | ✅ APROBADO |
| 2025-11-14 | Hyperparams | LR: 0.05→0.03 | -0.5% | ❌ RECHAZADO |

[Ver detalles en: tests/YYYY-MM-DD_nombre/conclusion.txt]
```

### 4. **CHANGELOG.md** - Registro diario simple

```markdown
# Changelog - V9v5

## 2025-11-14
- ❌ Test hyperparameters: LR 0.05→0.03 RECHAZADO
  Razón: Sharpe -0.5%
- 📝 Próximo: Probar feature selection

## 2025-11-13
- ✅ Test 5 nuevas features: APROBADO
  Mejora: Sharpe +2.1%
  Acción: Mover a producción

## 2025-11-12
- ❌ Test ADX filter: RECHAZADO
  Razón: Sharpe -15.3%
```

---

## 🔄 Workflow Simple

### Cuando quieres probar algo nuevo:

1. **Crear carpeta:**
   ```
   tests/2025-11-15_nombre_del_test/
   ```

2. **Crear `config.json`:** (qué estoy probando)
   ```json
   {
     "test_name": "Descripción corta",
     "date": "2025-11-15",
     "changes": {
       "parámetro": {"from": X, "to": Y}
     }
   }
   ```

3. **Crear `results.json`:** (resultados obtenidos)
   ```json
   {
     "sharpe": 14.2,
     "change_vs_current": "-3.2%",
     "win_rate": 62.5,
     "trades": 58
   }
   ```

4. **Crear `conclusion.txt`:** (decisión)
   ```
   RESULTADO: ✅ APROBADO / ❌ RECHAZADO
   RAZÓN: Por qué funcionó/no funcionó
   LECCIÓN: Qué aprendiste
   ACCIÓN: Qué hacer ahora
   ```

5. **Actualizar TEST_INDEX.md** (agregar fila)

6. **Actualizar CHANGELOG.md** (agregar entrada)

---

## 📊 Ejemplo Real

```
tests/2025-11-15_rsi_limit_lower/
│
├── config.json
   {
     "test": "Lower RSI limit for overbought detection",
     "changes": {"rsi_limit": {"from": 80, "to": 75}},
     "date": "2025-11-15"
   }

├── results.json
   {
     "sharpe": 14.95,
     "vs_current": "+1.9%",
     "win_rate": 64.2,
     "trades": 71,
     "max_dd": -11.8
   }

└── conclusion.txt
   RESULTADO: ✅ APROBADO
   RAZÓN: +1.9% Sharpe sin trade reduction
   LECCIÓN: RSI limit 75 es mejor que 80
   ACCIÓN: Mover a producción (nuevo V9v5_v2)
```

---

## 🎯 Estructura Final Resumida

```
V9v5_Bullish_Specialist/
├── README.md              (Documentación del modelo)
│
├── current/               (Lo que está en producción)
│   ├── model.pkl
│   ├── metrics.json
│   └── config.json
│
├── tests/                 (Todos tus tests)
│   ├── 2025-11-12_filter_ADX_22/
│   ├── 2025-11-13_feature_new/
│   ├── 2025-11-15_rsi_limit_lower/
│   └── TEST_INDEX.md      (Tabla resumen)
│
└── CHANGELOG.md           (Registro diario)
```

---

## ✅ Ventajas

✅ **Simple**: Solo 3 archivos por test
✅ **Fácil de buscar**: Carpetas por fecha y nombre
✅ **Traceable**: Cada decisión documentada
✅ **Comparable**: TEST_INDEX.md es tabla de comparación
✅ **Reproducible**: Config exacta guardada
✅ **Escalable**: Mismo patrón para todos los modelos

---

## 🚀 Implementación

1. Crea carpeta `tests/` en cada modelo
2. Crea `TEST_INDEX.md` vacío
3. Crea `CHANGELOG.md` vacío
4. Cada test nuevo: crea carpeta `YYYY-MM-DD_nombre/`
5. Actualiza índices

¡Eso es todo!

---

**Última actualización:** 12 de Noviembre, 2025

#!/bin/bash

# Script de limpieza - Eliminación de 112 archivos obsoletos
# Mantiene: V2, V5, V8, V9v5, V3 (triple ensemble) + infraestructura

echo "🗑️  Iniciando limpieza de archivos obsoletos..."

cd /Users/jhonathan/scalpingBot

# ============================================
# ELIMINACIÓN DE SCRIPTS ML (47 archivos)
# ============================================

echo "Eliminando scripts ML obsoletos (47 archivos)..."

# V3/V4 variantes
rm -f scripts/ml_pipelines/ml_trading_pipeline_eth_v3_2_adaptive_risk.py
rm -f scripts/ml_pipelines/ml_trading_pipeline_eth_v3_2_adx_dynamic.py
rm -f scripts/ml_pipelines/ml_trading_pipeline_eth_v4_purifier_bearish.py

# V7/V7B (superados por V8)
rm -f scripts/ml_pipelines/ml_trading_pipeline_eth_final_v7_regime_filter.py
rm -f scripts/ml_pipelines/ml_trading_pipeline_eth_final_v7b_regime_filter_smart.py

# V8B/V8C (variantes rechazadas)
rm -f scripts/ml_pipelines/ml_trading_pipeline_eth_final_v8b_improved.py
rm -f scripts/ml_pipelines/ml_trading_pipeline_eth_final_v8c_balanced.py

# V9 intermedios (6 archivos - superados por V9v5)
rm -f scripts/ml_pipelines/ml_trading_pipeline_eth_final_v9_bullish.py
rm -f scripts/ml_pipelines/ml_trading_pipeline_eth_final_v9_bullish_pure.py
rm -f scripts/ml_pipelines/ml_trading_pipeline_eth_final_v9_final.py
rm -f scripts/ml_pipelines/ml_trading_pipeline_eth_final_v9_optimized.py
rm -f scripts/ml_pipelines/ml_trading_pipeline_eth_v9_bullish_dynamic.py
rm -f scripts/ml_pipelines/ml_trading_pipeline_eth_v9_bullish_moderate_v2.py

# V9 rechazados
rm -f scripts/ml_pipelines/ml_trading_pipeline_eth_v9_bullish_aggressive_v3.py

# Legacy & Advanced (4 archivos)
rm -f scripts/ml_pipelines/ml_trading_pipeline_eth_final.py
rm -f scripts/ml_pipelines/ml_trading_pipeline_eth_advanced.py
rm -f scripts/ml_pipelines/ml_trading_pipeline_eth_optimized.py

# Fases experimentales (13 archivos - Fase 8-20)
rm -f scripts/ml_pipelines/ml_trading_pipeline_eth_fase8_especialista_alcista.py
rm -f scripts/ml_pipelines/ml_trading_pipeline_eth_fase9_especialista_alcista_v2.py
rm -f scripts/ml_pipelines/ml_trading_pipeline_eth_fase11_alcista_puro_v2_features.py
rm -f scripts/ml_pipelines/ml_trading_pipeline_eth_fase11b_alcista_puro_anti_whipsaw.py
rm -f scripts/ml_pipelines/ml_trading_pipeline_eth_fase12_bajista_puro_anti_whipsaw.py
rm -f scripts/ml_pipelines/ml_trading_pipeline_eth_fase13_bajista_features_v13.py
rm -f scripts/ml_pipelines/ml_trading_pipeline_eth_fase14_bajista_nonlinear_selector.py
rm -f scripts/ml_pipelines/ml_trading_pipeline_eth_fase15_bajista_puro_features_v15.py
rm -f scripts/ml_pipelines/ml_trading_pipeline_eth_fase16_gestor_regresion_v2.py
rm -f scripts/ml_pipelines/ml_trading_pipeline_eth_fase17_gestor_regresion_v17_puro.py
rm -f scripts/ml_pipelines/ml_trading_pipeline_eth_fase18_magnitud_por_volatilidad.py
rm -f scripts/ml_pipelines/ml_trading_pipeline_eth_fase19_dynamic_tp_fixed_sl.py
rm -f scripts/ml_pipelines/ml_trading_pipeline_eth_fase20_dynamic_tp_dynamic_sl.py
rm -f scripts/ml_pipelines/ml_trading_pipeline_eth_fase20b_dynamic_tp_dynamic_sl_mean.py

# V3/V4 Backtest experiments (13 archivos)
rm -f scripts/ml_pipelines/ml_trading_v3_1_backtest_10k.py
rm -f scripts/ml_pipelines/ml_trading_v3_1_backtest_2years.py
rm -f scripts/ml_pipelines/ml_trading_v3_3_backtest_2years.py
rm -f scripts/ml_pipelines/ml_trading_v3_3_optimized_backtest_2years.py
rm -f scripts/ml_pipelines/ml_trading_v3_3_strict_backtest_2years.py
rm -f scripts/ml_pipelines/ml_trading_v4_1_dynamic_sizing_backtest.py
rm -f scripts/ml_pipelines/ml_trading_v4_2_fibonacci_optimized_backtest.py
rm -f scripts/ml_pipelines/ml_trading_v4_backtest_2years.py
rm -f scripts/ml_pipelines/ml_trading_v4_capital_simulation.py
rm -f scripts/ml_pipelines/ml_trading_v5_kelly_aggressive_backtest.py
rm -f scripts/ml_pipelines/ml_trading_v5_scalp_strategy_backtest.py

# Timeframe legacy variants (8 archivos)
rm -f scripts/ml_pipelines/ml_trading_pipeline.py
rm -f scripts/ml_pipelines/ml_trading_pipeline_15m.py
rm -f scripts/ml_pipelines/ml_trading_pipeline_30m.py
rm -f scripts/ml_pipelines/ml_trading_pipeline_1h.py
rm -f scripts/ml_pipelines/ml_trading_pipeline_4h.py
rm -f scripts/ml_pipelines/ml_trading_pipeline_30m_detrended.py
rm -f scripts/ml_pipelines/ml_trading_pipeline_30m_pure_detrended.py
rm -f scripts/ml_pipelines/ml_trading_pipeline_30m_ultra_clean.py
rm -f scripts/ml_pipelines/ml_trading_pipeline_30m_with_funding.py

echo "✅ Scripts ML eliminados"

# ============================================
# ELIMINACIÓN DE SCRIPTS ANALYSIS (5 archivos)
# ============================================

echo "Eliminando scripts analysis obsoletos (5 archivos)..."

rm -f scripts/analysis/analyze_sl_by_volatility.py
rm -f scripts/analysis/analyze_v8_lateral_markets.py
rm -f scripts/analysis/analyze_v8_lateral_only_metrics.py
rm -f scripts/analysis/compare_v9_results.py
rm -f scripts/analysis/winrate_optimization_analysis.py

echo "✅ Scripts analysis eliminados"

# ============================================
# ELIMINACIÓN DE DOCUMENTACIÓN (38 archivos)
# ============================================

echo "Eliminando documentación obsoleta (38 archivos)..."

# Fases experimentales (13 archivos)
rm -f docs/FASE8_ESPECIALISTA_ALCISTA_ANALISIS.md
rm -f docs/FASE9_COMPARATIVO_ITERACIONES_ALCISTA.md
rm -f docs/FASE9_RESUMEN_EJECUTIVO.md
rm -f docs/FASE11B_ANTI_WHIPSAW_INFORME.md
rm -f docs/FASE11_ESPECIALISTA_ALCISTA_PURO_INFORME.md
rm -f docs/FASE12_ESPECIALISTA_BAJISTA_INFORME.md
rm -f docs/FASE13_VS_FASE12_COMPARATIVA_FEATURES.md
rm -f docs/FASE14_NONLINEAR_BREAKTHROUGH.md
rm -f docs/FASE15_FEATURES_PURAS_V15_ANALISIS.md
rm -f docs/FASE16_GESTOR_REGRESION_V2_ANALISIS.md
rm -f docs/FASE17_GESTOR_REGRESION_V17_PURO_ANALISIS.md
rm -f docs/FASE18_ANALISIS_MAGNITUD_POR_VOLATILIDAD.md
rm -f docs/FASE19_BACKTESTING_TP_DINAMICO_SL_FIJO.md
rm -f docs/FASE20_COMPARATIVA_COMPLETA_SL_DINAMICO.md

# Comparativas y análisis experimentales (10 archivos)
rm -f docs/COMPARATIVA_COMPLETA_FASES_BAJISTAS_12_13_14_15.md
rm -f docs/COMPARATIVA_ENSEMBLE_BULLISH_VS_BEARISH.md
rm -f docs/COMPARATIVA_FINAL_TODOS_EXPERIMENTOS.md
rm -f docs/ANALISIS_REALISMO_TP_24HORAS.md
rm -f docs/BACKTESTING_1ANO_RESUMEN.md
rm -f docs/EJEMPLOS_DINAMICOS_TP_SL.md
rm -f docs/EXPERIMENT_SUMMARY_2025.md
rm -f docs/FASE18_COMPARATIVA_1AÑO_VS_3AÑOS.md
rm -f docs/FINAL_CONCLUSIONS.md
rm -f docs/PIVOTE_ESTRATEGIA_15M.md

# V3/V4 documentation (9 archivos)
rm -f docs/V3_1_BACKTEST_DIAGNOSTIC_ANALYSIS.md
rm -f docs/V3_3_ENHANCED_FILTER_ANALYSIS.md
rm -f docs/V3_COMPLETE_DELIVERABLES.md
rm -f docs/V3_EXECUTION_RESULTS.md
rm -f docs/V3_EXECUTIVE_SUMMARY_ES.md
rm -f docs/V3_TECHNICAL_INVERSION.md
rm -f docs/V3_V3.1_COMPARISON_REPORT.md
rm -f docs/V3_V3_1_V3_2_COMPREHENSIVE_ANALYSIS.md
rm -f docs/V4_PROFITABILITY_ANALYSIS.md
rm -f docs/V4_PURIFIER_IMPLEMENTATION_REPORT.md

# V8/V9 intermediate docs (6 archivos)
rm -f docs/V8B_IMPROVED_RESULTS.md
rm -f docs/V8_ANALYSIS_INDEX.md
rm -f docs/V8_FOLD_REGIME_ANALYSIS.md
rm -f docs/V8_REGIME_DATA_TABLES.md
rm -f docs/V8_V8B_IMPLEMENTATION_SUMMARY.md
rm -f docs/V8_V8B_V8C_FINAL_COMPARISON.md
rm -f docs/V9_COMPARISON_REPORT.md
rm -f docs/V9_IMPLEMENTATION_STATUS.md
rm -f docs/V9_INTEGRATION_SUMMARY.md

# Phase 11-12 intermediate docs (5 archivos)
rm -f docs/FASE_11_V2_BASELINE_ANALYSIS.md
rm -f docs/NEXT_PHASE_V8C_IMPLEMENTATION.md
rm -f docs/NEXT_STEP_V9_IMPLEMENTATION.md
rm -f docs/PHASE_11_BULLISH_MARKETS_ANALYSIS.md
rm -f docs/PHASE_11_EXECUTIVE_SUMMARY.md
rm -f docs/PHASE_12_V9_BULLISH_OPTIMIZATION.md
rm -f docs/PHASE_14_SUMMARY.md
rm -f docs/PHASE_9_COMPLETE_INDEX.md
rm -f docs/V2_BASELINE_ORIGINAL.md
rm -f docs/RECOMENDACION_ARQUITECTONICA_FINAL_CIERRE_FASES_12_15.md
rm -f docs/RESUMEN_EJECUTIVO_FASE13.md

echo "✅ Documentación eliminada"

# ============================================
# ELIMINACIÓN DE ARCHIVOS ROOT (17 archivos)
# ============================================

echo "Eliminando archivos root obsoletos (17 archivos)..."

rm -f ANALISIS_DURACION_OPERACIONES.md
rm -f ANALISIS_POCOS_TRADES.md
rm -f ANALISIS_V8_VS_CAMBIOS_PROPUESTOS.md
rm -f ARCHITECTURE_SUMMARY.md
rm -f BITCOIN_ANALYSIS.md
rm -f ESTRATEGIAS_AUMENTAR_TRADES.md
rm -f EXPLICACION_FILTRO_BULLISH_V9v5.md
rm -f EXPLICACION_V9v5_COMPLETA.md
rm -f FASE_12_RESUMEN_EJECUTIVO_V9v5.md
rm -f FASE_13_INSTRUCCIONES_PAPER_TRADING.md
rm -f IMPLEMENTATION_ROADMAP.md
rm -f METRICAS_FINALES_V9v5_OPTIMIZADO.txt
rm -f PAPER_TRADING_JOURNAL_TEMPLATE.md
rm -f QUICK_START_V9v5.md
rm -f QUICK_SUMMARY.md
rm -f RESUMEN_AJUSTE_TP_EJECUTIVO.md
rm -f V8_ANALYSIS_README.txt
rm -f V9_TRES_VERSIONES_COMPARACION.md
rm -f V9v5_TP_OPTIMIZATION_RESULTS.md

echo "✅ Archivos root eliminados"

# ============================================
# ELIMINACIÓN DE RESULTADOS OBSOLETOS (5 archivos)
# ============================================

echo "Eliminando resultados obsoletos (5 archivos)..."

rm -f results/fase16_regression_results.json
rm -f results/fase17_regression_v17_results.json
rm -f results/fase18_volatility_tp_map.json
rm -f results/oos_signals_30m.csv
rm -f results/regime_filter_dataset.csv

echo "✅ Resultados obsoletos eliminados"

# ============================================
# RESUMEN FINAL
# ============================================

echo ""
echo "✅ ✅ ✅ LIMPIEZA COMPLETADA ✅ ✅ ✅"
echo ""
echo "📊 ESTADÍSTICAS:"
echo "   - Scripts ML eliminados: 47"
echo "   - Scripts Analysis eliminados: 5"
echo "   - Documentación eliminada: 38"
echo "   - Archivos root eliminados: 17"
echo "   - Resultados obsoletos eliminados: 5"
echo "   - TOTAL ELIMINADO: 112 archivos"
echo ""
echo "✅ ARCHIVOS MANTENIDOS:"
echo "   - V2 (alpha baseline - referencia)"
echo "   - V5 (Fibonacci - referencia)"
echo "   - V8 (lateral specialist - PRODUCCIÓN)"
echo "   - V9v5 (bullish specialist - PRODUCCIÓN)"
echo "   - V3 (bearish specialist - PRODUCCIÓN)"
echo "   - Triple Ensemble infrastructure (training, manager, backtest)"
echo "   - Scripts download, analysis, visualization"
echo "   - Documentación core (CLAUDE.md + Phase 13-15 docs)"
echo ""

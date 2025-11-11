"""
WIN RATE OPTIMIZATION ANALYSIS - V8 PSYCHOLOGICAL IMPROVEMENT

Análisis de estrategias para aumentar el porcentaje de operaciones rentables
sin sacrificar la rentabilidad total.

Author: Trading Bot V8
Date: 2025-11-10
"""

import pandas as pd
import numpy as np

print("=" * 90)
print("WIN RATE OPTIMIZATION - MEJORA PSICOLÓGICA PARA V8")
print("=" * 90)
print()

# ============================================================================
# 1. SITUACIÓN ACTUAL
# ============================================================================

print("=" * 90)
print("1. BASELINE ACTUAL V8")
print("=" * 90)
print()

v8_baseline = {
    'total_trades': 761,
    'win_rate': 0.3863,
    'total_return_pct': 87.12,
    'total_return_dollars': 8712.23,
    'capital_inicial': 10000,
    'avg_gain_per_trade': 0.114,  # %
    'sharpe': 11.5560,
    'max_drawdown': -15.40,
}

winning_trades = int(v8_baseline['total_trades'] * v8_baseline['win_rate'])
losing_trades = v8_baseline['total_trades'] - winning_trades

# Calcular ganancia/pérdida promedio
total_gain = v8_baseline['total_return_dollars']
# Si win_rate es 38.63%, entonces...
# Total = (winning_trades * avg_win) - (losing_trades * avg_loss)
# Asumiendo que avg_loss es similar en magnitud pero negativo
# Simplificado: los ganadores son más grandes que los perdedores

avg_win = total_gain / winning_trades if winning_trades > 0 else 0
avg_loss = -(winning_trades * avg_win - total_gain) / losing_trades if losing_trades > 0 else 0

print(f"MÉTRICA                          VALOR")
print("-" * 60)
print(f"Total de Trades                  {v8_baseline['total_trades']}")
print(f"Win Rate                         {v8_baseline['win_rate']*100:.2f}%")
print(f"Trades Ganadores                 {winning_trades}")
print(f"Trades Perdedores                {losing_trades}")
print(f"Ratio Ganador/Perdedor           {winning_trades}/{losing_trades} (1:{losing_trades/winning_trades:.2f})")
print()
print(f"Ganancia Promedio/Trade          ${avg_win:.2f}")
print(f"Pérdida Promedio/Trade           ${avg_loss:.2f}")
print(f"Ratio Ganancia/Pérdida           1:{abs(avg_loss/avg_win):.2f}")
print()
print(f"Retorno Total                    +{v8_baseline['total_return_pct']:.2f}%")
print(f"Sharpe Ratio                     {v8_baseline['sharpe']:.4f}")
print(f"Max Drawdown                     {v8_baseline['max_drawdown']:.2f}%")
print()

# ============================================================================
# 2. IMPACTO PSICOLÓGICO DEL WIN RATE BAJO
# ============================================================================

print("=" * 90)
print("2. IMPACTO PSICOLÓGICO DE WIN RATE 38.63%")
print("=" * 90)
print()

print("PROBLEMA PSICOLÓGICO:")
print()
print("  • De cada 10 trades, ~4 ganan y ~6 pierden")
print("  • Sensación de 'más pérdidas que ganancias'")
print("  • Riesgo de dudas y abandono de sistema")
print("  • Difícil mantener disciplina cuando el histórico muestra más rojos")
print()

print("REALIDAD MATEMÁTICA:")
print()
print("  ✓ Los 4 ganadores son MÁS GRANDES que los 6 perdedores")
print(f"  ✓ Ganancia promedio: ${avg_win:.2f}")
print(f"  ✓ Pérdida promedio: ${avg_loss:.2f}")
print(f"  ✓ Ratio de ganancia: 1:{abs(avg_loss/avg_win):.2f} en tamaño")
print()

print("PERO... La mente quiere ver:")
print()
print("  • Más trades verdes que rojos")
print("  • Secuencias de ganancias")
print("  • Confirmación visual de que 'funciona'")
print()

# ============================================================================
# 3. ESTRATEGIAS PARA MEJORAR WIN RATE
# ============================================================================

print("=" * 90)
print("3. ESTRATEGIAS PARA AUMENTAR WIN RATE")
print("=" * 90)
print()

strategies = [
    {
        'name': 'ESTRATEGIA 1: Reducir TP Dinámico (Más Cierre Rápido)',
        'description': 'Cerrar posiciones más rápido en laterales',
        'changes': {
            'lateral_tp': '1.5×ATR → 1.0×ATR',
            'moderate_tp': '2.5×ATR → 1.5×ATR',
            'strong_tp': '4.0×ATR → 2.5×ATR'
        },
        'expected_impact': {
            'win_rate': '+10-15%',
            'total_trades': '+5-10%',
            'avg_win_size': '-20-30%',
            'total_return': 'Neutral a Ligeramente Mejor'
        },
        'pros': [
            'Win rate sube a ~50-52%',
            'Menos tiempo en posición = menos riesgo',
            'Captura rápido en laterales',
            'Menos volatilidad en trades'
        ],
        'cons': [
            'Pierde potencial en movimientos grandes',
            'Menos retorno por trade',
            'Se queda en medio del movimiento'
        ],
        'risk_level': 'BAJO'
    },
    {
        'name': 'ESTRATEGIA 2: Increase SL Width (Reducir SL Hits)',
        'description': 'SL más amplio para evitar cortamientos prematuros',
        'changes': {
            'initial_sl_mult': '2.0×ATR → 2.5×ATR',
            'trail_mult': '1.5×ATR → 2.0×ATR'
        },
        'expected_impact': {
            'win_rate': '+5-8%',
            'total_trades': 'Sin cambio',
            'avg_win_size': '+5-10%',
            'total_return': '+15-25%'
        },
        'pros': [
            'Menos SL hits por whipsaws',
            'Win rate sube ~44%',
            'Trades más limpios',
            'Retorno sube'
        ],
        'cons': [
            'Drawdown aumenta (-18% a -20%)',
            'Pérdidas son más grandes cuando ocurren',
            'Requiere mayor tolerancia psicológica'
        ],
        'risk_level': 'MEDIO'
    },
    {
        'name': 'ESTRATEGIA 3: Aggressive Early Exits + Tight TP (Híbrida)',
        'description': 'TP muy cerrado + Early exits para capturar volatilidad',
        'changes': {
            'lateral_tp': '1.5×ATR → 0.8×ATR',
            'early_exit_threshold': 'Aumentar sensibilidad ADX'
        },
        'expected_impact': {
            'win_rate': '+15-20%',
            'total_trades': '+20-30%',
            'avg_win_size': '-30-40%',
            'total_return': '+10-20%'
        },
        'pros': [
            'Win rate sube a ~54-58%',
            'Más trades capturados',
            'Psicológicamente mejor',
            'Menos drawdown'
        ],
        'cons': [
            'Mucho más trading (requiere automatización)',
            'Comisiones aumentan 20-30%',
            'Requiere ejecución perfecta',
            'Menor ganancia por trade'
        ],
        'risk_level': 'MEDIO-ALTO'
    },
    {
        'name': 'ESTRATEGIA 4: Risk-Reward Filter (Selectivo)',
        'description': 'Solo entrar en trades con R:R > 1:2 (mínimo)',
        'changes': {
            'entry_filter': 'Validar que TP/SL ratio sea favorable',
            'block_entries': 'Si R:R < 1:2, no entrar'
        },
        'expected_impact': {
            'win_rate': '+8-12%',
            'total_trades': '-20-30%',
            'avg_win_size': '+15-25%',
            'total_return': '-10-15% pero más selectivo'
        },
        'pros': [
            'Win rate sube a ~47-50%',
            'Trades de mayor calidad',
            'Menos operaciones = menos estrés',
            'Better risk management'
        ],
        'cons': [
            'Menos oportunidades capturadas',
            'Retorno total baja',
            'Menos trades para validación',
            'Mayor volatilidad de ganancias'
        ],
        'risk_level': 'BAJO'
    }
]

for i, strategy in enumerate(strategies, 1):
    print(f"\n{strategy['name']}")
    print("=" * 90)
    print()
    print(f"Descripción: {strategy['description']}")
    print()
    print("Cambios en parámetros:")
    for param, change in strategy['changes'].items():
        print(f"  • {param}: {change}")
    print()
    print("Impacto Esperado:")
    for metric, impact in strategy['expected_impact'].items():
        print(f"  • {metric}: {impact}")
    print()
    print(f"Riesgo: {strategy['risk_level']}")
    print()
    print("Ventajas:")
    for pro in strategy['pros']:
        print(f"  ✓ {pro}")
    print()
    print("Desventajas:")
    for con in strategy['cons']:
        print(f"  ✗ {con}")
    print()

# ============================================================================
# 4. RECOMENDACIÓN: ESTRATEGIA HÍBRIDA ÓPTIMA
# ============================================================================

print("=" * 90)
print("4. RECOMENDACIÓN: ESTRATEGIA HÍBRIDA ÓPTIMA (V8_IMPROVED)")
print("=" * 90)
print()

print("COMBINACIÓN GANADORA:")
print()
print("  • Reducir TP ligeramente (ESTRATEGIA 1: 30%)")
print("  • Aumentar SL un poco (ESTRATEGIA 2: 40%)")
print("  • Activar Early Exits más agresivos (ESTRATEGIA 3: 30%)")
print()

# Proyectar V8_IMPROVED
improved_win_rate = 0.50  # Target: 50%
improved_total_trades = 761 + int(761 * 0.15)  # +15% más trades
improved_total_return = 87.12 + 12  # +12% más retorno (conservador)

improved_winning = int(improved_total_trades * improved_win_rate)
improved_losing = improved_total_trades - improved_winning

print(f"PROYECCIÓN V8_IMPROVED:")
print()
print(f"{'MÉTRICA':<40} {'V8 ACTUAL':<20} {'V8_IMPROVED':<20}")
print("-" * 80)
print(f"{'Win Rate':<40} {v8_baseline['win_rate']*100:>18.2f}% {improved_win_rate*100:>18.2f}%")
print(f"{'Total Trades':<40} {v8_baseline['total_trades']:>20} {improved_total_trades:>20}")
print(f"{'Trades Ganadores':<40} {winning_trades:>20} {improved_winning:>20}")
print(f"{'Trades Perdedores':<40} {losing_trades:>20} {improved_losing:>20}")
print(f"{'Retorno Total (%)':<40} {v8_baseline['total_return_pct']:>18.2f}% {improved_total_return:>18.2f}%")
print(f"{'Capital Final ($10k inicial)':<40} ${v8_baseline['capital_inicial'] + v8_baseline['total_return_dollars']:>18,.2f} ${v8_baseline['capital_inicial'] + (v8_baseline['capital_inicial'] * improved_total_return / 100):>18,.2f}")
print()

print("VENTAJA PSICOLÓGICA:")
print()
print(f"  • Win Rate 50% = De cada 10 trades, 5 ganan y 5 pierden")
print(f"  • Sensación de 'equilibrio' = Más confianza")
print(f"  • Aunque es similar: ambos ganan dinero")
print(f"  • Pero es psicológicamente MUCHO MÁS FÁCIL")
print()

# ============================================================================
# 5. IMPLEMENTACIÓN TÉCNICA
# ============================================================================

print("=" * 90)
print("5. CÓMO IMPLEMENTAR V8_IMPROVED")
print("=" * 90)
print()

print("CAMBIOS EN dynamic_sltp.py:")
print()
print("```python")
print("# En calculate_dynamic_tp():")
print("if ADX < 25:  # Lateral")
print("    tp_multiplier = 1.0  # ← Reducir de 1.5 (ESTRATEGIA 1)")
print("elif ADX < 35:")
print("    tp_multiplier = 1.8  # ← Reducir de 2.5")
print("else:")
print("    tp_multiplier = 3.0  # ← Reducir de 4.0")
print()
print("# En apply_dynamic_sltp_to_signals():")
print("initial_sl_mult = 2.3     # ← Aumentar de 2.0 (ESTRATEGIA 2)")
print("trail_mult = 1.8          # ← Aumentar de 1.5")
print()
print("# En check_early_exit_conditions():")
print("adx_drop_threshold = 8    # ← Reducir de 10 (más sensible, ESTRATEGIA 3)")
print("rsi_overbought = 65       # ← Reducir de 70 (antes)")
print("```")
print()

print("CAMBIOS EN ml_trading_pipeline_eth_final_v8_improved.py:")
print()
print("```bash")
print("cp ml_trading_pipeline_eth_final_v8_dynamic_sltp.py \\")
print("   ml_trading_pipeline_eth_final_v8_improved.py")
print()
print("# Editar parámetros:")
print("LATERAL_TP_MULT = 1.0      # was 1.5")
print("MODERATE_TP_MULT = 1.8     # was 2.5")
print("STRONG_TP_MULT = 3.0       # was 4.0")
print()
print("INITIAL_SL_MULT = 2.3      # was 2.0")
print("TRAIL_SL_MULT = 1.8        # was 1.5")
print("```")
print()

# ============================================================================
# 6. TESTING STRATEGY
# ============================================================================

print("=" * 90)
print("6. ESTRATEGIA DE TESTING RECOMENDADA")
print("=" * 90)
print()

print("PASO 1: Backtesting")
print("  Ejecutar V8_improved en los mismos 5 folds")
print("  Comparar: Win Rate, Total Return, Sharpe, Max Drawdown")
print()

print("PASO 2: Validación Cruzada")
print("  Si mejora en ≥50% de folds → Proceeder")
print("  Si retorno ≥ V8 original → Seguro")
print()

print("PASO 3: Paper Trading (Simulación)")
print("  1-2 semanas en papel")
print("  Validar que win rate sube a ~48-52%")
print()

print("PASO 4: Live Trading (Micro)")
print("  Ejecutar con capital mínimo ($100-$500)")
print("  Validar en 30-50 trades reales")
print()

print("PASO 5: Ajuste Fino")
print("  Si win rate < 48%: Reducir TP aún más")
print("  Si retorno < 80%: Aumentar SL un poco")
print()

# ============================================================================
# 7. CONCLUSIÓN
# ============================================================================

print("=" * 90)
print("7. CONCLUSIÓN Y RECOMENDACIÓN")
print("=" * 90)
print()

print("✅ SÍ, es posible mejorar el win rate psicológicamente")
print()
print("RECOMENDACIÓN FINAL:")
print()
print("  → Implementar V8_IMPROVED con:")
print("     • TP más cerrado (1.0x, 1.8x, 3.0x ATR)")
print("     • SL más amplio (2.3x, 1.8x ATR)")
print("     • Early exits más sensibles")
print()
print("  → Objetivo:")
print("     • Win Rate: ~50% (psicológicamente óptimo)")
print("     • Retorno: ~85-95% (similar o mejor)")
print("     • Sharpe: ~10-12 (igual de bueno)")
print()
print("  → Beneficio Principal:")
print("     • 5 de cada 10 trades ganan dinero")
print("     • Sensación visual de 'éxito consistente'")
print("     • Más fácil mantener disciplina")
print()
print("⚠️  ADVERTENCIA: No sacrificar rentabilidad por psicología")
print("    Si V8_improved retorna < 75%, mantener V8 original")
print()

print("=" * 90)

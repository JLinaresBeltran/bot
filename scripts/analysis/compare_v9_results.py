"""
Compare V9_OPTIMIZED vs V9_FINAL backtesting results
Analyze performance improvements from bullish dynamic SL/TP integration
"""

import pandas as pd
import numpy as np
from pathlib import Path

def parse_pipeline_output(output_text):
    """Extract metrics from pipeline output text"""
    lines = output_text.split('\n')

    results = {
        'folds': [],
        'averages': {}
    }

    current_fold = None

    for i, line in enumerate(lines):
        # Look for fold markers
        if 'FOLD' in line and 'VALIDATION CRUZADA' not in line:
            parts = line.split(':')
            if len(parts) >= 2:
                try:
                    fold_num = int(parts[0].split()[-1])
                    current_fold = {'fold': fold_num}
                except:
                    pass

        # Extract metrics for current fold
        if current_fold is not None:
            if 'return' in line.lower() and '%' in line:
                try:
                    return_val = float(line.split('+')[-1].split('%')[0] if '+' in line else line.split('%')[0].split()[-1])
                    current_fold['return'] = return_val
                except:
                    pass

            elif 'sharpe' in line.lower():
                try:
                    sharpe_val = float(line.split(':')[-1].strip().split()[0])
                    current_fold['sharpe'] = sharpe_val
                except:
                    pass

            elif 'win rate' in line.lower():
                try:
                    wr_val = float(line.split('%')[0].split()[-1])
                    current_fold['win_rate'] = wr_val
                except:
                    pass

            elif 'trades' in line.lower() and current_fold != {} and 'accuracy' not in line.lower():
                try:
                    trades_val = int(line.split()[-1])
                    current_fold['trades'] = trades_val
                    results['folds'].append(current_fold)
                    current_fold = None
                except:
                    pass

        # Look for averages
        if 'PROMEDIOS' in line or 'PROMEDIO' in line:
            # Next lines contain the averages
            for j in range(i, min(i+10, len(lines))):
                if 'Return:' in lines[j]:
                    try:
                        ret = float(lines[j].split('%')[0].split()[-1])
                        results['averages']['return'] = ret
                    except:
                        pass
                elif 'Sharpe:' in lines[j]:
                    try:
                        sharpe = float(lines[j].split(':')[-1].strip().split()[0])
                        results['averages']['sharpe'] = sharpe
                    except:
                        pass
                elif 'Accuracy:' in lines[j]:
                    try:
                        acc = float(lines[j].split('%')[0].split()[-1])
                        results['averages']['accuracy'] = acc
                    except:
                        pass

    return results

def compare_versions():
    """Load and compare V9_OPTIMIZED vs V9_FINAL results"""

    print("=" * 80)
    print("V9 COMPARISON ANALYSIS: OPTIMIZED vs FINAL")
    print("=" * 80)
    print()

    # Try to read V9_FINAL output
    output_file = Path('/tmp/v9_final_output.txt')
    if not output_file.exists():
        print("⏳ Waiting for V9_FINAL execution to complete...")
        print("   Output file will be written to: /tmp/v9_final_output.txt")
        return

    try:
        with open(output_file, 'r') as f:
            v9_final_output = f.read()
    except:
        print("⏳ V9_FINAL still running...")
        return

    # Parse results
    v9_final_results = parse_pipeline_output(v9_final_output)

    # Known V9_OPTIMIZED results (from previous run)
    v9_optimized_results = {
        'folds': [
            {'fold': 1, 'return': 1.88, 'sharpe': 2.63, 'win_rate': 54.24, 'trades': 59},
            {'fold': 2, 'return': 6.90, 'sharpe': 9.48, 'win_rate': 50.00, 'trades': 40},
            {'fold': 3, 'return': -14.90, 'sharpe': -37.37, 'win_rate': 33.33, 'trades': 21},
            {'fold': 4, 'return': 1.53, 'sharpe': 2.56, 'win_rate': 52.94, 'trades': 34},
            {'fold': 5, 'return': 6.93, 'sharpe': 49.74, 'win_rate': 71.43, 'trades': 7},
        ],
        'averages': {
            'return': 0.47,
            'sharpe': 5.41,
            'accuracy': 51.0
        }
    }

    # Generate comparison table
    print("\n" + "=" * 80)
    print("FOLD-BY-FOLD COMPARISON")
    print("=" * 80)
    print()

    print(f"{'FOLD':<6} {'V9_OPT Return':<15} {'V9_FINAL Return':<15} {'Δ Return':<15}")
    print("-" * 55)

    for fold_opt in v9_optimized_results['folds']:
        fold_num = fold_opt['fold']
        ret_opt = fold_opt['return']

        # Find matching fold in final results
        ret_final = None
        for fold_final in v9_final_results.get('folds', []):
            if fold_final.get('fold') == fold_num:
                ret_final = fold_final.get('return', None)
                break

        if ret_final is not None:
            delta = ret_final - ret_opt
            delta_str = f"+{delta:.2f}%" if delta >= 0 else f"{delta:.2f}%"
            print(f"FOLD{fold_num:<2} {ret_opt:>6.2f}%         {ret_final:>6.2f}%         {delta_str:>12}")
        else:
            print(f"FOLD{fold_num:<2} {ret_opt:>6.2f}%         ✓ Running...    -")

    print()
    print("=" * 80)
    print("AVERAGE METRICS")
    print("=" * 80)
    print()

    ret_opt_avg = v9_optimized_results['averages'].get('return', 0)
    ret_final_avg = v9_final_results['averages'].get('return', None)

    if ret_final_avg is not None:
        delta_ret = ret_final_avg - ret_opt_avg
        improvement = (delta_ret / abs(ret_opt_avg) * 100) if ret_opt_avg != 0 else 0

        print(f"Metric           V9_OPTIMIZED      V9_FINAL         Δ              % Change")
        print("-" * 80)
        print(f"Return           {ret_opt_avg:>6.2f}%          {ret_final_avg:>6.2f}%         {delta_ret:>6.2f}%        {improvement:>+7.1f}%")

        sharpe_opt = v9_optimized_results['averages'].get('sharpe', 0)
        sharpe_final = v9_final_results['averages'].get('sharpe', None)
        if sharpe_final is not None:
            delta_sharpe = sharpe_final - sharpe_opt
            print(f"Sharpe Ratio     {sharpe_opt:>6.2f}          {sharpe_final:>6.2f}        {delta_sharpe:>6.2f}       {delta_sharpe/sharpe_opt*100:>+7.1f}%")
    else:
        print("⏳ V9_FINAL results still loading...")
        print(f"   V9_OPTIMIZED Return: {ret_opt_avg:.2f}%")
        print(f"   V9_FINAL Return: <waiting for execution>")

    print()
    print("=" * 80)
    print("ANALYSIS COMPLETE")
    print("=" * 80)

if __name__ == "__main__":
    compare_versions()

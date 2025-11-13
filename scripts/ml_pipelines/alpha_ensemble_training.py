"""
TRIPLE ENSEMBLE TRAINING SCRIPT
================================
Entrena V5, V2, y V3 en 3 años de datos con 5-fold TimeSeriesSplit.
Guardar modelos entrenados + métricas para backtesting.

Modelos:
- V9v5_Bullish (LONG): ADX > 25 + Price > EMA200 + MACD > 0 + RSI < 80 + Vol > 0.8×MA24
- V8_Lateral (LONG): ADX ≤ 25 (fallback)
- V3_Bearish (SHORT): Price < EMA200 AND ADX > 25

Timeframe: 1-hour
Dataset: 3 años (26,280 candles)
Train: 2 años (17,520) | Test: 1 año (8,760)
Validation: 5-fold TimeSeriesSplit

EXECUTION TIME: ~12-15 hours (3-4 hours per model)
STATUS: Phase 15 - Triple Strategy Optimization
"""

import pandas as pd
import numpy as np
import pandas_ta as ta
import talib
import xgboost as xgb
from sklearn.model_selection import TimeSeriesSplit
from sklearn.feature_selection import SelectKBest, f_classif
from sklearn.metrics import classification_report, confusion_matrix
import pickle
import json
import warnings
from datetime import datetime
import time

warnings.filterwarnings('ignore')

# ================================================================================
# CONFIGURATION
# ================================================================================

DATA_FILE = '/Users/jhonathan/scalpingBot/data/eth_futures_1h_5years.csv'
TRAIN_SIZE = 30660  # 3.5 years = 365 days × 24 hours × 3.5 (expanded training!)
TEST_SIZE = 8760    # 1 year = 365 days × 24 hours
OUTPUT_DIR = '/Users/jhonathan/scalpingBot/results/triple_ensemble_5y/'

# Feature engineering parameters
TA_LIB_FEATURES = 18
ADDITIONAL_FEATURES = 12
FIBONACCI_FEATURES = 5
BULLISH_BEARISH_FEATURES = 20
TOTAL_FEATURES_V2_BASE = 70  # V2 baseline from CLAUDE.md

# Triple barrier labeling
TP_ATR_MULT = 2.0      # Take profit multiplier
SL_ATR_MULT = 2.0      # Stop loss multiplier
N_BARS_FUTURE = 72     # Hold for 72 hours (3 days)

# XGBoost parameters
XGBOOST_PARAMS = {
    'objective': 'binary:logistic',
    'max_depth': 3,
    'learning_rate': 0.05,
    'subsample': 0.8,
    'colsample_bytree': 0.8,
    'min_child_weight': 1,
    'gamma': 1.0,
    'reg_alpha': 1.0,
    'reg_lambda': 1.0,
    'random_state': 42
}

NUM_BOOST_ROUNDS = 1000
N_SPLITS = 5  # TimeSeriesSplit folds

print("\n" + "="*80)
print("TRIPLE ENSEMBLE TRAINING SCRIPT")
print("="*80)
print(f"Start time: {datetime.now()}")
print(f"Data file: {DATA_FILE}")
print(f"Output dir: {OUTPUT_DIR}")
print(f"Train set: {TRAIN_SIZE} candles ({TRAIN_SIZE/24:.1f} days)")
print(f"Test set: {TEST_SIZE} candles ({TEST_SIZE/24:.1f} days)")
print("="*80 + "\n")

# ================================================================================
# STEP 1: LOAD DATA
# ================================================================================

print("STEP 1: Loading data...")
print("-" * 80)

df = pd.read_csv(DATA_FILE)
df['timestamp'] = pd.to_datetime(df['timestamp'])
df = df.sort_values('timestamp').reset_index(drop=True)

print(f"  ✓ Loaded {len(df)} candles")
print(f"  ✓ Period: {df['timestamp'].min()} to {df['timestamp'].max()}")

# Split into train and test
train_df = df.iloc[:TRAIN_SIZE].copy()
test_df = df.iloc[TRAIN_SIZE:TRAIN_SIZE + TEST_SIZE].copy()

print(f"  ✓ Train set: {len(train_df)} candles")
print(f"  ✓ Test set: {len(test_df)} candles")
print()

# ================================================================================
# STEP 2: FEATURE ENGINEERING FUNCTION
# ================================================================================

def engineer_features(data):
    """
    Generate 85+ features for V9v5/V8, or 86 for V5
    Based on V2 baseline + bullish/bearish specific features
    """
    df = data.copy()

    # Rename columns for consistency
    df = df.rename(columns={
        'open': 'Open',
        'high': 'High',
        'low': 'Low',
        'close': 'Close',
        'volume': 'Volume'
    })

    print("    Computing indicators...")

    # === TA-LIB CORE (18 features) ===
    closes = df['Close'].values.astype(np.float64)
    highs = df['High'].values.astype(np.float64)
    lows = df['Low'].values.astype(np.float64)
    opens = df['Open'].values.astype(np.float64)
    volumes = df['Volume'].values.astype(np.float64)

    # EMAs
    df['ema_9'] = talib.EMA(closes, timeperiod=9)
    df['ema_21'] = talib.EMA(closes, timeperiod=21)
    df['ema_50'] = talib.EMA(closes, timeperiod=50)
    df['ema_200'] = talib.EMA(closes, timeperiod=200)

    # MACD
    df['macd'], df['macd_signal'], df['macd_hist'] = talib.MACD(closes, fastperiod=12, slowperiod=26, signalperiod=9)

    # RSI
    df['rsi'] = talib.RSI(closes, timeperiod=14)

    # ATR
    df['atr'] = talib.ATR(highs, lows, closes, timeperiod=14)

    # Bollinger Bands
    df['bb_upper'], df['bb_middle'], df['bb_lower'] = talib.BBANDS(closes, timeperiod=20, nbdevup=2, nbdevdn=2)

    # Stochastic
    df['stoch_k'], df['stoch_d'] = talib.STOCH(highs, lows, closes, fastk_period=14, slowk_period=3, slowd_period=3)

    # CCI
    df['cci'] = talib.CCI(highs, lows, closes, timeperiod=14)

    # WILLR
    df['willr'] = talib.WILLR(highs, lows, closes, timeperiod=14)

    # ADXR
    df['adxr'] = talib.ADXR(highs, lows, closes, timeperiod=14)

    # ADX (simplified)
    df['adx'] = talib.ADX(highs, lows, closes, timeperiod=14)

    # === VOLUME FEATURES (6) ===
    df['obv'] = talib.OBV(closes, volumes)
    df['ad'] = talib.AD(highs, lows, closes, volumes)
    df['adosc'] = talib.ADOSC(highs, lows, closes, volumes, fastperiod=3, slowperiod=10)
    df['vpt'] = df['Close'].pct_change() * volumes
    df['mfi'] = talib.MFI(highs, lows, closes, volumes, timeperiod=14)
    df['cmf'] = talib.CMO(closes, timeperiod=14)  # Simplified

    # === VOLATILITY (4) ===
    df['natr'] = talib.NATR(highs, lows, closes, timeperiod=14)
    df['trange'] = talib.TRANGE(highs, lows, closes)
    df['hml'] = highs - lows
    df['rng_pct'] = (highs - lows) / closes * 100

    # === TREND FEATURES (8) ===
    df['sma_20'] = df['Close'].rolling(20).mean()
    df['sma_50'] = df['Close'].rolling(50).mean()
    df['sma_200'] = df['Close'].rolling(200).mean()
    df['ema_trend_9_21'] = df['ema_9'] - df['ema_21']
    df['ema_trend_21_50'] = df['ema_21'] - df['ema_50']
    df['ema_trend_50_200'] = df['ema_50'] - df['ema_200']
    df['price_vs_sma200'] = df['Close'] - df['sma_200']
    df['price_vs_ema200'] = df['Close'] - df['ema_200']

    # === MOMENTUM (6) ===
    df['roc'] = talib.ROC(closes, timeperiod=12)
    df['mom'] = talib.MOM(closes, timeperiod=10)
    df['kama'] = talib.KAMA(closes, timeperiod=10)
    df['cdl2crows'] = talib.CDL2CROWS(opens, highs, lows, closes)
    df['cdlengulfing'] = talib.CDLENGULFING(opens, highs, lows, closes)
    df['dpo'] = closes - df['sma_20'].shift(11)

    # === FIBONACCI RETRACEMENT (5) ===
    window = 100
    rolling_high = df['High'].rolling(window).max()
    rolling_low = df['Low'].rolling(window).min()
    fib_range = rolling_high - rolling_low

    df['fib_0382'] = rolling_low + fib_range * 0.382
    df['fib_0618'] = rolling_low + fib_range * 0.618
    df['fib_0786'] = rolling_low + fib_range * 0.786
    df['dist_to_fib_0618'] = df['Close'] - df['fib_0618']
    df['fib_range'] = fib_range

    # === CANDLE PATTERNS (8) ===
    df['cdlmorningstar'] = talib.CDLMORNINGSTAR(opens, highs, lows, closes)
    df['cdleveningstar'] = talib.CDLEVENINGSTAR(opens, highs, lows, closes)
    df['cdlhammer'] = talib.CDLHAMMER(opens, highs, lows, closes)
    df['cdlinvertedhammer'] = talib.CDLINVERTEDHAMMER(opens, highs, lows, closes)
    df['cdldarkcloudcover'] = talib.CDLDARKCLOUDCOVER(opens, highs, lows, closes)
    df['cdlpiercing'] = talib.CDLPIERCING(opens, highs, lows, closes)
    df['cdltakuri'] = talib.CDLTAKURI(opens, highs, lows, closes)
    df['cdlunique3river'] = talib.CDLUNIQUE3RIVER(opens, highs, lows, closes)

    # === BULLISH/BEARISH SPECIFIC (20) ===
    df['above_ema200'] = (df['Close'] > df['ema_200']).astype(int)
    df['above_ema50'] = (df['Close'] > df['ema_50']).astype(int)
    df['above_bb_upper'] = (df['Close'] > df['bb_upper']).astype(int)
    df['below_bb_lower'] = (df['Close'] < df['bb_lower']).astype(int)
    df['rsi_overbought'] = (df['rsi'] > 70).astype(int)
    df['rsi_oversold'] = (df['rsi'] < 30).astype(int)
    df['macd_positive'] = (df['macd'] > 0).astype(int)
    df['macd_above_signal'] = (df['macd'] > df['macd_signal']).astype(int)
    df['volume_above_ma'] = (df['Volume'] > df['Volume'].rolling(24).mean()).astype(int)
    df['vol_ma_24'] = df['Volume'].rolling(24).mean()
    df['vol_ratio'] = df['Volume'] / df['vol_ma_24']
    df['price_range'] = df['High'] - df['Low']
    df['hl_ratio'] = df['price_range'] / df['Close']
    df['oc_ratio'] = (df['Close'] - df['Open']) / df['price_range'].replace(0, 1)
    df['body_size'] = abs(df['Close'] - df['Open'])
    df['upper_wick'] = df['High'] - np.maximum(df['Open'], df['Close'])
    df['lower_wick'] = np.minimum(df['Open'], df['Close']) - df['Low']
    df['ema50_ema200_cross'] = (df['ema_50'] > df['ema_200']).astype(int)
    df['high_low_spread'] = (df['High'] - df['Low']) / df['Close'] * 100
    df['close_location'] = (df['Close'] - df['Low']) / (df['High'] - df['Low']).replace(0, 1)

    # === ADDITIONAL (5) ===
    df['volatility'] = df['Close'].pct_change().rolling(20).std() * 100
    df['daily_return'] = df['Close'].pct_change() * 100
    df['cumsum_returns'] = df['daily_return'].cumsum()
    df['returns_zscore'] = (df['daily_return'] - df['daily_return'].rolling(20).mean()) / df['daily_return'].rolling(20).std().replace(0, 1)
    df['price_momentum'] = df['Close'] - df['Close'].shift(10)

    # Drop NaN rows
    df = df.dropna()

    return df

# ================================================================================
# STEP 3: TRIPLE BARRIER LABELING
# ================================================================================

def triple_barrier_labels(df, tp_mult=TP_ATR_MULT, sl_mult=SL_ATR_MULT, n_bars=N_BARS_FUTURE):
    """
    Generate labels using triple barrier method.

    Returns:
    - 1: Take profit hit
    - -1: Stop loss hit
    - 0: Time barrier / ambiguous
    """
    labels = np.zeros(len(df))

    for i in range(len(df) - n_bars):
        entry_price = df.iloc[i]['Close']
        atr = df.iloc[i]['atr']

        if pd.isna(atr) or atr == 0:
            labels[i] = 0
            continue

        tp_level = entry_price + (atr * tp_mult)
        sl_level = entry_price - (atr * sl_mult)

        # Look ahead n_bars
        future_high = df.iloc[i:i+n_bars]['High'].max()
        future_low = df.iloc[i:i+n_bars]['Low'].min()

        # Label: TP hit first (1), SL hit first (-1), or neither (0)
        if future_high >= tp_level:
            labels[i] = 1
        elif future_low <= sl_level:
            labels[i] = -1
        else:
            labels[i] = 0

    return labels

# ================================================================================
# STEP 4: FILTER FUNCTIONS FOR REGIME-SPECIFIC TRAINING
# ================================================================================

def filter_v3_bearish(df):
    """Filter for V3 bearish specialist training - HYPOTHESIS 2: Strengthen entry filter"""
    # H2: Require ADX > 30 (stronger downtrend) + MACD < 0 OR RSI < 35 (bearish confirmation)
    mask = (
        (df['adx'] > 30) &
        (df['Close'] < df['ema_200']) &
        ((df['macd'] < 0) | (df['rsi'] < 35))
    )
    return df[mask].copy()

def filter_v9v5_bullish(df):
    """Filter for V9v5 bullish specialist training"""
    mask = (
        (df['adx'] > 25) &
        (df['Close'] > df['ema_200']) &
        (df['macd'] > 0) &
        (df['rsi'] < 80) &
        (df['Volume'] > 0.8 * df['vol_ma_24'])
    )
    return df[mask].copy()

def filter_v8_lateral(df):
    """Filter for V8 lateral specialist training"""
    mask = (df['adx'] <= 25)
    return df[mask].copy()

# ================================================================================
# STEP 5: TRAIN MODELS
# ================================================================================

def train_model(model_name, train_data, filter_func, n_splits=N_SPLITS):
    """
    Train XGBoost model with TimeSeriesSplit validation.

    Returns: {model, metrics, feature_importance}
    """
    print(f"\n{'='*80}")
    print(f"TRAINING {model_name}")
    print(f"{'='*80}")

    start_time = time.time()

    # Feature engineering
    print(f"Enginering features...")
    df = engineer_features(train_data)

    # Get all feature columns (exclude OHLCV and metadata)
    feature_cols = [col for col in df.columns if col not in
                    ['timestamp', 'Open', 'High', 'Low', 'Close', 'Volume', 'vol_ma_24']]

    # Triple barrier labeling
    print(f"Generating labels...")
    labels = triple_barrier_labels(df)

    # Filter by regime
    print(f"Filtering by regime...")
    df['label'] = labels
    df_filtered = filter_func(df)

    if len(df_filtered) < 100:
        print(f"  ⚠️  WARNING: Only {len(df_filtered)} samples after filtering!")
        return None

    print(f"  ✓ Regime-filtered: {len(df_filtered)} samples")

    X = df_filtered[feature_cols].fillna(0).values
    y = df_filtered['label'].values

    # Remove label=0 (ambiguous)
    mask = y != 0
    X = X[mask]
    y = y[mask]

    # Adjust labels to 0/1
    y = (y > 0).astype(int)

    print(f"  ✓ Features: {X.shape[1]}")
    print(f"  ✓ Samples: {X.shape[0]} ({(y==1).sum()} positive, {(y==0).sum()} negative)")

    # TimeSeriesSplit validation
    tscv = TimeSeriesSplit(n_splits=n_splits)
    fold_metrics = []
    fold_models = []
    fold_importances = []

    for fold, (train_idx, val_idx) in enumerate(tscv.split(X)):
        print(f"\n  Fold {fold+1}/{n_splits}:")

        X_train, X_val = X[train_idx], X[val_idx]
        y_train, y_val = y[train_idx], y[val_idx]

        # Class weight for imbalance
        scale_pos_weight = (y_train == 0).sum() / ((y_train == 1).sum() + 1)

        # Train
        dtrain = xgb.DMatrix(X_train, label=y_train)
        dval = xgb.DMatrix(X_val, label=y_val)

        params = XGBOOST_PARAMS.copy()
        params['scale_pos_weight'] = scale_pos_weight

        model = xgb.train(
            params,
            dtrain,
            num_boost_round=NUM_BOOST_ROUNDS,
            evals=[(dtrain, 'train'), (dval, 'val')],
            early_stopping_rounds=50,
            verbose_eval=False
        )

        # Evaluate
        pred_train = model.predict(dtrain) > 0.5
        pred_val = model.predict(dval) > 0.5

        train_acc = (pred_train == y_train).mean()
        val_acc = (pred_val == y_val).mean()

        print(f"    Train acc: {train_acc:.4f} | Val acc: {val_acc:.4f}")

        fold_models.append(model)
        fold_metrics.append({
            'fold': fold,
            'train_acc': train_acc,
            'val_acc': val_acc,
            'best_iteration': model.best_iteration
        })
        fold_importances.append(model.get_score(importance_type='gain'))

    # Final model on full training data
    print(f"\n  Training final model on all training data...")
    dtrain_full = xgb.DMatrix(X, label=y)
    scale_pos_weight = (y == 0).sum() / ((y == 1).sum() + 1)
    params = XGBOOST_PARAMS.copy()
    params['scale_pos_weight'] = scale_pos_weight

    final_model = xgb.train(params, dtrain_full, num_boost_round=NUM_BOOST_ROUNDS, verbose_eval=False)

    elapsed = time.time() - start_time
    print(f"\n  ✓ Training complete in {elapsed/60:.1f} minutes")

    return {
        'model': final_model,
        'fold_models': fold_models,
        'metrics': fold_metrics,
        'feature_cols': feature_cols,
        'training_time': elapsed
    }

# ================================================================================
# MAIN EXECUTION
# ================================================================================

print("\nSTEP 2: Feature Engineering on Training Set...")
print("-" * 80)

train_with_features = engineer_features(train_df)
print(f"  ✓ Engineered features: {len([c for c in train_with_features.columns if 'Close' not in c])} indicators")
print()

# Train V5, V9v5, V8
results = {}

print("\nSTEP 3: Training Models...")
print("-" * 80)

# V3 - Bearish
print("\nTraining V3 (Bearish SHORT)...")
v3_result = train_model('V3_BEARISH', train_df, filter_v3_bearish)
if v3_result:
    results['V3_Bearish'] = v3_result
    print(f"✓ V3 trained successfully")

# V9v5 - Bullish
print("\n\nTraining V9v5 (Bullish LONG)...")
v9v5_result = train_model('V9v5_BULLISH', train_df, filter_v9v5_bullish)
if v9v5_result:
    results['V9v5_Bullish'] = v9v5_result
    print(f"✓ V9v5 trained successfully")

# V8 - Lateral
print("\n\nTraining V8 (Lateral LONG)...")
v8_result = train_model('V8_LATERAL', train_df, filter_v8_lateral)
if v8_result:
    results['V8_Lateral'] = v8_result
    print(f"✓ V8 trained successfully")

# ================================================================================
# SAVE RESULTS
# ================================================================================

print(f"\n{'='*80}")
print("SAVING MODELS AND RESULTS")
print(f"{'='*80}")

import os
os.makedirs(OUTPUT_DIR, exist_ok=True)

for model_name, result in results.items():
    # Save model
    model_path = f"{OUTPUT_DIR}{model_name}_model.pkl"
    with open(model_path, 'wb') as f:
        pickle.dump(result['model'], f)
    print(f"  ✓ Saved {model_name} model to {model_path}")

    # Save metrics
    metrics_path = f"{OUTPUT_DIR}{model_name}_metrics.json"
    metrics_summary = {
        'model': model_name,
        'training_time': result['training_time'],
        'num_features': len(result['feature_cols']),
        'fold_metrics': result['metrics']
    }
    with open(metrics_path, 'w') as f:
        json.dump(metrics_summary, f, indent=2)
    print(f"  ✓ Saved {model_name} metrics to {metrics_path}")

# Summary
print(f"\n{'='*80}")
print("TRAINING SUMMARY")
print(f"{'='*80}")
print(f"Total time: {sum(r['training_time'] for r in results.values())/3600:.1f} hours")
print(f"Models trained: {len(results)}")
print(f"Output directory: {OUTPUT_DIR}")
print(f"Completion time: {datetime.now()}")
print(f"{'='*80}\n")


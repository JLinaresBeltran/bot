"""
Download 3 years of 1H ETH/USDT:USDT Binance Futures OHLCV data

Output: eth_futures_1h_3years.csv
Location: /data/eth_futures_1h_3years.csv

Modified from download_binance_1h_data.py to:
- Extend date range to 3 years (1095 days)
- Simplify to ONLY OHLCV (no funding rate, no open interest)
- Optimized for Fase 18 analysis
"""

import ccxt
import pandas as pd
import time
from datetime import datetime, timedelta

# ==========================
# Configuration
# ==========================
SYMBOL = 'ETH/USDT:USDT'  # Binance Perpetual Futures
TIMEFRAME = '1h'
OUTPUT_FILE = '/Users/jhonathan/scalpingBot/data/eth_futures_1h_3years.csv'

# Date range: 3 years
END_DATE = datetime.now()
START_DATE = END_DATE - timedelta(days=1095)  # 3 years

# CCXT exchange
exchange = ccxt.binance({
    'enableRateLimit': True,
    'rateLimit': 200,
    'options': {'defaultType': 'future'}
})

print("=" * 80)
print("Download 3 Years of 1H ETH/USDT Futures OHLCV Data")
print("=" * 80)
print(f"Symbol: {SYMBOL}")
print(f"Timeframe: {TIMEFRAME}")
print(f"Range: {START_DATE.date()} to {END_DATE.date()}")
print(f"Output: {OUTPUT_FILE}\n")

# ==========================
# Download OHLCV
# ==========================
def download_ohlcv_3years():
    """Download 3 years of 1H OHLCV candles"""
    print("[STEP 1] Downloading 3 years of OHLCV (1H)...")
    print(f"  Start: {START_DATE.strftime('%Y-%m-%d %H:%M')}")
    print(f"  End:   {END_DATE.strftime('%Y-%m-%d %H:%M')}\n")

    since = int(START_DATE.timestamp() * 1000)
    end_ts = int(END_DATE.timestamp() * 1000)
    all_candles = []
    errors = 0
    max_errors = 5

    while since < end_ts:
        try:
            candles = exchange.fetch_ohlcv(SYMBOL, TIMEFRAME, since=since, limit=1000)

            if not candles:
                print("  No more candles available")
                break

            all_candles.extend(candles)
            since = candles[-1][0] + 1  # Next timestamp

            # Progress
            current_date = datetime.fromtimestamp(candles[-1][0] / 1000)
            remaining_days = (end_ts - candles[-1][0]) / (1000 * 60 * 60 * 24)
            print(f"  ✓ Fetched {len(all_candles):6d} candles | Up to {current_date.strftime('%Y-%m-%d %H:%M')} | ~{remaining_days:.0f} days remaining")

            time.sleep(0.1)  # Rate limiting
            errors = 0  # Reset error counter on success

        except ccxt.RateLimitExceeded:
            print(f"  ⚠️  Rate limit exceeded, waiting 15s...")
            time.sleep(15)
        except Exception as e:
            errors += 1
            print(f"  ⚠️  Error (#{errors}): {str(e)[:60]}")
            if errors > max_errors:
                print(f"  ❌ Max errors reached, stopping")
                break
            time.sleep(5)

    # Convert to DataFrame
    df = pd.DataFrame(all_candles, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    df = df.drop_duplicates(subset=['timestamp']).reset_index(drop=True)
    df = df.sort_values('timestamp').reset_index(drop=True)

    print(f"\n  ✅ Downloaded {len(df)} OHLCV candles")
    print(f"     Date range: {df['timestamp'].min()} to {df['timestamp'].max()}")
    print(f"     Duration: {(df['timestamp'].max() - df['timestamp'].min()).days} days\n")

    return df

# ==========================
# Main Execution
# ==========================
def main():
    """Main download pipeline"""
    try:
        # Download OHLCV
        df = download_ohlcv_3years()

        # Save to CSV
        print("[STEP 2] Saving data to CSV...")
        df.to_csv(OUTPUT_FILE, index=False)

        print(f"\n" + "=" * 80)
        print(f"✅ Download Complete!")
        print("=" * 80)
        print(f"Output file: {OUTPUT_FILE}")
        print(f"Total candles: {len(df):,}")
        print(f"Date range: {df['timestamp'].min()} to {df['timestamp'].max()}")
        print(f"Columns: {list(df.columns)}")
        print(f"File size: {df.memory_usage(deep=True).sum() / 1024 / 1024:.2f} MB")
        print(f"\nFirst 5 rows:")
        print(df.head())
        print(f"\nLast 5 rows:")
        print(df.tail())
        print(f"\nData info:")
        print(df.info())
        print(f"\nStatistics:")
        print(df[['open', 'high', 'low', 'close', 'volume']].describe())

    except KeyboardInterrupt:
        print("\n\n⚠️  Download interrupted by user (Ctrl+C)")
    except Exception as e:
        print(f"\n\n❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    main()

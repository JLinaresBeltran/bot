#!/usr/bin/env python3
"""
Download 1H Binance Futures data: OHLCV + Funding Rate + Open Interest
=======================================================================

This script downloads:
1. OHLCV candles (1H) for ETH/USDT:USDT perpetual
2. Funding Rate history (aligned to 1H with ffill)
3. Open Interest history (resampled to 1H)

Output: eth_futures_1h_master_dataset.csv
Columns: timestamp, open, high, low, close, volume, funding_rate, open_interest
"""

import ccxt
import pandas as pd
import time
from datetime import datetime, timedelta
import requests
import json

# ==========================
# Configuration
# ==========================
SYMBOL = 'ETH/USDT:USDT'  # Binance Perpetual Futures
TIMEFRAME = '1h'
OUTPUT_FILE = 'eth_futures_1h_master_dataset.csv'

# Date range: Maximum available history (adjust as needed)
END_DATE = datetime.now()
START_DATE = END_DATE - timedelta(days=730)  # ~2 years of 1H data

# CCXT exchange
exchange = ccxt.binance({
    'enableRateLimit': True,
    'options': {'defaultType': 'future'}
})

print(f"=== Binance 1H Data Downloader ===")
print(f"Symbol: {SYMBOL}")
print(f"Timeframe: {TIMEFRAME}")
print(f"Range: {START_DATE.date()} to {END_DATE.date()}")
print(f"Output: {OUTPUT_FILE}\n")


# ==========================
# Step 1: Download OHLCV (1H)
# ==========================
def download_ohlcv():
    """Download 1H OHLCV candles"""
    print("[1/3] Downloading OHLCV (1H)...")

    since = int(START_DATE.timestamp() * 1000)
    end_ts = int(END_DATE.timestamp() * 1000)
    all_candles = []

    while since < end_ts:
        try:
            candles = exchange.fetch_ohlcv(SYMBOL, TIMEFRAME, since=since, limit=1000)

            if not candles:
                break

            all_candles.extend(candles)
            since = candles[-1][0] + 1  # Next timestamp

            # Progress
            current_date = datetime.fromtimestamp(candles[-1][0] / 1000)
            print(f"  Fetched up to {current_date.strftime('%Y-%m-%d %H:%M')} | Total: {len(all_candles)} candles")

            time.sleep(0.1)  # Rate limiting

        except ccxt.RateLimitExceeded:
            print("  Rate limit hit, waiting 10s...")
            time.sleep(10)
        except Exception as e:
            print(f"  Error: {e}. Retrying in 5s...")
            time.sleep(5)

    # Convert to DataFrame
    df = pd.DataFrame(all_candles, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    df.set_index('timestamp', inplace=True)

    print(f"  ✓ Downloaded {len(df)} OHLCV candles\n")
    return df


# ==========================
# Step 2: Download Funding Rate
# ==========================
def download_funding_rate(ohlcv_index):
    """Download Funding Rate and align to 1H candles"""
    print("[2/3] Downloading Funding Rate...")

    since = int(START_DATE.timestamp() * 1000)
    end_ts = int(END_DATE.timestamp() * 1000)
    all_funding = []

    while since < end_ts:
        try:
            funding_history = exchange.fetch_funding_rate_history(
                symbol=SYMBOL,
                since=since,
                limit=1000
            )

            if not funding_history:
                break

            all_funding.extend(funding_history)
            since = funding_history[-1]['timestamp'] + 1

            # Progress
            current_date = datetime.fromtimestamp(funding_history[-1]['timestamp'] / 1000)
            print(f"  Fetched up to {current_date.strftime('%Y-%m-%d %H:%M')} | Total: {len(all_funding)} records")

            time.sleep(0.1)

        except ccxt.RateLimitExceeded:
            print("  Rate limit hit, waiting 10s...")
            time.sleep(10)
        except Exception as e:
            print(f"  Error: {e}. Retrying in 5s...")
            time.sleep(5)

    # Convert to DataFrame
    df_funding = pd.DataFrame(all_funding)
    df_funding['timestamp'] = pd.to_datetime(df_funding['timestamp'], unit='ms')
    df_funding.set_index('timestamp', inplace=True)
    df_funding = df_funding[['fundingRate']]  # Keep only the rate

    # Align to OHLCV index using forward fill
    df_funding = df_funding.reindex(ohlcv_index, method='ffill')
    df_funding.rename(columns={'fundingRate': 'funding_rate'}, inplace=True)

    print(f"  ✓ Downloaded {len(all_funding)} funding records, aligned to {len(df_funding)} 1H candles\n")
    return df_funding


# ==========================
# Step 3: Download Open Interest
# ==========================
def download_open_interest(ohlcv_index):
    """Download Open Interest using Binance API with direct parameters"""
    print("[3/3] Downloading Open Interest (via Direct Binance API)...")

    try:
        # Use Binance's openInterestHist endpoint with pagination
        # Binance API: GET /futures/data/openInterestHist
        symbol = "ETHUSDT"
        period = "1h"

        all_oi_data = []

        # Fetch most recent OI data first (without time constraints)
        # Then work backwards in smaller chunks
        print("  Fetching recent OI data (no time constraint)...")

        try:
            response = requests.get(
                "https://fapi.binance.com/futures/data/openInterestHist",
                params={'symbol': symbol, 'period': period, 'limit': 500},
                timeout=10
            )
            response.raise_for_status()
            recent_oi = response.json()

            if recent_oi:
                all_oi_data.extend(recent_oi)
                oldest_timestamp = recent_oi[0]['timestamp']
                newest_timestamp = recent_oi[-1]['timestamp']

                oldest_date = datetime.fromtimestamp(oldest_timestamp / 1000)
                newest_date = datetime.fromtimestamp(newest_timestamp / 1000)
                print(f"  Got {len(recent_oi)} records from {oldest_date.strftime('%Y-%m-%d %H:%M')} to {newest_date.strftime('%Y-%m-%d %H:%M')}")

                # Try to fetch earlier data by querying 7-day windows before oldest_timestamp
                for window_num in range(1, 10):  # Try up to 10 windows of 7 days each
                    try:
                        window_end = oldest_timestamp
                        window_start = oldest_timestamp - (7 * 24 * 60 * 60 * 1000)  # 7 days before

                        response_window = requests.get(
                            "https://fapi.binance.com/futures/data/openInterestHist",
                            params={
                                'symbol': symbol,
                                'period': period,
                                'limit': 500,
                                'startTime': int(window_start),
                                'endTime': int(window_end)
                            },
                            timeout=10
                        )
                        response_window.raise_for_status()
                        window_data = response_window.json()

                        if not window_data or len(window_data) == 0:
                            print(f"  Window {window_num}: No data available before {datetime.fromtimestamp(window_end/1000).strftime('%Y-%m-%d')}")
                            break

                        all_oi_data.extend(window_data)
                        oldest_timestamp = window_data[0]['timestamp']
                        oldest_date = datetime.fromtimestamp(oldest_timestamp / 1000)
                        print(f"  Window {window_num}: Fetched back to {oldest_date.strftime('%Y-%m-%d %H:%M')} | Total: {len(all_oi_data)} records")

                        time.sleep(0.2)

                    except requests.exceptions.HTTPError as e:
                        if e.response.status_code == 400:
                            print(f"  Window {window_num}: Bad request (likely hit earliest data limit)")
                            break
                        else:
                            raise
                    except Exception as e:
                        print(f"  Window {window_num}: Error - {str(e)[:60]}, stopping window search")
                        break

        except Exception as e:
            print(f"  Error fetching OI data: {str(e)[:80]}")
            pass

        if all_oi_data and len(all_oi_data) > 0:
            # Convert to DataFrame and sort by timestamp
            df_oi = pd.DataFrame(all_oi_data)
            df_oi = df_oi.drop_duplicates(subset=['timestamp']).sort_values('timestamp')

            df_oi['timestamp'] = pd.to_datetime(df_oi['timestamp'], unit='ms')
            df_oi.set_index('timestamp', inplace=True)

            # Use sumOpenInterestValue (USDT value)
            if 'sumOpenInterestValue' in df_oi.columns:
                df_oi = df_oi[['sumOpenInterestValue']].rename(columns={'sumOpenInterestValue': 'open_interest'})
            else:
                # Fallback
                numeric_cols = df_oi.select_dtypes(include=['float64', 'int64']).columns.tolist()
                if numeric_cols:
                    df_oi = df_oi[[numeric_cols[0]]].rename(columns={numeric_cols[0]: 'open_interest'})

            # Align to OHLCV index
            df_oi = df_oi.reindex(ohlcv_index)

            # Convert to numeric
            df_oi['open_interest'] = pd.to_numeric(df_oi['open_interest'], errors='coerce')

            # CRITICAL: Binance only provides ~3-4 weeks of OI history
            # We use FORWARD FILL ONLY to avoid lookahead bias
            # This means: older data (before OI history starts) will remain NaN
            # Only use forward fill within the available OI window
            df_oi['open_interest'] = df_oi['open_interest'].ffill()

            missing_count = df_oi['open_interest'].isna().sum()
            filled_count = len(df_oi) - missing_count
            coverage_pct = (filled_count / len(df_oi)) * 100

            print(f"  ✓ Downloaded {len(all_oi_data)} unique OI records (recent ~{len(all_oi_data)//24:.0f} days)")
            print(f"  Aligned to {len(df_oi)} 1H slots:")
            print(f"    - {filled_count:,} candles with OI data ({coverage_pct:.1f}%)")
            print(f"    - {missing_count:,} candles without OI (before Binance history starts)")
            print(f"  Note: Only forward-fill used to prevent lookahead bias\n")

            return df_oi

    except Exception as e:
        print(f"  API method failed: {e}\n")
        pass

    # Fallback: Use NaN placeholder
    print("  WARNING: Could not download Open Interest data")
    print("  Using placeholder (NaN values)\n")

    df_oi = pd.DataFrame(index=ohlcv_index)
    df_oi['open_interest'] = float('nan')
    return df_oi


# ==========================
# Main Execution
# ==========================
def main():
    """Main download pipeline"""

    # Step 1: OHLCV
    df_ohlcv = download_ohlcv()

    # Step 2: Funding Rate
    df_funding = download_funding_rate(df_ohlcv.index)

    # Step 3: Open Interest
    df_oi = download_open_interest(df_ohlcv.index)

    # Combine all data
    print("[Final] Merging datasets...")
    df_master = df_ohlcv.copy()
    df_master['funding_rate'] = df_funding['funding_rate']
    df_master['open_interest'] = pd.to_numeric(df_oi['open_interest'], errors='coerce')

    # Reset index to save timestamp as column
    df_master.reset_index(inplace=True)
    df_master['timestamp'] = df_master['timestamp'].astype('int64') // 10**6  # Convert to milliseconds

    # Save to CSV
    df_master.to_csv(OUTPUT_FILE, index=False)

    print(f"\n{'='*60}")
    print(f"✓ Download Complete!")
    print(f"{'='*60}")
    print(f"Output file: {OUTPUT_FILE}")
    print(f"Total candles: {len(df_master)}")
    print(f"Date range: {pd.to_datetime(df_master['timestamp'].min(), unit='ms')} to {pd.to_datetime(df_master['timestamp'].max(), unit='ms')}")
    print(f"Columns: {list(df_master.columns)}")
    print(f"\nFirst 5 rows:")
    print(df_master.head())
    print(f"\nData info:")
    print(df_master.info())
    print(f"\nMissing values:")
    print(df_master.isnull().sum())


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n[!] Download interrupted by user (Ctrl+C)")
    except Exception as e:
        print(f"\n\n[ERROR] Unexpected error: {e}")
        import traceback
        traceback.print_exc()

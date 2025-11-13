#!/usr/bin/env python3
"""
Download 5 years of ETH/USDT 1-hour data from Binance Futures
Target: November 2020 to November 2025 (5 years)
"""

import ccxt
import pandas as pd
import time
from datetime import datetime, timedelta
import os

print("=" * 80)
print("ETH/USDT 1H DATA DOWNLOAD - 5 YEARS (Nov 2020 - Nov 2025)")
print("=" * 80)
print()

# Initialize Binance Futures exchange
exchange = ccxt.binance({
    'enableRateLimit': True,
    'options': {
        'defaultType': 'future',
        'fetchOHLCV': {
            'type': 'linear',
        }
    }
})

symbol = 'ETH/USDT:USDT'
timeframe = '1h'

# Calculate date range: 5 years back from now
end_date = datetime.now()
start_date = end_date - timedelta(days=365*5)

print(f"Downloading: {symbol} {timeframe}")
print(f"Period: {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}")
print(f"Duration: 5 years (~43,800 hours)")
print()

# Fetch OHLCV data
all_candles = []
current_date = start_date
batch_count = 0

try:
    while current_date < end_date:
        batch_count += 1
        since = int(current_date.timestamp() * 1000)
        
        print(f"Batch {batch_count}: Fetching from {current_date.strftime('%Y-%m-%d %H:%M')}...", end='', flush=True)
        
        try:
            candles = exchange.fetch_ohlcv(symbol, timeframe, since=since, limit=1000)
            
            if not candles:
                print(" No data")
                break
            
            all_candles.extend(candles)
            
            # Move to next batch (1000 hours = ~41.67 days)
            last_candle_time = datetime.fromtimestamp(candles[-1][0] / 1000)
            current_date = last_candle_time + timedelta(hours=1)
            
            print(f" {len(candles)} candles (total: {len(all_candles)})")
            
            # Rate limiting
            time.sleep(0.1)
            
        except ccxt.RateLimitExceeded:
            print(" Rate limited, waiting 10s...")
            time.sleep(10)
            continue
        except Exception as e:
            print(f" Error: {e}")
            time.sleep(5)
            continue

    print()
    print(f"✓ Total candles downloaded: {len(all_candles)}")
    
    # Convert to DataFrame
    df = pd.DataFrame(
        all_candles,
        columns=['timestamp', 'open', 'high', 'low', 'close', 'volume']
    )
    
    # Convert timestamp from milliseconds to datetime
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    
    # Sort by timestamp
    df = df.sort_values('timestamp').reset_index(drop=True)
    
    print(f"Date range: {df['timestamp'].min()} to {df['timestamp'].max()}")
    print(f"Duration: {(df['timestamp'].max() - df['timestamp'].min()).days} days")
    
    # Save to CSV
    output_file = '/Users/jhonathan/scalpingBot/data/eth_futures_1h_5years.csv'
    df.to_csv(output_file, index=False)
    print(f"\n✓ Saved to {output_file}")
    print(f"  File size: {os.path.getsize(output_file) / 1024 / 1024:.1f} MB")
    
except KeyboardInterrupt:
    print("\n\nDownload interrupted by user")
except Exception as e:
    print(f"\n\nError: {e}")

print("\n" + "=" * 80)
print("Download complete!")
print("=" * 80)

#!/usr/bin/env python3
import sys
import os
import argparse
from pathlib import Path

# Add src directory to path
sys.path.append(str(Path(__file__).parent.parent / 'src'))

from engine import TradingEngine

def main():
    parser = argparse.ArgumentParser(description='Run backtest for trading strategy')
    parser.add_argument('--config', type=str, default='configs/default.yaml', 
                        help='Path to configuration file')
    parser.add_argument('--data', type=str, 
                        help='Path to OHLCV data file (overrides config)')
    
    args = parser.parse_args()
    
    # Initialize trading engine
    engine = TradingEngine(args.config)
    
    # Override data path if provided
    if args.data:
        engine.config['data']['path'] = args.data
    
    # Run backtest
    success = engine.run_backtest()
    
    if success:
        print("Backtest completed successfully")
    else:
        print("Backtest failed")
        sys.exit(1)

if __name__ == '__main__':
    main()
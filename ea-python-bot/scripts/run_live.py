#!/usr/bin/env python3
import sys
import os
import argparse
from pathlib import Path

# Add src directory to path
sys.path.append(str(Path(__file__).parent.parent / 'src'))

from engine import TradingEngine

def main():
    parser = argparse.ArgumentParser(description='Run live trading')
    parser.add_argument('--config', type=str, default='configs/default.yaml', 
                        help='Path to configuration file')
    parser.add_argument('--broker', type=str, choices=['ccxt', 'mt5'], 
                        help='Broker type (overrides config)')
    
    args = parser.parse_args()
    
    # Initialize trading engine
    engine = TradingEngine(args.config)
    
    # Override broker type if provided
    if args.broker:
        engine.config['broker']['type'] = args.broker
    
    # Run live trading
    success = engine.run_live()
    
    if success:
        print("Live trading completed")
    else:
        print("Live trading failed")
        sys.exit(1)

if __name__ == '__main__':
    main()
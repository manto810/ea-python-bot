#!/usr/bin/env python3
import sys
import os
import argparse
from pathlib import Path

# Add src directory to path
sys.path.append(str(Path(__file__).parent.parent / 'src'))

from engine import TradingEngine

def main():
    parser = argparse.ArgumentParser(description='Run paper trading')
    parser.add_argument('--config', type=str, default='configs/default.yaml', 
                        help='Path to configuration file')
    
    args = parser.parse_args()
    
    # Initialize trading engine
    engine = TradingEngine(args.config)
    
    # Set broker type to mock for paper trading
    engine.config['broker']['type'] = 'mock'
    
    # Run paper trading
    success = engine.run_paper()
    
    if success:
        print("Paper trading completed")
    else:
        print("Paper trading failed")
        sys.exit(1)

if __name__ == '__main__':
    main()
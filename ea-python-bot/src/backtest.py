import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import os
from datetime import datetime
from .strategies.trend import TrendStrategy
from .strategies.meanrev import MeanReversionStrategy
from .adapters.mock_adapter import MockAdapter
from .risk import RiskManager
from .reporting import Reporting

class Backtester:
    def __init__(self, config):
        self.config = config
        self.data = None
        self.results = None
        
    def load_data(self, file_path=None):
        """Load OHLCV data from CSV or use mock data"""
        if file_path is None:
            file_path = self.config['data']['path']
        
        try:
            self.data = pd.read_csv(file_path, parse_dates=['timestamp'], index_col='timestamp')
            return True
        except Exception as e:
            print(f"Error loading data: {e}")
            return False
    
    def run(self):
        """Run the backtest"""
        if self.data is None or self.data.empty:
            print("No data available for backtesting")
            return False
        
        # Initialize components
        risk_manager = RiskManager(self.config)
        mock_adapter = MockAdapter(self.config, self.data)
        trend_strategy = TrendStrategy(self.config)
        mean_rev_strategy = MeanReversionStrategy(self.config) if self.config['strategy']['mean_rev']['enabled'] else None
        
        # Generate signals
        trend_data = trend_strategy.generate_signals(self.data)
        
        if mean_rev_strategy:
            mean_rev_data = mean_rev_strategy.generate_signals(self.data)
            # Combine signals (prioritize trend signals)
            combined_data = trend_data.copy()
            # Use mean rev signals only where trend has no signal
            mask = (combined_data['signal'] == 0) & (mean_rev_data['signal'] != 0)
            combined_data.loc[mask, 'signal'] = mean_rev_data.loc[mask, 'signal']
            combined_data.loc[mask, 'stop_loss'] = mean_rev_data.loc[mask, 'stop_loss']
            combined_data.loc[mask, 'take_profit'] = mean_rev_data.loc[mask, 'take_profit']
        else:
            combined_data = trend_data
        
        # Run backtest
        equity_curve = [risk_manager.equity]
        dates = [combined_data.index[0]]
        
        for i in range(1, len(combined_data)):
            # Update adapter to current time
            mock_adapter.current_index = i
            
            # Check for new signals
            current_row = combined_data.iloc[i]
            prev_row = combined_data.iloc[i-1]
            
            # Process new signal
            if current_row['signal'] != 0 and prev_row['signal'] == 0:
                # Check if we can open a position
                strategy = "trend" if current_row['signal'] == trend_data.iloc[i]['signal'] else "mean_rev"
                can_open, reason = risk_manager.can_open_position(strategy)
                
                if can_open:
                    # Calculate position size
                    entry_price = current_row['close']
                    stop_loss = current_row['stop_loss']
                    position_size = risk_manager.calculate_position_size(entry_price, stop_loss)
                    
                    if position_size > 0:
                        # Determine order type and side
                        side = 'buy' if current_row['signal'] == 1 else 'sell'
                        
                        # Place order
                        params = {
                            'take_profit': current_row['take_profit'],
                            'strategy': strategy
                        }
                        
                        order = mock_adapter.place_order(
                            symbol=self.config['trading']['instrument'],
                            order_type='market',
                            side=side,
                            amount=position_size,
                            params=params
                        )
                        
                        if order:
                            # Add position to risk manager
                            position = {
                                'id': len(risk_manager.open_positions) + 1,
                                'type': 'long' if side == 'buy' else 'short',
                                'strategy': strategy,
                                'entry_time': combined_data.index[i],
                                'entry_price': entry_price,
                                'size': position_size,
                                'stop_loss': stop_loss,
                                'take_profit': current_row['take_profit']
                            }
                            risk_manager.add_position(position)
            
            # Advance time and check for exits
            mock_adapter.advance_time()
            
            # Update equity
            balance = mock_adapter.get_balance()
            if balance:
                risk_manager.update_equity(balance['total'])
            
            equity_curve.append(risk_manager.equity)
            dates.append(combined_data.index[i])
        
        # Create results
        self.results = {
            'equity_curve': pd.Series(equity_curve, index=dates),
            'trades': mock_adapter.trades,
            'risk_metrics': risk_manager.get_risk_metrics()
        }
        
        return True
    
    def generate_report(self, output_dir='reports'):
        """Generate a report with plots and statistics"""
        if self.results is None:
            print("No backtest results available")
            return False
        
        # Create output directory if it doesn't exist
        os.makedirs(output_dir, exist_ok=True)
        
        # Generate report
        reporting = Reporting(self.config)
        report_path = reporting.generate_backtest_report(self.results, output_dir)
        
        return report_path
import pandas as pd
import numpy as np
import time
import yaml
import os
from datetime import datetime, timedelta
from .strategies.trend import TrendStrategy
from .strategies.meanrev import MeanReversionStrategy
from .risk import RiskManager
from .adapters.ccxt_adapter import CCXTAdapter
from .adapters.mt5_adapter import MT5Adapter
from .adapters.mock_adapter import MockAdapter
from .backtest import Backtester
from .reporting import Reporting
from .utils import setup_logging, send_notification

class TradingEngine:
    def __init__(self, config_path):
        # Load configuration
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        # Setup logging
        self.logger = setup_logging(self.config)
        
        # Initialize components
        self.risk_manager = RiskManager(self.config)
        self.trend_strategy = TrendStrategy(self.config)
        self.mean_rev_strategy = MeanReversionStrategy(self.config) if self.config['strategy']['mean_rev']['enabled'] else None
        
        # Initialize broker adapter
        self.broker = self._initialize_broker()
        
        # Initialize reporting
        self.reporting = Reporting(self.config)
        
        # State variables
        self.running = False
        self.last_signal_time = None
        self.positions = []
        self.equity_history = []
        
    def _initialize_broker(self):
        """Initialize the appropriate broker adapter based on configuration"""
        broker_type = self.config['broker']['type']
        
        if broker_type == 'mock':
            return MockAdapter(self.config)
        elif broker_type == 'ccxt':
            return CCXTAdapter(self.config)
        elif broker_type == 'mt5':
            return MT5Adapter(self.config)
        else:
            raise ValueError(f"Unsupported broker type: {broker_type}")
    
    def connect(self):
        """Connect to the broker"""
        if self.broker.connect():
            self.logger.info("Connected to broker")
            return True
        else:
            self.logger.error("Failed to connect to broker")
            return False
    
    def disconnect(self):
        """Disconnect from the broker"""
        self.broker.disconnect()
        self.logger.info("Disconnected from broker")
    
    def fetch_data(self):
        """Fetch market data"""
        try:
            symbol = self.config['trading']['instrument']
            timeframe = self.config['trading']['timeframe']
            limit = 500  # Fetch last 500 candles
            
            data = self.broker.fetch_ohlcv(symbol, timeframe, limit=limit)
            return data
        except Exception as e:
            self.logger.error(f"Error fetching data: {e}")
            return None
    
    def analyze_market(self):
        """Analyze market and generate signals"""
        data = self.fetch_data()
        if data is None or data.empty:
            return None, None
        
        # Generate trend signals
        trend_data = self.trend_strategy.generate_signals(data)
        
        # Generate mean reversion signals if enabled
        mean_rev_data = None
        if self.mean_rev_strategy:
            mean_rev_data = self.mean_rev_strategy.generate_signals(data)
        
        return trend_data, mean_rev_data
    
    def check_positions(self):
        """Check open positions and manage exits"""
        try:
            positions = self.broker.get_open_positions()
            current_time = datetime.now()
            
            for pos in positions:
                # Get current price
                symbol = pos['symbol']
                current_price = self._get_current_price(symbol)
                
                if current_price is None:
                    continue
                
                # Check if position should be closed
                should_close = False
                close_reason = "manual"
                
                # Check stop loss
                if 'stop_loss' in pos and pos['stop_loss'] is not None:
                    if (pos['type'] == 'long' and current_price <= pos['stop_loss']) or \
                       (pos['type'] == 'short' and current_price >= pos['stop_loss']):
                        should_close = True
                        close_reason = "stop_loss"
                
                # Check take profit
                if 'take_profit' in pos and pos['take_profit'] is not None:
                    if (pos['type'] == 'long' and current_price >= pos['take_profit']) or \
                       (pos['type'] == 'short' and current_price <= pos['take_profit']):
                        should_close = True
                        close_reason = "take_profit"
                
                # Close position if needed
                if should_close:
                    self._close_position(pos, current_price, close_reason)
            
            return positions
        except Exception as e:
            self.logger.error(f"Error checking positions: {e}")
            return []
    
    def _get_current_price(self, symbol):
        """Get current price for a symbol"""
        try:
            # Fetch latest OHLCV data
            data = self.broker.fetch_ohlcv(symbol, self.config['trading']['timeframe'], limit=1)
            if data is not None and not data.empty:
                return data.iloc[-1]['close']
            return None
        except Exception as e:
            self.logger.error(f"Error getting current price for {symbol}: {e}")
            return None
    
    def _close_position(self, position, exit_price, reason):
        """Close a position"""
        try:
            symbol = position['symbol']
            position_type = position['type']
            amount = position['amount']
            
            # Determine order side
            side = 'sell' if position_type == 'long' else 'buy'
            
            # Place order
            order = self.broker.place_order(
                symbol=symbol,
                order_type='market',
                side=side,
                amount=amount
            )
            
            if order:
                # Update risk manager
                trade = self.risk_manager.close_position(
                    position['id'],
                    exit_price,
                    datetime.now()
                )
                
                if trade:
                    self.logger.info(f"Closed position {position['id']} at {exit_price}, P&L: {trade['pnl']:.2f}")
                    
                    # Send notification if enabled
                    if self.config['monitoring']['telegram']['enabled']:
                        message = f"Position {position['id']} closed\n"
                        message += f"Symbol: {symbol}\n"
                        message += f"Type: {position_type}\n"
                        message += f"Exit Price: {exit_price}\n"
                        message += f"P&L: {trade['pnl']:.2f}\n"
                        message += f"Reason: {reason}"
                        send_notification(self.config, message)
                
                return True
            else:
                self.logger.error(f"Failed to close position {position['id']}")
                return False
        except Exception as e:
            self.logger.error(f"Error closing position {position['id']}: {e}")
            return False
    
    def execute_signals(self, trend_data, mean_rev_data):
        """Execute trading signals"""
        if trend_data is None or trend_data.empty:
            return
        
        # Get the latest data point
        latest_trend = trend_data.iloc[-1]
        
        # Check for new trend signal
        if latest_trend['signal'] != 0:
            # Check if we can open a position
            can_open, reason = self.risk_manager.can_open_position("trend")
            
            if can_open:
                # Calculate position size
                entry_price = latest_trend['close']
                stop_loss = latest_trend['stop_loss']
                position_size = self.risk_manager.calculate_position_size(entry_price, stop_loss)
                
                if position_size > 0:
                    # Determine order type and side
                    side = 'buy' if latest_trend['signal'] == 1 else 'sell'
                    
                    # Place order
                    params = {
                        'take_profit': latest_trend['take_profit'],
                        'strategy': 'trend'
                    }
                    
                    order = self.broker.place_order(
                        symbol=self.config['trading']['instrument'],
                        order_type='market',
                        side=side,
                        amount=position_size,
                        params=params
                    )
                    
                    if order:
                        # Add position to risk manager
                        position = {
                            'id': len(self.risk_manager.open_positions) + 1,
                            'type': 'long' if side == 'buy' else 'short',
                            'strategy': 'trend',
                            'entry_time': datetime.now(),
                            'entry_price': entry_price,
                            'size': position_size,
                            'stop_loss': stop_loss,
                            'take_profit': latest_trend['take_profit']
                        }
                        self.risk_manager.add_position(position)
                        
                        self.logger.info(f"Opened trend position {position['id']} at {entry_price}")
                        
                        # Send notification if enabled
                        if self.config['monitoring']['telegram']['enabled']:
                            message = f"New trend position opened\n"
                            message += f"Symbol: {self.config['trading']['instrument']}\n"
                            message += f"Type: {position['type']}\n"
                            message += f"Entry Price: {entry_price}\n"
                            message += f"Position Size: {position_size}\n"
                            message += f"Stop Loss: {stop_loss}\n"
                            message += f"Take Profit: {latest_trend['take_profit']}"
                            send_notification(self.config, message)
        
        # Check for mean reversion signals if enabled
        if self.mean_rev_strategy and mean_rev_data is not None and not mean_rev_data.empty:
            latest_mean_rev = mean_rev_data.iloc[-1]
            
            # Only execute mean rev signal if no trend signal
            if latest_mean_rev['signal'] != 0 and latest_trend['signal'] == 0:
                # Check if we can open a position
                can_open, reason = self.risk_manager.can_open_position("mean_rev")
                
                if can_open:
                    # Calculate position size
                    entry_price = latest_mean_rev['close']
                    stop_loss = latest_mean_rev['stop_loss']
                    position_size = self.risk_manager.calculate_position_size(entry_price, stop_loss)
                    
                    if position_size > 0:
                        # Determine order type and side
                        side = 'buy' if latest_mean_rev['signal'] == 1 else 'sell'
                        
                        # Place order
                        params = {
                            'take_profit': latest_mean_rev['take_profit'],
                            'strategy': 'mean_rev'
                        }
                        
                        order = self.broker.place_order(
                            symbol=self.config['trading']['instrument'],
                            order_type='market',
                            side=side,
                            amount=position_size,
                            params=params
                        )
                        
                        if order:
                            # Add position to risk manager
                            position = {
                                'id': len(self.risk_manager.open_positions) + 1,
                                'type': 'long' if side == 'buy' else 'short',
                                'strategy': 'mean_rev',
                                'entry_time': datetime.now(),
                                'entry_price': entry_price,
                                'size': position_size,
                                'stop_loss': stop_loss,
                                'take_profit': latest_mean_rev['take_profit']
                            }
                            self.risk_manager.add_position(position)
                            
                            self.logger.info(f"Opened mean reversion position {position['id']} at {entry_price}")
                            
                            # Send notification if enabled
                            if self.config['monitoring']['telegram']['enabled']:
                                message = f"New mean reversion position opened\n"
                                message += f"Symbol: {self.config['trading']['instrument']}\n"
                                message += f"Type: {position['type']}\n"
                                message += f"Entry Price: {entry_price}\n"
                                message += f"Position Size: {position_size}\n"
                                message += f"Stop Loss: {stop_loss}\n"
                                message += f"Take Profit: {latest_mean_rev['take_profit']}"
                                send_notification(self.config, message)
    
    def update_equity(self):
        """Update equity from broker"""
        try:
            balance = self.broker.get_balance()
            if balance:
                self.risk_manager.update_equity(balance['total'])
                
                # Record equity history
                self.equity_history.append({
                    'timestamp': datetime.now(),
                    'equity': balance['total']
                })
                
                # Log current equity and drawdown
                risk_metrics = self.risk_manager.get_risk_metrics()
                self.logger.info(f"Equity: {balance['total']:.2f}, Drawdown: {risk_metrics['current_drawdown']:.2%}")
                
                # Check for drawdown warning
                if risk_metrics['current_drawdown'] >= self.config['trading']['max_drawdown'] * 0.8:  # 80% of max
                    if self.config['monitoring']['telegram']['enabled']:
                        message = f"⚠️ Drawdown Warning\n"
                        message += f"Current Drawdown: {risk_metrics['current_drawdown']:.2%}\n"
                        message += f"Max Drawdown: {self.config['trading']['max_drawdown']:.2%}"
                        send_notification(self.config, message)
                
                return True
            return False
        except Exception as e:
            self.logger.error(f"Error updating equity: {e}")
            return False
    
    def run_backtest(self):
        """Run backtest"""
        self.logger.info("Starting backtest")
        
        # Initialize backtester
        backtester = Backtester(self.config)
        
        # Load data
        if not backtester.load_data():
            self.logger.error("Failed to load data for backtest")
            return False
        
        # Run backtest
        if not backtester.run():
            self.logger.error("Backtest failed")
            return False
        
        # Generate report
        report_paths = backtester.generate_report()
        
        self.logger.info(f"Backtest completed. Reports saved to: {report_paths}")
        return True
    
    def run_paper(self):
        """Run paper trading"""
        self.logger.info("Starting paper trading")
        
        # Connect to broker (mock for paper trading)
        if not self.connect():
            return False
        
        # Set running flag
        self.running = True
        
        try:
            while self.running:
                # Analyze market
                trend_data, mean_rev_data = self.analyze_market()
                
                # Check positions
                self.check_positions()
                
                # Execute signals
                self.execute_signals(trend_data, mean_rev_data)
                
                # Update equity
                self.update_equity()
                
                # Sleep until next iteration
                time.sleep(60)  # Check every minute
        except KeyboardInterrupt:
            self.logger.info("Paper trading stopped by user")
        except Exception as e:
            self.logger.error(f"Error in paper trading: {e}")
        finally:
            self.disconnect()
        
        return True
    
    def run_live(self):
        """Run live trading"""
        self.logger.info("Starting live trading")
        
        # Connect to broker
        if not self.connect():
            return False
        
        # Set running flag
        self.running = True
        
        try:
            while self.running:
                # Analyze market
                trend_data, mean_rev_data = self.analyze_market()
                
                # Check positions
                self.check_positions()
                
                # Execute signals
                self.execute_signals(trend_data, mean_rev_data)
                
                # Update equity
                self.update_equity()
                
                # Sleep until next iteration
                time.sleep(60)  # Check every minute
        except KeyboardInterrupt:
            self.logger.info("Live trading stopped by user")
        except Exception as e:
            self.logger.error(f"Error in live trading: {e}")
        finally:
            self.disconnect()
        
        return True
    
    def stop(self):
        """Stop the trading engine"""
        self.running = False
        self.logger.info("Trading engine stopped")
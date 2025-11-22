import pandas as pd
import numpy as np
from . import BrokerAdapter

class MockAdapter(BrokerAdapter):
    def __init__(self, config, data=None):
        self.config = config
        self.data = data if data is not None else pd.DataFrame()
        self.balance = config['trading']['initial_equity']
        self.positions = []
        self.orders = []
        self.trades = []
        self.commission = config['backtest']['commission'] / 100
        self.slippage = config['backtest']['slippage'] / 100
        self.current_index = 0
        
    def connect(self):
        """Mock connection - always successful"""
        return True
    
    def disconnect(self):
        """Mock disconnection"""
        pass
    
    def get_balance(self):
        """Get account balance"""
        return {'free': self.balance, 'used': 0, 'total': self.balance}
    
    def place_order(self, symbol, order_type, side, amount, price=None, stop_price=None, params=None):
        """Place an order"""
        if self.current_index >= len(self.data):
            return None
        
        current_price = self.data.iloc[self.current_index]['close']
        
        # Apply slippage
        if side == 'buy':
            execution_price = current_price * (1 + self.slippage)
        else:  # sell
            execution_price = current_price * (1 - self.slippage)
        
        # Calculate commission
        commission_cost = execution_price * amount * self.commission
        
        # Create order
        order = {
            'id': len(self.orders) + 1,
            'symbol': symbol,
            'type': order_type,
            'side': side,
            'amount': amount,
            'price': execution_price,
            'cost': execution_price * amount,
            'commission': commission_cost,
            'filled': True,
            'status': 'closed',
            'timestamp': self.data.index[self.current_index]
        }
        
        # Update balance
        if side == 'buy':
            self.balance -= (order['cost'] + commission_cost)
        else:  # sell
            self.balance += (order['cost'] - commission_cost)
        
        # Add to orders
        self.orders.append(order)
        
        # Create position
        position = {
            'id': len(self.positions) + 1,
            'symbol': symbol,
            'type': 'long' if side == 'buy' else 'short',
            'amount': amount,
            'entry_price': execution_price,
            'entry_time': self.data.index[self.current_index],
            'stop_loss': stop_price,
            'take_profit': params.get('take_profit') if params else None
        }
        
        self.positions.append(position)
        
        return order
    
    def cancel_order(self, order_id, symbol):
        """Cancel an order (not applicable in backtesting)"""
        return True
    
    def get_open_positions(self):
        """Get open positions"""
        return self.positions
    
    def fetch_ohlcv(self, symbol, timeframe, limit=None, params=None):
        """Fetch OHLCV data"""
        if limit is None:
            return self.data
        else:
            return self.data.tail(limit)
    
    def advance_time(self, steps=1):
        """Advance time for backtesting"""
        self.current_index += steps
        if self.current_index >= len(self.data):
            return False
        
        # Check for stop loss or take profit
        current_price = self.data.iloc[self.current_index]['close']
        positions_to_close = []
        
        for pos in self.positions:
            # Check stop loss
            if pos['stop_loss'] is not None:
                if (pos['type'] == 'long' and current_price <= pos['stop_loss']) or \
                   (pos['type'] == 'short' and current_price >= pos['stop_loss']):
                    positions_to_close.append((pos, pos['stop_loss'], 'stop_loss'))
            
            # Check take profit
            if pos['take_profit'] is not None:
                if (pos['type'] == 'long' and current_price >= pos['take_profit']) or \
                   (pos['type'] == 'short' and current_price <= pos['take_profit']):
                    positions_to_close.append((pos, pos['take_profit'], 'take_profit'))
        
        # Close positions
        for pos, exit_price, reason in positions_to_close:
            self.close_position(pos['id'], exit_price, self.data.index[self.current_index], reason)
        
        return True
    
    def close_position(self, position_id, exit_price, exit_time, reason='manual'):
        """Close a position"""
        for i, pos in enumerate(self.positions):
            if pos['id'] == position_id:
                position = self.positions.pop(i)
                
                # Apply slippage
                if position['type'] == 'long':
                    execution_price = exit_price * (1 - self.slippage)
                else:  # short
                    execution_price = exit_price * (1 + self.slippage)
                
                # Calculate P&L
                if position['type'] == 'long':
                    pnl = (execution_price - position['entry_price']) * position['amount']
                else:  # short
                    pnl = (position['entry_price'] - execution_price) * position['amount']
                
                # Calculate commission
                commission_cost = execution_price * position['amount'] * self.commission
                pnl -= commission_cost
                
                # Update balance
                self.balance += (execution_price * position['amount'] - commission_cost)
                
                # Add to trades
                trade = {
                    'id': len(self.trades) + 1,
                    'position_id': position_id,
                    'symbol': position['symbol'],
                    'type': position['type'],
                    'entry_time': position['entry_time'],
                    'exit_time': exit_time,
                    'entry_price': position['entry_price'],
                    'exit_price': execution_price,
                    'amount': position['amount'],
                    'pnl': pnl,
                    'commission': commission_cost,
                    'reason': reason
                }
                
                self.trades.append(trade)
                
                return trade
        
        return None
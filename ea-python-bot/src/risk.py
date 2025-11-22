import numpy as np
import pandas as pd
from datetime import datetime, timedelta

class RiskManager:
    def __init__(self, config):
        self.initial_equity = config['trading']['initial_equity']
        self.risk_per_trade = config['trading']['risk_per_trade'] / 100
        self.max_positions = config['trading']['max_positions']
        self.max_drawdown = config['trading']['max_drawdown'] / 100
        self.daily_loss_limit = config['trading']['daily_loss_limit'] / 100
        self.equity = self.initial_equity
        self.peak_equity = self.initial_equity
        self.daily_start_equity = self.initial_equity
        self.last_reset_date = datetime.now().date()
        self.open_positions = []
        self.trade_history = []
        
    def reset_daily(self):
        """Reset daily tracking variables"""
        today = datetime.now().date()
        if today != self.last_reset_date:
            self.daily_start_equity = self.equity
            self.last_reset_date = today
    
    def update_equity(self, new_equity):
        """Update equity and track peak for drawdown calculation"""
        self.equity = new_equity
        if self.equity > self.peak_equity:
            self.peak_equity = self.equity
    
    def calculate_position_size(self, entry_price, stop_loss_price):
        """
        Calculate position size based on risk per trade
        
        Parameters:
        entry_price (float): Entry price
        stop_loss_price (float): Stop loss price
        
        Returns:
        float: Position size in base currency
        """
        risk_amount = self.equity * self.risk_per_trade
        stop_distance = abs(entry_price - stop_loss_price)
        
        if stop_distance == 0:
            return 0
            
        position_size = risk_amount / stop_distance
        return position_size
    
    def check_drawdown(self):
        """Check if current drawdown exceeds maximum allowed"""
        current_drawdown = (self.peak_equity - self.equity) / self.peak_equity
        return current_drawdown
    
    def check_daily_loss(self):
        """Check if daily loss exceeds limit"""
        self.reset_daily()
        daily_loss = (self.daily_start_equity - self.equity) / self.daily_start_equity
        return daily_loss
    
    def can_open_position(self, strategy="trend"):
        """Check if a new position can be opened based on risk rules"""
        # Check maximum positions
        if len(self.open_positions) >= self.max_positions:
            return False, "Maximum positions reached"
        
        # Check drawdown
        current_drawdown = self.check_drawdown()
        if current_drawdown >= self.max_drawdown:
            return False, f"Maximum drawdown reached: {current_drawdown:.2%}"
        
        # Reduce risk if drawdown is high
        if current_drawdown >= self.max_drawdown * 0.75:  # 75% of max drawdown
            return False, "High drawdown, reducing risk"
        
        # Check daily loss
        daily_loss = self.check_daily_loss()
        if daily_loss >= self.daily_loss_limit:
            return False, f"Daily loss limit reached: {daily_loss:.2%}"
        
        # For mean reversion strategy, allow fewer positions
        if strategy == "mean_rev" and len(self.open_positions) >= 1:
            return False, "Mean reversion strategy limited to 1 position"
        
        return True, "Risk checks passed"
    
    def add_position(self, position):
        """Add a new position to tracking"""
        self.open_positions.append(position)
    
    def close_position(self, position_id, exit_price, exit_time):
        """Close a position and update equity"""
        for i, pos in enumerate(self.open_positions):
            if pos['id'] == position_id:
                position = self.open_positions.pop(i)
                
                # Calculate P&L
                if position['type'] == 'long':
                    pnl = (exit_price - position['entry_price']) * position['size']
                else:  # short
                    pnl = (position['entry_price'] - exit_price) * position['size']
                
                # Update equity
                self.update_equity(self.equity + pnl)
                
                # Add to trade history
                trade = {
                    'id': position_id,
                    'type': position['type'],
                    'strategy': position['strategy'],
                    'entry_time': position['entry_time'],
                    'exit_time': exit_time,
                    'entry_price': position['entry_price'],
                    'exit_price': exit_price,
                    'size': position['size'],
                    'pnl': pnl,
                    'return_pct': pnl / (position['entry_price'] * position['size'])
                }
                self.trade_history.append(trade)
                
                return trade
        
        return None
    
    def get_risk_metrics(self):
        """Calculate and return risk metrics"""
        if not self.trade_history:
            return {}
        
        trades_df = pd.DataFrame(self.trade_history)
        
        # Calculate metrics
        total_trades = len(trades_df)
        winning_trades = len(trades_df[trades_df['pnl'] > 0])
        losing_trades = len(trades_df[trades_df['pnl'] < 0])
        win_rate = winning_trades / total_trades if total_trades > 0 else 0
        
        avg_win = trades_df[trades_df['pnl'] > 0]['pnl'].mean() if winning_trades > 0 else 0
        avg_loss = trades_df[trades_df['pnl'] < 0]['pnl'].mean() if losing_trades > 0 else 0
        
        profit_factor = abs(avg_win * winning_trades / (avg_loss * losing_trades)) if avg_loss != 0 and losing_trades > 0 else float('inf')
        
        current_drawdown = self.check_drawdown()
        
        return {
            'total_trades': total_trades,
            'winning_trades': winning_trades,
            'losing_trades': losing_trades,
            'win_rate': win_rate,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'profit_factor': profit_factor,
            'current_equity': self.equity,
            'peak_equity': self.peak_equity,
            'current_drawdown': current_drawdown,
            'max_drawdown': self.max_drawdown,
            'daily_loss': self.check_daily_loss(),
            'daily_loss_limit': self.daily_loss_limit
        }
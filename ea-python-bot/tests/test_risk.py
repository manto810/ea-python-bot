import sys
import os
from pathlib import Path

# Add src directory to path
sys.path.append(str(Path(__file__).parent.parent / 'src'))

import unittest
import pandas as pd
from risk import RiskManager

class TestRiskManager(unittest.TestCase):
    def setUp(self):
        # Create a test configuration
        self.config = {
            'trading': {
                'initial_equity': 10000,
                'risk_per_trade': 1.0,  # 1%
                'max_positions': 3,
                'max_drawdown': 20,  # 20%
                'daily_loss_limit': 5  # 5%
            }
        }
        
        # Initialize risk manager
        self.risk_manager = RiskManager(self.config)
    
    def test_initial_equity(self):
        """Test that initial equity is set correctly"""
        self.assertEqual(self.risk_manager.initial_equity, 10000)
        self.assertEqual(self.risk_manager.equity

    def test_calculate_position_size(self):
        """Test position size calculation"""
        entry_price = 100.0
        stop_loss_price = 98.0  # 2% risk
        risk_amount = self.risk_manager.equity * self.risk_manager.risk_per_trade  # 1% of 10000 = 100
        expected_size = risk_amount / (entry_price - stop_loss_price)  # 100 / 2 = 50
        
        position_size = self.risk_manager.calculate_position_size(entry_price, stop_loss_price)
        self.assertEqual(position_size, expected_size)
    
    def test_check_drawdown(self):
        """Test drawdown calculation"""
        # Simulate a drop in equity
        self.risk_manager.update_equity(9000)
        current_drawdown = self.risk_manager.check_drawdown()
        self.assertEqual(current_drawdown, 0.1)  # 10% drawdown
        
        # Simulate further drop
        self.risk_manager.update_equity(8000)
        current_drawdown = self.risk_manager.check_drawdown()
        self.assertEqual(current_drawdown, 0.2)  # 20% drawdown
    
    def test_can_open_position(self):
        """Test conditions for opening a new position"""
        # Initially should be able to open
        can_open, reason = self.risk_manager.can_open_position()
        self.assertTrue(can_open)
        
        # Add max positions
        for i in range(self.config['trading']['max_positions']):
            self.risk_manager.add_position({'id': i+1})
        
        can_open, reason = self.risk_manager.can_open_position()
        self.assertFalse(can_open)
        self.assertIn("Maximum positions", reason)
        
        # Test max drawdown
        self.risk_manager.open_positions = []  # Reset positions
        self.risk_manager.update_equity(7000)  # 30% drawdown
        can_open, reason = self.risk_manager.can_open_position()
        self.assertFalse(can_open)
        self.assertIn("Maximum drawdown", reason)
    
    def test_add_and_close_position(self):
        """Test adding and closing positions"""
        # Add a position
        position = {
            'id': 1,
            'type': 'long',
            'strategy': 'trend',
            'entry_time': pd.Timestamp.now(),
            'entry_price': 100.0,
            'size': 10
        }
        self.risk_manager.add_position(position)
        self.assertEqual(len(self.risk_manager.open_positions), 1)
        
        # Close the position with profit
        exit_price = 105.0
        exit_time = pd.Timestamp.now()
        trade = self.risk_manager.close_position(1, exit_price, exit_time)
        
        self.assertIsNotNone(trade)
        self.assertEqual(trade['pnl'], 50.0)  # (105-100) * 10
        self.assertEqual(len(self.risk_manager.open_positions), 0)
        self.assertEqual(self.risk_manager.equity, 10050.0)  # Initial equity + profit

if __name__ == '__main__':
    unittest.main()
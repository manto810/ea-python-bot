import sys
import os
from pathlib import Path

# Add src directory to path
sys.path.append(str(Path(__file__).parent.parent / 'src'))

import unittest
import pandas as pd
import numpy as np
from indicators import ema, sma, rsi, atr, adx, bollinger_bands

class TestIndicators(unittest.TestCase):
    def setUp(self):
        # Create sample data
        self.data = pd.Series([10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30])
        self.high = pd.Series([11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31])
        self.low = pd.Series([9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29])
        self.close = self.data
    
    def test_sma(self):
        """Test Simple Moving Average"""
        period = 5
        result = sma(self.data, period)
        
        # First value should be NaN
        self.assertTrue(pd.isna(result.iloc[period-1]))
        
        # Check a known value (average of first 5 data points)
        expected_value = (10 + 11 + 12 + 13 + 14) / 5
        self.assertAlmostEqual(result.iloc[period], expected_value)
    
    def test_ema(self):
        """Test Exponential Moving Average"""
        period = 5
        result = ema(self.data, period)
        
        # EMA starts after the first period
        self.assertFalse(pd.isna(result.iloc[period]))
        
        # EMA should be more responsive to recent prices than SMA
        sma_result = sma(self.data, period)
        # In an uptrend, EMA should be higher than SMA
        self.assertTrue(result.iloc[-1] > sma_result.iloc[-1])
    
    def test_rsi(self):
        """Test Relative Strength Index"""
        period = 14
        result = rsi(self.data, period)
        
        # RSI should be between 0 and 100
        self.assertTrue((result.dropna() >= 0).all())
        self.assertTrue((result.dropna() <= 100).all())
        
        # For consistently increasing data, RSI should be high (>50)
        self.assertTrue(result.dropna().iloc[-1] > 50)
    
    def test_atr(self):
        """Test Average True Range"""
        period = 14
        result = atr(self.high, self.low, self.close, period)
        
        # ATR should be positive
        self.assertTrue((result.dropna() > 0).all())
        
        # For data with increasing volatility, ATR should increase
        # In our simple linear data, ATR should be relatively stable
        self.assertAlmostEqual(result.dropna().iloc[-1], result.dropna().iloc[-5], places=1)
    
    def test_adx(self):
        """Test Average Directional Index"""
        period = 14
        adx_result, plus_di, minus_di = adx(self.high, self.low, self.close, period)
        
        # ADX should be between 0 and 100
        self.assertTrue((adx_result.dropna() >= 0).all())
        self.assertTrue((adx_result.dropna() <= 100).all())
        
        # For a strong uptrend, +DI should be greater than -DI
        self.assertTrue(plus_di.dropna().iloc[-1] > minus_di.dropna().iloc[-1])
    
    def test_bollinger_bands(self):
        """Test Bollinger Bands"""
        period = 20
        std_dev = 2
        upper, middle, lower = bollinger_bands(self.data, period, std_dev)
        
        # Middle band should be SMA
        expected_middle = sma(self.data, period)
        pd.testing.assert_series_equal(middle, expected_middle)
        
        # Upper band should be above middle, and lower below
        self.assertTrue((upper > middle).all())
        self.assertTrue((lower < middle).all())
        
        # For our data, most points should be within the bands
        within_bands = (self.data >= lower) & (self.data <= upper)
        self.assertTrue(within_bands.sum() > len(self.data) * 0.9)

if __name__ == '__main__':
    unittest.main()
import pandas as pd
import numpy as np
from ..indicators import ema, atr, adx

class TrendStrategy:
    def __init__(self, config):
        self.ema_fast = config['strategy']['trend']['ema_fast']
        self.ema_slow = config['strategy']['trend']['ema_slow']
        self.adx_period = config['strategy']['trend']['adx_period']
        self.adx_threshold = config['strategy']['trend']['adx_threshold']
        self.atr_period = config['strategy']['trend']['atr_period']
        self.atr_multiplier = config['strategy']['trend']['atr_multiplier']
        self.rr_ratio = config['strategy']['trend']['rr_ratio']
        
    def generate_signals(self, data):
        """
        Generate trading signals based on EMA crossover and ADX filter
        
        Parameters:
        data (pd.DataFrame): OHLCV data with columns: open, high, low, close, volume
        
        Returns:
        pd.DataFrame: Original data with additional columns for signals and indicators
        """
        df = data.copy()
        
        # Calculate indicators
        df['ema_fast'] = ema(df['close'], self.ema_fast)
        df['ema_slow'] = ema(df['close'], self.ema_slow)
        df['atr'] = atr(df['high'], df['low'], df['close'], self.atr_period)
        df['adx'], df['plus_di'], df['minus_di'] = adx(df['high'], df['low'], df['close'], self.adx_period)
        
        # Generate signals
        # 1: Long signal, -1: Short signal, 0: No signal
        df['signal'] = 0
        
        # EMA crossover condition
        df['ema_cross'] = 0
        df.loc[df['ema_fast'] > df['ema_slow'], 'ema_cross'] = 1
        df.loc[df['ema_fast'] < df['ema_slow'], 'ema_cross'] = -1
        
        # ADX filter (trend strength)
        df['trend_strength'] = 0
        df.loc[df['adx'] > self.adx_threshold, 'trend_strength'] = 1
        
        # Combine conditions for signal generation
        # Long signal: EMA fast crosses above EMA slow AND ADX > threshold
        df.loc[(df['ema_cross'] > df['ema_cross'].shift(1)) & 
               (df['ema_cross'] == 1) & 
               (df['trend_strength'] == 1), 'signal'] = 1
        
        # Short signal: EMA fast crosses below EMA slow AND ADX > threshold
        df.loc[(df['ema_cross'] < df['ema_cross'].shift(1)) & 
               (df['ema_cross'] == -1) & 
               (df['trend_strength'] == 1), 'signal'] = -1
        
        # Calculate stop loss and take profit levels
        df['stop_loss'] = 0
        df['take_profit'] = 0
        
        # For long positions
        long_mask = df['signal'] == 1
        df.loc[long_mask, 'stop_loss'] = df.loc[long_mask, 'close'] - (df.loc[long_mask, 'atr'] * self.atr_multiplier)
        df.loc[long_mask, 'take_profit'] = df.loc[long_mask, 'close'] + (df.loc[long_mask, 'atr'] * self.atr_multiplier * self.rr_ratio)
        
        # For short positions
        short_mask = df['signal'] == -1
        df.loc[short_mask, 'stop_loss'] = df.loc[short_mask, 'close'] + (df.loc[short_mask, 'atr'] * self.atr_multiplier)
        df.loc[short_mask, 'take_profit'] = df.loc[short_mask, 'close'] - (df.loc[short_mask, 'atr'] * self.atr_multiplier * self.rr_ratio)
        
        return df
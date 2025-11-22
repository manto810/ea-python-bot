import pandas as pd
import numpy as np
from ..indicators import rsi, bollinger_bands, adx

class MeanReversionStrategy:
    def __init__(self, config):
        self.rsi_period = config['strategy']['mean_rev']['rsi_period']
        self.rsi_oversold = config['strategy']['mean_rev']['rsi_oversold']
        self.rsi_overbought = config['strategy']['mean_rev']['rsi_overbought']
        self.bb_period = config['strategy']['mean_rev']['bb_period']
        self.bb_std = config['strategy']['mean_rev']['bb_std']
        self.adx_period = config['strategy']['trend']['adx_period']  # Using same ADX as trend
        self.adx_sideways_threshold = config['strategy']['mean_rev'].get('adx_sideways_threshold', 20)
        
    def generate_signals(self, data):
        """
        Generate mean reversion signals based on RSI and Bollinger Bands
        
        Parameters:
        data (pd.DataFrame): OHLCV data with columns: open, high, low, close, volume
        
        Returns:
        pd.DataFrame: Original data with additional columns for signals and indicators
        """
        df = data.copy()
        
        # Calculate indicators
        df['rsi'] = rsi(df['close'], self.rsi_period)
        df['bb_upper'], df['bb_middle'], df['bb_lower'] = bollinger_bands(df['close'], self.bb_period, self.bb_std)
        df['adx'], _, _ = adx(df['high'], df['low'], df['close'], self.adx_period)
        
        # Generate signals
        # 1: Long signal, -1: Short signal, 0: No signal
        df['signal'] = 0
        
        # Sideways market filter (ADX below threshold)
        df['sideways_market'] = df['adx'] < self.adx_sideways_threshold
        
        # Long signal: RSI oversold AND price at or below lower Bollinger Band AND sideways market
        long_condition = (df['rsi'] < self.rsi_oversold) & (df['close'] <= df['bb_lower']) & (df['sideways_market'])
        df.loc[long_condition, 'signal'] = 1
        
        # Short signal: RSI overbought AND price at or above upper Bollinger Band AND sideways market
        short_condition = (df['rsi'] > self.rsi_overbought) & (df['close'] >= df['bb_upper']) & (df['sideways_market'])
        df.loc[short_condition, 'signal'] = -1
        
        # Calculate stop loss and take profit levels (tighter than trend strategy)
        df['stop_loss'] = 0
        df['take_profit'] = 0
        
        # For long positions
        long_mask = df['signal'] == 1
        df.loc[long_mask, 'stop_loss'] = df.loc[long_mask, 'close'] * 0.98  # 2% SL
        df.loc[long_mask, 'take_profit'] = df.loc[long_mask, 'close'] * 1.02  # 2% TP
        
        # For short positions
        short_mask = df['signal'] == -1
        df.loc[short_mask, 'stop_loss'] = df.loc[short_mask, 'close'] * 1.02  # 2% SL
        df.loc[short_mask, 'take_profit'] = df.loc[short_mask, 'close'] * 0.98  # 2% TP
        
        return df
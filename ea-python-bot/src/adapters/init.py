from abc import ABC, abstractmethod

class BrokerAdapter(ABC):
    """Abstract base class for broker adapters"""
    
    @abstractmethod
    def connect(self):
        """Connect to the broker"""
        pass
    
    @abstractmethod
    def disconnect(self):
        """Disconnect from the broker"""
        pass
    
    @abstractmethod
    def get_balance(self):
        """Get account balance"""
        pass
    
    @abstractmethod
    def place_order(self, symbol, order_type, side, amount, price=None, stop_price=None, params=None):
        """Place an order"""
        pass
    
    @abstractmethod
    def cancel_order(self, order_id, symbol):
        """Cancel an order"""
        pass
    
    @abstractmethod
    def get_open_positions(self):
        """Get open positions"""
        pass
    
    @abstractmethod
    def fetch_ohlcv(self, symbol, timeframe, limit=None, params=None):
        """Fetch OHLCV data"""
        pass
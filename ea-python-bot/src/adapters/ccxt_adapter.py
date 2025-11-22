import ccxt
import pandas as pd
from . import BrokerAdapter

class CCXTAdapter(BrokerAdapter):
    def __init__(self, config):
        self.config = config
        self.exchange_name = config['broker']['ccxt']['exchange']
        self.sandbox = config['broker']['ccxt']['sandbox']
        self.exchange = None
        self.connected = False
    
    def connect(self):
        """Connect to the exchange"""
        try:
            # Get exchange class
            exchange_class = getattr(ccxt, self.exchange_name)
            
            # Initialize exchange
            self.exchange = exchange_class({
                'apiKey': self.config.get('api_key', ''),
                'secret': self.config.get('api_secret', ''),
                'sandbox': self.sandbox,
                'enableRateLimit': True,
            })
            
            # Test connection
            if self.exchange.has['fetchBalance']:
                self.exchange.fetch_balance()
                self.connected = True
                return True
            else:
                return False
        except Exception as e:
            print(f"Error connecting to exchange: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from the exchange"""
        self.connected = False
        self.exchange = None
    
    def get_balance(self):
        """Get account balance"""
        if not self.connected:
            return None
        
        try:
            balance = self.exchange.fetch_balance()
            return balance
        except Exception as e:
            print(f"Error fetching balance: {e}")
            return None
    
    def place_order(self, symbol, order_type, side, amount, price=None, stop_price=None, params=None):
        """Place an order"""
        if not self.connected:
            return None
        
        try:
            if order_type == 'market':
                order = self.exchange.create_market_order(symbol, side, amount)
            elif order_type == 'limit':
                order = self.exchange.create_limit_order(symbol, side, amount, price)
            elif order_type == 'stop_loss':
                # For stop loss, we use stop market order if available
                if self.exchange.has['createStopMarketOrder']:
                    order = self.exchange.create_stop_market_order(symbol, side, amount, stop_price)
                else:
                    # Fallback to regular limit order
                    order = self.exchange.create_limit_order(symbol, side, amount, stop_price)
            else:
                raise ValueError(f"Unsupported order type: {order_type}")
            
            return order
        except Exception as e:
            print(f"Error placing order: {e}")
            return None
    
    def cancel_order(self, order_id, symbol):
        """Cancel an order"""
        if not self.connected:
            return False
        
        try:
            self.exchange.cancel_order(order_id, symbol)
            return True
        except Exception as e:
            print(f"Error canceling order: {e}")
            return False
    
    def get_open_positions(self):
        """Get open positions"""
        if not self.connected:
            return []
        
        try:
            # Not all exchanges support position fetching
            if self.exchange.has['fetchPositions']:
                positions = self.exchange.fetch_positions()
                return [pos for pos in positions if pos['contracts'] > 0]  # Only return non-zero positions
            else:
                # Fallback to open orders for spot exchanges
                orders = self.exchange.fetch_open_orders()
                return orders
        except Exception as e:
            print(f"Error fetching positions: {e}")
            return []
    
    def fetch_ohlcv(self, symbol, timeframe, limit=None, params=None):
        """Fetch OHLCV data"""
        if not self.connected:
            return None
        
        try:
            ohlcv = self.exchange.fetch_ohlcv(symbol, timeframe, limit=limit, params=params)
            df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            df.set_index('timestamp', inplace=True)
            return df
        except Exception as e:
            print(f"Error fetching OHLCV data: {e}")
            return None
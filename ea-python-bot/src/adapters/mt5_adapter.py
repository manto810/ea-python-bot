import MetaTrader5 as mt5
import pandas as pd
from datetime import datetime
from . import BrokerAdapter

class MT5Adapter(BrokerAdapter):
    def __init__(self, config):
        self.config = config
        self.login = config['broker']['mt5']['login']
        self.server = config['broker']['mt5']['server']
        self.password = config['broker']['mt5']['password']
        self.path = config['broker']['mt5'].get('path', '')
        self.connected = False
    
    def connect(self):
        """Connect to MetaTrader 5 terminal"""
        try:
            if not mt5.initialize():
                print("initialize() failed, error code =", mt5.last_error())
                return False
            
            # If path is provided, set it
            if self.path:
                if not mt5.terminal_info():
                    print("Failed to get terminal info")
                    return False
                # Note: Path setting might need to be done before initialize
                # This is a simplified example
            
            # Login if credentials are provided
            if self.login and self.password and self.server:
                authorized = mt5.login(login=self.login, password=self.password, server=self.server)
                if not authorized:
                    print("failed to connect at account #{}, error code: {}".format(self.login, mt5.last_error()))
                    return False
            
            self.connected = True
            return True
        except Exception as e:
            print(f"Error connecting to MT5: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from MetaTrader 5 terminal"""
        if self.connected:
            mt5.shutdown()
            self.connected = False
    
    def get_balance(self):
        """Get account balance"""
        if not self.connected:
            return None
        
        try:
            account_info = mt5.account_info()
            if account_info is None:
                print("Failed to get account info")
                return None
            
            return {
                'free': account_info.balance,
                'used': account_info.margin,
                'total': account_info.balance + account_info.margin
            }
        except Exception as e:
            print(f"Error fetching balance: {e}")
            return None
    
    def place_order(self, symbol, order_type, side, amount, price=None, stop_price=None, params=None):
        """Place an order"""
        if not self.connected:
            return None
        
        try:
            # Get symbol info
            symbol_info = mt5.symbol_info(symbol)
            if symbol_info is None:
                print(f"Symbol {symbol} not found")
                return None
            
            # Determine order type
            if order_type == 'market':
                order_type_mt5 = mt5.ORDER_TYPE_MARKET
            elif order_type == 'limit':
                order_type_mt5 = mt5.ORDER_TYPE_LIMIT
            elif order_type == 'stop_loss':
                order_type_mt5 = mt5.ORDER_TYPE_STOP
            else:
                raise ValueError(f"Unsupported order type: {order_type}")
            
            # Determine trade type
            if side == 'buy':
                trade_type = mt5.TRADE_ACTION_DEAL
                price = mt5.symbol_info_tick(symbol).ask if price is None else price
            else:  # sell
                trade_type = mt5.TRADE_ACTION_DEAL
                price = mt5.symbol_info_tick(symbol).bid if price is None else price
            
            # Create request
            request = {
                "action": trade_type,
                "symbol": symbol,
                "volume": amount,
                "type": order_type_mt5,
                "price": price,
                "sl": stop_price,
                "tp": params.get('take_profit') if params else None,
                "deviation": 20,
                "magic": 234000,
                "comment": "Python script order",
                "type_time": mt5.ORDER_TIME_GTC,
                "type_filling": mt5.ORDER_FILLING_IOC,
            }
            
            # Send order
            result = mt5.order_send(request)
            
            if result.retcode != mt5.TRADE_RETCODE_DONE:
                print(f"order_send failed, retcode={result.retcode}")
                return None
            
            return result
        except Exception as e:
            print(f"Error placing order: {e}")
            return None
    
    def cancel_order(self, order_id, symbol):
        """Cancel an order"""
        if not self.connected:
            return False
        
        try:
            # Create request to close position
            position = mt5.positions_get(ticket=order_id)
            if not position:
                print(f"Position {order_id} not found")
                return False
            
            position = position[0]
            
            # Create close request
            if position.type == mt5.POSITION_TYPE_BUY:
                order_type = mt5.ORDER_TYPE_SELL
                price = mt5.symbol_info_tick(symbol).bid
            else:
                order_type = mt5.ORDER_TYPE_BUY
                price = mt5.symbol_info_tick(symbol).ask
            
            request = {
                "action": mt5.TRADE_ACTION_DEAL,
                "symbol": symbol,
                "volume": position.volume,
                "type": order_type,
                "position": position.ticket,
                "price": price,
                "deviation": 20,
                "magic": 234000,
                "comment": "Python script close",
                "type_time": mt5.ORDER_TIME_GTC,
                "type_filling": mt5.ORDER_FILLING_IOC,
            }
            
            # Send order
            result = mt5.order_send(request)
            
            if result.retcode != mt5.TRADE_RETCODE_DONE:
                print(f"Failed to close position {order_id}, retcode={result.retcode}")
                return False
            
            return True
        except Exception as e:
            print(f"Error canceling order: {e}")
            return False
    
    def get_open_positions(self):
        """Get open positions"""
        if not self.connected:
            return []
        
        try:
            positions = mt5.positions_get()
            if positions is None:
                print("Failed to get positions")
                return []
            
            result = []
            for pos in positions:
                result.append({
                    'id': pos.ticket,
                    'symbol': pos.symbol,
                    'type': 'long' if pos.type == mt5.POSITION_TYPE_BUY else 'short',
                    'amount': pos.volume,
                    'entry_price': pos.price_open,
                    'stop_loss': pos.sl,
                    'take_profit': pos.tp
                })
            
            return result
        except Exception as e:
            print(f"Error fetching positions: {e}")
            return []
    
    def fetch_ohlcv(self, symbol, timeframe, limit=None, params=None):
        """Fetch OHLCV data"""
        if not self.connected:
            return None
        
        try:
            # Convert timeframe string to MT5 constant
            if timeframe == '1m':
                timeframe_mt5 = mt5.TIMEFRAME_M1
            elif timeframe == '5m':
                timeframe_mt5 = mt5.TIMEFRAME_M5
            elif timeframe == '15m':
                timeframe_mt5 = mt5.TIMEFRAME_M15
            elif timeframe == '1h':
                timeframe_mt5 = mt5.TIMEFRAME_H1
            elif timeframe == '4h':
                timeframe_mt5 = mt5.TIMEFRAME_H4
            elif timeframe == '1d':
                timeframe_mt5 = mt5.TIMEFRAME_D1
            else:
                raise ValueError(f"Unsupported timeframe: {timeframe}")
            
            # Fetch rates
            rates = mt5.copy_rates_from_pos(symbol, timeframe_mt5, 0, limit if limit else 500)
            
            if rates is None:
                print(f"Failed to get rates for {symbol}")
                return None
            
            # Convert to DataFrame
            df = pd.DataFrame(rates)
            df['timestamp'] = pd.to_datetime(df['time'], unit='s')
            df.set_index('timestamp', inplace=True)
            df.rename(columns={'open': 'open', 'high': 'high', 'low': 'low', 'close': 'close', 'tick_volume': 'volume'}, inplace=True)
            
            return df
        except Exception as e:
            print(f"Error fetching OHLCV data: {e}")
            return None
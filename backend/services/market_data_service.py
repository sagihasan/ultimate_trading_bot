import yfinance as yf
import aiohttp
import logging
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)

class MarketDataService:
    """
    Service to fetch market data from Yahoo Finance (stocks) and Binance (crypto).
    """
    
    def __init__(self):
        self.binance_base_url = "https://api.binance.com/api/v3"
    
    async def get_market_data(self, symbol: str, asset_type: str) -> Optional[Dict[str, Any]]:
        """
        Get market data for a symbol.
        Returns dict with current_price, history (OHLCV), and volume.
        """
        try:
            if asset_type == 'crypto':
                return await self._get_crypto_data(symbol)
            else:  # stock
                return await self._get_stock_data(symbol)
        except Exception as e:
            logger.error(f"Error fetching market data: {str(e)}")
            return None
    
    async def _get_stock_data(self, symbol: str) -> Optional[Dict[str, Any]]:
        """
        Get stock data from Yahoo Finance.
        """
        try:
            ticker = yf.Ticker(symbol)
            
            # Get current price
            info = ticker.info
            current_price = info.get('currentPrice') or info.get('regularMarketPrice') or info.get('previousClose')
            
            if not current_price:
                return None
            
            # Get historical data (60 days)
            hist = ticker.history(period='60d')
            
            if hist.empty:
                return None
            
            return {
                'symbol': symbol,
                'asset_type': 'stock',
                'current_price': float(current_price),
                'history': {
                    'close': hist['Close'].tolist(),
                    'high': hist['High'].tolist(),
                    'low': hist['Low'].tolist(),
                    'volume': hist['Volume'].tolist()
                },
                'volume_24h': float(hist['Volume'].iloc[-1]) if len(hist) > 0 else 0
            }
        except Exception as e:
            logger.error(f"Error fetching stock data: {str(e)}")
            return None
    
    async def _get_crypto_data(self, symbol: str) -> Optional[Dict[str, Any]]:
        """
        Get crypto data from Binance.
        """
        try:
            # Binance uses USDT pairs
            binance_symbol = f"{symbol}USDT"
            
            async with aiohttp.ClientSession() as session:
                # Get current price
                async with session.get(
                    f"{self.binance_base_url}/ticker/24hr",
                    params={'symbol': binance_symbol}
                ) as response:
                    if response.status != 200:
                        return None
                    data = await response.json()
                    current_price = float(data['lastPrice'])
                    volume_24h = float(data['volume'])
                
                # Get historical klines (60 days, 1 day interval)
                async with session.get(
                    f"{self.binance_base_url}/klines",
                    params={
                        'symbol': binance_symbol,
                        'interval': '1d',
                        'limit': 60
                    }
                ) as response:
                    if response.status != 200:
                        return None
                    klines = await response.json()
                    
                    close_prices = [float(k[4]) for k in klines]
                    high_prices = [float(k[2]) for k in klines]
                    low_prices = [float(k[3]) for k in klines]
                    volumes = [float(k[5]) for k in klines]
                    
                    return {
                        'symbol': symbol,
                        'asset_type': 'crypto',
                        'current_price': current_price,
                        'history': {
                            'close': close_prices,
                            'high': high_prices,
                            'low': low_prices,
                            'volume': volumes
                        },
                        'volume_24h': volume_24h
                    }
        except Exception as e:
            logger.error(f"Error fetching crypto data: {str(e)}")
            return None

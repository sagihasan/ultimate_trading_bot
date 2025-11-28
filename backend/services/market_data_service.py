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
        Get intraday stock data from Yahoo Finance (for day trading).
        Uses 15-minute intervals over the last 7 days.
        """
        try:
            ticker = yf.Ticker(symbol)
            
            # Get current price
            info = ticker.info
            current_price = info.get('currentPrice') or info.get('regularMarketPrice') or info.get('previousClose')
            
            if not current_price:
                return None
            
            # Get intraday data (7 days, 15-minute intervals)
            hist = ticker.history(period='7d', interval='15m')
            
            if hist.empty:
                # Fallback to hourly if 15m not available
                hist = ticker.history(period='7d', interval='1h')
            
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
                'volume_24h': float(hist['Volume'].iloc[-1]) if len(hist) > 0 else 0,
                'timeframe': '15m'
            }
        except Exception as e:
            logger.error(f"Error fetching stock data: {str(e)}")
            return None
    
    async def _get_crypto_data(self, symbol: str) -> Optional[Dict[str, Any]]:
        """
        Get intraday crypto data using yfinance (for day trading).
        Uses 15-minute intervals over the last 7 days.
        """
        try:
            # yfinance uses -USD suffix for crypto
            yf_symbol = f"{symbol}-USD"
            
            ticker = yf.Ticker(yf_symbol)
            
            # Get current price
            info = ticker.info
            current_price = info.get('regularMarketPrice') or info.get('previousClose')
            
            if not current_price:
                return None
            
            # Get intraday data (7 days, 15-minute intervals)
            hist = ticker.history(period='7d', interval='15m')
            
            if hist.empty:
                # Fallback to hourly if 15m not available
                hist = ticker.history(period='7d', interval='1h')
            
            if hist.empty:
                return None
            
            return {
                'symbol': symbol,
                'asset_type': 'crypto',
                'current_price': float(current_price),
                'history': {
                    'close': hist['Close'].tolist(),
                    'high': hist['High'].tolist(),
                    'low': hist['Low'].tolist(),
                    'volume': hist['Volume'].tolist()
                },
                'volume_24h': float(hist['Volume'].iloc[-1]) if len(hist) > 0 else 0,
                'timeframe': '15m'
            }
        except Exception as e:
            logger.error(f"Error fetching crypto data: {str(e)}")
            return None

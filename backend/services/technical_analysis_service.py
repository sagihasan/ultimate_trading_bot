import ta
import pandas as pd
import numpy as np
from typing import Dict, Any
import logging

logger = logging.getLogger(__name__)

class TechnicalAnalysisService:
    """
    Service to calculate technical indicators.
    """
    
    def calculate_indicators(self, market_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Calculate all technical indicators.
        Returns dict with RSI, MACD, Bollinger Bands, EMA, and signals.
        """
        try:
            history = market_data['history']
            df = pd.DataFrame({
                'close': history['close'],
                'high': history['high'],
                'low': history['low'],
                'volume': history['volume']
            })
            
            if len(df) < 30:
                raise ValueError("Insufficient data for analysis")
            
            # RSI (14 periods)
            rsi_indicator = ta.momentum.RSIIndicator(close=df['close'], window=14)
            rsi = rsi_indicator.rsi().iloc[-1]
            
            # MACD
            macd_indicator = ta.trend.MACD(close=df['close'])
            macd = macd_indicator.macd().iloc[-1]
            macd_signal = macd_indicator.macd_signal().iloc[-1]
            macd_diff = macd_indicator.macd_diff().iloc[-1]
            
            # Bollinger Bands
            bollinger = ta.volatility.BollingerBands(close=df['close'], window=20, window_dev=2)
            bb_upper = bollinger.bollinger_hband().iloc[-1]
            bb_middle = bollinger.bollinger_mavg().iloc[-1]
            bb_lower = bollinger.bollinger_lband().iloc[-1]
            
            # EMA (Exponential Moving Averages)
            ema_12 = ta.trend.EMAIndicator(close=df['close'], window=12).ema_indicator().iloc[-1]
            ema_26 = ta.trend.EMAIndicator(close=df['close'], window=26).ema_indicator().iloc[-1]
            ema_50 = ta.trend.EMAIndicator(close=df['close'], window=50).ema_indicator().iloc[-1]
            
            # Volume analysis
            volume_sma = df['volume'].rolling(window=20).mean().iloc[-1]
            volume_ratio = df['volume'].iloc[-1] / volume_sma if volume_sma > 0 else 1
            
            # Support and Resistance (simplified)
            recent_highs = df['high'].tail(20)
            recent_lows = df['low'].tail(20)
            resistance = recent_highs.max()
            support = recent_lows.min()
            
            # Calculate trend signals
            trend_signal = self._calculate_trend_signal(
                rsi=rsi,
                macd_diff=macd_diff,
                ema_12=ema_12,
                ema_26=ema_26,
                current_price=df['close'].iloc[-1],
                bb_upper=bb_upper,
                bb_lower=bb_lower
            )
            
            return {
                'rsi': round(float(rsi), 2),
                'macd': {
                    'macd': round(float(macd), 4),
                    'signal': round(float(macd_signal), 4),
                    'histogram': round(float(macd_diff), 4)
                },
                'bollinger_bands': {
                    'upper': round(float(bb_upper), 2),
                    'middle': round(float(bb_middle), 2),
                    'lower': round(float(bb_lower), 2)
                },
                'ema': {
                    'ema_12': round(float(ema_12), 2),
                    'ema_26': round(float(ema_26), 2),
                    'ema_50': round(float(ema_50), 2)
                },
                'volume': {
                    'current': float(df['volume'].iloc[-1]),
                    'average': float(volume_sma),
                    'ratio': round(float(volume_ratio), 2)
                },
                'support_resistance': {
                    'support': round(float(support), 2),
                    'resistance': round(float(resistance), 2)
                },
                'trend_signal': trend_signal
            }
            
        except Exception as e:
            logger.error(f"Error calculating indicators: {str(e)}")
            raise
    
    def _calculate_trend_signal(self, rsi: float, macd_diff: float, ema_12: float, 
                               ema_26: float, current_price: float, bb_upper: float, 
                               bb_lower: float) -> str:
        """
        Calculate overall trend signal based on indicators.
        Returns: 'BULLISH', 'BEARISH', or 'NEUTRAL'
        """
        bullish_signals = 0
        bearish_signals = 0
        
        # RSI signals
        if rsi < 30:
            bullish_signals += 2  # Oversold
        elif rsi > 70:
            bearish_signals += 2  # Overbought
        elif rsi < 45:
            bullish_signals += 1
        elif rsi > 55:
            bearish_signals += 1
        
        # MACD signals
        if macd_diff > 0:
            bullish_signals += 2
        else:
            bearish_signals += 2
        
        # EMA signals
        if ema_12 > ema_26:
            bullish_signals += 1
        else:
            bearish_signals += 1
        
        # Bollinger Bands signals
        if current_price < bb_lower:
            bullish_signals += 1
        elif current_price > bb_upper:
            bearish_signals += 1
        
        # Determine overall signal
        if bullish_signals > bearish_signals + 1:
            return 'BULLISH'
        elif bearish_signals > bullish_signals + 1:
            return 'BEARISH'
        else:
            return 'NEUTRAL'

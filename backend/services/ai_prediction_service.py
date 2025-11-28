from emergentintegrations.llm.chat import LlmChat, UserMessage
import os
import json
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

class AIPredictionService:
    """
    Service to get AI-powered predictions using GPT-5.1.
    """
    
    def __init__(self):
        self.api_key = os.environ.get('EMERGENT_LLM_KEY')
        
    async def predict(self, symbol: str, asset_type: str, market_data: Dict[str, Any], 
                     indicators: Dict[str, Any]) -> str:
        """
        Get AI prediction for the symbol.
        Returns prediction text with direction and reasoning.
        """
        try:
            # Create chat instance
            chat = LlmChat(
                api_key=self.api_key,
                session_id=f"prediction_{symbol}",
                system_message="You are a professional trading analyst with expertise in technical analysis and market prediction. Provide concise, actionable insights."
            ).with_model("openai", "gpt-5.1")
            
            # Prepare analysis data
            current_price = market_data['current_price']
            rsi = indicators['rsi']
            macd = indicators['macd']
            bb = indicators['bollinger_bands']
            ema = indicators['ema']
            trend = indicators['trend_signal']
            
            # Create prediction prompt
            prompt = f"""
Analyze {symbol} ({asset_type}) for DAY TRADING opportunity (15-minute timeframe):

Current Price: ${current_price}

Technical Indicators:
- RSI: {rsi}
- MACD Histogram: {macd['histogram']}
- Price vs Bollinger Bands: Middle={bb['middle']}, Upper={bb['upper']}, Lower={bb['lower']}
- EMA12: {ema['ema_12']}, EMA26: {ema['ema_26']}, EMA50: {ema['ema_50']}
- Trend Signal: {trend}
- Volume Ratio: {indicators['volume']['ratio']}x average

Provide:
1. Trading Direction (LONG or SHORT)
2. Confidence Level (1-10)
3. Key Reasons (2-3 bullet points)
4. Risk Level (LOW/MEDIUM/HIGH)
5. HOLD POTENTIAL: If confidence >= 7, add "HOLD POTENTIAL: YES - Consider holding part of position for 1:3 target"

Format your response as:
DIRECTION: [LONG/SHORT]
CONFIDENCE: [1-10]
REASONS:
- [reason 1]
- [reason 2]
RISK: [LOW/MEDIUM/HIGH]
HOLD POTENTIAL: [YES/NO - with note if yes]
"""
            
            # Get AI prediction
            message = UserMessage(text=prompt)
            response = await chat.send_message(message)
            
            return response
            
        except Exception as e:
            logger.error(f"Error getting AI prediction: {str(e)}")
            # Return fallback prediction based on technical indicators
            return self._fallback_prediction(indicators)
    
    def _fallback_prediction(self, indicators: Dict[str, Any]) -> str:
        """
        Fallback prediction when AI is unavailable.
        """
        trend = indicators['trend_signal']
        rsi = indicators['rsi']
        
        if trend == 'BULLISH':
            direction = "LONG"
            confidence = 7 if rsi < 50 else 6
        elif trend == 'BEARISH':
            direction = "SHORT"
            confidence = 7 if rsi > 50 else 6
        else:
            direction = "NEUTRAL"
            confidence = 5
        
        return f"""
DIRECTION: {direction}
CONFIDENCE: {confidence}
REASONS:
- Technical indicators show {trend.lower()} trend
- RSI at {rsi} suggests {'oversold' if rsi < 30 else 'overbought' if rsi > 70 else 'neutral'} conditions
RISK: MEDIUM
(Note: AI prediction unavailable, using technical analysis only)
"""

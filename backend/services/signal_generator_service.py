import re
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

class SignalGeneratorService:
    """
    Service to generate trading signals with entry, stop loss, and take profit levels.
    """
    
    def generate_signal(self, symbol: str, asset_type: str, current_price: float,
                       indicators: Dict[str, Any], ai_prediction: str) -> Dict[str, Any]:
        """
        Generate complete trading signal with risk management.
        """
        try:
            # Parse AI prediction
            direction = self._extract_direction(ai_prediction)
            confidence = self._extract_confidence(ai_prediction)
            risk_level = self._extract_risk(ai_prediction)
            
            # Calculate entry, stop loss, and take profit
            if direction == 'LONG':
                entry_price = current_price
                stop_loss = self._calculate_stop_loss_long(current_price, indicators, risk_level)
                take_profit_1 = self._calculate_take_profit(entry_price, stop_loss, ratio=2.0)  # 1:2
                take_profit_2 = self._calculate_take_profit(entry_price, stop_loss, ratio=3.0)  # 1:3
                
            elif direction == 'SHORT':
                entry_price = current_price
                stop_loss = self._calculate_stop_loss_short(current_price, indicators, risk_level)
                take_profit_1 = self._calculate_take_profit_short(entry_price, stop_loss, ratio=2.0)
                take_profit_2 = self._calculate_take_profit_short(entry_price, stop_loss, ratio=3.0)
            else:
                # Neutral - no trade
                return self._neutral_signal(symbol, asset_type, current_price, indicators, ai_prediction)
            
            # Determine order type
            order_type = self._determine_order_type(direction, current_price, indicators)
            
            # Calculate time in trade
            time_in_trade = self._calculate_time_in_trade(indicators, direction)
            
            return {
                'symbol': symbol,
                'asset_type': asset_type,
                'direction': direction,
                'entry_price': round(entry_price, 2),
                'stop_loss': round(stop_loss, 2),
                'take_profit_1': round(take_profit_1, 2),
                'take_profit_2': round(take_profit_2, 2),
                'order_type': order_type,
                'confidence': confidence,
                'indicators': indicators,
                'ai_prediction': ai_prediction,
                'time_in_trade': time_in_trade
            }
            
        except Exception as e:
            logger.error(f"Error generating signal: {str(e)}")
            raise
    
    def _extract_direction(self, ai_prediction: str) -> str:
        """
        Extract trading direction from AI prediction.
        """
        prediction_upper = ai_prediction.upper()
        if 'DIRECTION: LONG' in prediction_upper or 'LONG' in prediction_upper.split('\n')[0]:
            return 'LONG'
        elif 'DIRECTION: SHORT' in prediction_upper or 'SHORT' in prediction_upper.split('\n')[0]:
            return 'SHORT'
        else:
            return 'NEUTRAL'
    
    def _extract_confidence(self, ai_prediction: str) -> float:
        """
        Extract confidence level from AI prediction.
        """
        match = re.search(r'CONFIDENCE:\s*(\d+)', ai_prediction, re.IGNORECASE)
        if match:
            return float(match.group(1)) / 10.0  # Convert to 0-1 scale
        return 0.5  # Default
    
    def _extract_risk(self, ai_prediction: str) -> str:
        """
        Extract risk level from AI prediction.
        """
        prediction_upper = ai_prediction.upper()
        if 'RISK: HIGH' in prediction_upper:
            return 'HIGH'
        elif 'RISK: LOW' in prediction_upper:
            return 'LOW'
        else:
            return 'MEDIUM'
    
    def _calculate_stop_loss_long(self, entry_price: float, indicators: Dict[str, Any], risk_level: str) -> float:
        """
        Calculate stop loss for long position.
        Uses support level or percentage-based.
        """
        support = indicators['support_resistance']['support']
        bb_lower = indicators['bollinger_bands']['lower']
        
        # Use the higher of support or BB lower as reference
        reference = max(support, bb_lower)
        
        # Apply risk multiplier
        risk_multipliers = {'LOW': 0.98, 'MEDIUM': 0.97, 'HIGH': 0.96}
        multiplier = risk_multipliers.get(risk_level, 0.97)
        
        # Stop loss is slightly below reference
        stop_loss = min(reference * 0.995, entry_price * multiplier)
        
        return stop_loss
    
    def _calculate_stop_loss_short(self, entry_price: float, indicators: Dict[str, Any], risk_level: str) -> float:
        """
        Calculate stop loss for short position.
        """
        resistance = indicators['support_resistance']['resistance']
        bb_upper = indicators['bollinger_bands']['upper']
        
        # Use the lower of resistance or BB upper as reference
        reference = min(resistance, bb_upper)
        
        # Apply risk multiplier
        risk_multipliers = {'LOW': 1.02, 'MEDIUM': 1.03, 'HIGH': 1.04}
        multiplier = risk_multipliers.get(risk_level, 1.03)
        
        # Stop loss is slightly above reference
        stop_loss = max(reference * 1.005, entry_price * multiplier)
        
        return stop_loss
    
    def _calculate_take_profit(self, entry_price: float, stop_loss: float, ratio: float) -> float:
        """
        Calculate take profit for long position based on risk/reward ratio.
        """
        risk = abs(entry_price - stop_loss)
        take_profit = entry_price + (risk * ratio)
        return take_profit
    
    def _calculate_take_profit_short(self, entry_price: float, stop_loss: float, ratio: float) -> float:
        """
        Calculate take profit for short position based on risk/reward ratio.
        """
        risk = abs(stop_loss - entry_price)
        take_profit = entry_price - (risk * ratio)
        return max(take_profit, entry_price * 0.5)  # Safety minimum
    
    def _determine_order_type(self, direction: str, current_price: float, indicators: Dict[str, Any]) -> str:
        """
        Determine the best order type based on market conditions.
        """
        rsi = indicators['rsi']
        trend = indicators['trend_signal']
        volume_ratio = indicators['volume']['ratio']
        
        # High volume and strong trend = MARKET order
        if volume_ratio > 1.5 and trend != 'NEUTRAL':
            return 'MARKET'
        
        # Extreme RSI = LIMIT order (wait for better price)
        if (direction == 'LONG' and rsi < 35) or (direction == 'SHORT' and rsi > 65):
            return 'LIMIT'
        
        # Moderate conditions = STOP_LIMIT (wait for confirmation)
        if trend == 'NEUTRAL' or volume_ratio < 0.8:
            return 'STOP_LIMIT'
        
        # Default to LIMIT
        return 'LIMIT'
    
    def _calculate_time_in_trade(self, indicators: Dict[str, Any], direction: str) -> str:
        """
        Calculate recommended time to hold position based on indicators.
        Returns string like "2-4 שעות" or "4-6 שעות"
        """
        rsi = indicators['rsi']
        macd_histogram = indicators['macd']['histogram']
        volume_ratio = indicators['volume']['ratio']
        
        # Base time calculation
        base_hours = 3
        
        # RSI factor - extreme values need more time
        if (direction == 'LONG' and rsi < 35) or (direction == 'SHORT' and rsi > 65):
            base_hours += 2  # Strong setup, hold longer
        elif (direction == 'LONG' and rsi > 45) or (direction == 'SHORT' and rsi < 55):
            base_hours -= 1  # Weaker setup, exit faster
        
        # MACD factor - strong momentum
        if abs(macd_histogram) > 500:  # Strong momentum
            base_hours += 1
        elif abs(macd_histogram) < 100:  # Weak momentum
            base_hours -= 1
        
        # Volume factor
        if volume_ratio > 1.5:  # High volume
            base_hours -= 1  # Quick move expected
        elif volume_ratio < 0.8:  # Low volume
            base_hours += 1  # Slower move expected
        
        # Ensure minimum 1 hour
        base_hours = max(1, base_hours)
        
        # Create range
        min_hours = base_hours
        max_hours = base_hours + 2
        
        return f"{min_hours}-{max_hours} שעות"
    
    def _neutral_signal(self, symbol: str, asset_type: str, current_price: float,
                       indicators: Dict[str, Any], ai_prediction: str) -> Dict[str, Any]:
        """
        Generate neutral signal (no trade recommendation).
        """
        return {
            'symbol': symbol,
            'asset_type': asset_type,
            'direction': 'NEUTRAL',
            'entry_price': round(current_price, 2),
            'stop_loss': 0.0,
            'take_profit_1': 0.0,
            'take_profit_2': None,
            'order_type': 'NONE',
            'confidence': 0.0,
            'indicators': indicators,
            'ai_prediction': ai_prediction,
            'time_in_trade': None
        }

import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

class RiskCalculatorService:
    """
    Service to calculate position size and risk management parameters.
    """
    
    def calculate_position(
        self,
        account_size: float,
        risk_percentage: float,
        entry_price: float,
        stop_loss: float,
        leverage: float = 1.0
    ) -> Dict[str, Any]:
        """
        Calculate position size and risk parameters.
        
        Args:
            account_size: Total account balance
            risk_percentage: Risk per trade (e.g., 2 = 2%)
            entry_price: Entry price per unit
            stop_loss: Stop loss price per unit
            leverage: Trading leverage (default 1x)
            
        Returns:
            Dict with position size, risk amount, potential profits, etc.
        """
        try:
            # Calculate risk amount in dollars
            risk_amount = account_size * (risk_percentage / 100)
            
            # Calculate price difference (risk per unit)
            price_difference = abs(entry_price - stop_loss)
            
            # Calculate position size (number of units)
            if price_difference > 0:
                position_size = risk_amount / price_difference
            else:
                position_size = 0
            
            # Calculate total position value
            position_value = position_size * entry_price
            
            # Apply leverage
            margin_required = position_value / leverage
            
            # Calculate if position is within account limits
            is_valid = margin_required <= account_size
            
            return {
                "account_size": round(account_size, 2),
                "risk_percentage": risk_percentage,
                "risk_amount": round(risk_amount, 2),
                "entry_price": round(entry_price, 2),
                "stop_loss": round(stop_loss, 2),
                "position_size": round(position_size, 2),
                "position_value": round(position_value, 2),
                "margin_required": round(margin_required, 2),
                "leverage": leverage,
                "is_valid": is_valid,
                "warning": None if is_valid else "חשבון קטן מדי למסחר הזה"
            }
            
        except Exception as e:
            logger.error(f"Error calculating position: {str(e)}")
            raise
    
    def calculate_profit_targets(
        self,
        entry_price: float,
        stop_loss: float,
        position_size: float,
        direction: str = "LONG"
    ) -> Dict[str, Any]:
        """
        Calculate take profit levels based on risk/reward ratios.
        """
        try:
            risk_per_unit = abs(entry_price - stop_loss)
            
            if direction == "LONG":
                tp_1_2 = entry_price + (risk_per_unit * 2)  # 1:2 ratio
                tp_1_3 = entry_price + (risk_per_unit * 3)  # 1:3 ratio
            else:  # SHORT
                tp_1_2 = entry_price - (risk_per_unit * 2)
                tp_1_3 = entry_price - (risk_per_unit * 3)
            
            # Calculate potential profits
            risk_amount = risk_per_unit * position_size
            profit_1_2 = risk_per_unit * 2 * position_size
            profit_1_3 = risk_per_unit * 3 * position_size
            
            return {
                "risk_amount": round(risk_amount, 2),
                "take_profit_1_2": {
                    "price": round(tp_1_2, 2),
                    "profit": round(profit_1_2, 2),
                    "roi": "200%"
                },
                "take_profit_1_3": {
                    "price": round(tp_1_3, 2),
                    "profit": round(profit_1_3, 2),
                    "roi": "300%"
                },
                "risk_reward_ratio": "1:2 ו-1:3"
            }
            
        except Exception as e:
            logger.error(f"Error calculating profit targets: {str(e)}")
            raise

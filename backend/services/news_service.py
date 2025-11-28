import aiohttp
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone, timedelta
import yfinance as yf

logger = logging.getLogger(__name__)

class NewsService:
    """
    Service to check economic calendar, earnings, and news for trading safety.
    """
    
    def __init__(self):
        self.economic_events_cache = {}
        self.earnings_cache = {}
    
    async def check_symbol_safety(self, symbol: str, asset_type: str) -> Dict[str, Any]:
        """
        Check if it's safe to trade a symbol based on news, earnings, and events.
        Returns dict with safety_level, warnings, and details.
        """
        try:
            warnings = []
            safety_level = "SAFE"  # SAFE, CAUTION, DANGER
            
            # Check earnings (only for stocks)
            if asset_type == "stock":
                earnings_warning = await self._check_earnings(symbol)
                if earnings_warning:
                    warnings.append(earnings_warning)
                    safety_level = "CAUTION"
            
            # Check recent news sentiment
            news_warning = await self._check_news_sentiment(symbol, asset_type)
            if news_warning:
                warnings.append(news_warning)
                if "דרמטי" in news_warning or "משבר" in news_warning:
                    safety_level = "DANGER"
                elif safety_level == "SAFE":
                    safety_level = "CAUTION"
            
            return {
                "symbol": symbol,
                "safety_level": safety_level,
                "warnings": warnings,
                "safe_to_trade": safety_level != "DANGER",
                "checked_at": datetime.now(timezone.utc).isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error checking symbol safety: {str(e)}")
            return {
                "symbol": symbol,
                "safety_level": "SAFE",
                "warnings": [],
                "safe_to_trade": True,
                "checked_at": datetime.now(timezone.utc).isoformat()
            }
    
    async def _check_earnings(self, symbol: str) -> Optional[str]:
        """
        Check if symbol has earnings report today.
        """
        try:
            ticker = yf.Ticker(symbol)
            
            # Get earnings dates
            earnings_dates = ticker.get_earnings_dates(limit=5)
            
            if earnings_dates is not None and not earnings_dates.empty:
                today = datetime.now(timezone.utc).date()
                
                for date in earnings_dates.index:
                    earnings_date = date.date() if hasattr(date, 'date') else date
                    
                    # Check if earnings is today or within 24 hours
                    if earnings_date == today or abs((earnings_date - today).days) <= 1:
                        return f"⚠️ {symbol} דוח רווחים היום - תנודתיות גבוהה צפויה"
            
            return None
            
        except Exception as e:
            logger.error(f"Error checking earnings for {symbol}: {str(e)}")
            return None
    
    async def _check_news_sentiment(self, symbol: str, asset_type: str) -> Optional[str]:
        """
        Check recent news and analyze sentiment.
        """
        try:
            ticker = yf.Ticker(f"{symbol}-USD" if asset_type == "crypto" else symbol)
            
            # Get recent news
            news = ticker.news
            
            if news and len(news) > 0:
                # Check last 5 news items
                recent_news = news[:5]
                
                # Look for dramatic keywords
                dramatic_keywords = [
                    "crash", "collapse", "plunge", "surge", "soar", 
                    "investigate", "lawsuit", "fraud", "hack", "breach",
                    "קריסה", "מפולת", "זינוק", "צלילה"
                ]
                
                for item in recent_news:
                    title = item.get('title', '').lower()
                    
                    # Check for dramatic news
                    for keyword in dramatic_keywords:
                        if keyword in title:
                            return f"🔴 חדשות דרמטיות: {item.get('title', '')[:80]}..."
                
                # Check for very recent news (last 2 hours)
                now = datetime.now(timezone.utc)
                for item in recent_news[:2]:
                    pub_date = item.get('providerPublishTime')
                    if pub_date:
                        news_time = datetime.fromtimestamp(pub_date, tz=timezone.utc)
                        time_diff = (now - news_time).total_seconds() / 3600  # hours
                        
                        if time_diff < 2:
                            return f"📰 חדשות טריות (לפני {int(time_diff * 60)} דקות) - בדוק לפני כניסה"
            
            return None
            
        except Exception as e:
            logger.error(f"Error checking news for {symbol}: {str(e)}")
            return None
    
    async def get_economic_calendar_today(self) -> List[Dict[str, Any]]:
        """
        Get today's important economic events.
        Returns simplified list of major events.
        """
        try:
            # For MVP, return known major economic events
            # In production, integrate with Economic Calendar API
            
            today = datetime.now(timezone.utc)
            day_of_week = today.weekday()  # 0 = Monday
            
            events = []
            
            # Wednesday - Fed announcements (usually 14:00 EST = 21:00 Israel)
            if day_of_week == 2:  # Wednesday
                events.append({
                    "time": "21:00",
                    "event": "החלטת ריבית פדרל ריזרב (אם מתוזמן)",
                    "impact": "HIGH",
                    "currency": "USD"
                })
            
            # Friday - Employment data (usually 8:30 EST = 15:30 Israel)
            if day_of_week == 4:  # Friday
                events.append({
                    "time": "15:30",
                    "event": "נתוני תעסוקה אמריקאים (NFP)",
                    "impact": "HIGH",
                    "currency": "USD"
                })
            
            # Daily - Market open/close warnings
            events.append({
                "time": "16:30",
                "event": "פתיחת שוק האמריקאי",
                "impact": "MEDIUM",
                "currency": "USD"
            })
            
            events.append({
                "time": "23:00",
                "event": "סגירת שוק האמריקאי",
                "impact": "MEDIUM",
                "currency": "USD"
            })
            
            return events
            
        except Exception as e:
            logger.error(f"Error getting economic calendar: {str(e)}")
            return []
    
    def get_safety_badge(self, safety_level: str) -> Dict[str, str]:
        """
        Get UI badge info for safety level.
        """
        badges = {
            "SAFE": {
                "text": "✅ בטוח למסחר",
                "color": "green",
                "description": "אין אירועים חשובים"
            },
            "CAUTION": {
                "text": "⚠️ זהירות",
                "color": "yellow",
                "description": "יש אירועים - סחור בזהירות"
            },
            "DANGER": {
                "text": "🔴 המתן",
                "color": "red",
                "description": "אירוע משמעותי - המתן לאחר האירוע"
            }
        }
        return badges.get(safety_level, badges["SAFE"])

from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone

# Import services
from services.market_data_service import MarketDataService
from services.technical_analysis_service import TechnicalAnalysisService
from services.ai_prediction_service import AIPredictionService
from services.signal_generator_service import SignalGeneratorService
from services.pine_script_generator import PineScriptGenerator
from services.news_service import NewsService
from services.risk_calculator_service import RiskCalculatorService
from services.portfolio_service import PortfolioService
from education_content import EDUCATION_CONTENT, TRADING_GUIDE

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app
app = FastAPI(title="Trading Forecast API")
api_router = APIRouter(prefix="/api")

# Initialize services
market_service = MarketDataService()
technical_service = TechnicalAnalysisService()
ai_service = AIPredictionService()
signal_service = SignalGeneratorService()
pine_service = PineScriptGenerator()
news_service = NewsService()
risk_calculator = RiskCalculatorService()
portfolio_service = PortfolioService()

# Models
class AnalyzeRequest(BaseModel):
    symbol: str
    asset_type: str  # 'stock' or 'crypto'

class Signal(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    symbol: str
    asset_type: str
    direction: str  # 'LONG' or 'SHORT'
    entry_price: float
    stop_loss: float
    take_profit_1: float  # 1:2 ratio
    take_profit_2: Optional[float] = None  # 1:3 ratio
    order_type: str  # 'MARKET', 'LIMIT', 'STOP', 'STOP_LIMIT'
    confidence: float
    indicators: Dict[str, Any]
    ai_prediction: str
    is_daily_best: Optional[bool] = False
    time_in_trade: Optional[str] = None  # Recommended time to hold position
    news_check: Optional[Dict[str, Any]] = None  # News safety check
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class WatchlistItem(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    symbol: str
    asset_type: str
    last_price: Optional[float] = None
    last_signal: Optional[str] = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class WatchlistAdd(BaseModel):
    symbol: str
    asset_type: str

class RiskCalculation(BaseModel):
    account_size: float
    risk_percentage: float = 2.0
    entry_price: float
    stop_loss: float
    leverage: float = 1.0

class TradeJournalEntry(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    symbol: str
    asset_type: str
    direction: str
    entry_price: float
    stop_loss: float
    take_profit_1: float
    take_profit_2: Optional[float] = None
    position_size: float
    entry_date: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    exit_date: Optional[datetime] = None
    exit_price: Optional[float] = None
    result: Optional[str] = None  # 'WIN', 'LOSS', 'NEUTRAL', 'OPEN'
    profit_loss: Optional[float] = None
    notes: Optional[str] = None
    is_paper_trade: bool = True  # Default to paper trading

class PortfolioTransaction(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    type: str  # 'INITIAL', 'DEPOSIT', 'WITHDRAWAL'
    amount: float
    is_paper_trade: bool = True
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    notes: Optional[str] = None

# Routes
@api_router.get("/")
async def root():
    return {"message": "Trading Forecast API", "status": "active"}

@api_router.post("/analyze", response_model=Signal)
async def analyze_symbol(request: AnalyzeRequest):
    """
    Analyze a symbol with technical indicators and AI prediction.
    Returns a complete trading signal.
    """
    try:
        symbol = request.symbol.upper()
        asset_type = request.asset_type.lower()
        
        # 1. Get market data
        market_data = await market_service.get_market_data(symbol, asset_type)
        if not market_data:
            raise HTTPException(status_code=404, detail="Symbol not found or data unavailable")
        
        # 2. Calculate technical indicators
        indicators = technical_service.calculate_indicators(market_data)
        
        # 3. Get AI prediction
        ai_prediction = await ai_service.predict(symbol, asset_type, market_data, indicators)
        
        # 4. Check news safety
        news_check = await news_service.check_symbol_safety(symbol, asset_type)
        
        # 5. Generate trading signal
        signal_data = signal_service.generate_signal(
            symbol=symbol,
            asset_type=asset_type,
            current_price=market_data['current_price'],
            indicators=indicators,
            ai_prediction=ai_prediction
        )
        
        # Add news check to signal
        signal_data['news_check'] = news_check
        
        # Create signal object
        signal = Signal(**signal_data)
        
        # Save to database
        doc = signal.model_dump()
        doc['timestamp'] = doc['timestamp'].isoformat()
        await db.signals.insert_one(doc)
        
        return signal
        
    except Exception as e:
        logging.error(f"Error analyzing symbol: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/signals/{symbol}", response_model=List[Signal])
async def get_signals(symbol: str, limit: int = 10):
    """
    Get historical signals for a symbol.
    """
    try:
        signals = await db.signals.find(
            {"symbol": symbol.upper()}, 
            {"_id": 0}
        ).sort("timestamp", -1).limit(limit).to_list(limit)
        
        # Convert ISO strings back to datetime
        for sig in signals:
            if isinstance(sig['timestamp'], str):
                sig['timestamp'] = datetime.fromisoformat(sig['timestamp'])
        
        return signals
    except Exception as e:
        logging.error(f"Error getting signals: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/watchlist", response_model=WatchlistItem)
async def add_to_watchlist(item: WatchlistAdd):
    """
    Add a symbol to watchlist.
    """
    try:
        # Check if already exists
        existing = await db.watchlist.find_one({
            "symbol": item.symbol.upper(),
            "asset_type": item.asset_type.lower()
        })
        
        if existing:
            raise HTTPException(status_code=400, detail="Symbol already in watchlist")
        
        watchlist_item = WatchlistItem(
            symbol=item.symbol.upper(),
            asset_type=item.asset_type.lower()
        )
        
        doc = watchlist_item.model_dump()
        doc['timestamp'] = doc['timestamp'].isoformat()
        await db.watchlist.insert_one(doc)
        
        return watchlist_item
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error adding to watchlist: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/watchlist", response_model=List[WatchlistItem])
async def get_watchlist():
    """
    Get all watchlist items.
    """
    try:
        items = await db.watchlist.find({}, {"_id": 0}).to_list(1000)
        
        for item in items:
            if isinstance(item['timestamp'], str):
                item['timestamp'] = datetime.fromisoformat(item['timestamp'])
        
        return items
    except Exception as e:
        logging.error(f"Error getting watchlist: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.delete("/watchlist/{symbol}/{asset_type}")
async def remove_from_watchlist(symbol: str, asset_type: str):
    """
    Remove a symbol from watchlist.
    """
    try:
        result = await db.watchlist.delete_one({
            "symbol": symbol.upper(),
            "asset_type": asset_type.lower()
        })
        
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Symbol not found in watchlist")
        
        return {"message": "Removed from watchlist"}
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error removing from watchlist: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/pine-script/{symbol}")
async def get_pine_script(symbol: str):
    """
    Generate Pine Script code for a symbol's strategy.
    """
    try:
        # Get latest signal for the symbol
        signal = await db.signals.find_one(
            {"symbol": symbol.upper()},
            {"_id": 0}
        , sort=[("timestamp", -1)])
        
        if not signal:
            raise HTTPException(status_code=404, detail="No signals found for this symbol")
        
        # Generate Pine Script
        pine_code = pine_service.generate(symbol.upper(), signal)
        
        return {"symbol": symbol.upper(), "pine_script": pine_code}
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error generating Pine Script: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/economic-calendar")
async def get_economic_calendar():
    """
    Get today's economic calendar events.
    """
    try:
        events = await news_service.get_economic_calendar_today()
        return {"events": events, "date": datetime.now(timezone.utc).strftime("%Y-%m-%d")}
    except Exception as e:
        logger.error(f"Error getting economic calendar: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/news-check/{symbol}")
async def check_news_safety(symbol: str, asset_type: str = "crypto"):
    """
    Check news safety for a specific symbol.
    """
    try:
        safety_check = await news_service.check_symbol_safety(symbol.upper(), asset_type)
        return safety_check
    except Exception as e:
        logger.error(f"Error checking news safety: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/risk-calculator")
async def calculate_risk(calc: RiskCalculation):
    """
    Calculate position size and risk parameters.
    """
    try:
        position_calc = risk_calculator.calculate_position(
            account_size=calc.account_size,
            risk_percentage=calc.risk_percentage,
            entry_price=calc.entry_price,
            stop_loss=calc.stop_loss,
            leverage=calc.leverage
        )
        
        # Determine direction
        direction = "LONG" if calc.entry_price < calc.stop_loss else "SHORT"
        
        # Calculate profit targets
        profit_targets = risk_calculator.calculate_profit_targets(
            entry_price=calc.entry_price,
            stop_loss=calc.stop_loss,
            position_size=position_calc['position_size'],
            direction=direction
        )
        
        return {
            "position": position_calc,
            "profit_targets": profit_targets,
            "direction": direction
        }
    except Exception as e:
        logger.error(f"Error in risk calculator: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/journal")
async def add_journal_entry(entry: TradeJournalEntry):
    """
    Add a trade to journal.
    """
    try:
        doc = entry.model_dump()
        doc['entry_date'] = doc['entry_date'].isoformat()
        if doc.get('exit_date'):
            doc['exit_date'] = doc['exit_date'].isoformat()
        
        await db.trade_journal.insert_one(doc)
        return {"message": "העסקה נוספה ליומן", "id": entry.id}
    except Exception as e:
        logger.error(f"Error adding journal entry: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/journal", response_model=List[TradeJournalEntry])
async def get_journal(is_paper_trade: Optional[bool] = None, limit: int = 50):
    """
    Get trade journal entries.
    """
    try:
        query = {}
        if is_paper_trade is not None:
            query['is_paper_trade'] = is_paper_trade
        
        entries = await db.trade_journal.find(query, {"_id": 0}).sort("entry_date", -1).limit(limit).to_list(limit)
        
        # Convert ISO strings back to datetime
        for entry in entries:
            if isinstance(entry['entry_date'], str):
                entry['entry_date'] = datetime.fromisoformat(entry['entry_date'])
            if entry.get('exit_date') and isinstance(entry['exit_date'], str):
                entry['exit_date'] = datetime.fromisoformat(entry['exit_date'])
        
        return entries
    except Exception as e:
        logger.error(f"Error getting journal: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/journal/stats")
async def get_journal_stats(is_paper_trade: Optional[bool] = None):
    """
    Get trading statistics from journal.
    """
    try:
        query = {}
        if is_paper_trade is not None:
            query['is_paper_trade'] = is_paper_trade
        
        all_entries = await db.trade_journal.find(query, {"_id": 0}).to_list(1000)
        
        total_trades = len(all_entries)
        if total_trades == 0:
            return {
                "total_trades": 0,
                "win_rate": 0,
                "total_profit_loss": 0,
                "average_win": 0,
                "average_loss": 0,
                "largest_win": 0,
                "largest_loss": 0
            }
        
        wins = [e for e in all_entries if e.get('result') == 'WIN']
        losses = [e for e in all_entries if e.get('result') == 'LOSS']
        
        total_profit_loss = sum(e.get('profit_loss', 0) for e in all_entries if e.get('profit_loss'))
        
        win_profits = [e.get('profit_loss', 0) for e in wins if e.get('profit_loss')]
        loss_amounts = [e.get('profit_loss', 0) for e in losses if e.get('profit_loss')]
        
        return {
            "total_trades": total_trades,
            "wins": len(wins),
            "losses": len(losses),
            "win_rate": round((len(wins) / total_trades * 100), 2) if total_trades > 0 else 0,
            "total_profit_loss": round(total_profit_loss, 2),
            "average_win": round(sum(win_profits) / len(win_profits), 2) if win_profits else 0,
            "average_loss": round(sum(loss_amounts) / len(loss_amounts), 2) if loss_amounts else 0,
            "largest_win": round(max(win_profits), 2) if win_profits else 0,
            "largest_loss": round(min(loss_amounts), 2) if loss_amounts else 0
        }
    except Exception as e:
        logger.error(f"Error getting journal stats: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/education")
async def get_education_content():
    """
    Get all education content.
    """
    return {"content": EDUCATION_CONTENT, "guide": TRADING_GUIDE}

@api_router.get("/education/{topic}")
async def get_education_topic(topic: str):
    """
    Get specific education topic.
    """
    if topic in EDUCATION_CONTENT:
        return EDUCATION_CONTENT[topic]
    raise HTTPException(status_code=404, detail="Topic not found")

@api_router.post("/portfolio/transaction")
async def add_portfolio_transaction(transaction: PortfolioTransaction):
    """
    Add portfolio transaction (deposit, withdrawal, initial).
    """
    try:
        doc = transaction.model_dump()
        doc['timestamp'] = doc['timestamp'].isoformat()
        await db.portfolio_transactions.insert_one(doc)
        return {"message": "העסקה נוספה", "id": transaction.id}
    except Exception as e:
        logger.error(f"Error adding transaction: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/portfolio/stats")
async def get_portfolio_stats(is_paper_trade: bool = True):
    """
    Get portfolio statistics.
    """
    try:
        stats = await portfolio_service.get_portfolio_stats(db, is_paper_trade)
        return stats
    except Exception as e:
        logger.error(f"Error getting portfolio stats: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/portfolio/auto-scaling")
async def check_auto_scaling():
    """
    Check if ready for auto-scaling (real trading only).
    """
    try:
        result = await portfolio_service.check_auto_scaling(db)
        return result
    except Exception as e:
        logger.error(f"Error checking auto-scaling: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/personal-learning")
async def get_personal_learning():
    """
    Get personalized trading insights based on history.
    """
    try:
        insights = await portfolio_service.apply_personal_learning(db)
        return insights
    except Exception as e:
        logger.error(f"Error getting personal learning: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/daily-best-signal")
async def get_daily_best_signal():
    """
    Scan the entire market and return the best trading signal of the day.
    Scans TOP 50 symbols (20 crypto + 30 stocks).
    """
    try:
        # Check if we have a cached result from today (24 hour cache)
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        cached = await db.daily_best_signal.find_one(
            {"date": today},
            {"_id": 0}
        )
        
        if cached:
            # Return cached result with scan time info
            return {
                "crypto_signal": Signal(**cached['crypto_signal']) if cached.get('crypto_signal') else None,
                "stock_signal": Signal(**cached['stock_signal']) if cached.get('stock_signal') else None,
                "scanned_crypto": cached.get('scanned_crypto', 0),
                "scanned_stocks": cached.get('scanned_stocks', 0),
                "total_symbols": cached.get('total_symbols', 0),
                "cached_at": cached.get('cached_at'),
                "from_cache": True
            }
        
        # TOP 25 CRYPTO - Most popular and liquid
        crypto_symbols = [
            "BTC", "ETH", "BNB", "SOL", "XRP", "ADA", "DOGE", "AVAX", "DOT", "MATIC",
            "SHIB", "UNI", "LINK", "LTC", "ATOM", "APT", "ARB", "NEAR", "ICP", "STX",
            "INJ", "FTM", "AAVE", "MKR", "GRT"
        ]
        
        # TOP 25 STOCKS - Most traded and liquid
        stock_symbols = [
            # Tech Giants
            "AAPL", "MSFT", "GOOGL", "AMZN", "META", "NVDA", "TSLA", "NFLX",
            # Mega Cap Tech
            "AVGO", "ORCL", "ADBE", "CRM", "INTC", "AMD",
            # Finance
            "JPM", "BAC", "V", "MA",
            # Consumer & Healthcare
            "WMT", "COST", "UNH", "JNJ",
            # Other
            "DIS", "KO", "PEP"
        ]
        
        all_signals = []
        
        # Scan all symbols
        import asyncio
        
        async def analyze_symbol(symbol, asset_type):
            try:
                # Check news safety first
                news_check = await news_service.check_symbol_safety(symbol, asset_type)
                
                # Skip symbols with DANGER level (earnings, dramatic news)
                if news_check['safety_level'] == 'DANGER':
                    logger.info(f"Skipping {symbol} due to news safety: {news_check.get('warnings')}")
                    return None
                
                market_data = await market_service.get_market_data(symbol, asset_type)
                if not market_data:
                    return None
                
                indicators = technical_service.calculate_indicators(market_data)
                ai_prediction = await ai_service.predict(symbol, asset_type, market_data, indicators)
                
                signal_data = signal_service.generate_signal(
                    symbol=symbol,
                    asset_type=asset_type,
                    current_price=market_data['current_price'],
                    indicators=indicators,
                    ai_prediction=ai_prediction
                )
                
                # Add news check
                signal_data['news_check'] = news_check
                
                # Only return non-neutral signals with safe/caution level
                if signal_data['direction'] != 'NEUTRAL':
                    return signal_data
                return None
            except Exception as e:
                logger.error(f"Error analyzing {symbol}: {str(e)}")
                return None
        
        # Analyze crypto
        crypto_tasks = [analyze_symbol(sym, "crypto") for sym in crypto_symbols]
        crypto_results = await asyncio.gather(*crypto_tasks)
        all_signals.extend([s for s in crypto_results if s])
        
        # Analyze stocks
        stock_tasks = [analyze_symbol(sym, "stock") for sym in stock_symbols]
        stock_results = await asyncio.gather(*stock_tasks)
        all_signals.extend([s for s in stock_results if s])
        
        if not all_signals:
            raise HTTPException(status_code=404, detail="No quality signals found today")
        
        # Separate crypto and stock signals
        crypto_signals = [s for s in all_signals if s['asset_type'] == 'crypto']
        stock_signals = [s for s in all_signals if s['asset_type'] == 'stock']
        
        def score_signal(s):
            return (
                s['confidence'] * 100 +  # Confidence weight
                (abs(s['take_profit_2'] - s['entry_price']) / abs(s['entry_price'] - s['stop_loss']) * 10 if s.get('take_profit_2') else 0)
            )
        
        # Find best crypto signal
        best_crypto = None
        if crypto_signals:
            best_crypto_data = max(crypto_signals, key=score_signal)
            best_crypto_data['is_daily_best'] = True
            best_crypto = Signal(**best_crypto_data)
            
            # Save to database
            doc = best_crypto.model_dump()
            doc['timestamp'] = doc['timestamp'].isoformat()
            doc['is_daily_best'] = True
            await db.signals.insert_one(doc)
        
        # Find best stock signal
        best_stock = None
        if stock_signals:
            best_stock_data = max(stock_signals, key=score_signal)
            best_stock_data['is_daily_best'] = True
            best_stock = Signal(**best_stock_data)
            
            # Save to database
            doc = best_stock.model_dump()
            doc['timestamp'] = doc['timestamp'].isoformat()
            doc['is_daily_best'] = True
            await db.signals.insert_one(doc)
        
        # Cache result for 24 hours (today's date)
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        cache_doc = {
            "date": today,
            "crypto_signal": best_crypto.model_dump() if best_crypto else None,
            "stock_signal": best_stock.model_dump() if best_stock else None,
            "scanned_crypto": len(crypto_signals),
            "scanned_stocks": len(stock_signals),
            "total_symbols": len(crypto_symbols) + len(stock_symbols),
            "cached_at": datetime.now(timezone.utc).isoformat()
        }
        await db.daily_best_signal.replace_one(
            {"date": today},
            cache_doc,
            upsert=True
        )
        
        return {
            "crypto_signal": best_crypto,
            "stock_signal": best_stock,
            "scanned_crypto": len(crypto_signals),
            "scanned_stocks": len(stock_signals),
            "total_symbols": len(crypto_symbols) + len(stock_symbols),
            "cached_at": datetime.now(timezone.utc).isoformat(),
            "from_cache": False
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error finding best signal: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Include router
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()

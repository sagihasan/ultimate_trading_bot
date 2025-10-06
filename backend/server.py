from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Any
import uuid
from datetime import datetime, timezone
import yfinance as yf
import pandas as pd
import numpy as np
import talib as ta
from emergentintegrations.llm.chat import LlmChat, UserMessage
from newsapi import NewsApiClient
import requests
import pandas_datareader.data as web
from bs4 import BeautifulSoup
import asyncio
from concurrent.futures import ThreadPoolExecutor
import time
from statistics import mean, stdev

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Initialize LLM Chat
llm_api_key = os.environ.get('EMERGENT_LLM_KEY')

# Stock Universe Management
def get_sp500_stocks() -> List[Dict[str, str]]:
    """Get all S&P 500 stocks"""
    try:
        # Using a reliable source for S&P 500 list
        url = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
        response = requests.get(url)
        soup = BeautifulSoup(response.content, 'html.parser')
        
        table = soup.find('table', {'class': 'wikitable sortable'})
        stocks = []
        
        if table:
            rows = table.find_all('tr')[1:]  # Skip header
            for row in rows[:100]:  # Limit to first 100 for performance
                cells = row.find_all('td')
                if len(cells) >= 2:
                    symbol = cells[0].text.strip()
                    name = cells[1].text.strip()
                    sector = cells[3].text.strip() if len(cells) > 3 else "Unknown"
                    stocks.append({
                        'symbol': symbol,
                        'name': name,
                        'sector': sector,
                        'exchange': 'NYSE/NASDAQ'
                    })
        
        return stocks
    except Exception as e:
        logging.error(f"Error getting S&P 500 stocks: {e}")
        return []

def get_nasdaq_100_stocks() -> List[Dict[str, str]]:
    """Get NASDAQ 100 stocks"""
    try:
        # Common NASDAQ 100 stocks
        nasdaq_stocks = [
            {'symbol': 'AAPL', 'name': 'Apple Inc.', 'sector': 'Technology'},
            {'symbol': 'MSFT', 'name': 'Microsoft Corporation', 'sector': 'Technology'},
            {'symbol': 'AMZN', 'name': 'Amazon.com Inc.', 'sector': 'Consumer Discretionary'},
            {'symbol': 'NVDA', 'name': 'NVIDIA Corporation', 'sector': 'Technology'},
            {'symbol': 'GOOGL', 'name': 'Alphabet Inc.', 'sector': 'Technology'},
            {'symbol': 'META', 'name': 'Meta Platforms Inc.', 'sector': 'Technology'},
            {'symbol': 'TSLA', 'name': 'Tesla Inc.', 'sector': 'Consumer Discretionary'},
            {'symbol': 'AVGO', 'name': 'Broadcom Inc.', 'sector': 'Technology'},
            {'symbol': 'COST', 'name': 'Costco Wholesale Corporation', 'sector': 'Consumer Staples'},
            {'symbol': 'NFLX', 'name': 'Netflix Inc.', 'sector': 'Communication Services'},
            {'symbol': 'ADBE', 'name': 'Adobe Inc.', 'sector': 'Technology'},
            {'symbol': 'PEP', 'name': 'PepsiCo Inc.', 'sector': 'Consumer Staples'},
            {'symbol': 'TMUS', 'name': 'T-Mobile US Inc.', 'sector': 'Communication Services'},
            {'symbol': 'CSCO', 'name': 'Cisco Systems Inc.', 'sector': 'Technology'},
            {'symbol': 'AMD', 'name': 'Advanced Micro Devices Inc.', 'sector': 'Technology'},
            {'symbol': 'INTC', 'name': 'Intel Corporation', 'sector': 'Technology'},
            {'symbol': 'CMCSA', 'name': 'Comcast Corporation', 'sector': 'Communication Services'},
            {'symbol': 'TXN', 'name': 'Texas Instruments Incorporated', 'sector': 'Technology'},
            {'symbol': 'QCOM', 'name': 'QUALCOMM Incorporated', 'sector': 'Technology'},
            {'symbol': 'AMGN', 'name': 'Amgen Inc.', 'sector': 'Healthcare'},
            {'symbol': 'HON', 'name': 'Honeywell International Inc.', 'sector': 'Industrials'},
            {'symbol': 'AMAT', 'name': 'Applied Materials Inc.', 'sector': 'Technology'},
            {'symbol': 'PANW', 'name': 'Palo Alto Networks Inc.', 'sector': 'Technology'},
            {'symbol': 'VRTX', 'name': 'Vertex Pharmaceuticals Incorporated', 'sector': 'Healthcare'},
            {'symbol': 'ADP', 'name': 'Automatic Data Processing Inc.', 'sector': 'Technology'},
            {'symbol': 'GILD', 'name': 'Gilead Sciences Inc.', 'sector': 'Healthcare'},
            {'symbol': 'MU', 'name': 'Micron Technology Inc.', 'sector': 'Technology'},
            {'symbol': 'ADI', 'name': 'Analog Devices Inc.', 'sector': 'Technology'},
            {'symbol': 'LRCX', 'name': 'Lam Research Corporation', 'sector': 'Technology'},
            {'symbol': 'MDLZ', 'name': 'Mondelez International Inc.', 'sector': 'Consumer Staples'},
            {'symbol': 'ISRG', 'name': 'Intuitive Surgical Inc.', 'sector': 'Healthcare'},
            {'symbol': 'KLAC', 'name': 'KLA Corporation', 'sector': 'Technology'},
            {'symbol': 'REGN', 'name': 'Regeneron Pharmaceuticals Inc.', 'sector': 'Healthcare'},
            {'symbol': 'MRVL', 'name': 'Marvell Technology Inc.', 'sector': 'Technology'},
            {'symbol': 'ORLY', 'name': "O'Reilly Automotive Inc.", 'sector': 'Consumer Discretionary'},
            {'symbol': 'CEG', 'name': 'Constellation Energy Corporation', 'sector': 'Utilities'},
            {'symbol': 'CSX', 'name': 'CSX Corporation', 'sector': 'Industrials'},
            {'symbol': 'FTNT', 'name': 'Fortinet Inc.', 'sector': 'Technology'},
            {'symbol': 'ADSK', 'name': 'Autodesk Inc.', 'sector': 'Technology'},
            {'symbol': 'NXPI', 'name': 'NXP Semiconductors N.V.', 'sector': 'Technology'},
            {'symbol': 'ROP', 'name': 'Roper Technologies Inc.', 'sector': 'Technology'},
            {'symbol': 'ROST', 'name': 'Ross Stores Inc.', 'sector': 'Consumer Discretionary'},
            {'symbol': 'MCHP', 'name': 'Microchip Technology Incorporated', 'sector': 'Technology'},
            {'symbol': 'CPRT', 'name': 'Copart Inc.', 'sector': 'Industrials'},
            {'symbol': 'PAYX', 'name': 'Paychex Inc.', 'sector': 'Technology'},
            {'symbol': 'FAST', 'name': 'Fastenal Company', 'sector': 'Industrials'},
            {'symbol': 'ODFL', 'name': 'Old Dominion Freight Line Inc.', 'sector': 'Industrials'},
            {'symbol': 'DDOG', 'name': 'Datadog Inc.', 'sector': 'Technology'},
            {'symbol': 'BKR', 'name': 'Baker Hughes Company', 'sector': 'Energy'},
            {'symbol': 'EXC', 'name': 'Exelon Corporation', 'sector': 'Utilities'},
            {'symbol': 'TEAM', 'name': 'Atlassian Corporation', 'sector': 'Technology'},
            {'symbol': 'GEHC', 'name': 'GE HealthCare Technologies Inc.', 'sector': 'Healthcare'},
            {'symbol': 'KDP', 'name': 'Keurig Dr Pepper Inc.', 'sector': 'Consumer Staples'},
            {'symbol': 'IDXX', 'name': 'IDEXX Laboratories Inc.', 'sector': 'Healthcare'},
            {'symbol': 'CCEP', 'name': 'Coca-Cola Europacific Partners PLC', 'sector': 'Consumer Staples'},
            {'symbol': 'DXCM', 'name': 'DexCom Inc.', 'sector': 'Healthcare'},
            {'symbol': 'ON', 'name': 'ON Semiconductor Corporation', 'sector': 'Technology'},
            {'symbol': 'CDW', 'name': 'CDW Corporation', 'sector': 'Technology'},
            {'symbol': 'BIIB', 'name': 'Biogen Inc.', 'sector': 'Healthcare'},
            {'symbol': 'GFS', 'name': 'GlobalFoundries Inc.', 'sector': 'Technology'},
            {'symbol': 'WBD', 'name': 'Warner Bros. Discovery Inc.', 'sector': 'Communication Services'},
            {'symbol': 'MRNA', 'name': 'Moderna Inc.', 'sector': 'Healthcare'},
            {'symbol': 'ARM', 'name': 'Arm Holdings plc', 'sector': 'Technology'},
            {'symbol': 'ABNB', 'name': 'Airbnb Inc.', 'sector': 'Consumer Discretionary'},
            {'symbol': 'SMCI', 'name': 'Super Micro Computer Inc.', 'sector': 'Technology'},
            {'symbol': 'FANG', 'name': 'Diamondback Energy Inc.', 'sector': 'Energy'},
            {'symbol': 'TTWO', 'name': 'Take-Two Interactive Software Inc.', 'sector': 'Communication Services'},
            {'symbol': 'ZS', 'name': 'Zscaler Inc.', 'sector': 'Technology'},
            {'symbol': 'CHTR', 'name': 'Charter Communications Inc.', 'sector': 'Communication Services'},
            {'symbol': 'PDD', 'name': 'PDD Holdings Inc.', 'sector': 'Consumer Discretionary'},
            {'symbol': 'MDB', 'name': 'MongoDB Inc.', 'sector': 'Technology'},
            {'symbol': 'WDAY', 'name': 'Workday Inc.', 'sector': 'Technology'},
            {'symbol': 'CRWD', 'name': 'CrowdStrike Holdings Inc.', 'sector': 'Technology'},
            {'symbol': 'EA', 'name': 'Electronic Arts Inc.', 'sector': 'Communication Services'},
            {'symbol': 'LIN', 'name': 'Linde plc', 'sector': 'Materials'},
            {'symbol': 'PCAR', 'name': 'PACCAR Inc.', 'sector': 'Industrials'},
            {'symbol': 'MAR', 'name': 'Marriott International Inc.', 'sector': 'Consumer Discretionary'},
            {'symbol': 'BKNG', 'name': 'Booking Holdings Inc.', 'sector': 'Consumer Discretionary'},
            {'symbol': 'SBUX', 'name': 'Starbucks Corporation', 'sector': 'Consumer Discretionary'},
            {'symbol': 'AEP', 'name': 'American Electric Power Company Inc.', 'sector': 'Utilities'},
            {'symbol': 'VRSK', 'name': 'Verisk Analytics Inc.', 'sector': 'Industrials'},
            {'symbol': 'LULU', 'name': 'Lululemon Athletica Inc.', 'sector': 'Consumer Discretionary'},
            {'symbol': 'CTAS', 'name': 'Cintas Corporation', 'sector': 'Industrials'},
            {'symbol': 'DLTR', 'name': 'Dollar Tree Inc.', 'sector': 'Consumer Discretionary'},
            {'symbol': 'MNST', 'name': 'Monster Beverage Corporation', 'sector': 'Consumer Staples'},
            {'symbol': 'XEL', 'name': 'Xcel Energy Inc.', 'sector': 'Utilities'},
            {'symbol': 'WBA', 'name': 'Walgreens Boots Alliance Inc.', 'sector': 'Consumer Staples'},
            {'symbol': 'SIRI', 'name': 'Sirius XM Holdings Inc.', 'sector': 'Communication Services'},
            {'symbol': 'JD', 'name': 'JD.com Inc.', 'sector': 'Consumer Discretionary'},
            {'symbol': 'EBAY', 'name': 'eBay Inc.', 'sector': 'Consumer Discretionary'},
            {'symbol': 'WMG', 'name': 'Warner Music Group Corp.', 'sector': 'Communication Services'},
            {'symbol': 'ALGN', 'name': 'Align Technology Inc.', 'sector': 'Healthcare'},
            {'symbol': 'SGEN', 'name': 'Seagen Inc.', 'sector': 'Healthcare'},
            {'symbol': 'LCID', 'name': 'Lucid Group Inc.', 'sector': 'Consumer Discretionary'},
            {'symbol': 'ENPH', 'name': 'Enphase Energy Inc.', 'sector': 'Technology'},
            {'symbol': 'CTSH', 'name': 'Cognizant Technology Solutions Corporation', 'sector': 'Technology'},
            {'symbol': 'ILMN', 'name': 'Illumina Inc.', 'sector': 'Healthcare'},
            {'symbol': 'TCOM', 'name': 'Trip.com Group Limited', 'sector': 'Consumer Discretionary'},
            {'symbol': 'RIVN', 'name': 'Rivian Automotive Inc.', 'sector': 'Consumer Discretionary'},
            {'symbol': 'BIDU', 'name': 'Baidu Inc.', 'sector': 'Communication Services'},
            {'symbol': 'WDC', 'name': 'Western Digital Corporation', 'sector': 'Technology'},
            {'symbol': 'ZM', 'name': 'Zoom Video Communications Inc.', 'sector': 'Technology'},
            {'symbol': 'NTES', 'name': 'NetEase Inc.', 'sector': 'Communication Services'}
        ]
        
        # Add exchange info
        for stock in nasdaq_stocks:
            stock['exchange'] = 'NASDAQ'
            
        return nasdaq_stocks
    except Exception as e:
        logging.error(f"Error getting NASDAQ stocks: {e}")
        return []

def get_popular_stocks() -> List[Dict[str, str]]:
    """Get additional popular stocks from various exchanges"""
    popular_stocks = [
        # NYSE Popular Stocks
        {'symbol': 'JPM', 'name': 'JPMorgan Chase & Co.', 'sector': 'Financial Services', 'exchange': 'NYSE'},
        {'symbol': 'JNJ', 'name': 'Johnson & Johnson', 'sector': 'Healthcare', 'exchange': 'NYSE'},
        {'symbol': 'V', 'name': 'Visa Inc.', 'sector': 'Financial Services', 'exchange': 'NYSE'},
        {'symbol': 'PG', 'name': 'Procter & Gamble Co.', 'sector': 'Consumer Staples', 'exchange': 'NYSE'},
        {'symbol': 'UNH', 'name': 'UnitedHealth Group Inc.', 'sector': 'Healthcare', 'exchange': 'NYSE'},
        {'symbol': 'HD', 'name': 'Home Depot Inc.', 'sector': 'Consumer Discretionary', 'exchange': 'NYSE'},
        {'symbol': 'MA', 'name': 'Mastercard Inc.', 'sector': 'Financial Services', 'exchange': 'NYSE'},
        {'symbol': 'BAC', 'name': 'Bank of America Corp.', 'sector': 'Financial Services', 'exchange': 'NYSE'},
        {'symbol': 'XOM', 'name': 'Exxon Mobil Corporation', 'sector': 'Energy', 'exchange': 'NYSE'},
        {'symbol': 'DIS', 'name': 'Walt Disney Co.', 'sector': 'Communication Services', 'exchange': 'NYSE'},
        {'symbol': 'WMT', 'name': 'Walmart Inc.', 'sector': 'Consumer Staples', 'exchange': 'NYSE'},
        {'symbol': 'CVX', 'name': 'Chevron Corporation', 'sector': 'Energy', 'exchange': 'NYSE'},
        {'symbol': 'KO', 'name': 'Coca-Cola Co.', 'sector': 'Consumer Staples', 'exchange': 'NYSE'},
        {'symbol': 'MRK', 'name': 'Merck & Co. Inc.', 'sector': 'Healthcare', 'exchange': 'NYSE'},
        {'symbol': 'LLY', 'name': 'Eli Lilly and Co.', 'sector': 'Healthcare', 'exchange': 'NYSE'},
        {'symbol': 'ABBV', 'name': 'AbbVie Inc.', 'sector': 'Healthcare', 'exchange': 'NYSE'},
        {'symbol': 'PFE', 'name': 'Pfizer Inc.', 'sector': 'Healthcare', 'exchange': 'NYSE'},
        {'symbol': 'TMO', 'name': 'Thermo Fisher Scientific Inc.', 'sector': 'Healthcare', 'exchange': 'NYSE'},
        {'symbol': 'ACN', 'name': 'Accenture plc', 'sector': 'Technology', 'exchange': 'NYSE'},
        {'symbol': 'ORCL', 'name': 'Oracle Corporation', 'sector': 'Technology', 'exchange': 'NYSE'},
        
        # Crypto-related stocks
        {'symbol': 'COIN', 'name': 'Coinbase Global Inc.', 'sector': 'Financial Services', 'exchange': 'NASDAQ'},
        {'symbol': 'RIOT', 'name': 'Riot Platforms Inc.', 'sector': 'Financial Services', 'exchange': 'NASDAQ'},
        {'symbol': 'MARA', 'name': 'Marathon Digital Holdings Inc.', 'sector': 'Financial Services', 'exchange': 'NASDAQ'},
        
        # Clean Energy
        {'symbol': 'PLUG', 'name': 'Plug Power Inc.', 'sector': 'Energy', 'exchange': 'NASDAQ'},
        {'symbol': 'FSLR', 'name': 'First Solar Inc.', 'sector': 'Energy', 'exchange': 'NASDAQ'},
        
        # Biotech
        {'symbol': 'BMRN', 'name': 'BioMarin Pharmaceutical Inc.', 'sector': 'Healthcare', 'exchange': 'NASDAQ'},
        {'symbol': 'SRPT', 'name': 'Sarepta Therapeutics Inc.', 'sector': 'Healthcare', 'exchange': 'NASDAQ'},
        
        # Gaming & Entertainment  
        {'symbol': 'RBLX', 'name': 'Roblox Corporation', 'sector': 'Communication Services', 'exchange': 'NYSE'},
        {'symbol': 'U', 'name': 'Unity Software Inc.', 'sector': 'Technology', 'exchange': 'NYSE'},
        
        # Social Media & Communication
        {'symbol': 'SNAP', 'name': 'Snap Inc.', 'sector': 'Communication Services', 'exchange': 'NYSE'},
        {'symbol': 'PINS', 'name': 'Pinterest Inc.', 'sector': 'Communication Services', 'exchange': 'NYSE'},
        {'symbol': 'TWTR', 'name': 'Twitter Inc.', 'sector': 'Communication Services', 'exchange': 'NYSE'},
        
        # E-commerce & Retail
        {'symbol': 'SHOP', 'name': 'Shopify Inc.', 'sector': 'Technology', 'exchange': 'NYSE'},
        {'symbol': 'SE', 'name': 'Sea Limited', 'sector': 'Consumer Discretionary', 'exchange': 'NYSE'},
        
        # Fintech
        {'symbol': 'SQ', 'name': 'Block Inc.', 'sector': 'Financial Services', 'exchange': 'NYSE'},
        {'symbol': 'PYPL', 'name': 'PayPal Holdings Inc.', 'sector': 'Financial Services', 'exchange': 'NASDAQ'},
        {'symbol': 'AFRM', 'name': 'Affirm Holdings Inc.', 'sector': 'Financial Services', 'exchange': 'NASDAQ'},
        
        # Cloud & Software
        {'symbol': 'CRM', 'name': 'Salesforce Inc.', 'sector': 'Technology', 'exchange': 'NYSE'},
        {'symbol': 'SNOW', 'name': 'Snowflake Inc.', 'sector': 'Technology', 'exchange': 'NYSE'},
        {'symbol': 'PLTR', 'name': 'Palantir Technologies Inc.', 'sector': 'Technology', 'exchange': 'NYSE'},
        {'symbol': 'DBX', 'name': 'Dropbox Inc.', 'sector': 'Technology', 'exchange': 'NASDAQ'},
        
        # Electric Vehicles
        {'symbol': 'NIO', 'name': 'NIO Inc.', 'sector': 'Consumer Discretionary', 'exchange': 'NYSE'},
        {'symbol': 'XPEV', 'name': 'XPeng Inc.', 'sector': 'Consumer Discretionary', 'exchange': 'NYSE'},
        {'symbol': 'LI', 'name': 'Li Auto Inc.', 'sector': 'Consumer Discretionary', 'exchange': 'NASDAQ'},
        
        # REITs
        {'symbol': 'AMT', 'name': 'American Tower Corporation', 'sector': 'Real Estate', 'exchange': 'NYSE'},
        {'symbol': 'PLD', 'name': 'Prologis Inc.', 'sector': 'Real Estate', 'exchange': 'NYSE'},
        
        # Airlines
        {'symbol': 'AAL', 'name': 'American Airlines Group Inc.', 'sector': 'Industrials', 'exchange': 'NASDAQ'},
        {'symbol': 'UAL', 'name': 'United Airlines Holdings Inc.', 'sector': 'Industrials', 'exchange': 'NASDAQ'},
        {'symbol': 'DAL', 'name': 'Delta Air Lines Inc.', 'sector': 'Industrials', 'exchange': 'NYSE'},
        
        # Banks
        {'symbol': 'WFC', 'name': 'Wells Fargo & Co.', 'sector': 'Financial Services', 'exchange': 'NYSE'},
        {'symbol': 'C', 'name': 'Citigroup Inc.', 'sector': 'Financial Services', 'exchange': 'NYSE'},
        {'symbol': 'GS', 'name': 'Goldman Sachs Group Inc.', 'sector': 'Financial Services', 'exchange': 'NYSE'},
        
        # Media
        {'symbol': 'NFLX', 'name': 'Netflix Inc.', 'sector': 'Communication Services', 'exchange': 'NASDAQ'},
        {'symbol': 'DIS', 'name': 'Walt Disney Co.', 'sector': 'Communication Services', 'exchange': 'NYSE'},
        
        # Pharmaceuticals
        {'symbol': 'BMY', 'name': 'Bristol-Myers Squibb Co.', 'sector': 'Healthcare', 'exchange': 'NYSE'},
        {'symbol': 'GILD', 'name': 'Gilead Sciences Inc.', 'sector': 'Healthcare', 'exchange': 'NASDAQ'},
    ]
    
    return popular_stocks

def get_all_available_stocks() -> List[Dict[str, str]]:
    """Get comprehensive list of all available stocks"""
    try:
        all_stocks = []
        
        # Get S&P 500 stocks
        sp500_stocks = get_sp500_stocks()
        all_stocks.extend(sp500_stocks)
        
        # Get NASDAQ 100 stocks  
        nasdaq_stocks = get_nasdaq_100_stocks()
        all_stocks.extend(nasdaq_stocks)
        
        # Get popular stocks
        popular_stocks = get_popular_stocks()
        all_stocks.extend(popular_stocks)
        
        # Remove duplicates based on symbol
        seen_symbols = set()
        unique_stocks = []
        for stock in all_stocks:
            if stock['symbol'] not in seen_symbols:
                seen_symbols.add(stock['symbol'])
                unique_stocks.append(stock)
        
        # Sort by symbol
        unique_stocks.sort(key=lambda x: x['symbol'])
        
        logging.info(f"Total available stocks: {len(unique_stocks)}")
        return unique_stocks
        
    except Exception as e:
        logging.error(f"Error getting all stocks: {e}")
        return []

# News API (using free service for demo - in production use paid service)
def get_company_news(symbol: str, company_name: str = "") -> List[Dict[str, Any]]:
    """Get recent news about the company"""
    try:
        # Use Yahoo Finance news as primary source
        ticker = yf.Ticker(symbol)
        news_data = ticker.news
        
        formatted_news = []
        for news_item in news_data[:5]:  # Get top 5 news items
            formatted_news.append({
                'title': news_item.get('title', ''),
                'summary': news_item.get('summary', '')[:200] + '...' if news_item.get('summary') else '',
                'url': news_item.get('link', ''),
                'published_date': datetime.fromtimestamp(news_item.get('providerPublishTime', 0)).strftime('%Y-%m-%d %H:%M') if news_item.get('providerPublishTime') else 'לא ידוע',
                'publisher': news_item.get('publisher', 'לא ידוע'),
                'sentiment': analyze_news_sentiment(news_item.get('title', '') + " " + news_item.get('summary', ''))
            })
        
        return formatted_news
    except Exception as e:
        logging.error(f"Error getting company news: {e}")
        return []

def analyze_news_sentiment(text: str) -> str:
    """Simple sentiment analysis for news"""
    try:
        positive_words = ['profit', 'growth', 'increase', 'beat', 'exceed', 'positive', 'strong', 'rise', 'gain', 'buy', 'upgrade']
        negative_words = ['loss', 'decline', 'decrease', 'miss', 'weak', 'fall', 'drop', 'sell', 'downgrade', 'concern', 'risk']
        
        text_lower = text.lower()
        positive_count = sum(1 for word in positive_words if word in text_lower)
        negative_count = sum(1 for word in negative_words if word in text_lower)
        
        if positive_count > negative_count:
            return 'חיובי'
        elif negative_count > positive_count:
            return 'שלילי'
        else:
            return 'נייטרלי'
    except Exception:
        return 'לא ידוע'

# Models
class TradingSignal(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    symbol: str
    signal_type: str  # BUY, SELL, HOLD
    entry_price: float
    stop_loss: float
    take_profit: float
    take_profit_2: Optional[float] = None
    risk_reward_ratio: str
    confidence_score: float
    order_type: str  # MARKET, LIMIT, STOP_LIMIT
    position_size_percent: float
    analysis: str
    technical_indicators: Dict[str, Any]
    sector_info: Dict[str, Any]
    market_indices: Dict[str, Any]
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class StockAnalysis(BaseModel):
    symbol: str
    current_price: float
    technical_indicators: Dict[str, Any]
    fundamental_analysis: Dict[str, Any]
    market_indices: Dict[str, Any]
    company_news: List[Dict[str, Any]]
    ai_analysis: str
    trading_recommendation: TradingSignal

class MarketRequest(BaseModel):
    symbols: List[str] = ["AAPL", "MSFT", "GOOGL", "AMZN", "TSLA", "META", "NVDA", "NFLX", "AMD", "CRM", "UBER", "SNAP"]
    
class StockRequest(BaseModel):
    symbol: str

# Advanced Technical Analysis Functions
def detect_candlestick_patterns(data: pd.DataFrame) -> Dict[str, Any]:
    """Detect candlestick reversal patterns"""
    try:
        patterns = {}
        
        if len(data) < 5:
            return patterns
            
        # Get recent candles
        recent = data.tail(5)
        
        # Hammer pattern
        for i in range(1, len(recent)):
            candle = recent.iloc[i]
            body = abs(candle['Close'] - candle['Open'])
            lower_shadow = candle['Open'] if candle['Open'] < candle['Close'] else candle['Close']
            lower_shadow = lower_shadow - candle['Low']
            upper_shadow = candle['High'] - (candle['Open'] if candle['Open'] > candle['Close'] else candle['Close'])
            
            # Hammer: small body, long lower shadow
            if body > 0 and lower_shadow > body * 2 and upper_shadow < body * 0.5:
                patterns['hammer'] = {
                    'detected': True,
                    'type': 'פטיש',
                    'meaning': 'אות היפוך עולה פוטנציאלי',
                    'strength': 'בינוני',
                    'action': 'רמז לקנייה'
                }
            
            # Shooting star: small body, long upper shadow
            if body > 0 and upper_shadow > body * 2 and lower_shadow < body * 0.5:
                patterns['shooting_star'] = {
                    'detected': True,
                    'type': 'כוכב נופל',
                    'meaning': 'אות היפוך יורד פוטנציאלי',
                    'strength': 'בינוני',
                    'action': 'רמז למכירה'
                }
        
        # Doji pattern
        last_candle = recent.iloc[-1]
        body_size = abs(last_candle['Close'] - last_candle['Open'])
        candle_range = last_candle['High'] - last_candle['Low']
        
        if candle_range > 0 and body_size / candle_range < 0.1:
            patterns['doji'] = {
                'detected': True,
                'type': 'דוג\'י',
                'meaning': 'חוסר החלטה בשוק, היפוך אפשרי',
                'strength': 'חלש',
                'action': 'המתן לאישור'
            }
        
        return patterns
    except Exception as e:
        logging.error(f"Error detecting candlestick patterns: {e}")
        return {}

def calculate_support_resistance_levels(data: pd.DataFrame) -> Dict[str, Any]:
    """Calculate dynamic support and resistance levels"""
    try:
        from scipy.signal import argrelextrema
        
        closes = data['Close'].values
        highs = data['High'].values
        lows = data['Low'].values
        
        # Find local maxima and minima
        max_indices = argrelextrema(highs, np.greater, order=5)[0]
        min_indices = argrelextrema(lows, np.less, order=5)[0]
        
        # Get resistance levels (recent highs)
        resistance_levels = []
        if len(max_indices) > 0:
            for idx in max_indices[-3:]:  # Last 3 resistance levels
                resistance_levels.append({
                    'level': float(highs[idx]),
                    'strength': 'חזק' if len([x for x in highs if abs(x - highs[idx]) < highs[idx] * 0.01]) > 1 else 'בינוני',
                    'type': 'התנגדות'
                })
        
        # Get support levels (recent lows)
        support_levels = []
        if len(min_indices) > 0:
            for idx in min_indices[-3:]:  # Last 3 support levels
                support_levels.append({
                    'level': float(lows[idx]),
                    'strength': 'חזק' if len([x for x in lows if abs(x - lows[idx]) < lows[idx] * 0.01]) > 1 else 'בינוני',
                    'type': 'תמיכה'
                })
        
        current_price = closes[-1]
        
        return {
            'support_levels': sorted(support_levels, key=lambda x: abs(x['level'] - current_price))[:2],
            'resistance_levels': sorted(resistance_levels, key=lambda x: abs(x['level'] - current_price))[:2],
            'nearest_support': min(support_levels, key=lambda x: abs(x['level'] - current_price))['level'] if support_levels else current_price * 0.95,
            'nearest_resistance': min(resistance_levels, key=lambda x: abs(x['level'] - current_price))['level'] if resistance_levels else current_price * 1.05
        }
        
    except Exception as e:
        logging.error(f"Error calculating support/resistance: {e}")
        return {
            'support_levels': [],
            'resistance_levels': [],
            'nearest_support': data['Low'].min(),
            'nearest_resistance': data['High'].max()
        }

def calculate_trend_lines(data: pd.DataFrame) -> Dict[str, Any]:
    """Calculate trend lines"""
    try:
        closes = data['Close'].values
        dates = np.arange(len(closes))
        
        # Calculate linear regression for trend
        slope, intercept = np.polyfit(dates[-20:], closes[-20:], 1)
        
        trend_direction = 'עולה' if slope > 0 else 'יורדת' if slope < 0 else 'צדדית'
        trend_strength = 'חזקה' if abs(slope) > closes[-1] * 0.01 else 'בינונית' if abs(slope) > closes[-1] * 0.005 else 'חלשה'
        
        # Calculate trend channel
        upper_trend = intercept + slope * len(dates) + np.std(closes[-20:])
        lower_trend = intercept + slope * len(dates) - np.std(closes[-20:])
        
        return {
            'trend_direction': trend_direction,
            'trend_strength': trend_strength,
            'trend_slope': float(slope),
            'upper_trend_line': float(upper_trend),
            'lower_trend_line': float(lower_trend),
            'trend_channel_position': 'עליון' if closes[-1] > upper_trend * 0.95 else 'תחתון' if closes[-1] < lower_trend * 1.05 else 'אמצע'
        }
    except Exception as e:
        logging.error(f"Error calculating trend lines: {e}")
        return {'trend_direction': 'לא ידוע', 'trend_strength': 'לא ידוע'}

# Enhanced Technical Analysis
def calculate_technical_indicators(data: pd.DataFrame) -> Dict[str, Any]:
    """Calculate comprehensive technical indicators"""
    try:
        # Multi-timeframe EMAs
        data['EMA_9'] = ta.EMA(data['Close'], timeperiod=9)
        data['EMA_20'] = ta.EMA(data['Close'], timeperiod=20)
        data['EMA_50'] = ta.EMA(data['Close'], timeperiod=50)
        data['EMA_100'] = ta.EMA(data['Close'], timeperiod=100)
        data['EMA_200'] = ta.EMA(data['Close'], timeperiod=200)
        
        # SMAs for comparison
        data['SMA_20'] = ta.SMA(data['Close'], timeperiod=20)
        data['SMA_50'] = ta.SMA(data['Close'], timeperiod=50)
        
        # RSI with analysis
        data['RSI'] = ta.RSI(data['Close'], timeperiod=14)
        
        # MACD with histogram
        data['MACD'], data['MACD_signal'], data['MACD_hist'] = ta.MACD(data['Close'])
        
        # Bollinger Bands with squeeze detection
        data['BB_upper'], data['BB_middle'], data['BB_lower'] = ta.BBANDS(data['Close'], timeperiod=20, nbdevup=2, nbdevdn=2)
        
        # Volume analysis
        data['Volume_SMA'] = ta.SMA(data['Volume'], timeperiod=20)
        
        # Stochastic oscillator
        data['STOCH_K'], data['STOCH_D'] = ta.STOCH(data['High'], data['Low'], data['Close'])
        
        # Williams %R
        data['WILLR'] = ta.WILLR(data['High'], data['Low'], data['Close'])
        
        # Average True Range (volatility)
        data['ATR'] = ta.ATR(data['High'], data['Low'], data['Close'], timeperiod=14)
        
        latest = data.iloc[-1]
        current_price = float(latest['Close'])
        
        # Get advanced analysis
        candlestick_patterns = detect_candlestick_patterns(data)
        support_resistance = calculate_support_resistance_levels(data)
        trend_analysis = calculate_trend_lines(data)
        
        # EMA analysis with signals
        ema_analysis = {
            'ema_9': {
                'value': float(latest['EMA_9']) if pd.notna(latest['EMA_9']) else None,
                'signal': 'עליה' if current_price > float(latest['EMA_9']) else 'ירידה' if pd.notna(latest['EMA_9']) else 'לא זמין',
                'status': 'חיובי' if current_price > float(latest['EMA_9']) else 'שלילי' if pd.notna(latest['EMA_9']) else 'לא זמין'
            },
            'ema_20': {
                'value': float(latest['EMA_20']) if pd.notna(latest['EMA_20']) else None,
                'signal': 'עליה' if current_price > float(latest['EMA_20']) else 'ירידה' if pd.notna(latest['EMA_20']) else 'לא זמין',
                'status': 'חיובי' if current_price > float(latest['EMA_20']) else 'שלילי' if pd.notna(latest['EMA_20']) else 'לא זמין'
            },
            'ema_50': {
                'value': float(latest['EMA_50']) if pd.notna(latest['EMA_50']) else None,
                'signal': 'עליה' if current_price > float(latest['EMA_50']) else 'ירידה' if pd.notna(latest['EMA_50']) else 'לא זמין',
                'status': 'חיובי' if current_price > float(latest['EMA_50']) else 'שלילי' if pd.notna(latest['EMA_50']) else 'לא זמין'
            },
            'ema_100': {
                'value': float(latest['EMA_100']) if pd.notna(latest['EMA_100']) else None,
                'signal': 'מגמה ארוכה עולה' if current_price > float(latest['EMA_100']) else 'מגמה ארוכה יורדת' if pd.notna(latest['EMA_100']) else 'לא זמין',
                'status': 'חיובי' if current_price > float(latest['EMA_100']) else 'שלילי' if pd.notna(latest['EMA_100']) else 'לא זמין'
            },
            'ema_200': {
                'value': float(latest['EMA_200']) if pd.notna(latest['EMA_200']) else None,
                'signal': 'שוק שוורים' if current_price > float(latest['EMA_200']) else 'שוק דובים' if pd.notna(latest['EMA_200']) else 'לא זמין',
                'status': 'חיובי' if current_price > float(latest['EMA_200']) else 'שלילי' if pd.notna(latest['EMA_200']) else 'לא זמין'
            }
        }
        
        # RSI analysis
        rsi_value = float(latest['RSI']) if pd.notna(latest['RSI']) else None
        rsi_analysis = {
            'value': rsi_value,
            'signal': 'קניות יתר' if rsi_value and rsi_value > 70 else 'מכירות יתר' if rsi_value and rsi_value < 30 else 'נייטרלי' if rsi_value else 'לא זמין',
            'status': 'שלילי' if rsi_value and rsi_value > 70 else 'חיובי' if rsi_value and rsi_value < 30 else 'נייטרלי' if rsi_value else 'לא זמין'
        }
        
        # MACD analysis  
        macd_value = float(latest['MACD']) if pd.notna(latest['MACD']) else None
        macd_signal_value = float(latest['MACD_signal']) if pd.notna(latest['MACD_signal']) else None
        macd_analysis = {
            'macd': macd_value,
            'signal': macd_signal_value,
            'histogram': float(latest['MACD_hist']) if pd.notna(latest['MACD_hist']) else None,
            'crossover': 'חיובי' if macd_value and macd_signal_value and macd_value > macd_signal_value else 'שלילי' if macd_value and macd_signal_value else 'לא זמין',
            'status': 'חיובי' if macd_value and macd_signal_value and macd_value > macd_signal_value else 'שלילי' if macd_value and macd_signal_value else 'לא זמין'
        }
        
        # Bollinger Bands analysis
        bb_upper = float(latest['BB_upper']) if pd.notna(latest['BB_upper']) else None
        bb_lower = float(latest['BB_lower']) if pd.notna(latest['BB_lower']) else None
        bb_middle = float(latest['BB_middle']) if pd.notna(latest['BB_middle']) else None
        
        bb_analysis = {
            'upper': bb_upper,
            'middle': bb_middle,
            'lower': bb_lower,
            'position': 'עליון' if bb_upper and current_price > bb_upper * 0.98 else 'תחתון' if bb_lower and current_price < bb_lower * 1.02 else 'אמצע',
            'squeeze': 'כן' if bb_upper and bb_lower and (bb_upper - bb_lower) / bb_middle < 0.1 else 'לא' if bb_upper and bb_lower else 'לא זמין',
            'status': 'קניות יתר' if bb_upper and current_price > bb_upper * 0.98 else 'מכירות יתר' if bb_lower and current_price < bb_lower * 1.02 else 'נורמלי'
        }
        
        # Volume analysis
        volume_ratio = float(latest['Volume'] / latest['Volume_SMA']) if pd.notna(latest['Volume_SMA']) else None
        volume_analysis = {
            'current': float(latest['Volume']) if 'Volume' in latest.index else None,
            'average': float(latest['Volume_SMA']) if pd.notna(latest['Volume_SMA']) else None,
            'ratio': volume_ratio,
            'signal': 'נפח גבוה' if volume_ratio and volume_ratio > 1.5 else 'נפח נמוך' if volume_ratio and volume_ratio < 0.7 else 'נפח רגיל' if volume_ratio else 'לא זמין',
            'status': 'חיובי' if volume_ratio and volume_ratio > 1.2 else 'שלילי' if volume_ratio and volume_ratio < 0.8 else 'נייטרלי'
        }
        
        # Calculate overall trend signal
        trend_signals = []
        if ema_analysis['ema_20']['status'] == 'חיובי': trend_signals.append(1)
        elif ema_analysis['ema_20']['status'] == 'שלילי': trend_signals.append(-1)
        
        if ema_analysis['ema_50']['status'] == 'חיובי': trend_signals.append(1)
        elif ema_analysis['ema_50']['status'] == 'שלילי': trend_signals.append(-1)
        
        if macd_analysis['status'] == 'חיובי': trend_signals.append(1)
        elif macd_analysis['status'] == 'שלילי': trend_signals.append(-1)
        
        overall_trend = 'עולה חזק' if sum(trend_signals) >= 2 else 'יורד חזק' if sum(trend_signals) <= -2 else 'צדדי'
        
        return {
            'price': current_price,
            'price_change_percent': float((latest['Close'] - data['Close'].iloc[-2]) / data['Close'].iloc[-2] * 100) if len(data) > 1 else 0,
            'overall_trend': overall_trend,
            'ema_analysis': ema_analysis,
            'rsi_analysis': rsi_analysis,
            'macd_analysis': macd_analysis,
            'bollinger_analysis': bb_analysis,
            'volume_analysis': volume_analysis,
            'support_resistance': support_resistance,
            'trend_lines': trend_analysis,
            'candlestick_patterns': candlestick_patterns,
            'volatility': float(latest['ATR']) if pd.notna(latest['ATR']) else None,
            'stochastic': {
                'k': float(latest['STOCH_K']) if pd.notna(latest['STOCH_K']) else None,
                'd': float(latest['STOCH_D']) if pd.notna(latest['STOCH_D']) else None,
                'signal': 'קניות יתר' if pd.notna(latest['STOCH_K']) and latest['STOCH_K'] > 80 else 'מכירות יתר' if pd.notna(latest['STOCH_K']) and latest['STOCH_K'] < 20 else 'נייטרלי'
            },
            'williams_r': {
                'value': float(latest['WILLR']) if pd.notna(latest['WILLR']) else None,
                'signal': 'קניות יתר' if pd.notna(latest['WILLR']) and latest['WILLR'] > -20 else 'מכירות יתר' if pd.notna(latest['WILLR']) and latest['WILLR'] < -80 else 'נייטרלי'
            }
        }
    except Exception as e:
        logging.error(f"Error calculating indicators: {e}")
        return {}

def get_market_indices() -> Dict[str, Any]:
    """Get major market indices performance with advanced metrics"""
    try:
        indices = {
            'SPY': 'S&P 500',
            'QQQ': 'NASDAQ 100',
            '^VIX': 'VIX'
        }
        
        results = {}
        spy_pe_ratio = None
        
        for symbol, name in indices.items():
            try:
                ticker = yf.Ticker(symbol)
                hist = ticker.history(period="5d")
                info = ticker.info
                
                if not hist.empty:
                    current_price = hist['Close'].iloc[-1]
                    prev_price = hist['Close'].iloc[-2] if len(hist) > 1 else current_price
                    change_percent = (current_price - prev_price) / prev_price * 100
                    
                    result_item = {
                        'name': name,
                        'price': float(current_price),
                        'change_percent': float(change_percent),
                        'trend': 'עליה' if change_percent > 0 else 'ירידה' if change_percent < 0 else 'יציב'
                    }
                    
                    # Add PE ratio for SPY (S&P 500)
                    if symbol == 'SPY' and info.get('trailingPE'):
                        spy_pe_ratio = round(info.get('trailingPE', 0), 2)
                        result_item['pe_ratio'] = spy_pe_ratio
                        # Historical average PE for S&P 500 is around 15-16
                        result_item['pe_assessment'] = 'יקר' if spy_pe_ratio > 20 else 'זול' if spy_pe_ratio < 15 else 'הוגן'
                    
                    results[symbol] = result_item
                    
            except Exception as e:
                logging.error(f"Error getting {symbol}: {e}")
                continue
        
        # Add market breadth analysis
        results['market_analysis'] = {
            'sp500_pe': spy_pe_ratio,
            'market_phase': get_market_phase(results),
            'volatility_regime': 'נמוכה' if results.get('^VIX', {}).get('price', 20) < 20 else 'גבוהה'
        }
        
        return results
    except Exception as e:
        logging.error(f"Error getting market indices: {e}")
        return {}

def get_market_phase(market_data: Dict) -> str:
    """Determine current market phase"""
    try:
        spy_change = market_data.get('SPY', {}).get('change_percent', 0)
        vix_level = market_data.get('^VIX', {}).get('price', 20)
        
        if spy_change > 1 and vix_level < 15:
            return 'שוק שוורים חזק'
        elif spy_change > 0 and vix_level < 20:
            return 'מגמה חיובית'
        elif spy_change < -1 and vix_level > 25:
            return 'שוק דובים'
        elif vix_level > 30:
            return 'פאניקה'
        else:
            return 'שוק נייטרלי'
    except Exception:
        return 'לא ידוע'

def analyze_financial_metrics(value: float, metric_type: str, sector: str = "") -> Dict[str, str]:
    """Analyze financial metrics and provide Hebrew explanations"""
    try:
        if not value:
            return {'status': 'לא זמין', 'explanation': 'נתון לא זמין'}
        
        if metric_type == 'pe_ratio':
            if value < 15:
                return {'status': 'מצוין', 'explanation': 'מכפיל נמוך - המניה זולה יחסית'}
            elif value < 25:
                return {'status': 'טוב', 'explanation': 'מכפיל סביר - הערכת שווי נורמלית'}
            elif value < 35:
                return {'status': 'גבוה', 'explanation': 'מכפיל גבוה - המניה יקרה יחסית'}
            else:
                return {'status': 'יקר מאוד', 'explanation': 'מכפיל גבוה מאוד - סיכון גבוה'}
        
        elif metric_type == 'debt_to_equity':
            if value < 0.3:
                return {'status': 'מצוין', 'explanation': 'חוב נמוך - יציבות פיננסית גבוהה'}
            elif value < 0.6:
                return {'status': 'טוב', 'explanation': 'רמת חוב בריאה'}
            elif value < 1.0:
                return {'status': 'בינוני', 'explanation': 'רמת חוב מתונה - דורש מעקב'}
            else:
                return {'status': 'מדאיג', 'explanation': 'חוב גבוה - סיכון פיננסי'}
        
        elif metric_type == 'roe':
            if value > 20:
                return {'status': 'מצוין', 'explanation': 'תשואה גבוהה על ההון - ביצועים מעולים'}
            elif value > 15:
                return {'status': 'טוב', 'explanation': 'תשואה טובה על ההון'}
            elif value > 10:
                return {'status': 'בינוני', 'explanation': 'תשואה ממוצעת על ההון'}
            else:
                return {'status': 'חלש', 'explanation': 'תשואה נמוכה על ההון'}
        
        elif metric_type == 'profit_margin':
            if value > 20:
                return {'status': 'מצוין', 'explanation': 'מרווח רווח גבוה - יעילות מעולה'}
            elif value > 15:
                return {'status': 'טוב', 'explanation': 'מרווח רווח טוב'}
            elif value > 10:
                return {'status': 'בינוני', 'explanation': 'מרווח רווח ממוצע'}
            else:
                return {'status': 'חלש', 'explanation': 'מרווח רווח נמוך'}
        
        elif metric_type == 'revenue_growth':
            if value > 20:
                return {'status': 'מצוין', 'explanation': 'צמיחת הכנסות מהירה - חברה בצמיחה'}
            elif value > 10:
                return {'status': 'טוב', 'explanation': 'צמיחת הכנסות טובה'}
            elif value > 5:
                return {'status': 'בינוני', 'explanation': 'צמיחת הכנסות מתונה'}
            elif value > 0:
                return {'status': 'חלש', 'explanation': 'צמיחת הכנסות איטית'}
            else:
                return {'status': 'שלילי', 'explanation': 'ירידה בהכנסות - אזהרה'}
                
        return {'status': 'לא ידוע', 'explanation': 'לא ניתן לנתח'}
    except Exception:
        return {'status': 'שגיאה', 'explanation': 'שגיאה בניתוח'}

def get_comprehensive_financial_analysis(symbol: str) -> Dict[str, Any]:
    """Get comprehensive financial analysis with detailed explanations"""
    try:
        ticker = yf.Ticker(symbol)
        info = ticker.info
        
        # Get financial statements (for future use)
        try:
            # These will be used for advanced financial analysis in future updates
            _ = ticker.financials
            _ = ticker.balance_sheet
            _ = ticker.cashflow
        except Exception:
            # Financial statements not available
            pass
        
        # Basic company info
        sector = info.get('sector', 'לא ידוע')
        industry = info.get('industry', 'לא ידוע')
        market_cap = info.get('marketCap', 0)
        
        # Key financial metrics with analysis
        pe_ratio = info.get('trailingPE', 0)
        pe_analysis = analyze_financial_metrics(pe_ratio, 'pe_ratio', sector)
        
        forward_pe = info.get('forwardPE', 0)
        price_to_book = info.get('priceToBook', 0)
        
        debt_to_equity = info.get('debtToEquity', 0)
        debt_analysis = analyze_financial_metrics(debt_to_equity, 'debt_to_equity')
        
        roe = info.get('returnOnEquity', 0)
        roe_analysis = analyze_financial_metrics(roe * 100 if roe else 0, 'roe')
        
        # Growth metrics
        revenue_growth = info.get('revenueGrowth', 0)
        revenue_analysis = analyze_financial_metrics(revenue_growth * 100 if revenue_growth else 0, 'revenue_growth')
        
        earnings_growth = info.get('earningsGrowth', 0)
        profit_margins = info.get('profitMargins', 0)
        margin_analysis = analyze_financial_metrics(profit_margins * 100 if profit_margins else 0, 'profit_margin')
        
        # Quarterly earnings trend
        quarterly_earnings = info.get('quarterlyEarningsGrowth', 0)
        quarterly_revenue = info.get('quarterlyRevenueGrowth', 0)
        
        # Cash and debt analysis
        total_cash = info.get('totalCash', 0)
        total_debt = info.get('totalDebt', 0)
        free_cashflow = info.get('freeCashflow', 0)
        
        # Analyst recommendations
        recommendation = info.get('recommendationMean', 3)
        target_price = info.get('targetMeanPrice', 0)
        current_price = info.get('currentPrice', info.get('regularMarketPrice', 0))
        upside_potential = ((target_price - current_price) / current_price * 100) if target_price and current_price else 0
        
        # Risk metrics
        beta = info.get('beta', 1)
        risk_level = 'נמוך' if beta < 0.8 else 'בינוני' if beta < 1.2 else 'גבוה'
        
        # Dividend information
        dividend_yield = info.get('dividendYield', 0)
        dividend_rate = info.get('dividendRate', 0)
        
        # Financial health score
        health_score = 0
        if debt_to_equity < 0.5: health_score += 2
        elif debt_to_equity < 1.0: health_score += 1
        
        if roe and roe > 0.15: health_score += 2
        elif roe and roe > 0.1: health_score += 1
        
        if profit_margins and profit_margins > 0.15: health_score += 2
        elif profit_margins and profit_margins > 0.1: health_score += 1
        
        if revenue_growth and revenue_growth > 0.1: health_score += 2
        elif revenue_growth and revenue_growth > 0.05: health_score += 1
        
        financial_health = 'מצוין' if health_score >= 6 else 'טוב' if health_score >= 4 else 'בינוני' if health_score >= 2 else 'חלש'
        
        # Growth potential assessment
        growth_factors = []
        if revenue_growth and revenue_growth > 0.15:
            growth_factors.append('צמיחת הכנסות גבוהה')
        if earnings_growth and earnings_growth > 0.15:
            growth_factors.append('צמיחת רווחים גבוהה')
        if pe_ratio and pe_ratio < 25:
            growth_factors.append('הערכת שווי סבירה')
        if profit_margins and profit_margins > 0.15:
            growth_factors.append('רווחיות גבוהה')
        
        growth_potential = 'גבוה' if len(growth_factors) >= 3 else 'בינוני' if len(growth_factors) >= 2 else 'נמוך'
        
        # Recommendation interpretation
        rec_text = 'קניה חזקה' if recommendation <= 1.5 else 'קניה' if recommendation <= 2.5 else 'החזקה' if recommendation <= 3.5 else 'מכירה' if recommendation <= 4.5 else 'מכירה חזקה'
        
        # Next quarter outlook
        next_quarter_outlook = 'חיובי' if len(growth_factors) >= 2 and health_score >= 4 else 'זהיר' if health_score >= 3 else 'שלילי'
        
        return {
            'basic_info': {
                'sector': sector,
                'industry': industry,
                'market_cap_billions': round(market_cap / 1e9, 2) if market_cap else 0,
                'market_cap_analysis': 'חברה גדולה' if market_cap > 50e9 else 'חברה בינונית' if market_cap > 10e9 else 'חברה קטנה'
            },
            'valuation_metrics': {
                'pe_ratio': {
                    'value': round(pe_ratio, 2) if pe_ratio else None,
                    'status': pe_analysis['status'],
                    'explanation': pe_analysis['explanation']
                },
                'forward_pe': {
                    'value': round(forward_pe, 2) if forward_pe else None,
                    'explanation': 'מכפיל צופה פני עתיד - חזוי לשנה הבאה'
                },
                'price_to_book': {
                    'value': round(price_to_book, 2) if price_to_book else None,
                    'explanation': 'יחס מחיר לערך בספרים'
                }
            },
            'financial_health': {
                'debt_to_equity': {
                    'value': round(debt_to_equity, 2) if debt_to_equity else None,
                    'status': debt_analysis['status'],
                    'explanation': debt_analysis['explanation']
                },
                'roe': {
                    'value': round(roe * 100, 2) if roe else None,
                    'status': roe_analysis['status'],
                    'explanation': roe_analysis['explanation']
                },
                'total_cash_billions': round(total_cash / 1e9, 2) if total_cash else 0,
                'total_debt_billions': round(total_debt / 1e9, 2) if total_debt else 0,
                'free_cashflow_billions': round(free_cashflow / 1e9, 2) if free_cashflow else 0,
                'overall_health': financial_health
            },
            'growth_metrics': {
                'revenue_growth': {
                    'value': round(revenue_growth * 100, 2) if revenue_growth else None,
                    'status': revenue_analysis['status'],
                    'explanation': revenue_analysis['explanation']
                },
                'earnings_growth': {
                    'value': round(earnings_growth * 100, 2) if earnings_growth else None,
                    'explanation': 'צמיחת רווחים שנתית'
                },
                'profit_margins': {
                    'value': round(profit_margins * 100, 2) if profit_margins else None,
                    'status': margin_analysis['status'],
                    'explanation': margin_analysis['explanation']
                },
                'quarterly_earnings_growth': round(quarterly_earnings * 100, 2) if quarterly_earnings else None,
                'quarterly_revenue_growth': round(quarterly_revenue * 100, 2) if quarterly_revenue else None,
                'growth_potential': growth_potential,
                'growth_factors': growth_factors
            },
            'analyst_data': {
                'recommendation': rec_text,
                'target_price': round(target_price, 2) if target_price else None,
                'upside_potential': round(upside_potential, 2) if upside_potential else 0,
                'price_target_analysis': 'יעד גבוה' if upside_potential > 20 else 'יעד בינוני' if upside_potential > 5 else 'יעד נמוך' if upside_potential > -5 else 'יעד שלילי'
            },
            'risk_assessment': {
                'beta': round(beta, 2) if beta else None,
                'risk_level': risk_level,
                'beta_explanation': 'תנודתיות גבוהה' if beta > 1.5 else 'תנודתיות בינונית' if beta > 0.8 else 'תנודתיות נמוכה'
            },
            'dividend_info': {
                'yield_percent': round(dividend_yield * 100, 2) if dividend_yield else 0,
                'rate': dividend_rate if dividend_rate else 0,
                'dividend_status': 'דיבידנד גבוה' if dividend_yield and dividend_yield > 0.04 else 'דיבידנד בינוני' if dividend_yield and dividend_yield > 0.02 else 'דיבידנד נמוך'
            },
            'outlook': {
                'next_quarter': next_quarter_outlook,
                'investment_thesis': f'חברה ב{sector} עם פוטנציאל צמיחה {growth_potential} ובריאות פיננסית {financial_health}'
            }
        }
        
    except Exception as e:
        logging.error(f"Error getting comprehensive financial analysis for {symbol}: {e}")
        return {
            'basic_info': {'sector': 'לא ידוע', 'industry': 'לא ידוע'},
            'growth_metrics': {'growth_potential': 'לא ידוע'},
            'risk_assessment': {'risk_level': 'בינוני'},
            'outlook': {'next_quarter': 'לא ידוע'}
        }

def get_fundamental_analysis(symbol: str) -> Dict[str, Any]:
    """Get comprehensive fundamental analysis for a stock"""
    try:
        # Get the comprehensive analysis
        comprehensive_analysis = get_comprehensive_financial_analysis(symbol)
        
        # Extract backward-compatible format for existing code
        basic_info = comprehensive_analysis.get('basic_info', {})
        valuation = comprehensive_analysis.get('valuation_metrics', {})
        health = comprehensive_analysis.get('financial_health', {})
        growth = comprehensive_analysis.get('growth_metrics', {})
        analyst = comprehensive_analysis.get('analyst_data', {})
        risk = comprehensive_analysis.get('risk_assessment', {})
        
        return {
            'sector': basic_info.get('sector', 'לא ידוע'),
            'industry': basic_info.get('industry', 'לא ידוע'),
            'market_cap_billions': basic_info.get('market_cap_billions', 0),
            'pe_ratio': valuation.get('pe_ratio', {}).get('value'),
            'forward_pe': valuation.get('forward_pe', {}).get('value'),
            'price_to_book': valuation.get('price_to_book', {}).get('value'),
            'debt_to_equity': health.get('debt_to_equity', {}).get('value'),
            'roe_percent': health.get('roe', {}).get('value'),
            'revenue_growth_percent': growth.get('revenue_growth', {}).get('value'),
            'earnings_growth_percent': growth.get('earnings_growth', {}).get('value'),
            'profit_margins_percent': growth.get('profit_margins', {}).get('value'),
            'analyst_recommendation': analyst.get('recommendation', 'לא ידוע'),
            'target_price': analyst.get('target_price'),
            'upside_potential_percent': analyst.get('upside_potential', 0),
            'beta': risk.get('beta'),
            'risk_level': risk.get('risk_level', 'בינוני'),
            'growth_potential': growth.get('growth_potential', 'לא ידוע'),
            'financial_health': health.get('overall_health', 'לא ידוע'),
            # Add comprehensive analysis for enhanced features
            'comprehensive_analysis': comprehensive_analysis
        }
        
    except Exception as e:
        logging.error(f"Error getting fundamental analysis for {symbol}: {e}")
        return {
            'sector': 'לא ידוע',
            'industry': 'לא ידוע',
            'growth_potential': 'לא ידוע',
            'risk_level': 'בינוני'
        }

async def get_ai_analysis(symbol: str, technical_data: Dict, fundamental_data: Dict, market_data: Dict) -> str:
    """Get AI analysis of the stock"""
    try:
        chat = LlmChat(
            api_key=llm_api_key,
            session_id=f"trading_analysis_{symbol}",
            system_message="אתה מומחה מסחר במניות אמריקאיות המתמחה בסווינג טריידינג. תן המלצות מסחר מדויקות ומנומקות בעברית."
        ).with_model("openai", "gpt-4o")
        
        analysis_prompt = f"""
נתח את המניה {symbol} לצורך סווינג טריידינג עם ניתוח טכני ופונדמנטלי:

=== נתונים טכניים ===
- מחיר נוכחי: ${technical_data.get('price', 'N/A')}
- RSI: {technical_data.get('rsi', 'N/A')}
- MACD: {technical_data.get('macd', 'N/A')} / Signal: {technical_data.get('macd_signal', 'N/A')}
- MA20: ${technical_data.get('sma_20', 'N/A')} | MA50: ${technical_data.get('sma_50', 'N/A')}
- תמיכה: ${technical_data.get('support_level', 'N/A')} | התנגדות: ${technical_data.get('resistance_level', 'N/A')}
- נפח יחסי: {technical_data.get('volume_vs_avg', 'N/A')}
- שינוי אחוז יומי: {technical_data.get('price_change_percent', 'N/A')}%

=== ניתוח פונדמנטלי ===
- סקטור: {fundamental_data.get('sector', 'לא ידוע')} | תעשייה: {fundamental_data.get('industry', 'לא ידוע')}
- שווי שוק: ${fundamental_data.get('market_cap_billions', 'N/A')}B
- מכפיל P/E: {fundamental_data.get('pe_ratio', 'N/A')} | P/E צופה פני עתיד: {fundamental_data.get('forward_pe', 'N/A')}
- צמיחת הכנסות: {fundamental_data.get('revenue_growth_percent', 'N/A')}% | צמיחת רווחים: {fundamental_data.get('earnings_growth_percent', 'N/A')}%
- מרווח רווח: {fundamental_data.get('profit_margins_percent', 'N/A')}%
- יחס חוב להון: {fundamental_data.get('debt_to_equity', 'N/A')}
- המלצת אנליסטים: {fundamental_data.get('analyst_recommendation', 'N/A')}
- מחיר יעד: ${fundamental_data.get('target_price', 'N/A')} (פוטנציאל: {fundamental_data.get('upside_potential_percent', 'N/A')}%)
- בטא: {fundamental_data.get('beta', 'N/A')} | רמת סיכון: {fundamental_data.get('risk_level', 'N/A')}
- פוטנציאל צמיחה: {fundamental_data.get('growth_potential', 'N/A')}
- בריאות פיננסית: {fundamental_data.get('financial_health', 'N/A')}

=== מצב השוק הכללי ===
- S&P 500: {market_data.get('SPY', {}).get('change_percent', 'N/A')}% | P/E: {market_data.get('SPY', {}).get('pe_ratio', 'N/A')}
- NASDAQ: {market_data.get('QQQ', {}).get('change_percent', 'N/A')}%
- VIX (פחד): {market_data.get('^VIX', {}).get('price', 'N/A')}
- שלב שוק: {market_data.get('market_analysis', {}).get('market_phase', 'N/A')}

תן ניתוח מקיף הכולל:
1. מצב טכני כללי
2. מצב פונדמנטלי (הערכת שווי, צמיחה, בריאות פיננסית)
3. כיוון המגמה (קצר וארוך טווח)
4. רמת סיכון (נמוכה/בינונית/גבוהה) עם נימוק
5. פוטנציאל רווח/הפסד צפוי
6. השפעת מצב השוק הכללי
7. המלצה סופית: קניה/מכירה/החזקה
8. אסטרטגיה מומלצת (זמן החזקה, רמת סיכון)

התשובה צריכה להיות מקצועית ומפורטת בעברית.
"""
        
        user_message = UserMessage(text=analysis_prompt)
        response = await chat.send_message(user_message)
        return response
        
    except Exception as e:
        logging.error(f"Error getting AI analysis: {e}")
        return f"שגיאה בניתוח AI: {str(e)}"

def calculate_signal_strength(technical_data: Dict, signal_type: str) -> float:
    """Calculate signal strength based on multiple technical factors"""
    try:
        rsi = technical_data.get('rsi', 50)
        macd = technical_data.get('macd', 0)
        macd_signal = technical_data.get('macd_signal', 0)
        volume_ratio = technical_data.get('volume_vs_avg', 1)
        price = technical_data.get('price', 0)
        sma_20 = technical_data.get('sma_20', price)
        sma_50 = technical_data.get('sma_50', price)
        
        strength_score = 0.5  # Base score
        
        if signal_type == "BUY":
            # RSI in buy zone (30-50)
            if 30 <= rsi <= 50:
                strength_score += 0.2
            elif rsi < 30:
                strength_score += 0.15
            
            # MACD above signal
            if macd > macd_signal:
                strength_score += 0.15
            
            # Price above moving averages
            if price > sma_20 > sma_50:
                strength_score += 0.1
            
        elif signal_type == "SELL":
            # RSI in sell zone (70-80)
            if 70 <= rsi <= 85:
                strength_score += 0.2
            elif rsi > 85:
                strength_score += 0.15
            
            # MACD below signal
            if macd < macd_signal:
                strength_score += 0.15
            
            # Price below key levels
            if price < sma_20:
                strength_score += 0.1
        
        # Volume confirmation
        if volume_ratio > 1.2:
            strength_score += 0.1
        elif volume_ratio < 0.8:
            strength_score -= 0.05
        
        return min(max(strength_score, 0.1), 0.95)
        
    except Exception as e:
        logging.error(f"Error calculating signal strength: {e}")
        return 0.5

def determine_order_type(signal_type: str, current_price: float, entry_price: float, volatility: float) -> str:
    """Determine optimal order type based on market conditions"""
    try:
        price_diff_percent = abs(current_price - entry_price) / current_price * 100
        
        if signal_type == "BUY":
            if price_diff_percent < 0.5 and volatility < 0.3:
                return "MARKET"  # Execute immediately in low volatility
            elif price_diff_percent < 1.0:
                return "LIMIT"  # Better entry price
            else:
                return "STOP_LIMIT"  # Wait for breakout confirmation
        
        elif signal_type == "SELL":
            if volatility > 0.5:
                return "MARKET"  # Exit quickly in high volatility
            elif price_diff_percent < 1.0:
                return "LIMIT"  # Better exit price
            else:
                return "STOP_MARKET"  # Protect against further decline
        
        return "LIMIT"  # Default safe option
        
    except Exception as e:
        logging.error(f"Error determining order type: {e}")
        return "MARKET"

def calculate_advanced_risk_reward(entry_price: float, stop_loss: float, resistance_levels: List[float]) -> Dict[str, Any]:
    """Calculate advanced risk-reward ratios with multiple targets"""
    try:
        risk = abs(entry_price - stop_loss)
        if risk <= 0:
            return {'ratio': '1:1', 'target_1': entry_price * 1.02, 'target_2': entry_price * 1.04}
        
        # Primary target (1:2 minimum)
        target_1 = entry_price + (risk * 2)
        
        # Advanced target (1:3 if possible)
        target_2 = entry_price + (risk * 3)
        
        # Check if targets are realistic based on resistance
        if resistance_levels:
            nearest_resistance = min(resistance_levels, key=lambda x: abs(x - entry_price))
            if target_1 > nearest_resistance * 0.98:
                target_1 = nearest_resistance * 0.98
            if target_2 > nearest_resistance * 1.02:
                target_2 = nearest_resistance * 1.02
        
        reward_1 = abs(target_1 - entry_price)
        reward_2 = abs(target_2 - entry_price)
        
        ratio_1 = f"1:{reward_1/risk:.1f}" if risk > 0 else "1:2"
        ratio_2 = f"1:{reward_2/risk:.1f}" if risk > 0 else "1:3"
        
        return {
            'primary_ratio': ratio_1,
            'advanced_ratio': ratio_2,
            'target_1': target_1,
            'target_2': target_2,
            'risk_amount': risk,
            'achievable_1_3': reward_2/risk >= 3 if risk > 0 else False
        }
    except:
        return {'primary_ratio': '1:2', 'advanced_ratio': '1:3', 'target_1': entry_price * 1.02, 'target_2': entry_price * 1.04}

def generate_trading_signal(symbol: str, technical_data: Dict, ai_analysis: str) -> TradingSignal:
    """Generate trading signal based on technical analysis"""
    try:
        price = technical_data.get('price', 0)
        rsi = technical_data.get('rsi', 50)
        macd = technical_data.get('macd', 0)
        macd_signal = technical_data.get('macd_signal', 0)
        support = technical_data.get('support_level', price * 0.95)
        resistance = technical_data.get('resistance_level', price * 1.05)
        
        # Trading logic
        signal_type = "HOLD"
        confidence = 0.5
        order_type = "MARKET"
        
        # Enhanced buy conditions for swing trading
        buy_signals = 0
        if rsi and rsi < 45: buy_signals += 1
        if macd and macd_signal and macd > macd_signal: buy_signals += 1
        if price > support * 1.01: buy_signals += 1
        if technical_data.get('overall_trend') == 'עולה חזק': buy_signals += 2
        if technical_data.get('volume_analysis', {}).get('status') == 'חיובי': buy_signals += 1
        
        if buy_signals >= 3:
            signal_type = "BUY"
            confidence = calculate_signal_strength(technical_data, "BUY")
            entry_price = price
            
            # Advanced stop loss calculation
            support_levels = technical_data.get('support_resistance', {}).get('support_levels', [])
            if support_levels:
                nearest_support = min([level['level'] for level in support_levels], key=lambda x: abs(x - price))
                stop_loss = nearest_support * 0.98
            else:
                stop_loss = support * 0.98
            
            # Get resistance levels for target calculation
            resistance_levels = technical_data.get('support_resistance', {}).get('resistance_levels', [])
            resistance_prices = [level['level'] for level in resistance_levels] if resistance_levels else [resistance]
            
            # Calculate advanced risk-reward
            risk_reward_data = calculate_advanced_risk_reward(entry_price, stop_loss, resistance_prices)
            take_profit = risk_reward_data['target_1']
            take_profit_2 = risk_reward_data['target_2'] if risk_reward_data['achievable_1_3'] else None
            
            # Risk management: 2% of portfolio max
            position_size_percent = 2.0
            
            # Risk-reward ratio
            if risk_reward_data['achievable_1_3']:
                risk_reward = f"{risk_reward_data['primary_ratio']} | {risk_reward_data['advanced_ratio']}"
            else:
                risk_reward = risk_reward_data['primary_ratio']
            
            # Determine order type - NO MARKET ORDERS
            volatility = abs(technical_data.get('price_change_percent', 0)) / 100
            if volatility > 0.05:  # High volatility
                order_type = "STOP_LIMIT"
                entry_price = price * 1.005  # Slightly above current price
            elif confidence > 0.8:
                order_type = "LIMIT"
                entry_price = price * 0.998  # Slightly below current price for better entry
            else:
                order_type = "STOP_LIMIT"
                entry_price = price * 1.002  # Wait for confirmation
            
        # Enhanced sell conditions
        sell_signals = 0
        if rsi and rsi > 65: sell_signals += 1
        if price > resistance * 0.99: sell_signals += 1
        if technical_data.get('overall_trend') == 'יורד חזק': sell_signals += 2
        if technical_data.get('rsi_analysis', {}).get('signal') == 'קניות יתר': sell_signals += 1
        if technical_data.get('bollinger_analysis', {}).get('status') == 'קניות יתר': sell_signals += 1
        
        if sell_signals >= 3:
            signal_type = "SELL"
            confidence = calculate_signal_strength(technical_data, "SELL")
            entry_price = price
            
            # Advanced stop loss for short positions
            resistance_levels = technical_data.get('support_resistance', {}).get('resistance_levels', [])
            if resistance_levels:
                nearest_resistance = min([level['level'] for level in resistance_levels], key=lambda x: abs(x - price))
                stop_loss = nearest_resistance * 1.02
            else:
                stop_loss = resistance * 1.02
            
            # Target calculation for short
            support_levels = technical_data.get('support_resistance', {}).get('support_levels', [])
            support_prices = [level['level'] for level in support_levels] if support_levels else [support]
            
            # Short position targets (reverse of long)
            risk = abs(stop_loss - entry_price)
            target_1 = entry_price - (risk * 2)  # 1:2 ratio
            target_2 = entry_price - (risk * 3)  # 1:3 ratio if achievable
            
            take_profit = max(target_1, min(support_prices) * 1.02) if support_prices else target_1
            take_profit_2 = max(target_2, min(support_prices) * 0.98) if support_prices else target_2
            
            position_size_percent = 2.0
            
            # Risk-reward for short
            actual_reward = abs(entry_price - take_profit)
            risk_ratio = actual_reward / risk if risk > 0 else 2
            risk_reward = f"1:{risk_ratio:.1f}"
            
            # Order type for sell
            volatility = abs(technical_data.get('price_change_percent', 0)) / 100
            if volatility > 0.05:
                order_type = "STOP_MARKET"  # Fast exit in high volatility
            else:
                order_type = "LIMIT"
        
        else:
            # Hold conditions
            entry_price = price
            stop_loss = price * 0.95
            take_profit = price * 1.04
            take_profit_2 = price * 1.06
            position_size_percent = 2.0
            risk_reward = "1:2"
        
        return TradingSignal(
            symbol=symbol,
            signal_type=signal_type,
            entry_price=entry_price,
            stop_loss=stop_loss,
            take_profit=take_profit,
            take_profit_2=take_profit_2,
            risk_reward_ratio=risk_reward,
            confidence_score=confidence,
            order_type=order_type,
            position_size_percent=position_size_percent,
            analysis=ai_analysis,
            technical_indicators=technical_data,
            sector_info={},
            market_indices={}
        )
        
    except Exception as e:
        logging.error(f"Error generating trading signal: {e}")
        # Return safe default signal
        return TradingSignal(
            symbol=symbol,
            signal_type="HOLD",
            entry_price=technical_data.get('price', 100),
            stop_loss=technical_data.get('price', 100) * 0.95,
            take_profit=technical_data.get('price', 100) * 1.04,
            risk_reward_ratio="1:2",
            confidence_score=0.3,
            order_type="MARKET",
            position_size_percent=2.0,
            analysis="שגיאה בניתוח",
            technical_indicators=technical_data,
            sector_info={},
            market_indices={}
        )

# API Routes
@api_router.get("/")
async def root():
    return {"message": "בוט המסחר האוטומטי פעיל"}

@api_router.post("/analyze-stock", response_model=StockAnalysis)
async def analyze_stock(request: StockRequest):
    """Analyze a specific stock for trading opportunities"""
    try:
        symbol = request.symbol.upper()
        
        # Get stock data
        ticker = yf.Ticker(symbol)
        hist = ticker.history(period="3mo")  # 3 months of data
        
        if hist.empty:
            raise HTTPException(status_code=404, detail=f"לא נמצאו נתונים עבור {symbol}")
        
        # Calculate technical indicators
        technical_data = calculate_technical_indicators(hist)
        
        # Get comprehensive fundamental analysis
        fundamental_data = get_comprehensive_financial_analysis(symbol)
        
        # Get company news
        company_news = get_company_news(symbol)
        
        # Get market indices
        market_data = get_market_indices()
        
        # Get AI analysis with fundamental data
        ai_analysis = await get_ai_analysis(symbol, technical_data, fundamental_data, market_data)
        
        # Generate trading signal
        trading_signal = generate_trading_signal(symbol, technical_data, ai_analysis)
        
        # Save to database
        signal_dict = trading_signal.dict()
        signal_dict['created_at'] = signal_dict['created_at'].isoformat()
        await db.trading_signals.insert_one(signal_dict)
        
        return StockAnalysis(
            symbol=symbol,
            current_price=technical_data.get('price', 0),
            technical_indicators=technical_data,
            fundamental_analysis=fundamental_data,
            market_indices=market_data,
            company_news=company_news,
            ai_analysis=ai_analysis,
            trading_recommendation=trading_signal
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error analyzing stock {request.symbol}: {e}")
        raise HTTPException(status_code=500, detail=f"שגיאה בניתוח המניה: {str(e)}")

@api_router.post("/market-scan", response_model=List[StockAnalysis])
async def market_scan(request: MarketRequest):
    """Scan multiple stocks for trading opportunities"""
    try:
        results = []
        
        for symbol in request.symbols[:8]:  # Limit to 8 stocks for better coverage
            try:
                stock_request = StockRequest(symbol=symbol)
                analysis = await analyze_stock(stock_request)
                results.append(analysis)
            except Exception as e:
                logging.error(f"Error analyzing {symbol}: {e}")
                continue
        
        return results
        
    except Exception as e:
        logging.error(f"Error in market scan: {e}")
        raise HTTPException(status_code=500, detail=f"שגיאה בסריקת השוק: {str(e)}")

@api_router.get("/trading-signals", response_model=List[TradingSignal])
async def get_trading_signals():
    """Get recent trading signals"""
    try:
        signals = await db.trading_signals.find().sort("created_at", -1).limit(20).to_list(20)
        
        parsed_signals = []
        for signal in signals:
            # Convert ISO string back to datetime for Pydantic
            if isinstance(signal.get('created_at'), str):
                signal['created_at'] = datetime.fromisoformat(signal['created_at'].replace('Z', '+00:00'))
            parsed_signals.append(TradingSignal(**signal))
        
        return parsed_signals
        
    except Exception as e:
        logging.error(f"Error getting trading signals: {e}")
        raise HTTPException(status_code=500, detail=f"שגיאה בקבלת אותות מסחר: {str(e)}")

@api_router.get("/all-stocks")
async def get_all_stocks():
    """Get list of all available stocks"""
    try:
        stocks = get_all_available_stocks()
        return {
            "total_count": len(stocks),
            "stocks": stocks,
            "last_updated": datetime.now(timezone.utc).isoformat()
        }
    except Exception as e:
        logging.error(f"Error getting all stocks: {e}")
        raise HTTPException(status_code=500, detail=f"שגיאה בקבלת רשימת המניות: {str(e)}")

@api_router.get("/stocks/search/{query}")
async def search_stocks(query: str):
    """Search stocks by symbol or name"""
    try:
        all_stocks = get_all_available_stocks()
        query_lower = query.lower()
        
        # Search in symbol and name
        matching_stocks = [
            stock for stock in all_stocks
            if query_lower in stock['symbol'].lower() 
            or query_lower in stock['name'].lower()
            or query_lower in stock.get('sector', '').lower()
        ]
        
        return {
            "query": query,
            "matches": len(matching_stocks),
            "stocks": matching_stocks[:50]  # Limit to 50 results
        }
    except Exception as e:
        logging.error(f"Error searching stocks: {e}")
        raise HTTPException(status_code=500, detail=f"שגיאה בחיפוש מניות: {str(e)}")

@api_router.get("/stocks/by-sector/{sector}")  
async def get_stocks_by_sector(sector: str):
    """Get stocks by sector"""
    try:
        all_stocks = get_all_available_stocks()
        sector_stocks = [
            stock for stock in all_stocks
            if sector.lower() in stock.get('sector', '').lower()
        ]
        
        return {
            "sector": sector,
            "count": len(sector_stocks),
            "stocks": sector_stocks
        }
    except Exception as e:
        logging.error(f"Error getting stocks by sector: {e}")
        raise HTTPException(status_code=500, detail=f"שגיאה בקבלת מניות לפי סקטור: {str(e)}")

class BulkAnalysisRequest(BaseModel):
    symbols: List[str] = []
    max_stocks: int = 20  # Limit for performance
    filters: Dict[str, Any] = {}

@api_router.post("/bulk-market-scan")
async def bulk_market_scan(request: BulkAnalysisRequest):
    """Perform bulk analysis on multiple stocks with parallel processing"""
    try:
        if not request.symbols:
            # If no symbols provided, get top stocks from different sectors
            all_stocks = get_all_available_stocks()
            request.symbols = [stock['symbol'] for stock in all_stocks[:request.max_stocks]]
        
        # Limit the number of stocks for performance
        symbols_to_analyze = request.symbols[:request.max_stocks]
        
        results = []
        failed_symbols = []
        
        # Process in batches to avoid overwhelming the system
        batch_size = 5
        for i in range(0, len(symbols_to_analyze), batch_size):
            batch = symbols_to_analyze[i:i+batch_size]
            
            for symbol in batch:
                try:
                    # Create stock request
                    stock_request = StockRequest(symbol=symbol)
                    analysis = await analyze_stock(stock_request)
                    results.append({
                        'symbol': symbol,
                        'analysis': analysis,
                        'success': True
                    })
                except Exception as e:
                    logging.error(f"Error analyzing {symbol}: {e}")
                    failed_symbols.append({'symbol': symbol, 'error': str(e)})
                    continue
            
            # Small delay between batches to prevent rate limiting
            await asyncio.sleep(1)
        
        # Sort results by confidence score
        results.sort(key=lambda x: x['analysis'].trading_recommendation.confidence_score, reverse=True)
        
        return {
            "analyzed_count": len(results),
            "failed_count": len(failed_symbols),
            "analysis_results": results,
            "failed_symbols": failed_symbols,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
    except Exception as e:
        logging.error(f"Error in bulk market scan: {e}")
        raise HTTPException(status_code=500, detail=f"שגיאה בסריקת שוק מורחבת: {str(e)}")

@api_router.get("/market-overview")
async def market_overview():
    """Get market overview with indices"""
    try:
        market_data = get_market_indices()
        
        # Calculate market sentiment based on multiple factors
        spy_change = market_data.get('SPY', {}).get('change_percent', 0)
        vix_price = market_data.get('^VIX', {}).get('price', 20)
        
        # VIX interpretation: <20 = low fear, 20-30 = moderate, >30 = high fear
        fear_level = "נמוך" if vix_price < 20 else "בינוני" if vix_price < 30 else "גבוה"
        market_sentiment = "חיובי" if spy_change > 0 and vix_price < 25 else "שלילי" if spy_change < -0.5 or vix_price > 30 else "מעורב"
        
        return {
            "market_indices": market_data,
            "market_sentiment": market_sentiment,
            "fear_greed_level": fear_level,
            "vix_level": vix_price,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    except Exception as e:
        logging.error(f"Error getting market overview: {e}")
        raise HTTPException(status_code=500, detail=f"שגיאה בקבלת סקירת השוק: {str(e)}")

@api_router.get("/recommendations-summary")
async def get_recommendations_summary():
    """Get daily recommendations summary"""
    try:
        # Get today's signals
        today = datetime.now(timezone.utc).date()
        signals = await db.trading_signals.find({
            "created_at": {"$gte": today.isoformat()}
        }).to_list(100)
        
        # Categorize signals
        buy_signals = []
        sell_signals = []
        hold_signals = []
        
        for signal in signals:
            signal_obj = TradingSignal(**signal) if isinstance(signal.get('created_at'), str) else signal
            if signal_obj.signal_type == "BUY" and signal_obj.confidence_score > 0.6:
                buy_signals.append(signal_obj)
            elif signal_obj.signal_type == "SELL" and signal_obj.confidence_score > 0.6:
                sell_signals.append(signal_obj)
            else:
                hold_signals.append(signal_obj)
        
        # Sort by confidence
        buy_signals.sort(key=lambda x: x.confidence_score, reverse=True)
        sell_signals.sort(key=lambda x: x.confidence_score, reverse=True)
        
        return {
            "date": today.isoformat(),
            "total_analyzed": len(signals),
            "buy_opportunities": buy_signals[:5],  # Top 5
            "sell_opportunities": sell_signals[:5],
            "hold_positions": hold_signals[:3],
            "market_strength": "חזק" if len(buy_signals) > len(sell_signals) else "חלש" if len(sell_signals) > len(buy_signals) else "נייטרלי"
        }
        
    except Exception as e:
        logging.error(f"Error getting recommendations summary: {e}")
        raise HTTPException(status_code=500, detail=f"שגיאה בקבלת סיכום המלצות: {str(e)}")

@api_router.get("/market-sectors")
async def get_market_sectors():
    """Get all available market sectors with stock counts"""
    try:
        all_stocks = get_all_available_stocks()
        
        # Count stocks by sector
        sector_counts = {}
        for stock in all_stocks:
            sector = stock.get('sector', 'Unknown')
            if sector not in sector_counts:
                sector_counts[sector] = {
                    'count': 0,
                    'stocks': [],
                    'top_symbols': []
                }
            sector_counts[sector]['count'] += 1
            sector_counts[sector]['stocks'].append(stock)
            
            # Keep top 5 symbols per sector
            if len(sector_counts[sector]['top_symbols']) < 5:
                sector_counts[sector]['top_symbols'].append(stock['symbol'])
        
        # Format response
        sectors = []
        for sector_name, data in sector_counts.items():
            sectors.append({
                'name': sector_name,
                'stock_count': data['count'],
                'top_symbols': data['top_symbols'],
                'hebrew_name': translate_sector_name(sector_name)
            })
        
        # Sort by stock count
        sectors.sort(key=lambda x: x['stock_count'], reverse=True)
        
        return {
            "total_sectors": len(sectors),
            "sectors": sectors,
            "total_stocks": len(all_stocks)
        }
        
    except Exception as e:
        logging.error(f"Error getting market sectors: {e}")
        raise HTTPException(status_code=500, detail=f"שגיאה בקבלת סקטורי השוק: {str(e)}")

@api_router.get("/market-analysis/comprehensive")
async def get_comprehensive_market_analysis_endpoint():
    """Get comprehensive market analysis with sector performance and gaps"""
    try:
        analysis = await get_comprehensive_market_analysis()
        return analysis
    except Exception as e:
        logging.error(f"Error getting comprehensive market analysis: {e}")
        raise HTTPException(status_code=500, detail=f"שגיאה בניתוח שוק מקיף: {str(e)}")

@api_router.get("/sectors/{sector_name}/analysis")
async def analyze_specific_sector(sector_name: str):
    """Get detailed analysis of a specific sector"""
    try:
        all_stocks = get_all_available_stocks()
        sector_stocks = [stock for stock in all_stocks if stock.get('sector', '').lower() == sector_name.lower()]
        
        if not sector_stocks:
            raise HTTPException(status_code=404, detail=f"סקטור {sector_name} לא נמצא")
        
        analysis = await analyze_sector_performance(sector_name, sector_stocks)
        
        # Add subsector information
        subsectors = get_detailed_subsectors()
        analysis['subsectors'] = subsectors.get(sector_name, [])
        
        return analysis
        
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error analyzing sector {sector_name}: {e}")
        raise HTTPException(status_code=500, detail=f"שגיאה בניתוח סקטור: {str(e)}")

@api_router.get("/stocks/{symbol}/gaps")
async def analyze_stock_gaps(symbol: str):
    """Analyze price gaps for a specific stock"""
    try:
        ticker = yf.Ticker(symbol.upper())
        hist = ticker.history(period="1mo")  # Get more data for gap analysis
        
        if hist.empty:
            raise HTTPException(status_code=404, detail=f"לא נמצאו נתונים עבור {symbol}")
        
        gap_analysis = detect_price_gaps(hist)
        
        # Add more detailed gap information
        detailed_gaps = []
        for i in range(1, min(len(hist), 10)):  # Check last 10 days
            current = hist.iloc[-i]
            previous = hist.iloc[-i-1]
            
            gap_up = current['Low'] > previous['High']
            gap_down = current['High'] < previous['Low']
            
            if gap_up or gap_down:
                gap_type = 'עליה' if gap_up else 'ירידה'
                if gap_up:
                    gap_size = (current['Low'] - previous['High']) / previous['High'] * 100
                else:
                    gap_size = (previous['Low'] - current['High']) / previous['Low'] * 100
                
                detailed_gaps.append({
                    'date': hist.index[-i].strftime('%Y-%m-%d'),
                    'type': f'גאפ {gap_type}',
                    'size_percent': round(gap_size, 2),
                    'strength': 'חזק' if gap_size > 3 else 'בינוני' if gap_size > 1 else 'חלש',
                    'days_ago': i
                })
        
        return {
            'symbol': symbol.upper(),
            'current_gap_analysis': gap_analysis,
            'detailed_gaps_history': detailed_gaps[:5],  # Last 5 gaps
            'total_gaps_found': len(detailed_gaps),
            'analysis_period': '30 ימים'
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error analyzing gaps for {symbol}: {e}")
        raise HTTPException(status_code=500, detail=f"שגיאה בניתוח גאפים: {str(e)}")

class SectorComparisonRequest(BaseModel):
    sectors: List[str] = ["Technology", "Healthcare", "Financial Services"]

@api_router.post("/sectors/compare")
async def compare_sectors(request: SectorComparisonRequest):
    """Compare performance of multiple sectors"""
    try:
        all_stocks = get_all_available_stocks()
        sector_comparisons = []
        
        for sector_name in request.sectors:
            sector_stocks = [stock for stock in all_stocks if stock.get('sector', '') == sector_name]
            if sector_stocks:
                analysis = await analyze_sector_performance(sector_name, sector_stocks)
                sector_comparisons.append(analysis)
        
        # Sort by performance
        sector_comparisons.sort(key=lambda x: x.get('average_performance', 0), reverse=True)
        
        # Create comparison summary
        best_sector = sector_comparisons[0] if sector_comparisons else None
        worst_sector = sector_comparisons[-1] if sector_comparisons else None
        
        return {
            'comparison_results': sector_comparisons,
            'best_performing_sector': {
                'name': best_sector['hebrew_name'],
                'performance': f"{best_sector['average_performance']}%",
                'strength': best_sector['sector_strength']
            } if best_sector else None,
            'worst_performing_sector': {
                'name': worst_sector['hebrew_name'],
                'performance': f"{worst_sector['average_performance']}%",
                'strength': worst_sector['sector_strength']
            } if worst_sector else None,
            'total_sectors_compared': len(sector_comparisons)
        }
        
    except Exception as e:
        logging.error(f"Error comparing sectors: {e}")
        raise HTTPException(status_code=500, detail=f"שגיאה בהשוואת סקטורים: {str(e)}")

def translate_sector_name(sector: str) -> str:
    """Translate sector names to Hebrew"""
    translations = {
        'Technology': 'טכנולוגיה',
        'Healthcare': 'בריאות',
        'Financial Services': 'שירותים פיננסיים',
        'Consumer Discretionary': 'צריכה בלתי הכרחית',
        'Consumer Staples': 'צריכה הכרחית',
        'Communication Services': 'שירותי תקשורת',
        'Industrials': 'תעשייה',
        'Energy': 'אנרגיה',
        'Materials': 'חומרים',
        'Utilities': 'שירותים ציבוריים',
        'Real Estate': 'נדלן',
        'Unknown': 'לא ידוע'
    }
    return translations.get(sector, sector)

# Advanced Sector Analysis Functions
def detect_price_gaps(data: pd.DataFrame) -> Dict[str, Any]:
    """Detect price gaps in stock data"""
    try:
        if len(data) < 5:
            return {'has_gap': False, 'gap_type': 'לא זמין', 'gap_strength': 'לא זמין'}
        
        gaps = []
        
        for i in range(1, min(len(data), 5)):  # Check last 5 days
            current = data.iloc[-i]
            previous = data.iloc[-i-1]
            
            # Gap up - today's low > yesterday's high
            if current['Low'] > previous['High']:
                gap_size = (current['Low'] - previous['High']) / previous['High'] * 100
                gaps.append({
                    'type': 'גאפ עליה',
                    'size_percent': gap_size,
                    'strength': 'חזק' if gap_size > 3 else 'בינוני' if gap_size > 1 else 'חלש',
                    'date': i
                })
            
            # Gap down - today's high < yesterday's low  
            elif current['High'] < previous['Low']:
                gap_size = (previous['Low'] - current['High']) / previous['Low'] * 100
                gaps.append({
                    'type': 'גאפ ירידה',
                    'size_percent': gap_size,
                    'strength': 'חזק' if gap_size > 3 else 'בינוני' if gap_size > 1 else 'חלש',
                    'date': i
                })
        
        if gaps:
            # Return most recent gap
            latest_gap = gaps[0]
            return {
                'has_gap': True,
                'gap_type': latest_gap['type'],
                'gap_strength': latest_gap['strength'],
                'gap_size': round(latest_gap['size_percent'], 2),
                'gap_analysis': f"{latest_gap['type']} {latest_gap['strength']} של {latest_gap['size_percent']:.1f}%"
            }
        else:
            return {
                'has_gap': False,
                'gap_type': 'אין גאפ',
                'gap_strength': 'לא רלוונטי',
                'gap_size': 0,
                'gap_analysis': 'לא זוהו גאפים משמעותיים'
            }
            
    except Exception as e:
        logging.error(f"Error detecting gaps: {e}")
        return {'has_gap': False, 'gap_type': 'שגיאה', 'gap_strength': 'לא זמין'}

def get_detailed_subsectors() -> Dict[str, List[str]]:
    """Get detailed subsector mapping"""
    return {
        'Technology': [
            'Software', 'Semiconductors', 'Hardware', 'Cloud Computing', 
            'Artificial Intelligence', 'Cybersecurity', 'Fintech'
        ],
        'Healthcare': [
            'Pharmaceuticals', 'Biotechnology', 'Medical Devices', 
            'Healthcare Services', 'Digital Health'
        ],
        'Financial Services': [
            'Banks', 'Insurance', 'Investment Services', 'Payment Processing',
            'Real Estate Finance', 'Cryptocurrency'
        ],
        'Consumer Discretionary': [
            'E-commerce', 'Retail', 'Automotive', 'Entertainment',
            'Travel & Leisure', 'Luxury Goods'
        ],
        'Consumer Staples': [
            'Food & Beverages', 'Household Products', 'Personal Care',
            'Tobacco', 'Grocery Retail'
        ],
        'Communication Services': [
            'Social Media', 'Telecommunications', 'Media & Entertainment',
            'Gaming', 'Streaming Services'
        ],
        'Industrials': [
            'Aerospace & Defense', 'Airlines', 'Logistics', 
            'Manufacturing', 'Construction'
        ],
        'Energy': [
            'Oil & Gas', 'Renewable Energy', 'Energy Storage',
            'Oil Services', 'Clean Technology'
        ],
        'Materials': [
            'Chemicals', 'Mining', 'Steel', 'Construction Materials'
        ],
        'Utilities': [
            'Electric Utilities', 'Gas Utilities', 'Water Utilities', 
            'Renewable Utilities'
        ],
        'Real Estate': [
            'REITs', 'Real Estate Development', 'Property Management'
        ]
    }

async def analyze_sector_performance(sector_name: str, stocks: List[Dict]) -> Dict[str, Any]:
    """Analyze performance of a specific sector"""
    try:
        sector_symbols = [stock['symbol'] for stock in stocks[:10]]  # Limit for performance
        
        sector_data = {
            'name': sector_name,
            'hebrew_name': translate_sector_name(sector_name),
            'stock_count': len(stocks),
            'analyzed_stocks': 0,
            'performance_data': [],
            'gaps_detected': [],
            'sector_strength': 'בינוני'
        }
        
        positive_performers = 0
        total_change = 0
        gap_count = 0
        
        # Analyze sample of stocks from the sector
        for symbol in sector_symbols[:5]:  # Analyze 5 stocks max per sector
            try:
                ticker = yf.Ticker(symbol)
                hist = ticker.history(period="5d")
                
                if not hist.empty and len(hist) >= 2:
                    current_price = hist['Close'].iloc[-1]
                    prev_price = hist['Close'].iloc[-2]
                    change_percent = (current_price - prev_price) / prev_price * 100
                    
                    # Detect gaps for this stock
                    gap_data = detect_price_gaps(hist)
                    if gap_data['has_gap']:
                        gap_count += 1
                        sector_data['gaps_detected'].append({
                            'symbol': symbol,
                            'gap_analysis': gap_data['gap_analysis'],
                            'gap_strength': gap_data['gap_strength']
                        })
                    
                    sector_data['performance_data'].append({
                        'symbol': symbol,
                        'change_percent': round(change_percent, 2),
                        'current_price': round(current_price, 2),
                        'gap_info': gap_data
                    })
                    
                    total_change += change_percent
                    if change_percent > 0:
                        positive_performers += 1
                    
                    sector_data['analyzed_stocks'] += 1
                    
            except Exception as e:
                logging.error(f"Error analyzing {symbol}: {e}")
                continue
        
        # Calculate sector strength
        if sector_data['analyzed_stocks'] > 0:
            avg_performance = total_change / sector_data['analyzed_stocks']
            positive_ratio = positive_performers / sector_data['analyzed_stocks']
            
            # Determine sector strength
            if avg_performance > 2 and positive_ratio > 0.6:
                sector_strength = 'חזק'
            elif avg_performance < -2 or positive_ratio < 0.3:
                sector_strength = 'חלש'  
            else:
                sector_strength = 'בינוני'
            
            sector_data.update({
                'sector_strength': sector_strength,
                'average_performance': round(avg_performance, 2),
                'positive_performers': positive_performers,
                'positive_ratio': round(positive_ratio * 100, 1),
                'gap_frequency': round((gap_count / sector_data['analyzed_stocks']) * 100, 1),
                'performance_summary': f"{sector_strength} - ביצועים ממוצעים {avg_performance:.1f}%"
            })
        
        return sector_data
        
    except Exception as e:
        logging.error(f"Error analyzing sector {sector_name}: {e}")
        return {
            'name': sector_name,
            'hebrew_name': translate_sector_name(sector_name),
            'sector_strength': 'לא ידוע',
            'error': str(e)
        }

async def get_comprehensive_market_analysis():
    """Get comprehensive analysis of all sectors and market gaps"""
    try:
        all_stocks = get_all_available_stocks()
        
        # Group stocks by sector
        sectors = {}
        for stock in all_stocks:
            sector = stock.get('sector', 'Unknown')
            if sector not in sectors:
                sectors[sector] = []
            sectors[sector].append(stock)
        
        # Analyze each sector
        sector_analyses = []
        
        for sector_name, sector_stocks in sectors.items():
            if len(sector_stocks) >= 3:  # Only analyze sectors with at least 3 stocks
                sector_analysis = await analyze_sector_performance(sector_name, sector_stocks)
                sector_analyses.append(sector_analysis)
        
        # Sort sectors by strength
        sector_analyses.sort(key=lambda x: x.get('average_performance', 0), reverse=True)
        
        # Calculate market-wide statistics
        strong_sectors = [s for s in sector_analyses if s.get('sector_strength') == 'חזק']
        weak_sectors = [s for s in sector_analyses if s.get('sector_strength') == 'חלש']
        
        total_gaps = sum(len(s.get('gaps_detected', [])) for s in sector_analyses)
        
        market_sentiment = 'חיובי' if len(strong_sectors) > len(weak_sectors) else 'שלילי' if len(weak_sectors) > len(strong_sectors) else 'מעורב'
        
        # Get subsector mapping
        subsectors = get_detailed_subsectors()
        
        return {
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'market_sentiment': market_sentiment,
            'total_sectors_analyzed': len(sector_analyses),
            'strong_sectors_count': len(strong_sectors),
            'weak_sectors_count': len(weak_sectors),
            'total_gaps_detected': total_gaps,
            'sector_analyses': sector_analyses,
            'strong_sectors': strong_sectors,
            'weak_sectors': weak_sectors,
            'subsector_mapping': subsectors,
            'market_summary': f"השוק {market_sentiment} - {len(strong_sectors)} סקטורים חזקים, {len(weak_sectors)} חלשים"
        }
        
    except Exception as e:
        logging.error(f"Error in comprehensive market analysis: {e}")
        raise HTTPException(status_code=500, detail=f"שגיאה בניתוח השוק המקיף: {str(e)}")

@api_router.get("/comprehensive-analysis/{symbol}")
async def get_comprehensive_analysis(symbol: str):
    """Get comprehensive financial analysis for a stock"""
    try:
        symbol = symbol.upper()
        
        # Get comprehensive financial analysis
        comprehensive_data = get_comprehensive_financial_analysis(symbol)
        
        # Get company news for additional context
        company_name = comprehensive_data.get('basic_info', {}).get('industry', '')
        news_data = get_company_news(symbol, company_name)
        
        return {
            "symbol": symbol,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "financial_analysis": comprehensive_data,
            "recent_news": news_data[:3],  # Top 3 news items
            "analysis_summary": {
                "investment_grade": comprehensive_data.get('financial_health', {}).get('overall_health', 'לא ידוע'),
                "growth_outlook": comprehensive_data.get('growth_metrics', {}).get('growth_potential', 'לא ידוע'),
                "risk_level": comprehensive_data.get('risk_assessment', {}).get('risk_level', 'בינוני'),
                "next_quarter_outlook": comprehensive_data.get('outlook', {}).get('next_quarter', 'לא ידוע'),
                "key_strengths": comprehensive_data.get('growth_metrics', {}).get('growth_factors', []),
                "investment_thesis": comprehensive_data.get('outlook', {}).get('investment_thesis', 'ניתוח לא זמין')
            }
        }
        
    except Exception as e:
        logging.error(f"Error getting comprehensive analysis for {symbol}: {e}")
        raise HTTPException(status_code=500, detail=f"שגיאה בקבלת ניתוח מקיף: {str(e)}")

# Include the router in the main app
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

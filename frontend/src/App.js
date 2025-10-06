import React, { useState, useEffect } from 'react';
import { BrowserRouter, Routes, Route, Link, useLocation } from 'react-router-dom';
import axios from 'axios';
import { Card, CardContent, CardHeader, CardTitle } from './components/ui/card';
import { Button } from './components/ui/button';
import { Input } from './components/ui/input';
import { Badge } from './components/ui/badge';
import { Alert, AlertDescription } from './components/ui/alert';
import { Tabs, TabsContent, TabsList, TabsTrigger } from './components/ui/tabs';
import { Progress } from './components/ui/progress';
import './App.css';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

// Trading Dashboard Component
const TradingDashboard = () => {
  const [marketData, setMarketData] = useState(null);
  const [tradingSignals, setTradingSignals] = useState([]);
  const [selectedStock, setSelectedStock] = useState('');
  const [stockAnalysis, setStockAnalysis] = useState(null);
  const [loading, setLoading] = useState(false);
  const [scanResults, setScanResults] = useState([]);
  const [error, setError] = useState('');
  const [recommendationsSummary, setRecommendationsSummary] = useState(null);
  const [allStocks, setAllStocks] = useState([]);
  const [filteredStocks, setFilteredStocks] = useState([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedSector, setSelectedSector] = useState('');
  const [marketSectors, setMarketSectors] = useState([]);
  const [showStockPicker, setShowStockPicker] = useState(false);
  const [bulkScanResults, setBulkScanResults] = useState(null);
  const [bulkScanLoading, setBulkScanLoading] = useState(false);
  const [marketAnalysis, setMarketAnalysis] = useState(null);
  const [showSectorAnalysis, setShowSectorAnalysis] = useState(false);
  const [sectorAnalysisLoading, setSectorAnalysisLoading] = useState(false);

  // Load initial data
  useEffect(() => {
    loadMarketOverview();
    loadTradingSignals();
    loadRecommendationsSummary();
    loadAllStocks();
    loadMarketSectors();
    loadMarketAnalysis();
  }, []);

  // Filter stocks when search query or sector changes
  useEffect(() => {
    filterStocks();
  }, [searchQuery, selectedSector, allStocks]);

  const loadMarketOverview = async () => {
    try {
      const response = await axios.get(`${API}/market-overview`);
      setMarketData(response.data);
    } catch (error) {
      console.error('שגיאה בטעינת נתוני השוק:', error);
      setError('שגיאה בטעינת נתוני השוק');
    }
  };

  const loadTradingSignals = async () => {
    try {
      const response = await axios.get(`${API}/trading-signals`);
      setTradingSignals(response.data);
    } catch (error) {
      console.error('שגיאה בטעינת אותות מסחר:', error);
    }
  };

  const loadRecommendationsSummary = async () => {
    try {
      const response = await axios.get(`${API}/recommendations-summary`);
      setRecommendationsSummary(response.data);
    } catch (error) {
      console.error('שגיאה בטעינת סיכום המלצות:', error);
    }
  };

  const loadAllStocks = async () => {
    try {
      const response = await axios.get(`${API}/all-stocks`);
      setAllStocks(response.data.stocks);
      setFilteredStocks(response.data.stocks);
    } catch (error) {
      console.error('שגיאה בטעינת רשימת המניות:', error);
    }
  };

  const loadMarketSectors = async () => {
    try {
      const response = await axios.get(`${API}/market-sectors`);
      setMarketSectors(response.data.sectors);
    } catch (error) {
      console.error('שגיאה בטעינת סקטורים:', error);
    }
  };

  const filterStocks = () => {
    let filtered = allStocks;

    // Filter by search query
    if (searchQuery.trim()) {
      const query = searchQuery.toLowerCase();
      filtered = filtered.filter(stock =>
        stock.symbol.toLowerCase().includes(query) ||
        stock.name.toLowerCase().includes(query) ||
        (stock.sector && stock.sector.toLowerCase().includes(query))
      );
    }

    // Filter by sector
    if (selectedSector) {
      filtered = filtered.filter(stock => stock.sector === selectedSector);
    }

    setFilteredStocks(filtered.slice(0, 100)); // Limit to 100 for performance
  };

  const selectStockFromPicker = (symbol) => {
    setSelectedStock(symbol);
    setShowStockPicker(false);
  };

  const performBulkScan = async (symbols = []) => {
    setBulkScanLoading(true);
    setError('');
    setBulkScanResults(null);

    try {
      const payload = {
        symbols: symbols.length > 0 ? symbols : [],
        max_stocks: 15
      };

      const response = await axios.post(`${API}/bulk-market-scan`, payload);
      setBulkScanResults(response.data);
    } catch (error) {
      console.error('שגיאה בסריקת שוק מורחבת:', error);
      setError('שגיאה בסריקת שוק מורחבת');
    } finally {
      setBulkScanLoading(false);
    }
  };

  const loadMarketAnalysis = async () => {
    setSectorAnalysisLoading(true);
    try {
      const response = await axios.get(`${API}/market-analysis/comprehensive`);
      setMarketAnalysis(response.data);
    } catch (error) {
      console.error('שגיאה בטעינת ניתוח שוק:', error);
    } finally {
      setSectorAnalysisLoading(false);
    }
  };

  const getSectorStrengthColor = (strength) => {
    switch (strength) {
      case 'חזק': return 'bg-green-100 border-green-300 text-green-800';
      case 'חלש': return 'bg-red-100 border-red-300 text-red-800';
      default: return 'bg-yellow-100 border-yellow-300 text-yellow-800';
    }
  };

  const getGapStrengthColor = (strength) => {
    switch (strength) {
      case 'חזק': return 'text-red-600 font-bold';
      case 'בינוני': return 'text-orange-600 font-semibold';
      case 'חלש': return 'text-blue-600';
      default: return 'text-gray-600';
    }
  };

  const translate_sector_name = (sector) => {
    const translations = {
      'Technology': 'טכנולוגיה',
      'Healthcare': 'בריאות',
      'Financial Services': 'שירותים פיננסיים',
      'Consumer Cyclical': 'צרכני מחזורי',
      'Communication Services': 'שירותי תקשורת',
      'Industrials': 'תעשייה',
      'Consumer Defensive': 'צרכני הגנתי',
      'Energy': 'אנרגיה',
      'Utilities': 'שירותים',
      'Real Estate': 'נדלן',
      'Basic Materials': 'חומרי גלם'
    };
    return translations[sector] || sector;
  };

  const analyzeStock = async () => {
    if (!selectedStock.trim()) {
      setError('אנא הכנס סימול מניה');
      return;
    }

    setLoading(true);
    setError('');
    setStockAnalysis(null);
    
    try {
      const response = await axios.post(`${API}/analyze-stock`, {
        symbol: selectedStock.toUpperCase()
      });
      setStockAnalysis(response.data);
      loadTradingSignals(); // Refresh signals
      loadRecommendationsSummary(); // Refresh summary
    } catch (error) {
      console.error('שגיאה בניתוח המניה:', error);
      setError(error.response?.data?.detail || 'שגיאה בניתוח המניה');
    } finally {
      setLoading(false);
    }
  };

  const scanMarket = async () => {
    setLoading(true);
    setError('');
    setScanResults([]);
    
    try {
      const response = await axios.post(`${API}/market-scan`, {
        symbols: ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA', 'META', 'NVDA', 'NFLX']
      });
      setScanResults(response.data);
      loadRecommendationsSummary(); // Refresh summary after scan
    } catch (error) {
      console.error('שגיאה בסריקת השוק:', error);
      setError('שגיאה בסריקת השוק');
    } finally {
      setLoading(false);
    }
  };

  const getSignalColor = (signalType) => {
    switch (signalType) {
      case 'BUY': return 'bg-emerald-500';
      case 'SELL': return 'bg-red-500';
      default: return 'bg-amber-500';
    }
  };

  const getSignalText = (signalType) => {
    switch (signalType) {
      case 'BUY': return 'קניה';
      case 'SELL': return 'מכירה';
      default: return 'החזקה';
    }
  };

  const getOrderTypeText = (orderType) => {
    switch (orderType) {
      case 'MARKET': return 'שוק';
      case 'LIMIT': return 'לימיט';
      case 'STOP_LIMIT': return 'סטופ לימיט';
      case 'STOP_MARKET': return 'סטופ שוק';
      default: return orderType;
    }
  };

  const getOrderTypeExplanation = (orderType) => {
    switch (orderType) {
      case 'MARKET': return 'ביצוע מיידי במחיר השוק';
      case 'LIMIT': return 'ביצוע במחיר מוגדר או טוב יותר';
      case 'STOP_LIMIT': return 'הפעלה אחרי פריצת רמה + ביצוע בלימיט';
      case 'STOP_MARKET': return 'הפעלה אחרי פריצת רמה + ביצוע מיידי';
      default: return 'סוג פקודה מתקדם';
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-blue-50 p-4 font-['Inter',sans-serif]" dir="rtl">
      <div className="max-w-7xl mx-auto space-y-6">
        {/* Header */}
        <div className="text-center py-8">
          <h1 className="text-4xl font-bold text-slate-800 mb-2" data-testid="main-title">
            📈 בוט המסחר האוטומטי
          </h1>
          <p className="text-slate-600 text-lg">
            ניתוח חכם של מניות אמריקאיות לסווינג טריידינג
          </p>
        </div>

        {/* Market Overview */}
        {marketData && (
          <Card className="shadow-lg border-0 bg-white/80 backdrop-blur-sm">
            <CardHeader>
              <CardTitle className="text-xl text-slate-800">סקירת השוק</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                {marketData.market_indices && Object.entries(marketData.market_indices).map(([symbol, data]) => (
                  <div key={symbol} className="p-4 rounded-lg bg-slate-50 border">
                    <div className="flex justify-between items-center">
                      <div>
                        <h3 className="font-semibold text-slate-800">{data.name}</h3>
                        <p className="text-2xl font-bold text-slate-900">
                          {symbol === '^VIX' ? data.price?.toFixed(1) : `$${data.price?.toFixed(2)}`}
                        </p>
                      </div>
                      <div className={`px-3 py-1 rounded-full text-white text-sm font-medium ${
                        symbol === '^VIX' 
                          ? (data.price > 30 ? 'bg-red-500' : data.price > 20 ? 'bg-amber-500' : 'bg-emerald-500')
                          : (data.change_percent > 0 ? 'bg-emerald-500' : data.change_percent < 0 ? 'bg-red-500' : 'bg-slate-400')
                      }`}>
                        {symbol === '^VIX' 
                          ? (data.price > 30 ? 'פחד גבוה' : data.price > 20 ? 'פחד בינוני' : 'פחד נמוך')
                          : `${data.change_percent > 0 ? '+' : ''}${data.change_percent?.toFixed(2)}%`
                        }
                      </div>
                    </div>
                    <p className="text-sm text-slate-600 mt-1">{data.trend}</p>
                  </div>
                ))}
              </div>
              <div className="mt-4 grid grid-cols-2 md:grid-cols-4 gap-4">
                <div className="p-4 bg-blue-50 rounded-lg border">
                  <p className="text-center text-slate-700">
                    <span className="font-semibold">מצב השוק:</span> {marketData.market_sentiment}
                  </p>
                </div>
                <div className="p-4 bg-purple-50 rounded-lg border">
                  <p className="text-center text-slate-700">
                    <span className="font-semibold">רמת פחד:</span> {marketData.fear_greed_level}
                  </p>
                </div>
                {marketData.market_indices?.SPY?.pe_ratio && (
                  <div className="p-4 bg-green-50 rounded-lg border">
                    <p className="text-center text-slate-700">
                      <span className="font-semibold">P/E של S&P:</span> {marketData.market_indices.SPY.pe_ratio}
                    </p>
                  </div>
                )}
                {marketData.market_analysis?.market_phase && (
                  <div className="p-4 bg-orange-50 rounded-lg border">
                    <p className="text-center text-slate-700">
                      <span className="font-semibold">שלב שוק:</span> {marketData.market_analysis.market_phase}
                    </p>
                  </div>
                )}
              </div>
            </CardContent>
          </Card>
        )}

        {/* Daily Recommendations Summary */}
        {recommendationsSummary && (
          <Card className="shadow-lg border-0 bg-gradient-to-r from-emerald-50 to-blue-50 backdrop-blur-sm">
            <CardHeader>
              <CardTitle className="text-xl text-slate-800">סיכום המלצות יומי</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
                <div className="text-center p-3 bg-white rounded-lg border">
                  <div className="text-2xl font-bold text-emerald-600">{recommendationsSummary.buy_opportunities?.length || 0}</div>
                  <div className="text-sm text-slate-600">הזדמנויות קניה</div>
                </div>
                <div className="text-center p-3 bg-white rounded-lg border">
                  <div className="text-2xl font-bold text-red-600">{recommendationsSummary.sell_opportunities?.length || 0}</div>
                  <div className="text-sm text-slate-600">הזדמנויות מכירה</div>
                </div>
                <div className="text-center p-3 bg-white rounded-lg border">
                  <div className="text-2xl font-bold text-amber-600">{recommendationsSummary.hold_positions?.length || 0}</div>
                  <div className="text-sm text-slate-600">החזקות מומלצות</div>
                </div>
                <div className="text-center p-3 bg-white rounded-lg border">
                  <div className={`text-2xl font-bold ${
                    recommendationsSummary.market_strength === 'חזק' ? 'text-emerald-600' : 
                    recommendationsSummary.market_strength === 'חלש' ? 'text-red-600' : 'text-slate-600'
                  }`}>
                    {recommendationsSummary.market_strength}
                  </div>
                  <div className="text-sm text-slate-600">חוזק השוק</div>
                </div>
              </div>

              {/* Top Buy Opportunities */}
              {recommendationsSummary.buy_opportunities?.length > 0 && (
                <div className="mb-4">
                  <h4 className="font-semibold text-slate-800 mb-2">🔥 הזדמנויות קניה חמות</h4>
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-2">
                    {recommendationsSummary.buy_opportunities.slice(0, 3).map((signal, index) => (
                      <div key={signal.id} className="p-3 bg-emerald-50 rounded-lg border border-emerald-200">
                        <div className="flex justify-between items-center">
                          <span className="font-semibold text-emerald-800">{signal.symbol}</span>
                          <Badge className="bg-emerald-500 text-white text-xs">
                            {(signal.confidence_score * 100).toFixed(0)}%
                          </Badge>
                        </div>
                        <div className="text-xs text-emerald-700 mt-1">
                          כניסה: ${signal.entry_price?.toFixed(2)} | יעד: ${signal.take_profit?.toFixed(2)}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        )}

        {/* Main Trading Interface */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Stock Analysis */}
          <Card className="shadow-lg border-0 bg-white/80 backdrop-blur-sm">
            <CardHeader>
              <CardTitle className="text-xl text-slate-800">ניתוח מניה</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex gap-2">
                <Input
                  type="text"
                  placeholder="הכנס סימול מניה (לדוגמה: AAPL)"
                  value={selectedStock}
                  onChange={(e) => setSelectedStock(e.target.value)}
                  className="flex-1"
                  data-testid="stock-symbol-input"
                />
                <Button 
                  onClick={analyzeStock} 
                  disabled={loading}
                  className="bg-blue-600 hover:bg-blue-700 text-white"
                  data-testid="analyze-stock-btn"
                >
                  {loading ? 'מנתח...' : 'נתח'}
                </Button>
                <Button 
                  onClick={() => setShowStockPicker(true)}
                  className="bg-purple-600 hover:bg-purple-700 text-white"
                  data-testid="stock-picker-btn"
                >
                  בחר מניה
                </Button>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-2">
                <Button 
                  onClick={scanMarket} 
                  disabled={loading}
                  className="bg-emerald-600 hover:bg-emerald-700 text-white"
                  data-testid="market-scan-btn"
                >
                  {loading ? 'סורק שוק...' : 'סריקת שוק מובחרת'}
                </Button>
                
                <Button 
                  onClick={() => performBulkScan()}
                  disabled={bulkScanLoading}
                  className="bg-orange-600 hover:bg-orange-700 text-white"
                  data-testid="bulk-scan-btn"
                >
                  {bulkScanLoading ? 'סורק כל השוק...' : 'סריקת שוק מלאה'}
                </Button>

                <Button 
                  onClick={() => setShowSectorAnalysis(true)}
                  disabled={sectorAnalysisLoading}
                  className="bg-indigo-600 hover:bg-indigo-700 text-white"
                  data-testid="sector-analysis-btn"
                >
                  {sectorAnalysisLoading ? 'מנתח סקטורים...' : 'ניתוח סקטורים'}
                </Button>
              </div>

              {error && (
                <Alert className="border-red-200 bg-red-50">
                  <AlertDescription className="text-red-700">{error}</AlertDescription>
                </Alert>
              )}

              {/* Stock Analysis Results */}
              {stockAnalysis && (
                <div className="space-y-4 p-4 bg-slate-50 rounded-lg border" data-testid="stock-analysis-results">
                  <div className="flex justify-between items-center">
                    <h3 className="font-bold text-lg text-slate-800">{stockAnalysis.symbol}</h3>
                    <span className="text-2xl font-bold text-slate-900">
                      ${stockAnalysis.current_price?.toFixed(2)}
                    </span>
                  </div>

                  {/* Technical Indicators */}
                  <div className="mb-4">
                    <h4 className="font-semibold text-slate-800 mb-2">📊 ניתוח טכני מתקדם</h4>
                    
                    {/* Overall Trend */}
                    {stockAnalysis.technical_indicators?.overall_trend && (
                      <div className="mb-3 p-2 bg-gradient-to-r from-blue-100 to-green-100 rounded border-l-4 border-blue-500">
                        <span className="font-semibold text-blue-800">מגמה כללית: </span>
                        <span className={`font-bold ${
                          stockAnalysis.technical_indicators.overall_trend === 'עולה חזק' ? 'text-green-600' :
                          stockAnalysis.technical_indicators.overall_trend === 'יורד חזק' ? 'text-red-600' : 'text-amber-600'
                        }`}>
                          {stockAnalysis.technical_indicators.overall_trend}
                        </span>
                      </div>
                    )}

                    {/* EMA Analysis */}
                    {stockAnalysis.technical_indicators?.ema_analysis && (
                      <div className="mb-3">
                        <h5 className="font-semibold text-slate-700 mb-2">ממוצעים נעים (EMA)</h5>
                        <div className="grid grid-cols-2 gap-2 text-xs">
                          {Object.entries(stockAnalysis.technical_indicators.ema_analysis).map(([key, data]) => (
                            <div key={key} className={`p-2 rounded border ${data.status === 'חיובי' ? 'bg-green-50 border-green-200' : data.status === 'שלילי' ? 'bg-red-50 border-red-200' : 'bg-gray-50'}`}>
                              <div className="font-semibold">{key.toUpperCase()}: ${data.value?.toFixed(2) || 'N/A'}</div>
                              <div className={`text-xs ${data.status === 'חיובי' ? 'text-green-700' : data.status === 'שלילי' ? 'text-red-700' : 'text-gray-600'}`}>
                                {data.signal}
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    {/* RSI & MACD */}
                    <div className="grid grid-cols-2 gap-3 mb-3">
                      {stockAnalysis.technical_indicators?.rsi_analysis && (
                        <div className={`p-3 rounded border ${stockAnalysis.technical_indicators.rsi_analysis.status === 'חיובי' ? 'bg-green-50 border-green-200' : stockAnalysis.technical_indicators.rsi_analysis.status === 'שלילי' ? 'bg-red-50 border-red-200' : 'bg-gray-50'}`}>
                          <div className="font-semibold text-sm">RSI: {stockAnalysis.technical_indicators.rsi_analysis.value?.toFixed(1) || 'N/A'}</div>
                          <div className="text-xs text-slate-600">{stockAnalysis.technical_indicators.rsi_analysis.signal}</div>
                        </div>
                      )}
                      
                      {stockAnalysis.technical_indicators?.macd_analysis && (
                        <div className={`p-3 rounded border ${stockAnalysis.technical_indicators.macd_analysis.status === 'חיובי' ? 'bg-green-50 border-green-200' : stockAnalysis.technical_indicators.macd_analysis.status === 'שלילי' ? 'bg-red-50 border-red-200' : 'bg-gray-50'}`}>
                          <div className="font-semibold text-sm">MACD: {stockAnalysis.technical_indicators.macd_analysis.macd?.toFixed(3) || 'N/A'}</div>
                          <div className="text-xs text-slate-600">{stockAnalysis.technical_indicators.macd_analysis.crossover}</div>
                        </div>
                      )}
                    </div>

                    {/* Support & Resistance */}
                    {stockAnalysis.technical_indicators?.support_resistance && (
                      <div className="mb-3">
                        <h5 className="font-semibold text-slate-700 mb-2">תמיכה והתנגדות</h5>
                        <div className="grid grid-cols-2 gap-2 text-xs">
                          {stockAnalysis.technical_indicators.support_resistance.support_levels?.map((level, index) => (
                            <div key={index} className="p-2 bg-green-50 rounded border border-green-200">
                              <span className="font-semibold">תמיכה: ${level.level?.toFixed(2)}</span>
                              <div className="text-green-700">{level.strength}</div>
                            </div>
                          ))}
                          {stockAnalysis.technical_indicators.support_resistance.resistance_levels?.map((level, index) => (
                            <div key={index} className="p-2 bg-red-50 rounded border border-red-200">
                              <span className="font-semibold">התנגדות: ${level.level?.toFixed(2)}</span>
                              <div className="text-red-700">{level.strength}</div>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    {/* Candlestick Patterns */}
                    {stockAnalysis.technical_indicators?.candlestick_patterns && Object.keys(stockAnalysis.technical_indicators.candlestick_patterns).length > 0 && (
                      <div className="mb-3 p-3 bg-purple-50 rounded border border-purple-200">
                        <h5 className="font-semibold text-purple-800 mb-2">🕯️ נרות היפוך</h5>
                        {Object.entries(stockAnalysis.technical_indicators.candlestick_patterns).map(([pattern, data]) => (
                          <div key={pattern} className="text-sm">
                            <span className="font-semibold text-purple-700">{data.type}:</span> {data.meaning}
                            <div className="text-xs text-purple-600">{data.action}</div>
                          </div>
                        ))}
                      </div>
                    )}

                    {/* Trend Lines */}
                    {stockAnalysis.technical_indicators?.trend_lines && (
                      <div className="mb-3 p-3 bg-blue-50 rounded border border-blue-200">
                        <h5 className="font-semibold text-blue-800 mb-2">📈 קווי מגמה</h5>
                        <div className="text-sm">
                          <div>כיוון: <span className="font-semibold">{stockAnalysis.technical_indicators.trend_lines.trend_direction}</span></div>
                          <div>עוצמה: <span className="font-semibold">{stockAnalysis.technical_indicators.trend_lines.trend_strength}</span></div>
                          <div>מיקום בערוץ: <span className="font-semibold">{stockAnalysis.technical_indicators.trend_lines.trend_channel_position}</span></div>
                        </div>
                      </div>
                    )}
                  </div>

                  {/* Comprehensive Financial Analysis */}
                  {stockAnalysis.fundamental_analysis && (
                    <div className="mb-4">
                      <h4 className="font-semibold text-slate-800 mb-2">💰 ניתוח פיננסי מקיף</h4>
                      
                      {/* Basic Company Info */}
                      {stockAnalysis.fundamental_analysis.basic_info && (
                        <div className="mb-3 p-3 bg-blue-50 rounded border">
                          <h5 className="font-semibold text-blue-800 mb-1">מידע בסיסי</h5>
                          <div className="grid grid-cols-2 gap-2 text-sm">
                            <div>סקטור: <span className="font-semibold">{stockAnalysis.fundamental_analysis.basic_info.sector}</span></div>
                            <div>תעשייה: <span className="font-semibold">{stockAnalysis.fundamental_analysis.basic_info.industry}</span></div>
                            <div>שווי שוק: <span className="font-semibold">${stockAnalysis.fundamental_analysis.basic_info.market_cap_billions}B</span></div>
                            <div>סוג חברה: <span className="font-semibold">{stockAnalysis.fundamental_analysis.basic_info.market_cap_analysis}</span></div>
                          </div>
                        </div>
                      )}

                      {/* Valuation Metrics */}
                      {stockAnalysis.fundamental_analysis.valuation_metrics && (
                        <div className="mb-3 p-3 bg-emerald-50 rounded border">
                          <h5 className="font-semibold text-emerald-800 mb-1">מדדי הערכת שווי</h5>
                          <div className="space-y-2 text-sm">
                            {stockAnalysis.fundamental_analysis.valuation_metrics.pe_ratio && (
                              <div className={`p-2 rounded border ${
                                stockAnalysis.fundamental_analysis.valuation_metrics.pe_ratio.status === 'מצוין' ? 'bg-green-100 border-green-300' :
                                stockAnalysis.fundamental_analysis.valuation_metrics.pe_ratio.status === 'יקר מאוד' ? 'bg-red-100 border-red-300' :
                                'bg-amber-100 border-amber-300'
                              }`}>
                                <div className="font-semibold">P/E: {stockAnalysis.fundamental_analysis.valuation_metrics.pe_ratio.value}</div>
                                <div className="text-xs">{stockAnalysis.fundamental_analysis.valuation_metrics.pe_ratio.explanation}</div>
                              </div>
                            )}
                          </div>
                        </div>
                      )}

                      {/* Financial Health */}
                      {stockAnalysis.fundamental_analysis.financial_health && (
                        <div className="mb-3 p-3 bg-purple-50 rounded border">
                          <h5 className="font-semibold text-purple-800 mb-1">בריאות פיננסית: {stockAnalysis.fundamental_analysis.financial_health.overall_health}</h5>
                          <div className="grid grid-cols-2 gap-2 text-sm">
                            <div>חוב/הון: <span className="font-semibold">{stockAnalysis.fundamental_analysis.financial_health.debt_to_equity?.value || 'N/A'}</span></div>
                            <div>ROE: <span className="font-semibold">{stockAnalysis.fundamental_analysis.financial_health.roe?.value}%</span></div>
                            <div>מזומנים: <span className="font-semibold">${stockAnalysis.fundamental_analysis.financial_health.total_cash_billions}B</span></div>
                            <div>חוב: <span className="font-semibold">${stockAnalysis.fundamental_analysis.financial_health.total_debt_billions}B</span></div>
                          </div>
                        </div>
                      )}

                      {/* Growth Analysis */}
                      {stockAnalysis.fundamental_analysis.growth_metrics && (
                        <div className="mb-3 p-3 bg-orange-50 rounded border">
                          <h5 className="font-semibold text-orange-800 mb-1">ניתוח צמיחה: {stockAnalysis.fundamental_analysis.growth_metrics.growth_potential}</h5>
                          <div className="space-y-1 text-sm">
                            {stockAnalysis.fundamental_analysis.growth_metrics.revenue_growth && (
                              <div>צמיחת הכנסות: <span className="font-semibold">{stockAnalysis.fundamental_analysis.growth_metrics.revenue_growth.value}%</span> - {stockAnalysis.fundamental_analysis.growth_metrics.revenue_growth.explanation}</div>
                            )}
                            {stockAnalysis.fundamental_analysis.growth_metrics.growth_factors?.length > 0 && (
                              <div className="text-xs">
                                <span className="font-semibold">גורמי חוזק:</span> {stockAnalysis.fundamental_analysis.growth_metrics.growth_factors.join(', ')}
                              </div>
                            )}
                          </div>
                        </div>
                      )}

                      {/* Analyst Recommendations */}
                      {stockAnalysis.fundamental_analysis.analyst_data && (
                        <div className="mb-3 p-3 bg-indigo-50 rounded border">
                          <h5 className="font-semibold text-indigo-800 mb-1">המלצות אנליסטים</h5>
                          <div className="grid grid-cols-2 gap-2 text-sm">
                            <div>המלצה: <span className="font-semibold">{stockAnalysis.fundamental_analysis.analyst_data.recommendation}</span></div>
                            <div>מחיר יעד: <span className="font-semibold">${stockAnalysis.fundamental_analysis.analyst_data.target_price}</span></div>
                            <div>פוטנציאל: <span className="font-semibold">{stockAnalysis.fundamental_analysis.analyst_data.upside_potential}%</span></div>
                            <div>ניתוח יעד: <span className="font-semibold">{stockAnalysis.fundamental_analysis.analyst_data.price_target_analysis}</span></div>
                          </div>
                        </div>
                      )}

                      {/* Next Quarter Outlook */}
                      {stockAnalysis.fundamental_analysis.outlook && (
                        <div className="p-3 bg-gradient-to-r from-slate-100 to-blue-100 rounded border border-slate-300">
                          <h5 className="font-semibold text-slate-800 mb-1">תחזית לרבעון הבא: {stockAnalysis.fundamental_analysis.outlook.next_quarter}</h5>
                          <div className="text-sm italic">{stockAnalysis.fundamental_analysis.outlook.investment_thesis}</div>
                        </div>
                      )}
                    </div>
                  )}

                  {/* Company News */}
                  {stockAnalysis.company_news && stockAnalysis.company_news.length > 0 && (
                    <div className="mb-4">
                      <h4 className="font-semibold text-slate-800 mb-2">📰 חדשות החברה</h4>
                      <div className="space-y-2 max-h-64 overflow-y-auto">
                        {stockAnalysis.company_news.slice(0, 3).map((news, index) => (
                          <div key={index} className={`p-3 rounded border ${
                            news.sentiment === 'חיובי' ? 'bg-green-50 border-green-200' :
                            news.sentiment === 'שלילי' ? 'bg-red-50 border-red-200' :
                            'bg-gray-50 border-gray-200'
                          }`}>
                            <h6 className="font-semibold text-sm mb-1">{news.title}</h6>
                            <p className="text-xs text-slate-600 mb-1">{news.summary}</p>
                            <div className="flex justify-between items-center text-xs">
                              <span className="text-slate-500">{news.publisher} - {news.published_date}</span>
                              <span className={`px-2 py-1 rounded ${
                                news.sentiment === 'חיובי' ? 'bg-green-200 text-green-800' :
                                news.sentiment === 'שלילי' ? 'bg-red-200 text-red-800' :
                                'bg-gray-200 text-gray-800'
                              }`}>
                                {news.sentiment}
                              </span>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Trading Signal */}
                  <div className="p-4 bg-white rounded-lg border border-slate-200">
                    <div className="flex justify-between items-center mb-3">
                      <h4 className="font-semibold text-slate-800">המלצת מסחר</h4>
                      <Badge className={`${getSignalColor(stockAnalysis.trading_recommendation.signal_type)} text-white`}>
                        {getSignalText(stockAnalysis.trading_recommendation.signal_type)}
                      </Badge>
                    </div>
                    
                    <div className="space-y-3 mb-3">
                      {/* Entry and Risk Management */}
                      <div className="grid grid-cols-2 gap-3">
                        <div className="p-2 bg-blue-50 rounded border">
                          <div className="text-xs text-blue-600">מחיר כניסה</div>
                          <div className="font-bold text-blue-800">${stockAnalysis.trading_recommendation.entry_price?.toFixed(2)}</div>
                        </div>
                        <div className="p-2 bg-red-50 rounded border">
                          <div className="text-xs text-red-600">סטופ לוס</div>
                          <div className="font-bold text-red-800">${stockAnalysis.trading_recommendation.stop_loss?.toFixed(2)}</div>
                        </div>
                      </div>
                      
                      {/* Profit Targets */}
                      <div className="grid grid-cols-2 gap-3">
                        <div className="p-2 bg-green-50 rounded border">
                          <div className="text-xs text-green-600">יעד רווח 1 (1:2)</div>
                          <div className="font-bold text-green-800">${stockAnalysis.trading_recommendation.take_profit?.toFixed(2)}</div>
                        </div>
                        {stockAnalysis.trading_recommendation.take_profit_2 && (
                          <div className="p-2 bg-emerald-50 rounded border">
                            <div className="text-xs text-emerald-600">יעד רווח 2 (1:3)</div>
                            <div className="font-bold text-emerald-800">${stockAnalysis.trading_recommendation.take_profit_2?.toFixed(2)}</div>
                          </div>
                        )}
                      </div>
                      
                      {/* Risk Reward and Order Type */}
                      <div className="grid grid-cols-2 gap-3">
                        <div className="p-2 bg-purple-50 rounded border">
                          <div className="text-xs text-purple-600">יחס סיכון-רווח</div>
                          <div className="font-bold text-purple-800">{stockAnalysis.trading_recommendation.risk_reward_ratio}</div>
                        </div>
                        <div className="p-2 bg-orange-50 rounded border">
                          <div className="text-xs text-orange-600">סוג פקודה</div>
                          <div className="font-bold text-orange-800">{getOrderTypeText(stockAnalysis.trading_recommendation.order_type)}</div>
                        </div>
                      </div>
                      
                      {/* Order Explanation */}
                      <div className="p-2 bg-slate-50 rounded border">
                        <div className="text-xs text-slate-600">הסבר פקודה:</div>
                        <div className="text-sm font-medium text-slate-700">{getOrderTypeExplanation(stockAnalysis.trading_recommendation.order_type)}</div>
                      </div>
                    </div>
                    
                    <div className="mb-3">
                      <div className="flex justify-between items-center mb-1">
                        <span className="text-sm text-slate-600">רמת ביטחון</span>
                        <span className="text-sm font-semibold">{(stockAnalysis.trading_recommendation.confidence_score * 100).toFixed(0)}%</span>
                      </div>
                      <Progress value={stockAnalysis.trading_recommendation.confidence_score * 100} className="h-2" />
                    </div>
                    
                    <div className="text-sm text-slate-600">
                      <strong>גודל פוזיציה:</strong> {stockAnalysis.trading_recommendation.position_size_percent}% מהתיק
                    </div>
                  </div>

                  {/* AI Analysis */}
                  <div className="p-4 bg-blue-50 rounded-lg border border-blue-200">
                    <h4 className="font-semibold text-slate-800 mb-2">ניתוח AI</h4>
                    <div className="text-sm text-slate-700 whitespace-pre-wrap">
                      {stockAnalysis.ai_analysis}
                    </div>
                  </div>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Trading Signals History */}
          <Card className="shadow-lg border-0 bg-white/80 backdrop-blur-sm">
            <CardHeader>
              <CardTitle className="text-xl text-slate-800">אותות מסחר אחרונים</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-3 max-h-96 overflow-y-auto" data-testid="trading-signals-list">
                {tradingSignals.length === 0 ? (
                  <p className="text-slate-500 text-center py-4">אין אותות מסחר זמינים</p>
                ) : (
                  tradingSignals.map((signal) => (
                    <div key={signal.id} className="p-3 bg-slate-50 rounded-lg border">
                      <div className="flex justify-between items-center mb-2">
                        <span className="font-semibold text-slate-800">{signal.symbol}</span>
                        <Badge className={`${getSignalColor(signal.signal_type)} text-white text-xs`}>
                          {getSignalText(signal.signal_type)}
                        </Badge>
                      </div>
                      <div className="grid grid-cols-2 gap-1 text-xs text-slate-600">
                        <div>כניסה: ${signal.entry_price?.toFixed(2)}</div>
                        <div>סטופ: ${signal.stop_loss?.toFixed(2)}</div>
                        <div>יעד: ${signal.take_profit?.toFixed(2)}</div>
                        <div>ביטחון: {(signal.confidence_score * 100).toFixed(0)}%</div>
                      </div>
                      <div className="text-xs text-slate-500 mt-1">
                        {new Date(signal.created_at).toLocaleDateString('he-IL')} {new Date(signal.created_at).toLocaleTimeString('he-IL', { hour: '2-digit', minute: '2-digit' })}
                      </div>
                    </div>
                  ))
                )}
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Market Scan Results */}
        {scanResults.length > 0 && (
          <Card className="shadow-lg border-0 bg-white/80 backdrop-blur-sm">
            <CardHeader>
              <CardTitle className="text-xl text-slate-800">תוצאות סריקת שוק</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4" data-testid="market-scan-results">
                {scanResults.map((result) => (
                  <div key={result.symbol} className="p-4 bg-slate-50 rounded-lg border">
                    <div className="flex justify-between items-center mb-2">
                      <h3 className="font-bold text-slate-800">{result.symbol}</h3>
                      <Badge className={`${getSignalColor(result.trading_recommendation.signal_type)} text-white`}>
                        {getSignalText(result.trading_recommendation.signal_type)}
                      </Badge>
                    </div>
                    <p className="text-lg font-semibold text-slate-900 mb-2">
                      ${result.current_price?.toFixed(2)}
                    </p>
                    <div className="text-sm text-slate-600 space-y-1">
                      <div>יחס סיכון-רווח: {result.trading_recommendation.risk_reward_ratio}</div>
                      <div>ביטחון: {(result.trading_recommendation.confidence_score * 100).toFixed(0)}%</div>
                      <div>סוג פקודה: {getOrderTypeText(result.trading_recommendation.order_type)}</div>
                    </div>
                    <div className="mt-2">
                      <Progress value={result.trading_recommendation.confidence_score * 100} className="h-1" />
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        )}

        {/* Stock Picker Modal */}
        {showStockPicker && (
          <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50" dir="rtl">
            <Card className="max-w-4xl w-full mx-4 max-h-[80vh] overflow-hidden">
              <CardHeader>
                <div className="flex justify-between items-center">
                  <CardTitle className="text-xl text-slate-800">🔍 בחר מניה מהשוק ({allStocks.length} מניות זמינות)</CardTitle>
                  <Button 
                    onClick={() => setShowStockPicker(false)}
                    className="bg-red-500 hover:bg-red-600 text-white"
                  >
                    ✕
                  </Button>
                </div>
              </CardHeader>
              <CardContent>
                {/* Search and Filter */}
                <div className="mb-4 space-y-3">
                  <div className="flex gap-2">
                    <Input
                      type="text"
                      placeholder="חפש לפי סימול, שם חברה או סקטור..."
                      value={searchQuery}
                      onChange={(e) => setSearchQuery(e.target.value)}
                      className="flex-1"
                    />
                    <select 
                      value={selectedSector}
                      onChange={(e) => setSelectedSector(e.target.value)}
                      className="px-3 py-2 border rounded-md bg-white"
                    >
                      <option value="">כל הסקטורים</option>
                      {marketSectors.map(sector => (
                        <option key={sector.name} value={sector.name}>
                          {sector.hebrew_name} ({sector.stock_count})
                        </option>
                      ))}
                    </select>
                  </div>
                  
                  <div className="text-sm text-slate-600">
                    מציג {filteredStocks.length} מתוך {allStocks.length} מניות
                  </div>
                </div>

                {/* Stock List */}
                <div className="max-h-96 overflow-y-auto">
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-2">
                    {filteredStocks.map((stock) => (
                      <div 
                        key={stock.symbol}
                        onClick={() => selectStockFromPicker(stock.symbol)}
                        className="p-3 border rounded-lg cursor-pointer hover:bg-blue-50 hover:border-blue-300 transition-colors"
                      >
                        <div className="font-bold text-blue-800">{stock.symbol}</div>
                        <div className="text-sm text-slate-700 truncate">{stock.name}</div>
                        <div className="text-xs text-slate-500">{stock.sector}</div>
                        <div className="text-xs text-slate-400">{stock.exchange}</div>
                      </div>
                    ))}
                  </div>
                  
                  {filteredStocks.length === 0 && (
                    <div className="text-center text-slate-500 py-8">
                      לא נמצאו מניות התואמות את החיפוש
                    </div>
                  )}
                </div>

                {/* Quick Sector Selection */}
                <div className="mt-4 pt-4 border-t">
                  <div className="text-sm font-semibold text-slate-700 mb-2">בחירה מהירה לפי סקטור:</div>
                  <div className="flex flex-wrap gap-2">
                    {marketSectors.slice(0, 6).map(sector => (
                      <Button
                        key={sector.name}
                        onClick={() => performBulkScan(sector.top_symbols)}
                        className="text-xs bg-slate-100 text-slate-700 hover:bg-slate-200"
                        disabled={bulkScanLoading}
                      >
                        סרוק {sector.hebrew_name} ({sector.stock_count})
                      </Button>
                    ))}
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        )}

        {/* Bulk Scan Results */}
        {bulkScanResults && (
          <Card className="shadow-lg border-0 bg-white/80 backdrop-blur-sm">
            <CardHeader>
              <CardTitle className="text-xl text-slate-800">
                🚀 תוצאות סריקת שוק מורחבת ({bulkScanResults.analyzed_count} מניות)
              </CardTitle>
            </CardHeader>
            <CardContent>
              {/* Top Opportunities */}
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4" data-testid="bulk-scan-results">
                {bulkScanResults.analysis_results
                  .filter(result => result.analysis.trading_recommendation.signal_type !== 'HOLD')
                  .slice(0, 9)
                  .map((result) => (
                  <div key={result.symbol} className="p-4 bg-slate-50 rounded-lg border">
                    <div className="flex justify-between items-center mb-2">
                      <div>
                        <h3 className="font-bold text-slate-800">{result.symbol}</h3>
                        <p className="text-xs text-slate-600 truncate">{result.analysis.fundamental_analysis?.basic_info?.industry || 'לא ידוע'}</p>
                      </div>
                      <Badge className={`${getSignalColor(result.analysis.trading_recommendation.signal_type)} text-white`}>
                        {getSignalText(result.analysis.trading_recommendation.signal_type)}
                      </Badge>
                    </div>
                    
                    <div className="space-y-1 text-sm text-slate-600">
                      <div>מחיר: <span className="font-semibold">${result.analysis.current_price?.toFixed(2)}</span></div>
                      <div>יעד: <span className="font-semibold">${result.analysis.trading_recommendation.take_profit?.toFixed(2)}</span></div>
                      <div>יחס ס/ר: <span className="font-semibold">{result.analysis.trading_recommendation.risk_reward_ratio}</span></div>
                      <div>ביטחון: <span className="font-semibold">{(result.analysis.trading_recommendation.confidence_score * 100).toFixed(0)}%</span></div>
                      <div>סוג פקודה: <span className="font-semibold">{getOrderTypeText(result.analysis.trading_recommendation.order_type)}</span></div>
                    </div>
                    
                    <div className="mt-2">
                      <Progress value={result.analysis.trading_recommendation.confidence_score * 100} className="h-1" />
                    </div>
                    
                    <Button
                      onClick={() => {
                        setSelectedStock(result.symbol);
                        setStockAnalysis(result.analysis);
                      }}
                      className="w-full mt-2 text-xs bg-blue-600 hover:bg-blue-700 text-white"
                    >
                      הצג פרטים מלאים
                    </Button>
                  </div>
                ))}
              </div>

              {bulkScanResults.failed_count > 0 && (
                <div className="mt-4 p-3 bg-amber-50 rounded border border-amber-200">
                  <div className="text-amber-800 text-sm">
                    <strong>שים לב:</strong> {bulkScanResults.failed_count} מניות לא ניתנות לניתוח כרגע
                  </div>
                </div>
              )}

              {bulkScanResults.analysis_results.filter(r => r.analysis.trading_recommendation.signal_type !== 'HOLD').length === 0 && (
                <div className="text-center text-slate-500 py-8">
                  לא נמצאו הזדמנויות מסחר פעילות ברגע זה
                </div>
              )}
            </CardContent>
          </Card>
        )}

        {/* Sector Analysis Modal */}
        {showSectorAnalysis && marketAnalysis && (
          <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50" dir="rtl">
            <Card className="max-w-6xl w-full mx-4 max-h-[90vh] overflow-hidden">
              <CardHeader>
                <div className="flex justify-between items-center">
                  <CardTitle className="text-xl text-slate-800">
                    📊 ניתוח מקיף של כל הסקטורים והגאפים
                  </CardTitle>
                  <Button 
                    onClick={() => setShowSectorAnalysis(false)}
                    className="bg-red-500 hover:bg-red-600 text-white"
                  >
                    ✕
                  </Button>
                </div>
              </CardHeader>
              <CardContent className="overflow-y-auto max-h-[70vh]">
                
                {/* Market Summary */}
                <div className="mb-6 p-4 bg-gradient-to-r from-blue-50 to-purple-50 rounded-lg border">
                  <h3 className="text-lg font-bold text-slate-800 mb-2">📈 סיכום השוק הכללי</h3>
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                    <div className="text-center">
                      <div className="text-2xl font-bold text-blue-600">{marketAnalysis.total_sectors_analyzed}</div>
                      <div className="text-slate-600">סקטורים נותחו</div>
                    </div>
                    <div className="text-center">
                      <div className="text-2xl font-bold text-green-600">{marketAnalysis.strong_sectors_count}</div>
                      <div className="text-slate-600">סקטורים חזקים</div>
                    </div>
                    <div className="text-center">
                      <div className="text-2xl font-bold text-red-600">{marketAnalysis.weak_sectors_count}</div>
                      <div className="text-slate-600">סקטורים חלשים</div>
                    </div>
                    <div className="text-center">
                      <div className="text-2xl font-bold text-orange-600">{marketAnalysis.total_gaps_detected}</div>
                      <div className="text-slate-600">גאפים זוהו</div>
                    </div>
                  </div>
                  <div className="mt-3 p-2 bg-white rounded text-center">
                    <span className="font-semibold">מצב השוק הכללי: </span>
                    <span className={`font-bold ${
                      marketAnalysis.market_sentiment === 'חיובי' ? 'text-green-600' :
                      marketAnalysis.market_sentiment === 'שלילי' ? 'text-red-600' : 'text-yellow-600'
                    }`}>
                      {marketAnalysis.market_sentiment}
                    </span>
                  </div>
                </div>

                {/* Strong Sectors */}
                <div className="mb-6">
                  <h3 className="text-lg font-bold text-green-700 mb-3">🚀 סקטורים חזקים</h3>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    {marketAnalysis.strong_sectors?.map((sector, index) => (
                      <div key={index} className="p-3 bg-green-50 border border-green-200 rounded-lg">
                        <div className="flex justify-between items-center mb-2">
                          <h4 className="font-bold text-green-800">{sector.hebrew_name}</h4>
                          <Badge className="bg-green-500 text-white text-xs">
                            {sector.average_performance}%
                          </Badge>
                        </div>
                        <div className="text-sm text-green-700">
                          <div>מניות נותחו: {sector.analyzed_stocks}</div>
                          <div>מניות חיוביות: {sector.positive_ratio}%</div>
                          <div>תדירות גאפים: {sector.gap_frequency}%</div>
                        </div>
                        {sector.gaps_detected?.length > 0 && (
                          <div className="mt-2 text-xs">
                            <div className="font-semibold text-green-800">גאפים זוהו:</div>
                            {sector.gaps_detected.slice(0, 2).map((gap, gapIndex) => (
                              <div key={gapIndex} className={getGapStrengthColor(gap.gap_strength)}>
                                {gap.symbol}: {gap.gap_analysis}
                              </div>
                            ))}
                          </div>
                        )}
                      </div>
                    ))}
                    {marketAnalysis.strong_sectors?.length === 0 && (
                      <div className="text-slate-500 italic">אין סקטורים חזקים כרגע</div>
                    )}
                  </div>
                </div>

                {/* All Sectors Performance */}
                <div className="mb-6">
                  <h3 className="text-lg font-bold text-slate-700 mb-3">📋 ביצועי כל הסקטורים</h3>
                  <div className="space-y-2">
                    {marketAnalysis.sector_analyses?.map((sector, index) => (
                      <div key={index} className={`p-3 rounded-lg border ${getSectorStrengthColor(sector.sector_strength)}`}>
                        <div className="flex justify-between items-center">
                          <div>
                            <span className="font-bold">{sector.hebrew_name}</span>
                            <span className="text-sm ml-2">({sector.stock_count} מניות)</span>
                          </div>
                          <div className="text-right">
                            <div className="font-bold">{sector.average_performance || 0}%</div>
                            <div className="text-xs">{sector.sector_strength}</div>
                          </div>
                        </div>
                        
                        {/* Show top performing stocks */}
                        {sector.performance_data && sector.performance_data.length > 0 && (
                          <div className="mt-2 text-xs">
                            <div className="grid grid-cols-2 md:grid-cols-3 gap-2">
                              {sector.performance_data.slice(0, 3).map((stock, stockIndex) => (
                                <div key={stockIndex} className="bg-white bg-opacity-50 p-1 rounded">
                                  <span className="font-semibold">{stock.symbol}:</span> {stock.change_percent}%
                                  {stock.gap_info?.has_gap && (
                                    <div className={`text-xs ${getGapStrengthColor(stock.gap_info.gap_strength)}`}>
                                      {stock.gap_info.gap_analysis}
                                    </div>
                                  )}
                                </div>
                              ))}
                            </div>
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                </div>

                {/* Weak Sectors */}
                {marketAnalysis.weak_sectors?.length > 0 && (
                  <div className="mb-6">
                    <h3 className="text-lg font-bold text-red-700 mb-3">📉 סקטורים חלשים</h3>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                      {marketAnalysis.weak_sectors.map((sector, index) => (
                        <div key={index} className="p-3 bg-red-50 border border-red-200 rounded-lg">
                          <div className="flex justify-between items-center mb-2">
                            <h4 className="font-bold text-red-800">{sector.hebrew_name}</h4>
                            <Badge className="bg-red-500 text-white text-xs">
                              {sector.average_performance}%
                            </Badge>
                          </div>
                          <div className="text-sm text-red-700">
                            <div>מניות נותחו: {sector.analyzed_stocks}</div>
                            <div>מניות חיוביות: {sector.positive_ratio}%</div>
                            <div>תדירות גאפים: {sector.gap_frequency}%</div>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Subsector Information */}
                <div className="mb-6">
                  <h3 className="text-lg font-bold text-slate-700 mb-3">🏢 תת-סקטורים זמינים</h3>
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
                    {marketAnalysis.subsector_mapping && Object.entries(marketAnalysis.subsector_mapping).map(([sector, subsectors]) => (
                      <div key={sector} className="p-3 bg-slate-50 border rounded-lg">
                        <h4 className="font-bold text-slate-800 mb-2">{translate_sector_name(sector)}</h4>
                        <div className="text-xs text-slate-600 space-y-1">
                          {subsectors.slice(0, 4).map((subsector, subIndex) => (
                            <div key={subIndex} className="bg-white px-2 py-1 rounded">
                              {subsector}
                            </div>
                          ))}
                          {subsectors.length > 4 && (
                            <div className="text-slate-500 italic">+{subsectors.length - 4} עוד</div>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Action Buttons */}
                <div className="mt-6 flex gap-2 justify-center">
                  <Button 
                    onClick={loadMarketAnalysis}
                    className="bg-blue-600 hover:bg-blue-700 text-white"
                    disabled={sectorAnalysisLoading}
                  >
                    {sectorAnalysisLoading ? 'מעדכן...' : 'עדכן ניתוח'}
                  </Button>
                  <Button 
                    onClick={() => setShowSectorAnalysis(false)}
                    className="bg-slate-600 hover:bg-slate-700 text-white"
                  >
                    סגור
                  </Button>
                </div>
                
              </CardContent>
            </Card>
          </div>
        )}
      </div>
    </div>
  );
};

function App() {
  return (
    <div className="App">
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<TradingDashboard />} />
        </Routes>
      </BrowserRouter>
    </div>
  );
}

export default App;

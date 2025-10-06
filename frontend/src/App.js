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

  // Load initial data
  useEffect(() => {
    loadMarketOverview();
    loadTradingSignals();
    loadRecommendationsSummary();
  }, []);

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
              </div>

              <Button 
                onClick={scanMarket} 
                disabled={loading}
                className="w-full bg-emerald-600 hover:bg-emerald-700 text-white"
                data-testid="market-scan-btn"
              >
                {loading ? 'סורק שוק...' : 'סריקת שוק מלאה'}
              </Button>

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
                    <h4 className="font-semibold text-slate-800 mb-2">נתונים טכניים</h4>
                    <div className="grid grid-cols-2 gap-2 text-sm bg-blue-50 p-3 rounded">
                      <div>RSI: <span className="font-semibold">{stockAnalysis.technical_indicators?.rsi?.toFixed(1) || 'N/A'}</span></div>
                      <div>MACD: <span className="font-semibold">{stockAnalysis.technical_indicators?.macd?.toFixed(3) || 'N/A'}</span></div>
                      <div>תמיכה: <span className="font-semibold">${stockAnalysis.technical_indicators?.support_level?.toFixed(2) || 'N/A'}</span></div>
                      <div>התנגדות: <span className="font-semibold">${stockAnalysis.technical_indicators?.resistance_level?.toFixed(2) || 'N/A'}</span></div>
                    </div>
                  </div>

                  {/* Fundamental Analysis */}
                  {stockAnalysis.fundamental_analysis && (
                    <div className="mb-4">
                      <h4 className="font-semibold text-slate-800 mb-2">ניתוח פונדמנטלי</h4>
                      <div className="grid grid-cols-2 gap-2 text-sm bg-emerald-50 p-3 rounded">
                        <div>P/E: <span className="font-semibold">{stockAnalysis.fundamental_analysis.pe_ratio || 'N/A'}</span></div>
                        <div>צמיחת הכנסות: <span className="font-semibold">{stockAnalysis.fundamental_analysis.revenue_growth_percent ? `${stockAnalysis.fundamental_analysis.revenue_growth_percent}%` : 'N/A'}</span></div>
                        <div>מרווח רווח: <span className="font-semibold">{stockAnalysis.fundamental_analysis.profit_margins_percent ? `${stockAnalysis.fundamental_analysis.profit_margins_percent}%` : 'N/A'}</span></div>
                        <div>פוטנציאל צמיחה: <span className="font-semibold">{stockAnalysis.fundamental_analysis.growth_potential || 'N/A'}</span></div>
                        <div>אנליסטים: <span className="font-semibold">{stockAnalysis.fundamental_analysis.analyst_recommendation || 'N/A'}</span></div>
                        <div>פוטנציאל עליה: <span className="font-semibold">{stockAnalysis.fundamental_analysis.upside_potential_percent ? `${stockAnalysis.fundamental_analysis.upside_potential_percent}%` : 'N/A'}</span></div>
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
                    
                    <div className="grid grid-cols-2 gap-2 text-sm mb-3">
                      <div>מחיר כניסה: <span className="font-semibold">${stockAnalysis.trading_recommendation.entry_price?.toFixed(2)}</span></div>
                      <div>סטופ לוס: <span className="font-semibold">${stockAnalysis.trading_recommendation.stop_loss?.toFixed(2)}</span></div>
                      <div>טייק רווח 1: <span className="font-semibold">${stockAnalysis.trading_recommendation.take_profit?.toFixed(2)}</span></div>
                      <div>טייק רווח 2: <span className="font-semibold">${stockAnalysis.trading_recommendation.take_profit_2?.toFixed(2) || 'N/A'}</span></div>
                      <div>יחס סיכון-רווח: <span className="font-semibold">{stockAnalysis.trading_recommendation.risk_reward_ratio}</span></div>
                      <div className="col-span-2">
                        <span>סוג פקודה: </span>
                        <span className="font-semibold">{getOrderTypeText(stockAnalysis.trading_recommendation.order_type)}</span>
                        <div className="text-xs text-slate-500 mt-1">{getOrderTypeExplanation(stockAnalysis.trading_recommendation.order_type)}</div>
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

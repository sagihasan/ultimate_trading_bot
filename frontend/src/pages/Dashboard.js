import React, { useState } from 'react';
import { Activity, TrendingUp, TrendingDown, BarChart3, Plus, X } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Badge } from '@/components/ui/badge';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { toast } from 'sonner';
import axios from 'axios';
import SignalCard from '@/components/SignalCard';
import TechnicalIndicators from '@/components/TechnicalIndicators';
import WatchlistCard from '@/components/WatchlistCard';
import PineScriptModal from '@/components/PineScriptModal';
import EconomicCalendar from '@/components/EconomicCalendar';
import EducationCenter from '@/components/EducationCenter';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const Dashboard = () => {
  const [symbol, setSymbol] = useState('');
  const [assetType, setAssetType] = useState('crypto');
  const [loading, setLoading] = useState(false);
  const [signal, setSignal] = useState(null);
  const [watchlist, setWatchlist] = useState([]);
  const [showPineScript, setShowPineScript] = useState(false);
  const [pineScriptData, setPineScriptData] = useState(null);
  const [scanningMarket, setScanningMarket] = useState(false);
  const [dailyBestSignal, setDailyBestSignal] = useState(null);
  const [economicCalendar, setEconomicCalendar] = useState(null);

  const analyzeSymbol = async () => {
    if (!symbol.trim()) {
      toast.error('נא להזין סימבול');
      return;
    }

    setLoading(true);
    try {
      const response = await axios.post(`${API}/analyze`, {
        symbol: symbol.toUpperCase(),
        asset_type: assetType
      });
      
      setSignal(response.data);
      toast.success(`✅ ניתוח הושלם עבור ${symbol.toUpperCase()}`);
    } catch (error) {
      console.error('Error analyzing:', error);
      
      // Better error messages
      let errorMsg = 'שגיאה בניתוח הסימבול';
      if (error.response?.status === 404) {
        errorMsg = `❌ סימבול ${symbol.toUpperCase()} לא נמצא או לא זמין. אנא וודא שהסימבול נכון.`;
      } else if (error.response?.data?.detail) {
        errorMsg = `❌ ${error.response.data.detail}`;
      } else if (error.message.includes('Network Error')) {
        errorMsg = '❌ בעיית תקשורת עם השרת. אנא נסה שוב.';
      }
      
      toast.error(errorMsg, { duration: 5000 });
    } finally {
      setLoading(false);
    }
  };

  const addToWatchlist = async () => {
    if (!symbol.trim()) {
      toast.error('נא להזין סימבול');
      return;
    }

    try {
      const response = await axios.post(`${API}/watchlist`, {
        symbol: symbol.toUpperCase(),
        asset_type: assetType
      });
      
      setWatchlist([...watchlist, response.data]);
      toast.success(`${symbol.toUpperCase()} נוסף לרשימת המעקב`);
      setSymbol('');
    } catch (error) {
      console.error('Error adding to watchlist:', error);
      toast.error(error.response?.data?.detail || 'שגיאה בהוספה לרשימת מעקב');
    }
  };

  const loadWatchlist = async () => {
    try {
      const response = await axios.get(`${API}/watchlist`);
      setWatchlist(response.data);
    } catch (error) {
      console.error('Error loading watchlist:', error);
    }
  };

  const removeFromWatchlist = async (sym, type) => {
    try {
      await axios.delete(`${API}/watchlist/${sym}/${type}`);
      setWatchlist(watchlist.filter(item => !(item.symbol === sym && item.asset_type === type)));
      toast.success('הוסר מרשימת המעקב');
    } catch (error) {
      console.error('Error removing from watchlist:', error);
      toast.error('שגיאה בהסרה');
    }
  };

  const generatePineScript = async (sym) => {
    try {
      const response = await axios.get(`${API}/pine-script/${sym}`);
      setPineScriptData(response.data);
      setShowPineScript(true);
    } catch (error) {
      console.error('Error generating Pine Script:', error);
      toast.error('שגיאה ביצירת Pine Script');
    }
  };

  const scanDailyBestSignal = async (forceRefresh = false) => {
    setScanningMarket(true);
    
    if (forceRefresh) {
      toast.info('🔄 מרענן... סורק מחדש 50 סימבולים (2-3 דקות)');
    } else {
      toast.info('🔍 טוען אותות היום...');
    }
    
    try {
      const response = await axios.post(`${API}/daily-best-signal`);
      setDailyBestSignal(response.data);
      
      // Show the crypto signal by default
      if (response.data.crypto_signal) {
        setSignal(response.data.crypto_signal);
      } else if (response.data.stock_signal) {
        setSignal(response.data.stock_signal);
      }
      
      const totalScanned = response.data.scanned_crypto + response.data.scanned_stocks;
      
      if (response.data.from_cache) {
        const scanTime = new Date(response.data.cached_at).toLocaleTimeString('he-IL', { hour: '2-digit', minute: '2-digit' });
        toast.success(`✅ אותות היום (נסרקו ב-${scanTime})`);
      } else {
        toast.success(`🏆 נמצאו אותות חדשים! סרקתי ${totalScanned} סימבולים מתוך ${response.data.total_symbols}`);
      }
    } catch (error) {
      console.error('Error scanning market:', error);
      toast.error(error.response?.data?.detail || 'שגיאה בסריקת השוק');
    } finally {
      setScanningMarket(false);
    }
  };

  const loadEconomicCalendar = async () => {
    try {
      const response = await axios.get(`${API}/economic-calendar`);
      setEconomicCalendar(response.data);
    } catch (error) {
      console.error('Error loading economic calendar:', error);
    }
  };

  React.useEffect(() => {
    loadWatchlist();
    loadEconomicCalendar();
  }, []);

  return (
    <div className="min-h-screen p-4 md:p-8" dir="rtl">
      {/* Header */}
      <div className="max-w-7xl mx-auto mb-8 animate-fadeIn">
        <div className="glass rounded-3xl p-8 border-2 border-cyan-500/20">
          <div className="flex items-center gap-4 mb-4">
            <div className="p-3 rounded-xl bg-gradient-to-br from-cyan-500/20 to-purple-500/20 backdrop-blur-sm">
              <Activity className="w-8 h-8 text-cyan-400" />
            </div>
            <div>
              <h1 className="text-4xl md:text-5xl font-bold gradient-text" data-testid="main-title">
                חיזוי מסחר AI
              </h1>
              <p className="text-slate-400 mt-2 text-lg" data-testid="subtitle">
                ניתוח מתקדם למניות וקריפטו עם בינה מלאכותית
              </p>
            </div>
          </div>
          
          {/* Daily Best Signal Button */}
          <div className="mt-6 p-6 rounded-2xl bg-gradient-to-r from-yellow-500/10 via-orange-500/10 to-red-500/10 border-2 border-yellow-500/30">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-4">
                <div className="text-4xl">🏆</div>
                <div>
                  <h3 className="text-2xl font-bold text-yellow-400">אות היום - סריקה יומית אוטומטית</h3>
                  <p className="text-slate-400 mt-1">🪙 TOP 25 קריפטו + 📈 TOP 25 מניות = 50 הסימבולים הכי חזקים!</p>
                  {dailyBestSignal?.cached_at && (
                    <p className="text-xs text-slate-500 mt-1">
                      ⏰ סריקה אחרונה: {new Date(dailyBestSignal.cached_at).toLocaleTimeString('he-IL', { hour: '2-digit', minute: '2-digit' })}
                    </p>
                  )}
                </div>
              </div>
              <div className="flex gap-3">
                <Button
                  data-testid="scan-market-button"
                  onClick={() => scanDailyBestSignal(false)}
                  disabled={scanningMarket}
                  className="h-14 px-8 bg-gradient-to-r from-yellow-500 to-orange-600 hover:from-yellow-600 hover:to-orange-700 text-black font-bold text-lg"
                >
                  {scanningMarket ? (
                    <div className="flex items-center gap-2">
                      <div className="animate-pulse">סורק...</div>
                    </div>
                  ) : (
                    <div className="flex items-center gap-2">
                      <TrendingUp className="w-6 h-6" />
                      מצא לי עסקה!
                    </div>
                  )}
                </Button>
              </div>
            </div>
          </div>

          {/* Search Bar */}
          <div className="grid grid-cols-1 md:grid-cols-12 gap-4 mt-6">
            <div className="md:col-span-5">
              <Input
                data-testid="symbol-input"
                placeholder="הזן סימבול (לדוגמה: AAPL, BTC)"
                value={symbol}
                onChange={(e) => setSymbol(e.target.value.toUpperCase())}
                onKeyPress={(e) => e.key === 'Enter' && analyzeSymbol()}
                className="h-12 bg-slate-800/50 border-slate-700 text-white placeholder:text-slate-500 text-lg"
              />
            </div>
            <div className="md:col-span-3">
              <Select value={assetType} onValueChange={setAssetType}>
                <SelectTrigger data-testid="asset-type-select" className="h-12 bg-slate-800/50 border-slate-700 text-white">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="crypto">קריפטו</SelectItem>
                  <SelectItem value="stock">מניה</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="md:col-span-2">
              <Button
                data-testid="analyze-button"
                onClick={analyzeSymbol}
                disabled={loading}
                className="w-full h-12 bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-600 hover:to-blue-700 text-white font-semibold"
              >
                {loading ? (
                  <div className="flex items-center gap-2">
                    <div className="animate-pulse">מנתח...</div>
                  </div>
                ) : (
                  <div className="flex items-center gap-2">
                    <BarChart3 className="w-5 h-5" />
                    נתח
                  </div>
                )}
              </Button>
            </div>
            <div className="md:col-span-2">
              <Button
                data-testid="add-watchlist-button"
                onClick={addToWatchlist}
                variant="outline"
                className="w-full h-12 border-purple-500/50 hover:bg-purple-500/10 text-purple-400"
              >
                <Plus className="w-5 h-5 ml-2" />
                הוסף למעקב
              </Button>
            </div>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div className="max-w-7xl mx-auto">
        <Tabs defaultValue="analysis" className="w-full">
          <TabsList className="glass w-full md:w-auto mb-6" data-testid="tabs-list">
            <TabsTrigger value="analysis" className="data-[state=active]:bg-cyan-500/20 data-[state=active]:text-cyan-400">
              ניתוח
            </TabsTrigger>
            <TabsTrigger value="calendar" className="data-[state=active]:bg-blue-500/20 data-[state=active]:text-blue-400">
              📅 לוח כלכלי
            </TabsTrigger>
            <TabsTrigger value="watchlist" className="data-[state=active]:bg-purple-500/20 data-[state=active]:text-purple-400">
              רשימת מעקב ({watchlist.length})
            </TabsTrigger>
            <TabsTrigger value="education" className="data-[state=active]:bg-orange-500/20 data-[state=active]:text-orange-400">
              📚 לימוד
            </TabsTrigger>
          </TabsList>

          {/* Analysis Tab */}
          <TabsContent value="analysis" className="space-y-6 animate-fadeIn">
            {dailyBestSignal && (dailyBestSignal.crypto_signal || dailyBestSignal.stock_signal) ? (
              <div className="space-y-6">
                {/* Both Signals Header */}
                <div className="glass rounded-2xl p-6 border border-yellow-500/30">
                  <h2 className="text-2xl font-bold text-yellow-400 mb-4">🏆 אותות היום - TOP 50 הסימבולים המובילים</h2>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {dailyBestSignal.crypto_signal && (
                      <Button
                        onClick={() => setSignal(dailyBestSignal.crypto_signal)}
                        className="h-auto p-6 bg-gradient-to-r from-cyan-500/20 to-blue-500/20 hover:from-cyan-500/30 hover:to-blue-500/30 border-2 border-cyan-500/50"
                      >
                        <div className="text-right w-full">
                          <div className="text-xl font-bold text-cyan-400 mb-2">🪙 אות קריפטו</div>
                          <div className="text-2xl font-bold text-white">{dailyBestSignal.crypto_signal.symbol}</div>
                          <div className="text-lg text-green-400">{dailyBestSignal.crypto_signal.direction} • {(dailyBestSignal.crypto_signal.confidence * 100).toFixed(0)}%</div>
                        </div>
                      </Button>
                    )}
                    {dailyBestSignal.stock_signal && (
                      <Button
                        onClick={() => setSignal(dailyBestSignal.stock_signal)}
                        className="h-auto p-6 bg-gradient-to-r from-purple-500/20 to-pink-500/20 hover:from-purple-500/30 hover:to-pink-500/30 border-2 border-purple-500/50"
                      >
                        <div className="text-right w-full">
                          <div className="text-xl font-bold text-purple-400 mb-2">📈 אות מניות</div>
                          <div className="text-2xl font-bold text-white">{dailyBestSignal.stock_signal.symbol}</div>
                          <div className="text-lg text-green-400">{dailyBestSignal.stock_signal.direction} • {(dailyBestSignal.stock_signal.confidence * 100).toFixed(0)}%</div>
                        </div>
                      </Button>
                    )}
                  </div>
                </div>

                {/* Selected Signal Display */}
                {signal && (
                  <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                    <SignalCard signal={signal} onGeneratePineScript={() => generatePineScript(signal.symbol)} />
                    <TechnicalIndicators indicators={signal.indicators} />
                  </div>
                )}
              </div>
            ) : signal ? (
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <SignalCard signal={signal} onGeneratePineScript={() => generatePineScript(signal.symbol)} />
                <TechnicalIndicators indicators={signal.indicators} />
              </div>
            ) : (
              <Card className="glass border-slate-700/50" data-testid="empty-state">
                <CardContent className="py-16">
                  <div className="text-center">
                    <div className="inline-block p-6 rounded-full bg-gradient-to-br from-cyan-500/10 to-purple-500/10 mb-4">
                      <TrendingUp className="w-16 h-16 text-cyan-400" />
                    </div>
                    <h3 className="text-2xl font-semibold text-slate-300 mb-2">
                      התחל לנתח
                    </h3>
                    <p className="text-slate-400 max-w-md mx-auto">
                      הזן סימבול מניה או קריפטו כדי לקבל ניתוח מתקדם עם אותות מסחר, אינדיקטורים טכניים וחיזוי AI
                    </p>
                  </div>
                </CardContent>
              </Card>
            )}
          </TabsContent>

          {/* Economic Calendar Tab */}
          <TabsContent value="calendar" className="animate-fadeIn">
            <EconomicCalendar events={economicCalendar?.events} />
          </TabsContent>

          {/* Education Tab */}
          <TabsContent value="education" className="animate-fadeIn">
            <EducationCenter />
          </TabsContent>

          {/* Watchlist Tab */}
          <TabsContent value="watchlist" className="animate-fadeIn">
            {watchlist.length > 0 ? (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4" data-testid="watchlist-grid">
                {watchlist.map((item) => (
                  <WatchlistCard
                    key={`${item.symbol}-${item.asset_type}`}
                    item={item}
                    onRemove={() => removeFromWatchlist(item.symbol, item.asset_type)}
                    onAnalyze={() => {
                      setSymbol(item.symbol);
                      setAssetType(item.asset_type);
                      analyzeSymbol();
                    }}
                  />
                ))}
              </div>
            ) : (
              <Card className="glass border-slate-700/50" data-testid="watchlist-empty">
                <CardContent className="py-16">
                  <div className="text-center">
                    <div className="inline-block p-6 rounded-full bg-gradient-to-br from-purple-500/10 to-blue-500/10 mb-4">
                      <BarChart3 className="w-16 h-16 text-purple-400" />
                    </div>
                    <h3 className="text-2xl font-semibold text-slate-300 mb-2">
                      רשימת המעקב ריקה
                    </h3>
                    <p className="text-slate-400 max-w-md mx-auto">
                      הוסף סימבולים לרשימת המעקב כדי לעקוב אחריהם בקלות
                    </p>
                  </div>
                </CardContent>
              </Card>
            )}
          </TabsContent>
        </Tabs>
      </div>

      {/* Pine Script Modal */}
      {showPineScript && pineScriptData && (
        <PineScriptModal
          data={pineScriptData}
          onClose={() => setShowPineScript(false)}
        />
      )}
    </div>
  );
};

export default Dashboard;

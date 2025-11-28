import React from 'react';
import { TrendingUp, TrendingDown, Circle, DollarSign, Target, ShieldAlert, FileCode } from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Separator } from '@/components/ui/separator';

const SignalCard = ({ signal, onGeneratePineScript }) => {
  const isLong = signal.direction === 'LONG';
  const isShort = signal.direction === 'SHORT';
  const isNeutral = signal.direction === 'NEUTRAL';
  
  const confidencePercent = (signal.confidence * 100).toFixed(0);
  
  const getConfidenceColor = () => {
    if (signal.confidence >= 0.7) return 'text-green-400';
    if (signal.confidence >= 0.5) return 'text-yellow-400';
    return 'text-red-400';
  };

  return (
    <Card className="glass border-slate-700/50 card-hover" data-testid="signal-card">
      <CardHeader>
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className={`p-3 rounded-xl ${
              isLong ? 'bg-green-500/20' : 
              isShort ? 'bg-red-500/20' : 
              'bg-slate-500/20'
            }`}>
              {isLong && <TrendingUp className="w-6 h-6 text-green-400" />}
              {isShort && <TrendingDown className="w-6 h-6 text-red-400" />}
              {isNeutral && <Circle className="w-6 h-6 text-slate-400" />}
            </div>
            <div className="flex-1">
              <div className="flex items-center gap-2">
                <CardTitle className="text-2xl" data-testid="signal-symbol">
                  {signal.symbol}
                </CardTitle>
                {signal.is_daily_best && (
                  <Badge className="bg-yellow-500/20 text-yellow-400 border-yellow-500/50 text-sm">
                    🏆 אות היום
                  </Badge>
                )}
              </div>
              <CardDescription data-testid="signal-asset-type">
                {signal.asset_type === 'crypto' ? 'קריפטו' : 'מניה'}
              </CardDescription>
            </div>
          </div>
          <Badge 
            data-testid="signal-direction-badge"
            className={`text-lg px-4 py-2 ${
              isLong ? 'bg-green-500/20 text-green-400 border-green-500/30' :
              isShort ? 'bg-red-500/20 text-red-400 border-red-500/30' :
              'bg-slate-500/20 text-slate-400 border-slate-500/30'
            }`}
          >
            {isLong ? 'LONG 🚀' : isShort ? 'SHORT 📉' : 'NEUTRAL'}
          </Badge>
        </div>
      </CardHeader>
      
      <CardContent className="space-y-6">
        {!isNeutral ? (
          <>
            {/* Entry & Prices */}
            <div className="space-y-3">
              <div className="flex items-center justify-between p-4 rounded-xl bg-slate-800/50 border border-slate-700/50">
                <div className="flex items-center gap-2">
                  <DollarSign className="w-5 h-5 text-blue-400" />
                  <span className="text-slate-400">מחיר כניסה</span>
                </div>
                <span className="text-xl font-bold mono text-white" data-testid="entry-price">
                  ${signal.entry_price.toLocaleString()}
                </span>
              </div>
              
              <div className="flex items-center justify-between p-4 rounded-xl bg-red-500/10 border border-red-500/30">
                <div className="flex items-center gap-2">
                  <ShieldAlert className="w-5 h-5 text-red-400" />
                  <span className="text-slate-400">Stop Loss</span>
                </div>
                <span className="text-xl font-bold mono text-red-400" data-testid="stop-loss">
                  ${signal.stop_loss.toLocaleString()}
                </span>
              </div>
              
              <div className="flex items-center justify-between p-4 rounded-xl bg-green-500/10 border border-green-500/30">
                <div className="flex items-center gap-2">
                  <Target className="w-5 h-5 text-green-400" />
                  <span className="text-slate-400">Take Profit 1:2</span>
                </div>
                <span className="text-xl font-bold mono text-green-400" data-testid="take-profit-1">
                  ${signal.take_profit_1.toLocaleString()}
                </span>
              </div>
              
              {signal.take_profit_2 && (
                <>
                  <div className="flex items-center justify-between p-4 rounded-xl bg-green-500/10 border border-green-500/30">
                    <div className="flex items-center gap-2">
                      <Target className="w-5 h-5 text-green-400" />
                      <span className="text-slate-400">Take Profit 1:3</span>
                    </div>
                    <span className="text-xl font-bold mono text-green-400" data-testid="take-profit-2">
                      ${signal.take_profit_2.toLocaleString()}
                    </span>
                  </div>
                  
                  {/* Potential Message */}
                  {signal.confidence >= 0.6 && (
                    <div className="p-4 rounded-xl bg-gradient-to-r from-cyan-500/10 to-blue-500/10 border border-cyan-500/30" data-testid="hold-potential-message">
                      <div className="flex items-center gap-3">
                        <div className="text-2xl">💎</div>
                        <div>
                          <div className="font-bold text-cyan-400 text-lg">יש פוטנציאל להחזיק עוד!</div>
                          <div className="text-sm text-slate-400 mt-1">
                            עם רמת ביטחון של {(signal.confidence * 100).toFixed(0)}%, שקול להחזיק חלק מהפוזיציה עד TP2 (1:3) ב-${signal.take_profit_2.toLocaleString()}
                          </div>
                        </div>
                      </div>
                    </div>
                  )}
                </>
              )}
            </div>
            
            <Separator className="bg-slate-700/50" />
            
            {/* Order Type, Confidence & Time */}
            <div className="grid grid-cols-3 gap-4">
              <div className="text-center p-4 rounded-xl bg-slate-800/30 border border-slate-700/50">
                <div className="text-slate-400 text-sm mb-1">סוג פקודה</div>
                <div className="text-lg font-bold text-cyan-400" data-testid="order-type">
                  {signal.order_type}
                </div>
              </div>
              <div className="text-center p-4 rounded-xl bg-slate-800/30 border border-slate-700/50">
                <div className="text-slate-400 text-sm mb-1">רמת ביטחון</div>
                <div className={`text-lg font-bold ${getConfidenceColor()}`} data-testid="confidence">
                  {confidencePercent}%
                </div>
              </div>
              <div className="text-center p-4 rounded-xl bg-orange-500/10 border border-orange-500/30">
                <div className="text-slate-400 text-sm mb-1">⏱️ זמן מומלץ</div>
                <div className="text-lg font-bold text-orange-400" data-testid="time-in-trade">
                  {signal.time_in_trade || '2-4 שעות'}
                </div>
              </div>
            </div>
            
            {/* News Safety Check */}
            {signal.news_check && (
              <div className={`p-4 rounded-xl border ${
                signal.news_check.safety_level === 'SAFE' ? 'bg-green-500/10 border-green-500/30' :
                signal.news_check.safety_level === 'CAUTION' ? 'bg-yellow-500/10 border-yellow-500/30' :
                'bg-red-500/10 border-red-500/30'
              }`} data-testid="news-safety-check">
                <div className="flex items-start gap-3">
                  <div className="text-2xl">
                    {signal.news_check.safety_level === 'SAFE' ? '✅' :
                     signal.news_check.safety_level === 'CAUTION' ? '⚠️' : '🔴'}
                  </div>
                  <div className="flex-1">
                    <div className={`text-sm font-semibold mb-2 ${
                      signal.news_check.safety_level === 'SAFE' ? 'text-green-400' :
                      signal.news_check.safety_level === 'CAUTION' ? 'text-yellow-400' :
                      'text-red-400'
                    }`}>
                      {signal.news_check.safety_level === 'SAFE' ? '✅ בטוח למסחר' :
                       signal.news_check.safety_level === 'CAUTION' ? '⚠️ סחור בזהירות' :
                       '🔴 המתן - אירוע משמעותי'}
                    </div>
                    {signal.news_check.warnings && signal.news_check.warnings.length > 0 ? (
                      <div className="space-y-1">
                        {signal.news_check.warnings.map((warning, idx) => (
                          <p key={idx} className="text-xs text-slate-300">• {warning}</p>
                        ))}
                      </div>
                    ) : (
                      <p className="text-xs text-slate-300">אין אירועי חדשות משמעותיים</p>
                    )}
                  </div>
                </div>
              </div>
            )}
            
            {/* AI Prediction */}
            <div className="p-4 rounded-xl bg-purple-500/10 border border-purple-500/30">
              <div className="text-sm font-semibold text-purple-400 mb-2">חיזוי AI</div>
              <pre className="text-sm text-slate-300 whitespace-pre-wrap font-mono" data-testid="ai-prediction">
                {signal.ai_prediction}
              </pre>
            </div>
            
            {/* Pine Script Button */}
            <Button
              data-testid="generate-pine-script-button"
              onClick={onGeneratePineScript}
              className="w-full bg-gradient-to-r from-purple-500 to-pink-600 hover:from-purple-600 hover:to-pink-700"
            >
              <FileCode className="w-5 h-5 ml-2" />
              ייצא Pine Script ל-TradingView
            </Button>
          </>
        ) : (
          <div className="text-center py-8">
            <Circle className="w-16 h-16 text-slate-400 mx-auto mb-4" />
            <h3 className="text-xl font-semibold text-slate-300 mb-2">אין אות מסחר</h3>
            <p className="text-slate-400" data-testid="neutral-message">התנאים הנוכחיים אינם אידיאליים למסחר</p>
            <div className="mt-6 p-4 rounded-xl bg-slate-800/30 border border-slate-700/50">
              <pre className="text-sm text-slate-300 whitespace-pre-wrap font-mono">
                {signal.ai_prediction}
              </pre>
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  );
};

export default SignalCard;

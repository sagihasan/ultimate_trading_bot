import React from 'react';
import { Activity, TrendingUp, BarChart3, Target } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Progress } from '@/components/ui/progress';
import { Badge } from '@/components/ui/badge';

const TechnicalIndicators = ({ indicators }) => {
  const getRSIColor = (rsi) => {
    if (rsi < 30) return 'text-green-400';
    if (rsi > 70) return 'text-red-400';
    return 'text-yellow-400';
  };
  
  const getTrendBadge = (trend) => {
    if (trend === 'BULLISH') return <Badge className="bg-green-500/20 text-green-400 border-green-500/30">שורי 📈</Badge>;
    if (trend === 'BEARISH') return <Badge className="bg-red-500/20 text-red-400 border-red-500/30">דובי 📉</Badge>;
    return <Badge className="bg-slate-500/20 text-slate-400 border-slate-500/30">ניטרלי</Badge>;
  };

  return (
    <Card className="glass border-slate-700/50 card-hover" data-testid="technical-indicators">
      <CardHeader>
        <div className="flex items-center gap-3">
          <div className="p-3 rounded-xl bg-gradient-to-br from-blue-500/20 to-cyan-500/20">
            <Activity className="w-6 h-6 text-blue-400" />
          </div>
          <CardTitle className="text-2xl">אינדיקטורים טכניים</CardTitle>
        </div>
      </CardHeader>
      
      <CardContent className="space-y-6">
        {/* Trend Signal */}
        <div className="p-4 rounded-xl bg-slate-800/50 border border-slate-700/50">
          <div className="flex items-center justify-between mb-2">
            <span className="text-slate-400">מגמה כללית</span>
            <div data-testid="trend-signal">{getTrendBadge(indicators.trend_signal)}</div>
          </div>
        </div>
        
        {/* RSI */}
        <div>
          <div className="flex items-center justify-between mb-2">
            <span className="text-slate-300 font-semibold">RSI (14)</span>
            <span className={`text-xl font-bold mono ${getRSIColor(indicators.rsi)}`} data-testid="rsi-value">
              {indicators.rsi}
            </span>
          </div>
          <Progress value={indicators.rsi} max={100} className="h-2" />
          <div className="flex justify-between text-xs text-slate-500 mt-1">
            <span>Oversold (&lt;30)</span>
            <span>Neutral</span>
            <span>Overbought (&gt;70)</span>
          </div>
        </div>
        
        {/* MACD */}
        <div className="p-4 rounded-xl bg-slate-800/30 border border-slate-700/50">
          <div className="flex items-center gap-2 mb-3">
            <TrendingUp className="w-5 h-5 text-blue-400" />
            <span className="font-semibold text-slate-300">MACD</span>
          </div>
          <div className="grid grid-cols-3 gap-3 text-center">
            <div>
              <div className="text-xs text-slate-500 mb-1">MACD</div>
              <div className="text-sm font-bold mono text-white" data-testid="macd-line">
                {indicators.macd.macd}
              </div>
            </div>
            <div>
              <div className="text-xs text-slate-500 mb-1">Signal</div>
              <div className="text-sm font-bold mono text-white" data-testid="macd-signal">
                {indicators.macd.signal}
              </div>
            </div>
            <div>
              <div className="text-xs text-slate-500 mb-1">Histogram</div>
              <div className={`text-sm font-bold mono ${
                indicators.macd.histogram > 0 ? 'text-green-400' : 'text-red-400'
              }`} data-testid="macd-histogram">
                {indicators.macd.histogram}
              </div>
            </div>
          </div>
        </div>
        
        {/* Bollinger Bands */}
        <div className="p-4 rounded-xl bg-slate-800/30 border border-slate-700/50">
          <div className="flex items-center gap-2 mb-3">
            <BarChart3 className="w-5 h-5 text-purple-400" />
            <span className="font-semibold text-slate-300">Bollinger Bands</span>
          </div>
          <div className="space-y-2">
            <div className="flex justify-between">
              <span className="text-sm text-slate-400">Upper</span>
              <span className="text-sm font-bold mono text-red-400" data-testid="bb-upper">
                ${indicators.bollinger_bands.upper.toLocaleString()}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-sm text-slate-400">Middle</span>
              <span className="text-sm font-bold mono text-yellow-400" data-testid="bb-middle">
                ${indicators.bollinger_bands.middle.toLocaleString()}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-sm text-slate-400">Lower</span>
              <span className="text-sm font-bold mono text-green-400" data-testid="bb-lower">
                ${indicators.bollinger_bands.lower.toLocaleString()}
              </span>
            </div>
          </div>
        </div>
        
        {/* EMA */}
        <div className="p-4 rounded-xl bg-slate-800/30 border border-slate-700/50">
          <div className="flex items-center gap-2 mb-3">
            <Target className="w-5 h-5 text-cyan-400" />
            <span className="font-semibold text-slate-300">EMA</span>
          </div>
          <div className="grid grid-cols-3 gap-3 text-center">
            <div>
              <div className="text-xs text-slate-500 mb-1">EMA 12</div>
              <div className="text-sm font-bold mono text-cyan-400" data-testid="ema-12">
                ${indicators.ema.ema_12.toLocaleString()}
              </div>
            </div>
            <div>
              <div className="text-xs text-slate-500 mb-1">EMA 26</div>
              <div className="text-sm font-bold mono text-blue-400" data-testid="ema-26">
                ${indicators.ema.ema_26.toLocaleString()}
              </div>
            </div>
            <div>
              <div className="text-xs text-slate-500 mb-1">EMA 50</div>
              <div className="text-sm font-bold mono text-purple-400" data-testid="ema-50">
                ${indicators.ema.ema_50.toLocaleString()}
              </div>
            </div>
          </div>
        </div>
        
        {/* Volume */}
        <div className="p-4 rounded-xl bg-slate-800/30 border border-slate-700/50">
          <div className="flex items-center justify-between mb-2">
            <span className="text-slate-400">יחס נפח</span>
            <Badge className={`${
              indicators.volume.ratio > 1.5 ? 'bg-green-500/20 text-green-400' :
              indicators.volume.ratio > 1.0 ? 'bg-yellow-500/20 text-yellow-400' :
              'bg-red-500/20 text-red-400'
            }`} data-testid="volume-ratio">
              {indicators.volume.ratio}x
            </Badge>
          </div>
        </div>
        
        {/* Support & Resistance */}
        <div className="p-4 rounded-xl bg-slate-800/30 border border-slate-700/50">
          <div className="font-semibold text-slate-300 mb-3">תמיכה והתנגדות</div>
          <div className="space-y-2">
            <div className="flex justify-between">
              <span className="text-sm text-slate-400">התנגדות</span>
              <span className="text-sm font-bold mono text-red-400" data-testid="resistance">
                ${indicators.support_resistance.resistance.toLocaleString()}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-sm text-slate-400">תמיכה</span>
              <span className="text-sm font-bold mono text-green-400" data-testid="support">
                ${indicators.support_resistance.support.toLocaleString()}
              </span>
            </div>
          </div>
        </div>
      </CardContent>
    </Card>
  );
};

export default TechnicalIndicators;

from typing import Dict, Any
import logging

logger = logging.getLogger(__name__)

class PineScriptGenerator:
    """
    Service to generate Pine Script code for TradingView.
    """
    
    def generate(self, symbol: str, signal_data: Dict[str, Any]) -> str:
        """
        Generate Pine Script strategy code based on signal data.
        """
        try:
            indicators = signal_data.get('indicators', {})
            direction = signal_data.get('direction', 'NEUTRAL')
            
            # Extract indicator values for the script
            rsi_period = 14
            ema_short = 12
            ema_long = 26
            bb_period = 20
            bb_std = 2
            
            pine_script = f'''//@version=5
strategy("{symbol} - Day Trading Strategy (15m)", overlay=true, initial_capital=10000, default_qty_type=strategy.percent_of_equity, default_qty_value=100)

// ⏰ TIMEFRAME: 15 MINUTES (INTRADAY/DAY TRADING)
// This strategy is optimized for day trading with 15-minute candles

// ============================================
// TECHNICAL INDICATORS
// ============================================

// RSI
rsi = ta.rsi(close, {rsi_period})

// MACD
[macdLine, signalLine, macdHist] = ta.macd(close, 12, 26, 9)

// Bollinger Bands
basis = ta.sma(close, {bb_period})
dev = {bb_std} * ta.stdev(close, {bb_period})
upperBB = basis + dev
lowerBB = basis - dev

// EMA
ema{ema_short} = ta.ema(close, {ema_short})
ema{ema_long} = ta.ema(close, {ema_long})
ema50 = ta.ema(close, 50)

// Volume
volumeMA = ta.sma(volume, 20)
volumeRatio = volume / volumeMA

// Support & Resistance
resistance = ta.highest(high, 20)
support = ta.lowest(low, 20)

// ============================================
// SIGNAL LOGIC
// ============================================

// Bullish Signals
bullishRSI = rsi < 30 or (rsi < 45 and rsi > rsi[1])
bullishMACD = macdHist > 0 and macdHist > macdHist[1]
bullishEMA = ema{ema_short} > ema{ema_long}
bullishBB = close < lowerBB
bullishVolume = volumeRatio > 1.2

// Bearish Signals  
bearishRSI = rsi > 70 or (rsi > 55 and rsi < rsi[1])
bearishMACD = macdHist < 0 and macdHist < macdHist[1]
bearishEMA = ema{ema_short} < ema{ema_long}
bearishBB = close > upperBB
bearishVolume = volumeRatio > 1.2

// Combined Signals
bullishScore = (bullishRSI ? 2 : 0) + (bullishMACD ? 2 : 0) + (bullishEMA ? 1 : 0) + (bullishBB ? 1 : 0)
bearishScore = (bearishRSI ? 2 : 0) + (bearishMACD ? 2 : 0) + (bearishEMA ? 1 : 0) + (bearishBB ? 1 : 0)

// Entry Conditions (1:2 and 1:3 Risk/Reward)
longCondition = bullishScore >= 4 and bullishVolume
shortCondition = bearishScore >= 4 and bearishVolume

// ============================================
// RISK MANAGEMENT (1:2 and 1:3 Ratios)
// ============================================

// Calculate Stop Loss and Take Profit
var float longStopLoss = na
var float longTP1 = na
var float longTP2 = na
var float shortStopLoss = na  
var float shortTP1 = na
var float shortTP2 = na

if (longCondition and strategy.position_size == 0)
    entryPrice = close
    stopLoss = math.max(support * 0.995, entryPrice * 0.97)
    risk = entryPrice - stopLoss
    
    longStopLoss := stopLoss
    longTP1 := entryPrice + (risk * 2)  // 1:2 ratio
    longTP2 := entryPrice + (risk * 3)  // 1:3 ratio
    
    strategy.entry("Long", strategy.long)
    strategy.exit("TP1", "Long", limit=longTP1, stop=longStopLoss, qty_percent=50)
    strategy.exit("TP2", "Long", limit=longTP2, stop=longStopLoss)

if (shortCondition and strategy.position_size == 0)
    entryPrice = close
    stopLoss = math.min(resistance * 1.005, entryPrice * 1.03)
    risk = stopLoss - entryPrice
    
    shortStopLoss := stopLoss
    shortTP1 := entryPrice - (risk * 2)  // 1:2 ratio
    shortTP2 := entryPrice - (risk * 3)  // 1:3 ratio
    
    strategy.entry("Short", strategy.short)
    strategy.exit("TP1", "Short", limit=shortTP1, stop=shortStopLoss, qty_percent=50)
    strategy.exit("TP2", "Short", limit=shortTP2, stop=shortStopLoss)

// ============================================
// VISUALIZATION
// ============================================

// Plot Indicators
plot(ema{ema_short}, "EMA {ema_short}", color=color.blue, linewidth=2)
plot(ema{ema_long}, "EMA {ema_long}", color=color.red, linewidth=2)
plot(ema50, "EMA 50", color=color.orange, linewidth=2)

// Plot Bollinger Bands
p1 = plot(upperBB, "Upper BB", color=color.gray)
p2 = plot(lowerBB, "Lower BB", color=color.gray)  
fill(p1, p2, color=color.new(color.gray, 90))

// Plot Support/Resistance
plot(resistance, "Resistance", color=color.new(color.red, 50), style=plot.style_stepline)
plot(support, "Support", color=color.new(color.green, 50), style=plot.style_stepline)

// Plot Entry Signals
plotshape(longCondition, "Long Signal", shape.triangleup, location.belowbar, color.green, size=size.small)
plotshape(shortCondition, "Short Signal", shape.triangledown, location.abovebar, color.red, size=size.small)

// ============================================
// ALERTS
// ============================================

alertcondition(longCondition, "Long Entry", "LONG signal on {{{{ticker}}}} - Entry: {{{{close}}}}, Stop Loss: {{{{longStopLoss}}}}, TP1: {{{{longTP1}}}}, TP2: {{{{longTP2}}}}")
alertcondition(shortCondition, "Short Entry", "SHORT signal on {{{{ticker}}}} - Entry: {{{{close}}}}, Stop Loss: {{{{shortStopLoss}}}}, TP1: {{{{shortTP1}}}}, TP2: {{{{shortTP2}}}}")

// ============================================
// ORDER TYPE RECOMMENDATIONS
// ============================================
// Based on current signal for {symbol}:
// Direction: {direction}
// Recommended Order Type: {signal_data.get('order_type', 'LIMIT')}
// Confidence: {signal_data.get('confidence', 0) * 100:.0f}%
'''
            
            return pine_script
            
        except Exception as e:
            logger.error(f"Error generating Pine Script: {str(e)}")
            raise

import logging
from typing import Dict, Any, List
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

class PortfolioService:
    """
    Service to track portfolio balance and performance.
    """
    
    async def get_portfolio_stats(self, db, is_paper_trade: bool = True) -> Dict[str, Any]:
        """
        Get portfolio statistics.
        """
        try:
            # Get all transactions
            transactions = await db.portfolio_transactions.find(
                {"is_paper_trade": is_paper_trade},
                {"_id": 0}
            ).sort("timestamp", 1).to_list(1000)
            
            # Get all trades
            trades = await db.trade_journal.find(
                {"is_paper_trade": is_paper_trade},
                {"_id": 0}
            ).to_list(1000)
            
            # Calculate current balance
            initial_balance = 0
            deposits = 0
            withdrawals = 0
            
            for trans in transactions:
                if trans['type'] == 'INITIAL':
                    initial_balance = trans['amount']
                elif trans['type'] == 'DEPOSIT':
                    deposits += trans['amount']
                elif trans['type'] == 'WITHDRAWAL':
                    withdrawals += trans['amount']
            
            # Calculate P&L from trades
            total_pnl = sum(t.get('profit_loss', 0) for t in trades if t.get('profit_loss'))
            
            current_balance = initial_balance + deposits - withdrawals + total_pnl
            
            # Calculate stats
            closed_trades = [t for t in trades if t.get('result') in ['WIN', 'LOSS']]
            wins = [t for t in closed_trades if t.get('result') == 'WIN']
            
            win_rate = (len(wins) / len(closed_trades) * 100) if closed_trades else 0
            
            # Calculate ROI
            invested = initial_balance + deposits
            roi = ((current_balance - invested) / invested * 100) if invested > 0 else 0
            
            return {
                "current_balance": round(current_balance, 2),
                "initial_balance": round(initial_balance, 2),
                "total_deposits": round(deposits, 2),
                "total_withdrawals": round(withdrawals, 2),
                "total_pnl": round(total_pnl, 2),
                "roi": round(roi, 2),
                "total_trades": len(closed_trades),
                "wins": len(wins),
                "losses": len(closed_trades) - len(wins),
                "win_rate": round(win_rate, 2),
                "is_paper_trade": is_paper_trade
            }
            
        except Exception as e:
            logger.error(f"Error getting portfolio stats: {str(e)}")
            raise
    
    async def check_auto_scaling(self, db) -> Dict[str, Any]:
        """
        Check if user is ready for auto-scaling (real trading only).
        """
        try:
            # Get real trading stats
            stats = await self.get_portfolio_stats(db, is_paper_trade=False)
            
            # Get last 3 months of trades
            trades = await db.trade_journal.find(
                {"is_paper_trade": False},
                {"_id": 0}
            ).sort("entry_date", -1).limit(100).to_list(100)
            
            if len(trades) < 30:  # Need at least 30 trades
                return {
                    "ready": False,
                    "reason": "צריך לפחות 30 עסקאות במסחר אמיתי",
                    "current_trades": len(trades),
                    "required_trades": 30
                }
            
            # Check win rate
            closed_trades = [t for t in trades if t.get('result') in ['WIN', 'LOSS']]
            wins = [t for t in closed_trades if t.get('result') == 'WIN']
            win_rate = (len(wins) / len(closed_trades) * 100) if closed_trades else 0
            
            if win_rate < 55:
                return {
                    "ready": False,
                    "reason": "Win Rate נמוך מ-55%",
                    "current_win_rate": round(win_rate, 2),
                    "required_win_rate": 55
                }
            
            # Check profitability
            if stats['total_pnl'] <= 0:
                return {
                    "ready": False,
                    "reason": "עדיין לא רווחי",
                    "current_pnl": stats['total_pnl']
                }
            
            # Check ROI
            if stats['roi'] < 10:
                return {
                    "ready": False,
                    "reason": "ROI נמוך מ-10%",
                    "current_roi": stats['roi'],
                    "required_roi": 10
                }
            
            # Ready for scaling!
            # Suggest 20% increase
            current_balance = stats['current_balance']
            suggested_increase = round(current_balance * 0.2, 2)
            new_balance = current_balance + suggested_increase
            
            return {
                "ready": True,
                "current_balance": current_balance,
                "suggested_increase": suggested_increase,
                "new_balance": new_balance,
                "win_rate": round(win_rate, 2),
                "roi": stats['roi'],
                "total_trades": len(closed_trades),
                "message": f"מעולה! 🎉 אתה מוכן להגדיל את החשבון ל-${new_balance:,.2f}"
            }
            
        except Exception as e:
            logger.error(f"Error checking auto-scaling: {str(e)}")
            raise
    
    async def apply_personal_learning(self, db) -> Dict[str, Any]:
        """
        Analyze user's trading history and provide personalized insights.
        """
        try:
            # Get all trades (paper + real)
            all_trades = await db.trade_journal.find(
                {},
                {"_id": 0}
            ).to_list(1000)
            
            if len(all_trades) < 20:
                return {
                    "insights_available": False,
                    "reason": "צריך לפחות 20 עסקאות כדי ללמוד",
                    "current_trades": len(all_trades)
                }
            
            insights = []
            
            # Analyze by direction
            long_trades = [t for t in all_trades if t.get('direction') == 'LONG' and t.get('result') in ['WIN', 'LOSS']]
            short_trades = [t for t in all_trades if t.get('direction') == 'SHORT' and t.get('result') in ['WIN', 'LOSS']]
            
            long_wins = len([t for t in long_trades if t.get('result') == 'WIN'])
            short_wins = len([t for t in short_trades if t.get('result') == 'WIN'])
            
            long_wr = (long_wins / len(long_trades) * 100) if long_trades else 0
            short_wr = (short_wins / len(short_trades) * 100) if short_trades else 0
            
            if long_wr > short_wr + 10:
                insights.append({
                    "type": "direction",
                    "title": "📈 אתה טוב יותר בעסקאות LONG",
                    "description": f"Win Rate ב-LONG: {long_wr:.1f}% vs SHORT: {short_wr:.1f}%",
                    "recommendation": "שקול להתמקד יותר בעסקאות LONG"
                })
            elif short_wr > long_wr + 10:
                insights.append({
                    "type": "direction",
                    "title": "📉 אתה טוב יותר בעסקאות SHORT",
                    "description": f"Win Rate ב-SHORT: {short_wr:.1f}% vs LONG: {long_wr:.1f}%",
                    "recommendation": "שקול להתמקד יותר בעסקאות SHORT"
                })
            
            # Analyze by asset type
            crypto_trades = [t for t in all_trades if t.get('asset_type') == 'crypto' and t.get('result') in ['WIN', 'LOSS']]
            stock_trades = [t for t in all_trades if t.get('asset_type') == 'stock' and t.get('result') in ['WIN', 'LOSS']]
            
            crypto_wins = len([t for t in crypto_trades if t.get('result') == 'WIN'])
            stock_wins = len([t for t in stock_trades if t.get('result') == 'WIN'])
            
            crypto_wr = (crypto_wins / len(crypto_trades) * 100) if crypto_trades else 0
            stock_wr = (stock_wins / len(stock_trades) * 100) if stock_trades else 0
            
            if crypto_wr > stock_wr + 10:
                insights.append({
                    "type": "asset_type",
                    "title": "🪙 אתה טוב יותר בקריפטו",
                    "description": f"Win Rate בקריפטו: {crypto_wr:.1f}% vs מניות: {stock_wr:.1f}%",
                    "recommendation": "שקול להתמקד יותר בקריפטו"
                })
            elif stock_wr > crypto_wr + 10:
                insights.append({
                    "type": "asset_type",
                    "title": "📈 אתה טוב יותר במניות",
                    "description": f"Win Rate במניות: {stock_wr:.1f}% vs קריפטו: {crypto_wr:.1f}%",
                    "recommendation": "שקול להתמקד יותר במניות"
                })
            
            # Analyze profit/loss ratio
            wins = [t for t in all_trades if t.get('result') == 'WIN' and t.get('profit_loss')]
            losses = [t for t in all_trades if t.get('result') == 'LOSS' and t.get('profit_loss')]
            
            avg_win = sum(t['profit_loss'] for t in wins) / len(wins) if wins else 0
            avg_loss = sum(t['profit_loss'] for t in losses) / len(losses) if losses else 0
            
            if avg_win > 0 and avg_loss < 0:
                ratio = abs(avg_win / avg_loss)
                if ratio < 1.5:
                    insights.append({
                        "type": "risk_reward",
                        "title": "⚠️ יחס רווח/הפסד נמוך",
                        "description": f"ממוצע רווח: ${avg_win:.2f}, ממוצע הפסד: ${avg_loss:.2f}, יחס: {ratio:.2f}",
                        "recommendation": "נסה להגיע ליחס של לפחות 2:1 (סגור ב-TP1 לפחות)"
                    })
            
            return {
                "insights_available": True,
                "total_trades_analyzed": len(all_trades),
                "insights": insights,
                "summary": f"נותחו {len(all_trades)} עסקאות ונמצאו {len(insights)} תובנות"
            }
            
        except Exception as e:
            logger.error(f"Error in personal learning: {str(e)}")
            raise

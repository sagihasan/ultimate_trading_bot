import React from 'react';
import { Star, X, TrendingUp } from 'lucide-react';
import { Card, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';

const WatchlistCard = ({ item, onRemove, onAnalyze }) => {
  return (
    <Card 
      className="glass border-slate-700/50 card-hover cursor-pointer group" 
      data-testid={`watchlist-item-${item.symbol}`}
      onClick={onAnalyze}
    >
      <CardContent className="p-4">
        <div className="flex items-start justify-between mb-3">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-gradient-to-br from-purple-500/20 to-blue-500/20">
              <Star className="w-5 h-5 text-purple-400" />
            </div>
            <div>
              <h3 className="text-xl font-bold text-white" data-testid={`symbol-${item.symbol}`}>
                {item.symbol}
              </h3>
              <Badge 
                variant="outline" 
                className="text-xs text-slate-400 border-slate-600"
                data-testid={`asset-type-${item.symbol}`}
              >
                {item.asset_type === 'crypto' ? 'קריפטו' : 'מניה'}
              </Badge>
            </div>
          </div>
          <Button
            data-testid={`remove-${item.symbol}`}
            variant="ghost"
            size="icon"
            className="opacity-0 group-hover:opacity-100 transition-opacity hover:bg-red-500/20 hover:text-red-400"
            onClick={(e) => {
              e.stopPropagation();
              onRemove();
            }}
          >
            <X className="w-4 h-4" />
          </Button>
        </div>
        
        <Button 
          className="w-full bg-gradient-to-r from-cyan-500/20 to-blue-500/20 hover:from-cyan-500/30 hover:to-blue-500/30 text-cyan-400 border border-cyan-500/30"
          data-testid={`analyze-${item.symbol}`}
        >
          <TrendingUp className="w-4 h-4 ml-2" />
          נתח עכשיו
        </Button>
      </CardContent>
    </Card>
  );
};

export default WatchlistCard;

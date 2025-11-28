import React from 'react';
import { Calendar, Clock, AlertTriangle } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';

const EconomicCalendar = ({ events }) => {
  const getImpactColor = (impact) => {
    if (impact === 'HIGH') return 'bg-red-500/20 text-red-400 border-red-500/50';
    if (impact === 'MEDIUM') return 'bg-yellow-500/20 text-yellow-400 border-yellow-500/50';
    return 'bg-green-500/20 text-green-400 border-green-500/50';
  };

  const getImpactIcon = (impact) => {
    if (impact === 'HIGH') return '🔴';
    if (impact === 'MEDIUM') return '⚠️';
    return '✅';
  };

  if (!events || events.length === 0) {
    return (
      <Card className="glass border-slate-700/50" data-testid="economic-calendar-empty">
        <CardHeader>
          <div className="flex items-center gap-3">
            <Calendar className="w-6 h-6 text-blue-400" />
            <CardTitle className="text-xl">לוח כלכלי יומי</CardTitle>
          </div>
        </CardHeader>
        <CardContent>
          <div className="text-center py-8 text-slate-400">
            <p>אין אירועים משמעותיים היום</p>
            <p className="text-sm mt-2">✅ בטוח למסחר</p>
          </div>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card className="glass border-slate-700/50" data-testid="economic-calendar">
      <CardHeader>
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <Calendar className="w-6 h-6 text-blue-400" />
            <CardTitle className="text-xl">לוח כלכלי יומי</CardTitle>
          </div>
          <Badge className="bg-blue-500/20 text-blue-400 border-blue-500/50">
            {events.length} אירועים
          </Badge>
        </div>
      </CardHeader>
      <CardContent>
        <div className="space-y-3">
          {events.map((event, index) => (
            <div
              key={index}
              className="p-4 rounded-xl bg-slate-800/30 border border-slate-700/50 hover:bg-slate-800/50 transition-colors"
              data-testid={`event-${index}`}
            >
              <div className="flex items-start justify-between gap-4">
                <div className="flex items-center gap-3">
                  <div className="text-2xl">{getImpactIcon(event.impact)}</div>
                  <div className="flex-1">
                    <div className="flex items-center gap-2 mb-1">
                      <Clock className="w-4 h-4 text-slate-400" />
                      <span className="text-sm font-mono text-slate-300">{event.time}</span>
                    </div>
                    <h4 className="font-semibold text-white" data-testid={`event-title-${index}`}>
                      {event.event}
                    </h4>
                    {event.currency && (
                      <span className="text-xs text-slate-500">{event.currency}</span>
                    )}
                  </div>
                </div>
                <Badge className={getImpactColor(event.impact)} data-testid={`event-impact-${index}`}>
                  {event.impact === 'HIGH' ? 'השפעה גבוהה' :
                   event.impact === 'MEDIUM' ? 'השפעה בינונית' : 'השפעה נמוכה'}
                </Badge>
              </div>
            </div>
          ))}
        </div>
        
        {events.some(e => e.impact === 'HIGH') && (
          <div className="mt-4 p-4 rounded-xl bg-red-500/10 border border-red-500/30">
            <div className="flex items-start gap-3">
              <AlertTriangle className="w-5 h-5 text-red-400 mt-0.5" />
              <div>
                <div className="font-semibold text-red-400 mb-1">⚠️ אזהרה</div>
                <p className="text-sm text-slate-300">
                  יש אירועים בעלי השפעה גבוהה היום. המתן לאחר האירוע לפני כניסה לעסקה.
                </p>
              </div>
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  );
};

export default EconomicCalendar;

import React, { useState } from 'react';
import { X, Copy, Check, FileCode } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { toast } from 'sonner';

const PineScriptModal = ({ data, onClose }) => {
  const [copied, setCopied] = useState(false);

  const copyToClipboard = () => {
    navigator.clipboard.writeText(data.pine_script);
    setCopied(true);
    toast.success('Pine Script הועתק ללוח!');
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div 
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm animate-fadeIn"
      onClick={onClose}
      data-testid="pine-script-modal"
    >
      <div 
        className="glass max-w-4xl w-full max-h-[90vh] overflow-hidden rounded-2xl border-2 border-purple-500/30"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-center justify-between p-6 border-b border-slate-700/50">
          <div className="flex items-center gap-3">
            <div className="p-3 rounded-xl bg-gradient-to-br from-purple-500/20 to-pink-500/20">
              <FileCode className="w-6 h-6 text-purple-400" />
            </div>
            <div>
              <h2 className="text-2xl font-bold text-white" data-testid="pine-script-title">
                Pine Script - {data.symbol}
              </h2>
              <p className="text-sm text-slate-400">TradingView Strategy Code</p>
            </div>
          </div>
          <Button
            data-testid="close-modal-button"
            variant="ghost"
            size="icon"
            onClick={onClose}
            className="hover:bg-red-500/20 hover:text-red-400"
          >
            <X className="w-5 h-5" />
          </Button>
        </div>
        
        {/* Content */}
        <div className="p-6 overflow-y-auto max-h-[calc(90vh-200px)]">
          <div className="relative">
            <Button
              data-testid="copy-button"
              onClick={copyToClipboard}
              className="absolute left-4 top-4 z-10 bg-purple-500/20 hover:bg-purple-500/30 text-purple-400 border border-purple-500/30"
            >
              {copied ? (
                <>
                  <Check className="w-4 h-4 ml-2" />
                  הועתק!
                </>
              ) : (
                <>
                  <Copy className="w-4 h-4 ml-2" />
                  העתק
                </>
              )}
            </Button>
            <pre 
              className="bg-slate-900/50 border border-slate-700/50 rounded-xl p-6 pt-16 overflow-x-auto text-sm mono text-slate-300 leading-relaxed"
              data-testid="pine-script-code"
              dir="ltr"
            >
              {data.pine_script}
            </pre>
          </div>
        </div>
        
        {/* Footer */}
        <div className="p-6 border-t border-slate-700/50">
          <div className="bg-blue-500/10 border border-blue-500/30 rounded-xl p-4">
            <p className="text-sm text-blue-300 text-center" dir="rtl">
              📌 העתק את הקוד והדבק אותו ב-Pine Editor ב-TradingView כדי להשתמש באסטרטגיה
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default PineScriptModal;

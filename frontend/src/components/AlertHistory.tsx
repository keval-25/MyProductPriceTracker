import React from 'react';
import { NotificationEvent } from '../types';
import { BellRing, CheckCircle, AlertTriangle, Send } from 'lucide-react';

interface Props {
  notifications: NotificationEvent[];
}

export const AlertHistory: React.FC<Props> = ({ notifications }) => {
  return (
    <div className="glass-card rounded-2xl p-6 border border-slate-800">
      <div className="flex items-center justify-between mb-4">
        <div>
          <h3 className="text-lg font-bold text-slate-100 flex items-center gap-2">
            <BellRing className="w-5 h-5 text-indigo-400" />
            <span>Telegram Alert Log</span>
          </h3>
          <p className="text-xs text-slate-400">
            Deduplicated notification history sent to your Telegram bot
          </p>
        </div>
      </div>

      <div className="space-y-2.5 max-h-60 overflow-y-auto pr-1">
        {notifications.length === 0 ? (
          <div className="p-4 rounded-xl bg-slate-900/40 text-center text-xs text-slate-500">
            No Telegram alerts dispatched yet. Run a manual check or wait for scheduled trigger.
          </div>
        ) : (
          notifications.map((ev) => (
            <div
              key={ev.id}
              className="p-3 rounded-xl bg-slate-900/60 border border-slate-800 flex items-start justify-between gap-3 text-xs"
            >
              <div className="flex items-start gap-2.5">
                <span className="p-1.5 rounded-lg bg-indigo-500/10 text-indigo-400 shrink-0">
                  <Send className="w-3.5 h-3.5" />
                </span>
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-bold text-slate-200">{ev.type.replace('_', ' ')}</span>
                    {ev.price && (
                      <span className="font-mono text-emerald-400 font-semibold">
                        ₹{ev.price.toLocaleString('en-IN')}
                      </span>
                    )}
                  </div>
                  <div className="text-slate-400 text-[11px] mt-0.5 whitespace-pre-line line-clamp-2">
                    {ev.message.replace(/<[^>]*>?/gm, '')}
                  </div>
                </div>
              </div>

              <div className="text-right shrink-0">
                <span className="text-[10px] text-slate-500 font-mono block">
                  {new Date(ev.sent_at).toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' })}
                </span>
                {ev.success ? (
                  <span className="text-[10px] text-emerald-400 font-semibold inline-flex items-center gap-0.5">
                    <CheckCircle className="w-3 h-3" /> Sent
                  </span>
                ) : (
                  <span className="text-[10px] text-rose-400 font-semibold inline-flex items-center gap-0.5">
                    <AlertTriangle className="w-3 h-3" /> Failed
                  </span>
                )}
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
};

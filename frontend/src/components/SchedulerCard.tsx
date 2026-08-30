import React from 'react';
import { SchedulerInfo } from '../types';
import { Clock, Calendar, CheckCircle2, AlertTriangle, RefreshCw } from 'lucide-react';

interface Props {
  schedulerInfo: SchedulerInfo | null;
  onCheckNow: () => void;
  isChecking: boolean;
  checkLogs: string[];
}

export const SchedulerCard: React.FC<Props> = ({
  schedulerInfo, onCheckNow, isChecking, checkLogs
}) => {
  const formatTime = (isoStr: string | null) => {
    if (!isoStr) return 'Pending...';
    try {
      return new Date(isoStr).toLocaleString('en-IN', {
        month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit'
      });
    } catch {
      return isoStr;
    }
  };

  return (
    <div className="glass-card rounded-2xl p-6 border border-slate-800">
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 mb-6">
        <div>
          <h3 className="text-lg font-bold text-slate-100 flex items-center gap-2">
            <Clock className="w-5 h-5 text-indigo-400" />
            <span>Automated Check Schedule</span>
          </h3>
          <p className="text-xs text-slate-400">
            Self-contained background scheduler (10:00 AM & 8:00 PM IST)
          </p>
        </div>

        <button
          onClick={onCheckNow}
          disabled={isChecking}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 active:bg-indigo-700 disabled:opacity-50 text-white font-semibold text-xs shadow-lg transition-all"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${isChecking ? 'animate-spin' : ''}`} />
          <span>{isChecking ? 'Checking All Stores...' : 'Trigger Manual Check'}</span>
        </button>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-slate-900/60 p-3.5 rounded-xl border border-slate-800">
          <div className="text-xs text-slate-400 mb-1 flex items-center gap-1.5">
            <Calendar className="w-3.5 h-3.5 text-indigo-400" />
            <span>Next Scheduled Check</span>
          </div>
          <div className="text-sm font-bold text-slate-100 font-mono">
            {formatTime(schedulerInfo?.next_check || null)}
          </div>
          <div className="text-[10px] text-slate-500 mt-1">
            Times: {schedulerInfo?.check_times.join(', ') || '10:00, 20:00'} ({schedulerInfo?.timezone || 'Asia/Kolkata'})
          </div>
        </div>

        <div className="bg-slate-900/60 p-3.5 rounded-xl border border-slate-800">
          <div className="text-xs text-slate-400 mb-1 flex items-center gap-1.5">
            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
            <span>Last Check Executed</span>
          </div>
          <div className="text-sm font-bold text-slate-100 font-mono">
            {formatTime(schedulerInfo?.last_check || null)}
          </div>
        </div>

        <div className="bg-slate-900/60 p-3.5 rounded-xl border border-slate-800">
          <div className="text-xs text-slate-400 mb-1 flex items-center gap-1.5">
            <RefreshCw className="w-3.5 h-3.5 text-teal-400" />
            <span>Checks Executed Today</span>
          </div>
          <div className="text-xl font-extrabold text-teal-400 font-mono">
            {schedulerInfo?.checks_today || 0} / 2
          </div>
        </div>

        <div className="bg-slate-900/60 p-3.5 rounded-xl border border-slate-800">
          <div className="text-xs text-slate-400 mb-1 flex items-center gap-1.5">
            <AlertTriangle className="w-3.5 h-3.5 text-amber-400" />
            <span>Last Failed Adapter</span>
          </div>
          <div className="text-xs font-medium text-amber-300 truncate">
            {schedulerInfo?.last_failed_check || 'None (All systems healthy)'}
          </div>
        </div>
      </div>

      {/* Manual Check Live Execution Logs Box */}
      {checkLogs.length > 0 && (
        <div className="mt-4 p-3.5 rounded-xl bg-slate-950 border border-slate-800 font-mono text-xs text-emerald-400 space-y-1">
          <div className="text-slate-400 text-[11px] font-sans font-semibold mb-1">
            Execution Console:
          </div>
          {checkLogs.map((log, idx) => (
            <div key={idx} className="flex items-center gap-2">
              <span className="text-slate-600">&gt;</span>
              <span>{log}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

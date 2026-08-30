import React from 'react';
import { DecisionStatus } from '../types';
import { Flame, Sparkles, TrendingUp, Hourglass, XCircle, AlertTriangle } from 'lucide-react';

interface Props {
  status: DecisionStatus;
  size?: 'sm' | 'md' | 'lg';
}

export const StatusBadge: React.FC<Props> = ({ status, size = 'md' }) => {
  const sizeClasses = {
    sm: 'px-2 py-0.5 text-xs font-semibold',
    md: 'px-3 py-1 text-sm font-bold',
    lg: 'px-4 py-2 text-base font-extrabold',
  };

  switch (status) {
    case 'BUY_NOW':
      return (
        <span className={`inline-flex items-center gap-1.5 rounded-full bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 ${sizeClasses[size]} animate-pulse`}>
          <Flame className="w-4 h-4 text-emerald-400" />
          <span>BUY NOW</span>
        </span>
      );
    case 'GOOD_PRICE':
      return (
        <span className={`inline-flex items-center gap-1.5 rounded-full bg-teal-500/20 text-teal-300 border border-teal-500/30 ${sizeClasses[size]}`}>
          <Sparkles className="w-4 h-4 text-teal-300" />
          <span>GOOD PRICE</span>
        </span>
      );
    case 'NEAR_TARGET':
      return (
        <span className={`inline-flex items-center gap-1.5 rounded-full bg-indigo-500/20 text-indigo-300 border border-indigo-500/30 ${sizeClasses[size]}`}>
          <TrendingUp className="w-4 h-4 text-indigo-300" />
          <span>NEAR TARGET</span>
        </span>
      );
    case 'WAIT':
      return (
        <span className={`inline-flex items-center gap-1.5 rounded-full bg-amber-500/20 text-amber-300 border border-amber-500/30 ${sizeClasses[size]}`}>
          <Hourglass className="w-4 h-4 text-amber-300" />
          <span>WAIT</span>
        </span>
      );
    case 'ABOVE_BUDGET':
      return (
        <span className={`inline-flex items-center gap-1.5 rounded-full bg-rose-500/20 text-rose-400 border border-rose-500/30 ${sizeClasses[size]}`}>
          <XCircle className="w-4 h-4 text-rose-400" />
          <span>ABOVE BUDGET</span>
        </span>
      );
    case 'FETCH_FAILED':
    case 'UNAVAILABLE':
    default:
      return (
        <span className={`inline-flex items-center gap-1.5 rounded-full bg-slate-800 text-slate-400 border border-slate-700 ${sizeClasses[size]}`}>
          <AlertTriangle className="w-4 h-4 text-slate-400" />
          <span>{status}</span>
        </span>
      );
  }
};

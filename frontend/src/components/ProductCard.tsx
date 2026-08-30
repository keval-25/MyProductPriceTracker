import React from 'react';
import { ProductDetail } from '../types';
import { StatusBadge } from './StatusBadge';
import { Tag, Target, TrendingDown, Award, RefreshCw, ExternalLink } from 'lucide-react';

interface Props {
  product: ProductDetail;
  onCheckNow: () => void;
  isChecking: boolean;
}

export const ProductCard: React.FC<Props> = ({ product, onCheckNow, isChecking }) => {
  const currentLowest = product.current_lowest_price;
  const target = product.target_price;
  const maxPrice = product.max_price;
  const historicalLow = product.historical_low;

  const diff = currentLowest !== null ? currentLowest - target : null;

  return (
    <div className="glass-card glass-card-hover rounded-2xl p-6 relative overflow-hidden shadow-xl border border-slate-800">
      {/* Background Accent Glow */}
      <div className="absolute -top-24 -right-24 w-60 h-60 bg-indigo-600/10 rounded-full blur-3xl pointer-events-none" />

      <div className="flex flex-col md:flex-row gap-6 items-start justify-between">
        {/* Left Section: Image & Info */}
        <div className="flex gap-4 items-center">
          {product.image_url ? (
            <div className="w-24 h-24 rounded-xl bg-slate-900 border border-slate-800 p-2 flex items-center justify-center overflow-hidden flex-shrink-0">
              <img
                src={product.image_url}
                alt={product.name}
                className="object-contain max-h-full max-w-full hover:scale-105 transition-transform"
              />
            </div>
          ) : (
            <div className="w-24 h-24 rounded-xl bg-slate-900 border border-slate-800 flex items-center justify-center text-4xl flex-shrink-0">
              ⌨️
            </div>
          )}

          <div>
            <div className="flex items-center gap-2 mb-1">
              <span className="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-slate-800 text-indigo-400 border border-indigo-500/20">
                {product.brand || 'Keyboard'}
              </span>
              <span className="text-xs text-slate-400 font-mono">ID: #{product.id}</span>
            </div>
            <h2 className="text-xl font-bold text-slate-100 line-clamp-2 leading-tight">
              {product.name}
            </h2>
            <p className="text-xs text-slate-400 mt-1">
              Model: <span className="text-slate-300 font-medium">{product.model || 'Katana X2 TKL White'}</span>
            </p>
          </div>
        </div>

        {/* Right Section: Status Badge & Actions */}
        <div className="flex flex-col sm:flex-row md:flex-col items-end gap-3 w-full md:w-auto justify-between">
          <StatusBadge status={product.decision_status} size="lg" />
          
          <button
            onClick={onCheckNow}
            disabled={isChecking}
            className="w-full sm:w-auto inline-flex items-center justify-center gap-2 px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 active:bg-indigo-700 disabled:opacity-50 text-white font-semibold text-sm shadow-lg shadow-indigo-600/25 transition-all"
          >
            <RefreshCw className={`w-4 h-4 ${isChecking ? 'animate-spin' : ''}`} />
            <span>{isChecking ? 'Checking...' : 'Check Prices Now'}</span>
          </button>
        </div>
      </div>

      {/* Metrics Grid */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mt-6 pt-6 border-t border-slate-800/80">
        <div className="bg-slate-900/60 rounded-xl p-3 border border-slate-800">
          <div className="flex items-center gap-1.5 text-xs font-medium text-slate-400 mb-1">
            <Tag className="w-3.5 h-3.5 text-indigo-400" />
            <span>Lowest Current</span>
          </div>
          <div className="text-2xl font-extrabold text-white font-mono">
            {currentLowest !== null ? `₹${currentLowest.toLocaleString('en-IN')}` : 'N/A'}
          </div>
        </div>

        <div className="bg-slate-900/60 rounded-xl p-3 border border-slate-800">
          <div className="flex items-center gap-1.5 text-xs font-medium text-slate-400 mb-1">
            <Target className="w-3.5 h-3.5 text-emerald-400" />
            <span>Target Price</span>
          </div>
          <div className="text-2xl font-extrabold text-emerald-400 font-mono">
            ₹{target.toLocaleString('en-IN')}
          </div>
        </div>

        <div className="bg-slate-900/60 rounded-xl p-3 border border-slate-800">
          <div className="flex items-center gap-1.5 text-xs font-medium text-slate-400 mb-1">
            <TrendingDown className="w-3.5 h-3.5 text-amber-400" />
            <span>Diff from Target</span>
          </div>
          <div className={`text-2xl font-extrabold font-mono ${diff !== null && diff <= 0 ? 'text-emerald-400' : 'text-amber-400'}`}>
            {diff !== null
              ? (diff <= 0 ? `-₹${Math.abs(diff).toLocaleString('en-IN')}` : `+₹${diff.toLocaleString('en-IN')}`)
              : 'N/A'}
          </div>
        </div>

        <div className="bg-slate-900/60 rounded-xl p-3 border border-slate-800">
          <div className="flex items-center gap-1.5 text-xs font-medium text-slate-400 mb-1">
            <Award className="w-3.5 h-3.5 text-yellow-400" />
            <span>Historical Low</span>
          </div>
          <div className="text-2xl font-extrabold text-yellow-400 font-mono">
            {historicalLow !== null ? `₹${historicalLow.toLocaleString('en-IN')}` : 'N/A'}
          </div>
        </div>
      </div>

      {/* Decision Rationale Explanation Box */}
      {product.recommendation_reason && (
        <div className="mt-4 p-3.5 rounded-xl bg-slate-900/80 border border-indigo-500/20 text-xs sm:text-sm text-slate-300 flex items-start gap-2.5">
          <span className="text-base">💡</span>
          <p className="leading-relaxed">
            <strong className="text-indigo-300 font-semibold">Recommendation: </strong>
            {product.recommendation_reason}
          </p>
        </div>
      )}
    </div>
  );
};

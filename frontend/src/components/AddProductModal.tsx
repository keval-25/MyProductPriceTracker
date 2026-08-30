import React, { useState } from 'react';
import { api } from '../api/client';
import { X, Search, Sparkles, CheckCircle2, IndianRupee, Target } from 'lucide-react';

interface Props {
  isOpen: boolean;
  onClose: () => void;
  onProductAdded: () => void;
}

export const AddProductModal: React.FC<Props> = ({ isOpen, onClose, onProductAdded }) => {
  const [step, setStep] = useState<1 | 2>(1);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  
  // Step 2 budget state
  const [targetPrice, setTargetPrice] = useState<string>('');
  const [maxPrice, setMaxPrice] = useState<string>('');

  if (!isOpen) return null;

  const handleReset = () => {
    setStep(1);
    setInput('');
    setTargetPrice('');
    setMaxPrice('');
    setError('');
  };

  const handleIdentify = (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim()) {
      setError('Please enter a product name or paste a product link');
      return;
    }
    setError('');
    setStep(2);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError('');

    try {
      const tVal = targetPrice ? parseFloat(targetPrice) : undefined;
      const mVal = maxPrice ? parseFloat(maxPrice) : undefined;

      await api.quickAddProduct(input.trim(), tVal, mVal);
      onProductAdded();
      handleReset();
      onClose();
    } catch (err: any) {
      setError(err.message || 'Failed to identify and set up price tracking');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/75 backdrop-blur-md animate-fadeIn">
      <div className="glass-card rounded-2xl w-full max-w-md p-6 relative border border-slate-700 shadow-2xl">
        <button
          onClick={() => { handleReset(); onClose(); }}
          className="absolute top-4 right-4 text-slate-400 hover:text-slate-200 p-1.5 rounded-xl hover:bg-slate-800 transition-colors"
        >
          <X className="w-5 h-5" />
        </button>

        <div className="flex items-center gap-3 mb-5">
          <div className="p-3 rounded-2xl bg-indigo-600/20 text-indigo-400 border border-indigo-500/30">
            <Sparkles className="w-6 h-6" />
          </div>
          <div>
            <h3 className="text-lg font-bold text-slate-100">
              {step === 1 ? 'Identify Product' : 'Set Price Budget'}
            </h3>
            <p className="text-xs text-slate-400">
              {step === 1 ? 'Enter product name to discover genuine stores' : `Configure your target buy price for '${input}'`}
            </p>
          </div>
        </div>

        {error && (
          <div className="mb-4 p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs">
            {error}
          </div>
        )}

        {step === 1 ? (
          <form onSubmit={handleIdentify} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-2">
                Product Name or Link
              </label>
              <div className="relative">
                <input
                  type="text"
                  required
                  autoFocus
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  placeholder="e.g. Casio MTP-VT06L-7B or EvoFox Katana X2"
                  className="w-full pl-10 pr-4 py-3 rounded-xl bg-slate-900 border border-slate-800 text-slate-100 text-sm focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
                />
                <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-3.5" />
              </div>
              <p className="text-[11px] text-slate-500 mt-2">
                Enter the product name. Next, you will be prompted for your desired buy target & maximum budget.
              </p>
            </div>

            <div className="pt-3 flex items-center justify-end gap-3 border-t border-slate-800/80">
              <button
                type="button"
                onClick={() => { handleReset(); onClose(); }}
                className="px-4 py-2.5 rounded-xl bg-slate-800 text-slate-400 hover:text-slate-200 text-xs font-semibold"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="px-6 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold shadow-lg shadow-indigo-600/30 inline-flex items-center gap-2 transition-all"
              >
                <span>Identify Product & Next</span>
              </button>
            </div>
          </form>
        ) : (
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="p-3 rounded-xl bg-indigo-950/40 border border-indigo-500/20 flex items-start gap-3">
              <CheckCircle2 className="w-5 h-5 text-indigo-400 mt-0.5 shrink-0" />
              <div className="text-xs">
                <p className="font-semibold text-slate-200">Product Identified:</p>
                <p className="text-indigo-300 font-medium">{input}</p>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1.5 flex items-center gap-1">
                  <Target className="w-3.5 h-3.5 text-emerald-400" />
                  Target Price (₹)
                </label>
                <input
                  type="number"
                  step="any"
                  placeholder="e.g. 1750"
                  value={targetPrice}
                  onChange={(e) => setTargetPrice(e.target.value)}
                  className="w-full px-3 py-2.5 rounded-xl bg-slate-900 border border-slate-800 text-slate-100 text-sm focus:outline-none focus:border-emerald-500"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1.5 flex items-center gap-1">
                  <IndianRupee className="w-3.5 h-3.5 text-amber-400" />
                  Max Budget (₹)
                </label>
                <input
                  type="number"
                  step="any"
                  placeholder="e.g. 2000"
                  value={maxPrice}
                  onChange={(e) => setMaxPrice(e.target.value)}
                  className="w-full px-3 py-2.5 rounded-xl bg-slate-900 border border-slate-800 text-slate-100 text-sm focus:outline-none focus:border-amber-500"
                />
              </div>
            </div>
            <p className="text-[11px] text-slate-500">
              Leave blank to automatically use AI-suggested target thresholds based on market prices.
            </p>

            <div className="pt-3 flex items-center justify-between border-t border-slate-800/80">
              <button
                type="button"
                onClick={() => setStep(1)}
                className="text-xs text-slate-400 hover:text-slate-200 underline"
              >
                ← Back
              </button>
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => { handleReset(); onClose(); }}
                  className="px-4 py-2.5 rounded-xl bg-slate-800 text-slate-400 hover:text-slate-200 text-xs font-semibold"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={loading}
                  className="px-6 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 active:bg-emerald-700 text-white text-xs font-bold shadow-lg shadow-emerald-600/30 inline-flex items-center gap-2 transition-all"
                >
                  <Sparkles className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
                  <span>{loading ? 'Setting up...' : 'Confirm & Track Product'}</span>
                </button>
              </div>
            </div>
          </form>
        )}
      </div>
    </div>
  );
};

import React, { useState } from 'react';
import { api } from '../api/client';
import { Plus, X, PackagePlus, Link as LinkIcon, Search, Sparkles } from 'lucide-react';

interface Props {
  isOpen: boolean;
  onClose: () => void;
  onProductAdded: () => void;
}

export const AddProductModal: React.FC<Props> = ({ isOpen, onClose, onProductAdded }) => {
  const [tab, setTab] = useState<'quick' | 'manual'>('quick');

  // Quick setup state
  const [quickInput, setQuickInput] = useState('');
  const [quickTarget, setQuickTarget] = useState('');
  const [quickMax, setQuickMax] = useState('');

  // Manual setup state
  const [name, setName] = useState('');
  const [brand, setBrand] = useState('');
  const [model, setModel] = useState('');
  const [targetPrice, setTargetPrice] = useState('');
  const [maxPrice, setMaxPrice] = useState('');
  const [imageUrl, setImageUrl] = useState('');
  const [amketteUrl, setAmketteUrl] = useState('');
  const [flipkartUrl, setFlipkartUrl] = useState('');
  const [amazonUrl, setAmazonUrl] = useState('');

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  if (!isOpen) return null;

  const handleQuickAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!quickInput) {
      setError('Please paste a product URL or type a product name');
      return;
    }

    setLoading(true);
    setError('');

    try {
      await api.quickAddProduct(
        quickInput,
        quickTarget ? parseFloat(quickTarget) : undefined,
        quickMax ? parseFloat(quickMax) : undefined
      );
      onProductAdded();
      onClose();
    } catch (err: any) {
      setError(err.message || 'Failed to auto-detect product');
    } finally {
      setLoading(false);
    }
  };

  const handleManualSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name || !targetPrice || !maxPrice) {
      setError('Please fill in required fields (Name, Target Price, Max Price)');
      return;
    }

    setLoading(true);
    setError('');

    try {
      const product = await api.createProduct({
        name,
        brand: brand || null,
        model: model || null,
        target_price: parseFloat(targetPrice),
        max_price: parseFloat(maxPrice),
        image_url: imageUrl || null,
        currency: 'INR',
        active: true,
      });

      const retailers = await api.getRetailers();
      const rMap = new Map(retailers.map(r => [r.name.toLowerCase(), r.id]));

      if (amketteUrl && rMap.has('amkette')) {
        await api.createListing({
          product_id: product.id,
          retailer_id: rMap.get('amkette'),
          url: amketteUrl,
          variant: 'Standard',
          seller: 'Amkette Official',
        });
      }
      if (flipkartUrl && rMap.has('flipkart')) {
        await api.createListing({
          product_id: product.id,
          retailer_id: rMap.get('flipkart'),
          url: flipkartUrl,
          variant: 'Standard',
          seller: 'Flipkart Seller',
        });
      }
      if (amazonUrl && rMap.has('amazon')) {
        await api.createListing({
          product_id: product.id,
          retailer_id: rMap.get('amazon'),
          url: amazonUrl,
          variant: 'Standard',
          seller: 'Amazon Seller',
        });
      }

      onProductAdded();
      onClose();
    } catch (err: any) {
      setError(err.message || 'Failed to add product');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/70 backdrop-blur-sm animate-fadeIn">
      <div className="glass-card rounded-2xl w-full max-w-xl p-6 relative border border-slate-700 shadow-2xl max-h-[90vh] overflow-y-auto">
        <button
          onClick={onClose}
          className="absolute top-4 right-4 text-slate-400 hover:text-slate-200 p-1 rounded-lg hover:bg-slate-800"
        >
          <X className="w-5 h-5" />
        </button>

        <div className="flex items-center gap-3 mb-4">
          <div className="p-2.5 rounded-xl bg-indigo-600/20 text-indigo-400 border border-indigo-500/30">
            <PackagePlus className="w-6 h-6" />
          </div>
          <div>
            <h3 className="text-lg font-bold text-slate-100">Add Product to Monitor</h3>
            <p className="text-xs text-slate-400">Quickly add via Product Link, Product Name, or Store URLs</p>
          </div>
        </div>

        {/* Tab Toggle */}
        <div className="flex bg-slate-900 p-1 rounded-xl mb-4 border border-slate-800">
          <button
            type="button"
            onClick={() => setTab('quick')}
            className={`flex-1 py-1.5 text-xs font-bold rounded-lg transition-all flex items-center justify-center gap-1.5 ${
              tab === 'quick' ? 'bg-indigo-600 text-white shadow-md' : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <Sparkles className="w-3.5 h-3.5" />
            <span>Quick Setup (URL or Name)</span>
          </button>
          <button
            type="button"
            onClick={() => setTab('manual')}
            className={`flex-1 py-1.5 text-xs font-bold rounded-lg transition-all flex items-center justify-center gap-1.5 ${
              tab === 'manual' ? 'bg-indigo-600 text-white shadow-md' : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <span>Detailed Setup</span>
          </button>
        </div>

        {error && (
          <div className="mb-4 p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs">
            {error}
          </div>
        )}

        {tab === 'quick' ? (
          <form onSubmit={handleQuickAdd} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-1.5">
                Product Link or Product Name <span className="text-rose-400">*</span>
              </label>
              <div className="relative">
                <input
                  type="text"
                  required
                  value={quickInput}
                  onChange={(e) => setQuickInput(e.target.value)}
                  placeholder="e.g. https://www.amkette.com/products/... or Redragon K552 Keyboard"
                  className="w-full pl-9 pr-3.5 py-2.5 rounded-xl bg-slate-900 border border-slate-800 text-slate-100 text-xs focus:outline-none focus:border-indigo-500"
                />
                <LinkIcon className="w-4 h-4 text-slate-500 absolute left-3 top-3" />
              </div>
              <p className="text-[11px] text-slate-500 mt-1">
                Paste any product page link (Amkette, Flipkart, Amazon) or enter a search product name.
              </p>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1">
                  Target Price (Optional ₹)
                </label>
                <input
                  type="number"
                  value={quickTarget}
                  onChange={(e) => setQuickTarget(e.target.value)}
                  placeholder="Auto-calculated if blank"
                  className="w-full px-3.5 py-2 rounded-xl bg-slate-900 border border-slate-800 text-slate-100 text-xs font-mono focus:outline-none focus:border-indigo-500"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1">
                  Max Budget (Optional ₹)
                </label>
                <input
                  type="number"
                  value={quickMax}
                  onChange={(e) => setQuickMax(e.target.value)}
                  placeholder="Auto-calculated if blank"
                  className="w-full px-3.5 py-2 rounded-xl bg-slate-900 border border-slate-800 text-slate-100 text-xs font-mono focus:outline-none focus:border-indigo-500"
                />
              </div>
            </div>

            <div className="pt-4 flex items-center justify-end gap-3 border-t border-slate-800">
              <button
                type="button"
                onClick={onClose}
                className="px-4 py-2 rounded-xl bg-slate-800 text-slate-400 hover:text-slate-200 text-xs font-semibold"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={loading}
                className="px-5 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold shadow-lg shadow-indigo-600/25 inline-flex items-center gap-1.5"
              >
                <Sparkles className="w-3.5 h-3.5" />
                <span>{loading ? 'Auto-Detecting...' : 'Auto-Detect & Setup'}</span>
              </button>
            </div>
          </form>
        ) : (
          <form onSubmit={handleManualSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-1">
                Product Title <span className="text-rose-400">*</span>
              </label>
              <input
                type="text"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g. Redragon K552 Mechanical Keyboard"
                className="w-full px-3.5 py-2 rounded-xl bg-slate-900 border border-slate-800 text-slate-100 text-xs focus:outline-none focus:border-indigo-500"
              />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1">Brand</label>
                <input
                  type="text"
                  value={brand}
                  onChange={(e) => setBrand(e.target.value)}
                  placeholder="e.g. Redragon"
                  className="w-full px-3.5 py-2 rounded-xl bg-slate-900 border border-slate-800 text-slate-100 text-xs focus:outline-none focus:border-indigo-500"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1">Model / Variant</label>
                <input
                  type="text"
                  value={model}
                  onChange={(e) => setModel(e.target.value)}
                  placeholder="e.g. K552 RGB"
                  className="w-full px-3.5 py-2 rounded-xl bg-slate-900 border border-slate-800 text-slate-100 text-xs focus:outline-none focus:border-indigo-500"
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1">
                  Target Price (₹) <span className="text-rose-400">*</span>
                </label>
                <input
                  type="number"
                  required
                  value={targetPrice}
                  onChange={(e) => setTargetPrice(e.target.value)}
                  placeholder="e.g. 1800"
                  className="w-full px-3.5 py-2 rounded-xl bg-slate-900 border border-slate-800 text-slate-100 text-xs font-mono focus:outline-none focus:border-indigo-500"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1">
                  Max Budget (₹) <span className="text-rose-400">*</span>
                </label>
                <input
                  type="number"
                  required
                  value={maxPrice}
                  onChange={(e) => setMaxPrice(e.target.value)}
                  placeholder="e.g. 2100"
                  className="w-full px-3.5 py-2 rounded-xl bg-slate-900 border border-slate-800 text-slate-100 text-xs font-mono focus:outline-none focus:border-indigo-500"
                />
              </div>
            </div>

            <div className="space-y-2 pt-2">
              <label className="block text-xs font-bold text-slate-200">Store URLs</label>
              <input
                type="url"
                value={amketteUrl}
                onChange={(e) => setAmketteUrl(e.target.value)}
                placeholder="Amkette URL (https://www.amkette.com/products/...)"
                className="w-full px-3.5 py-2 rounded-xl bg-slate-900 border border-slate-800 text-slate-100 text-xs focus:outline-none focus:border-indigo-500"
              />
              <input
                type="url"
                value={flipkartUrl}
                onChange={(e) => setFlipkartUrl(e.target.value)}
                placeholder="Flipkart URL (https://www.flipkart.com/...)"
                className="w-full px-3.5 py-2 rounded-xl bg-slate-900 border border-slate-800 text-slate-100 text-xs focus:outline-none focus:border-indigo-500"
              />
              <input
                type="url"
                value={amazonUrl}
                onChange={(e) => setAmazonUrl(e.target.value)}
                placeholder="Amazon URL (https://www.amazon.in/dp/...)"
                className="w-full px-3.5 py-2 rounded-xl bg-slate-900 border border-slate-800 text-slate-100 text-xs focus:outline-none focus:border-indigo-500"
              />
            </div>

            <div className="pt-4 flex items-center justify-end gap-3 border-t border-slate-800">
              <button
                type="button"
                onClick={onClose}
                className="px-4 py-2 rounded-xl bg-slate-800 text-slate-400 hover:text-slate-200 text-xs font-semibold"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={loading}
                className="px-5 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold shadow-lg shadow-indigo-600/25"
              >
                {loading ? 'Adding...' : 'Add Product'}
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  );
};

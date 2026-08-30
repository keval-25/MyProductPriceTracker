import React, { useEffect, useState } from 'react';
import { ProductDetail, PriceObservation, SchedulerInfo, NotificationEvent } from './types';
import { api } from './api/client';
import { ProductCard } from './components/ProductCard';
import { RetailerTable } from './components/RetailerTable';
import { PriceChart } from './components/PriceChart';
import { SchedulerCard } from './components/SchedulerCard';
import { AlertHistory } from './components/AlertHistory';
import { SettingsModal } from './components/SettingsModal';
import { AddProductModal } from './components/AddProductModal';
import {
  Keyboard, Settings, Plus, RefreshCw, Shield, Zap, Sparkles
} from 'lucide-react';

export const App: React.FC = () => {
  const [products, setProducts] = useState<ProductDetail[]>([]);
  const [activeProduct, setActiveProduct] = useState<ProductDetail | null>(null);
  const [priceHistory, setPriceHistory] = useState<PriceObservation[]>([]);
  const [timeframe, setTimeframe] = useState('30');
  const [schedulerInfo, setSchedulerInfo] = useState<SchedulerInfo | null>(null);
  const [notifications, setNotifications] = useState<NotificationEvent[]>([]);

  const [isChecking, setIsChecking] = useState(false);
  const [checkLogs, setCheckLogs] = useState<string[]>([]);

  const [isSettingsOpen, setIsSettingsOpen] = useState(false);
  const [isAddProductOpen, setIsAddProductOpen] = useState(false);

  const loadData = async () => {
    try {
      const prods = await api.getProducts();
      setProducts(prods);
      if (prods.length > 0) {
        const currentId = activeProduct ? activeProduct.id : prods[0].id;
        const current = prods.find(p => p.id === currentId) || prods[0];
        setActiveProduct(current);

        const history = await api.getProductPrices(current.id, timeframe);
        setPriceHistory(history);
      }

      const sched = await api.getSchedulerInfo();
      setSchedulerInfo(sched);

      const notifs = await api.getNotifications();
      setNotifications(notifs);
    } catch (err) {
      console.error('Error loading tracker data:', err);
    }
  };

  useEffect(() => {
    loadData();
    const interval = setInterval(loadData, 30000);
    return () => clearInterval(interval);
  }, [timeframe]);

  const handleTimeframeChange = async (days: string) => {
    setTimeframe(days);
    if (activeProduct) {
      const history = await api.getProductPrices(activeProduct.id, days);
      setPriceHistory(history);
    }
  };

  const handleManualCheck = async () => {
    if (isChecking) return;
    setIsChecking(true);
    setCheckLogs([
      'Initiating manual price extraction...',
      'Checking Amazon India adapter...',
      'Checking Flipkart listing adapter...',
      'Checking Amkette Official adapter...',
      'Evaluating price decision thresholds...',
    ]);

    try {
      if (activeProduct) {
        await api.triggerProductCheck(activeProduct.id);
      } else {
        await api.triggerCheckAll();
      }

      setCheckLogs(prev => [
        ...prev,
        'Saving price observations to database...',
        'Checking Telegram alert triggers...',
        'Check completed successfully!'
      ]);

      await loadData();
    } catch (err: any) {
      setCheckLogs(prev => [...prev, `Error: ${err.message}`]);
    } finally {
      setTimeout(() => setIsChecking(false), 800);
    }
  };

  return (
    <div className="min-h-screen pb-12">
      {/* Top Navbar */}
      <header className="sticky top-0 z-40 bg-slate-950/80 backdrop-blur-md border-b border-slate-800">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-3.5 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-xl bg-gradient-to-tr from-indigo-600 to-purple-600 text-white shadow-lg shadow-indigo-500/20">
              <Keyboard className="w-5 h-5" />
            </div>
            <div>
              <h1 className="text-base font-extrabold text-slate-100 flex items-center gap-2">
                <span>Personal Price Tracker</span>
                <span className="text-[10px] uppercase font-mono px-2 py-0.5 rounded-md bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
                  v1.0 Pro
                </span>
              </h1>
              <p className="text-[11px] text-slate-400 hidden sm:block">
                E-Commerce Monitoring & Telegram Alert Engine
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            <button
              onClick={() => setIsAddProductOpen(true)}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-slate-900 hover:bg-slate-800 text-slate-200 border border-slate-800 text-xs font-semibold transition-colors"
            >
              <Plus className="w-4 h-4 text-indigo-400" />
              <span className="hidden sm:inline">Add Product</span>
            </button>

            <button
              onClick={() => setIsSettingsOpen(true)}
              className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl bg-indigo-600/10 hover:bg-indigo-600/20 text-indigo-300 border border-indigo-500/30 text-xs font-semibold transition-colors"
            >
              <Settings className="w-4 h-4" />
              <span>Telegram Settings</span>
            </button>
          </div>
        </div>
      </header>

      {/* Main Container */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-6 space-y-6">
        {/* Multi-Product Tab Selector */}
        {products.length > 1 && (
          <div className="flex items-center gap-2 overflow-x-auto pb-1">
            {products.map((p) => (
              <button
                key={p.id}
                onClick={() => {
                  setActiveProduct(p);
                  api.getProductPrices(p.id, timeframe).then(setPriceHistory);
                }}
                className={`px-4 py-2 rounded-xl text-xs font-bold transition-all whitespace-nowrap ${
                  activeProduct?.id === p.id
                    ? 'bg-indigo-600 text-white shadow-lg shadow-indigo-600/25'
                    : 'glass-card text-slate-400 hover:text-slate-200'
                }`}
              >
                {p.name}
              </button>
            ))}
          </div>
        )}

        {/* Product Overview Card */}
        {activeProduct ? (
          <ProductCard
            product={activeProduct}
            onCheckNow={handleManualCheck}
            isChecking={isChecking}
          />
        ) : (
          <div className="glass-card rounded-2xl p-8 text-center text-slate-400">
            Loading tracked product data...
          </div>
        )}

        {/* Store Comparison Table */}
        {activeProduct && (
          <RetailerTable
            listings={activeProduct.listings}
            targetPrice={activeProduct.target_price}
            maxPrice={activeProduct.max_price}
          />
        )}

        {/* Grid: Price Chart + Scheduler & Logs */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2">
            <PriceChart
              observations={priceHistory}
              targetPrice={activeProduct?.target_price || 1750}
              maxPrice={activeProduct?.max_price || 2000}
              onTimeframeChange={handleTimeframeChange}
              activeTimeframe={timeframe}
            />
          </div>

          <div className="space-y-6">
            <SchedulerCard
              schedulerInfo={schedulerInfo}
              onCheckNow={handleManualCheck}
              isChecking={isChecking}
              checkLogs={checkLogs}
            />

            <AlertHistory notifications={notifications} />
          </div>
        </div>
      </main>

      {/* Modals */}
      <SettingsModal
        isOpen={isSettingsOpen}
        onClose={() => setIsSettingsOpen(false)}
      />

      <AddProductModal
        isOpen={isAddProductOpen}
        onClose={() => setIsAddProductOpen(false)}
        onProductAdded={loadData}
      />
    </div>
  );
};

export default App;

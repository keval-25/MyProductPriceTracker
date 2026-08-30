import React from 'react';
import { ProductListing } from '../types';
import { StatusBadge } from './StatusBadge';
import { ExternalLink, ShieldCheck, Store, Clock } from 'lucide-react';

interface Props {
  listings: ProductListing[];
  targetPrice: number;
  maxPrice: number;
}

export const RetailerTable: React.FC<Props> = ({ listings, targetPrice, maxPrice }) => {
  return (
    <div className="glass-card rounded-2xl p-6 border border-slate-800">
      <div className="flex items-center justify-between mb-4">
        <div>
          <h3 className="text-lg font-bold text-slate-100 flex items-center gap-2">
            <Store className="w-5 h-5 text-indigo-400" />
            <span>Retailer Price Comparison</span>
          </h3>
          <p className="text-xs text-slate-400">
            Real-time price feed and stock status across supported Indian e-commerce stores
          </p>
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left border-collapse">
          <thead>
            <tr className="border-b border-slate-800 text-xs font-semibold text-slate-400 uppercase tracking-wider bg-slate-900/40">
              <th className="py-3 px-4 rounded-l-xl">Retailer</th>
              <th className="py-3 px-4">Price</th>
              <th className="py-3 px-4">Seller</th>
              <th className="py-3 px-4">Availability</th>
              <th className="py-3 px-4">Status</th>
              <th className="py-3 px-4">Last Checked</th>
              <th className="py-3 px-4 text-right rounded-r-xl">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/60 text-sm">
            {listings.map((listing) => {
              const obs = listing.latest_observation;
              const price = obs?.price;
              const status = obs?.status || 'UNAVAILABLE';
              const checkedAt = obs?.checked_at
                ? new Date(obs.checked_at).toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' })
                : 'Never';

              // Listing store status
              let storeStatus: any = 'UNAVAILABLE';
              if (status === 'SUCCESS' && price) {
                if (price <= targetPrice) storeStatus = 'BUY_NOW';
                else if (price <= 1800) storeStatus = 'GOOD_PRICE';
                else if (price <= 1900) storeStatus = 'NEAR_TARGET';
                else if (price <= maxPrice) storeStatus = 'WAIT';
                else storeStatus = 'ABOVE_BUDGET';
              } else if (status === 'UNAVAILABLE') {
                storeStatus = 'UNAVAILABLE';
              } else {
                storeStatus = 'FETCH_FAILED';
              }

              const validPrices = listings
                .map(l => l.latest_observation?.price)
                .filter((p): p is number => p !== null && p !== undefined);
              const isLowest = price !== null && price !== undefined && validPrices.length > 0 && Math.min(...validPrices) === price;

              return (
                <tr key={listing.id} className={`hover:bg-slate-850/50 transition-colors ${isLowest ? 'bg-indigo-950/20' : ''}`}>
                  <td className="py-4 px-4 font-medium text-slate-200">
                    <div className="flex items-center gap-2">
                      <span className="font-bold">{listing.retailer.name}</span>
                      {listing.retailer.trust_level === 'OFFICIAL' && (
                        <span className="inline-flex items-center gap-1 text-[10px] bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 px-1.5 py-0.5 rounded font-semibold">
                          <ShieldCheck className="w-3 h-3 text-emerald-400" />
                          Official
                        </span>
                      )}
                      {isLowest && (
                        <span className="text-[10px] bg-indigo-500/20 text-indigo-300 border border-indigo-500/30 px-1.5 py-0.5 rounded font-bold">
                          Lowest
                        </span>
                      )}
                    </div>
                  </td>

                  <td className="py-4 px-4 font-mono font-bold">
                    {price !== null && price !== undefined && status === 'SUCCESS' ? (
                      <div className="flex items-baseline gap-2">
                        <span className={`text-base ${isLowest ? 'text-emerald-400 font-extrabold' : 'text-slate-100'}`}>
                          ₹{price.toLocaleString('en-IN')}
                        </span>
                        {obs?.mrp && obs.mrp > price && (
                          <span className="text-xs text-slate-500 line-through">
                            ₹{obs.mrp.toLocaleString('en-IN')}
                          </span>
                        )}
                      </div>
                    ) : (
                      <span className="text-xs text-slate-400 italic">
                        {status === 'UNAVAILABLE' ? 'UNAVAILABLE' : 'FETCH_FAILED'}
                      </span>
                    )}
                  </td>

                  <td className="py-4 px-4 text-slate-300 text-xs font-medium">
                    {obs?.seller || listing.seller || '—'}
                  </td>

                  <td className="py-4 px-4 text-xs font-semibold">
                    {obs?.availability ? (
                      <span className="text-emerald-400 inline-flex items-center gap-1">
                        <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-ping" />
                        Available
                      </span>
                    ) : (
                      <span className="text-rose-400 inline-flex items-center gap-1">
                        <span className="w-1.5 h-1.5 rounded-full bg-rose-500" />
                        Out of Stock
                      </span>
                    )}
                  </td>

                  <td className="py-4 px-4">
                    <StatusBadge status={storeStatus} size="sm" />
                  </td>

                  <td className="py-4 px-4 text-xs text-slate-400 font-mono">
                    <div className="flex items-center gap-1">
                      <Clock className="w-3 h-3 text-slate-500" />
                      <span>{checkedAt}</span>
                    </div>
                  </td>

                  <td className="py-4 px-4 text-right">
                    <a
                      href={listing.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-indigo-600 hover:text-white text-xs font-semibold text-slate-200 transition-colors border border-slate-700"
                    >
                      <span>Open Store</span>
                      <ExternalLink className="w-3 h-3" />
                    </a>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
};

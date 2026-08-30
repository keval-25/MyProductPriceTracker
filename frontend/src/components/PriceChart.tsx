import React, { useState } from 'react';
import { PriceObservation } from '../types';
import {
  ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip,
  ReferenceLine, CartesianGrid
} from 'recharts';
import { LineChart as ChartIcon, Calendar } from 'lucide-react';

interface Props {
  observations: PriceObservation[];
  targetPrice: number;
  maxPrice: number;
  onTimeframeChange: (days: string) => void;
  activeTimeframe: string;
}

export const PriceChart: React.FC<Props> = ({
  observations, targetPrice, maxPrice, onTimeframeChange, activeTimeframe
}) => {
  const chartData = observations.map((obs) => ({
    date: new Date(obs.checked_at).toLocaleDateString('en-IN', { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' }),
    price: obs.price,
    mrp: obs.mrp,
    rawDate: obs.checked_at,
  })).filter(d => d.price !== null && d.price > 0);

  const timeframes = [
    { label: '7 Days', value: '7' },
    { label: '30 Days', value: '30' },
    { label: '90 Days', value: '90' },
    { label: 'All Time', value: 'all' },
  ];

  return (
    <div className="glass-card rounded-2xl p-6 border border-slate-800">
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 mb-6">
        <div>
          <h3 className="text-lg font-bold text-slate-100 flex items-center gap-2">
            <ChartIcon className="w-5 h-5 text-indigo-400" />
            <span>Price Trend History</span>
          </h3>
          <p className="text-xs text-slate-400">
            Historical price observations and target threshold markers
          </p>
        </div>

        {/* Timeframe selector */}
        <div className="flex items-center gap-1 bg-slate-900 p-1 rounded-xl border border-slate-800">
          {timeframes.map((tf) => (
            <button
              key={tf.value}
              onClick={() => onTimeframeChange(tf.value)}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                activeTimeframe === tf.value
                  ? 'bg-indigo-600 text-white shadow-md'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
              }`}
            >
              {tf.label}
            </button>
          ))}
        </div>
      </div>

      <div className="h-72 w-full pt-2">
        {chartData.length === 0 ? (
          <div className="h-full flex items-center justify-center text-slate-500 text-sm">
            No price history data points found for this timeframe.
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={chartData} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis
                dataKey="date"
                stroke="#64748b"
                tick={{ fontSize: 11 }}
                tickLine={false}
              />
              <YAxis
                stroke="#64748b"
                domain={['auto', 'auto']}
                tick={{ fontSize: 11 }}
                tickFormatter={(val) => `₹${val}`}
                tickLine={false}
              />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#0f172a',
                  borderColor: '#334155',
                  borderRadius: '12px',
                  boxShadow: '0 10px 25px -5px rgba(0, 0, 0, 0.5)',
                  color: '#f8fafc',
                }}
                formatter={(val: any) => [`₹${val?.toLocaleString('en-IN')}`, 'Observed Price']}
              />
              {/* Reference Target Price Line */}
              <ReferenceLine
                y={targetPrice}
                stroke="#10b981"
                strokeDasharray="4 4"
                label={{
                  value: `Target: ₹${targetPrice}`,
                  fill: '#10b981',
                  position: 'right',
                  fontSize: 11,
                  fontWeight: 'bold',
                }}
              />
              {/* Reference Max Budget Line */}
              <ReferenceLine
                y={maxPrice}
                stroke="#f43f5e"
                strokeDasharray="4 4"
                label={{
                  value: `Max: ₹${maxPrice}`,
                  fill: '#f43f5e',
                  position: 'right',
                  fontSize: 11,
                }}
              />
              <Line
                type="monotone"
                dataKey="price"
                stroke="#6366f1"
                strokeWidth={3}
                dot={{ r: 4, fill: '#6366f1', strokeWidth: 2, stroke: '#ffffff' }}
                activeDot={{ r: 7, fill: '#10b981' }}
              />
            </LineChart>
          </ResponsiveContainer>
        )}
      </div>
    </div>
  );
};

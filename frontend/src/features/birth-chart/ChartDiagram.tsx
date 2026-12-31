/**
 * Interactive SVG Chart Diagram component.
 * Supports toggling between South Indian and North Indian diagram layouts.
 */
import React, { useState } from 'react';
import { SouthIndianChart } from '../../components/chart/SouthIndianChart.tsx';
import { NorthIndianChart } from '../../components/chart/NorthIndianChart.tsx';

// TODO: Support style selection and clickable house / planet nodes

export const ChartDiagram: React.FC = () => {
  const [chartStyle, setChartStyle] = useState<'south' | 'north'>('north');

  return (
    <div className="p-6 bg-slate-900 rounded-2xl border border-slate-800">
      <div className="flex justify-between items-center mb-4">
        <h3 className="text-lg font-semibold text-white">Rashi Chakra (D1)</h3>
        <div className="flex space-x-2 text-xs">
          <button
            onClick={() => setChartStyle('north')}
            className={`px-3 py-1 rounded ${chartStyle === 'north' ? 'bg-indigo-600 text-white' : 'bg-slate-800 text-slate-400'}`}
          >
            North Indian
          </button>
          <button
            onClick={() => setChartStyle('south')}
            className={`px-3 py-1 rounded ${chartStyle === 'south' ? 'bg-indigo-600 text-white' : 'bg-slate-800 text-slate-400'}`}
          >
            South Indian
          </button>
        </div>
      </div>
      {chartStyle === 'north' ? (
        <NorthIndianChart houses={[]} planets={{}} selectedHouse={null} />
      ) : (
        <SouthIndianChart houses={[]} planets={{}} selectedHouse={null} />
      )}
    </div>
  );
};

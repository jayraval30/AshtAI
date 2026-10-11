/**
 * Birth Chart view page component.
 * Integrates birth form input, chart diagram rendering, and interactive planetary details.
 */
import React from 'react';
import { ChartDiagram } from './ChartDiagram.tsx';
import { PlanetDetail } from './PlanetDetail.tsx';
import { HouseDetail } from './HouseDetail.tsx';

// TODO: Connect with chartsApi.calculate and profile selection

export const BirthChartPage: React.FC = () => {
  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-bold text-white">Vedic Birth Chart (Kundali)</h1>
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2">
          <ChartDiagram />
        </div>
        <div className="space-y-4">
          <PlanetDetail />
          <HouseDetail />
        </div>
      </div>
    </div>
  );
};

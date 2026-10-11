/**
 * TypeScript types for Vedic chart calculations, planets, and houses.
 */

export interface PlanetPosition {
  name: string;
  sign: string;
  degree: number;
  speed: number;
  isRetrograde: boolean;
  nakshatra?: string;
  pada?: number;
}

export interface HouseCusp {
  house: number;
  sign: string;
  degree: number;
}

export interface ChartSnapshot {
  id: string;
  profileId: string;
  engineVersion: string;
  chartData: {
    planets: Record<string, PlanetPosition>;
    houses: HouseCusp[];
    ascendant: { sign: string; degree: number };
  };
  createdAt: string;
}

/**
 * TypeScript types for timeline events and dasha periods.
 */

export interface DashaPeriod {
  level: number;
  planet: string;
  startDate: string;
  endDate: string;
}

export interface TimelineEntry {
  id: string;
  profileId: string;
  entryDate: string;
  eventType: string;
  interpretation: string;
  ruleIds: string[];
  createdAt: string;
}

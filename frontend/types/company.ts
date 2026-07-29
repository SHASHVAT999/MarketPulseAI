export interface CompanyResponse {
  id: number;
  ticker: string;
  name: string;
  sector_id: number | null;
  country: string | null;
  exchange: string | null;
  market_cap: number | null;
  aliases: string[] | null;
  created_at: string;
  updated_at: string;
}

export interface DriverItem {
  description: string;
  impact: string;
  source_event_id: number;
  source_event_title: string;
}

export interface CompanyEvent {
  event_id: number;
  title: string;
  source: string;
  published_at: string | null;
  market_outlook: string | null;
  confidence: number | null;
  impact_direction: string;
  biggest_takeaway: string | null;
}

export interface CompanyIntelligence {
  company: CompanyResponse;
  active_events: CompanyEvent[];
  positive_drivers: DriverItem[];
  negative_drivers: DriverItem[];
  overall_assessment: string;
  confidence: number;
  affected_sectors: string[];
  things_to_watch: string[];
  latest_update: string | null;
  event_count: number;
}

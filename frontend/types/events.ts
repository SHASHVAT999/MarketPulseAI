export interface Event {
  id: number;
  uuid: string;
  title: string;
  summary: string | null;
  content: string | null;
  link: string | null;
  source: string;
  country: string | null;
  category: string | null;
  published_at: string | null;
  fetched_at: string;
  event_type: string | null;
  event_hash: string;
  created_at: string;
  updated_at: string;
}

export interface IntelligenceEntity {
  entity_id: number;
  confidence: number;
}

export interface IntelligenceTopic {
  topic_id: number;
  confidence: number;
}

export interface IntelligenceSector {
  sector_id: number;
  confidence: number;
}

export interface IntelligenceCompany {
  company_id: number;
  confidence: number;
}

export interface EventIntelligence {
  event_id: number;
  entities: IntelligenceEntity[];
  topics: IntelligenceTopic[];
  sectors: IntelligenceSector[];
  companies: IntelligenceCompany[];
}

export interface ReasoningEffect {
  description?: string;
  impact?: string;
  [key: string]: unknown;
}

export interface ReasoningAnalogue {
  event?: string;
  date?: string;
  outcome?: string;
  similarity?: string | number;
  [key: string]: unknown;
}

export interface ReasoningRiskOpportunity {
  title?: string;
  description?: string;
  [key: string]: unknown;
}

export interface EventReasoning {
  id: number;
  event_id: number;
  summary: string | null;
  market_interpretation: string | null;
  market_outlook: string | null;
  time_horizon: string | null;
  confidence: number | null;
  priority: string | null;
  biggest_takeaway: string | null;
  things_to_watch: string[] | null;
  affected_sectors: string[] | null;
  positive_companies: string[] | null;
  negative_companies: string[] | null;
  neutral_companies: string[] | null;
  second_order_effects: ReasoningEffect[] | null;
  historical_analogues: ReasoningAnalogue[] | null;
  risks: ReasoningRiskOpportunity[] | null;
  opportunities: ReasoningRiskOpportunity[] | null;
  alternative_scenarios: Record<string, unknown> | null;
  uncertainties: string[] | null;
  confidence_adjustment: number | null;
  reasoning_text: string | null;
  payload: Record<string, unknown> | null;
  created_at: string;
}

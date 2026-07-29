export type Priority = "HIGH" | "MEDIUM" | "LOW";

export interface ActivityItem {
  id: string;
  text: string;
  href: string;
}

export interface ActivitySummary {
  majorEvents: number;
  holdingsAffected: number;
  predictionsConfirmed: number;
  highImpactEvents: number;
}

export interface AttentionEvent {
  id: string;
  title: string;
  priority: Priority;
  confidenceScore: number; // 0-100
  publishedAt: string; // ISO date string or relative "24 min ago"
  affectedCompanies: string[];
  href: string;
}

export interface MarketSnapshot {
  overnight: string[];
  today: string[];
}

export type CompanyStatusGroup = "Needs Attention" | "Recent Updates" | "No Major Changes";

export interface FollowedCompany {
  id: string;
  name: string;
  ticker: string;
  statusGroup: CompanyStatusGroup;
  href: string;
}

export interface MarketIntelEvent {
  id: string;
  title: string;
  summary: string;
  href: string;
}

export interface TodayEvent {
  id: string;
  time: string; // e.g., "10:00"
  title: string;
  importance: Priority;
}

export interface HomeData {
  activities: ActivityItem[];
  activitySummary: ActivitySummary;
  biggestStory: AttentionEvent;
  attentionEvents: AttentionEvent[];
  marketSnapshot: MarketSnapshot;
  myMarket: FollowedCompany[];
  marketIntel: MarketIntelEvent[];
  todayEvents: TodayEvent[];
}

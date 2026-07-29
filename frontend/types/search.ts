export interface SearchResult {
  id: string;
  type: "company" | "event" | "sector" | "topic";
  title: string;
  subtitle?: string;
  score: number;
  url: string;
}

export interface SearchResponse {
  query: string;
  total: number;
  results: SearchResult[];
}

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const detail = await res.text();
    throw new Error(detail || `Request failed: ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export interface TeamInfo {
  id?: number | null;
  name: string;
  short_name?: string | null;
  tla?: string | null;
  crest?: string | null;
}

export interface Match {
  id: number;
  provider?: "football_data" | "api_football";
  competition?: string | null;
  competition_code?: string | null;
  season?: string | null;
  utc_date?: string | null;
  status?: string | null;
  matchday?: number | null;
  stage?: string | null;
  home_team?: TeamInfo | null;
  away_team?: TeamInfo | null;
  score?: {
    winner?: string | null;
    full_time?: Record<string, number | null> | null;
  } | null;
}

export interface MatchListResponse {
  count: number;
  matches: Match[];
  source: "api" | "cache" | "mock";
  provider?: "football_data" | "api_football";
}

export interface Factor {
  name: string;
  value: number;
  impact: "positive" | "negative" | "neutral";
  description: string;
}

export interface NewsItem {
  title: string;
  source: string;
  published_at?: string | null;
  url?: string | null;
  category: "confirmed" | "doubtful" | "fake";
  category_label: string;
  confidence: number;
  reason?: string | null;
}

export interface InjuryItem {
  player: string;
  type: string;
  severity: string;
  expected_return?: string | null;
  impact_score: number;
}

export interface ImportanceFactor {
  name: string;
  weight: number;
  description: string;
}

export interface CoachProfile {
  name: string;
  style: string;
  tactical_flexibility: number;
  big_match_rating: number;
  home_rating: number;
  away_rating: number;
}

export interface ConditionsAnalysis {
  weather?: { temperature?: number | null; condition?: string | null } | null;
  attendance?: number | null;
  travel_distance?: number | null;
  referee?: string | null;
  notes: string[];
}

export interface AnalysisResult {
  match_id: number;
  home_team: string;
  away_team: string;
  competition?: string | null;
  summary: string;
  home_win_probability: number;
  draw_probability: number;
  away_win_probability: number;
  predicted_score: string;
  confidence: number;
  level: "high" | "medium" | "low";
  factors: Factor[];
  news: NewsItem[];
  injuries: InjuryItem[];
  importance: ImportanceFactor[];
  coaches: CoachProfile[];
  conditions?: ConditionsAnalysis | null;
  positive_factors: string[];
  negative_factors: string[];
  reason: string;
}

export const api = {
  getMatches: (params?: Record<string, string>) =>
    request<MatchListResponse>(
      `/api/matches?${new URLSearchParams(params || {}).toString()}`
    ),
  getAnalysis: (matchId: number, force = false) =>
    request<AnalysisResult>(`/api/analysis/${matchId}?force=${force}`),
  getStandings: (code: string) =>
    request<any[]>(`/api/standings/${code}`),
  getTeamMatches: (teamId: number, limit = 10) =>
    request<any[]>(`/api/teams/${teamId}/matches?limit=${limit}`),
};


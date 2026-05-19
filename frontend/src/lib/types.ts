export interface Lead {
  id: string;
  hn_id: number;
  hn_url: string | null;
  author: string | null;
  description: string | null;
  original_text: string;
  stack: string[];
  budget_text: string | null;
  budget_min: number | null;
  budget_max: number | null;
  remote: boolean | null;
  lead_type: string | null;
  timeline: string | null;
  contact: string | null;
  posted_at: string | null;
  extracted_at: string;
  // user-specific
  score: number | null;
  score_reasoning: string | null;
  feedback: "up" | "down" | null;
  contacted: boolean;
  feedback_notes: string | null;
}

export interface Stats {
  total_leads: number;
  leads_scored_for_you: number;
  high_quality_leads: number;
  thumbs_up: number;
  thumbs_down: number;
  contacted: number;
  digests_sent: number;
}

export interface UserPreferences {
  preferred_stack: string[];
  preferred_types: string[];
  min_budget: number | null;
  max_budget: number | null;
  remote_only: boolean;
  timezone: string;
  digest_time: string;
  digest_enabled: boolean;
}

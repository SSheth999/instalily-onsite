/**
 * TypeScript type definitions
 */

export interface Contractor {
  id: string;
  gaf_id: string;
  name: string;
  city?: string;
  state?: string;
  phone?: string;
  website?: string;
  rating?: number;
  review_count?: number;
  lead_tier?: string;
  lead_score?: number;
  overall_score?: number;
  is_master_elite?: boolean;
  is_presidents_club?: boolean;
  years_in_business?: number;
  certifications?: string[];
}

export interface EvaluationScore {
  overall_score: number;
  score_category: string;
  business_health_score: number;
  market_position_score: number;
  growth_potential_score: number;
  engagement_readiness_score: number;
  financial_stability_score: number;
  product_fit_score: number;
  score_breakdown: {
    business_health: any;
    market_position: any;
    growth_potential: any;
    engagement_readiness: any;
    financial_stability: any;
    product_fit: any;
  };
  rationale: string;
  evaluated_at: string;
}

export interface Insight {
  summary?: {
    summary: string;
    key_strengths: string[];
    business_model: string;
    customer_base: string;
  };
  talking_points?: {
    points: TalkingPoint[];
  };
  opportunities?: any[];
}

export interface TalkingPoint {
  category: string;
  point: string;
  rationale: string;
  confidence: 'high' | 'medium' | 'low';
}

export interface MarketSummary {
  id: string;
  state: string;
  city: string;
  contractor_count: number;
  total_reviews: number;
  avg_rating?: number;
  market_opportunity_score?: number;
  platinum_leads: number;
  gold_leads: number;
  silver_leads: number;
  bronze_leads: number;
}


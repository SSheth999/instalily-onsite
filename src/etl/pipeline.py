"""
Roofing Distributor Sales Intelligence ETL Pipeline - Supabase Edition
=======================================================================
Transforms GAF contractor data into actionable sales insights,
loads into Supabase PostgreSQL with proper schema design.

Tables:
1. contractors - Core contractor profiles
2. contractor_certifications - Normalized certifications (many-to-many)
3. contractor_reviews - Individual reviews with sentiment
4. sales_priorities - Lead scores and recommendations
5. market_summaries - Geographic aggregations
6. sales_recommendations - Actionable items per contractor
"""

import json
import re
import os
from datetime import datetime, timedelta
from typing import Optional, List, Dict
from supabase import create_client, Client
from dotenv import load_dotenv

load_dotenv()

# ============================================================================
# SUPABASE CONNECTION
# ============================================================================

def get_supabase_client() -> Client:
    """Initialize Supabase client from environment variables."""
    url = os.environ.get("SUPABASE_URL")
    key = os.environ.get("SUPABASE_KEY")  # Use service key for ETL
    
    if not url or not key:
        raise ValueError("Missing SUPABASE_URL or SUPABASE_KEY in .env file")
    
    return create_client(url, key)

# ============================================================================
# SCHEMA DEFINITIONS (Run these in Supabase SQL Editor)
# ============================================================================

SCHEMA_SQL = """
-- ============================================================================
-- SALES INTELLIGENCE SCHEMA FOR ROOFING DISTRIBUTOR
-- ============================================================================

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ============================================================================
-- CORE TABLES
-- ============================================================================

-- Contractors Master Table
CREATE TABLE IF NOT EXISTS contractors (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    gaf_id VARCHAR(20) UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    
    -- Contact
    phone VARCHAR(20),
    website VARCHAR(500),
    profile_url VARCHAR(500),
    
    -- Location
    full_address VARCHAR(500),
    city VARCHAR(100),
    state VARCHAR(10),
    zip_code VARCHAR(10),
    
    -- Metrics
    rating DECIMAL(2,1),
    review_count INTEGER DEFAULT 0,
    recent_review_count_90d INTEGER DEFAULT 0,
    
    -- Dates
    latest_review_date DATE,
    oldest_review_date DATE,
    
    -- Business Intelligence
    years_in_business INTEGER,
    about_text TEXT,
    has_website BOOLEAN DEFAULT FALSE,
    
    -- Certification Flags (denormalized for query performance)
    is_master_elite BOOLEAN DEFAULT FALSE,
    is_presidents_club BOOLEAN DEFAULT FALSE,
    is_fortified BOOLEAN DEFAULT FALSE,
    certification_count INTEGER DEFAULT 0,
    
    -- Business Signals (detected from text analysis)
    signal_expansion BOOLEAN DEFAULT FALSE,
    signal_quality_focus BOOLEAN DEFAULT FALSE,
    signal_volume_player BOOLEAN DEFAULT FALSE,
    signal_relationship_driven BOOLEAN DEFAULT FALSE,
    signal_price_sensitive BOOLEAN DEFAULT FALSE,
    
    -- Metadata
    scraped_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Certifications (normalized)
CREATE TABLE IF NOT EXISTS certifications (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(100) UNIQUE NOT NULL,
    category VARCHAR(50),  -- 'elite', 'award', 'specialty'
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Contractor-Certification Junction
CREATE TABLE IF NOT EXISTS contractor_certifications (
    contractor_id UUID REFERENCES contractors(id) ON DELETE CASCADE,
    certification_id UUID REFERENCES certifications(id) ON DELETE CASCADE,
    PRIMARY KEY (contractor_id, certification_id)
);

-- Reviews with Sentiment
CREATE TABLE IF NOT EXISTS contractor_reviews (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    contractor_id UUID REFERENCES contractors(id) ON DELETE CASCADE,
    
    review_text TEXT,
    author VARCHAR(50),
    review_date DATE,
    
    -- Sentiment Analysis
    sentiment VARCHAR(20),  -- very_positive, positive, neutral, negative, very_negative
    sentiment_score INTEGER,
    
    -- Themes (stored as array for flexibility)
    themes TEXT[],
    
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================================
-- SALES INTELLIGENCE TABLES
-- ============================================================================

-- Lead Scoring & Priorities
CREATE TABLE IF NOT EXISTS sales_priorities (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    contractor_id UUID REFERENCES contractors(id) ON DELETE CASCADE UNIQUE,
    
    -- Scores
    lead_score INTEGER NOT NULL,
    lead_tier VARCHAR(20) NOT NULL,  -- Platinum, Gold, Silver, Bronze
    rank INTEGER,
    
    -- Score Breakdown
    volume_score INTEGER,
    rating_score INTEGER,
    activity_score INTEGER,
    certification_score INTEGER,
    digital_score INTEGER,
    maturity_score INTEGER,
    
    -- Quick Access Fields (denormalized)
    contractor_name VARCHAR(255),
    city VARCHAR(100),
    state VARCHAR(10),
    phone VARCHAR(20),
    
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Sales Recommendations
CREATE TABLE IF NOT EXISTS sales_recommendations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    contractor_id UUID REFERENCES contractors(id) ON DELETE CASCADE,
    priority_id UUID REFERENCES sales_priorities(id) ON DELETE CASCADE,
    
    recommendation_type VARCHAR(50),  -- KEY_ACCOUNT, RELATIONSHIP, GROWTH, UPSELL, VALUE_ADD
    priority_level VARCHAR(20),       -- HIGH, MEDIUM, LOW
    action_text TEXT NOT NULL,
    rationale TEXT,
    
    -- Status Tracking
    status VARCHAR(20) DEFAULT 'pending',  -- pending, in_progress, completed, dismissed
    assigned_to UUID,  -- FK to auth.users if needed
    completed_at TIMESTAMPTZ,
    
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Market Summaries (by geography)
CREATE TABLE IF NOT EXISTS market_summaries (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    
    state VARCHAR(10) NOT NULL,
    city VARCHAR(100) NOT NULL,
    
    -- Counts
    contractor_count INTEGER,
    total_reviews INTEGER,
    
    -- Averages
    avg_rating DECIMAL(2,1),
    avg_reviews_per_contractor DECIMAL(6,1),
    
    -- Certification Counts
    master_elite_count INTEGER,
    presidents_club_count INTEGER,
    
    -- Lead Distribution
    platinum_leads INTEGER,
    gold_leads INTEGER,
    silver_leads INTEGER,
    bronze_leads INTEGER,
    
    -- Opportunity Score
    market_opportunity_score DECIMAL(6,1),
    
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(state, city)
);

-- ============================================================================
-- AI INSIGHTS TABLES
-- ============================================================================

-- AI Insights Storage
CREATE TABLE IF NOT EXISTS ai_insights (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    contractor_id UUID REFERENCES contractors(id) ON DELETE CASCADE,
    market_id UUID REFERENCES market_summaries(id) ON DELETE CASCADE,
    
    insight_type VARCHAR(50) NOT NULL,  -- summary, talking_points, market_analysis, opportunities
    content JSONB NOT NULL,
    
    generated_at TIMESTAMPTZ DEFAULT NOW(),
    model_used VARCHAR(100),
    version INTEGER DEFAULT 1,
    
    CHECK ((contractor_id IS NOT NULL) OR (market_id IS NOT NULL))
);

-- Contractor Evaluation Scores
CREATE TABLE IF NOT EXISTS contractor_evaluation_scores (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    contractor_id UUID REFERENCES contractors(id) ON DELETE CASCADE UNIQUE,
    
    -- Overall Score
    overall_score DECIMAL(5,2) NOT NULL,  -- 0-100
    
    -- Component Scores (0-100 each)
    business_health_score DECIMAL(5,2),
    market_position_score DECIMAL(5,2),
    growth_potential_score DECIMAL(5,2),
    engagement_readiness_score DECIMAL(5,2),
    financial_stability_score DECIMAL(5,2),
    product_fit_score DECIMAL(5,2),
    
    -- Detailed Breakdown
    score_breakdown JSONB,
    
    evaluated_at TIMESTAMPTZ DEFAULT NOW(),
    evaluation_version INTEGER DEFAULT 1
);

-- Contractor Search Index (Full-text search)
CREATE TABLE IF NOT EXISTS contractor_search_index (
    contractor_id UUID PRIMARY KEY REFERENCES contractors(id) ON DELETE CASCADE,
    searchable_text TSVECTOR,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================================
-- INDEXES FOR PERFORMANCE
-- ============================================================================

CREATE INDEX IF NOT EXISTS idx_contractors_state ON contractors(state);
CREATE INDEX IF NOT EXISTS idx_contractors_city ON contractors(city);
CREATE INDEX IF NOT EXISTS idx_contractors_rating ON contractors(rating DESC);
CREATE INDEX IF NOT EXISTS idx_contractors_review_count ON contractors(review_count DESC);
CREATE INDEX IF NOT EXISTS idx_contractors_master_elite ON contractors(is_master_elite) WHERE is_master_elite = TRUE;

CREATE INDEX IF NOT EXISTS idx_reviews_contractor ON contractor_reviews(contractor_id);
CREATE INDEX IF NOT EXISTS idx_reviews_sentiment ON contractor_reviews(sentiment);
CREATE INDEX IF NOT EXISTS idx_reviews_date ON contractor_reviews(review_date DESC);

CREATE INDEX IF NOT EXISTS idx_priorities_tier ON sales_priorities(lead_tier);
CREATE INDEX IF NOT EXISTS idx_priorities_score ON sales_priorities(lead_score DESC);
CREATE INDEX IF NOT EXISTS idx_priorities_rank ON sales_priorities(rank);

CREATE INDEX IF NOT EXISTS idx_recommendations_contractor ON sales_recommendations(contractor_id);
CREATE INDEX IF NOT EXISTS idx_recommendations_status ON sales_recommendations(status);
CREATE INDEX IF NOT EXISTS idx_recommendations_type ON sales_recommendations(recommendation_type);

CREATE INDEX IF NOT EXISTS idx_market_state ON market_summaries(state);
CREATE INDEX IF NOT EXISTS idx_market_opportunity ON market_summaries(market_opportunity_score DESC);

-- AI Insights Indexes
CREATE INDEX IF NOT EXISTS idx_ai_insights_contractor ON ai_insights(contractor_id);
CREATE INDEX IF NOT EXISTS idx_ai_insights_type ON ai_insights(insight_type);
CREATE INDEX IF NOT EXISTS idx_ai_insights_generated ON ai_insights(generated_at DESC);

CREATE INDEX IF NOT EXISTS idx_evaluation_contractor ON contractor_evaluation_scores(contractor_id);
CREATE INDEX IF NOT EXISTS idx_evaluation_score ON contractor_evaluation_scores(overall_score DESC);
CREATE INDEX IF NOT EXISTS idx_evaluation_date ON contractor_evaluation_scores(evaluated_at DESC);

CREATE INDEX IF NOT EXISTS idx_search_text ON contractor_search_index USING GIN(searchable_text);

-- Function to update search index
CREATE OR REPLACE FUNCTION update_contractor_search_index()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO contractor_search_index (contractor_id, searchable_text)
    VALUES (
        NEW.id,
        setweight(to_tsvector('english', COALESCE(NEW.name, '')), 'A') ||
        setweight(to_tsvector('english', COALESCE(NEW.about_text, '')), 'B') ||
        setweight(to_tsvector('english', COALESCE(NEW.city || ' ' || NEW.state, '')), 'C')
    )
    ON CONFLICT (contractor_id) DO UPDATE
    SET searchable_text = EXCLUDED.searchable_text,
        updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger to auto-update search index
CREATE TRIGGER contractor_search_index_update
    AFTER INSERT OR UPDATE ON contractors
    FOR EACH ROW EXECUTE FUNCTION update_contractor_search_index();

-- ============================================================================
-- ROW LEVEL SECURITY (Optional - enable if using Supabase Auth)
-- ============================================================================

-- Uncomment if using Supabase Auth
-- ALTER TABLE contractors ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE contractor_reviews ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE sales_priorities ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE sales_recommendations ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE market_summaries ENABLE ROW LEVEL SECURITY;

-- Policy: Authenticated users can read all data
-- CREATE POLICY "Authenticated users can view contractors" ON contractors
--     FOR SELECT TO authenticated USING (true);

-- ============================================================================
-- HELPER FUNCTIONS
-- ============================================================================

-- Function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Triggers for updated_at
CREATE TRIGGER contractors_updated_at
    BEFORE UPDATE ON contractors
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

CREATE TRIGGER sales_priorities_updated_at
    BEFORE UPDATE ON sales_priorities
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

CREATE TRIGGER market_summaries_updated_at
    BEFORE UPDATE ON market_summaries
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

-- ============================================================================
-- VIEWS FOR COMMON QUERIES
-- ============================================================================

-- Top Leads View (for sales dashboard)
CREATE OR REPLACE VIEW v_top_leads AS
SELECT 
    sp.rank,
    sp.lead_tier,
    sp.lead_score,
    c.name,
    c.city,
    c.state,
    c.phone,
    c.website,
    c.rating,
    c.review_count,
    c.recent_review_count_90d,
    c.is_master_elite,
    c.is_presidents_club,
    c.years_in_business,
    (SELECT COUNT(*) FROM sales_recommendations sr 
     WHERE sr.contractor_id = c.id AND sr.status = 'pending') as pending_actions
FROM sales_priorities sp
JOIN contractors c ON sp.contractor_id = c.id
ORDER BY sp.rank;

-- Market Opportunity View
CREATE OR REPLACE VIEW v_market_opportunities AS
SELECT 
    state,
    city,
    contractor_count,
    platinum_leads + gold_leads as high_value_leads,
    market_opportunity_score,
    avg_rating,
    total_reviews
FROM market_summaries
ORDER BY market_opportunity_score DESC;

-- Contractor Detail View (for account planning)
CREATE OR REPLACE VIEW v_contractor_details AS
SELECT 
    c.*,
    sp.lead_score,
    sp.lead_tier,
    sp.rank as priority_rank,
    (SELECT json_agg(json_build_object(
        'type', sr.recommendation_type,
        'priority', sr.priority_level,
        'action', sr.action_text,
        'status', sr.status
    )) FROM sales_recommendations sr WHERE sr.contractor_id = c.id) as recommendations,
    (SELECT AVG(sentiment_score) FROM contractor_reviews cr WHERE cr.contractor_id = c.id) as avg_sentiment
FROM contractors c
LEFT JOIN sales_priorities sp ON sp.contractor_id = c.id;
"""

# ============================================================================
# TRANSFORM UTILITIES
# ============================================================================

def clean_text(text: Optional[str]) -> Optional[str]:
    """Remove HTML artifacts and normalize whitespace."""
    if not text:
        return None
    
    # Remove leading '>' character (common HTML artifact)
    text = text.lstrip('>')
    
    # Remove all HTML tags (including self-closing and attributes)
    text = re.sub(r'<[^>]+>', '', text)
    
    # Remove HTML entities
    text = re.sub(r'&[a-z]+;', '', text, flags=re.IGNORECASE)
    text = re.sub(r'&#\d+;', '', text)
    
    # Remove common HTML class/attribute artifacts that might remain
    text = re.sub(r'class\s*=\s*["\'][^"\']*["\']', '', text, flags=re.IGNORECASE)
    text = re.sub(r'</?\w+[^>]*>', '', text)  # Catch any remaining tags
    
    # Remove any remaining HTML-like patterns
    text = re.sub(r'</?\w+', '', text)  # Remove partial tags
    
    # Clean up any remaining artifacts
    text = re.sub(r'>\s*', '', text)  # Remove stray '>' characters
    text = re.sub(r'\s*<\s*', '', text)  # Remove stray '<' characters
    
    # Normalize whitespace
    text = re.sub(r'\s+', ' ', text)
    
    return text.strip()

def parse_date(date_str: Optional[str]) -> Optional[str]:
    """Parse review date string to ISO format (YYYY-MM-DD)."""
    if not date_str:
        return None
    try:
        dt = datetime.strptime(date_str, '%b %d, %Y')
        return dt.strftime('%Y-%m-%d')
    except ValueError:
        return None

def extract_years_in_business(about: str) -> Optional[int]:
    """Extract years in business from about text."""
    if not about:
        return None
    patterns = [
        r'since (\d{4})',
        r'established (?:in )?(\d{4})',
        r'founded (?:in )?(\d{4})',
        r'over (\d+) years',
        r'(\d+)\+ years',
        r'for (?:the (?:last|past) )?(\d+) years'
    ]
    for pattern in patterns:
        match = re.search(pattern, about.lower())
        if match:
            val = int(match.group(1))
            return 2026 - val if val > 1900 else val
    return None

OPPORTUNITY_KEYWORDS = {
    'expansion': ['growing', 'expansion', 'new location', 'hiring', 'scaling'],
    'quality_focus': ['quality', 'premium', 'best materials', 'top-notch'],
    'volume_player': ['fast', 'efficient', 'high volume', 'quick turnaround'],
    'relationship_driven': ['family', 'trust', 'long-term', 'loyal', 'relationship'],
    'price_sensitive': ['affordable', 'budget', 'competitive price', 'fair price']
}

def detect_business_signals(about: str, reviews: list) -> dict:
    """Detect sales-relevant signals from text content."""
    combined = (about or '') + ' '.join([r.get('text', '') for r in (reviews or [])])
    combined_lower = combined.lower()
    
    return {
        f'signal_{k}': any(kw in combined_lower for kw in v)
        for k, v in OPPORTUNITY_KEYWORDS.items()
    }

def detect_sentiment(text: str) -> dict:
    """Simple sentiment detection for reviews."""
    if not text:
        return {'sentiment': 'neutral', 'sentiment_score': 0}
    
    text_lower = text.lower()
    positive = ['excellent', 'amazing', 'fantastic', 'great', 'wonderful', 
                'professional', 'recommend', 'happy', 'pleased', 'best',
                'outstanding', 'perfect', 'beautiful', 'love', 'impressed']
    negative = ['terrible', 'awful', 'horrible', 'worst', 'disappointed',
                'unprofessional', 'avoid', 'problem', 'issue', 'poor', 'bad']
    
    score = sum(1 for w in positive if w in text_lower) - sum(1 for w in negative if w in text_lower)
    
    if score >= 2: sentiment = 'very_positive'
    elif score == 1: sentiment = 'positive'
    elif score == 0: sentiment = 'neutral'
    elif score == -1: sentiment = 'negative'
    else: sentiment = 'very_negative'
    
    return {'sentiment': sentiment, 'sentiment_score': score}

def extract_themes(text: str) -> list:
    """Extract review themes."""
    if not text:
        return []
    text_lower = text.lower()
    theme_keywords = {
        'timeliness': ['on time', 'quick', 'fast', 'efficient', 'one day'],
        'cleanliness': ['clean', 'spotless', 'tidy', 'cleanup'],
        'communication': ['communicat', 'responsive', 'answered', 'explained'],
        'professionalism': ['professional', 'courteous', 'respectful'],
        'quality': ['quality', 'workmanship', 'craftsmanship'],
        'pricing': ['price', 'fair', 'affordable', 'value'],
        'recommendation': ['recommend', 'would use again', 'hire again']
    }
    return [t for t, kws in theme_keywords.items() if any(k in text_lower for k in kws)]

# ============================================================================
# TRANSFORM LAYER
# ============================================================================

def transform_contractor(raw: dict) -> dict:
    """Transform raw contractor data for database."""
    certs = raw.get('certifications') or []
    certs_lower = [c.lower() for c in certs]
    reviews = raw.get('reviews') or []
    about = clean_text(raw.get('about'))
    
    # Review timeline analysis
    review_dates = [parse_date(r.get('date')) for r in reviews]
    review_dates = [d for d in review_dates if d]
    
    latest_review = max(review_dates) if review_dates else None
    oldest_review = min(review_dates) if review_dates else None
    
    # Recent activity (reviews in last 90 days)
    cutoff = (datetime.now() - timedelta(days=90)).strftime('%Y-%m-%d')
    recent_reviews = len([d for d in review_dates if d and d >= cutoff])
    
    # Business signals
    signals = detect_business_signals(about, reviews)
    
    return {
        'gaf_id': raw.get('gaf_id'),
        'name': raw.get('name'),
        'phone': raw.get('phone'),
        'website': raw.get('website'),
        'profile_url': raw.get('profile_url'),
        'full_address': raw.get('full_address'),
        'city': raw.get('city'),
        'state': raw.get('state'),
        'zip_code': raw.get('zip_code'),
        'rating': float(raw.get('rating')) if raw.get('rating') else None,
        'review_count': raw.get('review_count') or 0,
        'recent_review_count_90d': recent_reviews,
        'latest_review_date': latest_review,
        'oldest_review_date': oldest_review,
        'years_in_business': extract_years_in_business(about),
        'about_text': about,
        'has_website': bool(raw.get('website')),
        'is_master_elite': any('master elite' in c for c in certs_lower),
        'is_presidents_club': any('president' in c for c in certs_lower),
        'is_fortified': any('fortified' in c for c in certs_lower),
        'certification_count': len(certs),
        **signals,
        'scraped_at': raw.get('scraped_at')
    }

def compute_lead_score(contractor: dict) -> dict:
    """Compute lead score and tier."""
    score = 0
    breakdown = {}
    
    # Volume (0-25)
    rc = contractor.get('review_count') or 0
    vol = 25 if rc >= 300 else 20 if rc >= 100 else 15 if rc >= 50 else 10 if rc >= 20 else 5
    score += vol
    breakdown['volume_score'] = vol
    
    # Rating (0-20)
    r = contractor.get('rating')
    rate = 0
    if r:
        rate = 20 if r >= 4.9 else 16 if r >= 4.7 else 12 if r >= 4.5 else 8 if r >= 4.0 else 4
    score += rate
    breakdown['rating_score'] = rate
    
    # Activity (0-20)
    recent = contractor.get('recent_review_count_90d') or 0
    act = 20 if recent >= 10 else 15 if recent >= 5 else 10 if recent >= 2 else 5 if recent >= 1 else 0
    score += act
    breakdown['activity_score'] = act
    
    # Certs (0-15)
    cert = 0
    if contractor.get('is_master_elite'): cert += 8
    if contractor.get('is_presidents_club'): cert += 5
    if contractor.get('is_fortified'): cert += 2
    score += cert
    breakdown['certification_score'] = cert
    
    # Digital (0-10)
    dig = 7 if contractor.get('has_website') else 0
    dig += 3 if contractor.get('profile_url') else 0
    score += dig
    breakdown['digital_score'] = dig
    
    # Maturity (0-10)
    yrs = contractor.get('years_in_business')
    mat = 0
    if yrs:
        mat = 10 if yrs >= 30 else 8 if yrs >= 20 else 6 if yrs >= 10 else 4 if yrs >= 5 else 2
    score += mat
    breakdown['maturity_score'] = mat
    
    tier = 'Platinum' if score >= 80 else 'Gold' if score >= 60 else 'Silver' if score >= 40 else 'Bronze'
    
    return {'lead_score': score, 'lead_tier': tier, **breakdown}

def generate_recommendations(contractor: dict, priority: dict) -> list:
    """Generate sales recommendations."""
    recs = []
    
    if priority['lead_tier'] in ['Platinum', 'Gold']:
        recs.append({
            'recommendation_type': 'KEY_ACCOUNT',
            'priority_level': 'HIGH',
            'action_text': 'Schedule executive-level relationship meeting',
            'rationale': f"Top-tier contractor with {contractor.get('review_count', 0)} reviews"
        })
    
    if contractor.get('is_presidents_club'):
        recs.append({
            'recommendation_type': 'RELATIONSHIP',
            'priority_level': 'HIGH',
            'action_text': 'Leverage existing GAF relationship in outreach',
            'rationale': "Presidents Club member demonstrates brand loyalty"
        })
    
    if (contractor.get('recent_review_count_90d') or 0) >= 5:
        recs.append({
            'recommendation_type': 'GROWTH',
            'priority_level': 'HIGH',
            'action_text': 'Discuss volume pricing and inventory planning',
            'rationale': f"{contractor.get('recent_review_count_90d')} jobs completed in last 90 days"
        })
    
    if contractor.get('signal_quality_focus'):
        recs.append({
            'recommendation_type': 'UPSELL',
            'priority_level': 'MEDIUM',
            'action_text': 'Present premium product lines and extended warranties',
            'rationale': "Business messaging emphasizes quality"
        })
    
    if not contractor.get('has_website'):
        recs.append({
            'recommendation_type': 'VALUE_ADD',
            'priority_level': 'LOW',
            'action_text': 'Offer marketing co-op or digital presence support',
            'rationale': "No website detected - opportunity to add value"
        })
    
    return recs

# ============================================================================
# LOAD LAYER - Supabase
# ============================================================================

class SupabaseETLPipeline:
    """ETL Pipeline that loads data into Supabase."""
    
    def __init__(self):
        self.supabase = get_supabase_client()
        self.certification_cache = {}  # Cache certification IDs
    
    def _get_or_create_certification(self, cert_name: str) -> str:
        """Get or create certification and return its ID."""
        if cert_name in self.certification_cache:
            return self.certification_cache[cert_name]
        
        # Try to find existing
        result = self.supabase.table('certifications').select('id').eq('name', cert_name).execute()
        
        if result.data:
            cert_id = result.data[0]['id']
        else:
            # Create new
            category = 'elite' if 'elite' in cert_name.lower() else 'award' if 'president' in cert_name.lower() else 'specialty'
            result = self.supabase.table('certifications').insert({
                'name': cert_name,
                'category': category
            }).execute()
            cert_id = result.data[0]['id']
        
        self.certification_cache[cert_name] = cert_id
        return cert_id
    
    def load_contractors(self, contractors: List[dict]) -> Dict[str, str]:
        """Load contractors and return mapping of gaf_id -> contractor_id."""
        print(f"Loading {len(contractors)} contractors...")
        contractor_map = {}
        
        for contractor in contractors:
            try:
                # Upsert contractor (update if exists, insert if not)
                result = self.supabase.table('contractors').upsert(
                    contractor,
                    on_conflict='gaf_id'
                ).execute()
                
                contractor_id = result.data[0]['id']
                contractor_map[contractor['gaf_id']] = contractor_id
                
                # Load certifications
                raw_contractor = next((c for c in contractors if c.get('gaf_id') == contractor['gaf_id']), {})
                certs = raw_contractor.get('certifications', [])
                
                # Clear existing certifications
                self.supabase.table('contractor_certifications').delete().eq('contractor_id', contractor_id).execute()
                
                # Add certifications
                for cert_name in certs:
                    cert_id = self._get_or_create_certification(cert_name)
                    self.supabase.table('contractor_certifications').insert({
                        'contractor_id': contractor_id,
                        'certification_id': cert_id
                    }).execute()
                
            except Exception as e:
                print(f"Error loading contractor {contractor.get('gaf_id')}: {e}")
                continue
        
        print(f"Loaded {len(contractor_map)} contractors")
        return contractor_map
    
    def load_reviews(self, contractors_raw: List[dict], contractor_map: Dict[str, str]):
        """Load reviews for all contractors."""
        all_reviews = []
        for c in contractors_raw:
            contractor_id = contractor_map.get(c.get('gaf_id'))
            if not contractor_id:
                continue
            
            for review in c.get('reviews') or []:
                text = clean_text(review.get('text'))
                sentiment = detect_sentiment(text)
                themes = extract_themes(text)
                
                all_reviews.append({
                    'contractor_id': contractor_id,
                    'review_text': text,
                    'author': review.get('author'),
                    'review_date': parse_date(review.get('date')),
                    'sentiment': sentiment['sentiment'],
                    'sentiment_score': sentiment['sentiment_score'],
                    'themes': themes
                })
        
        if not all_reviews:
            return
        
        print(f"Loading {len(all_reviews)} reviews...")
        
        # Batch insert (Supabase has a limit, so do in chunks of 100)
        chunk_size = 100
        for i in range(0, len(all_reviews), chunk_size):
            chunk = all_reviews[i:i + chunk_size]
            try:
                self.supabase.table('contractor_reviews').insert(chunk).execute()
            except Exception as e:
                print(f"Error loading reviews chunk {i//chunk_size + 1}: {e}")
        
        print(f"Loaded {len(all_reviews)} reviews")
    
    def load_priorities(self, contractors: List[dict], contractor_map: Dict[str, str]):
        """Load sales priorities and recommendations."""
        print("Computing lead scores and priorities...")
        
        priorities = []
        for contractor in contractors:
            contractor_id = contractor_map.get(contractor.get('gaf_id'))
            if not contractor_id:
                continue
            
            score_data = compute_lead_score(contractor)
            priorities.append({
                'contractor_id': contractor_id,
                'lead_score': score_data['lead_score'],
                'lead_tier': score_data['lead_tier'],
                'volume_score': score_data['volume_score'],
                'rating_score': score_data['rating_score'],
                'activity_score': score_data['activity_score'],
                'certification_score': score_data['certification_score'],
                'digital_score': score_data['digital_score'],
                'maturity_score': score_data['maturity_score'],
                'contractor_name': contractor.get('name'),
                'city': contractor.get('city'),
                'state': contractor.get('state'),
                'phone': contractor.get('phone')
            })
        
        # Sort and rank
        priorities.sort(key=lambda x: x['lead_score'], reverse=True)
        for i, p in enumerate(priorities, 1):
            p['rank'] = i
        
        # Load priorities
        print(f"Loading {len(priorities)} sales priorities...")
        for priority in priorities:
            try:
                result = self.supabase.table('sales_priorities').upsert(
                    priority,
                    on_conflict='contractor_id'
                ).execute()
                
                priority_id = result.data[0]['id']
                contractor_id = priority['contractor_id']
                
                # Load recommendations
                contractor = next((c for c in contractors if contractor_map.get(c.get('gaf_id')) == contractor_id), {})
                recommendations = generate_recommendations(contractor, priority)
                
                # Clear existing recommendations
                self.supabase.table('sales_recommendations').delete().eq('contractor_id', contractor_id).execute()
                
                # Insert recommendations
                for rec in recommendations:
                    rec['contractor_id'] = contractor_id
                    rec['priority_id'] = priority_id
                    self.supabase.table('sales_recommendations').insert(rec).execute()
                
            except Exception as e:
                print(f"Error loading priority for contractor {priority.get('contractor_id')}: {e}")
        
        print(f"Loaded {len(priorities)} priorities with recommendations")
    
    def load_market_summaries(self, contractors: List[dict], priorities: List[dict]):
        """Load market summaries by geography."""
        # Group by state/city
        geo_groups = {}
        for c in contractors:
            key = (c.get('state'), c.get('city'))
            if key not in geo_groups:
                geo_groups[key] = []
            geo_groups[key].append(c)
        
        # Build priority lookup
        priority_lookup = {p.get('contractor_id'): p for p in priorities}
        
        summaries = []
        for (state, city), contractors_list in geo_groups.items():
            if not state or not city:
                continue
            
            review_counts = [c.get('review_count') or 0 for c in contractors_list]
            ratings = [c.get('rating') for c in contractors_list if c.get('rating')]
            
            # Get tier distribution
            tiers = []
            for c in contractors_list:
                contractor_id = next((k for k, v in priority_lookup.items() if v.get('contractor_id') == k), None)
                if contractor_id:
                    tier = priority_lookup.get(contractor_id, {}).get('lead_tier', 'Unknown')
                    tiers.append(tier)
            
            summaries.append({
                'state': state,
                'city': city,
                'contractor_count': len(contractors_list),
                'total_reviews': sum(review_counts),
                'avg_rating': round(sum(ratings) / len(ratings), 2) if ratings else None,
                'avg_reviews_per_contractor': round(sum(review_counts) / len(contractors_list), 1) if contractors_list else 0,
                'master_elite_count': sum(1 for c in contractors_list if c.get('is_master_elite')),
                'presidents_club_count': sum(1 for c in contractors_list if c.get('is_presidents_club')),
                'platinum_leads': tiers.count('Platinum'),
                'gold_leads': tiers.count('Gold'),
                'silver_leads': tiers.count('Silver'),
                'bronze_leads': tiers.count('Bronze'),
                'market_opportunity_score': round(
                    (sum(review_counts) / 100) + (len(contractors_list) * 2) + 
                    (tiers.count('Platinum') * 5) + (tiers.count('Gold') * 3), 1
                )
            })
        
        print(f"Loading {len(summaries)} market summaries...")
        for summary in summaries:
            try:
                self.supabase.table('market_summaries').upsert(
                    summary,
                    on_conflict='state,city'
                ).execute()
            except Exception as e:
                print(f"Error loading market summary for {summary.get('state')}/{summary.get('city')}: {e}")
        
        print(f"Loaded {len(summaries)} market summaries")
    
    def run(self, data: dict):
        """Run full ETL pipeline."""
        print("\n" + "="*60)
        print(" SUPABASE ETL PIPELINE")
        print("="*60 + "\n")
        
        # Extract
        contractors_raw = data.get('contractors', [])
        print(f"Extracted {len(contractors_raw)} contractors from JSON\n")
        
        # Transform
        print("Transforming data...")
        contractors = [transform_contractor(c) for c in contractors_raw]
        print(f"Transformed {len(contractors)} contractors\n")
        
        # Load
        contractor_map = self.load_contractors(contractors)
        self.load_reviews(contractors_raw, contractor_map)
        
        # Get priorities for market summaries
        priorities_data = []
        for contractor in contractors:
            contractor_id = contractor_map.get(contractor.get('gaf_id'))
            if contractor_id:
                score_data = compute_lead_score(contractor)
                priorities_data.append({
                    'contractor_id': contractor_id,
                    'lead_tier': score_data['lead_tier']
                })
        
        self.load_priorities(contractors, contractor_map)
        self.load_market_summaries(contractors, priorities_data)
        
        print("\n" + "="*60)
        print(" ETL PIPELINE COMPLETE")
        print("="*60 + "\n")
        
        return {
            'contractors_loaded': len(contractor_map),
            'contractors': contractors,
            'contractor_map': contractor_map
        }

# ============================================================================
# MAIN
# ============================================================================

if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Run ETL pipeline to load data into Supabase')
    parser.add_argument('--input', default='data/contractors.json', help='Input JSON file')
    parser.add_argument('--schema', action='store_true', help='Print schema SQL to run in Supabase')
    
    args = parser.parse_args()
    
    if args.schema:
        print(SCHEMA_SQL)
        exit(0)
    
    # Load data
    with open(args.input, 'r') as f:
        data = json.load(f)
    
    # Run pipeline
    pipeline = SupabaseETLPipeline()
    results = pipeline.run(data)
    
    print(f"\n✓ Successfully loaded {results['contractors_loaded']} contractors into Supabase")

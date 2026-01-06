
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


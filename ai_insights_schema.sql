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

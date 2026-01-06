# AI Insights Engine Setup Guide

## Prerequisites

1. Supabase database with schema created (run schema from `src/etl/pipeline.py`)
2. Environment variables set in `.env`:
   - `SUPABASE_URL`
   - `SUPABASE_KEY`
   - `PERPLEXITY_API_KEY`

## Step 1: Create Database Schema

Run the extended schema SQL in Supabase SQL Editor. The schema includes:
- `ai_insights` table
- `contractor_evaluation_scores` table
- `contractor_search_index` table

You can get the schema by running:
```bash
python -m src.etl.pipeline --schema > schema_extended.sql
```

Then copy the AI Insights section and run it in Supabase.

## Step 2: Pre-generate Insights

Generate insights for all contractors:
```bash
source venv/bin/activate
python -m src.ai.insights_generator --generate-all
```

This will:
- Generate AI summaries using Perplexity
- Generate talking points
- Calculate evaluation scores
- Store everything in Supabase

## Step 3: Start Backend API

```bash
source venv/bin/activate
uvicorn src.api.app:app --reload --port 8000
```

## Step 4: Start Frontend

```bash
cd frontend
npm install
npm run dev
```

The frontend will run on http://localhost:5173

## Usage

### View Contractors
Navigate to http://localhost:5173 to see the contractor list.

### View Insights
Click the dropdown arrow (▼) next to any contractor to view:
- Overview (summary + evaluation score)
- Talking Points (personalized engagement points)
- Opportunities (growth signals)

### Filter Contractors
Use the filters to:
- Filter by lead tier (Platinum, Gold, Silver, Bronze)
- Filter by location (state, city)
- Filter by evaluation score range
- Search by name

## API Endpoints

- `GET /api/contractors` - List contractors
- `GET /api/contractors/{gaf_id}` - Get contractor details
- `GET /api/contractors/{gaf_id}/insights` - Get AI insights
- `GET /api/evaluations/contractors/{gaf_id}` - Get evaluation score
- `GET /api/search?q=query` - Search contractors
- `GET /api/markets` - Get market summaries

## Troubleshooting

### No insights showing
- Make sure you've run the pre-generation script
- Check that insights exist in Supabase: `SELECT * FROM ai_insights LIMIT 5;`

### Evaluation scores missing
- Run: `python -m src.ai.insights_generator --recalculate-scores`

### API errors
- Verify Supabase credentials in `.env`
- Check that tables exist in Supabase
- Verify API is running on port 8000


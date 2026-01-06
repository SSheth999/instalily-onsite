"""
Markets API Routes
=================
Endpoints for market data and insights.
"""

from fastapi import APIRouter, HTTPException, Query
from typing import Optional
import os
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

router = APIRouter()

# Initialize Supabase
supabase = create_client(
    os.getenv("SUPABASE_URL"),
    os.getenv("SUPABASE_KEY")
)


@router.get("")
async def get_markets(
    state: Optional[str] = Query(None, description="Filter by state"),
    limit: int = Query(100, description="Maximum results")
):
    """Get market summaries."""
    try:
        query = supabase.table('market_summaries').select('*').order('market_opportunity_score', desc=True)
        
        if state:
            query = query.eq('state', state)
        
        result = query.limit(limit).execute()
        
        return result.data or []
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{state}/{city}/insights")
async def get_market_insights(state: str, city: str):
    """Get AI insights for a market."""
    try:
        # Get market ID
        market_result = supabase.table('market_summaries').select('id').eq('state', state).eq('city', city).execute()
        
        if not market_result.data:
            raise HTTPException(status_code=404, detail="Market not found")
        
        market_id = market_result.data[0]['id']
        
        # Get market insights
        insights_result = supabase.table('ai_insights').select('*').eq('market_id', market_id).eq('insight_type', 'market_analysis').execute()
        
        if insights_result.data:
            return {
                'state': state,
                'city': city,
                'insights': insights_result.data[0].get('content')
            }
        else:
            return {
                'state': state,
                'city': city,
                'insights': None,
                'message': 'Insights not yet generated'
            }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


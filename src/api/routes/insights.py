"""
Insights API Routes
==================
Endpoints for AI insights retrieval and generation.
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


@router.get("/contractors/{gaf_id}")
async def get_contractor_insights(gaf_id: str):
    """Get all AI insights for a contractor."""
    try:
        # Get contractor ID
        contractor_result = supabase.table('contractors').select('id').eq('gaf_id', gaf_id).execute()
        
        if not contractor_result.data:
            raise HTTPException(status_code=404, detail="Contractor not found")
        
        contractor_id = contractor_result.data[0]['id']
        
        # Get all insights
        insights_result = supabase.table('ai_insights').select('*').eq('contractor_id', contractor_id).execute()
        
        # Organize by type
        insights = {
            'summary': None,
            'talking_points': None,
            'opportunities': None,
            'market_analysis': None
        }
        
        for insight in insights_result.data:
            insight_type = insight.get('insight_type')
            if insight_type in insights:
                insights[insight_type] = insight.get('content')
        
        return {
            'contractor_id': contractor_id,
            'gaf_id': gaf_id,
            'insights': insights
        }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generate/{gaf_id}")
async def generate_insights(gaf_id: str):
    """Trigger insights generation for a contractor (admin)."""
    try:
        from src.ai.insights_generator import InsightsGenerator
        
        generator = InsightsGenerator()
        result = generator.generate_contractor_insights(gaf_id)
        
        return {
            'status': 'success',
            'gaf_id': gaf_id,
            'generated': result
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats")
async def get_insights_stats():
    """Get statistics about insights generation."""
    try:
        # Count contractors with insights
        contractors_with_insights = supabase.table('ai_insights').select('contractor_id', count='exact').execute()
        
        # Count total contractors
        total_contractors = supabase.table('contractors').select('id', count='exact').execute()
        
        # Count by type
        summary_count = supabase.table('ai_insights').select('id', count='exact').eq('insight_type', 'summary').execute()
        talking_points_count = supabase.table('ai_insights').select('id', count='exact').eq('insight_type', 'talking_points').execute()
        
        return {
            'total_contractors': total_contractors.count if hasattr(total_contractors, 'count') else 0,
            'contractors_with_insights': contractors_with_insights.count if hasattr(contractors_with_insights, 'count') else 0,
            'summary_count': summary_count.count if hasattr(summary_count, 'count') else 0,
            'talking_points_count': talking_points_count.count if hasattr(talking_points_count, 'count') else 0
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


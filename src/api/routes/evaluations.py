"""
Evaluations API Routes
=====================
Endpoints for evaluation scores.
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
async def get_contractor_evaluation(gaf_id: str):
    """Get evaluation score for a contractor."""
    try:
        # Get contractor ID
        contractor_result = supabase.table('contractors').select('id').eq('gaf_id', gaf_id).execute()
        
        if not contractor_result.data:
            raise HTTPException(status_code=404, detail="Contractor not found")
        
        contractor_id = contractor_result.data[0]['id']
        
        # Get evaluation score
        eval_result = supabase.table('contractor_evaluation_scores').select('*').eq('contractor_id', contractor_id).execute()
        
        if not eval_result.data:
            raise HTTPException(status_code=404, detail="Evaluation score not found")
        
        return eval_result.data[0]
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/top")
async def get_top_contractors(
    limit: int = Query(20, description="Number of top contractors"),
    min_score: Optional[float] = Query(None, description="Minimum score")
):
    """Get top contractors by evaluation score."""
    try:
        query = supabase.table('contractor_evaluation_scores').select(
            '*, contractors(gaf_id, name, city, state, rating, review_count)'
        ).order('overall_score', desc=True)
        
        if min_score is not None:
            query = query.gte('overall_score', min_score)
        
        result = query.limit(limit).execute()
        
        return result.data or []
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


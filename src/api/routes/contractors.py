"""
Contractors API Routes
======================
Endpoints for contractor data retrieval.
"""

from fastapi import APIRouter, HTTPException, Query
from typing import Optional, List
from pydantic import BaseModel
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


class ContractorResponse(BaseModel):
    """Contractor response model."""
    id: str
    gaf_id: str
    name: str
    city: Optional[str]
    state: Optional[str]
    rating: Optional[float]
    review_count: Optional[int]
    lead_tier: Optional[str]
    lead_score: Optional[int]
    overall_score: Optional[float]
    
    class Config:
        from_attributes = True


@router.get("", response_model=List[dict])
async def get_contractors(
    tier: Optional[str] = Query(None, description="Filter by lead tier"),
    state: Optional[str] = Query(None, description="Filter by state"),
    city: Optional[str] = Query(None, description="Filter by city"),
    min_score: Optional[float] = Query(None, description="Minimum evaluation score"),
    max_score: Optional[float] = Query(None, description="Maximum evaluation score"),
    limit: int = Query(100, description="Maximum results"),
    offset: int = Query(0, description="Offset for pagination")
):
    """Get list of contractors with optional filters."""
    try:
        # Select contractors with optional joins (use left join syntax)
        query = supabase.table('contractors').select(
            '*, sales_priorities(lead_tier, lead_score)'
        )
        
        # Apply filters
        if state:
            query = query.eq('state', state)
        if city:
            query = query.eq('city', city)
        
        # Filter by tier (requires join)
        if tier:
            # Get contractor IDs with this tier
            priority_result = supabase.table('sales_priorities').select('contractor_id').eq('lead_tier', tier).execute()
            if priority_result.data:
                contractor_ids = [p['contractor_id'] for p in priority_result.data]
                query = query.in_('id', contractor_ids)
            else:
                return []
        
        # Filter by evaluation score
        if min_score is not None or max_score is not None:
            try:
                eval_query = supabase.table('contractor_evaluation_scores').select('contractor_id')
                if min_score is not None:
                    eval_query = eval_query.gte('overall_score', min_score)
                if max_score is not None:
                    eval_query = eval_query.lte('overall_score', max_score)
                eval_result = eval_query.execute()
                if eval_result.data:
                    contractor_ids = [e['contractor_id'] for e in eval_result.data]
                    query = query.in_('id', contractor_ids)
                else:
                    return []
            except Exception:
                # Table might not exist yet, return empty if filtering by score
                return []
        
        result = query.range(offset, offset + limit - 1).execute()
        
        # Get evaluation scores separately (if table exists)
        contractor_ids = [c['id'] for c in result.data]
        evaluation_scores = {}
        if contractor_ids:
            try:
                eval_result = supabase.table('contractor_evaluation_scores').select('contractor_id, overall_score').in_('contractor_id', contractor_ids).execute()
                for eval_data in eval_result.data:
                    evaluation_scores[eval_data['contractor_id']] = eval_data.get('overall_score')
            except Exception:
                # Table might not exist yet, that's okay
                pass
        
        # Flatten the response
        contractors = []
        for c in result.data:
            contractor = dict(c)
            
            # Add evaluation score if available
            contractor['overall_score'] = evaluation_scores.get(contractor['id'])
            
            # Handle sales_priorities (could be list or dict)
            sales_priorities = contractor.get('sales_priorities')
            if sales_priorities:
                if isinstance(sales_priorities, list) and len(sales_priorities) > 0:
                    contractor['lead_tier'] = sales_priorities[0].get('lead_tier')
                    contractor['lead_score'] = sales_priorities[0].get('lead_score')
                elif isinstance(sales_priorities, dict):
                    contractor['lead_tier'] = sales_priorities.get('lead_tier')
                    contractor['lead_score'] = sales_priorities.get('lead_score')
                else:
                    contractor['lead_tier'] = None
                    contractor['lead_score'] = None
            else:
                contractor['lead_tier'] = None
                contractor['lead_score'] = None
            
            # Remove nested objects
            contractor.pop('sales_priorities', None)
            
            contractors.append(contractor)
        
        return contractors
    
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        error_detail = f"{str(e)}\n{traceback.format_exc()}"
        raise HTTPException(status_code=500, detail=error_detail)


@router.get("/{gaf_id}", response_model=dict)
async def get_contractor(gaf_id: str):
    """Get contractor details by GAF ID."""
    try:
        result = supabase.table('contractors').select(
            '*, sales_priorities(*), contractor_reviews(*)'
        ).eq('gaf_id', gaf_id).execute()
        
        if not result.data:
            raise HTTPException(status_code=404, detail="Contractor not found")
        
        contractor = result.data[0]
        
        # Get evaluation score separately if table exists
        contractor_id = contractor['id']
        try:
            eval_result = supabase.table('contractor_evaluation_scores').select('*').eq('contractor_id', contractor_id).execute()
            if eval_result.data and len(eval_result.data) > 0:
                contractor['evaluation'] = eval_result.data[0]
            else:
                contractor['evaluation'] = None
        except Exception:
            contractor['evaluation'] = None
        
        return contractor
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


"""
Search API Routes
================
Endpoints for full-text search.
"""

from fastapi import APIRouter, HTTPException, Query
from typing import Optional
import os
from dotenv import load_dotenv
from supabase import create_client
from src.ai.search import ContractorSearch

load_dotenv()

router = APIRouter()

# Initialize Supabase and search
supabase = create_client(
    os.getenv("SUPABASE_URL"),
    os.getenv("SUPABASE_KEY")
)
search_client = ContractorSearch(supabase)


@router.get("")
async def search_contractors(
    q: str = Query(..., description="Search query"),
    tier: Optional[str] = Query(None, description="Filter by tier"),
    state: Optional[str] = Query(None, description="Filter by state"),
    city: Optional[str] = Query(None, description="Filter by city"),
    min_score: Optional[float] = Query(None, description="Minimum evaluation score"),
    max_score: Optional[float] = Query(None, description="Maximum evaluation score"),
    limit: int = Query(50, description="Maximum results")
):
    """Full-text search contractors."""
    try:
        filters = {}
        if tier:
            filters['tier'] = tier
        if state:
            filters['state'] = state
        if city:
            filters['city'] = city
        if min_score is not None:
            filters['min_score'] = min_score
        if max_score is not None:
            filters['max_score'] = max_score
        
        results = search_client.search_contractors(q, filters, limit)
        
        return {
            'query': q,
            'results': results,
            'count': len(results)
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/similar/{gaf_id}")
async def find_similar_contractors(
    gaf_id: str,
    limit: int = Query(10, description="Maximum results")
):
    """Find contractors similar to the given contractor."""
    try:
        results = search_client.find_similar_contractors(gaf_id, limit)
        
        return {
            'reference_gaf_id': gaf_id,
            'similar_contractors': results,
            'count': len(results)
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/by-score")
async def search_by_score(
    min_score: Optional[float] = Query(None, description="Minimum score"),
    max_score: Optional[float] = Query(None, description="Maximum score"),
    tier: Optional[str] = Query(None, description="Filter by tier"),
    state: Optional[str] = Query(None, description="Filter by state"),
    limit: int = Query(50, description="Maximum results")
):
    """Search contractors by evaluation score range."""
    try:
        filters = {}
        if tier:
            filters['tier'] = tier
        if state:
            filters['state'] = state
        
        results = search_client.search_by_evaluation_score(min_score, max_score, filters, limit)
        
        return {
            'results': results,
            'count': len(results)
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


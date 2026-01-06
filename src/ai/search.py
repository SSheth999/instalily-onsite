"""
PostgreSQL Full-Text Search Module
==================================
Provides full-text search functionality for contractors using PostgreSQL.
"""

from typing import Optional, Dict, List, Any
from supabase import Client


class ContractorSearch:
    """Full-text search for contractors."""
    
    def __init__(self, supabase_client: Client):
        """
        Initialize search with Supabase client.
        
        Args:
            supabase_client: Supabase client instance
        """
        self.supabase = supabase_client
    
    def search_contractors(
        self,
        query: str,
        filters: Optional[Dict] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Full-text search contractors with optional filters.
        
        Args:
            query: Search query string
            filters: Optional filters (tier, state, city, min_score, max_score)
            limit: Maximum results to return
        
        Returns:
            List of contractor dicts with relevance
        """
        # Build base query
        base_query = self.supabase.table('contractors').select('*, contractor_evaluation_scores(overall_score)')
        
        # Apply filters
        if filters:
            if filters.get('tier'):
                # Join with sales_priorities for tier filter
                base_query = self.supabase.table('contractors').select(
                    '*, sales_priorities!inner(lead_tier), contractor_evaluation_scores(overall_score)'
                ).eq('sales_priorities.lead_tier', filters['tier'])
            
            if filters.get('state'):
                base_query = base_query.eq('state', filters['state'])
            
            if filters.get('city'):
                base_query = base_query.eq('city', filters['city'])
            
            if filters.get('min_score'):
                base_query = base_query.gte('contractor_evaluation_scores.overall_score', filters['min_score'])
            
            if filters.get('max_score'):
                base_query = base_query.lte('contractor_evaluation_scores.overall_score', filters['max_score'])
        
        # Full-text search using search index
        if query:
            # Use PostgreSQL full-text search
            # Note: This requires a custom RPC function or we use the search index table
            search_result = self.supabase.rpc(
                'search_contractors',
                {
                    'search_query': query,
                    'result_limit': limit
                }
            ).execute()
            
            if search_result.data:
                contractor_ids = [r['contractor_id'] for r in search_result.data]
                result = self.supabase.table('contractors').select(
                    '*, contractor_evaluation_scores(overall_score), sales_priorities(lead_tier, lead_score)'
                ).in_('id', contractor_ids).execute()
                return result.data
        
        # Fallback: simple text search on name/about
        result = base_query.ilike('name', f'%{query}%').limit(limit).execute()
        return result.data or []
    
    def find_similar_contractors(
        self,
        gaf_id: str,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Find contractors similar to the given contractor.
        
        Args:
            gaf_id: GAF ID of reference contractor
            limit: Maximum results to return
        
        Returns:
            List of similar contractor dicts
        """
        # Get reference contractor
        contractor_result = self.supabase.table('contractors').select('*').eq('gaf_id', gaf_id).execute()
        
        if not contractor_result.data:
            return []
        
        contractor = contractor_result.data[0]
        
        # Find similar based on:
        # - Same state/city
        # - Similar certifications
        # - Similar lead tier
        # - Similar rating range
        
        # Get lead tier
        priority_result = self.supabase.table('sales_priorities').select('lead_tier').eq('contractor_id', contractor['id']).execute()
        lead_tier = priority_result.data[0]['lead_tier'] if priority_result.data else None
        
        # Build query
        query = self.supabase.table('contractors').select(
            '*, contractor_evaluation_scores(overall_score), sales_priorities(lead_tier)'
        ).eq('state', contractor.get('state')).neq('id', contractor['id'])
        
        if contractor.get('city'):
            query = query.eq('city', contractor.get('city'))
        
        if lead_tier:
            # Filter by similar tier (Platinum/Gold or Silver/Bronze)
            if lead_tier in ['Platinum', 'Gold']:
                query = query.in_('sales_priorities.lead_tier', ['Platinum', 'Gold'])
            else:
                query = query.in_('sales_priorities.lead_tier', ['Silver', 'Bronze'])
        
        # Similar rating (within 0.5)
        rating = contractor.get('rating')
        if rating:
            query = query.gte('rating', rating - 0.5).lte('rating', rating + 0.5)
        
        result = query.limit(limit).execute()
        return result.data or []
    
    def search_by_themes(
        self,
        themes: List[str],
        location: Optional[Dict] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Search contractors by review themes or business signals.
        
        Args:
            themes: List of themes to search for
            location: Optional location filter {state, city}
            limit: Maximum results
        
        Returns:
            List of contractor dicts
        """
        query = self.supabase.table('contractors').select(
            '*, contractor_evaluation_scores(overall_score), sales_priorities(lead_tier)'
        )
        
        # Filter by location
        if location:
            if location.get('state'):
                query = query.eq('state', location['state'])
            if location.get('city'):
                query = query.eq('city', location['city'])
        
        # Filter by business signals based on themes
        theme_filters = {
            'quality': 'signal_quality_focus',
            'volume': 'signal_volume_player',
            'relationship': 'signal_relationship_driven',
            'expansion': 'signal_expansion'
        }
        
        for theme in themes:
            theme_lower = theme.lower()
            if theme_lower in theme_filters:
                query = query.eq(theme_filters[theme_lower], True)
        
        result = query.limit(limit).execute()
        return result.data or []
    
    def search_by_evaluation_score(
        self,
        min_score: Optional[float] = None,
        max_score: Optional[float] = None,
        filters: Optional[Dict] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Search contractors by evaluation score range.
        
        Args:
            min_score: Minimum evaluation score
            max_score: Maximum evaluation score
            filters: Additional filters
            limit: Maximum results
        
        Returns:
            List of contractor dicts sorted by score
        """
        query = self.supabase.table('contractors').select(
            '*, contractor_evaluation_scores!inner(overall_score), sales_priorities(lead_tier)'
        )
        
        if min_score is not None:
            query = query.gte('contractor_evaluation_scores.overall_score', min_score)
        
        if max_score is not None:
            query = query.lte('contractor_evaluation_scores.overall_score', max_score)
        
        # Apply additional filters
        if filters:
            if filters.get('tier'):
                query = query.eq('sales_priorities.lead_tier', filters['tier'])
            if filters.get('state'):
                query = query.eq('state', filters['state'])
            if filters.get('city'):
                query = query.eq('city', filters['city'])
        
        result = query.order('contractor_evaluation_scores.overall_score', desc=True).limit(limit).execute()
        return result.data or []


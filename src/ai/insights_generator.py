"""
AI Insights Generator
====================
Orchestrates the generation of AI insights using Perplexity API,
calculates evaluation scores, and stores results in Supabase.
"""

import os
import time
from typing import Optional, Dict, List, Any
from datetime import datetime
from supabase import create_client, Client
from dotenv import load_dotenv

from src.ai.perplexity_client import PerplexityClient
from src.ai.evaluation_scorer import EvaluationScorer

load_dotenv()


class InsightsGenerator:
    """Generate and store AI insights for contractors."""
    
    def __init__(self):
        """Initialize insights generator with Supabase and AI clients."""
        url = os.environ.get("SUPABASE_URL")
        key = os.environ.get("SUPABASE_KEY")
        
        if not url or not key:
            raise ValueError("Missing SUPABASE_URL or SUPABASE_KEY in .env file")
        
        self.supabase = create_client(url, key)
        self.perplexity = PerplexityClient()
        self.scorer = EvaluationScorer()
    
    def generate_all_contractor_insights(self, batch_size: int = 10, delay: float = 2.0) -> Dict[str, Any]:
        """
        Batch process all contractors to generate insights.
        
        Args:
            batch_size: Number of contractors to process before delay
            delay: Delay between batches (seconds)
        
        Returns:
            Dict with statistics about generation
        """
        print("\n" + "="*60)
        print(" GENERATING AI INSIGHTS FOR ALL CONTRACTORS")
        print("="*60 + "\n")
        
        # Get all contractors from Supabase
        contractors_result = self.supabase.table('contractors').select('*').execute()
        contractors = contractors_result.data
        
        if not contractors:
            print("No contractors found in database")
            return {'processed': 0, 'successful': 0, 'failed': 0}
        
        print(f"Found {len(contractors)} contractors to process\n")
        
        successful = 0
        failed = 0
        
        for i, contractor in enumerate(contractors, 1):
            try:
                print(f"[{i}/{len(contractors)}] Processing {contractor.get('name', 'Unknown')} ({contractor.get('gaf_id', 'N/A')})...")
                
                self.generate_contractor_insights(contractor.get('gaf_id'))
                
                successful += 1
                print(f"  ✓ Success\n")
                
                # Batch delay
                if i % batch_size == 0:
                    print(f"  Processed {i} contractors, pausing {delay}s...\n")
                    time.sleep(delay)
                
            except Exception as e:
                failed += 1
                print(f"  ✗ Failed: {str(e)}\n")
                continue
        
        print("="*60)
        print(f" COMPLETE: {successful} successful, {failed} failed")
        print("="*60 + "\n")
        
        return {
            'processed': len(contractors),
            'successful': successful,
            'failed': failed
        }
    
    def generate_contractor_insights(self, gaf_id: str) -> Dict[str, Any]:
        """
        Generate insights for a single contractor.
        
        Args:
            gaf_id: Contractor GAF ID
        
        Returns:
            Dict with generated insights
        """
        # Get contractor data
        contractor_result = self.supabase.table('contractors').select('*').eq('gaf_id', gaf_id).execute()
        
        if not contractor_result.data:
            raise ValueError(f"Contractor with GAF ID {gaf_id} not found")
        
        contractor = contractor_result.data[0]
        contractor_id = contractor['id']
        
        # Get reviews
        reviews_result = self.supabase.table('contractor_reviews').select('*').eq('contractor_id', contractor_id).execute()
        reviews = reviews_result.data or []
        
        # Get sales priority
        priority_result = self.supabase.table('sales_priorities').select('*').eq('contractor_id', contractor_id).execute()
        sales_priority = priority_result.data[0] if priority_result.data else None
        
        # Get market data
        market_result = self.supabase.table('market_summaries').select('*').eq('state', contractor.get('state')).eq('city', contractor.get('city')).execute()
        market_data = market_result.data[0] if market_result.data else None
        
        # Get certifications
        certs = self._get_contractor_certifications(contractor_id)
        
        # Prepare contractor data dict
        contractor_data = {
            'name': contractor.get('name'),
            'city': contractor.get('city'),
            'state': contractor.get('state'),
            'rating': contractor.get('rating'),
            'review_count': contractor.get('review_count'),
            'recent_review_count_90d': contractor.get('recent_review_count_90d'),
            'years_in_business': contractor.get('years_in_business'),
            'about': contractor.get('about_text'),
            'certifications': certs,
            'has_website': contractor.get('has_website'),
            'profile_url': contractor.get('profile_url'),
            'signal_expansion': contractor.get('signal_expansion'),
            'signal_quality_focus': contractor.get('signal_quality_focus'),
            'signal_volume_player': contractor.get('signal_volume_player'),
            'signal_relationship_driven': contractor.get('signal_relationship_driven'),
            'lead_tier': sales_priority.get('lead_tier') if sales_priority else None,
            'lead_score': sales_priority.get('lead_score') if sales_priority else None,
            'certification_count': len(certs)
        }
        
        # Prepare reviews list
        reviews_list = [
            {
                'text': r.get('review_text', ''),
                'author': r.get('author', ''),
                'date': r.get('review_date', '')
            }
            for r in reviews
        ]
        
        # Generate insights
        print("  Generating summary...")
        summary_data = self.perplexity.generate_contractor_summary(contractor_data, reviews_list, market_data)
        
        # Calculate evaluation score FIRST (before talking points need it)
        print("  Calculating evaluation score...")
        evaluation_score = self.scorer.calculate_evaluation_score(
            contractor_data,
            reviews_list,
            market_data,
            sales_priority
        )
        
        # Now generate talking points (can use evaluation_score)
        print("  Generating talking points...")
        talking_points = self.perplexity.generate_talking_points(
            contractor_data, 
            reviews_list, 
            sales_priority.get('lead_tier', 'Bronze') if sales_priority else 'Bronze',
            evaluation_score
        )
        
        # Store insights in Supabase
        print("  Storing insights...")
        
        # Store summary
        self._store_insight(contractor_id, 'summary', summary_data)
        
        # Store talking points
        self._store_insight(contractor_id, 'talking_points', {'points': talking_points})
        
        # Generate opportunities from evaluation score and contractor data
        print("  Generating opportunities...")
        opportunities = self._generate_opportunities(contractor_data, evaluation_score, sales_priority)
        self._store_insight(contractor_id, 'opportunities', opportunities)
        
        # Store evaluation score
        self._store_evaluation_score(contractor_id, evaluation_score)
        
        return {
            'contractor_id': contractor_id,
            'gaf_id': gaf_id,
            'summary': summary_data,
            'talking_points': talking_points,
            'opportunities': opportunities,
            'evaluation_score': evaluation_score
        }
    
    def generate_market_insights(self, state: str, city: str) -> Dict[str, Any]:
        """
        Generate market-level insights.
        
        Args:
            state: State code
            city: City name
        
        Returns:
            Dict with market insights
        """
        # Get market data
        market_result = self.supabase.table('market_summaries').select('*').eq('state', state).eq('city', city).execute()
        
        if not market_result.data:
            raise ValueError(f"Market {city}, {state} not found")
        
        market_data = market_result.data[0]
        
        # Get contractors in market
        contractors_result = self.supabase.table('contractors').select('*').eq('state', state).eq('city', city).execute()
        contractors = contractors_result.data or []
        
        # Generate insights
        insights = self.perplexity.generate_market_insights(market_data, contractors)
        
        # Store in ai_insights table (using market_summaries id as reference)
        market_id = market_data['id']
        self._store_insight(market_id, 'market_analysis', insights, is_contractor=False)
        
        return insights
    
    def refresh_insights(self, contractor_id: str) -> Dict[str, Any]:
        """
        Refresh insights for a contractor.
        
        Args:
            contractor_id: Contractor UUID
        
        Returns:
            Updated insights
        """
        # Get contractor
        contractor_result = self.supabase.table('contractors').select('*, gaf_id').eq('id', contractor_id).execute()
        
        if not contractor_result.data:
            raise ValueError(f"Contractor {contractor_id} not found")
        
        gaf_id = contractor_result.data[0]['gaf_id']
        
        # Regenerate
        return self.generate_contractor_insights(gaf_id)
    
    def recalculate_evaluation_scores(self) -> Dict[str, Any]:
        """
        Recalculate evaluation scores for all contractors.
        
        Returns:
            Statistics about recalculation
        """
        print("\n" + "="*60)
        print(" RECALCULATING EVALUATION SCORES")
        print("="*60 + "\n")
        
        contractors_result = self.supabase.table('contractors').select('*').execute()
        contractors = contractors_result.data
        
        successful = 0
        failed = 0
        
        for contractor in contractors:
            try:
                contractor_id = contractor['id']
                gaf_id = contractor['gaf_id']
                
                # Get related data
                reviews_result = self.supabase.table('contractor_reviews').select('*').eq('contractor_id', contractor_id).execute()
                reviews = reviews_result.data or []
                
                priority_result = self.supabase.table('sales_priorities').select('*').eq('contractor_id', contractor_id).execute()
                sales_priority = priority_result.data[0] if priority_result.data else None
                
                market_result = self.supabase.table('market_summaries').select('*').eq('state', contractor.get('state')).eq('city', contractor.get('city')).execute()
                market_data = market_result.data[0] if market_result.data else None
                
                # Prepare data
                contractor_data = {
                    'name': contractor.get('name'),
                    'rating': contractor.get('rating'),
                    'review_count': contractor.get('review_count'),
                    'recent_review_count_90d': contractor.get('recent_review_count_90d'),
                    'years_in_business': contractor.get('years_in_business'),
                    'certifications': self._get_contractor_certifications(contractor_id),
                    'has_website': contractor.get('has_website'),
                    'profile_url': contractor.get('profile_url'),
                    'signal_expansion': contractor.get('signal_expansion'),
                    'signal_quality_focus': contractor.get('signal_quality_focus'),
                    'signal_volume_player': contractor.get('signal_volume_player'),
                    'signal_relationship_driven': contractor.get('signal_relationship_driven'),
                    'certification_count': contractor.get('certification_count', 0)
                }
                
                reviews_list = [
                    {'text': r.get('review_text', ''), 'author': r.get('author', ''), 'date': r.get('review_date', '')}
                    for r in reviews
                ]
                
                # Calculate score
                evaluation_score = self.scorer.calculate_evaluation_score(
                    contractor_data,
                    reviews_list,
                    market_data,
                    sales_priority
                )
                
                # Store
                self._store_evaluation_score(contractor_id, evaluation_score)
                
                successful += 1
                
            except Exception as e:
                failed += 1
                print(f"Failed for {contractor.get('name', 'Unknown')}: {e}")
                continue
        
        print(f"\nComplete: {successful} successful, {failed} failed\n")
        
        return {'successful': successful, 'failed': failed}
    
    def _get_contractor_certifications(self, contractor_id: str) -> List[str]:
        """Get list of certification names for contractor."""
        try:
            # Try to get from junction table with join
            result = self.supabase.table('contractor_certifications').select('certifications(name)').eq('contractor_id', contractor_id).execute()
            
            if result.data:
                # Extract certification names
                certs = []
                for item in result.data:
                    if item.get('certifications') and isinstance(item['certifications'], dict):
                        cert_name = item['certifications'].get('name', '')
                        if cert_name:
                            certs.append(cert_name)
                return certs
            
            # Fallback: check contractor flags
            contractor_result = self.supabase.table('contractors').select('is_master_elite, is_presidents_club, is_fortified').eq('id', contractor_id).execute()
            if contractor_result.data:
                contractor = contractor_result.data[0]
                certs = []
                if contractor.get('is_master_elite'):
                    certs.append('GAF Master Elite')
                if contractor.get('is_presidents_club'):
                    certs.append("President's Club Award")
                if contractor.get('is_fortified'):
                    certs.append('FORTIFIED Roof')
                return certs
            
            return []
        except Exception as e:
            print(f"  Warning: Could not fetch certifications: {e}")
            return []
    
    def _generate_opportunities(self, contractor_data: Dict, evaluation_score: Dict, sales_priority: Optional[Dict]) -> List[Dict[str, Any]]:
        """Generate opportunities based on evaluation score and contractor data."""
        opportunities = []
        
        # Low scores indicate opportunities for improvement
        if evaluation_score.get('business_health_score', 100) < 60:
            opportunities.append({
                'type': 'Business Health',
                'description': f"Business health score is {evaluation_score.get('business_health_score', 0):.1f}/100. Opportunity to discuss operational improvements and business growth strategies."
            })
        
        if evaluation_score.get('growth_potential_score', 100) < 60:
            opportunities.append({
                'type': 'Growth Potential',
                'description': f"Growth potential score is {evaluation_score.get('growth_potential_score', 0):.1f}/100. Opportunity to discuss expansion strategies and market penetration."
            })
        
        if evaluation_score.get('engagement_readiness_score', 100) < 50:
            opportunities.append({
                'type': 'Engagement',
                'description': f"Engagement readiness is {evaluation_score.get('engagement_readiness_score', 0):.1f}/100. Good time to initiate relationship building and introduce new products."
            })
        
        # High scores indicate upsell opportunities
        if evaluation_score.get('overall_score', 0) >= 70:
            opportunities.append({
                'type': 'Upsell',
                'description': f"Strong overall score of {evaluation_score.get('overall_score', 0):.1f}/100. Opportunity to introduce premium products and value-added services."
            })
        
        # Certification opportunities
        if contractor_data.get('certification_count', 0) == 0:
            opportunities.append({
                'type': 'Certification',
                'description': "No certifications detected. Opportunity to discuss certification programs and their benefits."
            })
        
        # Website opportunity
        if not contractor_data.get('has_website', False):
            opportunities.append({
                'type': 'Digital Presence',
                'description': "No website detected. Opportunity to discuss digital marketing and online presence strategies."
            })
        
        # Review activity opportunity
        if contractor_data.get('recent_review_count_90d', 0) < 5:
            opportunities.append({
                'type': 'Customer Engagement',
                'description': f"Low recent review activity ({contractor_data.get('recent_review_count_90d', 0)} in last 90 days). Opportunity to discuss review generation strategies."
            })
        
        return opportunities if opportunities else [{
            'type': 'General',
            'description': 'Continue building relationship and monitor for future opportunities.'
        }]
    
    def _store_insight(self, contractor_id: str, insight_type: str, content: Dict, is_contractor: bool = True) -> None:
        """Store insight in ai_insights table."""
        table_name = 'contractors' if is_contractor else 'market_summaries'
        id_field = 'contractor_id' if is_contractor else 'market_id'
        
        # Upsert insight
        insight_data = {
            id_field: contractor_id,
            'insight_type': insight_type,
            'content': content,
            'generated_at': datetime.now().isoformat(),
            'model_used': 'llama-3.1-sonar-large-128k-chat',
            'version': 1
        }
        
        # Check if exists
        existing = self.supabase.table('ai_insights').select('*').eq(id_field, contractor_id).eq('insight_type', insight_type).execute()
        
        if existing.data:
            # Update
            self.supabase.table('ai_insights').update(insight_data).eq('id', existing.data[0]['id']).execute()
        else:
            # Insert
            self.supabase.table('ai_insights').insert(insight_data).execute()
    
    def _store_evaluation_score(self, contractor_id: str, evaluation_data: Dict) -> None:
        """Store evaluation score in contractor_evaluation_scores table."""
        score_data = {
            'contractor_id': contractor_id,
            'overall_score': evaluation_data['overall_score'],
            'business_health_score': evaluation_data['business_health_score'],
            'market_position_score': evaluation_data['market_position_score'],
            'growth_potential_score': evaluation_data['growth_potential_score'],
            'engagement_readiness_score': evaluation_data['engagement_readiness_score'],
            'financial_stability_score': evaluation_data['financial_stability_score'],
            'product_fit_score': evaluation_data['product_fit_score'],
            'score_breakdown': evaluation_data['score_breakdown'],
            'evaluated_at': datetime.now().isoformat(),
            'evaluation_version': 1
        }
        
        # Upsert
        existing = self.supabase.table('contractor_evaluation_scores').select('*').eq('contractor_id', contractor_id).execute()
        
        if existing.data:
            self.supabase.table('contractor_evaluation_scores').update(score_data).eq('id', existing.data[0]['id']).execute()
        else:
            self.supabase.table('contractor_evaluation_scores').insert(score_data).execute()


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Generate AI insights for contractors')
    parser.add_argument('--generate-all', action='store_true', help='Generate insights for all contractors')
    parser.add_argument('--contractor-id', help='Generate insights for specific contractor (GAF ID)')
    parser.add_argument('--recalculate-scores', action='store_true', help='Recalculate evaluation scores only')
    parser.add_argument('--market', action='store_true', help='Generate market insights')
    parser.add_argument('--state', help='State for market insights')
    parser.add_argument('--city', help='City for market insights')
    
    args = parser.parse_args()
    
    generator = InsightsGenerator()
    
    if args.generate_all:
        generator.generate_all_contractor_insights()
    elif args.contractor_id:
        generator.generate_contractor_insights(args.contractor_id)
    elif args.recalculate_scores:
        generator.recalculate_evaluation_scores()
    elif args.market and args.state and args.city:
        generator.generate_market_insights(args.state, args.city)
    else:
        parser.print_help()


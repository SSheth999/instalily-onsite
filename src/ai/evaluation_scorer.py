"""
Contractor Evaluation Score Calculator
=======================================
Comprehensive evaluation scoring system that considers multiple variables
to provide holistic assessment for sales prioritization.
"""

from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta


class EvaluationScorer:
    """Calculate comprehensive evaluation scores for contractors."""
    
    def calculate_evaluation_score(
        self,
        contractor_data: Dict,
        reviews: List[Dict],
        market_data: Optional[Dict] = None,
        sales_priority: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Calculate overall evaluation score and all components.
        
        Args:
            contractor_data: Contractor information
            reviews: List of reviews
            market_data: Market context (optional)
            sales_priority: Sales priority data (optional)
        
        Returns:
            Dict with overall_score, component scores, breakdown, rationale
        """
        # Calculate component scores
        business_health = self.calculate_business_health(contractor_data, reviews)
        market_position = self.calculate_market_position(contractor_data, market_data, sales_priority)
        growth_potential = self.calculate_growth_potential(contractor_data, reviews, market_data)
        engagement_readiness = self.calculate_engagement_readiness(contractor_data, reviews)
        financial_stability = self.calculate_financial_stability(contractor_data)
        product_fit = self.calculate_product_fit(contractor_data, reviews)
        
        # Calculate weighted overall score
        overall_score = (
            business_health['score'] * 0.25 +
            market_position['score'] * 0.20 +
            growth_potential['score'] * 0.20 +
            engagement_readiness['score'] * 0.15 +
            financial_stability['score'] * 0.10 +
            product_fit['score'] * 0.10
        )
        
        # Determine category
        if overall_score >= 90:
            category = "Exceptional"
        elif overall_score >= 80:
            category = "Excellent"
        elif overall_score >= 70:
            category = "Good"
        elif overall_score >= 60:
            category = "Fair"
        else:
            category = "Limited"
        
        # Generate rationale
        rationale = self.generate_score_rationale({
            'overall_score': overall_score,
            'business_health': business_health,
            'market_position': market_position,
            'growth_potential': growth_potential,
            'engagement_readiness': engagement_readiness,
            'financial_stability': financial_stability,
            'product_fit': product_fit
        })
        
        return {
            'overall_score': round(overall_score, 2),
            'score_category': category,
            'business_health_score': round(business_health['score'], 2),
            'market_position_score': round(market_position['score'], 2),
            'growth_potential_score': round(growth_potential['score'], 2),
            'engagement_readiness_score': round(engagement_readiness['score'], 2),
            'financial_stability_score': round(financial_stability['score'], 2),
            'product_fit_score': round(product_fit['score'], 2),
            'score_breakdown': {
                'business_health': business_health,
                'market_position': market_position,
                'growth_potential': growth_potential,
                'engagement_readiness': engagement_readiness,
                'financial_stability': financial_stability,
                'product_fit': product_fit
            },
            'rationale': rationale,
            'evaluated_at': datetime.now().isoformat(),
            'evaluation_version': 1
        }
    
    def calculate_business_health(self, contractor: Dict, reviews: List[Dict]) -> Dict[str, Any]:
        """Calculate business health score (0-100)."""
        score = 0
        breakdown = {}
        
        # Rating quality (0-40 points)
        rating = contractor.get('rating')
        if rating:
            if rating >= 4.9:
                rating_score = 40
            elif rating >= 4.7:
                rating_score = 32
            elif rating >= 4.5:
                rating_score = 24
            elif rating >= 4.0:
                rating_score = 16
            else:
                rating_score = 8
        else:
            rating_score = 0
        score += rating_score
        breakdown['rating_quality'] = rating_score
        
        # Review volume (0-30 points)
        review_count = contractor.get('review_count') or 0
        if review_count >= 300:
            volume_score = 30
        elif review_count >= 100:
            volume_score = 24
        elif review_count >= 50:
            volume_score = 18
        elif review_count >= 20:
            volume_score = 12
        else:
            volume_score = 6
        score += volume_score
        breakdown['review_volume'] = volume_score
        
        # Recent activity (0-30 points)
        recent_reviews = contractor.get('recent_review_count_90d') or 0
        if recent_reviews >= 10:
            activity_score = 30
        elif recent_reviews >= 5:
            activity_score = 20
        elif recent_reviews >= 2:
            activity_score = 15
        elif recent_reviews >= 1:
            activity_score = 10
        else:
            activity_score = 5
        score += activity_score
        breakdown['recent_activity'] = activity_score
        
        rationale = f"Business health: Rating {rating or 'N/A'}/5.0, {review_count} reviews, {recent_reviews} recent reviews (90d)"
        
        return {
            'score': score,
            'breakdown': breakdown,
            'rationale': rationale
        }
    
    def calculate_market_position(self, contractor: Dict, market_data: Optional[Dict], sales_priority: Optional[Dict]) -> Dict[str, Any]:
        """Calculate market position score (0-100)."""
        score = 0
        breakdown = {}
        
        # Lead tier alignment (0-40 points)
        lead_tier = sales_priority.get('lead_tier') if sales_priority else contractor.get('lead_tier', 'Bronze')
        if lead_tier == 'Platinum':
            tier_score = 40
        elif lead_tier == 'Gold':
            tier_score = 32
        elif lead_tier == 'Silver':
            tier_score = 24
        else:
            tier_score = 16
        score += tier_score
        breakdown['lead_tier'] = tier_score
        
        # Certification level (0-30 points)
        certs = contractor.get('certifications', [])
        certs_lower = [c.lower() for c in certs]
        is_master_elite = any('master elite' in c for c in certs_lower)
        is_presidents_club = any('president' in c for c in certs_lower)
        
        if is_master_elite and is_presidents_club:
            cert_score = 30
        elif is_master_elite:
            cert_score = 20
        elif any('certified' in c for c in certs_lower):
            cert_score = 10
        else:
            cert_score = 5
        score += cert_score
        breakdown['certification_level'] = cert_score
        
        # Market standing (0-30 points)
        contractor_rating = contractor.get('rating')
        if market_data and contractor_rating:
            market_avg = market_data.get('avg_rating')
            if market_avg:
                if contractor_rating > market_avg + 0.2:
                    standing_score = 30
                elif contractor_rating >= market_avg:
                    standing_score = 20
                else:
                    standing_score = 10
            else:
                standing_score = 15
        else:
            standing_score = 15
        score += standing_score
        breakdown['market_standing'] = standing_score
        
        rationale = f"Market position: {lead_tier} tier, {len(certs)} certifications, {'above' if contractor_rating and market_data and contractor_rating > market_data.get('avg_rating', 0) else 'at/below'} market average"
        
        return {
            'score': score,
            'breakdown': breakdown,
            'rationale': rationale
        }
    
    def calculate_growth_potential(self, contractor: Dict, reviews: List[Dict], market_data: Optional[Dict]) -> Dict[str, Any]:
        """Calculate growth potential score (0-100)."""
        score = 0
        breakdown = {}
        
        # Expansion signals (0-35 points)
        has_expansion = contractor.get('signal_expansion', False)
        recent_activity = contractor.get('recent_review_count_90d', 0)
        
        if has_expansion and recent_activity >= 5:
            expansion_score = 35
        elif has_expansion or recent_activity >= 5:
            expansion_score = 25
        elif recent_activity >= 2:
            expansion_score = 15
        else:
            expansion_score = 5
        score += expansion_score
        breakdown['expansion_signals'] = expansion_score
        
        # Recent growth indicators (0-35 points)
        review_count = contractor.get('review_count', 0)
        if recent_activity >= 10 and review_count >= 100:
            growth_score = 35
        elif recent_activity >= 5:
            growth_score = 25
        elif recent_activity >= 2:
            growth_score = 15
        else:
            growth_score = 5
        score += growth_score
        breakdown['recent_growth'] = growth_score
        
        # Market opportunity (0-30 points)
        if market_data:
            opportunity_score_val = market_data.get('market_opportunity_score', 0)
            if opportunity_score_val >= 50:
                opportunity_score = 30
            elif opportunity_score_val >= 30:
                opportunity_score = 20
            else:
                opportunity_score = 10
        else:
            opportunity_score = 15
        score += opportunity_score
        breakdown['market_opportunity'] = opportunity_score
        
        rationale = f"Growth potential: {'Strong' if has_expansion else 'Moderate'} expansion signals, {recent_activity} recent reviews, market opportunity {market_data.get('market_opportunity_score', 'N/A') if market_data else 'N/A'}"
        
        return {
            'score': score,
            'breakdown': breakdown,
            'rationale': rationale
        }
    
    def calculate_engagement_readiness(self, contractor: Dict, reviews: List[Dict]) -> Dict[str, Any]:
        """Calculate engagement readiness score (0-100)."""
        score = 0
        breakdown = {}
        
        # Relationship indicators (0-40 points)
        certs = contractor.get('certifications', [])
        certs_lower = [c.lower() for c in certs]
        is_presidents_club = any('president' in c for c in certs_lower)
        years_business = contractor.get('years_in_business')
        is_relationship_driven = contractor.get('signal_relationship_driven', False)
        
        if is_presidents_club:
            relationship_score = 40
        elif (years_business and years_business >= 20) or is_relationship_driven:
            relationship_score = 30
        elif years_business and years_business >= 10:
            relationship_score = 15
        else:
            relationship_score = 5
        score += relationship_score
        breakdown['relationship_indicators'] = relationship_score
        
        # Communication quality (0-35 points)
        # Analyze review themes for communication mentions
        review_text = ' '.join([r.get('text', '') for r in reviews[:10]])
        review_lower = review_text.lower()
        
        comm_keywords = ['communicat', 'responsive', 'answered', 'explained', 'update', 'professional']
        comm_count = sum(1 for kw in comm_keywords if kw in review_lower)
        
        if comm_count >= 5:
            comm_score = 35
        elif comm_count >= 3:
            comm_score = 25
        elif comm_count >= 1:
            comm_score = 15
        else:
            comm_score = 5
        score += comm_score
        breakdown['communication_quality'] = comm_score
        
        # Response likelihood (0-25 points)
        has_website = contractor.get('has_website', False)
        has_profile = bool(contractor.get('profile_url'))
        
        if has_website and has_profile:
            response_score = 25
        elif has_website:
            response_score = 15
        elif has_profile:
            response_score = 8
        else:
            response_score = 3
        score += response_score
        breakdown['response_likelihood'] = response_score
        
        rationale = f"Engagement readiness: {'President\'s Club' if is_presidents_club else 'Standard'} relationship, {'Good' if comm_count >= 3 else 'Limited'} communication indicators, {'Active' if has_website else 'Limited'} online presence"
        
        return {
            'score': score,
            'breakdown': breakdown,
            'rationale': rationale
        }
    
    def calculate_financial_stability(self, contractor: Dict) -> Dict[str, Any]:
        """Calculate financial stability score (0-100)."""
        score = 0
        breakdown = {}
        
        # Business longevity (0-40 points)
        years = contractor.get('years_in_business')
        if years:
            if years >= 30:
                longevity_score = 40
            elif years >= 20:
                longevity_score = 32
            elif years >= 10:
                longevity_score = 24
            elif years >= 5:
                longevity_score = 16
            else:
                longevity_score = 8
        else:
            longevity_score = 5
        score += longevity_score
        breakdown['business_longevity'] = longevity_score
        
        # Certification commitment (0-35 points)
        cert_count = contractor.get('certification_count', 0)
        if cert_count >= 2:
            cert_commit_score = 35
        elif cert_count >= 1:
            cert_commit_score = 20
        else:
            cert_commit_score = 5
        score += cert_commit_score
        breakdown['certification_commitment'] = cert_commit_score
        
        # Award recognition (0-25 points)
        certs = contractor.get('certifications', [])
        certs_lower = [c.lower() for c in certs]
        is_presidents_club = any('president' in c for c in certs_lower)
        
        if is_presidents_club:
            award_score = 25
        elif cert_count > 0:
            award_score = 15
        else:
            award_score = 5
        score += award_score
        breakdown['award_recognition'] = award_score
        
        rationale = f"Financial stability: {years or 'Unknown'} years in business, {cert_count} certifications, {'Award recognition' if is_presidents_club else 'Standard certifications'}"
        
        return {
            'score': score,
            'breakdown': breakdown,
            'rationale': rationale
        }
    
    def calculate_product_fit(self, contractor: Dict, reviews: List[Dict]) -> Dict[str, Any]:
        """Calculate product fit score (0-100)."""
        score = 0
        breakdown = {}
        
        # Quality focus alignment (0-40 points)
        is_quality_focus = contractor.get('signal_quality_focus', False)
        review_text = ' '.join([r.get('text', '') for r in reviews[:10]])
        review_lower = review_text.lower()
        quality_keywords = ['quality', 'premium', 'best', 'excellent', 'top-notch']
        quality_mentions = sum(1 for kw in quality_keywords if kw in review_lower)
        
        if is_quality_focus and quality_mentions >= 3:
            quality_score = 40
        elif is_quality_focus or quality_mentions >= 3:
            quality_score = 25
        elif quality_mentions >= 1:
            quality_score = 15
        else:
            quality_score = 10
        score += quality_score
        breakdown['quality_focus'] = quality_score
        
        # Volume potential (0-35 points)
        is_volume_player = contractor.get('signal_volume_player', False)
        review_count = contractor.get('review_count', 0)
        recent_activity = contractor.get('recent_review_count_90d', 0)
        
        if (is_volume_player and review_count >= 100) or recent_activity >= 10:
            volume_score = 35
        elif is_volume_player or review_count >= 50:
            volume_score = 20
        elif review_count >= 20:
            volume_score = 10
        else:
            volume_score = 5
        score += volume_score
        breakdown['volume_potential'] = volume_score
        
        # Premium product fit (0-25 points)
        certs = contractor.get('certifications', [])
        certs_lower = [c.lower() for c in certs]
        is_master_elite = any('master elite' in c for c in certs_lower)
        
        if is_master_elite and is_quality_focus:
            premium_score = 25
        elif is_master_elite or is_quality_focus:
            premium_score = 15
        else:
            premium_score = 5
        score += premium_score
        breakdown['premium_fit'] = premium_score
        
        rationale = f"Product fit: {'Strong' if is_quality_focus else 'Moderate'} quality focus, {'High' if is_volume_player else 'Standard'} volume potential, {'Premium' if is_master_elite else 'Standard'} product alignment"
        
        return {
            'score': score,
            'breakdown': breakdown,
            'rationale': rationale
        }
    
    def generate_score_rationale(self, score_data: Dict) -> str:
        """Generate human-readable rationale for overall score."""
        overall = score_data['overall_score']
        category = "Exceptional" if overall >= 90 else "Excellent" if overall >= 80 else "Good" if overall >= 70 else "Fair" if overall >= 60 else "Limited"
        
        bh = score_data['business_health']['score']
        mp = score_data['market_position']['score']
        gp = score_data['growth_potential']['score']
        er = score_data['engagement_readiness']['score']
        fs = score_data['financial_stability']['score']
        pf = score_data['product_fit']['score']
        
        rationale = f"This contractor scores {overall:.1f}/100, placing them in the {category} category. "
        
        # Highlight strongest areas
        scores = [('Business Health', bh), ('Market Position', mp), ('Growth Potential', gp), 
                 ('Engagement Readiness', er), ('Financial Stability', fs), ('Product Fit', pf)]
        scores.sort(key=lambda x: x[1], reverse=True)
        
        rationale += f"Strongest areas: {scores[0][0]} ({scores[0][1]:.1f}), {scores[1][0]} ({scores[1][1]:.1f}). "
        
        # Add component rationales
        rationale += f"Business health ({bh:.1f}) reflects {score_data['business_health']['rationale']}. "
        rationale += f"Market position ({mp:.1f}) shows {score_data['market_position']['rationale']}. "
        rationale += f"Growth potential ({gp:.1f}) indicates {score_data['growth_potential']['rationale']}. "
        
        return rationale


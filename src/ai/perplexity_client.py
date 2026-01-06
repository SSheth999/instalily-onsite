"""
Perplexity API Client for AI Insights Generation
================================================
Wrapper for Perplexity API to generate contractor summaries, talking points,
market insights, and industry research.
"""

import os
import json
import httpx
from typing import Optional, Dict, List, Any
from dotenv import load_dotenv

load_dotenv()


class PerplexityClient:
    """Client for interacting with Perplexity API."""
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize Perplexity client.
        
        Args:
            api_key: Perplexity API key. If None, reads from PERPLEXITY_API_KEY env var.
        """
        self.api_key = api_key or os.getenv('PERPLEXITY_API_KEY')
        if not self.api_key:
            raise ValueError("PERPLEXITY_API_KEY not found in environment variables")
        
        self.base_url = "https://api.perplexity.ai/chat/completions"
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
    
    def _call_api(self, messages: List[Dict], model: str = "sonar", **kwargs) -> str:
        """
        Make API call to Perplexity.
        
        Args:
            messages: List of message dicts with role and content
            model: Model to use (online for research, chat for summaries)
            **kwargs: Additional parameters
        
        Returns:
            Response content as string
        """
        payload = {
            "model": model,
            "messages": messages,
            "temperature": kwargs.get("temperature", 0.7),
            "max_tokens": kwargs.get("max_tokens", 2000)
        }
        
        try:
            with httpx.Client(timeout=60.0) as client:
                response = client.post(
                    self.base_url,
                    headers=self.headers,
                    json=payload
                )
                
                # Better error handling
                if response.status_code == 400:
                    error_detail = response.text
                    print(f"Perplexity API 400 Error Details: {error_detail}")
                    # Try to parse error
                    try:
                        error_json = response.json()
                        print(f"Error JSON: {error_json}")
                    except:
                        pass
                
                response.raise_for_status()
                result = response.json()
                return result["choices"][0]["message"]["content"]
        except httpx.HTTPStatusError as e:
            print(f"Error calling Perplexity API: {e}")
            print(f"Response status: {e.response.status_code}")
            print(f"Response text: {e.response.text[:500]}")
            raise
        except Exception as e:
            print(f"Error calling Perplexity API: {e}")
            raise
    
    def generate_contractor_summary(
        self, 
        contractor_data: Dict, 
        reviews: List[Dict],
        market_data: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Generate AI summary of contractor.
        
        Args:
            contractor_data: Contractor information (name, location, certifications, etc.)
            reviews: List of review dicts with text, author, date
            market_data: Optional market context
        
        Returns:
            Dict with summary, key_strengths, business_model, customer_base
        """
        # Prepare context
        reviews_text = "\n".join([
            f"- {r.get('text', '')[:200]}... ({r.get('author', 'Unknown')}, {r.get('date', 'Unknown')})"
            for r in reviews[:10]
        ])
        
        certs = ", ".join(contractor_data.get('certifications', []))
        about = contractor_data.get('about', '')[:500] if contractor_data.get('about') else 'No description available'
        
        prompt = f"""Generate a comprehensive 2-3 paragraph summary for a roofing contractor sales intelligence report.

Contractor Information:
- Name: {contractor_data.get('name', 'Unknown')}
- Location: {contractor_data.get('city', '')}, {contractor_data.get('state', '')}
- Years in Business: {contractor_data.get('years_in_business', 'Unknown')}
- Rating: {contractor_data.get('rating', 'N/A')}/5.0
- Review Count: {contractor_data.get('review_count', 0)}
- Certifications: {certs if certs else 'None'}
- About: {about}

Recent Customer Reviews:
{reviews_text if reviews_text else 'No reviews available'}

Market Context:
- Lead Tier: {contractor_data.get('lead_tier', 'Unknown')}
- Lead Score: {contractor_data.get('lead_score', 'N/A')}/100

Please provide:
1. A 2-3 paragraph summary highlighting:
   - Key strengths and differentiators
   - Business model and customer base
   - Growth trajectory and market position
   - Notable achievements or certifications

2. A list of 3-5 key strengths (bullet points)

3. Business model description (1-2 sentences)

4. Customer base description (1-2 sentences)

Format your response as JSON:
{{
  "summary": "2-3 paragraph summary text",
  "key_strengths": ["strength 1", "strength 2", ...],
  "business_model": "description",
  "customer_base": "description"
}}"""
        
        messages = [
            {
                "role": "system",
                "content": "You are a sales intelligence analyst specializing in roofing contractor analysis. Provide concise, actionable insights."
            },
            {
                "role": "user",
                "content": prompt
            }
        ]
        
        response = self._call_api(messages, model="sonar", temperature=0.7)
        
        # Parse JSON response
        try:
            # Remove markdown code blocks if present
            if "```json" in response:
                response = response.split("```json")[1].split("```")[0].strip()
            elif "```" in response:
                response = response.split("```")[1].split("```")[0].strip()
            
            return json.loads(response)
        except json.JSONDecodeError:
            # Fallback: extract summary from text
            return {
                "summary": response[:1000],
                "key_strengths": [],
                "business_model": "Not specified",
                "customer_base": "Not specified"
            }
    
    def generate_talking_points(
        self,
        contractor_data: Dict,
        reviews: List[Dict],
        lead_tier: str,
        evaluation_score: Optional[Dict] = None
    ) -> List[Dict[str, Any]]:
        """
        Generate personalized engagement talking points.
        
        Args:
            contractor_data: Contractor information
            reviews: List of reviews
            lead_tier: Lead tier (Platinum, Gold, Silver, Bronze)
            evaluation_score: Optional evaluation score breakdown
        
        Returns:
            List of talking point dicts with category, point, rationale, confidence
        """
        reviews_text = "\n".join([
            f"- {r.get('text', '')[:200]}..."
            for r in reviews[:10]
        ])
        
        certs = ", ".join(contractor_data.get('certifications', []))
        signals = []
        if contractor_data.get('signal_quality_focus'):
            signals.append("Quality focus")
        if contractor_data.get('signal_volume_player'):
            signals.append("Volume player")
        if contractor_data.get('signal_relationship_driven'):
            signals.append("Relationship-driven")
        if contractor_data.get('signal_expansion'):
            signals.append("Expansion signals")
        
        prompt = f"""Generate 5-7 personalized talking points for a sales representative to use when engaging with this roofing contractor.

Contractor: {contractor_data.get('name', 'Unknown')}
Location: {contractor_data.get('city', '')}, {contractor_data.get('state', '')}
Lead Tier: {lead_tier}
Rating: {contractor_data.get('rating', 'N/A')}/5.0 ({contractor_data.get('review_count', 0)} reviews)
Certifications: {certs if certs else 'None'}
Years in Business: {contractor_data.get('years_in_business', 'Unknown')}

Business Signals: {', '.join(signals) if signals else 'None detected'}

Customer Reviews Themes:
{reviews_text[:1000] if reviews_text else 'No reviews'}

Generate talking points that are:
- Actionable and specific
- Based on the contractor's actual profile and reviews
- Categorized (e.g., "Quality Focus", "Relationship Building", "Growth Opportunity")
- Include rationale explaining why this point is relevant
- Include confidence level (high/medium/low)

Format as JSON array:
[
  {{
    "category": "Category name",
    "point": "Specific talking point text",
    "rationale": "Why this is relevant based on the data",
    "confidence": "high|medium|low"
  }},
  ...
]"""
        
        messages = [
            {
                "role": "system",
                "content": "You are a sales strategy expert. Generate actionable, personalized talking points for sales representatives."
            },
            {
                "role": "user",
                "content": prompt
            }
        ]
        
        # Use sonar model for talking points
        response = self._call_api(messages, model="sonar", temperature=0.8)
        
        try:
            if "```json" in response:
                response = response.split("```json")[1].split("```")[0].strip()
            elif "```" in response:
                response = response.split("```")[1].split("```")[0].strip()
            
            return json.loads(response)
        except json.JSONDecodeError:
            # Fallback: generate basic talking points
            return [
                {
                    "category": "General",
                    "point": f"Reference their {contractor_data.get('years_in_business', 'long')} years in business",
                    "rationale": "Longevity indicates stability",
                    "confidence": "medium"
                }
            ]
    
    def generate_market_insights(
        self,
        market_data: Dict,
        contractors: List[Dict]
    ) -> Dict[str, Any]:
        """
        Generate market-level analysis and insights.
        
        Args:
            market_data: Market summary data (state, city, contractor_count, etc.)
            contractors: List of contractors in the market
        
        Returns:
            Dict with market trends, competitive positioning, opportunities
        """
        contractor_summary = f"Total contractors: {market_data.get('contractor_count', 0)}\n"
        contractor_summary += f"Average rating: {market_data.get('avg_rating', 'N/A')}\n"
        contractor_summary += f"Total reviews: {market_data.get('total_reviews', 0)}\n"
        contractor_summary += f"Platinum leads: {market_data.get('platinum_leads', 0)}\n"
        contractor_summary += f"Gold leads: {market_data.get('gold_leads', 0)}\n"
        contractor_summary += f"Master Elite contractors: {market_data.get('master_elite_count', 0)}\n"
        
        prompt = f"""Analyze the roofing contractor market in {market_data.get('city', '')}, {market_data.get('state', '')} and provide market intelligence insights.

Market Data:
{contractor_summary}

Market Opportunity Score: {market_data.get('market_opportunity_score', 'N/A')}

Provide analysis covering:
1. Market Trends: Overall market health, saturation level, competition intensity
2. Competitive Positioning: How this market compares to others
3. Opportunities: Geographic areas with high potential, market gaps
4. Industry Insights: Regional trends, seasonal patterns, customer preferences

Format as JSON:
{{
  "market_trends": "Analysis of market health and trends",
  "competitive_positioning": "How this market compares",
  "opportunities": ["opportunity 1", "opportunity 2", ...],
  "industry_insights": "Regional and seasonal insights"
}}"""
        
        messages = [
            {
                "role": "system",
                "content": "You are a market intelligence analyst specializing in roofing industry analysis."
            },
            {
                "role": "user",
                "content": prompt
            }
        ]
        
        response = self._call_api(messages, model="sonar", temperature=0.7)
        
        try:
            if "```json" in response:
                response = response.split("```json")[1].split("```")[0].strip()
            elif "```" in response:
                response = response.split("```")[1].split("```")[0].strip()
            
            return json.loads(response)
        except json.JSONDecodeError:
            return {
                "market_trends": response[:500],
                "competitive_positioning": "Analysis unavailable",
                "opportunities": [],
                "industry_insights": "Insights unavailable"
            }
    
    def research_industry_trends(
        self,
        location: str,
        market_data: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Research industry trends using web-enhanced model.
        
        Args:
            location: Location string (city, state)
            market_data: Optional market context
        
        Returns:
            Dict with industry trends, seasonal patterns, material preferences
        """
        prompt = f"""Research current roofing industry trends and patterns for {location}.

Focus on:
1. Regional trends and preferences
2. Seasonal patterns and demand cycles
3. Popular materials and product preferences
4. Customer expectations and buying behaviors
5. Market growth indicators

Provide recent, web-sourced information about the roofing industry in this region."""
        
        messages = [
            {
                "role": "system",
                "content": "You are a research analyst. Use web search to find current industry trends."
            },
            {
                "role": "user",
                "content": prompt
            }
        ]
        
        response = self._call_api(messages, model="llama-3.1-sonar-large-128k-online", temperature=0.7, max_tokens=1500)
        
        return {
            "trends": response,
            "location": location,
            "source": "web-enhanced"
        }


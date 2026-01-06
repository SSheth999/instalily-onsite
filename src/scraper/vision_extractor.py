"""
Vision-based web scraping using GPT-4 Vision API
Useful for complex layouts, visual elements, or when traditional scraping fails
"""

import base64
import os
from typing import Optional, List, Dict, Any
from pathlib import Path
from openai import OpenAI
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time


class VisionExtractor:
    """
    Extract data from web pages using GPT-4 Vision API.
    Takes screenshots and uses vision model to understand page structure.
    """
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize vision extractor.
        
        Args:
            api_key: OpenAI API key. If None, reads from OPENAI_API_KEY env var.
        """
        api_key = api_key or os.getenv('OPENAI_API_KEY')
        if not api_key:
            raise ValueError("OpenAI API key required. Set OPENAI_API_KEY env var or pass api_key parameter.")
        
        self.client = OpenAI(api_key=api_key)
        self.model = "gpt-4o"  # or "gpt-4-vision-preview"
    
    def take_screenshot(self, driver: webdriver.Chrome, element: Optional[Any] = None) -> bytes:
        """
        Take screenshot of page or specific element.
        
        Args:
            driver: Selenium WebDriver instance
            element: Optional WebElement to screenshot. If None, screenshots entire page.
        
        Returns:
            Screenshot as bytes
        """
        if element:
            return element.screenshot_as_png
        else:
            return driver.get_screenshot_as_png()
    
    def encode_image(self, image_bytes: bytes) -> str:
        """Encode image bytes to base64 string."""
        return base64.b64encode(image_bytes).decode('utf-8')
    
    def extract_reviews_from_screenshot(
        self, 
        image_bytes: bytes, 
        contractor_name: str
    ) -> List[Dict[str, str]]:
        """
        Extract reviews from a screenshot of the reviews section.
        
        Args:
            image_bytes: Screenshot of reviews section
            contractor_name: Name of contractor for context
        
        Returns:
            List of review dictionaries with 'text', 'author', 'date'
        """
        base64_image = self.encode_image(image_bytes)
        
        prompt = f"""Analyze this screenshot of a contractor reviews section for {contractor_name}.

Extract all unique customer reviews. Each review should have:
- Review text (the quoted or unquoted review content)
- Author initials (format like "R.A" or "K.P")
- Date (format like "Sep 23, 2025" or "Oct 30, 2025")

Return ONLY a JSON array of reviews in this exact format:
[
  {{
    "text": "Review text here...",
    "author": "R.A",
    "date": "Sep 23, 2025"
  }},
  ...
]

Important:
- Extract ONLY unique reviews (no duplicates)
- Extract the full review text, not truncated versions
- Match author initials and dates exactly as shown
- Return valid JSON only, no markdown or explanations
"""
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": prompt
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/png;base64,{base64_image}"
                                }
                            }
                        ]
                    }
                ],
                max_tokens=2000,
                temperature=0.1  # Low temperature for consistent extraction
            )
            
            # Parse JSON response
            import json
            content = response.choices[0].message.content.strip()
            
            # Remove markdown code blocks if present
            if content.startswith("```json"):
                content = content[7:]
            if content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]
            
            reviews = json.loads(content.strip())
            
            # Validate and clean reviews
            validated_reviews = []
            seen_texts = set()
            
            for review in reviews:
                if not isinstance(review, dict):
                    continue
                
                text = review.get('text', '').strip()
                author = review.get('author', '').strip()
                date = review.get('date', '').strip()
                
                if text and author and date:
                    # Deduplicate
                    text_key = text[:150].lower()
                    if text_key not in seen_texts:
                        validated_reviews.append({
                            'text': text,
                            'author': author,
                            'date': date
                        })
                        seen_texts.add(text_key)
            
            return validated_reviews
            
        except Exception as e:
            print(f"      Vision extraction error: {e}")
            return []
    
    def extract_contractor_details_from_screenshot(
        self,
        image_bytes: bytes,
        contractor_name: str
    ) -> Dict[str, Any]:
        """
        Extract contractor details from a full profile page screenshot.
        
        Args:
            image_bytes: Screenshot of contractor profile page
            contractor_name: Name of contractor
        
        Returns:
            Dictionary with extracted fields
        """
        base64_image = self.encode_image(image_bytes)
        
        prompt = f"""Analyze this screenshot of a contractor profile page for {contractor_name}.

Extract the following information:
- Rating (number like 4.9 or 5.0)
- Review count (number in parentheses like (50) or (350))
- Full address (street, city, state, zip)
- Phone number
- Website URL (if visible)
- About section text
- Certifications (like "GAF Master Elite", "President's Club Award")
- Years in Business (if visible, format like "Since 2009")
- Number of Employees (if visible)

Return ONLY valid JSON in this format:
{{
  "rating": 4.9,
  "review_count": 350,
  "full_address": "50 Galesi Dr, Wayne NJ, 07470 USA",
  "phone": "(862) 529-5991",
  "website": "https://example.com",
  "about": "About text here...",
  "certifications": ["GAF Master Elite", "President's Club Award"],
  "years_in_business": "Since 2009",
  "employee_count": "More than 5"
}}

If a field is not visible, use null. Return valid JSON only, no markdown.
"""
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": prompt
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/png;base64,{base64_image}"
                                }
                            }
                        ]
                    }
                ],
                max_tokens=1500,
                temperature=0.1
            )
            
            import json
            content = response.choices[0].message.content.strip()
            
            # Remove markdown code blocks if present
            if content.startswith("```json"):
                content = content[7:]
            if content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]
            
            return json.loads(content.strip())
            
        except Exception as e:
            print(f"      Vision extraction error: {e}")
            return {}
    
    def extract_reviews_section_only(
        self,
        driver: webdriver.Chrome,
        contractor_name: str
    ) -> List[Dict[str, str]]:
        """
        Take screenshot of reviews section only and extract reviews.
        
        Args:
            driver: Selenium WebDriver
            contractor_name: Name of contractor
        
        Returns:
            List of review dictionaries
        """
        try:
            # Find Reviews section
            reviews_heading = WebDriverWait(driver, 5).until(
                EC.presence_of_element_located((By.XPATH, '//*[contains(text(), "Reviews")]'))
            )
            
            # Find the reviews container
            reviews_container = reviews_heading.find_element(By.XPATH, './ancestor::*[contains(@class, "section") or contains(@class, "container")][1]')
            
            # Scroll to reviews section
            driver.execute_script("arguments[0].scrollIntoView(true);", reviews_container)
            time.sleep(1)
            
            # Take screenshot of reviews section
            screenshot = reviews_container.screenshot_as_png
            
            # Extract using vision
            return self.extract_reviews_from_screenshot(screenshot, contractor_name)
            
        except Exception as e:
            print(f"      Could not extract reviews section: {e}")
            return []


# Example usage function
def extract_reviews_with_vision(
    driver: webdriver.Chrome,
    contractor_name: str,
    api_key: Optional[str] = None
) -> List[Dict[str, str]]:
    """
    Convenience function to extract reviews using vision API.
    
    Args:
        driver: Selenium WebDriver instance
        contractor_name: Name of contractor
        api_key: OpenAI API key (optional, uses env var if not provided)
    
    Returns:
        List of review dictionaries
    """
    extractor = VisionExtractor(api_key=api_key)
    return extractor.extract_reviews_section_only(driver, contractor_name)


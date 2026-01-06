"""
GAF Contractor Scraper for Sales Intelligence
==============================================
Scrapes roofing contractor data from GAF's directory.

Profile URL pattern:
https://www.gaf.com/en-us/roofing-contractors/residential/usa/{state}/{city}/{company-name}-{id}

Usage:
    python -m src.scraper.gaf_scraper --zip 10013 --distance 25 --output contractors.json

Requirements:
    pip install selenium
"""

import argparse
import json
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, List
from dataclasses import dataclass, asdict, field

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.common.exceptions import TimeoutException, NoSuchElementException


# =============================================================================
# DATA MODELS
# =============================================================================

@dataclass 
class Contractor:
    # Identity
    name: str
    gaf_id: Optional[str] = None
    
    # Location
    full_address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip_code: Optional[str] = None
    
    # Contact
    phone: Optional[str] = None
    website: Optional[str] = None
    
    # Business Profile
    about: Optional[str] = None
    
    # Ratings
    rating: Optional[float] = None
    review_count: Optional[int] = None
    
    # Certifications & Awards
    certifications: List[str] = field(default_factory=list)
    
    # Reviews
    reviews: List[dict] = field(default_factory=list)
    
    # Metadata
    profile_url: Optional[str] = None
    scraped_at: Optional[str] = None


# =============================================================================
# PARSING HELPERS
# =============================================================================

def clean(text: Optional[str]) -> Optional[str]:
    """Clean and normalize whitespace."""
    if not text:
        return None
    return ' '.join(text.split()).strip()


def parse_address(text: str) -> dict:
    """
    Parse address formats like:
    - '1998 Hillside Ave, New Hyde Park NY, 11040 USA'
    - '50 Galesi Dr, Wayne NJ, 07470 USA'
    
    Format: street, city state, zip USA
    """
    result = {'city': None, 'state': None, 'zip': None}
    if not text:
        return result
    
    # ZIP code (5 digits)
    zip_match = re.search(r'\b(\d{5})\b', text)
    if zip_match:
        result['zip'] = zip_match.group(1)
    
    # State (2 uppercase letters, typically before ZIP)
    state_match = re.search(r'\b([A-Z]{2})\b(?=\s*,?\s*\d{5})', text)
    if state_match:
        result['state'] = state_match.group(1)
    
    # City: between first comma and state
    parts = text.split(',')
    if len(parts) >= 2:
        city_state_part = parts[1].strip()
        # Extract city by removing state and any trailing comma/space
        city_match = re.match(r'^([A-Za-z\s]+?)\s+[A-Z]{2}', city_state_part)
        if city_match:
            result['city'] = city_match.group(1).strip()
        else:
            # Fallback: if no state found, take everything before any trailing comma
            city_match = re.match(r'^([A-Za-z\s]+)', city_state_part)
            if city_match:
                result['city'] = city_match.group(1).strip()
    
    return result


def is_contractor_profile_url(url: str) -> bool:
    """
    Check if URL matches contractor profile pattern:
    /roofing-contractors/residential/usa/{state}/{city}/{name}-{id}
    or variations like:
    /roofing-contractors/residential/usa/{state}/{city}/{name}
    """
    if not url:
        return False
    url_lower = url.lower()
    
    # Must have the base path
    if '/roofing-contractors/residential/usa/' not in url_lower:
        return False
    
    # Skip if it's the search page itself
    if '?postalcode=' in url_lower or '?distance=' in url_lower:
        return False
    
    # Pattern 1: /usa/{2-letter-state}/{city}/{name}-{id} (with ID at end)
    pattern1 = r'/roofing-contractors/residential/usa/[a-z]{2}/[^/]+/[^/]+-\d+'
    if re.search(pattern1, url_lower):
        return True
    
    # Pattern 2: /usa/{2-letter-state}/{city}/{name} (without ID, but has 3+ path segments)
    pattern2 = r'/roofing-contractors/residential/usa/[a-z]{2}/[^/]+/[^/]+(?:/|$)'
    if re.search(pattern2, url_lower):
        # Make sure it's not just /usa/state/city (need at least 4 segments: /residential/usa/state/city/name)
        parts = [p for p in url_lower.split('/') if p]
        if 'roofing-contractors' in parts and 'residential' in parts and 'usa' in parts:
            usa_index = parts.index('usa')
            # After 'usa', we need at least state, city, and name (3 more parts)
            if len(parts) >= usa_index + 4:
                return True
    
    return False


def extract_gaf_id_from_url(url: str) -> Optional[str]:
    """Extract contractor ID from URL like .../preferred-exterior-corp-1004859"""
    match = re.search(r'-(\d+)$', url)
    return match.group(1) if match else None


# =============================================================================
# SCRAPER
# =============================================================================

class GAFScraper:
    """
    Two-stage scraper:
    1. Search results → Collect profile URLs
    2. Profile pages → Extract all data
    """
    
    BASE_URL = "https://www.gaf.com/en-us/roofing-contractors/residential"
    
    def __init__(self, headless: bool = True, delay: float = 2.0):
        self.headless = headless
        self.delay = delay
        self.driver = None
    
    def __enter__(self):
        chrome_options = Options()
        if self.headless:
            chrome_options.add_argument('--headless')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_argument('--window-size=1920,1080')
        chrome_options.add_argument('user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
        
        # Remove webdriver property
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        
        self.driver = webdriver.Chrome(options=chrome_options)
        self.driver.set_page_load_timeout(30)
        
        # Execute script to remove webdriver property
        self.driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
            'source': '''
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                });
            '''
        })
        
        return self
    
    def __exit__(self, *args):
        if self.driver:
            self.driver.quit()
    
    def scrape(self, zip_code: str, distance: int = 25) -> List[Contractor]:
        """Main entry point."""
        print(f"\n{'='*60}")
        print(f"  GAF Contractor Scraper")
        print(f"  ZIP: {zip_code} | Radius: {distance} mi")
        print(f"{'='*60}\n")
        
        # Stage 1: Get all profile URLs
        print("[1/2] Collecting contractor URLs...")
        profile_urls = self._collect_profile_urls(zip_code, distance)
        print(f"      Total: {len(profile_urls)} contractors found\n")
        
        if not profile_urls:
            try:
                self.driver.save_screenshot('debug_no_results.png')
                print("      ERROR: No results. Screenshot saved.")
            except:
                pass
            return []
        
        # Stage 2: Scrape each profile
        print("[2/2] Scraping contractor profiles...")
        contractors = []
        
        for i, url in enumerate(profile_urls, 1):
            print(f"      [{i:3d}/{len(profile_urls)}] ", end="", flush=True)
            try:
                contractor = self._scrape_profile(url)
                if contractor:
                    contractors.append(contractor)
                    display_name = (contractor.name or "Unknown")[:40]
                    print(f"{display_name:<40} ✓")
                else:
                    print(f"{'(parse failed)':<40} ✗")
            except Exception as e:
                print(f"{'ERROR':<40} ✗ {str(e)[:20]}")
            
            time.sleep(self.delay)
        
        print(f"\n{'='*60}")
        print(f"  Done: {len(contractors)}/{len(profile_urls)} scraped")
        print(f"{'='*60}\n")
        
        return contractors
    
    # -------------------------------------------------------------------------
    # Stage 1: Collect Profile URLs
    # -------------------------------------------------------------------------
    
    def _collect_profile_urls(self, zip_code: str, distance: int) -> List[str]:
        """Get all contractor profile URLs from search results."""
        all_urls = []
        
        # Navigate to the base search page
        print(f"      Navigating to: {self.BASE_URL}")
        self.driver.get(self.BASE_URL)
        time.sleep(3)
        
        # Dismiss cookie consent banner if present
        print(f"      Checking for cookie consent banner...")
        cookie_selectors = [
            (By.ID, 'onetrust-accept-btn-handler'),
            (By.CSS_SELECTOR, '[id*="onetrust"] button'),
            (By.XPATH, '//button[contains(text(), "Accept")]'),
            (By.XPATH, '//button[contains(text(), "I Accept")]'),
            (By.XPATH, '//button[contains(text(), "Accept All")]'),
            (By.CSS_SELECTOR, '#onetrust-policy-text + button'),
        ]
        
        for by, selector in cookie_selectors:
            try:
                cookie_btn = WebDriverWait(self.driver, 3).until(
                    EC.element_to_be_clickable((by, selector))
                )
                print(f"      Found cookie banner, dismissing...")
                # Use JavaScript click to avoid interception
                self.driver.execute_script("arguments[0].click();", cookie_btn)
                time.sleep(2)
                break
            except (TimeoutException, NoSuchElementException):
                continue
        
        # Also try to hide the banner if it's still there
        try:
            self.driver.execute_script("""
                var banner = document.getElementById('onetrust-policy-text');
                if (banner) {
                    banner.style.display = 'none';
                }
                var container = document.getElementById('onetrust-banner-sdk');
                if (container) {
                    container.style.display = 'none';
                }
            """)
        except:
            pass
        
        time.sleep(1)
        
        # Find and interact with the zip code input field
        print(f"      Looking for zip code input field...")
        
        zip_input = None
        zip_selectors = [
            (By.CSS_SELECTOR, 'input[placeholder*="Zip Code" i]'),
            (By.CSS_SELECTOR, 'input[placeholder*="zip" i]'),
            (By.CSS_SELECTOR, 'input[placeholder*="Postal Code" i]'),
            (By.CSS_SELECTOR, 'input[name*="zip" i]'),
            (By.CSS_SELECTOR, 'input[id*="zip" i]'),
            (By.NAME, 'zip'),
            (By.ID, 'zip'),
        ]
        
        for by, selector in zip_selectors:
            try:
                zip_input = WebDriverWait(self.driver, 5).until(
                    EC.presence_of_element_located((by, selector))
                )
                print(f"      Found zip input with selector: {selector}")
                break
            except TimeoutException:
                continue
        
        if zip_input:
            # Fill in the zip code using JavaScript to avoid click interception
            print(f"      Entering zip code: {zip_code}")
            try:
                # Scroll element into view
                self.driver.execute_script("arguments[0].scrollIntoView(true);", zip_input)
                time.sleep(0.5)
                # Use JavaScript to set value
                self.driver.execute_script("arguments[0].value = arguments[1];", zip_input, zip_code)
                # Trigger input events
                self.driver.execute_script("""
                    arguments[0].dispatchEvent(new Event('input', { bubbles: true }));
                    arguments[0].dispatchEvent(new Event('change', { bubbles: true }));
                """, zip_input)
                time.sleep(1)
            except:
                # Fallback to regular method
                try:
                    zip_input.click()
                    time.sleep(0.5)
                    zip_input.clear()
                    zip_input.send_keys(zip_code)
                    time.sleep(1)
                except:
                    # Last resort: JavaScript click
                    self.driver.execute_script("arguments[0].click();", zip_input)
                    time.sleep(0.5)
                    zip_input.clear()
                    zip_input.send_keys(zip_code)
                    time.sleep(1)
            
            # Find and click the submit button
            submit_selectors = [
                (By.XPATH, '//button[contains(text(), "Get started")]'),
                (By.XPATH, '//button[contains(text(), "Get Started")]'),
                (By.CSS_SELECTOR, 'button[type="submit"]'),
                (By.XPATH, '//button[contains(text(), "Search")]'),
            ]
            
            submit_button = None
            for by, selector in submit_selectors:
                try:
                    submit_button = self.driver.find_element(by, selector)
                    if submit_button.is_displayed():
                        print(f"      Found submit button: {selector}")
                        break
                except NoSuchElementException:
                    continue
            
            if submit_button:
                print(f"      Clicking submit button...")
                try:
                    # Try regular click first
                    submit_button.click()
                except:
                    # Use JavaScript click if intercepted
                    self.driver.execute_script("arguments[0].click();", submit_button)
            else:
                # Try pressing Enter
                print(f"      Pressing Enter on zip input...")
                try:
                    zip_input.send_keys(Keys.RETURN)
                except:
                    # Use JavaScript to submit
                    self.driver.execute_script("arguments[0].form.submit();", zip_input)
            
            time.sleep(3)
        else:
            print(f"      WARNING: Could not find zip code input field")
            return []
        
        # Wait for results to load
        print(f"      Waiting for contractor results to load...")
        time.sleep(5)
        
        # Scroll to trigger lazy loading
        self.driver.execute_script('window.scrollTo(0, 500);')
        time.sleep(2)
        self.driver.execute_script('window.scrollTo(0, 1000);')
        time.sleep(2)
        self.driver.execute_script('window.scrollTo(0, document.body.scrollHeight);')
        time.sleep(2)
        
        # Debug: Check page title and URL
        page_title = self.driver.title
        current_url = self.driver.current_url
        print(f"      Page title: {page_title}")
        print(f"      Current URL: {current_url}")
        
        page_num = 1
        while True:
            print(f"      Page {page_num}...", end=" ", flush=True)
            
            # Wait a bit more for dynamic content and scroll to load all results
            time.sleep(2)
            # Scroll multiple times to trigger lazy loading
            for scroll_pos in [500, 1000, 1500, 2000]:
                self.driver.execute_script(f'window.scrollTo(0, {scroll_pos});')
                time.sleep(1)
            self.driver.execute_script('window.scrollTo(0, document.body.scrollHeight);')
            time.sleep(2)
            self.driver.execute_script('window.scrollTo(0, 0);')
            time.sleep(1)
            
            page_urls = []
            
            # Strategy 1: Look for "Request a Quote" buttons - these are in contractor cards
            try:
                quote_buttons = self.driver.find_elements(By.XPATH, '//button[contains(text(), "Request a Quote")] | //a[contains(text(), "Request a Quote")]')
                for button in quote_buttons:
                    try:
                        # Find the parent container (contractor card)
                        parent = button.find_element(By.XPATH, './ancestor::*[contains(@class, "contractor") or contains(@class, "card") or contains(@class, "result") or contains(@class, "listing")][1]')
                        # Look for all links in the parent container
                        links = parent.find_elements(By.TAG_NAME, 'a')
                        for link in links:
                            href = link.get_attribute('href')
                            if href:
                                if href.startswith('/'):
                                    href = f"https://www.gaf.com{href}"
                                if is_contractor_profile_url(href):
                                    page_urls.append(href)
                    except:
                        # If parent lookup fails, try clicking the button to see where it goes
                        try:
                            original_url = self.driver.current_url
                            self.driver.execute_script("arguments[0].click();", button)
                            time.sleep(1)
                            new_url = self.driver.current_url
                            if new_url != original_url and is_contractor_profile_url(new_url):
                                page_urls.append(new_url)
                            self.driver.back()
                            time.sleep(1)
                        except:
                            pass
            except:
                pass
            
            # Strategy 2: Look for contractor cards/containers
            card_selectors = [
                '[class*="contractor"]',
                '[class*="Contractor"]',
                '[class*="card"]',
                '[class*="Card"]',
                '[data-contractor]',
                '[class*="result"]',
                '[class*="listing"]',
            ]
            
            contractor_elements = []
            for selector in card_selectors:
                try:
                    elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    contractor_elements.extend(elements)
                except:
                    continue
            
            print(f"Found {len(contractor_elements)} potential contractor elements", end=" ")
            
            # Extract URLs from contractor elements
            for element in contractor_elements:
                try:
                    # Look for links inside the element
                    links = element.find_elements(By.TAG_NAME, 'a')
                    for link in links:
                        href = link.get_attribute('href')
                        if href:
                            if href.startswith('/'):
                                href = f"https://www.gaf.com{href}"
                            if is_contractor_profile_url(href):
                                page_urls.append(href)
                    
                    # Check data attributes
                    data_attrs = ['data-url', 'data-href', 'data-link']
                    for attr in data_attrs:
                        data_url = element.get_attribute(attr)
                        if data_url:
                            if data_url.startswith('/'):
                                data_url = f"https://www.gaf.com{data_url}"
                            if is_contractor_profile_url(data_url):
                                page_urls.append(data_url)
                except:
                    continue
            
            # Strategy 2: Look for all links on the page
            try:
                links = self.driver.find_elements(By.TAG_NAME, 'a')
                for link in links:
                    href = link.get_attribute('href')
                    if href and is_contractor_profile_url(href):
                        page_urls.append(href)
            except:
                pass
            
            # Strategy 3: Extract from page HTML
            try:
                page_html = self.driver.page_source
                html_url_pattern = r'["\']([^"\']*roofing-contractors/residential/usa/[a-z]{2}/[^"\']*)["\']'
                html_urls = re.findall(html_url_pattern, page_html, re.IGNORECASE)
                for url in html_urls:
                    if url.startswith('/'):
                        url = f"https://www.gaf.com{url}"
                    if is_contractor_profile_url(url):
                        page_urls.append(url)
            except:
                pass
            
            # Dedupe
            page_urls = list(set(page_urls))
            all_urls.extend(page_urls)
            
            if not page_urls:
                print(f"\n      DEBUG: No contractor URLs found. Checking page structure...")
                try:
                    body_text = self.driver.find_element(By.TAG_NAME, 'body').text
                    print(f"      Page text sample (first 500 chars): {body_text[:500]}")
                except:
                    pass
            
            print(f"found {len(page_urls)} contractors")
            
            # Check if we've seen all results (look for "Showing X - Y of Z results")
            try:
                results_text = self.driver.find_element(By.TAG_NAME, 'body').text
                # Look for pattern like "Showing 1 - 10 of 86 results"
                results_match = re.search(r'Showing\s+\d+\s*-\s*(\d+)\s+of\s+(\d+)\s+results', results_text, re.IGNORECASE)
                if results_match:
                    current_end = int(results_match.group(1))
                    total_results = int(results_match.group(2))
                    print(f"      Progress: {current_end}/{total_results} results")
                    
                    # If we've reached the end, stop
                    if current_end >= total_results:
                        print(f"      Reached end: {current_end}/{total_results}")
                        break
            except:
                pass
            
            # Try to go to next page
            has_next = self._click_next_page()
            if not has_next:
                print(f"      No more pages found")
                break
            
            page_num += 1
            time.sleep(self.delay)
            
            # Safety limit - don't go beyond 20 pages
            if page_num > 20:
                print(f"      Reached page limit (20)")
                break
        
        # Final deduplication
        return list(dict.fromkeys(all_urls))
    
    def _click_next_page(self) -> bool:
        """Click next page if available."""
        # Wait a bit for page to stabilize
        time.sleep(1)
        
        # Try multiple strategies to find next button
        next_selectors = [
            (By.XPATH, '//button[contains(text(), "Next")]'),
            (By.XPATH, '//a[contains(text(), "Next")]'),
            (By.CSS_SELECTOR, '[aria-label="Next"]'),
            (By.CSS_SELECTOR, '[aria-label="next page"]'),
            (By.XPATH, '//button[contains(text(), "›")]'),
            (By.XPATH, '//a[contains(@aria-label, "Next")]'),
            (By.CSS_SELECTOR, 'button[aria-label*="next" i]'),
            (By.CSS_SELECTOR, 'a[aria-label*="next" i]'),
        ]
        
        for by, selector in next_selectors:
            try:
                btn = self.driver.find_element(by, selector)
                if btn.is_displayed() and btn.is_enabled():
                    # Check if button is disabled
                    disabled = btn.get_attribute('disabled') or btn.get_attribute('aria-disabled')
                    if disabled == 'true':
                        continue
                    # Use JavaScript click to avoid interception
                    self.driver.execute_script("arguments[0].click();", btn)
                    time.sleep(3)  # Wait for page to load
                    return True
            except:
                continue
        
        # Try to find pagination and click next page number
        try:
            # Look for current page indicator and next page number
            current_page_els = self.driver.find_elements(By.CSS_SELECTOR, '[class*="pagination"] [class*="active"], [class*="current"]')
            if current_page_els:
                current_page = current_page_els[0]
                # Try to find next sibling that's a number
                try:
                    next_page = current_page.find_element(By.XPATH, './following-sibling::*[1]')
                    if next_page and next_page.text.isdigit():
                        self.driver.execute_script("arguments[0].click();", next_page)
                        time.sleep(3)
                        return True
                except:
                    pass
        except:
            pass
        
        return False
    
    # -------------------------------------------------------------------------
    # Stage 2: Scrape Profile Page
    # -------------------------------------------------------------------------
    
    def _scrape_profile(self, url: str) -> Optional[Contractor]:
        """
        Extract all data from contractor profile page.
        """
        self.driver.get(url)
        time.sleep(2)
        
        contractor = Contractor(
            name="Unknown",
            profile_url=url,
            gaf_id=extract_gaf_id_from_url(url),
            scraped_at=datetime.now(timezone.utc).isoformat()
        )
        
        # Get page text for regex parsing
        try:
            page_text = self.driver.find_element(By.TAG_NAME, 'body').text
        except:
            return None
        
        # ===== NAME =====
        try:
            # Try multiple selectors for name
            name_selectors = [
                (By.TAG_NAME, 'h1'),
                (By.CSS_SELECTOR, '[class*="contractor-name"]'),
                (By.CSS_SELECTOR, '[class*="business-name"]'),
            ]
            for by, selector in name_selectors:
                try:
                    name_el = self.driver.find_element(by, selector)
                    name_text = clean(name_el.text)
                    if name_text and name_text != "Unknown":
                        contractor.name = name_text
                        break
                except:
                    continue
        except:
            pass
        
        # ===== RATING & REVIEW COUNT =====
        # Try to find rating in structured format first
        try:
            # Look for rating near the company name or in header
            # Pattern: "4.9 (350)" or "5 (112)" or "★★★★★ 5.0 (449)" or "5.0(449)"
            rating_patterns = [
                r'(\d+\.?\d*)\s*\((\d+)\)',  # "4.9 (350)"
                r'(\d+\.?\d*)\((\d+)\)',     # "5.0(449)" no space
                r'(\d+\.?\d*)\s*\((\d+)\)\s*See reviews',  # "5.0 (449) See reviews"
            ]
            
            # Try to find rating in page HTML first (more reliable)
            try:
                page_html = self.driver.page_source
                for pattern in rating_patterns:
                    rating_match = re.search(pattern, page_html)
                    if rating_match:
                        rating_val = float(rating_match.group(1))
                        review_count_val = int(rating_match.group(2))
                        # Validate: rating should be between 0 and 5
                        if 0 <= rating_val <= 5 and review_count_val > 0:
                            contractor.rating = rating_val
                            contractor.review_count = review_count_val
                            break
            except:
                pass
            
            # If not found in HTML, try page text
            if not contractor.rating:
                for pattern in rating_patterns:
                    rating_match = re.search(pattern, page_text)
                    if rating_match:
                        rating_val = float(rating_match.group(1))
                        review_count_val = int(rating_match.group(2))
                        if 0 <= rating_val <= 5 and review_count_val > 0:
                            contractor.rating = rating_val
                            contractor.review_count = review_count_val
                            break
        except:
            pass
        
        # ===== ADDRESS =====
        # Try to find address in structured format first
        address_found = False
        try:
            # Look for address in common patterns
            address_selectors = [
                (By.XPATH, '//*[contains(text(), "USA")]'),
                (By.CSS_SELECTOR, '[class*="address"]'),
                (By.CSS_SELECTOR, '[class*="location"]'),
            ]
            for by, selector in address_selectors:
                try:
                    addr_el = self.driver.find_element(by, selector)
                    addr_text = addr_el.text
                    if addr_text and re.search(r'\d{5}', addr_text):
                        contractor.full_address = clean(addr_text)
                        parsed = parse_address(contractor.full_address)
                        contractor.city = parsed['city']
                        contractor.state = parsed['state']
                        contractor.zip_code = parsed['zip']
                        address_found = True
                        break
                except:
                    continue
        except:
            pass
        
        # Fallback to regex if structured approach didn't work
        if not address_found:
            addr_match = re.search(
                r'(\d+[^,\n]+,\s*[A-Za-z\s]+\s+[A-Z]{2},?\s*\d{5}(?:\s*USA)?)',
                page_text
            )
            if addr_match:
                contractor.full_address = clean(addr_match.group(1))
                parsed = parse_address(contractor.full_address)
                contractor.city = parsed['city']
                contractor.state = parsed['state']
                contractor.zip_code = parsed['zip']
        
        # ===== WEBSITE =====
        try:
            website_el = self.driver.find_element(By.XPATH, '//a[contains(text(), "Visit Website")]')
            contractor.website = website_el.get_attribute('href')
        except:
            pass
        
        # ===== PHONE =====
        phone_match = re.search(r'\((\d{3})\)\s*(\d{3})[-.]?(\d{4})', page_text)
        if phone_match:
            contractor.phone = f"({phone_match.group(1)}) {phone_match.group(2)}-{phone_match.group(3)}"
        
        # ===== ABOUT =====
        try:
            # Try to find About section directly
            about_found = False
            try:
                about_selectors = [
                    (By.XPATH, '//*[contains(@class, "about")]'),
                    (By.XPATH, '//h2[contains(text(), "About")]/following-sibling::*[1]'),
                    (By.XPATH, '//*[contains(text(), "About")]/following-sibling::*[1]'),
                ]
                for by, selector in about_selectors:
                    try:
                        about_el = self.driver.find_element(by, selector)
                        about_text = clean(about_el.text)
                        if about_text and len(about_text) > 30:
                            # Remove "Expand to read more" if present
                            about_text = re.sub(r'Expand to read more.*', '', about_text, flags=re.IGNORECASE)
                            contractor.about = about_text[:1500]
                            about_found = True
                            break
                    except:
                        continue
            except:
                pass
            
            # Fallback to regex
            if not about_found:
                about_match = re.search(
                    r'About\s+([A-Z][\s\S]*?)(?=Certifications|Details|Reviews|Expand to read more|$)',
                    page_text,
                    re.DOTALL
                )
                if about_match:
                    about_text = clean(about_match.group(1))
                    if about_text and len(about_text) > 30 and 'See all' not in about_text:
                        contractor.about = about_text[:1500]
        except Exception as e:
            pass  # Skip if regex fails
        
        # ===== CERTIFICATIONS =====
        certs = []
        cert_patterns = [
            r"President'?s Club Award",
            r"GAF Master Elite®?",
            r"GAF Certified Plus™?", 
            r"GAF Certified™?",
            r"FORTIFIED Roof™?",
        ]
        for pattern in cert_patterns:
            if re.search(pattern, page_text, re.IGNORECASE):
                match = re.search(pattern, page_text, re.IGNORECASE)
                if match:
                    certs.append(match.group(0))
        contractor.certifications = list(set(certs))
        
        # ===== BUSINESS DETAILS =====
        # Contractor ID (update if found on page)
        try:
            id_match = re.search(r'Contractor ID\s*[\n:]*\s*(\d+)', page_text, re.IGNORECASE)
            if id_match:
                contractor.gaf_id = id_match.group(1)
        except:
            pass
        
        # ===== REVIEWS =====
        # Reviews are displayed as cards with quoted text, author initials, and date
        # Format: "Review text..." followed by "Author, Date" (e.g., "R.A, Sep 23, 2025")
        reviews = []
        seen_reviews = set()  # Track unique reviews to avoid duplicates
        
        try:
            # Strategy 1: Find Reviews section and extract from it
            try:
                # Find the Reviews heading
                reviews_heading = None
                try:
                    reviews_heading = self.driver.find_element(By.XPATH, '//*[contains(text(), "Reviews") and not(contains(text(), "See All"))]')
                except:
                    pass
                
                if reviews_heading:
                    # Get the parent container that holds all reviews
                    try:
                        # Find the section containing reviews (parent or sibling)
                        reviews_container = reviews_heading.find_element(By.XPATH, './ancestor::*[contains(@class, "section") or contains(@class, "container") or contains(@class, "review")][1]')
                        reviews_text = reviews_container.text
                    except:
                        # Fallback: get text from page after Reviews heading
                        reviews_text = page_text
                    
                    # Pattern: Review text (may be in quotes) followed by author initials and date
                    # Author format: "R.A, Sep 23, 2025" or "R.A Sep 23, 2025"
                    # Match quoted or unquoted text followed by author and date
                    review_pattern = r'["\']?([A-Z][^"\']{30,800}?)["\']?\s+([A-Z]\.[A-Z]\.?),?\s*((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{1,2},?\s+\d{4})'
                    
                    matches = re.finditer(review_pattern, reviews_text, re.IGNORECASE | re.DOTALL)
                    
                    for match in matches:
                        text = clean(match.group(1))
                        author = match.group(2)
                        date = match.group(3)
                        
                        # Validate review text
                        if text and 50 <= len(text) <= 2000:
                            # Skip navigation/UI text
                            skip_keywords = ['see all', 'click', 'button', 'menu', 'reviews', 'about', 'certifications', 'details', 'expand', 'read more', 'years in business', 'contractor id', 'number of employees']
                            if any(x in text.lower() for x in skip_keywords):
                                continue
                            
                            # Create unique key: normalized text (first 150 chars) + author + date
                            text_normalized = text[:150].lower().strip()
                            review_key = (text_normalized, author, date)
                            
                            if review_key not in seen_reviews:
                                reviews.append({
                                    'text': text,
                                    'author': author,
                                    'date': date
                                })
                                seen_reviews.add(review_key)
            except:
                pass
            
            # Strategy 2: Extract from page HTML if Reviews section approach didn't work
            if not reviews:
                try:
                    page_html = self.driver.page_source
                    
                    # Look for review patterns in HTML - quoted text followed by author and date
                    html_pattern = r'["\']([^"\']{50,800}?)["\'][^<]*?([A-Z]\.[A-Z]\.?),?\s*((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{1,2},?\s+\d{4})'
                    
                    html_matches = re.finditer(html_pattern, page_html, re.IGNORECASE | re.DOTALL)
                    
                    for match in html_matches:
                        text = clean(match.group(1))
                        author = match.group(2)
                        date = match.group(3)
                        
                        if text and 50 <= len(text) <= 2000:
                            skip_keywords = ['see all', 'click', 'button', 'menu', 'reviews', 'about', 'certifications', 'details']
                            if any(x in text.lower() for x in skip_keywords):
                                continue
                            
                            text_normalized = text[:150].lower().strip()
                            review_key = (text_normalized, author, date)
                            
                            if review_key not in seen_reviews:
                                reviews.append({
                                    'text': text,
                                    'author': author,
                                    'date': date
                                })
                                seen_reviews.add(review_key)
                except:
                    pass
            
            # Strategy 3: Fallback to page text regex
            if not reviews:
                # Pattern: Review text followed by author initials and date
                text_pattern = r'([A-Z][\s\S]{50,800}?)\s+([A-Z]\.[A-Z]\.?),?\s*((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{1,2},?\s+\d{4})'
                
                text_matches = re.finditer(text_pattern, page_text, re.DOTALL)
                
                for match in text_matches:
                    text = clean(match.group(1))
                    author = match.group(2)
                    date = match.group(3)
                    
                    if text and 50 <= len(text) <= 2000:
                        # Skip navigation/UI text and other sections
                        skip_keywords = ['see all', 'click', 'button', 'menu', 'reviews', 'about', 'certifications', 'details', 'expand', 'read more', 'years in business', 'contractor id', 'number of employees', 'state license']
                        if any(x in text.lower() for x in skip_keywords):
                            continue
                        
                        text_normalized = text[:150].lower().strip()
                        review_key = (text_normalized, author, date)
                        
                        if review_key not in seen_reviews:
                            reviews.append({
                                'text': text,
                                'author': author,
                                'date': date
                            })
                            seen_reviews.add(review_key)
                            
        except Exception as e:
            pass  # Skip if extraction fails
        
        # Aggressive deduplication - multiple passes to ensure uniqueness
        unique_reviews = []
        
        # Pass 1: Deduplicate by normalized text content (first 200 chars)
        seen_texts_200 = set()
        for review in reviews:
            text_key = review['text'][:200].lower().strip()
            if text_key not in seen_texts_200:
                unique_reviews.append(review)
                seen_texts_200.add(text_key)
        
        # Pass 2: Deduplicate by full text + author + date combination
        seen_combinations = set()
        final_reviews = []
        for review in unique_reviews:
            # Create a unique key from text (first 150 chars), author, and date
            text_normalized = review['text'][:150].lower().strip()
            author = review.get('author', '').strip()
            date = review.get('date', '').strip()
            combination_key = (text_normalized, author, date)
            
            if combination_key not in seen_combinations:
                final_reviews.append(review)
                seen_combinations.add(combination_key)
        
        # Pass 3: Final check - remove any reviews with identical full text
        seen_full_texts = set()
        truly_unique_reviews = []
        for review in final_reviews:
            full_text_normalized = review['text'].lower().strip()
            if full_text_normalized not in seen_full_texts:
                truly_unique_reviews.append(review)
                seen_full_texts.add(full_text_normalized)
        
        # Fallback to vision-based extraction if no reviews found
        if not truly_unique_reviews:
            try:
                from src.scraper.vision_extractor import VisionExtractor
                if os.getenv('OPENAI_API_KEY'):
                    print(f"      No reviews found with regex, trying vision extraction...")
                    extractor = VisionExtractor()
                    vision_reviews = extractor.extract_reviews_section_only(self.driver, contractor.name)
                    if vision_reviews:
                        # Deduplicate vision reviews against existing set
                        for review in vision_reviews:
                            full_text_normalized = review['text'].lower().strip()
                            if full_text_normalized not in seen_full_texts:
                                truly_unique_reviews.append(review)
                                seen_full_texts.add(full_text_normalized)
                        print(f"      Extracted {len(truly_unique_reviews)} unique reviews using vision API")
            except ImportError:
                pass  # Vision extractor not available
            except Exception as e:
                print(f"      Vision extraction failed: {e}")
        
        contractor.reviews = truly_unique_reviews[:10]  # Limit to 10 unique reviews
        
        # Debug: Print if duplicates were found
        if len(reviews) > len(truly_unique_reviews):
            print(f"      Removed {len(reviews) - len(truly_unique_reviews)} duplicate reviews")
        
        return contractor


# =============================================================================
# OUTPUT
# =============================================================================

def save_results(contractors: List[Contractor], zip_code: str, distance: int, output_path: str):
    """Save results to JSON."""
    output = {
        'metadata': {
            'source': 'GAF Contractor Directory',
            'search_zip': zip_code,
            'search_distance_miles': distance,
            'total_contractors': len(contractors),
            'scraped_at': datetime.now(timezone.utc).isoformat()
        },
        'contractors': [asdict(c) for c in contractors]
    }
    
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    Path(output_path).write_text(json.dumps(output, indent=2, default=str))
    print(f"Saved to: {output_path}")


# =============================================================================
# MAIN
# =============================================================================

def main():
    parser = argparse.ArgumentParser(description='Scrape GAF contractor directory')
    parser.add_argument('--zip', required=True, help='ZIP code (e.g., 10013)')
    parser.add_argument('--distance', type=int, default=25, help='Radius in miles')
    parser.add_argument('--output', default='contractors.json', help='Output JSON file')
    parser.add_argument('--delay', type=float, default=2.0, help='Delay between requests')
    parser.add_argument('--no-headless', action='store_true', help='Show browser')
    
    args = parser.parse_args()
    
    with GAFScraper(headless=not args.no_headless, delay=args.delay) as scraper:
        contractors = scraper.scrape(args.zip, args.distance)
        
        if contractors:
            save_results(contractors, args.zip, args.distance, args.output)
        else:
            print("No contractors scraped.")


if __name__ == '__main__':
    main()

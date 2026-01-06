"""Test script to check GAF website access"""

import asyncio
from playwright.async_api import async_playwright

async def test():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        )
        await context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
        """)
        page = await context.new_page()
        
        url = "https://www.gaf.com/en-us/roofing-contractors/residential?distance=25&postalCode=10013&countryCode=us#"
        print(f"Navigating to: {url}")
        await page.goto(url, wait_until='networkidle')
        await asyncio.sleep(5)
        
        title = await page.title()
        print(f"Page title: {title}")
        
        # Take screenshot
        await page.screenshot(path='test_connection.png')
        print("Screenshot saved to test_connection.png")
        
        # Get all links
        links = await page.query_selector_all('a[href]')
        print(f"Total links found: {len(links)}")
        
        # Show first 10 links
        for i, link in enumerate(links[:10]):
            href = await link.get_attribute('href')
            text = await link.inner_text()
            print(f"  {i+1}. {text[:50]:<50} -> {href[:80]}")
        
        input("Press Enter to close browser...")
        await browser.close()

if __name__ == '__main__':
    asyncio.run(test())


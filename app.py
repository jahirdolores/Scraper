from playwright.sync_api import sync_playwright
from playwright_stealth import Stealth
import re

def scrape_farmacia_san_pablo():
    """Scrape products from Farmacia San Pablo using Playwright with stealth"""
    
    # URLs to try (main site first, then specific page)
    urls_to_try = [
        "https://www.farmaciasanpablo.com.mx/",
        "https://www.farmaciasanpablo.com.mx/medicamentos/c/06"
    ]
    
    # Use stealth to avoid bot detection
    with Stealth().use_sync(sync_playwright()) as p:
        # Launch browser with additional stealth options
        browser = p.chromium.launch(
            headless=True,  # Keep headless for performance
            args=[
                '--no-sandbox',
                '--disable-blink-features=AutomationControlled',
                '--disable-dev-shm-usage',
                '--disable-extensions',
                '--disable-gpu',
                '--disable-web-security',
                '--disable-features=VizDisplayCompositor'
            ]
        )
        
        # Create context with realistic user agent and viewport
        context = browser.new_context(
            user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            viewport={'width': 1920, 'height': 1080},
            locale='es-MX',
            timezone_id='America/Mexico_City'
        )
        
        page = context.new_page()
        
        try:
            for url in urls_to_try:
                print(f"\nTrying URL: {url}")
                
                # Navigate to the page with stealth
                print(f"Navigating to {url} with stealth...")
                
                # Try different navigation strategies
                try:
                    page.goto(url, wait_until="networkidle", timeout=30000)
                except Exception as nav_error:
                    print(f"Network idle timeout, trying domcontentloaded: {nav_error}")
                    try:
                        page.goto(url, wait_until="domcontentloaded", timeout=20000)
                    except Exception as dom_error:
                        print(f"DOM content loaded timeout, trying load: {dom_error}")
                        page.goto(url, wait_until="load", timeout=15000)
                
                # Wait for content to load and add some human-like delay
                page.wait_for_timeout(3000)
                
                # Check if we got blocked
                page_title = page.title()
                print(f"Page title: {page_title}")
                
                # Get page content
                page_text = page.text_content("body")
                if not page_text:
                    print("Failed to get page content")
                    continue
                
                # Check for access denied or blocking
                if "Access Denied" in page_text or "blocked" in page_text.lower():
                    print("Still getting blocked. Trying with additional stealth measures...")
                    
                    # Try to scroll and interact like a human
                    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                    page.wait_for_timeout(2000)
                    page.evaluate("window.scrollTo(0, 0)")
                    page.wait_for_timeout(1000)
                    
                    # Get content again
                    page_text = page.text_content("body")
                
                # Normalize whitespace
                page_text = ' '.join(page_text.split())
                
                # Regex to find products - pattern based on provided HTML
                # Looks for "!Aprovecha!" or "!Precio especial!" followed by name, desc, price
                product_pattern = r'¡(Aprovecha|Precio especial)! (.*?) (.*?) \$([\d,]+\.\d{2}) MXN'
                products = re.findall(product_pattern, page_text)
                
                if not products:
                    print("No products found with the current pattern")
                    print("Page content preview:", page_text[:500] + "..." if len(page_text) > 500 else page_text)
                    
                    # Try alternative patterns
                    print("\nTrying alternative product patterns...")
                    alt_patterns = [
                        r'(\$[\d,]+\.\d{2})',  # Just prices
                        r'(Precio|Price).*?(\$[\d,]+\.\d{2})',  # Price mentions
                        r'([A-Z][a-z]+.*?)(\$[\d,]+\.\d{2})',  # Product names with prices
                    ]
                    
                    for i, pattern in enumerate(alt_patterns):
                        matches = re.findall(pattern, page_text)
                        if matches:
                            print(f"Pattern {i+1} found {len(matches)} matches: {matches[:3]}...")
                    
                    # If this is the main page and we didn't find products, try the specific page
                    if url == urls_to_try[0]:
                        print("Main page didn't have products, will try specific page next...")
                        continue
                    else:
                        print("No products found on any page")
                        return
                else:
                    # List the products
                    print(f"Found {len(products)} products:")
                    for match in products:
                        promo, name, desc, price = match
                        print(f"Promotion: {promo}")
                        print(f"Name: {name.strip()}")
                        print(f"Description: {desc.strip()}")
                        print(f"Price: ${price} MXN")
                        print("---")
                    return  # Success, exit the function
                
        except Exception as e:
            print(f"Error occurred: {e}")
        finally:
            browser.close()

if __name__ == "__main__":
    scrape_farmacia_san_pablo()
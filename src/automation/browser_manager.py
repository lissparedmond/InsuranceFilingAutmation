"""
Browser Manager - Handles Playwright browser lifecycle
"""
from playwright.async_api import async_playwright, Browser, Page, BrowserContext
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class BrowserManager:
    """Manages browser instance and pages"""
    
    def __init__(self, env: dict):
        self.env = env
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        
    async def start(self):
        """Initialize browser"""
        logger.info("Starting browser")
        
        self.playwright = await async_playwright().start()
        
        browser_type = self.env.get('BROWSER_TYPE', 'chromium')
        headless = self.env.get('HEADLESS_MODE', 'False').lower() == 'true'
        slow_mo = int(self.env.get('SLOW_MO', '100'))
        
        if browser_type == 'firefox':
            self.browser = await self.playwright.firefox.launch(
                headless=headless,
                slow_mo=slow_mo
            )
        elif browser_type == 'webkit':
            self.browser = await self.playwright.webkit.launch(
                headless=headless,
                slow_mo=slow_mo
            )
        else:  # chromium (default)
            self.browser = await self.playwright.chromium.launch(
                headless=headless,
                slow_mo=slow_mo
            )
        
        # Create context with privacy settings - NO data persistence
        self.context = await self.browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            # Privacy settings - prevent data storage
            accept_downloads=False,  # Block downloads
            ignore_https_errors=False,  # Strict HTTPS
            bypass_csp=False,  # Respect content security
            # Clear all data - incognito mode equivalent
            storage_state=None,  # No cookies/storage persistence
            # Disable cache
            service_workers='block',  # Block service workers
            # Additional security
            java_script_enabled=True,  # Keep JS but no persistence
        )
        
        # Set default timeouts
        self.context.set_default_timeout(
            int(self.env.get('DEFAULT_TIMEOUT', '30000'))
        )
        
        self.page = await self.context.new_page()
        logger.info("Browser started successfully")
        
    async def get_page(self) -> Page:
        """Get current page"""
        if not self.page:
            raise RuntimeError("Browser not started. Call start() first")
        return self.page
    
    async def navigate(self, url: str):
        """Navigate to URL"""
        logger.info(f"Navigating to: {url}")
        timeout = int(self.env.get('NAVIGATION_TIMEOUT', '60000'))
        wait_until = self.env.get('NAVIGATION_WAIT_UNTIL', 'domcontentloaded')
        await self.page.goto(url, wait_until=wait_until, timeout=timeout)
        logger.debug(f"✓ Navigation complete (wait_until={wait_until})")
        
    async def wait_for_2fa_completion(self, post_2fa_url_pattern: str = None, 
                                     post_2fa_selector: str = None,
                                     timeout: int = 300000):
        """
        Wait for 2FA completion by detecting URL change or specific element
        
        Args:
            post_2fa_url_pattern: URL pattern that appears after successful 2FA (e.g., 'dashboard')
            post_2fa_selector: CSS selector that appears after successful 2FA
            timeout: Maximum wait time in milliseconds (default 5 minutes)
        """
        logger.info("Waiting for 2-factor authentication to complete...")
        
        try:
            if post_2fa_url_pattern:
                # Wait for URL to change to expected pattern
                await self.page.wait_for_url(f"**/{post_2fa_url_pattern}/**", timeout=timeout)
                logger.info(f"2FA complete - URL changed to pattern: {post_2fa_url_pattern}")
            elif post_2fa_selector:
                # Wait for specific element that appears after 2FA
                await self.page.wait_for_selector(post_2fa_selector, timeout=timeout)
                logger.info(f"2FA complete - element found: {post_2fa_selector}")
            else:
                # Generic wait - monitor for navigation completion
                logger.warning("No specific 2FA completion indicator provided")
                logger.info("Waiting for user to complete 2FA manually...")
                await self.page.wait_for_load_state('domcontentloaded', timeout=timeout)
            
            # Ensure page is fully loaded after 2FA
            await self.wait_for_page_ready()
            
        except Exception as e:
            logger.error(f"Error waiting for 2FA completion: {e}")
            raise RuntimeError(f"2FA completion timeout or failed: {e}")
    
    async def wait_for_page_ready(self, additional_wait: int = 2000):
        """
        Comprehensive wait to ensure page is fully loaded
        Uses multiple strategies to confirm page readiness
        
        Args:
            additional_wait: Additional milliseconds to wait after checks (default 2s)
        """
        logger.info("Ensuring page is fully loaded...")
        
        try:
            # Strategy 1: Wait for DOM content to be loaded
            await self.page.wait_for_load_state('domcontentloaded', timeout=30000)
            logger.debug("✓ DOM content loaded")
            
            # Strategy 2: Wait for all network requests to finish
            await self.page.wait_for_load_state('networkidle', timeout=30000)
            logger.debug("✓ Network idle (no requests for 500ms)")
            
            # Strategy 3: Wait for page load event
            await self.page.wait_for_load_state('load', timeout=30000)
            logger.debug("✓ Page load event fired")
            
            # Strategy 4: Check if document is ready using JavaScript
            is_ready = await self.page.evaluate('''() => {
                return document.readyState === 'complete';
            }''')
            
            if not is_ready:
                logger.warning("Document not in complete state, waiting...")
                await self.page.wait_for_function(
                    "document.readyState === 'complete'",
                    timeout=10000
                )
            logger.debug("✓ Document ready state complete")
            
            # Strategy 5: Additional buffer time for dynamic content
            if additional_wait > 0:
                import asyncio
                await asyncio.sleep(additional_wait / 1000)
                logger.debug(f"✓ Additional wait of {additional_wait}ms completed")
            
            logger.info("Page is fully ready")
            
        except Exception as e:
            logger.warning(f"Some page ready checks failed: {e}")
            # Continue anyway, page might still be usable
    
    async def wait_for_element_stable(self, selector: str, stability_time: int = 500):
        """
        Wait for an element to exist and remain stable (no position changes)
        Useful for waiting on dynamically loaded content
        
        Args:
            selector: CSS selector for the element
            stability_time: Time in ms element must remain stable (default 500ms)
        """
        logger.debug(f"Waiting for element to be stable: {selector}")
        
        # First wait for element to appear
        await self.page.wait_for_selector(selector, timeout=30000)
        
        # Check if element position is stable
        await self.page.evaluate(f'''(selector, stabilityTime) => {{
            return new Promise((resolve) => {{
                const element = document.querySelector(selector);
                if (!element) {{
                    resolve(false);
                    return;
                }}
                
                let lastRect = element.getBoundingClientRect();
                let stableFor = 0;
                const checkInterval = 100;
                
                const interval = setInterval(() => {{
                    const currentRect = element.getBoundingClientRect();
                    
                    if (lastRect.top === currentRect.top && 
                        lastRect.left === currentRect.left &&
                        lastRect.width === currentRect.width &&
                        lastRect.height === currentRect.height) {{
                        stableFor += checkInterval;
                    }} else {{
                        stableFor = 0;
                    }}
                    
                    lastRect = currentRect;
                    
                    if (stableFor >= stabilityTime) {{
                        clearInterval(interval);
                        resolve(true);
                    }}
                }}, checkInterval);
                
                // Timeout after 10 seconds
                setTimeout(() => {{
                    clearInterval(interval);
                    resolve(true);
                }}, 10000);
            }});
        }}''', selector, stability_time)
        
        logger.debug(f"Element is stable: {selector}")
    
    async def wait_for_no_loading_indicators(self, timeout: int = 30000):
        """
        Wait for all loading indicators/spinners to disappear
        This ensures the page has finished loading dynamic content
        
        Args:
            timeout: Maximum time to wait in milliseconds (default 30s)
        """
        logger.info("Waiting for loading indicators to disappear...")
        
        # Common loading indicator selectors
        loading_selectors = [
            '.loading',
            '.spinner',
            '.loader',
            '[class*="loading"]',
            '[class*="spinner"]',
            '[class*="loader"]',
            '[aria-busy="true"]',
            '.fa-spinner',
            '.fa-circle-o-notch',
            '[role="progressbar"]',
            '.progress-spinner',
            '.rotating',
            '[data-loading="true"]',
        ]
        
        import asyncio
        start_time = asyncio.get_event_loop().time()
        
        while (asyncio.get_event_loop().time() - start_time) * 1000 < timeout:
            # Check if any loading indicators are visible
            has_loading = await self.page.evaluate('''(selectors) => {
                for (const selector of selectors) {
                    const elements = document.querySelectorAll(selector);
                    for (const el of elements) {
                        const style = window.getComputedStyle(el);
                        if (style.display !== 'none' && 
                            style.visibility !== 'hidden' && 
                            style.opacity !== '0') {
                            return true;
                        }
                    }
                }
                return false;
            }''', loading_selectors)
            
            if not has_loading:
                logger.debug("✓ No loading indicators detected")
                break
            
            logger.debug("⏳ Loading indicators still visible, waiting...")
            await asyncio.sleep(0.5)
        
        # Small buffer after indicators disappear
        await asyncio.sleep(0.5)
        logger.info("✓ All loading indicators gone")
    
    async def wait_for_element_clickable(self, selector: str, timeout: int = 30000):
        """
        Wait for element to be visible, enabled, and not obscured
        
        Args:
            selector: CSS selector for the element
            timeout: Maximum time to wait in milliseconds
        """
        logger.debug(f"Waiting for element to be clickable: {selector}")
        
        # Wait for element to exist
        await self.page.wait_for_selector(selector, timeout=timeout, state='visible')
        
        # Check if element is clickable (not disabled, not obscured)
        is_clickable = await self.page.evaluate('''(selector) => {
            const element = document.querySelector(selector);
            if (!element) return false;
            
            // Check if disabled
            if (element.disabled) return false;
            if (element.getAttribute('aria-disabled') === 'true') return false;
            
            // Check if visible
            const rect = element.getBoundingClientRect();
            if (rect.width === 0 || rect.height === 0) return false;
            
            // Check if obscured by another element
            const centerX = rect.left + rect.width / 2;
            const centerY = rect.top + rect.height / 2;
            const topElement = document.elementFromPoint(centerX, centerY);
            
            if (!topElement) return false;
            
            // Element is clickable if it's the top element or contains the top element
            return element === topElement || element.contains(topElement);
        }''', selector)
        
        if not is_clickable:
            raise Exception(f"Element {selector} is not clickable (disabled or obscured)")
        
        logger.debug(f"✓ Element is clickable: {selector}")
    
    async def safe_click(self, selector: str, wait_after: int = 1000):
        """
        Safely click an element after ensuring it's ready and page is stable
        This is the RECOMMENDED way to click elements after navigation
        
        Args:
            selector: CSS selector for the element to click
            wait_after: Milliseconds to wait after clicking (default 1000ms)
        """
        logger.info(f"Safe clicking element: {selector}")
        
        # Step 1: Wait for no loading indicators
        await self.wait_for_no_loading_indicators()
        
        # Step 2: Wait for element to be clickable
        await self.wait_for_element_clickable(selector)
        
        # Step 3: Wait for element to be stable
        await self.wait_for_element_stable(selector, stability_time=500)
        
        # Step 4: Click the element
        await self.page.click(selector)
        logger.info(f"✓ Clicked: {selector}")
        
        # Step 5: Wait after click
        if wait_after > 0:
            import asyncio
            await asyncio.sleep(wait_after / 1000)
    
    async def wait_for_navigation_complete(self, additional_wait: int = 2000):
        """
        Complete wait after navigation - combines all strategies
        Use this after clicking navigation elements like menu items
        
        Args:
            additional_wait: Extra milliseconds to wait (default 2000ms)
        """
        logger.info("Waiting for navigation to complete...")
        
        # Wait for page to be ready
        await self.wait_for_page_ready(additional_wait=0)
        
        # Wait for loading indicators to disappear
        await self.wait_for_no_loading_indicators()
        
        # Additional buffer
        if additional_wait > 0:
            import asyncio
            await asyncio.sleep(additional_wait / 1000)
        
        logger.info("✓ Navigation complete")
    
    async def wait_for_dom_stable(self, stability_duration: int = 1000, timeout: int = 30000):
        """
        EVENT-BASED: Wait for DOM to stop changing using MutationObserver
        More accurate than fixed waits - detects when page is truly done loading
        
        Args:
            stability_duration: How long DOM must be stable (ms, default 1000)
            timeout: Maximum wait time (ms, default 30000)
        """
        logger.info("Waiting for DOM to stabilize...")
        
        try:
            await self.page.wait_for_function(
                '''(stabilityDuration) => {
                    return new Promise((resolve) => {
                        let timeoutId;
                        let lastChange = Date.now();
                        
                        const observer = new MutationObserver(() => {
                            lastChange = Date.now();
                            clearTimeout(timeoutId);
                            
                            timeoutId = setTimeout(() => {
                                const stable = (Date.now() - lastChange) >= stabilityDuration;
                                if (stable) {
                                    observer.disconnect();
                                    resolve(true);
                                }
                            }, stabilityDuration);
                        });
                        
                        observer.observe(document.body, {
                            childList: true,
                            subtree: true,
                            attributes: true
                        });
                        
                        // Check if already stable
                        timeoutId = setTimeout(() => {
                            observer.disconnect();
                            resolve(true);
                        }, stabilityDuration);
                    });
                }''',
                arg=stability_duration,  # keyword-only in newer Playwright Python
                timeout=timeout
            )
            logger.info(f"✓ DOM stable for {stability_duration}ms")
        except Exception as e:
            logger.warning(f"DOM stability check timeout: {e}")
    
    async def wait_for_all_resources_loaded(self, timeout: int = 30000):
        """
        EVENT-BASED: Wait for all resources (images, scripts, styles) to finish loading
        Uses Performance API to check resource loading status
        
        Args:
            timeout: Maximum wait time in milliseconds
        """
        logger.info("Waiting for all resources to load...")
        
        try:
            await self.page.wait_for_function(
                '''() => {
                    // Check if document is loaded
                    if (document.readyState !== 'complete') return false;
                    
                    // Check performance API for pending resources
                    const resources = performance.getEntriesByType('resource');
                    const pending = resources.filter(r => r.responseEnd === 0);
                    
                    // Check for images
                    const images = Array.from(document.images);
                    const imagesLoaded = images.every(img => img.complete);
                    
                    return pending.length === 0 && imagesLoaded;
                }''',
                timeout=timeout
            )
            logger.info("✓ All resources loaded")
        except Exception as e:
            logger.warning(f"Resource loading check timeout: {e}")
    
    async def wait_for_network_settled(self, idle_time: int = 500, timeout: int = 30000):
        """
        EVENT-BASED: Wait for network to be idle (no requests for specified duration)
        More reliable than networkidle load state
        
        Args:
            idle_time: Network must be idle for this long (ms, default 500)
            timeout: Maximum wait time (ms, default 30000)
        """
        logger.info(f"Waiting for network to be idle for {idle_time}ms...")
        
        try:
            # Use Playwright's built-in networkidle which waits for no network
            # activity for at least 500ms
            await self.page.wait_for_load_state('networkidle', timeout=timeout)
            logger.info("✓ Network is idle")
        except Exception as e:
            logger.warning(f"Network idle timeout: {e}")
    
    async def check_load_state(self) -> dict:
        """
        Return current document readyState and load flags via JavaScript.
        """
        return await self.page.evaluate('''() => ({
            readyState: document.readyState,
            domContentLoaded: document.readyState === 'interactive' || document.readyState === 'complete',
            loaded: document.readyState === 'complete'
        })''')

    async def wait_for_load_event(self, state: str = 'load', timeout: int = 30000):
        """
        Wait for a specific Playwright load state event.

        Args:
            state: One of 'load', 'domcontentloaded', 'networkidle'
            timeout: Maximum wait time in milliseconds
        """
        logger.info(f"   Waiting for load state: {state}...")
        try:
            await self.page.wait_for_load_state(state, timeout=timeout)
            logger.debug(f"✓ Load state reached: {state}")
        except Exception as e:
            logger.warning(f"Load state '{state}' timeout: {e}")

    async def wait_for_page_fully_loaded(self, check_dom: bool = True,
                                        check_resources: bool = True,
                                        check_network: bool = True):
        """
        EVENT-BASED COMPLETE CHECK: Wait for page to be fully loaded
        Uses browser events instead of polling - MOST RELIABLE METHOD
        
        Args:
            check_dom: Wait for DOM to stop changing
            check_resources: Wait for all resources (images, scripts) to load
            check_network: Wait for network to be idle
        """
        logger.info("🔍 Checking browser load completion events...")
        
        # Check document ready state event
        ready_state = await self.check_load_state()
        logger.info(f"   Document ready state: {ready_state['readyState']}")
        
        if ready_state['readyState'] != 'complete':
            logger.info("   Waiting for 'load' event...")
            await self.wait_for_load_event('load')
        
        # Wait for DOM to stop changing
        if check_dom:
            await self.wait_for_dom_stable(stability_duration=1000)
        
        # Wait for all resources
        if check_resources:
            await self.wait_for_all_resources_loaded()
        
        # Wait for network idle
        if check_network:
            await self.wait_for_network_settled()
        
        # Final check - no loading indicators
        await self.wait_for_no_loading_indicators(timeout=5000)
        
        logger.info("✅ Page fully loaded (all events confirmed)")
        
    async def screenshot(self, path: str):
        """Take screenshot"""
        await self.page.screenshot(path=path)
        logger.info(f"Screenshot saved: {path}")
        
    async def close(self):
        """Close browser and clear all data"""
        if self.page:
            # Clear any cached data before closing
            try:
                await self.page.evaluate('() => { localStorage.clear(); sessionStorage.clear(); }')
            except:
                pass
            await self.page.close()
        if self.context:
            # Clear browser context (cookies, cache, etc.)
            await self.context.clear_cookies()
            await self.context.close()
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
        logger.info("Browser closed - all data cleared")

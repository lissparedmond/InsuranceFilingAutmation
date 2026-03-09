"""
Example: How to handle 2-Factor Authentication in Insurance Filing Automation

This example demonstrates different strategies for waiting until 2FA is complete
and the page is fully loaded before proceeding with form filling.
"""

import asyncio
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from utils.logger import setup_logger
from utils.config_loader import load_env
from automation.browser_manager import BrowserManager


async def example_2fa_with_url_detection():
    """
    Method 1: Detect 2FA completion by monitoring URL change
    Best when the site redirects to a specific URL after successful authentication
    """
    logger = setup_logger()
    env = load_env()
    
    browser_manager = BrowserManager(env)
    
    try:
        await browser_manager.start()
        
        # Navigate to login page
        login_url = "https://your-insurance-portal.com/login"
        await browser_manager.navigate(login_url)
        
        # User logs in (with username/password)
        page = await browser_manager.get_page()
        # ... your login code here ...
        
        # Wait for 2FA to complete - detect by URL pattern
        # After 2FA, user is redirected to dashboard
        logger.info("Please complete 2-factor authentication...")
        await browser_manager.wait_for_2fa_completion(
            post_2fa_url_pattern="dashboard",  # Waits for URL containing 'dashboard'
            timeout=300000  # 5 minutes
        )
        
        logger.info("2FA completed and page is ready!")
        
        # Now you can proceed with your automation
        # The page is guaranteed to be fully loaded
        
    finally:
        await browser_manager.close()


async def example_2fa_with_element_detection():
    """
    Method 2: Detect 2FA completion by waiting for a specific element
    Best when a specific element appears only after successful authentication
    """
    logger = setup_logger()
    env = load_env()
    
    browser_manager = BrowserManager(env)
    
    try:
        await browser_manager.start()
        
        # Navigate to login page
        login_url = "https://your-insurance-portal.com/login"
        await browser_manager.navigate(login_url)
        
        # User logs in (with username/password)
        page = await browser_manager.get_page()
        # ... your login code here ...
        
        # Wait for 2FA to complete - detect by element appearance
        # After 2FA, a welcome message or navigation menu appears
        logger.info("Please complete 2-factor authentication...")
        await browser_manager.wait_for_2fa_completion(
            post_2fa_selector="#user-dashboard",  # CSS selector that appears after 2FA
            timeout=300000  # 5 minutes
        )
        
        logger.info("2FA completed and page is ready!")
        
        # Now you can proceed with your automation
        
    finally:
        await browser_manager.close()


async def example_2fa_manual_with_input():
    """
    Method 3: Manual confirmation - pause and wait for user to press Enter
    Best for testing or when you want explicit control
    """
    logger = setup_logger()
    env = load_env()
    
    browser_manager = BrowserManager(env)
    
    try:
        await browser_manager.start()
        
        # Navigate to login page
        login_url = "https://your-insurance-portal.com/login"
        await browser_manager.navigate(login_url)
        
        page = await browser_manager.get_page()
        # ... your login code here ...
        
        # Wait for manual confirmation
        logger.info("=" * 60)
        logger.info("Please complete 2-factor authentication in the browser")
        logger.info("Press ENTER in this console when authentication is complete...")
        logger.info("=" * 60)
        
        # Wait for user input (blocking)
        await asyncio.get_event_loop().run_in_executor(None, input, "Press ENTER to continue: ")
        
        # Now ensure page is fully loaded
        logger.info("Ensuring page is ready...")
        await browser_manager.wait_for_page_ready(additional_wait=3000)
        
        logger.info("Page is ready! Continuing automation...")
        
        # Now you can proceed with your automation
        
    finally:
        await browser_manager.close()


async def example_2fa_with_element_stability():
    """
    Method 4: Wait for both 2FA completion and element stability
    Best for complex SPAs where content loads dynamically
    """
    logger = setup_logger()
    env = load_env()
    
    browser_manager = BrowserManager(env)
    
    try:
        await browser_manager.start()
        
        # Navigate to login page
        login_url = "https://your-insurance-portal.com/login"
        await browser_manager.navigate(login_url)
        
        page = await browser_manager.get_page()
        # ... your login code here ...
        
        # Wait for 2FA to complete
        logger.info("Please complete 2-factor authentication...")
        await browser_manager.wait_for_2fa_completion(
            post_2fa_selector=".dashboard-header",
            timeout=300000
        )
        
        # Additionally wait for a critical form element to be stable
        # This ensures dynamic content has finished loading
        await browser_manager.wait_for_element_stable(
            selector="#claim-form",
            stability_time=1000  # Wait for element to be stable for 1 second
        )
        
        logger.info("Page fully loaded and stable!")
        
        # Now you can safely fill forms
        
    finally:
        await browser_manager.close()


async def example_integrated_workflow():
    """
    Complete workflow: Login -> 2FA -> Form Filling
    This is closest to your actual use case
    """
    logger = setup_logger()
    env = load_env()
    
    browser_manager = BrowserManager(env)
    
    try:
        await browser_manager.start()
        page = await browser_manager.get_page()
        
        # Step 1: Navigate to login page
        logger.info("Step 1: Navigating to login page...")
        await browser_manager.navigate("https://your-portal.com/login")
        await browser_manager.wait_for_page_ready()
        
        # Step 2: Enter credentials
        logger.info("Step 2: Entering login credentials...")
        await page.fill("#username", env.get("USERNAME", ""))
        await page.fill("#password", env.get("PASSWORD", ""))
        await page.click("#login-button")
        
        # Step 3: Wait for 2FA page to load
        logger.info("Step 3: Waiting for 2FA page...")
        await browser_manager.wait_for_page_ready()
        
        # Step 4: Wait for user to complete 2FA
        logger.info("Step 4: Complete 2FA in the browser window...")
        logger.info("The script will automatically continue when 2FA is complete.")
        
        # Option A: Detect by URL change
        await browser_manager.wait_for_2fa_completion(
            post_2fa_url_pattern="dashboard",
            timeout=300000
        )
        
        # OR Option B: Ask user to confirm
        # await asyncio.get_event_loop().run_in_executor(None, input, "Press ENTER after 2FA: ")
        # await browser_manager.wait_for_page_ready()
        
        # Step 5: Navigate to form page
        logger.info("Step 5: Navigating to form page...")
        await browser_manager.navigate("https://your-portal.com/claim-form")
        await browser_manager.wait_for_page_ready()
        
        # Step 6: Fill the form
        logger.info("Step 6: Filling form...")
        # Your form filling code here
        await page.fill("#claimant-name", "John Doe")
        await page.fill("#policy-number", "POL12345")
        # ... more fields ...
        
        logger.info("Workflow completed successfully!")
        
    except Exception as e:
        logger.error(f"Error in workflow: {e}", exc_info=True)
    finally:
        await browser_manager.close()


if __name__ == "__main__":
    print("\nAvailable examples:")
    print("1. 2FA with URL detection")
    print("2. 2FA with element detection")
    print("3. 2FA with manual input")
    print("4. 2FA with element stability check")
    print("5. Complete integrated workflow")
    
    choice = input("\nSelect example (1-5): ").strip()
    
    examples = {
        "1": example_2fa_with_url_detection,
        "2": example_2fa_with_element_detection,
        "3": example_2fa_manual_with_input,
        "4": example_2fa_with_element_stability,
        "5": example_integrated_workflow
    }
    
    example_func = examples.get(choice)
    if example_func:
        asyncio.run(example_func())
    else:
        print("Invalid choice!")

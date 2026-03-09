"""
Debug Script - Inspect the Claims & Encounters page
This will open the browser, navigate to the form, and show you all the input fields
"""
import asyncio
import sys
import os
from pathlib import Path
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).parent / 'src'))

from utils.logger import setup_logger
from automation.browser_manager import BrowserManager


async def debug_page():
    """Debug: inspect the Claims & Encounters form"""
    logger = setup_logger()
    logger.info("🔍 DEBUG MODE - Inspecting Claims & Encounters page")
    
    # Load credentials
    env_path = Path('.env')
    load_dotenv(env_path, override=True)
    
    username = os.getenv('USERNAME')
    password = os.getenv('PASSWORD')
    url = os.getenv('TARGET_URL')
    
    env = {
        'HEADLESS_MODE': 'False',  # Always visible in debug mode
        'BROWSER_TYPE': 'chromium',
        'SLOW_MO': '500',  # Slower for debugging
        'DEFAULT_TIMEOUT': '30000',
        'NAVIGATION_TIMEOUT': '60000',
    }
    
    browser_manager = BrowserManager(env)
    
    try:
        await browser_manager.start()
        page = await browser_manager.get_page()
        
        # Navigate and login
        logger.info("⏳ Please complete the following manually in the browser:")
        logger.info("   1. Login")
        logger.info("   2. Complete 2FA")
        logger.info("   3. Click 'Claims & Payments' menu")
        logger.info("   4. Click 'Claims & Encounters'")
        logger.info("   5. When the form is visible, come back here")
        logger.info("")
        
        await browser_manager.navigate(url)
        
        # Wait for user to navigate manually
        input("\n✋ Press ENTER when you're on the Claims & Encounters form page...\n")
        
        logger.info("")
        logger.info("="*60)
        logger.info("🔍 ANALYZING PAGE...")
        logger.info("="*60)
        
        # Get all input elements
        logger.info("\n📋 ALL INPUT FIELDS:")
        all_inputs = await page.query_selector_all('input')
        for i, inp in enumerate(all_inputs):
            placeholder = await inp.get_attribute('placeholder')
            input_type = await inp.get_attribute('type')
            name = await inp.get_attribute('name')
            input_id = await inp.get_attribute('id')
            logger.info(f"   Input {i}: type={input_type}, id={input_id}, name={name}, placeholder={placeholder}")
        
        # Get all select elements
        logger.info("\n📋 ALL SELECT DROPDOWNS:")
        all_selects = await page.query_selector_all('select')
        for i, sel in enumerate(all_selects):
            select_name = await sel.get_attribute('name')
            select_id = await sel.get_attribute('id')
            logger.info(f"   Select {i}: id={select_id}, name={select_name}")
        
        # Try to find searchable dropdowns
        logger.info("\n🔍 SEARCHABLE DROPDOWNS (Type to search):")
        searchable = await page.query_selector_all('input[placeholder*="Type"]')
        for i, inp in enumerate(searchable):
            placeholder = await inp.get_attribute('placeholder')
            input_id = await inp.get_attribute('id')
            name = await inp.get_attribute('name')
            class_name = await inp.get_attribute('class')
            logger.info(f"   Searchable {i}: id={input_id}, name={name}, class={class_name}, placeholder={placeholder}")
        
        # Get page HTML structure around the form
        logger.info("\n📄 PAGE STRUCTURE:")
        try:
            form_section = await page.query_selector('text=INSURANCE COMPANY/BENEFIT PLAN INFORMATION')
            if form_section:
                parent = await form_section.evaluate_handle("el => el.parentElement")
                html = await parent.evaluate("el => el.innerHTML")
                logger.info("   Found form section!")
                logger.info(f"   HTML length: {len(html)} characters")
        except Exception as e:
            logger.warning(f"   Could not find form section: {e}")
        
        logger.info("\n" + "="*60)
        logger.info("✅ ANALYSIS COMPLETE")
        logger.info("="*60)
        logger.info("")
        logger.info("📸 Now, please:")
        logger.info("   1. Right-click on the 'Claim Type' dropdown")
        logger.info("   2. Select 'Inspect' or 'Inspect Element'")
        logger.info("   3. Look at the HTML code")
        logger.info("   4. Tell me what you see!")
        logger.info("")
        logger.info("   Common things to look for:")
        logger.info("   - <input> with specific id or name")
        logger.info("   - <select> element")
        logger.info("   - Custom dropdown component (div, span)")
        logger.info("")
        
        input("\n✋ Press ENTER when you're done inspecting...\n")
        
        logger.info("🎯 INTERACTIVE MODE:")
        logger.info("   I'll now show you what happens when I try to interact with the dropdowns")
        logger.info("")
        
        # Try to interact with dropdowns
        searchable = await page.query_selector_all('input[placeholder*="Type"]')
        if searchable:
            logger.info(f"   Found {len(searchable)} searchable dropdowns")
            logger.info("   Attempting to fill the first one...")
            
            try:
                first_input = searchable[0]
                await first_input.click()
                await asyncio.sleep(1)
                logger.info("   ✅ Clicked first dropdown")
                
                await first_input.fill("Professional")
                await asyncio.sleep(2)
                logger.info("   ✅ Typed 'Professional'")
                
                # Take screenshot
                await browser_manager.screenshot('data/output/debug_dropdown.png')
                logger.info("   📸 Screenshot saved: data/output/debug_dropdown.png")
                logger.info("   Check the screenshot to see if options appeared!")
                
            except Exception as e:
                logger.error(f"   ❌ Error: {e}")
        
        logger.info("")
        logger.info("🌐 Browser staying open for manual inspection...")  
        logger.info("   Press Ctrl+C when done")
        
        try:
            while True:
                await asyncio.sleep(60)
        except KeyboardInterrupt:
            logger.info("\n👋 Closing...")
        
    except KeyboardInterrupt:
        logger.info("\n👋 Closing...")
    finally:
        await browser_manager.close()


if __name__ == "__main__":
    asyncio.run(debug_page())

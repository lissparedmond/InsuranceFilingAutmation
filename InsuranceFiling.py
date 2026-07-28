"""
Login Test Script - Watch the browser login to Availity
"""
import asyncio
import sys
import os
import time
from pathlib import Path
from dotenv import load_dotenv
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent / 'src'))

from utils.logger import setup_logger
from automation.browser_manager import BrowserManager


# ============================================================================
# HELPER FUNCTIONS FOR FORM SECTIONS
# ============================================================================

async def press_enter(frame_or_page):
    """
    Press Enter on the currently focused element.
    Works for both Playwright Page and Frame objects.
    Frame objects do not expose .keyboard — use JS dispatch instead.
    """
    try:
        await frame_or_page.keyboard.press('Enter')
    except AttributeError:
        # form_frame is a Frame (iframe), not a Page — keyboard lives on Page only.
        # Dispatch the KeyboardEvent directly on the active element via JS.
        await frame_or_page.evaluate(
            "() => {"
            "  const el = document.activeElement;"
            "  if (el) {"
            "    el.dispatchEvent(new KeyboardEvent('keydown', {key:'Enter', code:'Enter', bubbles:true, cancelable:true}));"
            "    el.dispatchEvent(new KeyboardEvent('keyup',  {key:'Enter', code:'Enter', bubbles:true, cancelable:true}));"
            "  }"
            "}"
        )


async def warn_screenshot_wait(message, frame_or_page, logger):
    """
    Log a warning, take a screenshot of the current browser state, then
    pause and wait for the user to press [Enter] before automation continues.

    Args:
        message:       Warning text (already includes the ⚠️ prefix)
        frame_or_page: Playwright Page or Frame — used to take the screenshot.
                       Frames expose a .page property so both work transparently.
        logger:        Logger instance
    """
    from datetime import datetime
    from pathlib import Path

    logger.warning(message)

    # Resolve to a Page object regardless of whether we received a Frame
    try:
        page = frame_or_page.page if hasattr(frame_or_page, 'page') else frame_or_page
        ts = datetime.now().strftime('%Y%m%d_%H%M%S')
        date_folder = datetime.now().strftime('%Y-%m-%d')
        screenshot_dir = Path('data/output/screenshots') / date_folder
        screenshot_dir.mkdir(parents=True, exist_ok=True)
        screenshot_path = str(screenshot_dir / f"warning_{ts}.png")
        await page.screenshot(path=screenshot_path, full_page=False)
        logger.info(f"📸 Warning screenshot saved: {screenshot_path}")
    except Exception as _sc_err:
        logger.info(f"   (Could not take warning screenshot: {_sc_err})")

    # Block until the user presses Enter (or Ctrl+C to abort)
    sys.stdout.write(
        f"\n{'='*60}\n"
        f"⚠️  WARNING — review the screenshot before continuing.\n"
        f"   Press [Enter] to continue  |  Ctrl+C to abort\n"
        f"{'='*60}\n> "
    )
    sys.stdout.flush()
    try:
        await asyncio.get_event_loop().run_in_executor(None, sys.stdin.readline)
    except KeyboardInterrupt:
        logger.info("\n👋 Aborted by user after warning.")
        os._exit(1)


async def login_to_availity(browser_manager, url, username, password, logger):
    """
    Login to Availity portal and handle 2FA
    
    Args:
        browser_manager: BrowserManager instance
        url: Target URL for login
        username: Username for login
        password: Password for login
        logger: Logger instance
    
    Returns:
        page: The logged-in page object
    """
    logger.info("🚀 Starting Login Process")
    
    # Start browser
    await browser_manager.start()
    page = await browser_manager.get_page()
    
    # Navigate to login page
    logger.info("🌐 Navigating to Availity login page...")
    await browser_manager.navigate(url)
    
    # Wait for page to load
    await asyncio.sleep(3)
    logger.info("⏳ Waiting for login form to load...")
    
    # Try common selectors for Availity login
    username_selectors = [
        'input[name="userId"]',
        'input[name="username"]',
        '#userId',
        '#username',
        'input[type="text"]',
        'input[placeholder*="User"]',
        'input[placeholder*="ID"]'
    ]
    
    password_selectors = [
        'input[name="password"]',
        '#password',
        'input[type="password"]'
    ]
    
    login_button_selectors = [
        'button[type="submit"]',
        'button:has-text("Log In")',
        'button:has-text("Login")',
        'button:has-text("Sign In")',
        'input[type="submit"]',
        '.login-button',
        '#loginButton'
    ]
    
    # Find and fill username
    username_filled = False
    for selector in username_selectors:
        try:
            await page.wait_for_selector(selector, timeout=2000)
            logger.info(f"✅ Found username field: {selector}")
            await page.fill(selector, username)
            logger.info(f"✏️  Entered username: {username}")
            username_filled = True
            break
        except:
            continue
    
    if not username_filled:
        logger.error("❌ Could not find username field!")
        await browser_manager.screenshot('data/output/login_page.png')
        logger.info("📸 Screenshot saved to data/output/login_page.png")
        await asyncio.sleep(10)
        return None
    
    await asyncio.sleep(1)
    
    # Find and fill password
    password_filled = False
    for selector in password_selectors:
        try:
            await page.wait_for_selector(selector, timeout=2000)
            logger.info(f"✅ Found password field: {selector}")
            await page.fill(selector, password)
            logger.info("✏️  Entered password: ********")
            password_filled = True
            break
        except:
            continue
    
    if not password_filled:
        logger.error("❌ Could not find password field!")
        await browser_manager.screenshot('data/output/login_page.png')
        logger.info("📸 Screenshot saved to data/output/login_page.png")
        await asyncio.sleep(10)
        return None
    
    await asyncio.sleep(1)
    
    # Find and click login button
    login_clicked = False
    for selector in login_button_selectors:
        try:
            logger.info(f"🔍 Trying login button: {selector}")
            await page.wait_for_selector(selector, timeout=2000)
            logger.info(f"✅ Found login button: {selector}")
            await page.click(selector)
            logger.info("🖱️  Clicked login button!")
            login_clicked = True
            break
        except Exception as e:
            logger.debug(f"   Not found: {selector}")
            continue
    
    if not login_clicked:
        logger.error("❌ Could not find login button!")
        await browser_manager.screenshot('data/output/login_page.png')
        logger.info("📸 Screenshot saved to data/output/login_page.png")
        await asyncio.sleep(10)
        return None
    
    # Wait for user to complete 2FA manually
    logger.info("")
    logger.info("=" * 60)
    logger.info("⏸️  WAITING FOR MANUAL TWO-FACTOR AUTHENTICATION")
    logger.info("=" * 60)
    logger.info("📱 Please complete 2FA in the browser window...")
    logger.info("⏳ Waiting for you to complete authentication...")
    logger.info("   The automation will continue automatically once you're logged in")
    logger.info("")
    
    # Wait for URL to change from login page (indicates successful login)
    initial_url = page.url
    logger.info(f"📍 Current URL: {initial_url}")
    
    # Poll for URL change (max 5 minutes)
    max_wait_time = 300  # 5 minutes
    check_interval = 2  # Check every 2 seconds
    elapsed = 0
    
    while elapsed < max_wait_time:
        await asyncio.sleep(check_interval)
        elapsed += check_interval
        current_url = page.url
        
        # If URL changed from login page, 2FA is complete
        if current_url != initial_url and '/login' not in current_url.lower():
            logger.info("")
            logger.info("✅ 2FA COMPLETED - Login successful!")
            logger.info(f"📍 New URL: {current_url}")
            logger.info("")
            break
        
        # Log waiting status every 10 seconds
        if elapsed % 10 == 0:
            logger.info(f"⏳ Still waiting... ({elapsed}s elapsed)")
    else:
        logger.warning("⚠️  Timeout waiting for 2FA completion")
        await browser_manager.screenshot('data/output/2fa_timeout.png')
        return None
    
    # Wait for navigation after login — use network-idle event for speed;
    # fall back to a 3-second minimum so slow systems still have time to settle.
    logger.info("⏳ Waiting for login to complete...")
    try:
        await page.wait_for_load_state('networkidle', timeout=30000)
    except Exception:
        pass
    await asyncio.sleep(3)  # Minimum buffer for slow systems
    
    # Handle popups/modals that might appear after login
    logger.info("🔍 Checking for popups or modals...")
    popup_closed = False
    
    # Common popup close button selectors
    popup_selectors = [
        'button:has-text("Close")',
        'button:has-text("×")',
        'button:has-text("OK")',
        'button:has-text("Got it")',
        'button:has-text("Continue")',
        'button:has-text("Accept")',
        'button:has-text("Dismiss")',
        '.close',
        '.modal-close',
        '[aria-label="Close"]',
        '[aria-label="close"]',
        'button.close',
        '.btn-close',
        'button[data-dismiss="modal"]',
    ]
    
    for selector in popup_selectors:
        try:
            close_button = await page.query_selector(selector)
            if close_button:
                is_visible = await close_button.is_visible()
                if is_visible:
                    logger.info(f"✅ Found popup close button: {selector}")
                    await close_button.click()
                    logger.info("✖️  Closed popup!")
                    await asyncio.sleep(1)
                    popup_closed = True
                    break
        except Exception as e:
            continue
    
    if not popup_closed:
        logger.info("ℹ️  No popups detected")

    # Handle Cookie Preference Center modal (blocks interactions)
    logger.info("🔍 Checking for cookie preference center modal...")
    try:
        # Check if preference center dialog is open
        pref_center = await page.query_selector('div[role="dialog"][aria-modal="true"][aria-label="Preference Center"]')
        if pref_center:
            is_visible = await pref_center.is_visible()
            if is_visible:
                logger.info("✅ Found cookie preference center modal - pressing Escape to close")
                await page.keyboard.press('Escape')
                await asyncio.sleep(1)
                logger.info("⌨️  Pressed Escape to dismiss preference center")
        else:
            logger.info("ℹ️  No cookie preference center modal detected")
    except Exception as e:
        logger.info(f"ℹ️  Cookie preference center check: {e}")


    # Handle Cookie Consent popup
    logger.info("🔍 Checking for cookie consent popup...")
    cookie_accepted = False
    
    cookie_selectors = [
        'button#onetrust-accept-btn-handler',
        'button:has-text("Accept All Cookies")',
        '#onetrust-accept-btn-handler',
    ]
    
    for selector in cookie_selectors:
        try:
            cookie_button = await page.query_selector(selector)
            if cookie_button:
                is_visible = await cookie_button.is_visible()
                if is_visible:
                    logger.info(f"✅ Found cookie consent button: {selector}")
                    await cookie_button.click()
                    logger.info("🍪 Accepted all cookies!")
                    await asyncio.sleep(1)
                    cookie_accepted = True
                    break
        except Exception as e:
            continue
    
    if not cookie_accepted:
        logger.info("ℹ️  No cookie consent popup detected")
    
    # Handle Cookie Preference Center modal (blocks interactions)
    logger.info("🔍 Checking for cookie preference center modal...")
    try:
        # Check if preference center dialog is open
        pref_center = await page.query_selector('div[role="dialog"][aria-modal="true"][aria-label="Preference Center"]')
        if pref_center:
            is_visible = await pref_center.is_visible()
            if is_visible:
                logger.info("✅ Found cookie preference center modal - pressing Escape to close")
                await page.keyboard.press('Escape')
                await asyncio.sleep(1)
                logger.info("⌨️  Pressed Escape to dismiss preference center")
        else:
            logger.info("ℹ️  No cookie preference center modal detected")
    except Exception as e:
        logger.info(f"ℹ️  Cookie preference center check: {e}")
    
    logger.info("✅ Login completed successfully!")
    return page


async def navigate_to_claims_and_encounters(page, browser_manager, logger):
    """
    Navigate to Claims & Encounters form
    
    Args:
        page: The browser page object
        browser_manager: BrowserManager instance (for screenshots)
        logger: Logger instance
    
    Returns:
        form_frame: The frame containing the form (could be main page or iframe)
    """
    logger.info("🚀 Starting Navigation to Claims & Encounters")
    
    # Step 1: Click on Claims & Payments dropdown
    logger.info("🔍 Looking for 'Claims & Payments' menu...")
    await asyncio.sleep(2)
    
    claims_menu_clicked = False
    claims_menu_selectors = [
        # CSS selectors first — these work reliably with both Playwright and JS querySelector
        'button.NavDropdown__trigger[aria-label="Claims & Payments"]',
        '[aria-label="Claims & Payments"]',
        '[aria-label*="Claims"]',
        # Playwright-specific selectors as fallback
        'button:has-text("Claims & Payments")',
        'text=Claims & Payments',
        'a:has-text("Claims & Payments")',
    ]

    for selector in claims_menu_selectors:
        try:
            logger.info(f"   Trying: {selector}")
            element = await page.wait_for_selector(selector, timeout=3000, state='visible')
            if element and await element.is_visible():
                logger.info(f"✅ Found 'Claims & Payments' menu with: {selector}")
                # Scroll button into view in case nav is partially off-screen
                await element.scroll_into_view_if_needed()
                await asyncio.sleep(0.5)
                try:
                    # Use element handle click — more reliable than re-resolving by selector
                    await element.click(timeout=15000)
                except Exception as click_err:
                    logger.warning(f"   Standard click failed ({click_err}), falling back to JS click...")
                    # JS dispatch bypasses any intercepting overlay element
                    await page.evaluate('el => el.click()', element)
                await asyncio.sleep(2)
                claims_menu_clicked = True
                break
        except Exception as e:
            logger.debug(f"   Selector '{selector}' failed: {e}")
            continue
    
    if not claims_menu_clicked:
        await warn_screenshot_wait("⚠️  Could not find 'Claims & Payments' menu", page, logger)
    
    # Step 2: Click on Claims & Encounters from dropdown
    logger.info("🔍 Looking for 'Claims & Encounters' link in dropdown...")
    claims_clicked = False
    
    # Different possible selectors for Claims & Encounters
    # HTML: <a class="NavLinkItem__link" href="#/loadApp/?appUrl=...clmcrc/claims-ui...">
    #          <div title="Claims & Encounters" class="NavLinkItem__link--content">Claims & Encounters</div>
    #       </a>
    # Use timeout=8000 so the dropdown animation has time to finish before giving up.
    # Selector notes:
    # Both EDI Reporting Preferences and Claims & Encounters share 'clmcrc' in their href.
    # The hrefs use URL-encoded slashes (%2F), so 'clmcrc/claims-ui' never matches the raw
    # attribute value. Use 'claims-ui' alone — it has no slash, no encoding issue, and is
    # unique to this item. The title attribute is the safest CSS fallback.
    claims_selectors = [
        # href contains 'claims-ui' — unique to this item, no URL-encoding issues
        'a[href*="claims-ui"]',
        # title on the inner div — unique CSS attribute, valid for querySelector
        '[title="Claims & Encounters"]',
        # Playwright :has-text scoped to the anchor
        'a.NavLinkItem__link:has-text("Claims & Encounters")',
        # Broader Playwright fallback
        'a:has-text("Claims & Encounters")',
    ]

    for selector in claims_selectors:
        try:
            logger.info(f"   Trying: {selector}")
            # Use 8s timeout — dropdown menu needs time to animate open after the parent click
            element = await page.wait_for_selector(selector, timeout=8000, state='visible')
            if element and await element.is_visible():
                logger.info(f"✅ Found 'Claims & Encounters' link with: {selector}")
                await element.scroll_into_view_if_needed()
                await asyncio.sleep(0.5)
                try:
                    await element.click(timeout=15000)
                except Exception as click_err:
                    logger.warning(f"   Standard click failed ({click_err}), falling back to JS click...")
                    await page.evaluate('el => el.click()', element)
                await asyncio.sleep(3)
                claims_clicked = True
                break
        except Exception as e:
            logger.debug(f"   Selector '{selector}' failed: {e}")
            continue
    
    if not claims_clicked:
        await warn_screenshot_wait("⚠️  Could not find 'Claims & Encounters' link", page, logger)
        logger.info("📸 Taking screenshot to help locate the element...")
    
    # Wait for Claims & Encounters form to load completely
    logger.info("⏳ Waiting for Claims & Encounters form to fully load...")
    # Use EVENT-BASED checking instead of blind waiting
    await browser_manager.wait_for_page_fully_loaded(
        check_dom=True,
        check_resources=True, 
        check_network=True
    )
    
    # Check if form is in an iframe
    logger.info("🔍 Checking for iframes...")
    frames = page.frames
    logger.info(f"   Found {len(frames)} frames on the page")
    
    # Try to find the form in the main page first
    form_frame = page
    form_found = False
    
    try:
        await page.wait_for_selector('text=INSURANCE COMPANY/BENEFIT PLAN INFORMATION', timeout=5000)
        logger.info("✅ Form section found in main page!")
        form_found = True
    except:
        # Form not in main page, check iframes
        logger.info("   Form not in main page, checking iframes...")
        for frame in frames:
            try:
                form_element = await frame.query_selector('text=INSURANCE COMPANY/BENEFIT PLAN INFORMATION')
                if form_element:
                    logger.info(f"✅ Form found in iframe: {frame.url}")
                    form_frame = frame
                    form_found = True
                    break
            except:
                continue
    
    if not form_found:
        await warn_screenshot_wait("⚠️  Form section not found anywhere!", page, logger)
        await browser_manager.screenshot('data/output/debug_no_form.png')
        logger.info("   Screenshot saved: data/output/debug_no_form.png")
        logger.info("   Waiting additional 5 seconds...")
        await asyncio.sleep(5)
        # Try one more time with the main page
        form_frame = page
    
    await asyncio.sleep(2)
    logger.info("✅ Navigation to Claims & Encounters completed!")
    return form_frame


async def fill_insurance_selection(form_frame, provider_name, logger):
    """
    Fill Insurance Company/Benefit Plan Information section
    
    Args:
        form_frame: The iframe containing the form
        provider_name: Name of the insurance provider (e.g., 'PREMERA BLUE CROSS')
        logger: Logger instance
    """
    logger.info("📋 Filling Insurance Company/Benefit Plan Information...")
    
    try:
        # Organization already selected: Li's Spa
        org_value = await form_frame.input_value('input[name="organization"]')
        logger.info(f"✅ Organization already selected: {org_value}")
    except Exception as e:
        logger.warning(f"⚠️  Could not verify organization: {e}")
    
    # Claim Type
    try:
        logger.info("🔍 Filling Claim Type (MUI Autocomplete)...")
        autocomplete_inputs = await form_frame.query_selector_all('input[role="combobox"]')
        
        for idx, input_elem in enumerate(autocomplete_inputs):
            input_name = await input_elem.get_attribute('name')
            if input_name == 'transactionType':
                await input_elem.click()
                await asyncio.sleep(0.5)
                await form_frame.click('[role="option"]:has-text("Professional Claim")')
                logger.info("✅ Selected Claim Type: Professional Claim")
                break
    except Exception as e:
        logger.warning(f"⚠️  Could not fill Claim Type: {e}")
    
    await asyncio.sleep(1)
    
    # Payer
    try:
        logger.info("🔍 Filling Payer (MUI Autocomplete)...")
        autocomplete_inputs = await form_frame.query_selector_all('input[role="combobox"]')
        
        for idx, input_elem in enumerate(autocomplete_inputs):
            input_name = await input_elem.get_attribute('name')
            if input_name == 'payer':
                await input_elem.click()
                await asyncio.sleep(0.3)
                await input_elem.fill(provider_name)
                await asyncio.sleep(1)
                await form_frame.click(f'[role="option"]:has-text("{provider_name}")')
                logger.info(f"✅ Selected Payer: {provider_name}")
                break
    except Exception as e:
        logger.warning(f"⚠️  Could not fill Payer: {e}")
    
    await asyncio.sleep(1)
    
    # Responsibility Sequence
    try:
        resp_value = await form_frame.input_value('input[name="responsibilitySequence"]')
        logger.info(f"✅ Responsibility Sequence already selected: {resp_value}")
    except Exception as e:
        logger.warning(f"⚠️  Could not verify Responsibility Sequence: {e}")
    
    logger.info("✅ Insurance form filled successfully!")


async def fill_patient_information(form_frame, patient_data, browser_manager, logger):
    """
    Fill Patient Information section
    
    Args:
        form_frame: The iframe containing the form
        patient_data: Dictionary/Series with patient data from Excel
        browser_manager: BrowserManager instance (for screenshots)
        logger: Logger instance
    """
    logger.info("📋 Filling PATIENT INFORMATION form...")
    
    # Debug: Show available data
    logger.info("   📊 Available patient data columns:")
    for col in patient_data.index:
        value = patient_data.get(col)
        if pd.notna(value):
            logger.info(f"      - {col}: {value}")
        else:
            logger.info(f"      - {col}: (empty)")
    
    try:
        patient_section = await form_frame.query_selector('text=PATIENT INFORMATION')
        if not patient_section:
            logger.warning("⚠️  PATIENT INFORMATION section not found!")
        else:
            logger.info("   ✅ Verified PATIENT INFORMATION section exists")
    except Exception as e:
        logger.warning(f"   ⚠️  Could not verify section: {e}")
    
    # Last Name
    try:
        last_name_input = await form_frame.query_selector('input[name="patient.lastName"]')
        if last_name_input:
            await last_name_input.fill(str(patient_data['Last Name']))
            logger.info(f"   ✅ Last Name: {patient_data['Last Name']}")
    except Exception as e:
        logger.warning(f"   ⚠️  Could not fill Last Name: {e}")
    
    # First Name
    try:
        first_name_input = await form_frame.query_selector('input[name="patient.firstName"]')
        if first_name_input:
            await first_name_input.fill(str(patient_data['First Name']))
            logger.info(f"   ✅ First Name: {patient_data['First Name']}")
    except Exception as e:
        logger.warning(f"   ⚠️  Could not fill First Name: {e}")
    
    # Date of Birth
    try:
        dob = patient_data.get('Date of Birth')
        if pd.notna(dob):
            # Format date as MM/DD/YYYY, handling Timestamp, datetime, or string
            if isinstance(dob, pd.Timestamp):
                dob_formatted = dob.strftime('%m/%d/%Y')
            elif hasattr(dob, 'strftime'):
                dob_formatted = dob.strftime('%m/%d/%Y')
            else:
                # Parse string/unknown types to ensure correct format
                dob_formatted = pd.to_datetime(str(dob)).strftime('%m/%d/%Y')
            
            # Digits-only string for masked inputs (mask auto-inserts slashes)
            dob_digits = dob_formatted.replace('/', '')  # MMDDYYYY
            
            logger.info(f"   📅 DOB formatted: {dob_formatted} → digits: {dob_digits}")

            # Use the modern Locator API (wait_for_selector is deprecated).
            # state='attached' waits for DOM presence without requiring visibility,
            # which is necessary for MUI inputs inside overflow containers.
            dob_locator = None
            dob_selectors = [
                'input[name="patient.birthDate"]',
                'input[name="patient.dateOfBirth"]',
                'input[placeholder="mm/dd/yyyy"]',
                'input[placeholder*="mm/dd"]',
                'input[type="tel"][placeholder*="mm"]',
            ]
            for sel in dob_selectors:
                try:
                    loc = form_frame.locator(sel)
                    await loc.wait_for(state='attached', timeout=5000)
                    dob_locator = loc
                    logger.info(f"   🔎 DOB field attached via locator: '{sel}'")
                    break
                except Exception:
                    continue

            # Fallback: walk every frame (SPA may have swapped iframes)
            if dob_locator is None:
                page = await browser_manager.get_page()
                logger.info(f"   🔄 Scanning {len(page.frames)} frames for DOB input...")
                for i, frame in enumerate(page.frames):
                    if frame == form_frame:
                        continue
                    for sel in dob_selectors:
                        try:
                            loc = frame.locator(sel)
                            await loc.wait_for(state='attached', timeout=2000)
                            dob_locator = loc
                            form_frame = frame
                            logger.info(f"   🔎 DOB found in frame[{i}] via '{sel}'")
                            break
                        except Exception:
                            continue
                    if dob_locator is not None:
                        break

            dob_filled = False
            if dob_locator is not None:
                try:
                    await dob_locator.scroll_into_view_if_needed()
                    await asyncio.sleep(0.3)
                    await dob_locator.click()
                    await asyncio.sleep(0.2)
                    # Type digits one-by-one; masked input auto-inserts '/'
                    await dob_locator.press_sequentially(dob_digits, delay=50)
                    logger.info(f"   ✅ Date of Birth: {dob_formatted}")
                    dob_filled = True
                except Exception as ex:
                    logger.warning(f"   ⚠️ Found DOB field but could not fill it: {ex}")

            if not dob_filled:
                logger.warning(f"   ⚠️ Could not find Date of Birth field")
    except Exception as e:
        logger.warning(f"   ⚠️  Could not fill Date of Birth: {e}")
    
    # Gender
    try:
        gender = patient_data.get('Gender')
        logger.info(f"   🔍 Gender from Excel: '{gender}'")
        if pd.notna(gender):
            gender_input = await form_frame.query_selector('input[name="patient.genderCode"]')
            if gender_input:
                await gender_input.scroll_into_view_if_needed()
                await asyncio.sleep(0.3)
                
                # Check current value
                current_value = await gender_input.input_value()
                logger.info(f"      Current Gender value: '{current_value}'")
                
                # Click the Clear button if the field has a value
                if current_value:
                    try:
                        # Find the parent autocomplete container
                        gender_container = await gender_input.evaluate_handle('el => el.closest(".MuiAutocomplete-root")')
                        if gender_container:
                            # Find the clear button within the container
                            clear_button = await gender_container.query_selector('button[aria-label="Clear"]')
                            if clear_button:
                                is_visible = await clear_button.is_visible()
                                if is_visible:
                                    logger.info(f"      Clicking Clear button to remove '{current_value}'")
                                    await clear_button.click()
                                    await asyncio.sleep(0.5)
                                    logger.info(f"      Field cleared successfully")
                    except Exception as e:
                        logger.info(f"      Clear button not found or not clickable: {e}")
                
                # Now fill with new value
                await gender_input.click()
                await asyncio.sleep(0.3)
                
                # Type the new value
                gender_value = str(gender).strip()
                logger.info(f"      Typing Gender: '{gender_value}'")
                await gender_input.type(gender_value, delay=50)
                await asyncio.sleep(0.8)
                
                # Special handling for "Male" - need to navigate past "Female" which contains "male"
                if gender_value.upper() == "MALE":
                    logger.info(f"      Special handling for Male: pressing ArrowDown to skip Female")
                    # Wait for dropdown to be fully open
                    await asyncio.sleep(0.3)
                    # Press ArrowDown directly on the input field
                    await gender_input.press('ArrowDown')
                    await asyncio.sleep(0.3)
                    logger.info(f"      ArrowDown sent, now pressing Enter")
                    # Press Enter to select
                    await gender_input.press('Enter')
                    logger.info(f"   ✅ Gender: {gender_value} (via ArrowDown + Enter)")
                else:
                    # For Female or other values, try normal selection
                    try:
                        await form_frame.click(f'[role="option"]:has-text("{gender_value}")', timeout=2000)
                        logger.info(f"   ✅ Gender: {gender_value} (selected from dropdown)")
                    except:
                        # Fallback: press Enter
                        await press_enter(form_frame)
                        logger.info(f"   ✅ Gender: {gender_value} (via Enter key)")
                
                await asyncio.sleep(0.5)
    except Exception as e:
        logger.warning(f"   ⚠️  Could not fill Gender: {e}")
    
    # Relationship to Subscriber
    try:
        relationship_select = await form_frame.query_selector('select[name="patient.relationshipToSubscriber"]')
        if relationship_select:
            current_value = await relationship_select.input_value()
            logger.info(f"   ✅ Relationship: {current_value} (default)")
    except Exception as e:
        logger.warning(f"   ⚠️  Could not check Relationship: {e}")
    
    # Address
    try:
        address = patient_data.get('Address')
        logger.info(f"   🔍 Address from Excel: '{address}'")
        if pd.notna(address):
            # Try multiple selectors
            address_selectors = [
                'input[name="patient.addressLine1"]',
                'input[name="patient.address.address1"]',
                'label:has-text("Address") ~ input',
                'input[placeholder*="Address"]'
            ]
            
            address_filled = False
            for selector in address_selectors:
                try:
                    logger.info(f"      Trying selector: {selector}")
                    address_input = await form_frame.query_selector(selector)
                    if address_input:
                        logger.info(f"      Found address field with: {selector}")
                        await address_input.scroll_into_view_if_needed()
                        await asyncio.sleep(0.3)
                        await address_input.click()
                        await asyncio.sleep(0.2)
                        await address_input.fill(str(address))
                        logger.info(f"   ✅ Address: {address}")
                        address_filled = True
                        break
                except Exception as e:
                    logger.info(f"      Failed with {selector}: {e}")
                    continue
            
            if not address_filled:
                logger.warning(f"   ⚠️ Could not find Address field")
        else:
            logger.warning(f"   ⚠️ Address is empty or missing in Excel data")
    except Exception as e:
        logger.warning(f"   ⚠️  Could not fill Address: {e}")
    
    # Address 2 (optional)
    logger.info("   ℹ️  Address 2 left blank")
    
    # City
    try:
        city = patient_data.get('City')
        logger.info(f"   🔍 City from Excel: '{city}'")
        if pd.notna(city):
            # Try multiple selectors
            city_selectors = [
                'input[name="patient.city"]',
                'input[name="patient.address.city"]',
                'label:has-text("City") ~ input',
                'input[placeholder*="City"]'
            ]
            
            city_filled = False
            for selector in city_selectors:
                try:
                    logger.info(f"      Trying selector: {selector}")
                    city_input = await form_frame.query_selector(selector)
                    if city_input:
                        logger.info(f"      Found city field with: {selector}")
                        await city_input.scroll_into_view_if_needed()
                        await asyncio.sleep(0.3)
                        await city_input.click()
                        await asyncio.sleep(0.2)
                        await city_input.fill(str(city))
                        logger.info(f"   ✅ City: {city}")
                        city_filled = True
                        break
                except Exception as e:
                    logger.info(f"      Failed with {selector}: {e}")
                    continue
            
            if not city_filled:
                logger.warning(f"   ⚠️ Could not find City field")
        else:
            logger.warning(f"   ⚠️ City is empty or missing in Excel data")
    except Exception as e:
        logger.warning(f"   ⚠️  Could not fill City: {e}")
    
    # State
    try:
        state = patient_data.get('State')
        logger.info(f"   🔍 State from Excel: '{state}'")
        if pd.notna(state):
            # Try multiple selectors
            state_selectors = [
                'input[name="patient.stateCode"]',
                'input[name="patient.address.stateCode"]'
            ]
            
            state_filled = False
            for selector in state_selectors:
                try:
                    logger.info(f"      Trying selector: {selector}")
                    state_input = await form_frame.query_selector(selector)
                    if state_input:
                        logger.info(f"      Found state field with: {selector}")
                        await state_input.scroll_into_view_if_needed()
                        await asyncio.sleep(0.3)
                        
                        # Check current value
                        current_value = await state_input.input_value()
                        logger.info(f"      Current State value: '{current_value}'")
                        
                        # Click the Clear button if the field has a value
                        if current_value:
                            try:
                                # Find the parent autocomplete container
                                state_container = await state_input.evaluate_handle('el => el.closest(".MuiAutocomplete-root")')
                                if state_container:
                                    # Find the clear button within the container
                                    clear_button = await state_container.query_selector('button[aria-label="Clear"]')
                                    if clear_button:
                                        is_visible = await clear_button.is_visible()
                                        if is_visible:
                                            logger.info(f"      Clicking Clear button to remove '{current_value}'")
                                            await clear_button.click()
                                            await asyncio.sleep(0.5)
                                            logger.info(f"      Field cleared successfully")
                            except Exception as e:
                                logger.info(f"      Clear button not found or not clickable: {e}")
                        
                        # Now fill with new value
                        await state_input.click()
                        await asyncio.sleep(0.3)
                        
                        # Type the new value (use full state name, not abbreviation)
                        state_value = str(state).strip()
                        # Map common abbreviations to full names
                        state_mapping = {
                            'WA': 'Washington', 'CA': 'California', 'OR': 'Oregon',
                            'NY': 'New York', 'TX': 'Texas', 'FL': 'Florida',
                            'IL': 'Illinois', 'PA': 'Pennsylvania', 'OH': 'Ohio',
                            'GA': 'Georgia', 'NC': 'North Carolina', 'MI': 'Michigan',
                            'NJ': 'New Jersey', 'VA': 'Virginia', 'AZ': 'Arizona',
                            'MA': 'Massachusetts', 'TN': 'Tennessee', 'IN': 'Indiana',
                            'MO': 'Missouri', 'MD': 'Maryland', 'WI': 'Wisconsin',
                            'CO': 'Colorado', 'MN': 'Minnesota', 'SC': 'South Carolina',
                            'AL': 'Alabama', 'LA': 'Louisiana', 'KY': 'Kentucky',
                            'UT': 'Utah', 'CT': 'Connecticut', 'IA': 'Iowa',
                            'NV': 'Nevada', 'AR': 'Arkansas', 'MS': 'Mississippi',
                            'KS': 'Kansas', 'NM': 'New Mexico', 'NE': 'Nebraska',
                            'WV': 'West Virginia', 'ID': 'Idaho', 'HI': 'Hawaii',
                            'NH': 'New Hampshire', 'ME': 'Maine', 'RI': 'Rhode Island',
                            'MT': 'Montana', 'DE': 'Delaware', 'SD': 'South Dakota',
                            'ND': 'North Dakota', 'AK': 'Alaska', 'VT': 'Vermont',
                            'WY': 'Wyoming', 'DC': 'District of Columbia'
                        }
                        # Convert to full state name if it's an abbreviation
                        if state_value.upper() in state_mapping:
                            state_value = state_mapping[state_value.upper()]
                            logger.info(f"      Converted to full state name: '{state_value}'")
                        
                        logger.info(f"      Typing State: '{state_value}'")
                        await state_input.type(state_value, delay=50)
                        await asyncio.sleep(0.8)
                        
                        # Try to select from dropdown
                        try:
                            await form_frame.click(f'[role="option"]:has-text("{state_value}")', timeout=2000)
                            logger.info(f"   ✅ State: {state_value} (selected from dropdown)")
                        except:
                            # Fallback: press Enter
                            await press_enter(form_frame)
                            logger.info(f"   ✅ State: {state_value} (via Enter key)")
                        state_filled = True
                        break
                except Exception as e:
                    logger.info(f"      Failed with {selector}: {e}")
                    continue
            
            if not state_filled:
                logger.warning(f"   ⚠️ Could not find State field")
        else:
            logger.warning(f"   ⚠️ State is empty or missing in Excel data")
    except Exception as e:
        logger.warning(f"   ⚠️  Could not fill State: {e}")
    
    # Zip Code
    try:
        # Try both "Zip Code" and "Zip" column names
        zip_code = patient_data.get('Zip Code') if 'Zip Code' in patient_data.index else patient_data.get('Zip')
        logger.info(f"   🔍 Zip from Excel: '{zip_code}' (type: {type(zip_code)})")
        
        # Handle both string and numeric zip codes
        if pd.notna(zip_code):
            # Convert to string and remove any decimal points if it's a float
            if isinstance(zip_code, float):
                zip_str = str(int(zip_code))
            else:
                zip_str = str(zip_code).strip()
            
            logger.info(f"      Converted to: '{zip_str}'")
            
            # Try multiple selectors
            zip_selectors = [
                'input[name="patient.zipCode"]',
                'input[name="patient.address.postalCode"]',
                'label:has-text("Zip Code") ~ input',
                'input[placeholder*="Zip"]'
            ]
            
            zip_filled = False
            for selector in zip_selectors:
                try:
                    logger.info(f"      Trying selector: {selector}")
                    zip_input = await form_frame.query_selector(selector)
                    if zip_input:
                        logger.info(f"      Found zip field with: {selector}")
                        await zip_input.scroll_into_view_if_needed()
                        await asyncio.sleep(0.5)
                        
                        # Clear field first
                        await zip_input.click()
                        await asyncio.sleep(0.2)
                        await zip_input.fill('')
                        await asyncio.sleep(0.2)
                        
                        # Fill with zip code
                        await zip_input.fill(zip_str)
                        await asyncio.sleep(0.5)
                        
                        # Verify it was filled
                        filled_value = await zip_input.input_value()
                        logger.info(f"      Filled value: '{filled_value}'")
                        
                        if filled_value == zip_str:
                            logger.info(f"   ✅ Zip Code: {zip_str}")
                            zip_filled = True
                            break
                        else:
                            logger.warning(f"      Value mismatch: expected '{zip_str}', got '{filled_value}'")
                except Exception as e:
                    logger.info(f"      Failed with {selector}: {e}")
                    continue
            
            if not zip_filled:
                logger.warning(f"   ⚠️ Could not find or fill Zip Code field")
                # Take screenshot for debugging
                await browser_manager.screenshot('data/output/debug_zipcode.png')
                logger.info(f"      Screenshot saved: data/output/debug_zipcode.png")
        else:
            logger.warning(f"   ⚠️ Zip is empty or missing in Excel data")
    except Exception as e:
        logger.warning(f"   ⚠️  Could not fill Zip Code: {e}")
    
    logger.info("✅ Patient Information form filled!")


async def fill_subscriber_information(form_frame, patient_data, logger):
    """
    Fill Subscriber Information section
    
    Args:
        form_frame: The iframe containing the form
        patient_data: Dictionary/Series with patient data from Excel
        logger: Logger instance
    """
    logger.info("📋 Scrolling to SUBSCRIBER INFORMATION section...")
    
    try:
        subscriber_section = await form_frame.query_selector('text=SUBSCRIBER INFORMATION')
        if subscriber_section:
            await subscriber_section.scroll_into_view_if_needed()
            await asyncio.sleep(0.5)
            is_visible = await subscriber_section.is_visible()
            if is_visible:
                logger.info("   ✅ Scrolled to Subscriber Information section")
                logger.info("   ✅ SUBSCRIBER INFORMATION section is VISIBLE on screen")
    except Exception as e:
        logger.warning(f"   ⚠️  Could not scroll to Subscriber Information: {e}")
    
    logger.info("📋 Filling SUBSCRIBER INFORMATION section...")
    
    try:
        subscriber_section = await form_frame.query_selector('text=SUBSCRIBER INFORMATION')
        if not subscriber_section:
            logger.warning("   ⚠️  SUBSCRIBER INFORMATION section not found!")
        else:
            logger.info("   ✅ Verified SUBSCRIBER INFORMATION section exists")
    except Exception as e:
        logger.warning(f"   ⚠️  Could not verify section: {e}")
    
    # Subscriber/Insured ID
    try:
        # Try both possible column names
        subscriber_id = patient_data.get('Subscriber / Insured ID') if 'Subscriber / Insured ID' in patient_data.index else patient_data.get('Subscriber ID')
        logger.info(f"   🔍 Subscriber ID from Excel: '{subscriber_id}' (type: {type(subscriber_id)})")
        
        if pd.notna(subscriber_id):
            # Convert to string (handle numeric IDs)
            if isinstance(subscriber_id, float):
                subscriber_id_str = str(int(subscriber_id))
            else:
                subscriber_id_str = str(subscriber_id).strip()
            
            logger.info(f"      Converted to: '{subscriber_id_str}'")
            
            # Try multiple selectors
            subscriber_id_selectors = [
                'input[name="subscriber.memberId"]',
                'input[name="subscriber.subscriberId"]',
                'input[name="subscriberId"]',
                'label:has-text("Subscriber") ~ input',
                'label:has-text("Insured ID") ~ input'
            ]
            
            subscriber_filled = False
            for selector in subscriber_id_selectors:
                try:
                    logger.info(f"      Trying selector: {selector}")
                    subscriber_id_input = await form_frame.query_selector(selector)
                    if subscriber_id_input:
                        logger.info(f"      Found subscriber ID field with: {selector}")
                        
                        # Check if field is visible
                        is_visible = await subscriber_id_input.is_visible()
                        logger.info(f"      Field is visible: {is_visible}")
                        
                        if not is_visible:
                            logger.warning(f"      Field is not visible, trying to scroll...")
                        
                        await subscriber_id_input.scroll_into_view_if_needed()
                        await asyncio.sleep(0.8)
                        
                        # Focus the field
                        await subscriber_id_input.focus()
                        await asyncio.sleep(0.5)
                        
                        # Clear any existing content
                        await subscriber_id_input.evaluate('el => el.value = ""')
                        await asyncio.sleep(0.3)
                        
                        # Type the value (with delay between characters)
                        logger.info(f"      Typing value: '{subscriber_id_str}'...")
                        await subscriber_id_input.type(subscriber_id_str, delay=50)
                        await asyncio.sleep(0.8)
                        
                        # Trigger change and blur events (validates the field)
                        await subscriber_id_input.evaluate('el => { el.dispatchEvent(new Event("change", { bubbles: true })); el.blur(); }')
                        await asyncio.sleep(0.5)
                        
                        # Verify it was filled
                        filled_value = await subscriber_id_input.input_value()
                        logger.info(f"      Filled value: '{filled_value}'")
                        
                        if filled_value == subscriber_id_str:
                            logger.info(f"   ✅ Subscriber/Insured ID: {subscriber_id_str}")
                            subscriber_filled = True
                            break
                        else:
                            logger.warning(f"      Value mismatch: expected '{subscriber_id_str}', got '{filled_value}'")
                except Exception as e:
                    logger.info(f"      Failed with {selector}: {e}")
                    continue
            
            if not subscriber_filled:
                logger.warning(f"   ⚠️ Could not find or fill Subscriber ID field")
                logger.warning(f"   📄 Please verify Excel has 'Subscriber ID' column with data")
        else:
            logger.warning(f"   ⚠️ Subscriber ID is empty or missing in Excel data")
            logger.warning(f"   📄 Check Excel file - 'Subscriber ID' column should have a value")
    except Exception as e:
        logger.warning(f"   ⚠️  Could not fill Subscriber ID: {e}")
    
    # Authorized Plan to Remit Payment (Autocomplete field, not select)
    try:
        logger.info(f"   🔍 Setting Authorized Plan to Remit Payment: Y - Yes")
        
        # First try as autocomplete
        remit_autocomplete_selectors = [
            'input[name="claimInformation.benefitsAssignmentCertification"]',
            'input[name="subscriber.assignmentOfBenefits"]',
            'input[role="combobox"][name*="assignment"]',
            'input[role="combobox"][name*="benefit"]',
            'label:has-text("Authorized Plan to Remit Payment") ~ input'
        ]
        
        remit_filled = False
        for selector in remit_autocomplete_selectors:
            try:
                logger.info(f"      Trying autocomplete selector: {selector}")
                remit_input = await form_frame.query_selector(selector)
                if remit_input:
                    logger.info(f"      Found field with: {selector}")
                    await remit_input.scroll_into_view_if_needed()
                    await asyncio.sleep(0.5)
                    await remit_input.click()
                    await asyncio.sleep(0.3)
                    await remit_input.fill('Y')
                    await asyncio.sleep(0.5)
                    
                    # Try to click the option
                    try:
                        await form_frame.click('[role="option"]:has-text("Y - Yes")', timeout=2000)
                        logger.info("      Clicked option: Y - Yes")
                    except:
                        # Try pressing Enter
                        await press_enter(form_frame)
                        logger.info("      Pressed Enter to select")
                    
                    await asyncio.sleep(0.3)
                    logger.info(f"   ✅ Authorized Plan to Remit Payment: Y - Yes")
                    remit_filled = True
                    break
            except Exception as e:
                logger.info(f"      Failed with {selector}: {e}")
                continue
        
        # If autocomplete didn't work, try as select dropdown
        if not remit_filled:
            logger.info(f"      Trying as select dropdown...")
            try:
                remit_select = await form_frame.query_selector('select[name="subscriber.assignmentOfBenefits"]')
                if remit_select:
                    logger.info(f"      Found select dropdown")
                    await remit_select.scroll_into_view_if_needed()
                    await asyncio.sleep(0.3)
                    await remit_select.select_option(value='Y')
                    logger.info(f"   ✅ Authorized Plan to Remit Payment: Y - Yes")
                    remit_filled = True
            except Exception as e:
                logger.info(f"      Failed with select dropdown: {e}")
        
        if not remit_filled:
            logger.warning(f"   ⚠️ Could not find or fill Authorized Plan to Remit Payment field")
    except Exception as e:
        logger.warning(f"   ⚠️  Could not fill Authorized Plan to Remit Payment: {e}")
    
    logger.info("✅ Subscriber Information section filled!")


async def fill_billing_provider_information(form_frame, patient_data, logger):
    """
    Fill Billing Provider Information section
    
    Args:
        form_frame: The iframe containing the form
        patient_data: Dictionary/Series with patient data from Excel
        logger: Logger instance
    """
    logger.info("📋 Scrolling to BILLING PROVIDER INFORMATION section...")
    
    try:
        billing_section = await form_frame.query_selector('text=BILLING PROVIDER INFORMATION')
        if billing_section:
            await billing_section.scroll_into_view_if_needed()
            await asyncio.sleep(0.5)
            is_visible = await billing_section.is_visible()
            if is_visible:
                logger.info("   ✅ Scrolled to Billing Provider Information section")
                logger.info("   ✅ BILLING PROVIDER INFORMATION section is VISIBLE on screen")
    except Exception as e:
        logger.warning(f"   ⚠️  Could not scroll to Billing Provider: {e}")
    
    logger.info("📋 Filling BILLING PROVIDER INFORMATION section...")
    
    # Debug: Check available provider columns from Excel
    logger.info("   🔍 Checking Excel for provider data columns...")
    excel_provider_columns = ['Organization / Last Name', 'First Name', 'NPI']
    for col in excel_provider_columns:
        if col in patient_data.index:
            value = patient_data.get(col)
            if pd.notna(value):
                logger.info(f"      ✓ {col}: {value}")
            else:
                logger.info(f"      ✗ {col}: (empty)")
        else:
            logger.info(f"      ✗ {col}: (column not in Excel)")
    
    # Hardcoded provider values
    logger.info("   🔧 Using hardcoded values:")
    logger.info(f"      • EIN: 334771793")
    logger.info(f"      • Address: 13200 Old Redmond Road, STE 130")
    logger.info(f"      • City: Redmond")
    logger.info(f"      • State: Washington")
    logger.info(f"      • Zip Code: 980521819")
    
    try:
        billing_section = await form_frame.query_selector('text=BILLING PROVIDER INFORMATION')
        if not billing_section:
            logger.warning("   ⚠️  BILLING PROVIDER INFORMATION section not found!")
        else:
            logger.info("   ✅ Verified BILLING PROVIDER INFORMATION section exists")
    except Exception as e:
        logger.warning(f"   ⚠️  Could not verify section: {e}")
    
    # Organization / Last Name (Column N)
    try:
        provider_last_name = patient_data.get('Organization / Last Name')
        logger.info(f"   🔍 Organization / Last Name from Excel Column N: '{provider_last_name}'")
        if pd.notna(provider_last_name):
            billing_name_input = await form_frame.query_selector('input[name="billingProvider.lastName"]')
            if billing_name_input:
                await billing_name_input.scroll_into_view_if_needed()
                await asyncio.sleep(0.1)
                await billing_name_input.click()
                await billing_name_input.fill(str(provider_last_name))
                await asyncio.sleep(0.1)
                logger.info(f"   ✅ Organization / Last Name: {provider_last_name}")
            else:
                logger.warning(f"   ⚠️  Organization / Last Name field not found!")
        else:
            logger.warning(f"   ⚠️  Organization / Last Name is empty or missing in Excel Column N")
    except Exception as e:
        logger.warning(f"   ⚠️  Could not fill Organization / Last Name: {e}")
    
   # First Name (Column O)
    try:
        # Try multiple possible column names (Excel may have duplicate "First Name" columns)
        provider_first_name = None
        possible_columns = ['Provider First Name', 'First Name.1', 'First Name']
        
        for col_name in possible_columns:
            if col_name in patient_data.index:
                temp_value = patient_data.get(col_name)
                if pd.notna(temp_value):
                    provider_first_name = temp_value
                    logger.info(f"   🔍 Found provider first name in column: '{col_name}' = '{provider_first_name}'")
                    break
        
        if provider_first_name is None:
            logger.warning(f"   ⚠️  Could not find provider first name in any of these columns: {possible_columns}")
            logger.info(f"   📄 Available columns in Excel: {list(patient_data.index)}")
        
        logger.info(f"   🔍 First Name from Excel Column O: '{provider_first_name}'")
        if pd.notna(provider_first_name):
            billing_first_input = await form_frame.query_selector('input[name="billingProvider.firstName"]')
            if billing_first_input:
                await billing_first_input.scroll_into_view_if_needed()
                await asyncio.sleep(0.1)
                await billing_first_input.click()
                await billing_first_input.fill(str(provider_first_name))
                await asyncio.sleep(0.1)
                logger.info(f"   ✅ First Name: {provider_first_name}")
            else:
                logger.warning(f"   ⚠️  First Name field not found!")
        else:
            logger.warning(f"   ⚠️  First Name is empty or missing in Excel Column O")
    except Exception as e:
        logger.warning(f"   ⚠️  Could not fill First Name: {e}")
    
    # NPI (Column P - REQUIRED)
    try:
        provider_npi = patient_data.get('NPI')
        logger.info(f"   🔍 NPI from Excel Column P: '{provider_npi}'")
        if pd.notna(provider_npi):
            # Convert to string if numeric
            if isinstance(provider_npi, float):
                provider_npi_str = str(int(provider_npi))
            else:
                provider_npi_str = str(provider_npi).strip()
            
            npi_input = await form_frame.query_selector('input[name="billingProvider.npi"]')
            if npi_input:
                await npi_input.scroll_into_view_if_needed()
                await asyncio.sleep(0.1)
                await npi_input.click()
                await npi_input.fill(provider_npi_str)
                await asyncio.sleep(0.1)
                logger.info(f"   ✅ NPI: {provider_npi_str}")
            else:
                logger.warning(f"   ⚠️  NPI field not found!")
        else:
            logger.warning(f"   ⚠️  NPI is empty or missing in Excel Column P (REQUIRED FIELD!)")
    except Exception as e:
        logger.warning(f"   ⚠️  Could not fill NPI: {e}")
    
    # EIN (HARDCODED - REQUIRED)
    try:
        provider_ein = "334771793"
        logger.info(f"   🔧 Using hardcoded EIN: {provider_ein}")
        ein_input = await form_frame.query_selector('input[name="billingProvider.taxId.ein"]')
        if ein_input:
            await ein_input.scroll_into_view_if_needed()
            await asyncio.sleep(0.1)
            await ein_input.click()
            await ein_input.fill(provider_ein)
            await asyncio.sleep(1.5)  # Extra delay after EIN to allow form to update
            logger.info(f"   ✅ EIN: {provider_ein}")
        else:
            logger.warning(f"   ⚠️  EIN field not found!")
    except Exception as e:
        logger.warning(f"   ⚠️  Could not fill Provider EIN: {e}")
    
    # Address (HARDCODED - REQUIRED)
    try:
        provider_address = "13200 Old Redmond Road, STE 130"
        logger.info(f"   🔧 Using hardcoded Address: {provider_address}")
        address_input = await form_frame.query_selector('input[name="billingProvider.addressLine1"]')
        if address_input:
            await address_input.scroll_into_view_if_needed()
            await asyncio.sleep(0.1)
            await address_input.click()
            await address_input.fill(provider_address)
            await asyncio.sleep(0.1)
            logger.info(f"   ✅ Address: {provider_address}")
        else:
            logger.warning(f"   ⚠️  Address field not found!")
    except Exception as e:
        logger.warning(f"   ⚠️  Could not fill Provider Address: {e}")
    
    # City (HARDCODED - REQUIRED)
    try:
        provider_city = "Redmond"
        logger.info(f"   🔧 Using hardcoded City: {provider_city}")
        city_input = await form_frame.query_selector('input[name="billingProvider.city"]')
        if city_input:
            await city_input.scroll_into_view_if_needed()
            await asyncio.sleep(0.1)
            await city_input.click()
            await city_input.fill(provider_city)
            await asyncio.sleep(0.1)
            logger.info(f"   ✅ City: {provider_city}")
        else:
            logger.warning(f"   ⚠️  City field not found!")
    except Exception as e:
        logger.warning(f"   ⚠️  Could not fill Provider City: {e}")
    
    # State (HARDCODED - REQUIRED - autocomplete)
    try:
        provider_state = "Washington"
        logger.info(f"   🔧 Using hardcoded State: {provider_state}")
        state_input = await form_frame.query_selector('input[name="billingProvider.stateCode"]')
        if state_input:
            await state_input.scroll_into_view_if_needed()
            await asyncio.sleep(0.5)
            await state_input.click()
            await asyncio.sleep(0.3)
            await state_input.fill(provider_state)
            await asyncio.sleep(0.5)
            try:
                await form_frame.click(f'[role="option"]:has-text("{provider_state}")', timeout=2000)
                logger.info(f"   ✅ State: {provider_state}")
            except:
                await press_enter(form_frame)
                logger.info(f"   ✅ State: {provider_state} (via keyboard)")
        else:
            logger.warning(f"   ⚠️  State field not found!")
    except Exception as e:
        logger.warning(f"   ⚠️  Could not fill Provider State: {e}")
    
    # Zip Code (HARDCODED - REQUIRED)
    try:
        provider_zip = "980521819"
        logger.info(f"   🔧 Using hardcoded Zip Code: {provider_zip}")
        zip_input = await form_frame.query_selector('input[name="billingProvider.zipCode"]')
        if zip_input:
            await zip_input.scroll_into_view_if_needed()
            await asyncio.sleep(0.1)
            await zip_input.click()
            await zip_input.fill(provider_zip)
            await asyncio.sleep(0.1)
            logger.info(f"   ✅ Zip Code: {provider_zip}")
        else:
            logger.warning(f"   ⚠️  Zip Code field not found!")
    except Exception as e:
        logger.warning(f"   ⚠️  Could not fill Provider Zip Code: {e}")
    
    # Specialty Code (HARDCODED - Autocomplete field)
    try:
        specialty_code = "2257"
        logger.info(f"   🔧 Using hardcoded Specialty Code: {specialty_code}")
        
        # Try multiple possible selectors for specialty code
        specialty_selectors = [
            'input[name="billingProvider.taxonomyCode"]',
            'input[name="billingProvider.specialtyCode"]',
            'input[placeholder*="Type to search"]',
            'input[role="combobox"][name*="taxonomy"]',
            'input[role="combobox"][name*="specialty"]'
        ]
        
        specialty_filled = False
        for selector in specialty_selectors:
            try:
                logger.info(f"      Trying specialty selector: {selector}")
                specialty_input = await form_frame.query_selector(selector)
                if specialty_input:
                    # Check if this is the right field by checking nearby label or attributes
                    logger.info(f"      Found specialty field with: {selector}")
                    
                    await specialty_input.scroll_into_view_if_needed()
                    await asyncio.sleep(0.8)
                    
                    # Click to focus
                    await specialty_input.click()
                    await asyncio.sleep(0.5)
                    
                    # Clear any existing content
                    await specialty_input.fill('')
                    await asyncio.sleep(0.3)
                    
                    # Type the specialty code
                    await specialty_input.fill(specialty_code)
                    logger.info(f"      Typed specialty code: {specialty_code}")
                    await asyncio.sleep(1.5)
                    
                    # Try to select from dropdown if it appears
                    try:
                        # Try exact match first
                        await form_frame.click(f'[role="option"]:has-text("{specialty_code}")', timeout=2000)
                        logger.info(f"   ✅ Specialty Code: {specialty_code} (selected from dropdown)")
                        specialty_filled = True
                        break
                    except:
                        # Try pressing Enter to confirm
                        logger.info(f"      No dropdown found, pressing Enter...")
                        await press_enter(form_frame)
                        await asyncio.sleep(0.5)
                        
                        # Verify if it was filled
                        filled_value = await specialty_input.input_value()
                        if filled_value:
                            logger.info(f"   ✅ Specialty Code: {specialty_code}")
                            specialty_filled = True
                            break
                        else:
                            logger.info(f"      Field still empty, trying next selector...")
            except Exception as e:
                logger.info(f"      Failed with {selector}: {e}")
                continue
        
        if not specialty_filled:
            logger.warning(f"   ⚠️  Specialty Code field not found or could not be filled!")
            logger.info(f"   💡 Please manually fill Specialty Code: {specialty_code}")
    except Exception as e:
        logger.warning(f"   ⚠️  Could not fill Specialty Code: {e}")
    
    logger.info("✅ Billing Provider Information section completed!")


async def fill_claim_information(form_frame, patient_data, logger):
    """
    Fill Claim Information section
    
    Args:
        form_frame: The iframe containing the form
        patient_data: Dictionary/Series with patient data from Excel
        logger: Logger instance
    """
    logger.info("")
    logger.info("="*60)
    logger.info("📋 CLAIM INFORMATION SECTION")
    logger.info("="*60)
    
    try:
        claim_section = await form_frame.query_selector('text=CLAIM INFORMATION')
        if claim_section:
            await claim_section.scroll_into_view_if_needed()
            await asyncio.sleep(0.5)
            is_visible = await claim_section.is_visible()
            if is_visible:
                logger.info("✅ CLAIM INFORMATION section is visible")
    except Exception as e:
        logger.warning(f"⚠️  Could not scroll to Claim Information: {e}")
    
    logger.info("📋 Filling CLAIM INFORMATION section...")
    
    # Patient Control Number / Claim Number (REQUIRED - from Excel Column R)
    try:
        # Column R in Excel should contain Patient Control Number
        control_number = patient_data.get('Patient Control Number / Claim Number')
        if pd.isna(control_number):
            # Try alternative column names
            control_number = patient_data.get('Patient Control Number')
        if pd.isna(control_number):
            control_number = patient_data.get('Claim Number')
        
        logger.info(f"   🔍 Patient Control Number from Excel Column R: '{control_number}'")
        
        if pd.notna(control_number):
            # Convert to string if numeric
            if isinstance(control_number, float):
                control_number_str = str(int(control_number))
            else:
                control_number_str = str(control_number).strip()
            
            control_input = await form_frame.query_selector('input[name="claimInformation.controlNumber"]')
            if control_input:
                await control_input.scroll_into_view_if_needed()
                await asyncio.sleep(0.1)
                await control_input.click()
                await control_input.fill(control_number_str)
                await asyncio.sleep(0.1)
                logger.info(f"   ✅ Patient Control Number: {control_number_str}")
            else:
                logger.warning(f"   ⚠️  Patient Control Number field not found!")
        else:
            logger.warning(f"   ⚠️  Patient Control Number is empty in Excel Column R (REQUIRED FIELD!)")
    except Exception as e:
        logger.warning(f"   ⚠️  Could not fill Patient Control Number: {e}")
    
    # Place of Service (REQUIRED - autocomplete)
    try:
        place_of_service = "11 - Office"  # Hardcoded default
        logger.info(f"   🔧 Using default Place of Service: {place_of_service}")
        
        pos_input = await form_frame.query_selector('input[name="claimInformation.placeOfServiceCode"]')
        if pos_input:
            await pos_input.scroll_into_view_if_needed()
            await asyncio.sleep(0.5)
            await pos_input.click()
            await asyncio.sleep(0.3)
            await pos_input.fill("11")
            await asyncio.sleep(0.8)
            try:
                await form_frame.click('[role="option"]:has-text("11 - Office")', timeout=2000)
                logger.info(f"   ✅ Place of Service: {place_of_service}")
            except:
                await press_enter(form_frame)
                logger.info(f"   ✅ Place of Service: {place_of_service} (via keyboard)")
        else:
            logger.warning(f"   ⚠️  Place of Service field not found!")
    except Exception as e:
        logger.warning(f"   ⚠️  Could not fill Place of Service: {e}")
    
    # Frequency Type (REQUIRED - autocomplete)
    try:
        frequency_type = "1 - Admit Through Discharge Claim"
        logger.info(f"   🔧 Using default Frequency Type: {frequency_type}")
        
        freq_input = await form_frame.query_selector('input[name="claimInformation.frequencyTypeCode"]')
        if freq_input:
            await freq_input.scroll_into_view_if_needed()
            await asyncio.sleep(0.5)
            await freq_input.click()
            await asyncio.sleep(0.3)
            await freq_input.fill("1")
            await asyncio.sleep(0.8)
            try:
                await form_frame.click('[role="option"]:has-text("1 - Admit Through Discharge Claim")', timeout=2000)
                logger.info(f"   ✅ Frequency Type: {frequency_type}")
            except:
                await press_enter(form_frame)
                logger.info(f"   ✅ Frequency Type: {frequency_type} (via keyboard)")
        else:
            logger.warning(f"   ⚠️  Frequency Type field not found!")
    except Exception as e:
        logger.warning(f"   ⚠️  Could not fill Frequency Type: {e}")
    
    # Provider Accepts Assignment (REQUIRED - autocomplete)
    try:
        provider_assignment = "A - Assigned"
        logger.info(f"   🔧 Using default Provider Accepts Assignment: {provider_assignment}")
        
        assignment_input = await form_frame.query_selector('input[name="claimInformation.providerAcceptAssignmentCode"]')
        if assignment_input:
            await assignment_input.scroll_into_view_if_needed()
            await asyncio.sleep(0.5)
            await assignment_input.click()
            await asyncio.sleep(0.3)
            await assignment_input.fill("A")
            await asyncio.sleep(0.8)
            try:
                await form_frame.click('[role="option"]:has-text("A - Assigned")', timeout=2000)
                logger.info(f"   ✅ Provider Accepts Assignment: {provider_assignment}")
            except:
                await press_enter(form_frame)
                logger.info(f"   ✅ Provider Accepts Assignment: {provider_assignment} (via keyboard)")
        else:
            logger.warning(f"   ⚠️  Provider Accepts Assignment field not found!")
    except Exception as e:
        logger.warning(f"   ⚠️  Could not fill Provider Accepts Assignment: {e}")
    
    # Release of Information (REQUIRED - autocomplete)
    try:
        release_info = "Y - Yes"
        logger.info(f"   🔧 Using default Release of Information: {release_info}")
        
        release_input = await form_frame.query_selector('input[name="claimInformation.informationReleaseCode"]')
        if release_input:
            await release_input.scroll_into_view_if_needed()
            await asyncio.sleep(0.5)
            await release_input.click()
            await asyncio.sleep(0.3)
            await release_input.fill("Y")
            await asyncio.sleep(0.8)
            try:
                await form_frame.click('[role="option"]:has-text("Y - Yes")', timeout=2000)
                logger.info(f"   ✅ Release of Information: {release_info}")
            except:
                await press_enter(form_frame)
                logger.info(f"   ✅ Release of Information: {release_info} (via keyboard)")
        else:
            logger.warning(f"   ⚠️  Release of Information field not found!")
    except Exception as e:
        logger.warning(f"   ⚠️  Could not fill Release of Information: {e}")
    
    # Provider Signature on File (REQUIRED - autocomplete)
    try:
        signature_on_file = "Y - Yes"
        logger.info(f"   🔧 Using default Provider Signature on File: {signature_on_file}")
        
        signature_input = await form_frame.query_selector('input[name="claimInformation.providerSignatureOnFile"]')
        if signature_input:
            await signature_input.scroll_into_view_if_needed()
            await asyncio.sleep(0.5)
            await signature_input.click()
            await asyncio.sleep(0.3)
            await signature_input.fill("Y")
            await asyncio.sleep(0.8)
            try:
                await form_frame.click('[role="option"]:has-text("Y - Yes")', timeout=2000)
                logger.info(f"   ✅ Provider Signature on File: {signature_on_file}")
            except:
                await press_enter(form_frame)
                logger.info(f"   ✅ Provider Signature on File: {signature_on_file} (via keyboard)")
        else:
            logger.warning(f"   ⚠️  Provider Signature on File field not found!")
    except Exception as e:
        logger.warning(f"   ⚠️  Could not fill Provider Signature on File: {e}")
    
    logger.info("")
    logger.info("✅ CLAIM INFORMATION section completed!")
    await asyncio.sleep(1)


async def fill_diagnosis_codes(form_frame, patient_data, logger):
    """
    Fill Diagnosis Codes section (maximum 3 codes)
    
    Args:
        form_frame: The iframe containing the form
        patient_data: Dictionary/Series with patient data from Excel
        logger: Logger instance
    
    Returns:
        tuple: (num_codes, valid_codes) for use in Lines section
    """
    logger.info("")
    logger.info("="*60)
    logger.info("📋 DIAGNOSIS CODES SECTION")
    logger.info("="*60)
    
    # Scroll to section
    try:
        diag_section = await form_frame.query_selector('text=DIAGNOSIS CODES')
        if diag_section:
            await diag_section.scroll_into_view_if_needed()
            await asyncio.sleep(0.5)
            is_visible = await diag_section.is_visible()
            if is_visible:
                logger.info("✅ DIAGNOSIS CODES section is visible")
    except Exception as e:
        logger.warning(f"⚠️  Could not scroll to DIAGNOSIS CODES section: {e}")
    
    logger.info("📋 Filling DIAGNOSIS CODES section...")
    
    # Check all diagnosis codes upfront
    diag_code_1 = patient_data.get('PRINCIPAL DIAGNOSIS CODE 1')
    diag_code_2 = patient_data.get('DIAGNOSIS CODE 2')
    diag_code_3 = patient_data.get('DIAGNOSIS CODE 3')
    
    # Debug: Show what we found in Excel
    logger.info(f"   🔍 From Excel:")
    logger.info(f"      Principal Diagnosis Code 1: {diag_code_1 if pd.notna(diag_code_1) else '(empty)'}")
    logger.info(f"      Diagnosis Code 2: {diag_code_2 if pd.notna(diag_code_2) else '(empty)'}")
    logger.info(f"      Diagnosis Code 3: {diag_code_3 if pd.notna(diag_code_3) else '(empty)'}")
    
    valid_codes = []
    if pd.notna(diag_code_1):
        valid_codes.append(('PRINCIPAL DIAGNOSIS CODE 1', str(diag_code_1), 0))
    if pd.notna(diag_code_2):
        valid_codes.append(('DIAGNOSIS CODE 2', str(diag_code_2), 1))
    if pd.notna(diag_code_3):
        valid_codes.append(('DIAGNOSIS CODE 3', str(diag_code_3), 2))
    
    num_codes = len(valid_codes)
    logger.info(f"   ℹ️  Found {num_codes} diagnosis code(s) to fill in form")
    
    if num_codes == 0:
        logger.warning("   ⚠️  No diagnosis codes found in Excel data")
        return (0, [])
    
    # Fill Principal Diagnosis Code 1
    try:
        code_name, code_value, code_index = valid_codes[0]
        principal_input = await form_frame.query_selector('input[name="claimInformation.diagnoses.0.code"]')
        if principal_input:
            await principal_input.scroll_into_view_if_needed()
            await asyncio.sleep(0.3)
            await principal_input.click()
            await asyncio.sleep(0.3)
            await principal_input.fill(code_value)
            await asyncio.sleep(0.5)
            try:
                await form_frame.click(f'[role="option"]:has-text("{code_value}")', timeout=2000)
                logger.info(f"   ✅ Principal Diagnosis Code: {code_value}")
            except:
                await press_enter(form_frame)
                logger.info(f"   ✅ Principal Diagnosis Code: {code_value} (via keyboard)")
            await asyncio.sleep(2)
        else:
            logger.warning("   ⚠️  Principal Diagnosis Code field not found")
    except Exception as e:
        logger.warning(f"   ⚠️  Could not fill Principal Diagnosis Code: {e}")
    
    # Handle additional diagnosis codes (2 and 3)
    for i in range(1, num_codes):
        try:
            code_name, code_value, code_index = valid_codes[i]
            
            # Scroll to DIAGNOSIS CODES section
            diag_section = await form_frame.query_selector('text=DIAGNOSIS CODES')
            if diag_section:
                await diag_section.scroll_into_view_if_needed()
                await asyncio.sleep(0.5)
            
            # Find and click Add button
            add_button = await form_frame.query_selector('button[aria-label="Add button"]')
            if not add_button:
                all_add_buttons = await form_frame.query_selector_all('button:has-text("Add")')
                if all_add_buttons:
                    add_button = all_add_buttons[-1]
            
            if add_button:
                await add_button.scroll_into_view_if_needed()
                await asyncio.sleep(0.5)
                await add_button.click()
                logger.info(f"   ✅ Clicked Add button for {code_name}")
                await asyncio.sleep(3)
                
                # Find the new diagnosis code field with retries
                diag_input = None
                field_name = f'input[name="claimInformation.diagnoses.{code_index}.code"]'
                for attempt in range(3):
                    diag_input = await form_frame.query_selector(field_name)
                    if diag_input:
                        logger.info(f"   ✅ Found {code_name} field (attempt {attempt + 1})")
                        break
                    logger.info(f"   ⏳ Waiting for {code_name} field (attempt {attempt + 1}/3)...")
                    await asyncio.sleep(1.5)
                
                if diag_input:
                    await diag_input.scroll_into_view_if_needed()
                    await asyncio.sleep(0.3)
                    await diag_input.click()
                    await asyncio.sleep(0.3)
                    await diag_input.fill(code_value)
                    await asyncio.sleep(0.5)
                    try:
                        await form_frame.click(f'[role="option"]:has-text("{code_value}")', timeout=2000)
                        logger.info(f"   ✅ {code_name}: {code_value}")
                    except:
                        await press_enter(form_frame)
                        logger.info(f"   ✅ {code_name}: {code_value} (via keyboard)")
                    await asyncio.sleep(2)
                else:
                    logger.warning(f"   ⚠️  {code_name} field not found after clicking Add")
            else:
                logger.warning(f"   ⚠️  Add button not found for {code_name}")
        except Exception as e:
            logger.warning(f"   ⚠️  Could not fill {code_name}: {e}")
    
    logger.info("")
    logger.info("✅ Diagnosis Codes section completed!")
    await asyncio.sleep(1)
    
    return (num_codes, valid_codes)


async def fill_lines_section(form_frame, patient_data, num_codes, valid_codes, provider_name, logger):
    """
    Fill Lines section with service information
    
    Args:
        form_frame: The iframe containing the form
        patient_data: Dictionary/Series with patient data from Excel
        num_codes: Number of diagnosis codes
        valid_codes: List of valid diagnosis codes
        provider_name: Insurance provider name for provider-specific logic
        logger: Logger instance
    """
    logger.info("")
    logger.info("="*60)
    logger.info("📋 LINES SECTION")
    logger.info("="*60)
    
    # Scroll to LINES section
    try:
        lines_section = await form_frame.query_selector('text=LINES')
        if lines_section:
            await lines_section.scroll_into_view_if_needed()
            await asyncio.sleep(0.5)
            is_visible = await lines_section.is_visible()
            if is_visible:
                logger.info("✅ LINES section is visible")
    except Exception as e:
        logger.warning(f"⚠️  Could not scroll to LINES section: {e}")
    
    logger.info("📋 Filling LINES section...")
    
    # Service From Date (from Excel column AB)
    try:
        # Try multiple possible column names for Service From Date (column AB)
        service_date = None
        possible_date_columns = ['Service From Date', 'SERVICE FROM DATE', 'Date of Service', 'Service Date', 'DOS']
        
        for col_name in possible_date_columns:
            if col_name in patient_data.index:
                temp_date = patient_data.get(col_name)
                if pd.notna(temp_date):
                    service_date = temp_date
                    logger.info(f"   🔍 Found Service From Date in column: '{col_name}'")
                    break
        
        if pd.notna(service_date):
            if isinstance(service_date, pd.Timestamp):
                service_date_str = service_date.strftime('%m/%d/%Y')
            else:
                service_date_str = str(service_date)
            
            service_from_input = await form_frame.query_selector('input[name="claimInformation.serviceLines.0.fromDate"]')
            if service_from_input:
                await service_from_input.scroll_into_view_if_needed()
                await asyncio.sleep(0.1)
                await service_from_input.click()
                await service_from_input.fill(service_date_str)
                await asyncio.sleep(0.1)
                logger.info(f"   ✅ Service From Date: {service_date_str}")
            else:
                logger.warning("   ⚠️  Service From Date field not found")
        else:
            logger.warning(f"   ⚠️  Service From Date not found in Excel columns: {possible_date_columns}")
    except Exception as e:
        logger.warning(f"   ⚠️  Could not fill Service From Date: {e}")
    
    # Place of Service (hardcoded: 11 - Office - autocomplete field)
    try:
        place_of_service = "11 - Office"
        logger.info(f"   🔧 Using Place of Service: {place_of_service}")
        
        pos_input = await form_frame.query_selector('input[name="claimInformation.serviceLines.0.placeOfServiceCode"]')
        if pos_input:
            await pos_input.scroll_into_view_if_needed()
            await asyncio.sleep(0.3)
            await pos_input.click()
            await asyncio.sleep(0.3)
            await pos_input.fill("11")
            await asyncio.sleep(0.8)
            try:
                await form_frame.click('[role="option"]:has-text("11 - Office")', timeout=2000)
                logger.info(f"   ✅ Place of Service: {place_of_service}")
            except:
                await press_enter(form_frame)
                logger.info(f"   ✅ Place of Service: {place_of_service} (via keyboard)")
        else:
            logger.warning("   ⚠️  Place of Service field not found")
    except Exception as e:
        logger.warning(f"   ⚠️  Could not fill Place of Service: {e}")
    
    # Procedure Code (from Excel column "PROCEDURE CODE")
    try:
        procedure_code = patient_data.get('PROCEDURE CODE')
        logger.info(f"   🔍 Procedure Code from Excel: '{procedure_code}'")
        
        if pd.notna(procedure_code):
            # Convert to integer to ensure whole number (remove decimal point)
            procedure_code_str = str(int(float(procedure_code))).strip()
            logger.info(f"   🔧 Using procedure code: {procedure_code_str}")
            
            procedure_input = await form_frame.query_selector('input[name="claimInformation.serviceLines.0.procedureCode"]')
            if procedure_input:
                await procedure_input.scroll_into_view_if_needed()
                await asyncio.sleep(0.3)
                await procedure_input.click()
                await asyncio.sleep(0.3)
                await procedure_input.fill(procedure_code_str)
                await asyncio.sleep(0.8)
                try:
                    # Try to click the option from dropdown
                    await form_frame.click(f'[role="option"]:has-text("{procedure_code_str}")', timeout=2000)
                    logger.info(f"   ✅ Procedure Code: {procedure_code_str}")
                except:
                    # Fallback to keyboard Enter
                    await press_enter(form_frame)
                    logger.info(f"   ✅ Procedure Code: {procedure_code_str} (via keyboard)")
                await asyncio.sleep(0.5)
            else:
                logger.warning("   ⚠️  Procedure Code field not found")
        else:
            logger.warning("   ⚠️  Procedure Code is empty or missing in Excel")
    except Exception as e:
        logger.warning(f"   ⚠️  Could not fill Procedure Code: {e}")
    
    # Modifier (from Excel column "MODIFIER CODE")
    try:
        modifier = patient_data.get('MODIFIER CODE')
        logger.info(f"   🔍 Modifier from Excel: '{modifier}'")
        
        if pd.notna(modifier):
            modifier_str = str(modifier).strip()
            logger.info(f"   🔧 Using modifier: {modifier_str}")
            
            modifier_input = await form_frame.query_selector('input[name="claimInformation.serviceLines.0.modifierCode1"]')
            if modifier_input:
                await modifier_input.scroll_into_view_if_needed()
                await asyncio.sleep(0.1)
                await modifier_input.click()
                await modifier_input.fill(modifier_str)
                await asyncio.sleep(0.1)
                logger.info(f"   ✅ Modifier: {modifier_str}")
            else:
                logger.warning("   ⚠️  Modifier field not found")
        else:
            logger.warning("   ⚠️  Modifier is empty or missing in Excel")
    except Exception as e:
        logger.warning(f"   ⚠️  Could not fill Modifier: {e}")
    
    # Diagnosis Code Pointers (autocomplete fields)
    try:
        logger.info(f"   📋 Filling {num_codes} Diagnosis Code Pointer(s)...")
        for i in range(num_codes):
            code_name, code_value, code_index = valid_codes[i]
            pointer_num = i + 1
            logger.info(f"      🔍 Adding Pointer {pointer_num}: {code_value}")
            
            pointer_input = await form_frame.query_selector(f'input[name="claimInformation.serviceLines.0.diagnosisCodePointer{pointer_num}"]')
            if pointer_input:
                await pointer_input.scroll_into_view_if_needed()
                await asyncio.sleep(0.3)
                await pointer_input.click()
                await asyncio.sleep(0.3)
                await pointer_input.fill(code_value)
                await asyncio.sleep(0.5)
                try:
                    await form_frame.click(f'[role="option"]:has-text("{code_value}")', timeout=2000)
                    logger.info(f"      ✅ Diagnosis Code Pointer {pointer_num}: {code_value}")
                except:
                    await press_enter(form_frame)
                    logger.info(f"      ✅ Diagnosis Code Pointer {pointer_num}: {code_value} (via keyboard)")
                await asyncio.sleep(1)  # Wait 1 second between each diagnosis pointer
            else:
                logger.warning(f"      ⚠️  Diagnosis Code Pointer {pointer_num} field not found")
        
        logger.info(f"   ✅ Filled {num_codes} Diagnosis Code Pointer(s) in LINES section")
    except Exception as e:
        logger.warning(f"   ⚠️  Could not fill Diagnosis Code Pointers: {e}")
    
    # Charge Amount (from Excel column "CHARGE AMOUNT")
    try:
        charge_amount = patient_data.get('CHARGE AMOUNT')
        logger.info(f"   🔍 Charge Amount from Excel: '{charge_amount}'")
        
        if pd.notna(charge_amount):
            # Convert to string (handle numeric values)
            if isinstance(charge_amount, float):
                charge_amount_str = str(int(charge_amount))
            else:
                charge_amount_str = str(charge_amount).strip()
            
            logger.info(f"   🔧 Using charge amount: {charge_amount_str}")
            
            charge_input = await form_frame.query_selector('input[name="claimInformation.serviceLines.0.amount"]')
            if charge_input:
                await charge_input.scroll_into_view_if_needed()
                await asyncio.sleep(0.1)
                await charge_input.click()
                await charge_input.fill(charge_amount_str)
                await asyncio.sleep(0.1)
                logger.info(f"   ✅ Charge Amount: {charge_amount_str}")
            else:
                logger.warning("   ⚠️  Charge Amount field not found")
        else:
            logger.warning("   ⚠️  Charge Amount is empty or missing in Excel")
    except Exception as e:
        logger.warning(f"   ⚠️  Could not fill Charge Amount: {e}")
    
    # Quantity (from Excel column "QUANTITY")
    try:
        quantity = patient_data.get('QUANTITY')
        logger.info(f"   🔍 Quantity from Excel: '{quantity}'")
        
        if pd.notna(quantity):
            # Convert to string (handle numeric values)
            if isinstance(quantity, float):
                quantity_str = str(int(quantity))
            else:
                quantity_str = str(quantity).strip()
            
            logger.info(f"   🔧 Using quantity: {quantity_str}")
            
            quantity_input = await form_frame.query_selector('input[name="claimInformation.serviceLines.0.quantity"]')
            if quantity_input:
                await quantity_input.scroll_into_view_if_needed()
                await asyncio.sleep(0.1)
                await quantity_input.click()
                await quantity_input.fill(quantity_str)
                await asyncio.sleep(0.1)
                logger.info(f"   ✅ Quantity: {quantity_str}")
            else:
                logger.warning("   ⚠️  Quantity field not found")
        else:
            logger.warning("   ⚠️  Quantity is empty or missing in Excel")
    except Exception as e:
        logger.warning(f"   ⚠️  Could not fill Quantity: {e}")
    
    # Quantity Type (hardcoded: UN - Unit - autocomplete field)
    try:
        quantity_type = "UN - Unit"
        logger.info(f"   🔧 Using Quantity Type: {quantity_type}")
        
        quantity_type_input = await form_frame.query_selector('input[name="claimInformation.serviceLines.0.quantityTypeCode"]')
        if quantity_type_input:
            await quantity_type_input.scroll_into_view_if_needed()
            await asyncio.sleep(0.3)
            await quantity_type_input.click()
            await asyncio.sleep(0.3)
            await quantity_type_input.fill("UN")
            await asyncio.sleep(0.8)
            try:
                await form_frame.click('[role="option"]:has-text("UN - Unit")', timeout=2000)
                logger.info(f"   ✅ Quantity Type: {quantity_type}")
            except:
                await press_enter(form_frame)
                logger.info(f"   ✅ Quantity Type: {quantity_type} (via keyboard)")
        else:
            logger.warning("   ⚠️  Quantity Type field not found")
    except Exception as e:
        logger.warning(f"   ⚠️  Could not fill Quantity Type: {e}")
    
    logger.info("")
    logger.info("✅ LINES section completed!")
    await asyncio.sleep(1)


async def click_continue_button(form_frame, logger):
    """
    Click the Continue button after completing the Lines section.
    The button is: <button type="submit">Continue</button>
    """
    logger.info("🔘 Clicking Continue button...")

    # Selectors in priority order — most specific first
    continue_selectors = [
        # type=submit + text is the most reliable (there is only one submit button visible)
        'button[type="submit"]:has-text("Continue")',
        # MUI primary contained button with matching text
        'button.MuiButton-containedPrimary:has-text("Continue")',
        # Generic fallback
        'button:has-text("Continue")',
    ]

    for selector in continue_selectors:
        try:
            element = await form_frame.wait_for_selector(selector, timeout=5000, state='visible')
            if element and await element.is_visible():
                await element.scroll_into_view_if_needed()
                await asyncio.sleep(0.3)
                try:
                    await element.click(timeout=15000)
                except Exception as click_err:
                    logger.warning(f"   Standard click failed ({click_err}), falling back to JS click...")
                    await form_frame.evaluate('el => el.click()', element)
                logger.info("✅ Continue button clicked")
                await asyncio.sleep(2)
                return
        except Exception as e:
            logger.debug(f"   Selector '{selector}' failed: {e}")
            continue

    logger.warning("⚠️  Could not find Continue button")


async def click_submit_button(form_frame, logger):
    """
    Click the Submit button on the review/summary page.
    The button is: <button type="button">Submit</button>  (MUI containedPrimary)
    Note: type="button" not "submit" — unlike the Continue button.
    """
    logger.info("🔘 Clicking Submit button...")

    # Wait for the review page to render — Submit replaces Continue in the DOM
    # so we wait a little longer to ensure the page transition is complete.
    await asyncio.sleep(2)

    # Selectors in priority order
    submit_selectors = [
        # Most specific: MUI primary button with exact text, type=button (not submit)
        'button[type="button"].MuiButton-containedPrimary:has-text("Submit")',
        'button.MuiButton-containedPrimary:has-text("Submit")',
        # Avoid accidentally matching "Back" or "Save as Template" buttons
        'button:has-text("Submit")',
    ]

    for selector in submit_selectors:
        try:
            element = await form_frame.wait_for_selector(selector, timeout=8000, state='visible')
            if element and await element.is_visible():
                await element.scroll_into_view_if_needed()
                await asyncio.sleep(0.3)
                try:
                    await element.click(timeout=15000)
                except Exception as click_err:
                    logger.warning(f"   Standard click failed ({click_err}), falling back to JS click...")
                    await form_frame.evaluate('el => el.click()', element)
                logger.info("✅ Submit button clicked — claim submitted!")
                await asyncio.sleep(3)  # Wait for confirmation/response
                return
        except Exception as e:
            logger.debug(f"   Selector '{selector}' failed: {e}")
            continue

    logger.warning("⚠️  Could not find Submit button")


async def screenshot_and_new_claim(form_frame, browser_manager, patient_data, logger):
    """
    After a successful submission:
    1. Take a screenshot of the confirmation/summary page saved as
       data/output/screenshots/<FirstName>_<LastName>_<timestamp>.jpg
    2. Update Status = 'Filed' in the Excel source file for this patient row.
    3. Click the "New Claim" button to reset for the next patient.
    """
    from datetime import datetime
    from pathlib import Path
    import re

    # --- Step 1: Screenshot ---
    first = str(patient_data.get('First Name', 'Unknown')).strip()
    last  = str(patient_data.get('Last Name',  'Patient')).strip()
    # Sanitise name for use in a filename
    safe_name = re.sub(r'[^\w\-]', '_', f"{first}_{last}")
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    # Include the original Excel row number so duplicate names stay distinguishable.
    # patient_data.name is the 0-based index; +2 gives the Excel row (header = row 1).
    excel_row_label = f"row{patient_data.name + 2}"
    date_folder = datetime.now().strftime('%Y-%m-%d')
    screenshot_dir = Path('data/output/screenshots') / date_folder
    screenshot_dir.mkdir(parents=True, exist_ok=True)
    screenshot_path = str(screenshot_dir / f"{safe_name}_{excel_row_label}_{timestamp}.jpg")

    try:
        page = await browser_manager.get_page()
        await page.screenshot(path=screenshot_path, type='jpeg', quality=90, full_page=True)
        logger.info(f"📸 Confirmation screenshot saved: {screenshot_path}")
    except Exception as e:
        logger.warning(f"⚠️  Could not take screenshot: {e}")

    # --- Step 2: Update Status = 'Filed' and Filing Date in Excel ---
    import openpyxl
    from datetime import datetime as _dt
    excel_path = 'data/input/Claim Data.xlsx'
    # Retry loop so the user can close the file if it is open in Excel
    while True:
        try:
            # patient_data.name is the original 0-based row index (index not reset)
            original_row_idx = patient_data.name
            excel_row = original_row_idx + 2  # +1 for 1-based, +1 for header row

            wb = openpyxl.load_workbook(excel_path)
            ws = wb.active

            # Find or create the Status column
            header_values = [cell.value for cell in ws[1]]
            if 'Status' in header_values:
                status_col = header_values.index('Status') + 1  # 1-based column number
            else:
                status_col = len(header_values) + 1
                ws.cell(row=1, column=status_col, value='Status')
                logger.info("📋 Created 'Status' column in Excel")

            # Find or create the Filing Date column
            header_values = [cell.value for cell in ws[1]]  # refresh after possible Status add
            if 'Filing Date' in header_values:
                filing_date_col = header_values.index('Filing Date') + 1
            else:
                filing_date_col = len(header_values) + 1
                ws.cell(row=1, column=filing_date_col, value='Filing Date')
                logger.info("📋 Created 'Filing Date' column in Excel")

            ws.cell(row=excel_row, column=status_col, value='Filed')
            ws.cell(row=excel_row, column=filing_date_col, value=_dt.now().strftime('%m/%d/%Y'))
            wb.save(excel_path)
            logger.info(f"📋 Excel Status updated to 'Filed' (Filing Date: {_dt.now().strftime('%m/%d/%Y')}) for {first} {last} (row {excel_row})")
            break  # success — exit retry loop
        except PermissionError:
            sys.stdout.write(
                f"\n⚠️  Cannot save '{excel_path}' — the file appears to be open in Excel.\n"
                "   Please close the file, then press [Enter] to retry  |  Ctrl+C to abort\n> "
            )
            sys.stdout.flush()
            try:
                sys.stdin.readline()
            except KeyboardInterrupt:
                os._exit(1)
        except Exception as e:
            logger.warning(f"⚠️  Could not update Excel status: {e}")
            break  # non-permission error — don't retry

    # --- Step 3: Click New Claim ---
    logger.info("🔘 Clicking New Claim button...")
    new_claim_selectors = [
        'button[type="button"].MuiButton-containedPrimary:has-text("New Claim")',
        'button.MuiButton-containedPrimary:has-text("New Claim")',
        'button:has-text("New Claim")',
    ]

    for selector in new_claim_selectors:
        try:
            element = await form_frame.wait_for_selector(selector, timeout=8000, state='visible')
            if element and await element.is_visible():
                await element.scroll_into_view_if_needed()
                await asyncio.sleep(0.3)
                try:
                    await element.click(timeout=5000)
                except Exception as click_err:
                    logger.warning(f"   Standard click failed ({click_err}), falling back to JS click...")
                    await form_frame.evaluate('el => el.click()', element)
                logger.info("✅ New Claim button clicked — ready for next patient")
                await asyncio.sleep(2)
                return
        except Exception as e:
            logger.debug(f"   Selector '{selector}' failed: {e}")
            continue

    logger.warning("⚠️  Could not find New Claim button")


def get_provider_full_name(payer_code):
    """
    Map payer code from Excel to full provider name for form
    
    Args:
        payer_code: Short payer code from Excel (e.g., 'PREMERA', 'Aetna', 'Premera')
    
    Returns:
        str: Full provider name for the form
    """
    payer_mapping = {
        'PREMERA': 'PREMERA BLUE CROSS (WA)',
        'AETNA': 'AETNA (COMMERCIAL & MEDICARE)',
        # Add more payer mappings as needed
        # 'BLUE_CROSS': 'BLUE CROSS BLUE SHIELD',
        # 'CIGNA': 'CIGNA',
    }
    
    # Convert to uppercase and strip whitespace for case-insensitive matching
    payer_upper = str(payer_code).upper().strip()
    mapped_name = payer_mapping.get(payer_upper, payer_upper)
    
    return mapped_name


def get_modifier_for_provider(provider_name):
    """
    Get the appropriate modifier code based on insurance provider
    
    Args:
        provider_name: Name of the insurance provider
    
    Returns:
        str: Modifier code
    """
    provider_lower = provider_name.lower()
    
    if 'premera' in provider_lower:
        return 'GO'
    # Add more providers as needed
    # elif 'blue cross' in provider_lower:
    #     return 'XX'
    else:
        return 'GO'  # Default modifier


def get_procedure_code_for_provider(provider_name):
    """
    Get the appropriate procedure code based on insurance provider
    
    Args:
        provider_name: Name of the insurance provider
    
    Returns:
        str: Procedure code
    """
    provider_lower = provider_name.lower()
    
    if 'premera' in provider_lower:
        return '97140'
    # Add more providers as needed
    # elif 'blue cross' in provider_lower:
    #     return '97110'
    else:
        return '97140'  # Default procedure code


def get_charge_amount_for_provider(provider_name):
    """
    Get the appropriate charge amount based on insurance provider
    
    Args:
        provider_name: Name of the insurance provider
    
    Returns:
        int: Charge amount
    """
    provider_lower = provider_name.lower()
    
    if 'premera' in provider_lower:
        return 160
    # Add more providers as needed
    # elif 'blue cross' in provider_lower:
    #     return 150
    else:
        return 160  # Default charge amount


def get_quantity_for_provider(provider_name):
    """
    Get the appropriate quantity based on insurance provider
    
    Args:
        provider_name: Name of the insurance provider
    
    Returns:
        int: Quantity
    """
    provider_lower = provider_name.lower()
    
    if 'premera' in provider_lower:
        return 4
    # Add more providers as needed
    # elif 'blue cross' in provider_lower:
    #     return 3
    else:
        return 4  # Default quantity


# ============================================================================
# MAIN TEST FUNCTION
# ============================================================================

async def run_claim_filing_automation():
    """Main function to automate insurance claim filing through Availity portal"""
    logger = setup_logger()
    logger.info("🚀 Starting Availity Claim Filing Automation")
    
    # Load environment variables
    env_path = Path('.env')
    load_dotenv(env_path, override=True)
    
    username = os.getenv('USERNAME')
    password = os.getenv('PASSWORD')
    url = os.getenv('TARGET_URL')
    
    if not username or not password:
        logger.error("❌ USERNAME or PASSWORD not set in .env file")
        return
    
    logger.info(f"📧 Username from .env: {username}")
    logger.info(f"🔐 Password from .env: {'*' * len(password) if password else 'NOT SET'}")
    logger.info(f"🔗 URL: {url}")
    
    # Create env dict for browser manager
    env = {
        'HEADLESS_MODE': os.getenv('HEADLESS_MODE', 'False'),
        'BROWSER_TYPE': os.getenv('BROWSER_TYPE', 'chromium'),
        'SLOW_MO': os.getenv('SLOW_MO', '50'),
        'DEFAULT_TIMEOUT': os.getenv('DEFAULT_TIMEOUT', '30000'),
        'NAVIGATION_TIMEOUT': os.getenv('NAVIGATION_TIMEOUT', '60000'),
    }
    
    browser_manager = BrowserManager(env)
    
    try:
        # ============================================================
        # 1. LOGIN TO AVAILITY
        # ============================================================
        page = await login_to_availity(browser_manager, url, username, password, logger)
        if not page:
            logger.error("❌ Login failed!")
            return
        
        # ============================================================
        # 2. NAVIGATE TO CLAIMS & ENCOUNTERS
        # ============================================================
        form_frame = await navigate_to_claims_and_encounters(page, browser_manager, logger)
        
        # ============================================================
        # LOAD PATIENT DATA FROM EXCEL
        # ============================================================
        logger.info("📊 Reading patient data from Claim Data.xlsx...")
        try:
            claim_df = pd.read_excel('data/input/Claim Data.xlsx')
            logger.info(f"   Found {len(claim_df)} total claim records")
            
            # Check for Status column and filter out 'Filed' rows
            if 'Status' in claim_df.columns:
                logger.info("   ✅ Status column found - filtering claims...")
                
                # Count claims by status
                filed_count = 0
                pending_rows = []
                
                for idx, row in claim_df.iterrows():
                    status = str(row.get('Status', '')).strip().upper()
                    name = f"{row['First Name']} {row['Last Name']}"
                    
                    if status == 'FILED':
                        filed_count += 1
                        logger.info(f"   ⏭️  Skipping (already filed): {name}")
                    else:
                        pending_rows.append(idx)
                        status_display = status if status else 'Pending'
                        logger.info(f"   Patient {len(pending_rows)}: {name} (Status: {status_display})")
                
                # Filter to only pending claims
                # Keep original index (do NOT reset) so patient_data.name gives the
                # original 0-based row position, needed to write back to Excel.
                claim_df = claim_df.iloc[pending_rows]
                
                logger.info("")
                logger.info(f"   📊 Summary: {filed_count} filed (skipped), {len(claim_df)} to process")
            else:
                logger.info("   ℹ️  No Status column - processing all claims")
                # Show all patients
                for idx, row in claim_df.iterrows():
                    logger.info(f"   Patient {idx + 1}: {row['First Name']} {row['Last Name']}")
            
            # Check if there are any claims to process
            if len(claim_df) == 0:
                logger.info("")
                logger.info("   ✅ All claims have been filed! Nothing to process.")
                logger.info("   🎉 Great job - you're all caught up!")
                return
            
            logger.info("")
            logger.info("="*60)
            logger.info("🔄 PROCESSING PATIENTS WITH USER CONFIRMATION")
            logger.info("="*60)
            
            # Process each patient with user confirmation
            for patient_idx in range(len(claim_df)):
                patient_data = claim_df.iloc[patient_idx]
                patient_num = patient_idx + 1
                
                logger.info("")
                logger.info(f"{'='*60}")
                logger.info(f"📝 PATIENT {patient_num}/{len(claim_df)}: {patient_data['First Name']} {patient_data['Last Name']}")
                logger.info(f"{'='*60}")
                logger.info("")
                
                # ============================================================
                # FILL ALL FORM SECTIONS USING HELPER FUNCTIONS
                # ============================================================
                
                # Get insurance provider from Excel (try multiple column name variations)
                payer_code = None
                
                # Try common column names for insurance/payer information
                possible_payer_columns = [
                    'INSURANCE NAME',      # Your actual column name
                    'PAYER', 
                    'Payer', 
                    'payer', 
                    'INSURANCE', 
                    'Insurance',
                    'COMPANY',
                    'Company'
                ]
                
                for col_name in possible_payer_columns:
                    if col_name in patient_data.index:
                        temp_value = patient_data.get(col_name)
                        if pd.notna(temp_value):
                            payer_code = temp_value
                            logger.info(f"   ✅ Found payer in column: '{col_name}' = '{payer_code}'")
                            break
                
                if payer_code is None:
                    logger.warning(f"   ⚠️  Could not find payer in any column")
                    logger.warning(f"   ⚠️  Tried columns: {possible_payer_columns}")
                    logger.warning(f"   ⚠️  Defaulting to 'PREMERA'")
                    payer_code = 'PREMERA'
                
                insurance_provider = get_provider_full_name(payer_code)
                logger.info(f"🏥 Insurance Provider: {insurance_provider} (from column value: {payer_code})")
                
                claim_start = time.perf_counter()
                _timings = {}

                # 3. Fill Insurance Company/Benefit Plan Information
                _t = time.perf_counter()
                await fill_insurance_selection(form_frame, insurance_provider, logger)
                await asyncio.sleep(1)
                _timings['Insurance Selection'] = time.perf_counter() - _t

                # 4. Fill Patient Information
                _t = time.perf_counter()
                await fill_patient_information(form_frame, patient_data, browser_manager, logger)
                await asyncio.sleep(1)
                _timings['Patient Information'] = time.perf_counter() - _t

                # 5. Fill Subscriber Information
                _t = time.perf_counter()
                await fill_subscriber_information(form_frame, patient_data, logger)
                await asyncio.sleep(1)
                _timings['Subscriber Information'] = time.perf_counter() - _t

                # 6. Fill Billing Provider Information
                _t = time.perf_counter()
                await fill_billing_provider_information(form_frame, patient_data, logger)
                await asyncio.sleep(1)
                _timings['Billing Provider'] = time.perf_counter() - _t

                # 7. Fill Claim Information
                _t = time.perf_counter()
                await fill_claim_information(form_frame, patient_data, logger)
                await asyncio.sleep(1)
                _timings['Claim Information'] = time.perf_counter() - _t

                # 8. Fill Diagnosis Codes (returns data needed for Lines section)
                _t = time.perf_counter()
                num_codes, valid_codes = await fill_diagnosis_codes(form_frame, patient_data, logger)
                await asyncio.sleep(1)
                _timings['Diagnosis Codes'] = time.perf_counter() - _t

                # 9. Fill Lines Section
                _t = time.perf_counter()
                await fill_lines_section(form_frame, patient_data, num_codes, valid_codes, insurance_provider, logger)
                await asyncio.sleep(1)
                _timings['Lines Section'] = time.perf_counter() - _t

                # 10. Click Continue
                _t = time.perf_counter()
                await click_continue_button(form_frame, logger)
                await asyncio.sleep(1)
                _timings['Continue Button'] = time.perf_counter() - _t

                # 11a. Screenshot the review page BEFORE clicking Submit
                try:
                    from datetime import datetime
                    import re as _re
                    _first = str(patient_data.get('First Name', 'Unknown')).strip()
                    _last  = str(patient_data.get('Last Name',  'Patient')).strip()
                    _safe_name = _re.sub(r'[^\w\-]', '_', f"{_first}_{_last}")
                    _ts    = datetime.now().strftime('%Y%m%d_%H%M%S')
                    _excel_row_label = f"row{patient_data.name + 2}"
                    _date_folder = datetime.now().strftime('%Y-%m-%d')
                    _screenshot_dir = Path('data/output/screenshots') / _date_folder
                    _screenshot_dir.mkdir(parents=True, exist_ok=True)
                    _sc_path = str(_screenshot_dir / f"before_submit_{_safe_name}_{_excel_row_label}_{_ts}.jpg")
                    _page = await browser_manager.get_page()
                    await _page.screenshot(path=_sc_path, type='jpeg', quality=90, full_page=True)
                    logger.info(f"📸 Pre-Submit screenshot saved: {_sc_path}")
                except Exception as _e:
                    logger.warning(f"⚠️  Could not take pre-Submit screenshot: {_e}")

                # 11b. Click Submit on the review/summary page
                _t = time.perf_counter()
                await click_submit_button(form_frame, logger)
                await asyncio.sleep(1)
                _timings['Submit Button'] = time.perf_counter() - _t

                # 12. Screenshot confirmation page + click New Claim
                _t = time.perf_counter()
                await screenshot_and_new_claim(form_frame, browser_manager, patient_data, logger)
                await asyncio.sleep(1)
                _timings['Screenshot + New Claim'] = time.perf_counter() - _t

                claim_total = time.perf_counter() - claim_start

                logger.info("")
                logger.info("="*60)
                logger.info(f"✅ PATIENT {patient_num}/{len(claim_df)} COMPLETED!")
                logger.info(f"⏱️  Total time: {claim_total:.1f}s")
                logger.info("-"*60)
                logger.info("⏱️  Section breakdown:")
                for _section, _secs in sorted(_timings.items(), key=lambda x: x[1], reverse=True):
                    bar = '█' * int(_secs / claim_total * 20)
                    logger.info(f"   {_section:<28} {_secs:5.1f}s  {bar}")
                logger.info("="*60)

                if patient_idx < len(claim_df) - 1:  # Not the last patient
                    logger.info(f"   ➡️  Moving to next patient: {claim_df.iloc[patient_idx + 1]['First Name']} {claim_df.iloc[patient_idx + 1]['Last Name']}")
                    logger.info("")
                else:
                    logger.info("")
                    logger.info("🎉 ALL PATIENTS PROCESSED!")
                    logger.info(f"   Total: {len(claim_df)} patients completed")
            
        except Exception as e:
            logger.error(f"❌ Error reading/filling patient data: {e}", exc_info=True)
        
        await asyncio.sleep(2)
        
        # Take screenshot of result
        await browser_manager.screenshot('data/output/after_login.png')
        logger.info("📸 Screenshot saved to data/output/after_login.png")
        
        # Check current URL
        current_url = page.url
        logger.info(f"📍 Current URL: {current_url}")
        
        if current_url != url:
            logger.info("✅ URL changed - Login likely successful!")
        else:
            logger.warning("⚠️  URL unchanged - Check if login failed")
        
        # Keep browser open - don't close it
        logger.info("✅ Login attempt completed!")
        logger.info("🌐 Browser will stay open - Press Ctrl+C to close")
        logger.info("")
        logger.info("⏳ Waiting indefinitely... (Press Ctrl+C when done)")
        
        # Wait forever until user closes with Ctrl+C
        try:
            while True:
                await asyncio.sleep(1)
        except KeyboardInterrupt:
            logger.info("\n👋 Closing browser...")
        
    except KeyboardInterrupt:
        logger.info("\n👋 Closing browser...")
    except Exception as e:
        logger.error(f"❌ Error during login: {e}", exc_info=True)
        try:
            await browser_manager.screenshot('data/output/error.png')
            logger.info("📸 Error screenshot saved")
        except:
            pass
        logger.info("⏳ Browser staying open - Press Ctrl+C to close")
        try:
            while True:
                await asyncio.sleep(60)
        except KeyboardInterrupt:
            logger.info("\n👋 Closing browser...")
    finally:
        await browser_manager.close()
        logger.info("🏁 Browser closed")


if __name__ == "__main__":
    asyncio.run(run_claim_filing_automation())

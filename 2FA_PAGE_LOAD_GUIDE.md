# 2-Factor Authentication - Page Load Strategies

## Overview
After 2FA, it's critical to ensure the browser page is fully loaded before continuing automation. This guide explains the strategies implemented in your project.

## Available Methods

### 1. `wait_for_2fa_completion()`
Waits for 2FA to complete by detecting specific indicators.

**Parameters:**
- `post_2fa_url_pattern`: URL pattern that appears after successful 2FA (e.g., 'dashboard')
- `post_2fa_selector`: CSS selector that appears after successful 2FA (e.g., '#user-menu')
- `timeout`: Maximum wait time in milliseconds (default: 300000 = 5 minutes)

**Usage:**
```python
# Detect by URL change
await browser_manager.wait_for_2fa_completion(
    post_2fa_url_pattern="dashboard",
    timeout=300000
)

# OR detect by element appearance
await browser_manager.wait_for_2fa_completion(
    post_2fa_selector="#user-dashboard",
    timeout=300000
)
```

**When to use:**
- ✅ When the site redirects to a predictable URL after 2FA
- ✅ When a specific element always appears after successful authentication
- ✅ For automated/unattended operation

---

### 2. `wait_for_page_ready()`
Comprehensive multi-strategy page load verification.

**Parameters:**
- `additional_wait`: Extra milliseconds to wait after all checks (default: 2000)

**What it checks:**
1. ✓ DOM content loaded
2. ✓ Network idle (no requests for 500ms)
3. ✓ Page load event fired
4. ✓ Document ready state = 'complete'
5. ✓ Additional buffer time for dynamic content

**Usage:**
```python
await browser_manager.wait_for_page_ready(additional_wait=3000)
```

**When to use:**
- ✅ After any page navigation
- ✅ After 2FA completion
- ✅ Before filling forms
- ✅ When SPAs (Single Page Apps) load asynchronously

---

### 3. `wait_for_element_stable()`
Waits for an element to exist and remain visually stable.

**Parameters:**
- `selector`: CSS selector for the element
- `stability_time`: Time in ms element must remain stable (default: 500)

**Usage:**
```python
await browser_manager.wait_for_element_stable(
    selector="#claim-form",
    stability_time=1000
)
```

**When to use:**
- ✅ For dynamically loaded forms
- ✅ When elements shift position during page load
- ✅ With complex SPAs that have animations

---

## Recommended Strategies by Scenario

### Scenario 1: Insurance Portal with URL Redirect
```python
# Login
await page.fill("#username", username)
await page.fill("#password", password)
await page.click("#login-button")

# Wait for 2FA by URL detection
await browser_manager.wait_for_2fa_completion(
    post_2fa_url_pattern="dashboard"
)

# Continue with automation
```

### Scenario 2: Insurance Portal with Fixed Elements
```python
# Login
await page.fill("#username", username)
await page.fill("#password", password)
await page.click("#login-button")

# Wait for 2FA by element detection
await browser_manager.wait_for_2fa_completion(
    post_2fa_selector=".user-profile-menu"
)

# Continue with automation
```

### Scenario 3: Complex SPA with Dynamic Loading
```python
# After 2FA completes
await browser_manager.wait_for_2fa_completion(
    post_2fa_url_pattern="dashboard"
)

# Wait for page to be fully ready
await browser_manager.wait_for_page_ready(additional_wait=3000)

# Wait for specific form to stabilize
await browser_manager.wait_for_element_stable("#claim-submission-form")

# Now safe to fill form
```

### Scenario 4: Manual Control (Testing)
```python
# Login
await page.fill("#username", username)
await page.fill("#password", password)
await page.click("#login-button")

# Pause for manual 2FA
print("Complete 2FA in the browser...")
await asyncio.get_event_loop().run_in_executor(
    None, 
    input, 
    "Press ENTER when done: "
)

# Ensure page is ready
await browser_manager.wait_for_page_ready()
```

---

## Best Practices

### ✅ DO:
- Always call `wait_for_page_ready()` after navigation
- Use specific selectors for `wait_for_2fa_completion()` when possible
- Combine multiple strategies for critical operations
- Set generous timeouts for 2FA (5+ minutes)
- Take screenshots before and after 2FA for debugging

### ❌ DON'T:
- Don't rely on fixed `sleep()` times alone
- Don't assume page is ready after URL change
- Don't use too-short timeouts for 2FA
- Don't skip wait strategies to save time (it will cause errors)

---

## Debugging Tips

### Issue: "2FA completion timeout"
**Solutions:**
1. Increase timeout value
2. Check if URL pattern or selector is correct
3. Use manual input method to verify the flow
4. Take screenshot to see what's on screen

### Issue: "Element not found after 2FA"
**Solutions:**
1. Add `wait_for_page_ready()` after 2FA completion
2. Increase `additional_wait` parameter
3. Use `wait_for_element_stable()` for dynamic content
4. Check network tab for ongoing requests

### Issue: "Form filling fails intermittently"
**Solutions:**
1. Use `wait_for_element_stable()` before filling
2. Increase stability_time parameter
3. Add explicit waits for specific elements
4. Check if element selectors are correct

---

## Configuration

Add these to your `.env` file:

```env
# Timeouts (in milliseconds)
DEFAULT_TIMEOUT=30000              # 30 seconds for general operations
NAVIGATION_TIMEOUT=60000          # 1 minute for page navigation
TWO_FA_TIMEOUT=300000             # 5 minutes for 2FA completion

# Additional wait times
PAGE_READY_EXTRA_WAIT=2000        # 2 seconds extra after page ready checks
ELEMENT_STABILITY_TIME=1000       # 1 second for element stability
```

---

## Quick Reference

| Method | Purpose | Typical Timeout |
|--------|---------|-----------------|
| `wait_for_2fa_completion()` | Wait for user to complete 2FA | 300000 (5 min) |
| `wait_for_page_ready()` | Ensure page fully loaded | 30000 (30 sec) |
| `wait_for_element_stable()` | Wait for element to stabilize | 10000 (10 sec) |
| `wait_for_selector()` | Wait for element to appear | 5000 (5 sec) |
| `wait_for_load_state()` | Wait for load state | 30000 (30 sec) |

---

## Example: Complete Flow

```python
async def complete_insurance_filing():
    browser_manager = BrowserManager(env)
    
    try:
        # 1. Start browser
        await browser_manager.start()
        page = await browser_manager.get_page()
        
        # 2. Navigate to login
        await browser_manager.navigate("https://portal.com/login")
        await browser_manager.wait_for_page_ready()
        
        # 3. Login
        await page.fill("#username", "user@example.com")
        await page.fill("#password", "password")
        await page.click("#login-submit")
        
        # 4. Wait for 2FA
        print("Please complete 2FA in browser window...")
        await browser_manager.wait_for_2fa_completion(
            post_2fa_url_pattern="dashboard",
            timeout=300000
        )
        print("✓ 2FA completed")
        
        # 5. Navigate to claim form
        await browser_manager.navigate("https://portal.com/new-claim")
        await browser_manager.wait_for_page_ready()
        await browser_manager.wait_for_element_stable("#claim-form")
        
        # 6. Fill form
        await page.fill("#policy-number", "POL123")
        await page.fill("#claimant-name", "John Doe")
        await page.click("#submit-claim")
        
        # 7. Wait for confirmation
        await browser_manager.wait_for_page_ready()
        
        print("✓ Claim filed successfully")
        
    finally:
        await browser_manager.close()
```

---

## Support

For issues or questions, check:
1. Browser console for JavaScript errors
2. Network tab for failed requests  
3. Screenshots in `data/output/screenshots/`
4. Logs in `logs/` directory

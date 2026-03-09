# Security & Privacy Guide

## 🔒 Browser Privacy Settings

Your automation is configured with **maximum privacy** to prevent storing sensitive data.

### ✅ Active Privacy Protections:

1. **Incognito Mode Equivalent**
   - No cookies persist after session
   - No cache storage
   - No browsing history
   - No form data saved

2. **Data Cleared on Close**
   - localStorage cleared
   - sessionStorage cleared
   - Cookies removed
   - Cache flushed

3. **Download Protection**
   - File downloads blocked by default
   - Prevents accidental data saving

4. **Service Workers Blocked**
   - No background scripts
   - No offline storage

5. **No Storage State**
   - Browser starts fresh every time
   - No profile data persisted

## 🛡️ Additional Security Measures:

### Sensitive Data in Logs
Logs are stored in `logs/` directory. To prevent sensitive data logging:

1. **Don't log passwords or credentials**
2. **Review logs before sharing**
3. **Add logs/ to .gitignore** ✅ (already done)

### Screenshots
Screenshots may contain sensitive form data:

1. Stored in: `data/output/screenshots/`
2. **Review before sharing**
3. **Delete after troubleshooting**
4. Disable in `.env`:
   ```env
   SAVE_SCREENSHOTS=False
   ```

### Excel Files
Your input data may contain sensitive information:

1. **Never commit to Git** ✅ (already in .gitignore)
2. **Encrypt sensitive Excel files** (use Windows encryption)
3. **Delete from input/ after processing**

### Environment Variables
Credentials in `.env`:

1. **Never commit .env to Git** ✅ (already in .gitignore)
2. **Use strong passwords**
3. **Rotate credentials regularly**

## 🧹 Manual Cleanup Commands:

Clear all output data:
```bash
# Clear screenshots
Remove-Item data/output/screenshots/* -Force

# Clear results
Remove-Item data/output/*.xlsx -Force

# Clear logs
Remove-Item logs/*.log -Force
```

Clear Playwright browser cache (if needed):
```bash
playwright uninstall --all
playwright install chromium
```

## 📋 Best Practices:

✅ **DO:**
- Run automation in controlled environment
- Review screenshots immediately
- Delete temporary data after use
- Use encrypted storage for sensitive files
- Keep .env file secure

❌ **DON'T:**
- Share screenshots without review
- Commit .env or data files to Git
- Store credentials in code
- Leave sensitive data in output folder
- Use on public/shared computers

## 🔐 Data Flow:

```
Excel File (encrypted) 
    ↓
Memory (temporary)
    ↓
Browser (incognito/no persistence)
    ↓
Form Submission
    ↓
Browser Closed (all data cleared)
    ↓
Results saved (review & delete)
```

## ⚠️ Important Notes:

1. **Browser RAM** - Data exists in memory during execution only
2. **Network Traffic** - Use HTTPS sites only (no HTTP)
3. **Screenshots** - Manually delete after troubleshooting
4. **Results File** - Contains copy of input data + status
5. **Swap/Page File** - Windows may page to disk (encrypt drive)

## 🔍 Verify Security:

After running automation:
```bash
# Check no browser profiles created
dir $env:LOCALAPPDATA\ms-playwright

# Verify no temp files
dir $env:TEMP\playwright*
```

## 🚨 If Security Breach Suspected:

1. **Stop automation immediately**
2. **Clear browser data:**
   ```bash
   playwright uninstall --all
   playwright install chromium
   ```
3. **Delete output folder contents**
4. **Rotate any credentials used**
5. **Check logs for exposed data**

Your automation is configured for **maximum privacy** - no browsing data persists after the browser closes! 🔒

# Insurance Filing Automation - Complete Guide

## 📖 Table of Contents
1. [Overview](#overview)
2. [Installation](#installation)
3. [Configuration](#configuration)
4. [Usage](#usage)
5. [Troubleshooting](#troubleshooting)

## 🎯 Overview

This project automates web form filling by reading data from Excel files or scraping from websites. Built with Python and Playwright for reliable browser automation.

### Key Components

- **Browser Automation**: Playwright for cross-browser support
- **Data Reading**: Pandas for Excel, BeautifulSoup for web scraping
- **Form Filling**: Configurable mappings for any web form
- **Error Handling**: Screenshots and detailed logging
- **Batch Processing**: Process multiple records automatically

## 🚀 Installation

### Prerequisites
- Python 3.9 or higher
- Windows/Mac/Linux

### Steps

1. **Clone/Download this repository**

2. **Run setup:**
   ```bash
   python setup.py
   ```
   This will:
   - Install all dependencies
   - Download Playwright browsers
   - Create .env file
   - Set up directories

3. **Or manual setup:**
   ```bash
   # Install dependencies
   pip install -r requirements.txt
   
   # Install browser
   playwright install chromium
   
   # Create environment file
   copy .env.example .env
   ```

## ⚙️ Configuration

### 1. Environment Variables (.env)

Edit `.env` file:

```env
# Browser Settings
HEADLESS_MODE=False          # Set True to hide browser
BROWSER_TYPE=chromium        # chromium, firefox, or webkit
SLOW_MO=100                  # Slow down by 100ms (for debugging)

# Timeouts
DEFAULT_TIMEOUT=30000        # 30 seconds
NAVIGATION_TIMEOUT=60000     # 60 seconds

# Data Source
EXCEL_FILE_PATH=data/input/insurance_data.xlsx

# Target Website
TARGET_URL=https://example.com/form
```

### 2. Form Mappings (config/settings.json)

Configure your target form:

```json
{
  "form_mappings": {
    "claim_form": {
      "url": "https://your-website.com/form",
      "fields": {
        "field_name": {
          "selector": "#cssSelector",
          "type": "text",
          "excel_column": "Column Name in Excel",
          "required": true
        }
      },
      "submit_button": "#submitButton",
      "success_indicator": ".success-message"
    }
  }
}
```

#### Field Types:
- `text` - Text input
- `textarea` - Large text area
- `dropdown` - Select dropdown
- `checkbox` - Checkbox
- `number` - Number input
- `date` - Date picker

#### Finding Selectors:

1. Right-click element in browser → Inspect
2. Copy CSS selector from DevTools
3. Use in configuration

Example selectors:
- By ID: `#policyNumber`
- By Class: `.form-input`
- By Name: `[name="email"]`
- Complex: `div.form-group input[type="text"]`

### 3. Excel Data File

Create Excel file in `data/input/` with columns matching your configuration:

| Policy Number | Claimant Name | Email | Claim Type |
|--------------|---------------|-------|------------|
| POL-12345    | John Doe      | john@email.com | Auto |
| POL-67890    | Jane Smith    | jane@email.com | Home |

Use the template: `data/templates/insurance_data_template.xlsx`

## 🎮 Usage

### Running the Automation

**Option 1: Double-click**
```
run.bat
```

**Option 2: Command line**
```bash
python src/main.py
```

### Workflow

1. Place Excel file in `data/input/`
2. Check configuration in `config/settings.json`
3. Run automation
4. Monitor progress in terminal
5. Check results:
   - Output: `data/output/results.xlsx`
   - Logs: `logs/automation_YYYYMMDD.log`
   - Screenshots: `data/output/screenshots/`

### Advanced Usage

#### Web Scraping Instead of Excel

Modify `src/main.py` to use `WebScraper`:

```python
from data.web_scraper import WebScraper

scraper = WebScraper()
data = scraper.scrape_data(
    url='https://source-website.com',
    selectors={
        'Policy Number': '#policy',
        'Name': '.customer-name'
    }
)
```

#### Custom Processing

Create custom processors in `src/forms/`:

```python
class CustomFormFiller(FormFiller):
    async def fill_form(self, form_name, data):
        # Custom logic here
        return await super().fill_form(form_name, data)
```

## 🔧 Troubleshooting

### Common Issues

**1. Form fields not filling**
- ✅ Check CSS selectors are correct
- ✅ Wait for page to load (increase timeout)
- ✅ Verify field types match

**2. Screenshots show wrong page**
- ✅ Check URL in configuration
- ✅ May need to handle login first
- ✅ Check for popups/dialogs

**3. Excel reading errors**
- ✅ Verify column names match exactly
- ✅ Check for special characters
- ✅ Ensure Excel file is not open

**4. Browser not starting**
- ✅ Run: `playwright install chromium`
- ✅ Check antivirus isn't blocking
- ✅ Try different browser type

### Debug Mode

Set in `.env`:
```env
HEADLESS_MODE=False
SLOW_MO=500
LOG_LEVEL=DEBUG
```

This will:
- Show browser window
- Slow down actions
- Print detailed logs

### Getting Help

1. Check logs in `logs/` folder
2. Review screenshots in `data/output/screenshots/`
3. Enable DEBUG logging
4. Test with single record first

## 📝 Example Scenario

### Scenario: Filling Insurance Claims

1. **Prepare Excel Data:**
   ```
   data/input/claims.xlsx
   ```
   Columns: Policy Number, Claimant Name, Email, Phone, etc.

2. **Configure Form:**
   ```json
   {
     "form_mappings": {
       "claim_form": {
         "url": "https://insurance-portal.com/file-claim",
         "fields": {
           "policy": {
             "selector": "#policyNumber",
             "type": "text",
             "excel_column": "Policy Number",
             "required": true
           }
         }
       }
     }
   }
   ```

3. **Run:**
   ```bash
   python src/main.py
   ```

4. **Results:**
   - Success/failure for each record
   - Exported to `data/output/results.xlsx`
   - Screenshots of any errors

## 🎓 Best Practices

1. **Test First**: Start with 1-2 records
2. **Use Headless=False**: See what's happening
3. **Validate Data**: Check Excel data quality
4. **Handle Errors**: Review error screenshots
5. **Backup Data**: Keep original Excel files
6. **Incremental Updates**: Test changes one at a time

## 📂 Project Structure

```
InsuranceFilingAutmation/
├── src/
│   ├── main.py              # Entry point
│   ├── automation/          # Browser control
│   ├── data/                # Excel & web scraping
│   ├── forms/               # Form filling logic
│   └── utils/               # Logging, config
├── config/
│   └── settings.json        # Form mappings
├── data/
│   ├── input/               # Your Excel files
│   ├── output/              # Results & screenshots
│   └── templates/           # Example templates
├── logs/                    # Application logs
├── .env                     # Environment config
└── requirements.txt         # Dependencies
```

## 🔒 Security Notes

- Never commit `.env` file with credentials
- Use `.env` for sensitive data (passwords, API keys)
- Keep logs directory in `.gitignore`
- Review screenshots before sharing (may contain sensitive data)

## 📚 Further Reading

- [Playwright Documentation](https://playwright.dev/python/)
- [Pandas Documentation](https://pandas.pydata.org/)
- [BeautifulSoup Documentation](https://www.crummy.com/software/BeautifulSoup/)

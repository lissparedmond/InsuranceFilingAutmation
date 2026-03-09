# Insurance Filing Automation

Browser automation project for filling web forms by reading data from Excel files or other websites.

## Features

- 🤖 Automated form filling using Playwright
- 📊 Read data from Excel files
- 🌐 Scrape data from other websites
- 📝 Configurable form mappings
- 📋 Logging and error handling
- 🔄 Batch processing support
- 🔒 Privacy-focused: No data persistence (incognito mode)

## Project Structure

```
├── src/
│   ├── __init__.py
│   ├── main.py                 # Entry point
│   ├── automation/             # Browser automation
│   ├── data/                   # Data readers (Excel, web)
│   ├── forms/                  # Form filling logic
│   ├── config/                 # Configuration
│   └── utils/                  # Utilities
├── data/
│   ├── input/                  # Input Excel files
│   ├── output/                 # Results and reports
│   └── templates/              # Excel templates
├── config/
│   └── settings.json           # Configuration file
├── logs/                       # Application logs
├── tests/                      # Unit tests
├── requirements.txt
└── .env.example

```

## Setup

1. Install Python 3.9+
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   playwright install chromium
   ```

3. Copy `.env.example` to `.env` and configure

4. Run the application:
   ```bash
   python src/main.py
   ```

## Security

🔒 **Privacy Built-in:**
- Browser runs in incognito mode (no cookies, cache, or history saved)
- All data cleared automatically on close
- No sensitive data persisted to disk
- See [SECURITY.md](SECURITY.md) for details

**Clean up temporary data:**
```bash
cleanup.bat  # Windows
```

## Usage

1. Place your Excel data files in `data/input/`
2. Configure form mappings in `config/settings.json`
3. Run the automation script
4. Check results in `data/output/` and logs in `logs/`

C:/GitPrivate/InsuranceFilingAutmation/.venv/Scripts/python.exe InsuranceFiling.py
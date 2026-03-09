# Quick Start Guide

## Installation

1. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Install Playwright browsers:**
   ```bash
   playwright install chromium
   ```

3. **Setup environment:**
   ```bash
   copy .env.example .env
   ```
   Edit `.env` with your settings

## Configuration

1. **Edit `config/settings.json`** to match your target form:
   - Update URL
   - Map form fields to Excel columns
   - Set selectors for form elements

2. **Prepare Excel data:**
   - Use template in `data/templates/insurance_data_template.xlsx`
   - Save your data file to `data/input/`

## Running

```bash
python src/main.py
```

## Example Workflow

1. Place `insurance_data.xlsx` in `data/input/`
2. Configure form mappings in `config/settings.json`
3. Run: `python src/main.py`
4. Check results in `data/output/results.xlsx`
5. Review logs in `logs/` folder

## Tips

- **Test with headless=False** first (in `.env`) to see what's happening
- **Use slow_mo** to slow down automation for debugging
- **Start with 1-2 records** to test your configuration
- **Check screenshots** in `data/output/screenshots/` if errors occur

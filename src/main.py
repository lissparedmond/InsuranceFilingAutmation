"""
Main entry point for Insurance Filing Automation
"""
import asyncio
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from utils.logger import setup_logger
from utils.config_loader import load_config, load_env
from automation.browser_manager import BrowserManager
from data.excel_reader import ExcelReader
from forms.form_filler import FormFiller


async def main():
    """Main execution function"""
    logger = setup_logger()
    logger.info("Starting Insurance Filing Automation")
    
    try:
        # Load configuration
        config = load_config()
        env = load_env()
        
        # Initialize components
        browser_manager = BrowserManager(env)
        excel_reader = ExcelReader()
        form_filler = FormFiller(browser_manager, config)
        
        # Read data from Excel
        data_file = env.get('EXCEL_FILE_PATH', 'data/input/insurance_data.xlsx')
        logger.info(f"Reading data from: {data_file}")
        records = excel_reader.read_file(data_file)
        
        if not records:
            logger.warning("No records found in Excel file")
            return
        
        logger.info(f"Found {len(records)} records to process")
        
        # Start browser
        await browser_manager.start()
        
        # Process each record
        results = []
        for idx, record in enumerate(records, 1):
            logger.info(f"Processing record {idx}/{len(records)}")
            result = await form_filler.fill_form('claim_form', record)
            results.append(result)
            
            # Small delay between submissions
            await asyncio.sleep(2)
        
        # Generate report
        success_count = sum(1 for r in results if r.get('success'))
        logger.info(f"Completed: {success_count}/{len(results)} successful")
        
        # Save results
        excel_reader.save_results(results, 'data/output/results.xlsx')
        
    except Exception as e:
        logger.error(f"Error in main execution: {e}", exc_info=True)
    finally:
        await browser_manager.close()
        logger.info("Automation completed")


if __name__ == "__main__":
    asyncio.run(main())

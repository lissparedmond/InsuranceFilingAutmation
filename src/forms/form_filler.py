"""
Form Filler - Fills web forms with data
"""
from playwright.async_api import Page
from typing import Dict, Any
import logging
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)


class FormFiller:
    """Fill web forms using browser automation"""
    
    def __init__(self, browser_manager, config: dict):
        self.browser_manager = browser_manager
        self.config = config
        self.form_mappings = config.get('form_mappings', {})
        
    async def fill_form(self, form_name: str, data: Dict[str, Any]) -> Dict:
        """
        Fill a form with data
        
        Args:
            form_name: Name of the form in config
            data: Dictionary containing form data
            
        Returns:
            Dictionary with result status
        """
        result = {
            'form': form_name,
            'timestamp': datetime.now().isoformat(),
            'success': False,
            'message': '',
            'data': data
        }
        
        try:
            form_config = self.form_mappings.get(form_name)
            if not form_config:
                raise ValueError(f"Form '{form_name}' not found in configuration")
            
            page = await self.browser_manager.get_page()
            
            # Navigate to form URL
            url = form_config.get('url')
            await self.browser_manager.navigate(url)
            
            # Wait for page to be fully ready using comprehensive check
            await self.browser_manager.wait_for_page_ready()
            
            # Fill each field
            fields = form_config.get('fields', {})
            for field_name, field_config in fields.items():
                await self._fill_field(page, field_name, field_config, data)
            
            # Submit form
            submit_button = form_config.get('submit_button')
            if submit_button:
                await page.click(submit_button)
                logger.info("Form submitted")
                
                # Wait for success indicator
                success_selector = form_config.get('success_indicator')
                if success_selector:
                    await page.wait_for_selector(success_selector, timeout=10000)
                    logger.info("Form submission confirmed")
            
            # Take screenshot if configured
            should_screenshot = self.config.get('screenshot_settings', {}).get('capture_on_success', False)
            if should_screenshot:
                screenshot_path = f"data/output/screenshots/success_{form_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
                Path(screenshot_path).parent.mkdir(parents=True, exist_ok=True)
                await self.browser_manager.screenshot(screenshot_path)
            
            result['success'] = True
            result['message'] = 'Form filled successfully'
            
        except Exception as e:
            logger.error(f"Error filling form: {e}", exc_info=True)
            result['message'] = str(e)
            
            # Take error screenshot
            should_screenshot = self.config.get('screenshot_settings', {}).get('capture_on_error', True)
            if should_screenshot:
                try:
                    screenshot_path = f"data/output/screenshots/error_{form_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
                    Path(screenshot_path).parent.mkdir(parents=True, exist_ok=True)
                    await self.browser_manager.screenshot(screenshot_path)
                except:
                    pass
        
        return result
    
    async def _fill_field(self, page: Page, field_name: str, field_config: Dict, data: Dict):
        """Fill a single form field"""
        selector = field_config.get('selector')
        field_type = field_config.get('type', 'text')
        excel_column = field_config.get('excel_column')
        required = field_config.get('required', False)
        
        # Get value from data
        value = data.get(excel_column)
        
        if value is None or value == '':
            if required:
                raise ValueError(f"Required field '{field_name}' has no value")
            logger.warning(f"Skipping optional field '{field_name}' (no value)")
            return
        
        logger.debug(f"Filling field '{field_name}' with value: {value}")
        
        try:
            # Wait for element
            await page.wait_for_selector(selector, timeout=5000)
            
            # Fill based on type
            if field_type == 'text' or field_type == 'number':
                await page.fill(selector, str(value))
            elif field_type == 'textarea':
                await page.fill(selector, str(value))
            elif field_type == 'dropdown':
                await page.select_option(selector, str(value))
            elif field_type == 'checkbox':
                if value:
                    await page.check(selector)
                else:
                    await page.uncheck(selector)
            elif field_type == 'date':
                # Format date if needed
                date_value = str(value)
                await page.fill(selector, date_value)
            else:
                logger.warning(f"Unknown field type: {field_type}")
                await page.fill(selector, str(value))
            
            logger.debug(f"Successfully filled field '{field_name}'")
            
        except Exception as e:
            logger.error(f"Error filling field '{field_name}': {e}")
            raise

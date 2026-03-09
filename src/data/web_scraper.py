"""
Web Scraper - Scrapes data from websites
"""
import requests
from bs4 import BeautifulSoup
from typing import Dict, Optional
import logging

logger = logging.getLogger(__name__)


class WebScraper:
    """Scrape data from websites"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    def scrape_data(self, url: str, selectors: Dict[str, str]) -> Dict:
        """
        Scrape data from a URL using CSS selectors
        
        Args:
            url: URL to scrape
            selectors: Dictionary mapping field names to CSS selectors
            
        Returns:
            Dictionary of scraped data
        """
        try:
            logger.info(f"Scraping data from: {url}")
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            data = {}
            
            for field_name, selector in selectors.items():
                element = soup.select_one(selector)
                if element:
                    data[field_name] = element.get_text(strip=True)
                else:
                    logger.warning(f"Element not found for selector: {selector}")
                    data[field_name] = None
            
            logger.info(f"Successfully scraped {len(data)} fields")
            return data
            
        except Exception as e:
            logger.error(f"Error scraping data: {e}", exc_info=True)
            return {}
    
    def scrape_table(self, url: str, table_selector: str = 'table') -> list:
        """
        Scrape table data from a URL
        
        Args:
            url: URL to scrape
            table_selector: CSS selector for the table
            
        Returns:
            List of dictionaries representing table rows
        """
        try:
            logger.info(f"Scraping table from: {url}")
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            table = soup.select_one(table_selector)
            
            if not table:
                logger.error(f"Table not found with selector: {table_selector}")
                return []
            
            # Extract headers
            headers = [th.get_text(strip=True) for th in table.select('thead th')]
            if not headers:
                headers = [th.get_text(strip=True) for th in table.select('tr th')]
            
            # Extract rows
            rows = []
            for tr in table.select('tbody tr'):
                cells = [td.get_text(strip=True) for td in tr.select('td')]
                if cells and len(cells) == len(headers):
                    rows.append(dict(zip(headers, cells)))
            
            logger.info(f"Successfully scraped {len(rows)} rows")
            return rows
            
        except Exception as e:
            logger.error(f"Error scraping table: {e}", exc_info=True)
            return []

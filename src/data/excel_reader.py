"""
Excel Reader - Handles reading and writing Excel files
"""
import pandas as pd
from pathlib import Path
from typing import List, Dict
import logging

logger = logging.getLogger(__name__)


class ExcelReader:
    """Read and write Excel files"""
    
    def read_file(self, file_path: str, sheet_name: str = 0) -> List[Dict]:
        """
        Read Excel file and return list of dictionaries
        
        Args:
            file_path: Path to Excel file
            sheet_name: Sheet name or index (default: 0)
            
        Returns:
            List of dictionaries, each representing a row
        """
        try:
            path = Path(file_path)
            if not path.exists():
                logger.error(f"File not found: {file_path}")
                return []
            
            logger.info(f"Reading Excel file: {file_path}")
            df = pd.read_excel(file_path, sheet_name=sheet_name)
            
            # Convert to list of dictionaries
            records = df.to_dict('records')
            logger.info(f"Successfully read {len(records)} records")
            
            return records
            
        except Exception as e:
            logger.error(f"Error reading Excel file: {e}", exc_info=True)
            return []
    
    def save_results(self, results: List[Dict], output_path: str):
        """
        Save results to Excel file
        
        Args:
            results: List of result dictionaries
            output_path: Output file path
        """
        try:
            # Ensure output directory exists
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)
            
            df = pd.DataFrame(results)
            df.to_excel(output_path, index=False)
            logger.info(f"Results saved to: {output_path}")
            
        except Exception as e:
            logger.error(f"Error saving results: {e}", exc_info=True)
    
    def validate_columns(self, data: List[Dict], required_columns: List[str]) -> bool:
        """
        Validate that required columns are present
        
        Args:
            data: List of data dictionaries
            required_columns: List of required column names
            
        Returns:
            True if all required columns present, False otherwise
        """
        if not data:
            return False
        
        available_columns = set(data[0].keys())
        missing_columns = set(required_columns) - available_columns
        
        if missing_columns:
            logger.error(f"Missing required columns: {missing_columns}")
            return False
        
        return True

"""
Unit tests for Excel Reader
"""
import unittest
from pathlib import Path
import sys

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from data.excel_reader import ExcelReader


class TestExcelReader(unittest.TestCase):
    """Test ExcelReader functionality"""
    
    def setUp(self):
        self.excel_reader = ExcelReader()
        self.test_file = 'data/templates/insurance_data_template.xlsx'
    
    def test_read_file_exists(self):
        """Test reading existing Excel file"""
        records = self.excel_reader.read_file(self.test_file)
        self.assertIsInstance(records, list)
        if records:
            self.assertIsInstance(records[0], dict)
    
    def test_read_file_not_exists(self):
        """Test reading non-existent file"""
        records = self.excel_reader.read_file('nonexistent.xlsx')
        self.assertEqual(records, [])
    
    def test_validate_columns(self):
        """Test column validation"""
        data = [{'col1': 'val1', 'col2': 'val2'}]
        result = self.excel_reader.validate_columns(data, ['col1', 'col2'])
        self.assertTrue(result)
        
        result = self.excel_reader.validate_columns(data, ['col1', 'col3'])
        self.assertFalse(result)


if __name__ == '__main__':
    unittest.main()

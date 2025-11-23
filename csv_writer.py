"""
Efficient CSV writer for large datasets.
"""
import csv
from typing import Iterator, Dict, Any, List


class CSVWriter:
    """Handles writing data to CSV files efficiently."""
    
    def __init__(self, filename: str):
        """
        Initialize CSV writer.
        
        Args:
            filename: Output CSV file path
        """
        self.filename = filename
        self.file_handle = None
        self.writer = None
    
    def write_header(self, column_names: List[str]):
        """
        Write CSV header row.
        
        Args:
            column_names: List of column names
            
        Raises:
            ValueError: If column_names is empty or invalid
            IOError: If file cannot be opened for writing
        """
        if not column_names:
            raise ValueError("Column names cannot be empty")
        
        if not isinstance(column_names, list):
            raise ValueError("Column names must be a list")
        
        try:
            self.file_handle = open(self.filename, 'w', newline='', encoding='utf-8')
            self.writer = csv.DictWriter(self.file_handle, fieldnames=column_names)
            self.writer.writeheader()
        except IOError as e:
            raise IOError(f"Cannot open file '{self.filename}' for writing: {e}")
    
    def write_rows(self, rows: Iterator[Dict[str, Any]]):
        """
        Write rows to CSV file.
        
        Args:
            rows: Iterator of row dictionaries
        """
        if not self.writer:
            raise ValueError("Header not written. Call write_header() first.")
        
        for row in rows:
            # Ensure all column names are present (fill missing with empty string)
            normalized_row = {col: row.get(col, '') for col in self.writer.fieldnames}
            self.writer.writerow(normalized_row)
    
    def close(self):
        """Close the CSV file."""
        if self.file_handle:
            self.file_handle.close()
            self.file_handle = None
            self.writer = None
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()


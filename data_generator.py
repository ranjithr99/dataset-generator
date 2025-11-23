"""
Data generator that orchestrates hybrid generation: sample from API, rest locally.
"""
from typing import Iterator, Dict, Any
from gemini_client import GeminiClient
from local_data_generator import LocalDataGenerator
from tqdm import tqdm


class DataGenerator:
    """Generates data using hybrid approach: Gemini API for sample, local for rest."""
    
    def __init__(self, gemini_client: GeminiClient):
        """
        Initialize the data generator.
        
        Args:
            gemini_client: Initialized GeminiClient instance
        """
        self.gemini_client = gemini_client
        self.schema = None
        self.local_generator = None
    
    def generate_schema(self, user_request: str) -> dict:
        """
        Generate schema from user request.
        
        Args:
            user_request: Plain English description of desired dataset
            
        Returns:
            Schema dictionary
            
        Raises:
            ValueError: If user_request is empty or invalid
        """
        if not user_request or not user_request.strip():
            raise ValueError("User request cannot be empty")
        
        self.schema = self.gemini_client.generate_schema(user_request)
        return self.schema
    
    def _initialize_local_generator(self):
        """Initialize local generator with sample data from Gemini."""
        if self.local_generator is not None:
            return
        
        # Get sample data from Gemini (15 rows for pattern analysis)
        print("Getting sample data from Gemini for pattern analysis...")
        sample_data = self.gemini_client.generate_sample_data(self.schema, sample_size=15)
        
        # Initialize local generator
        self.local_generator = LocalDataGenerator(self.schema, sample_data)
        print("✓ Pattern analysis complete. Generating remaining rows locally...")
    
    def generate_rows(self, total_rows: int, batch_size: int = 1000) -> Iterator[Dict[str, Any]]:
        """
        Generate data rows using hybrid approach: sample from API, rest locally.
        
        Args:
            total_rows: Total number of rows to generate
            batch_size: Number of rows per batch for local generation (default: 1000)
            
        Yields:
            Dictionary representing a row of data
            
        Raises:
            ValueError: If schema not generated or invalid parameters
        """
        if not self.schema:
            raise ValueError("Schema not generated. Call generate_schema() first.")
        
        if total_rows <= 0:
            raise ValueError("total_rows must be greater than 0")
        
        if batch_size <= 0:
            raise ValueError("batch_size must be greater than 0")
        
        # Initialize local generator if not already done
        if self.local_generator is None:
            self._initialize_local_generator()
        
        # Generate all rows locally (fast!)
        with tqdm(total=total_rows, desc="Generating data", unit="rows") as pbar:
            remaining = total_rows
            
            while remaining > 0:
                # Generate in batches for better progress tracking
                batch_count = min(batch_size, remaining)
                batch_data = self.local_generator.generate_rows(batch_count)
                
                for row in batch_data:
                    yield row
                    pbar.update(1)
                
                remaining -= batch_count
    
    def get_column_names(self) -> list:
        """
        Get column names from the schema.
        
        Returns:
            List of column names
        """
        if not self.schema:
            raise ValueError("Schema not generated. Call generate_schema() first.")
        
        return [col['name'] for col in self.schema['columns']]


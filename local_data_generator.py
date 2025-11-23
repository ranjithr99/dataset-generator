"""
Local data generator that creates data based on schema and sample patterns.
Uses Faker and other Python libraries for fast local generation.
"""
import random
import re
from datetime import datetime, timedelta
from typing import Dict, Any, List, Callable
from faker import Faker

fake = Faker()


class LocalDataGenerator:
    """Generates data locally based on schema and sample patterns."""
    
    def __init__(self, schema: dict, sample_data: List[Dict[str, Any]]):
        """
        Initialize the local data generator.
        
        Args:
            schema: The dataset schema dictionary
            sample_data: Sample rows from Gemini to analyze patterns
        """
        self.schema = schema
        self.sample_data = sample_data
        self.generators = {}
        self._analyze_patterns()
    
    def _analyze_patterns(self):
        """Analyze sample data to determine generation strategies for each column."""
        if not self.sample_data:
            return
        
        for col in self.schema['columns']:
            col_name = col['name']
            col_type = col.get('type', 'string').lower()
            col_desc = col.get('description', '').lower()
            constraints = col.get('constraints', {})
            
            # Extract sample values for this column
            sample_values = [row.get(col_name) for row in self.sample_data if col_name in row]
            
            # Determine generation strategy based on type and patterns
            if col_type == 'integer':
                self.generators[col_name] = self._create_integer_generator(
                    sample_values, constraints
                )
            elif col_type == 'float':
                self.generators[col_name] = self._create_float_generator(
                    sample_values, constraints
                )
            elif col_type == 'date':
                self.generators[col_name] = self._create_date_generator(
                    sample_values, constraints, col_desc
                )
            elif col_type == 'boolean':
                self.generators[col_name] = self._create_boolean_generator(sample_values)
            else:  # string
                self.generators[col_name] = self._create_string_generator(
                    sample_values, col_desc, col_name
                )
    
    def _create_integer_generator(self, sample_values: List[Any], constraints: Dict) -> Callable:
        """Create a generator function for integer values."""
        if not sample_values:
            min_val = constraints.get('min', 0)
            max_val = constraints.get('max', 1000)
            return lambda: random.randint(min_val, max_val)
        
        # Analyze sample values
        valid_values = [v for v in sample_values if isinstance(v, (int, float)) and not isinstance(v, bool)]
        if valid_values:
            min_val = min(valid_values)
            max_val = max(valid_values)
            # Add some padding for variety
            range_padding = max(1, (max_val - min_val) // 10)
            return lambda: random.randint(
                max(constraints.get('min', min_val - range_padding), min_val),
                min(constraints.get('max', max_val + range_padding), max_val) if constraints.get('max') else max_val + range_padding
            )
        
        min_val = constraints.get('min', 0)
        max_val = constraints.get('max', 1000)
        return lambda: random.randint(min_val, max_val)
    
    def _create_float_generator(self, sample_values: List[Any], constraints: Dict) -> Callable:
        """Create a generator function for float values."""
        if not sample_values:
            min_val = constraints.get('min', 0.0)
            max_val = constraints.get('max', 1000.0)
            return lambda: round(random.uniform(min_val, max_val), 2)
        
        valid_values = [v for v in sample_values if isinstance(v, (int, float)) and not isinstance(v, bool)]
        if valid_values:
            min_val = float(min(valid_values))
            max_val = float(max(valid_values))
            range_padding = max(0.1, (max_val - min_val) / 10)
            return lambda: round(random.uniform(
                max(constraints.get('min', min_val - range_padding), min_val),
                min(constraints.get('max', max_val + range_padding), max_val) if constraints.get('max') else max_val + range_padding
            ), 2)
        
        min_val = constraints.get('min', 0.0)
        max_val = constraints.get('max', 1000.0)
        return lambda: round(random.uniform(min_val, max_val), 2)
    
    def _create_date_generator(self, sample_values: List[Any], constraints: Dict, desc: str) -> Callable:
        """Create a generator function for date values."""
        date_format = constraints.get('format', '%Y-%m-%d')
        
        if sample_values:
            # Try to parse sample dates to understand range
            try:
                parsed_dates = []
                for val in sample_values:
                    if isinstance(val, str):
                        try:
                            parsed_dates.append(datetime.strptime(val, date_format))
                        except:
                            pass
                
                if parsed_dates:
                    min_date = min(parsed_dates)
                    max_date = max(parsed_dates)
                    date_range = (max_date - min_date).days
                    padding = max(365, date_range)
                    
                    def gen_date():
                        days_offset = random.randint(-padding, padding)
                        date = min_date + timedelta(days=days_offset)
                        return date.strftime(date_format)
                    return gen_date
            except:
                pass
        
        # Default: generate dates within last 5 years
        end_date = datetime.now()
        start_date = end_date - timedelta(days=5*365)
        
        def gen_date():
            days_offset = random.randint(0, (end_date - start_date).days)
            date = start_date + timedelta(days=days_offset)
            return date.strftime(date_format)
        return gen_date
    
    def _create_boolean_generator(self, sample_values: List[Any]) -> Callable:
        """Create a generator function for boolean values."""
        if sample_values:
            # Check if there's a pattern (e.g., mostly True or mostly False)
            true_count = sum(1 for v in sample_values if v in [True, 'True', 'true', 1, '1'])
            if true_count > len(sample_values) * 0.7:
                return lambda: random.random() < 0.8
            elif true_count < len(sample_values) * 0.3:
                return lambda: random.random() < 0.2
        
        return lambda: random.choice([True, False])
    
    def _create_string_generator(self, sample_values: List[Any], desc: str, col_name: str) -> Callable:
        """Create a generator function for string values."""
        desc_lower = desc.lower()
        col_name_lower = col_name.lower()
        
        # Check for common patterns
        if any(keyword in desc_lower or keyword in col_name_lower for keyword in ['email', 'e-mail']):
            return lambda: fake.email()
        
        if any(keyword in desc_lower or keyword in col_name_lower for keyword in ['name', 'firstname', 'first_name']):
            if 'last' in desc_lower or 'last' in col_name_lower:
                return lambda: fake.last_name()
            return lambda: fake.first_name()
        
        if any(keyword in desc_lower or keyword in col_name_lower for keyword in ['full name', 'fullname']):
            return lambda: fake.name()
        
        if any(keyword in desc_lower or keyword in col_name_lower for keyword in ['phone', 'mobile', 'telephone']):
            return lambda: fake.phone_number()
        
        if any(keyword in desc_lower or keyword in col_name_lower for keyword in ['address', 'street']):
            return lambda: fake.address().replace('\n', ', ')
        
        if any(keyword in desc_lower or keyword in col_name_lower for keyword in ['city']):
            return lambda: fake.city()
        
        if any(keyword in desc_lower or keyword in col_name_lower for keyword in ['country']):
            return lambda: fake.country()
        
        if any(keyword in desc_lower or keyword in col_name_lower for keyword in ['zip', 'postal', 'postcode']):
            return lambda: fake.zipcode()
        
        if any(keyword in desc_lower or keyword in col_name_lower for keyword in ['company', 'organization']):
            return lambda: fake.company()
        
        if any(keyword in desc_lower or keyword in col_name_lower for keyword in ['url', 'website', 'link']):
            return lambda: fake.url()
        
        if any(keyword in desc_lower or keyword in col_name_lower for keyword in ['uuid', 'id']):
            if 'uuid' in desc_lower or 'uuid' in col_name_lower:
                return lambda: fake.uuid4()
            return lambda: random.randint(1, 999999)
        
        # Analyze sample values for patterns
        if sample_values:
            # Check if values look like codes, IDs, or have specific patterns
            sample_strs = [str(v) for v in sample_values if v is not None]
            if sample_strs:
                # Check for common prefixes/suffixes
                if all(len(s) <= 10 and s.isalnum() for s in sample_strs[:5]):
                    # Looks like codes/IDs
                    prefix = sample_strs[0][:2] if len(sample_strs[0]) > 2 else ''
                    return lambda: f"{prefix}{fake.random_int(min=1000, max=9999)}"
                
                # Check average length
                avg_len = sum(len(s) for s in sample_strs) / len(sample_strs)
                if avg_len < 20:
                    # Short strings - use word combinations
                    return lambda: fake.word().capitalize()
                elif avg_len < 50:
                    # Medium strings
                    return lambda: ' '.join(fake.words(3)).title()
                else:
                    # Long strings
                    return lambda: fake.text(max_nb_chars=int(avg_len))
        
        # Default: generate random text
        return lambda: fake.sentence(nb_words=3).rstrip('.')
    
    def generate_row(self) -> Dict[str, Any]:
        """
        Generate a single row of data.
        
        Returns:
            Dictionary representing a row of data
        """
        row = {}
        for col in self.schema['columns']:
            col_name = col['name']
            generator = self.generators.get(col_name)
            if generator:
                row[col_name] = generator()
            else:
                # Fallback
                row[col_name] = ""
        return row
    
    def generate_rows(self, count: int) -> List[Dict[str, Any]]:
        """
        Generate multiple rows of data.
        
        Args:
            count: Number of rows to generate
            
        Returns:
            List of dictionaries representing rows of data
        """
        return [self.generate_row() for _ in range(count)]


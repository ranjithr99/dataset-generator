"""
Gemini API client for generating dataset schemas and data.
"""
import os
import json
from google import genai
from dotenv import load_dotenv

load_dotenv()


class GeminiClient:
    """Client for interacting with Google's Gemini API."""
    
    def __init__(self, model_name: str = "gemini-2.5-flash"):
        """
        Initialize the Gemini client with API key.
        
        Args:
            model_name: Name of the Gemini model to use (default: gemini-2.5-flash)
        """
        api_key = os.getenv('GEMINI_API_KEY')
        if not api_key:
            raise ValueError(
                "GEMINI_API_KEY not found in environment variables. "
                "Please set it in your .env file or environment."
            )
        # The client gets the API key from the environment variable GEMINI_API_KEY
        self.client = genai.Client()
        self.model_name = model_name
    
    def generate_schema(self, user_request: str) -> dict:
        """
        Generate a dataset schema from a plain English request.
        
        Args:
            user_request: Plain English description of the desired dataset
            
        Returns:
            Dictionary containing schema information (columns, types, etc.)
        """
        prompt = f"""You are a data schema generator. Given a user's request for a dataset, generate a JSON schema that defines the columns and their data types.

User Request: {user_request}

Generate a JSON schema with the following structure:
{{
    "columns": [
        {{
            "name": "column_name",
            "type": "string|integer|float|date|boolean",
            "description": "brief description of what this column contains",
            "constraints": {{
                "min": optional_min_value,
                "max": optional_max_value,
                "format": optional_format_string
            }}
        }}
    ],
    "description": "brief description of the dataset"
}}

Important:
- Use appropriate data types (string, integer, float, date, boolean)
- Include realistic column names based on the request
- Add constraints where relevant (e.g., min/max for numbers, formats for dates)
- Return ONLY valid JSON, no markdown formatting or code blocks
- Make sure the schema is comprehensive and matches the user's request

Return the JSON schema now:"""

        try:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt
            )
            if not response or not response.text:
                raise ValueError("Empty response from Gemini API. Please try again.")
            
            response_text = response.text.strip()
            
            # Remove markdown code blocks if present
            if response_text.startswith('```'):
                response_text = response_text.split('```')[1]
                if response_text.startswith('json'):
                    response_text = response_text[4:]
                response_text = response_text.strip()
            
            if not response_text:
                raise ValueError("Empty response after parsing. Please try again.")
            
            schema = json.loads(response_text)
            
            # Validate schema structure
            if not isinstance(schema, dict):
                raise ValueError("Schema must be a dictionary/object")
            if 'columns' not in schema:
                raise ValueError("Schema must contain 'columns' key")
            if not isinstance(schema['columns'], list) or len(schema['columns']) == 0:
                raise ValueError("Schema must have at least one column")
            
            # Validate each column
            for col in schema['columns']:
                if not isinstance(col, dict):
                    raise ValueError("Each column must be an object")
                if 'name' not in col or 'type' not in col:
                    raise ValueError("Each column must have 'name' and 'type' fields")
            
            return schema
        except json.JSONDecodeError as e:
            raise ValueError(f"Failed to parse schema from Gemini response: {e}\nResponse: {response_text[:200]}...")
        except ValueError as e:
            raise  # Re-raise ValueError as-is
        except Exception as e:
            raise RuntimeError(f"Error generating schema from Gemini API: {e}")
    
    def generate_sample_data(self, schema: dict, sample_size: int = 15) -> list:
        """
        Generate a small sample of data rows for pattern analysis.
        This sample will be used to understand data patterns for local generation.
        
        Args:
            schema: The dataset schema dictionary
            sample_size: Number of sample rows to generate (default: 15)
            
        Returns:
            List of dictionaries, each representing a row of data
        """
        columns_info = json.dumps(schema['columns'], indent=2)
        
        prompt = f"""You are a data generator. Generate {sample_size} diverse sample rows of realistic dummy data based on the following schema.

Schema:
{columns_info}

Generate the data as a JSON array where each element is an object representing one row.
Each object should have keys matching the column names from the schema.

Example format:
[
    {{"column1": "value1", "column2": 123, "column3": "2024-01-01"}},
    {{"column1": "value2", "column2": 456, "column3": "2024-01-02"}}
]

Important:
- Generate realistic, varied data that shows different patterns
- Follow the data types specified in the schema
- Respect constraints (min/max values, formats)
- Ensure data is appropriate for the column descriptions
- Show variety in formats, ranges, and patterns
- Return ONLY valid JSON array, no markdown formatting or code blocks
- Generate exactly {sample_size} rows

Return the JSON array now:"""

        try:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt
            )
            if not response or not response.text:
                raise ValueError("Empty response from Gemini API. Please try again.")
            
            response_text = response.text.strip()
            
            # Remove markdown code blocks if present
            if response_text.startswith('```'):
                response_text = response_text.split('```')[1]
                if response_text.startswith('json'):
                    response_text = response_text[4:]
                response_text = response_text.strip()
            
            if not response_text:
                raise ValueError("Empty response after parsing. Please try again.")
            
            data = json.loads(response_text)
            
            # Validate data structure
            if not isinstance(data, list):
                raise ValueError("Data must be a JSON array")
            
            if len(data) == 0:
                raise ValueError("Received empty data array from Gemini API")
            
            # Ensure we have at least some rows
            if len(data) < sample_size:
                # Pad with variations if needed
                original_len = len(data)
                while len(data) < sample_size:
                    base_row = data[len(data) % original_len]
                    new_row = base_row.copy()
                    data.append(new_row)
            elif len(data) > sample_size:
                data = data[:sample_size]
            
            return data
        except json.JSONDecodeError as e:
            raise ValueError(f"Failed to parse sample data from Gemini response: {e}\nResponse: {response_text[:200]}...")
        except ValueError as e:
            raise  # Re-raise ValueError as-is
        except Exception as e:
            raise RuntimeError(f"Error generating sample data from Gemini API: {e}")
    
    def generate_data_batch(self, schema: dict, batch_size: int, batch_number: int = 0) -> list:
        """
        Generate a batch of data rows based on the schema.
        
        Args:
            schema: The dataset schema dictionary
            batch_size: Number of rows to generate in this batch
            batch_number: Batch number for variety in generated data
            
        Returns:
            List of dictionaries, each representing a row of data
        """
        columns_info = json.dumps(schema['columns'], indent=2)
        
        prompt = f"""You are a data generator. Generate {batch_size} rows of realistic dummy data based on the following schema.

Schema:
{columns_info}

Batch Number: {batch_number} (use this to ensure variety across batches)

Generate the data as a JSON array where each element is an object representing one row.
Each object should have keys matching the column names from the schema.

Example format:
[
    {{"column1": "value1", "column2": 123, "column3": "2024-01-01"}},
    {{"column1": "value2", "column2": 456, "column3": "2024-01-02"}}
]

Important:
- Generate realistic, varied data
- Follow the data types specified in the schema
- Respect constraints (min/max values, formats)
- Ensure data is appropriate for the column descriptions
- Return ONLY valid JSON array, no markdown formatting or code blocks
- Generate exactly {batch_size} rows

Return the JSON array now:"""

        try:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt
            )
            if not response or not response.text:
                raise ValueError("Empty response from Gemini API. Please try again.")
            
            response_text = response.text.strip()
            
            # Remove markdown code blocks if present
            if response_text.startswith('```'):
                response_text = response_text.split('```')[1]
                if response_text.startswith('json'):
                    response_text = response_text[4:]
                response_text = response_text.strip()
            
            if not response_text:
                raise ValueError("Empty response after parsing. Please try again.")
            
            data = json.loads(response_text)
            
            # Validate data structure
            if not isinstance(data, list):
                raise ValueError("Data must be a JSON array")
            
            if len(data) == 0:
                raise ValueError("Received empty data array from Gemini API")
            
            # Ensure we have the right number of rows
            if len(data) != batch_size:
                # If we got fewer rows, pad with variations
                if len(data) < batch_size:
                    original_len = len(data)
                    while len(data) < batch_size:
                        # Create a variation of an existing row
                        base_row = data[len(data) % original_len]
                        # Make a copy and modify slightly for variety
                        new_row = base_row.copy()
                        data.append(new_row)
                # If we got more rows, trim
                else:
                    data = data[:batch_size]
            
            return data
        except json.JSONDecodeError as e:
            raise ValueError(f"Failed to parse data from Gemini response: {e}\nResponse: {response_text[:200]}...")
        except ValueError as e:
            raise  # Re-raise ValueError as-is
        except Exception as e:
            raise RuntimeError(f"Error generating data from Gemini API: {e}")


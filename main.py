#!/usr/bin/env python3
"""
Dataset Generator CLI - Main entry point.
"""
import argparse
import sys
import os
from pathlib import Path
from gemini_client import GeminiClient
from data_generator import DataGenerator
from csv_writer import CSVWriter


def validate_args(args):
    """
    Validate command-line arguments.
    
    Args:
        args: Parsed arguments
        
    Raises:
        ValueError: If validation fails
    """
    if args.rows < 100:
        raise ValueError("Minimum number of rows is 100. Please specify --rows 100 or higher.")
    
    if not args.description or not args.description.strip():
        raise ValueError("Description cannot be empty. Please provide a description of the dataset you want to generate.")


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description='Generate large CSV datasets from plain English descriptions using Gemini API',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py "Create a dataset of e-commerce orders with customer info"
  python main.py "Generate sales data" --output sales.csv --rows 50000
  python main.py "Customer database with names and emails" -o customers.csv -r 20000
        """
    )
    
    parser.add_argument(
        'description',
        type=str,
        help='Plain English description of the dataset to generate'
    )
    
    parser.add_argument(
        '--output', '-o',
        type=str,
        default='dataset.csv',
        help='Output CSV filename (default: dataset.csv)'
    )
    
    parser.add_argument(
        '--rows', '-r',
        type=int,
        default=100,
        help='Number of rows to generate (default: 100, minimum: 100)'
    )
    
    parser.add_argument(
        '--batch-size',
        type=int,
        default=1000,
        help='Number of rows per batch (default: 1000)'
    )
    
    args = parser.parse_args()
    
    try:
        # Validate arguments
        validate_args(args)
        
        # Check if output file already exists
        output_path = Path(args.output)
        if output_path.exists():
            response = input(f"File '{args.output}' already exists. Overwrite? (y/N): ")
            if response.lower() != 'y':
                print("Operation cancelled.")
                sys.exit(0)
        
        print(f"\n{'='*60}")
        print("Dataset Generator CLI")
        print(f"{'='*60}")
        print(f"Description: {args.description}")
        print(f"Output file: {args.output}")
        print(f"Rows to generate: {args.rows:,}")
        print(f"{'='*60}\n")
        
        # Initialize components
        print("Initializing Gemini client...")
        try:
            gemini_client = GeminiClient()
        except ValueError as e:
            print(f"ERROR: {e}", file=sys.stderr)
            print("\nPlease make sure you have:")
            print("1. Created a .env file with your GEMINI_API_KEY")
            print("2. Installed all dependencies: pip install -r requirements.txt")
            sys.exit(1)
        
        data_generator = DataGenerator(gemini_client)
        
        # Generate schema
        print("Generating dataset schema from your description...")
        try:
            schema = data_generator.generate_schema(args.description)
            column_names = data_generator.get_column_names()
            print(f"✓ Schema generated with {len(column_names)} columns:")
            for col in schema['columns']:
                print(f"  - {col['name']} ({col['type']})")
            print()
        except ValueError as e:
            print(f"ERROR: Invalid input - {e}", file=sys.stderr)
            sys.exit(1)
        except Exception as e:
            print(f"ERROR: Failed to generate schema: {e}", file=sys.stderr)
            print("This might be due to:")
            print("  - Network connectivity issues")
            print("  - Invalid Gemini API key")
            print("  - API rate limits or quota exceeded")
            print("  - Malformed response from API")
            sys.exit(1)
        
        # Generate data and write to CSV
        print(f"Generating {args.rows:,} rows of data...")
        try:
            with CSVWriter(args.output) as csv_writer:
                csv_writer.write_header(column_names)
                csv_writer.write_rows(data_generator.generate_rows(args.rows, args.batch_size))
            
            print(f"\n{'='*60}")
            print("✓ Dataset generation complete!")
            print(f"{'='*60}")
            print(f"Output file: {os.path.abspath(args.output)}")
            
            # Get file size
            file_size = os.path.getsize(args.output)
            if file_size < 1024:
                size_str = f"{file_size} bytes"
            elif file_size < 1024 * 1024:
                size_str = f"{file_size / 1024:.2f} KB"
            else:
                size_str = f"{file_size / (1024 * 1024):.2f} MB"
            
            print(f"File size: {size_str}")
            print(f"Rows: {args.rows:,}")
            print(f"Columns: {len(column_names)}")
            print(f"{'='*60}\n")
            
        except KeyboardInterrupt:
            print("\n\nOperation cancelled by user.", file=sys.stderr)
            # Clean up partial file
            if output_path.exists():
                output_path.unlink()
            sys.exit(1)
        except IOError as e:
            print(f"ERROR: File I/O error: {e}", file=sys.stderr)
            print(f"Please check that you have write permissions for '{args.output}'", file=sys.stderr)
            # Clean up partial file on error
            if output_path.exists():
                output_path.unlink()
            sys.exit(1)
        except ValueError as e:
            print(f"ERROR: Invalid parameters: {e}", file=sys.stderr)
            # Clean up partial file on error
            if output_path.exists():
                output_path.unlink()
            sys.exit(1)
        except Exception as e:
            print(f"\nERROR: Failed to generate dataset: {e}", file=sys.stderr)
            # Clean up partial file on error
            if output_path.exists():
                output_path.unlink()
            sys.exit(1)
    
    except ValueError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"ERROR: Unexpected error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()


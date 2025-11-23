# Dataset Generator CLI

A Python command-line tool that generates large CSV datasets from plain English descriptions using Google's Gemini API.

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Set up your Gemini API key:
   - Copy `.env.example` to `.env`
   - Replace `your_gemini_api_key_here` with your actual Gemini API key
   - You can get an API key from [Google AI Studio](https://makersuite.google.com/app/apikey)

## Usage

Basic usage:
```bash
python main.py "Create a dataset of e-commerce orders with customer info"
```

With custom output file and row count:
```bash
python main.py "Generate sales data for a retail store" --output sales_data.csv --rows 50000
```

### Arguments

- **Description** (required): Plain English description of the dataset you want to generate
- `--output` or `-o`: Output CSV filename (default: `dataset.csv`)
- `--rows` or `-r`: Number of rows to generate (default: 100, minimum: 100)

## Examples

```bash
# Generate customer data
python main.py "Create a customer database with names, emails, phone numbers, and addresses"

# Generate product inventory
python main.py "Generate product inventory with SKU, name, price, category, and stock quantity" --rows 20000

# Generate employee records
python main.py "Create employee records with ID, name, department, salary, and hire date" --output employees.csv
```

## How It Works

1. The tool sends your plain English request to Gemini API
2. Gemini interprets the request and generates a schema (column names, data types)
3. The tool generates dummy data in batches based on the schema
4. Data is written to a CSV file incrementally
5. Progress is shown during generation

## Requirements

- Python 3.8+
- Gemini API key
- Internet connection (for API calls)


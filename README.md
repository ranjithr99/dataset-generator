# DatasetGen

Generate large, realistic synthetic datasets from plain English descriptions or built-in templates. Powered by Google Gemini for intelligent schema and pattern generation — all rows are produced locally for speed.

## Features

- **Plain-English descriptions** → Gemini generates the schema and sample patterns
- **8 built-in templates** — instant generation with zero API calls
- **7 output formats** — CSV, JSON, JSONL, Excel, Parquet, SQL, pandas DataFrame
- **Reproducible** — `--seed` for deterministic output
- **Data quality options** — inject nulls, duplicates, and outliers for ML/testing pipelines
- **Custom generators** — override any column with your own Python callable
- **Advanced constraints** — enum/choices, regex patterns, normal distribution, decimal precision
- **Schema reuse** — save and load schemas; export to JSON
- **Append mode** — incremental generation to existing files
- **Preview mode** — inspect rows in the terminal before committing
- **Multi-table generation** — generate related tables with referential integrity

## Installation

```bash
pip install datasetgen
```

Or install from source:

```bash
git clone https://github.com/your-username/datasetgen
cd datasetgen
pip install -e .
```

Set your Gemini API key (only needed for description-based generation — templates work without it):

```bash
export GEMINI_API_KEY=your_key_here
# or create a .env file: echo "GEMINI_API_KEY=your_key_here" > .env
```

Get a free API key at [Google AI Studio](https://makersuite.google.com/app/apikey).

---

## CLI Usage

### Generate from a description

```bash
datasetgen generate "E-commerce orders with customer info, shipping, and payment" \
    --rows 100000 --output orders.csv
```

### Generate from a built-in template

```bash
datasetgen generate --template ecommerce --rows 100000 --output orders.csv
```

No Gemini API calls — instant schema, fast generation.

### List available templates

```bash
datasetgen templates
```

Available: `customer`, `ecommerce`, `employee`, `product`, `financial`, `iot_sensor`, `web_logs`, `healthcare`

### Output formats

Format is auto-detected from the file extension:

```bash
datasetgen generate --template customer --rows 5000 --output customers.json
datasetgen generate --template financial --rows 10000 --output transactions.parquet
datasetgen generate --template employee --rows 2000 --output staff.xlsx
datasetgen generate --template web_logs --rows 50000 --output access.jsonl
datasetgen generate --template ecommerce --rows 1000 --output seed_data.sql --table-name orders
```

Or specify explicitly: `--format csv|json|jsonl|excel|parquet|sql`

### Reproducible generation

```bash
datasetgen generate --template customer --rows 10000 --seed 42 --output customers.csv
# Re-running produces the identical file
```

### Data quality options

```bash
# 5% null values, 2% duplicate rows, 1% outliers — great for ML pipeline testing
datasetgen generate --template ecommerce --rows 50000 \
    --null-rate 0.05 --duplicate-rate 0.02 --outlier-rate 0.01 \
    --output dirty_data.csv
```

### Append / incremental generation

```bash
datasetgen generate --template product --rows 5000 --output products.csv
datasetgen generate --template product --rows 5000 --output products.csv --append
# products.csv now has 10,000 rows
```

### Preview rows without generating a file

```bash
datasetgen preview --template ecommerce --rows 5
datasetgen preview "Patient medical records" --rows 3
```

### Schema management

```bash
# View a template's schema
datasetgen schema --template ecommerce

# Generate schema from description and export
datasetgen schema "Ride-sharing trips with driver and passenger" --export trips_schema.json

# Save a custom schema for reuse
datasetgen generate "Ride-sharing trips" --rows 100 --save-schema ride_trips --output /dev/null

# Load saved schema next time (no Gemini call)
datasetgen generate --template ride_trips --rows 500000 --output trips.csv

# Load schema from file
datasetgen generate --schema-file trips_schema.json --rows 50000 --output trips.csv
```

---

## Python Library Usage

```python
from data_generator import DatasetGenerator

gen = DatasetGenerator(seed=42)

# From description
gen.generate(
    description="Mobile app user events with session and device info",
    rows=500_000,
    output="events.parquet",
)

# From template
gen.generate(template="customer", rows=100_000, output="customers.csv")

# Get a pandas DataFrame directly
df = gen.generate(template="financial", rows=50_000, fmt="dataframe")
print(df.head())

# Preview without writing
rows = gen.preview(template="ecommerce", rows=3)

# Data quality simulation
gen = DatasetGenerator(seed=0, null_rate=0.05, duplicate_rate=0.02, outlier_rate=0.01)
gen.generate(template="ecommerce", rows=100_000, output="dirty.csv")

# Custom generator functions
import random
gen = DatasetGenerator(
    custom_generators={
        "price": lambda: round(random.uniform(9.99, 499.99), 2),
        "tier": lambda: random.choice(["free", "pro", "enterprise"]),
    }
)
gen.generate(description="SaaS subscription data", rows=10_000, output="subscriptions.csv")

# Streaming rows
gen.load_template("customer")
for row in gen.iter_rows(total_rows=1_000_000, batch_size=5000, verbose=True):
    process(row)  # stream to your own destination
```

### Multi-table generation with foreign keys

```python
from data_generator import DatasetGenerator

gen = DatasetGenerator(seed=42)

results = gen.generate_multi_table(
    tables={
        "customers": {
            "template": "customer",
            "rows": 10_000,
        },
        "orders": {
            "template": "ecommerce",
            "rows": 50_000,
            "relationships": {
                # orders.customer_id will be drawn from generated customers.customer_id values
                "customer_id": "customers.customer_id",
            },
        },
    },
    output_dir="./data/",
    fmt="csv",
)
# results = {"customers": "./data/customers.csv", "orders": "./data/orders.csv"}
```

### Schema with advanced constraints

```python
schema = {
    "description": "Product catalog",
    "columns": [
        {
            "name": "status",
            "type": "string",
            "description": "Product status",
            "constraints": {
                "choices": ["active", "discontinued", "draft"]
            }
        },
        {
            "name": "price",
            "type": "float",
            "description": "Price in USD",
            "constraints": {
                "min": 0.99, "max": 999.99,
                "distribution": "normal",   # or "uniform" (default)
                "decimals": 2
            }
        },
        {
            "name": "sku",
            "type": "string",
            "description": "SKU code",
            "constraints": {
                "pattern": "[A-Z]{3}-[0-9]{5}"  # requires: pip install rstr
            }
        },
        {
            "name": "discount",
            "type": "float",
            "description": "Discount percentage",
            "constraints": {
                "min": 0, "max": 0.5,
                "nullable": False           # never null even if null_rate > 0
            }
        },
    ]
}

gen = DatasetGenerator()
gen.schema = schema
gen.generate(rows=10_000, output="products.csv")
```

---

## How it works

1. **Schema** — Gemini (or a template) defines column names, types, and constraints
2. **Sample data** — Gemini generates 15 representative rows (only when using a description)
3. **Pattern analysis** — `LocalDataGenerator` builds a per-column generator lambda using semantic column-name matching (email, phone, address, …) and sample value analysis
4. **Local generation** — all N rows are produced locally using Faker and random (fast, no additional API cost)
5. **Writing** — rows are streamed to the chosen output format

API cost is O(1) — exactly 2 Gemini calls per description-based run regardless of row count. Template runs make zero API calls.

---

## All CLI flags

```
datasetgen generate [description] [options]

  --template / -t       Built-in or saved template name
  --schema-file / -S    Load schema from JSON file
  --output / -o         Output file path (default: dataset.csv)
  --format / -f         csv | json | jsonl | excel | parquet | sql
  --rows / -r           Number of rows (default: 1000)
  --seed                Random seed for reproducibility
  --null-rate           Fraction of nullable fields set to null (0-1)
  --duplicate-rate      Fraction of rows that are duplicates (0-1)
  --outlier-rate        Fraction of numeric values as outliers (0-1)
  --append / -a         Append to existing file
  --table-name          Table name for SQL INSERT statements
  --save-schema         Save schema under this name for reuse
  --export-schema       Export schema to a JSON file
  --yes / -y            Skip overwrite confirmation

datasetgen preview [description] [--template] [--rows] [--seed]
datasetgen templates
datasetgen schema [description] [--template] [--schema-file] [--save-as] [--export]
```

## Requirements

- Python 3.8+
- Gemini API key (only needed for description-based schema generation)

# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Setup

```bash
pip install -e .          # editable install from source
# or: pip install datasetgen
```

Set `GEMINI_API_KEY` in `.env` or as an env var. Required only for description-based schema generation; templates work without it.

## Running the Tool

```bash
# From plain-English description (2 Gemini API calls)
datasetgen generate "E-commerce orders with customer info" --rows 50000 --output orders.csv

# From a built-in template (0 Gemini API calls)
datasetgen generate --template ecommerce --rows 100000 --output orders.csv

# Preview rows in the terminal
datasetgen preview --template customer --rows 5

# List available templates
datasetgen templates
```

The CLI entry point is `datasetgen` (registered via `pyproject.toml`). The old `python main.py` style still works for backwards compatibility.

### All CLI flags (generate sub-command)

| Flag | Description |
|------|-------------|
| `--template / -t` | Built-in/saved template (customer, ecommerce, employee, product, financial, iot_sensor, web_logs, healthcare) |
| `--schema-file / -S` | Path to a JSON schema file |
| `--output / -o` | Output path; extension auto-detects format (.csv, .json, .jsonl, .xlsx, .parquet, .sql) |
| `--format / -f` | Explicit format override |
| `--rows / -r` | Row count (default 1000) |
| `--seed` | Random seed for reproducibility |
| `--null-rate` | 0–1 fraction of nullable fields set to None |
| `--duplicate-rate` | 0–1 fraction of rows that duplicate earlier rows |
| `--outlier-rate` | 0–1 fraction of numeric values injected as outliers |
| `--append / -a` | Append to existing file |
| `--table-name` | SQL INSERT table name |
| `--save-schema` | Save generated schema under a name for reuse |
| `--export-schema` | Export schema to a JSON file |
| `--yes / -y` | Skip overwrite confirmation |

## Architecture

`src/` layout, installable via `pip install -e .`. No tests exist.

```
pyproject.toml                   ← build metadata, entry point: datasetgen = datasetgen.cli:main
src/datasetgen/
    __init__.py                  ← public API: DatasetGenerator, list_templates, get_template, …
    cli.py                       ← CLI (sub-commands: generate, preview, templates, schema)
    data_generator.py            ← DatasetGenerator class (main library API)
    gemini_client.py             ← GeminiClient (wraps google.genai)
    local_data_generator.py      ← LocalDataGenerator (Faker + random, row production)
    writers.py                   ← format writers (CSV/JSON/JSONL/Excel/Parquet/SQL/DataFrame)
    templates.py                 ← 8 built-in schemas + save/load/export utilities
main.py                          ← thin shim for backwards-compat (delegates to cli.main)
```

### File roles

| File | Role |
|------|------|
| `cli.py` | CLI entry point. Sub-commands: `generate`, `preview`, `templates`, `schema`. |
| `data_generator.py` | `DatasetGenerator` – public Python library API. Entry points: `generate()`, `generate_multi_table()`, `preview()`, `iter_rows()`, schema management methods. |
| `gemini_client.py` | Wraps `google.genai` (model: `gemini-2.5-flash`). Makes exactly **2 API calls** per description-based run: `generate_schema()` + `generate_sample_data()`. `generate_data_batch()` is legacy/unused. |
| `local_data_generator.py` | `LocalDataGenerator` – builds per-column generator lambdas from schema metadata + 15 sample rows. Supports seed, null/duplicate/outlier injection, custom generator callables, enum/regex constraints, distribution types. |
| `writers.py` | Format writers: `CSVWriter`, `JSONWriter`, `JSONLWriter`, `ExcelWriter`, `ParquetWriter`, `SQLWriter`, `DataFrameWriter`. Factory: `get_writer(fmt, filename, ...)`. All support append mode. |
| `templates.py` | 8 built-in schemas (customer, ecommerce, employee, product, financial, iot_sensor, web_logs, healthcare). `get_template()`, `save_schema()`, `load_schema_file()`, `export_schema()`. Saved user schemas go to `~/.datasetgen/schemas/`. |

### Data flow

```
Description / Template / Schema file
        ↓
  DatasetGenerator.generate()
        ↓ (if description)
  GeminiClient.generate_schema()        [API call 1]
        ↓ (if description or schema_file)
  GeminiClient.generate_sample_data()   [API call 2]
        ↓
  LocalDataGenerator (builds lambdas from schema + samples)
        ↓
  iter_rows() → Writer.write()
        ↓
  CSV / JSON / JSONL / Excel / Parquet / SQL / DataFrame
```

**Key design:** API cost is O(1) regardless of row count. Templates skip both API calls entirely.

### Multi-table with foreign keys (library use)

```python
from data_generator import DatasetGenerator

gen = DatasetGenerator(seed=42)
results = gen.generate_multi_table({
    "customers": {"template": "customer", "rows": 5000},
    "orders":    {"template": "ecommerce", "rows": 20000,
                  "relationships": {"customer_id": "customers.customer_id"}},
}, output_dir="./data/", fmt="csv")
```

### Advanced constraints in schema JSON

Columns support these extra constraint keys beyond `min`/`max`/`format`:
- `choices` / `enum` – explicit list of allowed values
- `pattern` / `regex` – regex string (requires `rstr` package)
- `distribution` – `"normal"` or `"uniform"` (default) for numeric columns
- `decimals` – decimal places for float columns
- `nullable` – set `false` to prevent null injection even when `null_rate > 0`

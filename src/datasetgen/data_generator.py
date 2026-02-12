"""
DatasetGenerator – main public API.

Quick-start (library):
    from data_generator import DatasetGenerator

    gen = DatasetGenerator()
    gen.generate(
        description="E-commerce orders",
        rows=10_000,
        output="orders.csv",
        fmt="csv",
    )

Multi-table:
    results = gen.generate_multi_table({
        "customers": {"description": "Customer database", "rows": 5000},
        "orders":    {"description": "Orders linked to customers", "rows": 20000,
                      "relationships": {"customer_id": "customers.customer_id"}},
    }, output_dir="./data/", fmt="csv")
"""
import os
import json
import random
from pathlib import Path
from typing import (
    Iterator, Dict, Any, List, Optional, Callable, Tuple
)

from tqdm import tqdm

from .gemini_client import GeminiClient
from .local_data_generator import LocalDataGenerator
from .writers import get_writer, FORMAT_EXTENSIONS
from .templates import get_template, save_schema, load_schema_file, export_schema


class DatasetGenerator:
    """
    High-level API for generating synthetic datasets.

    Parameters
    ----------
    api_key : str, optional
        Gemini API key. Falls back to GEMINI_API_KEY env var.
    model : str
        Gemini model name (default: gemini-2.5-flash).
    seed : int, optional
        Random seed for reproducible generation.
    null_rate : float
        Fraction of nullable fields set to None (0–1).
    duplicate_rate : float
        Fraction of rows that are duplicates of earlier rows (0–1).
    outlier_rate : float
        Fraction of numeric values replaced with outliers (0–1).
    custom_generators : dict, optional
        Map of column_name → callable, e.g. {'price': lambda: round(random.uniform(1,100),2)}
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "gemini-2.5-flash",
        seed: Optional[int] = None,
        null_rate: float = 0.0,
        duplicate_rate: float = 0.0,
        outlier_rate: float = 0.0,
        custom_generators: Optional[Dict[str, Callable]] = None,
    ):
        if api_key:
            os.environ['GEMINI_API_KEY'] = api_key
        self.model = model
        self.seed = seed
        self.null_rate = null_rate
        self.duplicate_rate = duplicate_rate
        self.outlier_rate = outlier_rate
        self.custom_generators = custom_generators or {}

        self._gemini: Optional[GeminiClient] = None
        self.schema: Optional[dict] = None
        self._local_gen: Optional[LocalDataGenerator] = None

    # ------------------------------------------------------------------
    # Gemini client (lazy init)
    # ------------------------------------------------------------------

    @property
    def gemini(self) -> GeminiClient:
        if self._gemini is None:
            self._gemini = GeminiClient(model_name=self.model)
        return self._gemini

    # ------------------------------------------------------------------
    # Schema management
    # ------------------------------------------------------------------

    def load_template(self, name: str) -> dict:
        """Load a built-in or saved schema template."""
        self.schema = get_template(name)
        self._local_gen = None
        return self.schema

    def load_schema(self, path: str) -> dict:
        """Load schema from a JSON file."""
        self.schema = load_schema_file(path)
        self._local_gen = None
        return self.schema

    def save_schema_as(self, name: str) -> Path:
        """Save the current schema for future reuse."""
        if not self.schema:
            raise ValueError("No schema loaded. Call generate_schema() or load_template() first.")
        return save_schema(self.schema, name)

    def export_schema_to(self, path: str):
        """Export the current schema to a JSON file."""
        if not self.schema:
            raise ValueError("No schema loaded.")
        export_schema(self.schema, path)

    def generate_schema(self, description: str) -> dict:
        """Generate a schema from a plain-English description via Gemini."""
        if not description or not description.strip():
            raise ValueError("Description cannot be empty.")
        self.schema = self.gemini.generate_schema(description)
        self._local_gen = None
        return self.schema

    def get_column_names(self) -> List[str]:
        if not self.schema:
            raise ValueError("No schema loaded.")
        return [col['name'] for col in self.schema['columns']]

    # ------------------------------------------------------------------
    # Internal: initialise local generator
    # ------------------------------------------------------------------

    def _init_local_generator(self, verbose: bool = True):
        if self._local_gen is not None:
            return
        if verbose:
            print("Fetching sample data from Gemini for pattern analysis...")
        sample = self.gemini.generate_sample_data(self.schema, sample_size=15)
        self._local_gen = LocalDataGenerator(
            schema=self.schema,
            sample_data=sample,
            seed=self.seed,
            null_rate=self.null_rate,
            duplicate_rate=self.duplicate_rate,
            outlier_rate=self.outlier_rate,
            custom_generators=self.custom_generators,
        )
        if verbose:
            print("✓ Pattern analysis complete. Generating rows locally...")

    def _init_local_generator_from_template(self):
        """Initialize local generator from a template schema without calling Gemini for samples."""
        if self._local_gen is not None:
            return
        # Templates have enough metadata; pass empty sample data (pattern matching works from schema)
        self._local_gen = LocalDataGenerator(
            schema=self.schema,
            sample_data=[],
            seed=self.seed,
            null_rate=self.null_rate,
            duplicate_rate=self.duplicate_rate,
            outlier_rate=self.outlier_rate,
            custom_generators=self.custom_generators,
        )

    # ------------------------------------------------------------------
    # Row streaming
    # ------------------------------------------------------------------

    def iter_rows(
        self,
        total_rows: int,
        batch_size: int = 1000,
        verbose: bool = True,
        use_template: bool = False,
    ) -> Iterator[Dict[str, Any]]:
        """
        Yield rows one at a time.

        Parameters
        ----------
        total_rows : int
        batch_size : int
        verbose : bool  – show tqdm progress bar
        use_template : bool – skip Gemini sample fetch (for template-based generation)
        """
        if not self.schema:
            raise ValueError("No schema. Call generate_schema() or load_template() first.")
        if use_template:
            self._init_local_generator_from_template()
        else:
            self._init_local_generator(verbose=verbose)

        with tqdm(total=total_rows, desc="Generating rows", unit="rows", disable=not verbose) as pbar:
            remaining = total_rows
            while remaining > 0:
                n = min(batch_size, remaining)
                for row in self._local_gen.generate_rows(n):
                    yield row
                    pbar.update(1)
                remaining -= n

    # ------------------------------------------------------------------
    # Preview
    # ------------------------------------------------------------------

    def preview(
        self,
        rows: int = 5,
        description: Optional[str] = None,
        template: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Generate a small preview without writing any file.

        Parameters
        ----------
        rows : int  – number of preview rows (default 5)
        description : str, optional – plain-English description (calls Gemini)
        template : str, optional – use a built-in/saved template

        Returns
        -------
        list of row dicts
        """
        if template:
            self.load_template(template)
            self._init_local_generator_from_template()
        elif description:
            self.generate_schema(description)
            self._init_local_generator(verbose=False)
        elif not self.schema:
            raise ValueError("Provide description= or template=, or load a schema first.")
        else:
            if self._local_gen is None:
                self._init_local_generator(verbose=False)

        return self._local_gen.generate_rows(rows)

    # ------------------------------------------------------------------
    # Main generate() entry point
    # ------------------------------------------------------------------

    def generate(
        self,
        description: Optional[str] = None,
        template: Optional[str] = None,
        schema_file: Optional[str] = None,
        rows: int = 1000,
        output: str = "dataset.csv",
        fmt: Optional[str] = None,
        batch_size: int = 1000,
        append: bool = False,
        table_name: str = "dataset",
        save_schema_as: Optional[str] = None,
        export_schema_path: Optional[str] = None,
        verbose: bool = True,
    ) -> Any:
        """
        Generate a dataset and write it to a file (or return a DataFrame).

        Parameters
        ----------
        description : str, optional
            Plain-English description (triggers Gemini schema generation).
        template : str, optional
            Built-in/saved template name (e.g. "ecommerce", "customer").
        schema_file : str, optional
            Path to a JSON schema file.
        rows : int
            Number of rows to generate.
        output : str
            Output file path.
        fmt : str, optional
            Output format: csv|json|jsonl|excel|parquet|sql|dataframe.
            Auto-detected from output extension if not specified.
        batch_size : int
            Internal generation batch size.
        append : bool
            Append to existing file instead of overwriting.
        table_name : str
            Table name for SQL output.
        save_schema_as : str, optional
            Save the generated/loaded schema under this name for reuse.
        export_schema_path : str, optional
            Export schema to this JSON file path.
        verbose : bool
            Show progress output.

        Returns
        -------
        Path to written file, or pandas DataFrame if fmt='dataframe'
        """
        # --- Resolve schema ---
        use_template = False
        if template:
            self.load_template(template)
            use_template = True
        elif schema_file:
            self.load_schema(schema_file)
            use_template = True  # no Gemini sample needed
        elif description:
            self.generate_schema(description)
        elif not self.schema:
            raise ValueError("Provide description=, template=, or schema_file=.")

        # --- Optionally save/export schema ---
        if save_schema_as:
            path = self.save_schema_as(save_schema_as)
            if verbose:
                print(f"Schema saved as '{save_schema_as}' ({path})")
        if export_schema_path:
            self.export_schema_to(export_schema_path)
            if verbose:
                print(f"Schema exported to {export_schema_path}")

        # --- Resolve format ---
        fmt = self._resolve_format(fmt, output)
        column_names = self.get_column_names()

        if verbose and fmt != 'dataframe':
            print(f"\n{'='*60}")
            print("DatasetGen")
            print(f"{'='*60}")
            print(f"Columns : {len(column_names)}")
            print(f"Rows    : {rows:,}")
            print(f"Format  : {fmt}")
            print(f"Output  : {output}")
            print(f"{'='*60}\n")

        # --- Write ---
        writer = get_writer(fmt, output, table_name=table_name, append=append)
        row_iter = self.iter_rows(rows, batch_size=batch_size, verbose=verbose, use_template=use_template)
        written = writer.write(column_names, row_iter)

        if verbose and fmt != 'dataframe':
            print(f"\n✓ Done — {written:,} rows written to {os.path.abspath(output)}")

        if fmt in ('dataframe', 'df'):
            return writer.dataframe
        return output

    # ------------------------------------------------------------------
    # Multi-table generation
    # ------------------------------------------------------------------

    def generate_multi_table(
        self,
        tables: Dict[str, Dict[str, Any]],
        output_dir: str = ".",
        fmt: str = "csv",
        verbose: bool = True,
    ) -> Dict[str, Any]:
        """
        Generate multiple related tables.

        Parameters
        ----------
        tables : dict
            Mapping of table_name → config dict. Each config supports:
                description : str  (use Gemini)
                template    : str  (use built-in template)
                schema_file : str  (load from file)
                rows        : int
                relationships : dict  e.g. {"customer_id": "customers.customer_id"}
                    — copies values from already-generated tables
        output_dir : str
            Directory to write files.
        fmt : str
            Output format for all tables.
        verbose : bool

        Returns
        -------
        dict of table_name → output path (or DataFrame)
        """
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        ext = FORMAT_EXTENSIONS.get(fmt, f'.{fmt}')

        # We need to track generated data for FK resolution
        generated_tables: Dict[str, List[Dict[str, Any]]] = {}
        results: Dict[str, Any] = {}

        for table_name, cfg in tables.items():
            if verbose:
                print(f"\n--- Generating table: {table_name} ---")

            rows = cfg.get('rows', 1000)
            relationships: Dict[str, str] = cfg.get('relationships', {})

            # Reset local generator for each table
            self._local_gen = None
            self.schema = None

            use_template = False
            if 'template' in cfg:
                self.load_template(cfg['template'])
                use_template = True
            elif 'schema_file' in cfg:
                self.load_schema(cfg['schema_file'])
                use_template = True
            elif 'description' in cfg:
                self.generate_schema(cfg['description'])
            else:
                raise ValueError(f"Table '{table_name}' needs 'description', 'template', or 'schema_file'.")

            if use_template:
                self._init_local_generator_from_template()
            else:
                self._init_local_generator(verbose=verbose)

            column_names = self.get_column_names()
            output_path = str(Path(output_dir) / f"{table_name}{ext}")
            all_rows: List[Dict[str, Any]] = []

            with tqdm(total=rows, desc=f"  {table_name}", unit="rows", disable=not verbose) as pbar:
                remaining = rows
                batch = 1000
                while remaining > 0:
                    n = min(batch, remaining)
                    batch_rows = self._local_gen.generate_rows(n)

                    # Apply foreign key relationships
                    for row in batch_rows:
                        for col, ref in relationships.items():
                            ref_table, ref_col = ref.split('.')
                            if ref_table in generated_tables and generated_tables[ref_table]:
                                row[col] = random.choice(generated_tables[ref_table])[ref_col]
                        all_rows.append(row)
                        pbar.update(1)
                    remaining -= n

            # Write table
            writer = get_writer(fmt, output_path, table_name=table_name)
            writer.write(column_names, iter(all_rows))

            # Store generated data for FK use by subsequent tables
            generated_tables[table_name] = all_rows
            results[table_name] = output_path if fmt not in ('dataframe', 'df') else writer.dataframe

            if verbose:
                print(f"  ✓ {rows:,} rows → {output_path}")

        return results

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _resolve_format(fmt: Optional[str], output: str) -> str:
        if fmt:
            return fmt.lower()
        ext = Path(output).suffix.lower()
        ext_map = {
            '.csv': 'csv',
            '.json': 'json',
            '.jsonl': 'jsonl',
            '.ndjson': 'jsonl',
            '.xlsx': 'excel',
            '.xls': 'excel',
            '.parquet': 'parquet',
            '.sql': 'sql',
        }
        return ext_map.get(ext, 'csv')

    @staticmethod
    def list_templates() -> List[str]:
        """Return all available template names."""
        from .templates import list_templates
        return list_templates()

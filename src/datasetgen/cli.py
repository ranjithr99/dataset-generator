#!/usr/bin/env python3
"""
DatasetGen CLI — generate synthetic datasets from plain English or templates.
"""
import argparse
import sys
import os
import json
from pathlib import Path

from .data_generator import DatasetGenerator
from .templates import list_templates


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _print_table(rows: list, max_col_width: int = 30):
    """Pretty-print a list of row dicts as a table."""
    if not rows:
        return
    cols = list(rows[0].keys())
    widths = {c: min(max_col_width, max(len(c), max(len(str(r.get(c, ''))) for r in rows))) for c in cols}
    sep = '+' + '+'.join('-' * (w + 2) for w in widths.values()) + '+'
    header = '|' + '|'.join(f' {c:<{widths[c]}} ' for c in cols) + '|'
    print(sep)
    print(header)
    print(sep)
    for row in rows:
        line = '|' + '|'.join(
            f' {str(row.get(c, ""))[:max_col_width]:<{widths[c]}} ' for c in cols
        ) + '|'
        print(line)
    print(sep)


def _validate_rate(value: str, name: str) -> float:
    v = float(value)
    if not (0.0 <= v <= 1.0):
        raise argparse.ArgumentTypeError(f"{name} must be between 0.0 and 1.0")
    return v


# ---------------------------------------------------------------------------
# Sub-commands
# ---------------------------------------------------------------------------

def cmd_generate(args):
    """Run dataset generation."""
    gen = DatasetGenerator(
        seed=args.seed,
        null_rate=args.null_rate,
        duplicate_rate=args.duplicate_rate,
        outlier_rate=args.outlier_rate,
    )

    # Check overwrite
    output_path = Path(args.output)
    if output_path.exists() and not args.append and not args.yes:
        resp = input(f"File '{args.output}' already exists. Overwrite? (y/N): ")
        if resp.lower() != 'y':
            print("Operation cancelled.")
            sys.exit(0)

    try:
        gen.generate(
            description=args.description,
            template=args.template,
            schema_file=args.schema_file,
            rows=args.rows,
            output=args.output,
            fmt=args.format,
            batch_size=args.batch_size,
            append=args.append,
            table_name=args.table_name,
            save_schema_as=args.save_schema,
            export_schema_path=args.export_schema,
            verbose=True,
        )
    except KeyboardInterrupt:
        print("\nCancelled.", file=sys.stderr)
        if output_path.exists() and not args.append:
            output_path.unlink()
        sys.exit(1)
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        if output_path.exists() and not args.append:
            output_path.unlink()
        sys.exit(1)


def cmd_preview(args):
    """Show a preview of generated rows."""
    gen = DatasetGenerator(seed=args.seed)
    try:
        rows = gen.preview(
            rows=args.rows,
            description=args.description,
            template=args.template,
        )
        print(f"\nPreview ({len(rows)} rows):\n")
        _print_table(rows)

        if args.export_schema:
            gen.export_schema_to(args.export_schema)
            print(f"\nSchema exported to {args.export_schema}")
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)


def cmd_templates(args):
    """List available templates."""
    names = list_templates()
    print("\nAvailable templates:")
    for name in names:
        print(f"  {name}")
    print(f"\nUsage: python main.py generate --template <name> --rows 10000 --output data.csv\n")


def cmd_schema(args):
    """Save or export a schema."""
    gen = DatasetGenerator()
    try:
        if args.schema_file:
            gen.load_schema(args.schema_file)
        elif args.template:
            gen.load_template(args.template)
        elif args.description:
            print("Generating schema from description...")
            gen.generate_schema(args.description)
        else:
            print("ERROR: provide --description, --template, or --schema-file", file=sys.stderr)
            sys.exit(1)

        if args.save_as:
            path = gen.save_schema_as(args.save_as)
            print(f"Schema saved as '{args.save_as}' → {path}")
        if args.export:
            gen.export_schema_to(args.export)
            print(f"Schema exported to {args.export}")
        if not args.save_as and not args.export:
            print(json.dumps(gen.schema, indent=2))
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)


# ---------------------------------------------------------------------------
# Argument parser
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='datasetgen',
        description='Generate synthetic datasets from plain English descriptions or templates',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Generate from description
  python main.py generate "E-commerce orders with customer info" --rows 50000 --output orders.csv

  # Use a built-in template (no Gemini API call needed for schema)
  python main.py generate --template ecommerce --rows 100000 --output orders.csv

  # Multiple output formats
  python main.py generate --template customer --rows 5000 --output customers.json
  python main.py generate --template financial --rows 10000 --output txns.parquet
  python main.py generate --template employee --rows 2000 --output staff.xlsx

  # Reproducible generation
  python main.py generate --template customer --rows 1000 --seed 42 --output stable.csv

  # Data quality testing
  python main.py generate --template ecommerce --rows 10000 --null-rate 0.05 --duplicate-rate 0.02

  # Append to existing file
  python main.py generate --template product --rows 5000 --output products.csv --append

  # Preview before generating
  python main.py preview --template ecommerce --rows 5

  # Save schema for reuse
  python main.py generate "Custom sales data" --rows 100 --save-schema my_sales --output /dev/null

  # List templates
  python main.py templates
        """
    )

    subparsers = parser.add_subparsers(dest='command', required=True)

    # ---- generate ----
    gen_p = subparsers.add_parser('generate', aliases=['gen', 'g'],
                                   help='Generate a dataset')
    gen_p.add_argument('description', nargs='?', default=None,
                       help='Plain-English description of the dataset')
    gen_p.add_argument('--template', '-t', default=None,
                       help='Built-in/saved template name (e.g. ecommerce, customer)')
    gen_p.add_argument('--schema-file', '-S', default=None, dest='schema_file',
                       help='Path to a JSON schema file')
    gen_p.add_argument('--output', '-o', default='dataset.csv',
                       help='Output file path (default: dataset.csv)')
    gen_p.add_argument('--rows', '-r', type=int, default=1000,
                       help='Number of rows to generate (default: 1000)')
    gen_p.add_argument('--format', '-f', default=None,
                       dest='format',
                       help='Output format: csv|json|jsonl|excel|parquet|sql (auto from extension)')
    gen_p.add_argument('--batch-size', type=int, default=1000, dest='batch_size',
                       help='Internal generation batch size (default: 1000)')
    gen_p.add_argument('--seed', type=int, default=None,
                       help='Random seed for reproducibility')
    gen_p.add_argument('--null-rate', type=float, default=0.0, dest='null_rate',
                       help='Fraction of nullable values set to null, e.g. 0.05 (default: 0)')
    gen_p.add_argument('--duplicate-rate', type=float, default=0.0, dest='duplicate_rate',
                       help='Fraction of rows that are duplicates (default: 0)')
    gen_p.add_argument('--outlier-rate', type=float, default=0.0, dest='outlier_rate',
                       help='Fraction of numeric values injected as outliers (default: 0)')
    gen_p.add_argument('--append', '-a', action='store_true',
                       help='Append to existing file instead of overwriting')
    gen_p.add_argument('--table-name', default='dataset', dest='table_name',
                       help='Table name for SQL output (default: dataset)')
    gen_p.add_argument('--save-schema', default=None, dest='save_schema',
                       help='Save the schema under this name for reuse')
    gen_p.add_argument('--export-schema', default=None, dest='export_schema',
                       help='Export schema to this JSON file path')
    gen_p.add_argument('--yes', '-y', action='store_true',
                       help='Skip overwrite confirmation')
    gen_p.set_defaults(func=cmd_generate)

    # ---- preview ----
    prev_p = subparsers.add_parser('preview', aliases=['p'],
                                    help='Preview rows without writing a file')
    prev_p.add_argument('description', nargs='?', default=None,
                        help='Plain-English description')
    prev_p.add_argument('--template', '-t', default=None,
                        help='Template name')
    prev_p.add_argument('--rows', '-r', type=int, default=5,
                        help='Number of preview rows (default: 5)')
    prev_p.add_argument('--seed', type=int, default=None,
                        help='Random seed')
    prev_p.add_argument('--export-schema', default=None, dest='export_schema',
                        help='Export the generated schema to this path')
    prev_p.set_defaults(func=cmd_preview)

    # ---- templates ----
    tmpl_p = subparsers.add_parser('templates', aliases=['tpl'],
                                    help='List available schema templates')
    tmpl_p.set_defaults(func=cmd_templates)

    # ---- schema ----
    schema_p = subparsers.add_parser('schema',
                                      help='Manage schemas: view, save, export')
    schema_p.add_argument('description', nargs='?', default=None,
                          help='Generate schema from description')
    schema_p.add_argument('--template', '-t', default=None)
    schema_p.add_argument('--schema-file', '-S', default=None, dest='schema_file')
    schema_p.add_argument('--save-as', default=None, dest='save_as',
                          help='Save schema under this name')
    schema_p.add_argument('--export', '-e', default=None,
                          help='Export schema to JSON file')
    schema_p.set_defaults(func=cmd_schema)

    return parser


# ---------------------------------------------------------------------------
# Backwards-compatible entry point
# (supports old-style: python main.py "description" --output x --rows N)
# ---------------------------------------------------------------------------

def _is_legacy_call(argv) -> bool:
    """Return True if called with old positional-description-only style."""
    if not argv:
        return False
    first = argv[0]
    return (
        not first.startswith('-')
        and first not in ('generate', 'gen', 'g', 'preview', 'p', 'templates', 'tpl', 'schema')
    )


def main():
    argv = sys.argv[1:]

    # Legacy: python main.py "description" [--output] [--rows] [--batch-size]
    if _is_legacy_call(argv):
        argv = ['generate'] + argv

    parser = build_parser()
    args = parser.parse_args(argv)

    # Validate rates
    for rate_attr in ('null_rate', 'duplicate_rate', 'outlier_rate'):
        if hasattr(args, rate_attr):
            v = getattr(args, rate_attr)
            if not (0.0 <= v <= 1.0):
                print(f"ERROR: --{rate_attr.replace('_', '-')} must be between 0.0 and 1.0",
                      file=sys.stderr)
                sys.exit(1)

    # At least one of description/template/schema_file required for generate/preview
    if args.command in ('generate', 'gen', 'g', 'preview', 'p'):
        desc = getattr(args, 'description', None)
        tmpl = getattr(args, 'template', None)
        sf = getattr(args, 'schema_file', None)
        if not desc and not tmpl and not sf:
            print("ERROR: provide a description, --template, or --schema-file", file=sys.stderr)
            sys.exit(1)

    args.func(args)


if __name__ == '__main__':
    main()

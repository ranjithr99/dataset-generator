"""
datasetgen — Generate large synthetic datasets from plain English or templates.

Quick start:
    from datasetgen import DatasetGenerator

    gen = DatasetGenerator()
    gen.generate(template="ecommerce", rows=100_000, output="orders.csv")
"""

from .data_generator import DatasetGenerator
from .templates import list_templates, get_template, save_schema, load_schema_file

__all__ = [
    "DatasetGenerator",
    "list_templates",
    "get_template",
    "save_schema",
    "load_schema_file",
]

__version__ = "0.1.0"

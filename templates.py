"""
Built-in schema templates and schema serialization utilities.
"""
import json
import os
from pathlib import Path
from typing import Optional

# Directory for user-saved schemas
SCHEMA_DIR = Path.home() / '.datasetgen' / 'schemas'

BUILTIN_TEMPLATES = {
    "customer": {
        "description": "Customer database with personal and contact information",
        "columns": [
            {"name": "customer_id", "type": "integer", "description": "Unique customer identifier", "constraints": {"min": 1, "max": 999999}},
            {"name": "first_name", "type": "string", "description": "Customer first name"},
            {"name": "last_name", "type": "string", "description": "Customer last name"},
            {"name": "email", "type": "string", "description": "Customer email address"},
            {"name": "phone", "type": "string", "description": "Customer phone number"},
            {"name": "address", "type": "string", "description": "Street address"},
            {"name": "city", "type": "string", "description": "City"},
            {"name": "country", "type": "string", "description": "Country"},
            {"name": "zip_code", "type": "string", "description": "Postal zip code"},
            {"name": "date_of_birth", "type": "date", "description": "Date of birth", "constraints": {"format": "%Y-%m-%d"}},
            {"name": "created_at", "type": "date", "description": "Account creation date", "constraints": {"format": "%Y-%m-%d"}},
            {"name": "is_active", "type": "boolean", "description": "Whether the customer account is active"},
        ]
    },
    "ecommerce": {
        "description": "E-commerce orders with product and shipping details",
        "columns": [
            {"name": "order_id", "type": "integer", "description": "Unique order identifier", "constraints": {"min": 10000, "max": 9999999}},
            {"name": "customer_id", "type": "integer", "description": "Customer foreign key", "constraints": {"min": 1, "max": 999999}},
            {"name": "customer_email", "type": "string", "description": "Customer email address"},
            {"name": "product_name", "type": "string", "description": "Name of the product purchased"},
            {"name": "product_category", "type": "string", "description": "Product category (Electronics, Clothing, etc.)"},
            {"name": "quantity", "type": "integer", "description": "Number of units ordered", "constraints": {"min": 1, "max": 20}},
            {"name": "unit_price", "type": "float", "description": "Price per unit in USD", "constraints": {"min": 0.99, "max": 9999.99}},
            {"name": "total_amount", "type": "float", "description": "Total order amount in USD", "constraints": {"min": 0.99, "max": 199999.99}},
            {"name": "discount_percent", "type": "float", "description": "Discount percentage applied", "constraints": {"min": 0, "max": 50}},
            {"name": "order_status", "type": "string", "description": "Order status (pending, processing, shipped, delivered, cancelled)"},
            {"name": "payment_method", "type": "string", "description": "Payment method (credit_card, paypal, bank_transfer)"},
            {"name": "shipping_address", "type": "string", "description": "Shipping street address"},
            {"name": "shipping_city", "type": "string", "description": "Shipping city"},
            {"name": "shipping_country", "type": "string", "description": "Shipping country"},
            {"name": "order_date", "type": "date", "description": "Date the order was placed", "constraints": {"format": "%Y-%m-%d"}},
            {"name": "shipped_date", "type": "date", "description": "Date the order was shipped", "constraints": {"format": "%Y-%m-%d"}},
        ]
    },
    "employee": {
        "description": "Employee HR records with compensation and department data",
        "columns": [
            {"name": "employee_id", "type": "integer", "description": "Unique employee ID", "constraints": {"min": 1000, "max": 99999}},
            {"name": "first_name", "type": "string", "description": "Employee first name"},
            {"name": "last_name", "type": "string", "description": "Employee last name"},
            {"name": "email", "type": "string", "description": "Work email address"},
            {"name": "department", "type": "string", "description": "Department name (Engineering, Sales, HR, Finance, Marketing)"},
            {"name": "job_title", "type": "string", "description": "Job title"},
            {"name": "salary", "type": "float", "description": "Annual salary in USD", "constraints": {"min": 30000, "max": 350000}},
            {"name": "hire_date", "type": "date", "description": "Date of hire", "constraints": {"format": "%Y-%m-%d"}},
            {"name": "manager_id", "type": "integer", "description": "Employee ID of direct manager", "constraints": {"min": 1000, "max": 99999}},
            {"name": "office_location", "type": "string", "description": "Office city or remote"},
            {"name": "employment_type", "type": "string", "description": "Employment type (full-time, part-time, contractor)"},
            {"name": "performance_rating", "type": "float", "description": "Annual performance rating 1-5", "constraints": {"min": 1.0, "max": 5.0}},
            {"name": "is_active", "type": "boolean", "description": "Whether the employee is currently active"},
        ]
    },
    "product": {
        "description": "Product catalog with inventory and pricing data",
        "columns": [
            {"name": "product_id", "type": "integer", "description": "Unique product identifier", "constraints": {"min": 1, "max": 999999}},
            {"name": "sku", "type": "string", "description": "Stock keeping unit code"},
            {"name": "product_name", "type": "string", "description": "Product display name"},
            {"name": "category", "type": "string", "description": "Product category"},
            {"name": "subcategory", "type": "string", "description": "Product subcategory"},
            {"name": "brand", "type": "string", "description": "Brand name"},
            {"name": "description", "type": "string", "description": "Product description"},
            {"name": "price", "type": "float", "description": "Retail price in USD", "constraints": {"min": 0.99, "max": 9999.99}},
            {"name": "cost", "type": "float", "description": "Wholesale cost in USD", "constraints": {"min": 0.50, "max": 4999.99}},
            {"name": "stock_quantity", "type": "integer", "description": "Units in stock", "constraints": {"min": 0, "max": 10000}},
            {"name": "weight_kg", "type": "float", "description": "Product weight in kg", "constraints": {"min": 0.01, "max": 50.0}},
            {"name": "is_available", "type": "boolean", "description": "Whether product is available for purchase"},
            {"name": "created_date", "type": "date", "description": "Date product was added", "constraints": {"format": "%Y-%m-%d"}},
        ]
    },
    "financial": {
        "description": "Financial transactions with amounts, categories, and accounts",
        "columns": [
            {"name": "transaction_id", "type": "integer", "description": "Unique transaction ID", "constraints": {"min": 100000, "max": 99999999}},
            {"name": "account_id", "type": "integer", "description": "Account identifier", "constraints": {"min": 1000, "max": 999999}},
            {"name": "transaction_date", "type": "date", "description": "Date of transaction", "constraints": {"format": "%Y-%m-%d"}},
            {"name": "amount", "type": "float", "description": "Transaction amount in USD", "constraints": {"min": -50000, "max": 50000}},
            {"name": "transaction_type", "type": "string", "description": "Type: debit or credit"},
            {"name": "category", "type": "string", "description": "Spending category (groceries, utilities, entertainment, etc.)"},
            {"name": "merchant_name", "type": "string", "description": "Merchant or payee name"},
            {"name": "description", "type": "string", "description": "Transaction description or memo"},
            {"name": "balance_after", "type": "float", "description": "Account balance after transaction"},
            {"name": "currency", "type": "string", "description": "Currency code (USD, EUR, GBP, etc.)"},
            {"name": "is_recurring", "type": "boolean", "description": "Whether this is a recurring transaction"},
            {"name": "status", "type": "string", "description": "Transaction status (completed, pending, failed)"},
        ]
    },
    "iot_sensor": {
        "description": "IoT sensor readings with timestamps and device metadata",
        "columns": [
            {"name": "reading_id", "type": "integer", "description": "Unique reading ID", "constraints": {"min": 1, "max": 9999999}},
            {"name": "device_id", "type": "string", "description": "Sensor device identifier"},
            {"name": "timestamp", "type": "date", "description": "Reading timestamp", "constraints": {"format": "%Y-%m-%dT%H:%M:%S"}},
            {"name": "temperature", "type": "float", "description": "Temperature in Celsius", "constraints": {"min": -20.0, "max": 80.0}},
            {"name": "humidity", "type": "float", "description": "Relative humidity percentage", "constraints": {"min": 0.0, "max": 100.0}},
            {"name": "pressure", "type": "float", "description": "Atmospheric pressure in hPa", "constraints": {"min": 900.0, "max": 1100.0}},
            {"name": "battery_level", "type": "float", "description": "Battery level percentage", "constraints": {"min": 0.0, "max": 100.0}},
            {"name": "location", "type": "string", "description": "Physical location of the sensor"},
            {"name": "is_online", "type": "boolean", "description": "Whether device is online"},
        ]
    },
    "web_logs": {
        "description": "Web server access logs with request and response data",
        "columns": [
            {"name": "log_id", "type": "integer", "description": "Log entry ID", "constraints": {"min": 1, "max": 9999999}},
            {"name": "timestamp", "type": "date", "description": "Request timestamp", "constraints": {"format": "%Y-%m-%dT%H:%M:%S"}},
            {"name": "ip_address", "type": "string", "description": "Client IP address"},
            {"name": "method", "type": "string", "description": "HTTP method (GET, POST, PUT, DELETE)"},
            {"name": "path", "type": "string", "description": "Request URL path"},
            {"name": "status_code", "type": "integer", "description": "HTTP response status code", "constraints": {"min": 200, "max": 504}},
            {"name": "response_time_ms", "type": "integer", "description": "Response time in milliseconds", "constraints": {"min": 1, "max": 30000}},
            {"name": "bytes_transferred", "type": "integer", "description": "Bytes sent to client", "constraints": {"min": 100, "max": 10000000}},
            {"name": "user_agent", "type": "string", "description": "Browser/client user agent string"},
            {"name": "referrer", "type": "string", "description": "Referring URL"},
            {"name": "user_id", "type": "integer", "description": "Authenticated user ID (0 if anonymous)", "constraints": {"min": 0, "max": 999999}},
        ]
    },
    "healthcare": {
        "description": "Patient medical records with diagnoses and treatment data",
        "columns": [
            {"name": "patient_id", "type": "integer", "description": "Unique patient identifier", "constraints": {"min": 100000, "max": 9999999}},
            {"name": "first_name", "type": "string", "description": "Patient first name"},
            {"name": "last_name", "type": "string", "description": "Patient last name"},
            {"name": "date_of_birth", "type": "date", "description": "Date of birth", "constraints": {"format": "%Y-%m-%d"}},
            {"name": "gender", "type": "string", "description": "Gender (Male, Female, Non-binary)"},
            {"name": "blood_type", "type": "string", "description": "Blood type (A+, A-, B+, B-, AB+, AB-, O+, O-)"},
            {"name": "diagnosis_code", "type": "string", "description": "ICD-10 diagnosis code"},
            {"name": "diagnosis_description", "type": "string", "description": "Diagnosis description"},
            {"name": "admission_date", "type": "date", "description": "Hospital admission date", "constraints": {"format": "%Y-%m-%d"}},
            {"name": "discharge_date", "type": "date", "description": "Hospital discharge date", "constraints": {"format": "%Y-%m-%d"}},
            {"name": "treating_physician", "type": "string", "description": "Name of treating physician"},
            {"name": "insurance_provider", "type": "string", "description": "Health insurance provider"},
            {"name": "bill_amount", "type": "float", "description": "Total bill amount in USD", "constraints": {"min": 100, "max": 500000}},
        ]
    },
}


def list_templates() -> list:
    """Return list of all available template names (builtin + saved)."""
    names = list(BUILTIN_TEMPLATES.keys())
    if SCHEMA_DIR.exists():
        for f in SCHEMA_DIR.glob('*.json'):
            names.append(f.stem)
    return sorted(names)


def get_template(name: str) -> dict:
    """
    Load a schema template by name.

    Args:
        name: Template name (builtin or saved)

    Returns:
        Schema dictionary

    Raises:
        ValueError: If template not found
    """
    if name in BUILTIN_TEMPLATES:
        return BUILTIN_TEMPLATES[name]

    # Check user-saved schemas
    schema_path = SCHEMA_DIR / f"{name}.json"
    if schema_path.exists():
        with open(schema_path, 'r', encoding='utf-8') as f:
            return json.load(f)

    raise ValueError(
        f"Template '{name}' not found. Available: {', '.join(list_templates())}"
    )


def save_schema(schema: dict, name: str) -> Path:
    """
    Save a schema for future reuse.

    Args:
        schema: Schema dictionary
        name: Name to save as

    Returns:
        Path where schema was saved
    """
    SCHEMA_DIR.mkdir(parents=True, exist_ok=True)
    path = SCHEMA_DIR / f"{name}.json"
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(schema, f, indent=2)
    return path


def load_schema_file(path: str) -> dict:
    """
    Load a schema from a JSON file path.

    Args:
        path: Path to JSON schema file

    Returns:
        Schema dictionary
    """
    with open(path, 'r', encoding='utf-8') as f:
        schema = json.load(f)

    if 'columns' not in schema:
        raise ValueError(f"Schema file '{path}' must contain a 'columns' key")
    return schema


def export_schema(schema: dict, path: str):
    """Export a schema to a JSON file."""
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(schema, f, indent=2)

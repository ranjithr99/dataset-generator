"""
Basic smoke tests for datasetgen. Runs without a Gemini API key (templates only).
Run: python test.py
"""
import os
import json
import tempfile
import traceback
from pathlib import Path

from datasetgen import DatasetGenerator, list_templates

PASS = "\033[32mPASS\033[0m"
FAIL = "\033[31mFAIL\033[0m"

results = []

def test(name, fn):
    try:
        fn()
        print(f"  {PASS}  {name}")
        results.append((name, True))
    except Exception as e:
        print(f"  {FAIL}  {name}")
        print(f"        {e}")
        traceback.print_exc()
        results.append((name, False))


# ---------------------------------------------------------------------------
print("\n── Templates ──────────────────────────────────────────")

def test_list_templates():
    names = list_templates()
    assert len(names) >= 8, f"Expected ≥8 templates, got {len(names)}"
    assert "ecommerce" in names
    assert "customer" in names

test("list_templates() returns ≥8 names including ecommerce/customer", test_list_templates)


# ---------------------------------------------------------------------------
print("\n── Preview (no file written) ───────────────────────────")

def test_preview_template():
    gen = DatasetGenerator(seed=42)
    rows = gen.preview(template="customer", rows=5)
    assert len(rows) == 5
    assert "email" in rows[0]
    assert "customer_id" in rows[0]

test("preview customer template returns 5 rows with expected columns", test_preview_template)


def test_preview_ecommerce():
    gen = DatasetGenerator(seed=1)
    rows = gen.preview(template="ecommerce", rows=3)
    assert len(rows) == 3
    assert "order_id" in rows[0]
    assert "total_amount" in rows[0]

test("preview ecommerce template returns 3 rows with order_id/total_amount", test_preview_ecommerce)


# ---------------------------------------------------------------------------
print("\n── CSV generation ──────────────────────────────────────")

def test_csv_output():
    with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as f:
        path = f.name
    try:
        gen = DatasetGenerator(seed=42)
        gen.generate(template="customer", rows=200, output=path, verbose=False)
        content = Path(path).read_text()
        lines = content.strip().splitlines()
        assert len(lines) == 201, f"Expected 201 lines (header + 200 rows), got {len(lines)}"
        assert "email" in lines[0]
    finally:
        os.unlink(path)

test("generate 200 rows CSV — correct line count and header", test_csv_output)


def test_csv_append():
    with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as f:
        path = f.name
    try:
        gen = DatasetGenerator(seed=0)
        gen.generate(template="product", rows=100, output=path, verbose=False)
        gen.generate(template="product", rows=100, output=path, append=True, verbose=False)
        lines = Path(path).read_text().strip().splitlines()
        assert len(lines) == 201, f"Expected 201 lines after append, got {len(lines)}"
    finally:
        os.unlink(path)

test("append mode doubles row count without duplicating header", test_csv_append)


# ---------------------------------------------------------------------------
print("\n── JSON / JSONL generation ─────────────────────────────")

def test_json_output():
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
        path = f.name
    try:
        gen = DatasetGenerator(seed=7)
        gen.generate(template="financial", rows=50, output=path, verbose=False)
        data = json.loads(Path(path).read_text())
        assert len(data) == 50
        assert "transaction_id" in data[0]
    finally:
        os.unlink(path)

test("generate 50 rows JSON — valid array with transaction_id", test_json_output)


def test_jsonl_output():
    with tempfile.NamedTemporaryFile(suffix=".jsonl", delete=False) as f:
        path = f.name
    try:
        gen = DatasetGenerator(seed=3)
        gen.generate(template="employee", rows=30, output=path, verbose=False)
        lines = Path(path).read_text().strip().splitlines()
        assert len(lines) == 30
        row = json.loads(lines[0])
        assert "employee_id" in row
    finally:
        os.unlink(path)

test("generate 30 rows JSONL — 30 lines, each valid JSON with employee_id", test_jsonl_output)


# ---------------------------------------------------------------------------
print("\n── DataFrame output ────────────────────────────────────")

def test_dataframe_output():
    gen = DatasetGenerator(seed=5)
    df = gen.generate(template="product", rows=100, fmt="dataframe", verbose=False)
    assert df is not None
    assert len(df) == 100
    assert "product_id" in df.columns
    assert "price" in df.columns

test("generate DataFrame — 100 rows with product_id and price columns", test_dataframe_output)


# ---------------------------------------------------------------------------
print("\n── Seed reproducibility ────────────────────────────────")

def test_seed_reproducibility():
    gen1 = DatasetGenerator(seed=99)
    rows1 = gen1.preview(template="customer", rows=10)
    gen2 = DatasetGenerator(seed=99)
    rows2 = gen2.preview(template="customer", rows=10)
    assert rows1 == rows2, "Same seed produced different output"

test("same seed produces identical output across two runs", test_seed_reproducibility)


def test_different_seeds_differ():
    gen1 = DatasetGenerator(seed=1)
    rows1 = gen1.preview(template="customer", rows=20)
    gen2 = DatasetGenerator(seed=2)
    rows2 = gen2.preview(template="customer", rows=20)
    assert rows1 != rows2, "Different seeds produced identical output"

test("different seeds produce different output", test_different_seeds_differ)


# ---------------------------------------------------------------------------
print("\n── Data quality options ────────────────────────────────")

def test_null_rate():
    gen = DatasetGenerator(seed=42, null_rate=0.5)
    rows = gen.preview(template="customer", rows=200)
    all_values = [v for row in rows for v in row.values()]
    null_count = sum(1 for v in all_values if v is None)
    assert null_count > 0, "null_rate=0.5 but no nulls were produced"

test("null_rate=0.5 produces at least some None values", test_null_rate)


def test_duplicate_rate():
    gen = DatasetGenerator(seed=42, duplicate_rate=0.5)
    rows = gen.preview(template="customer", rows=100)
    # With 50% duplicate rate, we expect duplicates — check via frozensets of values
    tuples = [tuple(sorted(r.items())) for r in rows]
    assert len(tuples) > len(set(tuples)), "duplicate_rate=0.5 but no duplicates found"

test("duplicate_rate=0.5 produces duplicate rows", test_duplicate_rate)


# ---------------------------------------------------------------------------
print("\n── Custom generators ───────────────────────────────────")

def test_custom_generator():
    gen = DatasetGenerator(
        seed=42,
        custom_generators={"price": lambda: 42.00},
    )
    gen.load_template("product")
    gen._init_local_generator_from_template()
    rows = gen._local_gen.generate_rows(10)
    assert all(r["price"] == 42.00 for r in rows), "Custom generator value not applied"

test("custom_generators override column values correctly", test_custom_generator)


# ---------------------------------------------------------------------------
print("\n── Enum / choices constraint ───────────────────────────")

def test_enum_constraint():
    schema = {
        "description": "Test",
        "columns": [
            {"name": "status", "type": "string", "description": "status",
             "constraints": {"choices": ["active", "inactive", "pending"]}},
        ]
    }
    gen = DatasetGenerator(seed=10)
    gen.schema = schema
    gen._init_local_generator_from_template()
    rows = gen._local_gen.generate_rows(50)
    values = {r["status"] for r in rows}
    assert values.issubset({"active", "inactive", "pending"}), f"Unexpected values: {values}"

test("enum/choices constraint restricts values to allowed set", test_enum_constraint)


# ---------------------------------------------------------------------------
print("\n── Multi-template coverage ─────────────────────────────")

for tmpl in list_templates():
    def make_test(t):
        def fn():
            gen = DatasetGenerator(seed=0)
            rows = gen.preview(template=t, rows=3)
            assert len(rows) == 3
            assert len(rows[0]) > 0
        return fn
    test(f"preview template '{tmpl}' returns 3 rows", make_test(tmpl))


# ---------------------------------------------------------------------------
print("\n── Summary ─────────────────────────────────────────────")
passed = sum(1 for _, ok in results if ok)
failed = sum(1 for _, ok in results if not ok)
print(f"\n  {passed} passed  |  {failed} failed  |  {len(results)} total\n")

if failed:
    print("Failed tests:")
    for name, ok in results:
        if not ok:
            print(f"  - {name}")
    exit(1)

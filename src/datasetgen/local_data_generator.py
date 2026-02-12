"""
Local data generator: creates rows using Faker + random, based on schema and sample patterns.
Supports seeds, custom generators, quality options (nulls/duplicates/outliers), and constraints.
"""
import random
import re
from datetime import datetime, timedelta
from typing import Dict, Any, List, Callable, Optional

from faker import Faker


class LocalDataGenerator:
    """
    Generates rows locally using Faker and random, seeded from sample data patterns.

    Quality options:
        null_rate       (float 0-1): probability any nullable field is None
        duplicate_rate  (float 0-1): fraction of rows that are duplicates of earlier rows
        outlier_rate    (float 0-1): probability a numeric value is an outlier

    Custom generators:
        Pass a dict mapping column names to callables:
            custom_generators={'price': lambda: round(random.uniform(9.99, 499.99), 2)}
    """

    def __init__(
        self,
        schema: dict,
        sample_data: List[Dict[str, Any]],
        seed: Optional[int] = None,
        null_rate: float = 0.0,
        duplicate_rate: float = 0.0,
        outlier_rate: float = 0.0,
        custom_generators: Optional[Dict[str, Callable]] = None,
    ):
        self.schema = schema
        self.sample_data = sample_data
        self.null_rate = null_rate
        self.duplicate_rate = duplicate_rate
        self.outlier_rate = outlier_rate
        self.custom_generators = custom_generators or {}
        self._generated_pool: List[Dict[str, Any]] = []  # for duplicate injection

        if seed is not None:
            random.seed(seed)
            self._fake = Faker()
            Faker.seed(seed)
        else:
            self._fake = Faker()

        self.generators: Dict[str, Callable] = {}
        self._analyze_patterns()

    # ------------------------------------------------------------------
    # Pattern analysis
    # ------------------------------------------------------------------

    def _analyze_patterns(self):
        """Build per-column generator lambdas from schema + sample data."""
        for col in self.schema['columns']:
            col_name = col['name']

            # User-supplied custom generator takes top priority
            if col_name in self.custom_generators:
                self.generators[col_name] = self.custom_generators[col_name]
                continue

            col_type = col.get('type', 'string').lower()
            col_desc = col.get('description', '').lower()
            constraints = col.get('constraints', {})
            sample_values = [
                row.get(col_name) for row in self.sample_data if col_name in row
            ]

            # Respect explicit enum/choices constraint
            choices = constraints.get('choices') or constraints.get('enum')
            if choices:
                self.generators[col_name] = lambda c=choices: random.choice(c)
                continue

            # Respect regex pattern constraint
            pattern = constraints.get('pattern') or constraints.get('regex')
            if pattern:
                self.generators[col_name] = self._create_regex_generator(pattern)
                continue

            if col_type == 'integer':
                self.generators[col_name] = self._create_integer_generator(
                    sample_values, constraints
                )
            elif col_type == 'float':
                self.generators[col_name] = self._create_float_generator(
                    sample_values, constraints
                )
            elif col_type == 'date':
                self.generators[col_name] = self._create_date_generator(
                    sample_values, constraints, col_desc
                )
            elif col_type == 'boolean':
                self.generators[col_name] = self._create_boolean_generator(sample_values)
            else:
                self.generators[col_name] = self._create_string_generator(
                    sample_values, col_desc, col_name, constraints
                )

    # ------------------------------------------------------------------
    # Type generators
    # ------------------------------------------------------------------

    def _create_integer_generator(self, sample_values, constraints) -> Callable:
        dist = constraints.get('distribution', 'uniform')
        min_val = constraints.get('min')
        max_val = constraints.get('max')

        valid = [v for v in sample_values if isinstance(v, (int, float)) and not isinstance(v, bool)]
        if valid:
            lo = int(min(valid)) if min_val is None else int(min_val)
            hi = int(max(valid)) if max_val is None else int(max_val)
            padding = max(1, (hi - lo) // 10)
            lo = max(lo - padding, lo) if min_val is None else lo
            hi = hi + padding if max_val is None else hi
        else:
            lo = int(min_val) if min_val is not None else 0
            hi = int(max_val) if max_val is not None else 1000

        if dist == 'normal':
            mean = (lo + hi) / 2
            std = (hi - lo) / 6
            return lambda: int(max(lo, min(hi, round(random.gauss(mean, std)))))
        return lambda: random.randint(lo, hi)

    def _create_float_generator(self, sample_values, constraints) -> Callable:
        dist = constraints.get('distribution', 'uniform')
        min_val = constraints.get('min')
        max_val = constraints.get('max')
        decimals = constraints.get('decimals', 2)

        valid = [v for v in sample_values if isinstance(v, (int, float)) and not isinstance(v, bool)]
        if valid:
            lo = float(min(valid)) if min_val is None else float(min_val)
            hi = float(max(valid)) if max_val is None else float(max_val)
            padding = max(0.01, (hi - lo) / 10)
            lo = lo - padding if min_val is None else lo
            hi = hi + padding if max_val is None else hi
        else:
            lo = float(min_val) if min_val is not None else 0.0
            hi = float(max_val) if max_val is not None else 1000.0

        if dist == 'normal':
            mean = (lo + hi) / 2
            std = (hi - lo) / 6
            return lambda: round(max(lo, min(hi, random.gauss(mean, std))), decimals)
        return lambda: round(random.uniform(lo, hi), decimals)

    def _create_date_generator(self, sample_values, constraints, desc) -> Callable:
        fmt = constraints.get('format', '%Y-%m-%d')
        if sample_values:
            try:
                parsed = []
                for v in sample_values:
                    if isinstance(v, str):
                        try:
                            parsed.append(datetime.strptime(v, fmt))
                        except Exception:
                            pass
                if parsed:
                    lo = min(parsed)
                    hi = max(parsed)
                    span = max(365, (hi - lo).days)
                    def gen_date(lo=lo, hi=hi, span=span, fmt=fmt):
                        offset = random.randint(-span, span)
                        return (lo + timedelta(days=offset)).strftime(fmt)
                    return gen_date
            except Exception:
                pass
        end = datetime.now()
        start = end - timedelta(days=5 * 365)
        def gen_date_default(start=start, end=end, fmt=fmt):
            offset = random.randint(0, (end - start).days)
            return (start + timedelta(days=offset)).strftime(fmt)
        return gen_date_default

    def _create_boolean_generator(self, sample_values) -> Callable:
        if sample_values:
            true_count = sum(1 for v in sample_values if v in [True, 'True', 'true', 1, '1'])
            ratio = true_count / len(sample_values)
            if ratio > 0.7:
                return lambda: random.random() < 0.8
            if ratio < 0.3:
                return lambda: random.random() < 0.2
        return lambda: random.choice([True, False])

    def _create_string_generator(self, sample_values, desc, col_name, constraints) -> Callable:
        f = self._fake
        d = desc.lower()
        n = col_name.lower()

        # Semantic matching on column name / description
        if any(k in d or k in n for k in ['email', 'e-mail']):
            return lambda: f.email()
        if any(k in d or k in n for k in ['fullname', 'full_name', 'full name']):
            return lambda: f.name()
        if any(k in d or k in n for k in ['firstname', 'first_name', 'first name']):
            return lambda: f.first_name()
        if any(k in d or k in n for k in ['lastname', 'last_name', 'last name', 'surname']):
            return lambda: f.last_name()
        if 'name' in n and 'user' not in n:
            return lambda: f.name()
        if any(k in d or k in n for k in ['phone', 'mobile', 'telephone', 'cell']):
            return lambda: f.phone_number()
        if any(k in d or k in n for k in ['street', 'address']):
            return lambda: f.address().replace('\n', ', ')
        if any(k in d or k in n for k in ['city']):
            return lambda: f.city()
        if any(k in d or k in n for k in ['state', 'province']):
            return lambda: f.state()
        if any(k in d or k in n for k in ['country']):
            return lambda: f.country()
        if any(k in d or k in n for k in ['zip', 'postal', 'postcode']):
            return lambda: f.zipcode()
        if any(k in d or k in n for k in ['company', 'organization', 'employer']):
            return lambda: f.company()
        if any(k in d or k in n for k in ['url', 'website', 'link', 'homepage']):
            return lambda: f.url()
        if any(k in d or k in n for k in ['uuid']):
            return lambda: f.uuid4()
        if any(k in d or k in n for k in ['username', 'user_name']):
            return lambda: f.user_name()
        if any(k in d or k in n for k in ['ip', 'ip_address', 'ipaddress']):
            return lambda: f.ipv4()
        if any(k in d or k in n for k in ['color', 'colour']):
            return lambda: f.color_name()
        if any(k in d or k in n for k in ['currency']):
            return lambda: f.currency_code()
        if any(k in d or k in n for k in ['iban', 'bank_account']):
            return lambda: f.iban()
        if any(k in d or k in n for k in ['job', 'position', 'role', 'title']):
            return lambda: f.job()
        if any(k in d or k in n for k in ['department']):
            depts = ['Engineering', 'Sales', 'Marketing', 'HR', 'Finance', 'Operations', 'Product', 'Legal', 'Support']
            return lambda: random.choice(depts)
        if any(k in d or k in n for k in ['status']):
            # Try to infer from sample values
            if sample_values:
                unique_vals = list({str(v) for v in sample_values if v is not None})
                if 2 <= len(unique_vals) <= 10:
                    return lambda uv=unique_vals: random.choice(uv)
            return lambda: random.choice(['active', 'inactive', 'pending'])
        if any(k in d or k in n for k in ['category', 'type', 'kind', 'method', 'payment']):
            if sample_values:
                unique_vals = list({str(v) for v in sample_values if v is not None})
                if 2 <= len(unique_vals) <= 15:
                    return lambda uv=unique_vals: random.choice(uv)
        if any(k in d or k in n for k in ['gender', 'sex']):
            return lambda: random.choice(['Male', 'Female', 'Non-binary'])
        if any(k in d or k in n for k in ['blood_type', 'blood type']):
            return lambda: random.choice(['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-'])
        if any(k in d or k in n for k in ['sku', 'barcode', 'upc']):
            return lambda: f"SKU-{random.randint(10000, 99999)}"
        if any(k in d or k in n for k in ['description', 'note', 'comment', 'memo', 'bio', 'summary']):
            return lambda: f.sentence(nb_words=random.randint(8, 20))
        if any(k in d or k in n for k in ['path', 'url_path', 'endpoint']):
            paths = ['/home', '/products', '/orders', '/users', '/api/data', '/settings', '/dashboard', '/reports']
            return lambda: random.choice(paths) + '/' + str(random.randint(1, 9999))
        if any(k in d or k in n for k in ['user_agent', 'useragent']):
            agents = [
                'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15',
                'Mozilla/5.0 (iPhone; CPU iPhone OS 15_0 like Mac OS X) AppleWebKit/605.1.15',
                'curl/7.79.1',
                'python-requests/2.28.0',
            ]
            return lambda: random.choice(agents)
        if any(k in d or k in n for k in ['ip_address', 'ip', 'ipaddress']):
            return lambda: f.ipv4()

        # Fallback: analyze sample values
        if sample_values:
            sample_strs = [str(v) for v in sample_values if v is not None]
            if sample_strs:
                unique_vals = list({s for s in sample_strs})
                # If low cardinality, treat as enum
                if 2 <= len(unique_vals) <= min(10, len(sample_strs) // 2 + 1):
                    return lambda uv=unique_vals: random.choice(uv)
                avg_len = sum(len(s) for s in sample_strs) / len(sample_strs)
                if all(len(s) <= 12 and re.match(r'^[A-Z0-9\-_]+$', s) for s in sample_strs[:5]):
                    prefix = sample_strs[0][:2].upper()
                    return lambda p=prefix: f"{p}{random.randint(1000, 9999)}"
                if avg_len < 20:
                    return lambda: f.word().capitalize()
                if avg_len < 60:
                    return lambda: ' '.join(f.words(3)).title()
                return lambda avg=avg_len: f.text(max_nb_chars=int(avg))

        return lambda: f.sentence(nb_words=3).rstrip('.')

    def _create_regex_generator(self, pattern: str) -> Callable:
        """Generate strings matching a regex pattern using rstr if available, else faker."""
        try:
            import rstr
            return lambda p=pattern: rstr.xeger(p)
        except ImportError:
            # Fallback: return a placeholder
            return lambda p=pattern: f"[pattern:{p}]"

    # ------------------------------------------------------------------
    # Row generation
    # ------------------------------------------------------------------

    def _maybe_null(self, col: dict, value: Any) -> Any:
        """Apply null injection based on null_rate."""
        if self.null_rate > 0:
            nullable = col.get('constraints', {}).get('nullable', True)
            if nullable and random.random() < self.null_rate:
                return None
        return value

    def _maybe_outlier(self, col: dict, value: Any) -> Any:
        """Inject outlier values for numeric columns."""
        if self.outlier_rate <= 0 or not isinstance(value, (int, float)):
            return value
        if random.random() < self.outlier_rate:
            col_type = col.get('type', 'string').lower()
            if col_type == 'integer':
                return value * random.choice([10, 100, -5])
            if col_type == 'float':
                return round(value * random.choice([10.0, 100.0, -5.0]), 2)
        return value

    def generate_row(self) -> Dict[str, Any]:
        """Generate a single row of data."""
        row = {}
        for col in self.schema['columns']:
            col_name = col['name']
            generator = self.generators.get(col_name)
            raw = generator() if generator else ''
            raw = self._maybe_outlier(col, raw)
            raw = self._maybe_null(col, raw)
            row[col_name] = raw
        return row

    def generate_rows(self, count: int) -> List[Dict[str, Any]]:
        """Generate multiple rows, with optional duplicate injection."""
        rows = []
        for _ in range(count):
            if self.duplicate_rate > 0 and self._generated_pool and random.random() < self.duplicate_rate:
                rows.append(random.choice(self._generated_pool).copy())
            else:
                row = self.generate_row()
                rows.append(row)
                # Keep pool bounded to avoid memory issues
                if len(self._generated_pool) < 1000:
                    self._generated_pool.append(row)
        return rows

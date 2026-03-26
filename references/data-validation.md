# Python Data Validation Patterns

## Table of Contents
1. [Pydantic Basics](#pydantic-basics)
2. [Pydantic V2 Features](#pydantic-v2-features)
3. [Custom Validators](#custom-validators)
4. [Dataclasses with Validation](#dataclasses-with-validation)
5. [Input Sanitization](#input-sanitization)
6. [Schema Validation Patterns](#schema-validation-patterns)
7. [Performance Considerations](#performance-considerations)

---

## Pydantic Basics

### Simple Models

```python
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class User(BaseModel):
    id: int
    name: str
    email: str
    age: Optional[int] = None
    is_active: bool = True
    created_at: datetime = Field(default_factory=datetime.now)

# Create instance
user = User(
    id=1,
    name="Alice",
    email="alice@example.com"
)

# Access
print(user.name)  # "Alice"
print(user.model_dump())  # Dict representation
print(user.model_dump_json())  # JSON string
```

### Field Validation

```python
from pydantic import BaseModel, Field

class Product(BaseModel):
    name: str = Field(
        min_length=1,
        max_length=100,
        description="Product name"
    )
    price: float = Field(
        gt=0,  # Greater than 0
        le=10000,  # Less than or equal to 10000
        description="Price in USD"
    )
    quantity: int = Field(
        ge=0,  # Greater than or equal to 0
        default=0
    )
    sku: str = Field(
        pattern=r'^[A-Z]{2}\d{4}$',  # Regex pattern
        examples=["AB1234", "XY5678"]
    )

# Validation error example
try:
    Product(name="", price=-10, sku="invalid")
except ValidationError as e:
    print(e.errors())
```

### Nested Models

```python
from pydantic import BaseModel
from typing import List, Optional

class Address(BaseModel):
    street: str
    city: str
    country: str
    postal_code: str

class Company(BaseModel):
    name: str
    address: Address
    employees: List['Employee'] = []

class Employee(BaseModel):
    name: str
    email: str
    company: Optional[Company] = None

# Create nested structure
company = Company(
    name="Tech Corp",
    address={
        "street": "123 Main St",
        "city": "San Francisco",
        "country": "USA",
        "postal_code": "94102"
    },
    employees=[]
)
```

---

## Pydantic V2 Features

### Model Configuration

```python
from pydantic import BaseModel, ConfigDict, Field

class User(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,      # Strip whitespace from strings
        str_min_length=1,               # Min length for strings
        str_max_length=1000,            # Max length for strings
        validate_assignment=True,       # Validate on attribute assignment
        validate_default=True,          # Validate default values
        extra='forbid',                 # Reject extra fields
        frozen=True,                    # Immutable model
        populate_by_name=True,          # Allow population by field name
    )
    
    name: str = Field(alias='username')
    email: str

# Strip whitespace
user = User(username="  Alice  ", email="alice@example.com")
print(user.name)  # "Alice" (stripped)

# validate_assignment
user = User(username="Alice", email="alice@example.com")
try:
    user.email = "invalid"  # Validates on assignment
except ValidationError:
    print("Invalid email")

# frozen (immutable)
try:
    user.name = "Bob"  # Error: cannot modify frozen model
except ValidationError:
    print("Model is immutable")
```

### Computed Fields

```python
from pydantic import BaseModel, computed_field

class Rectangle(BaseModel):
    width: float
    height: float
    
    @computed_field
    @property
    def area(self) -> float:
        return self.width * self.height
    
    @computed_field
    @property
    def perimeter(self) -> float:
        return 2 * (self.width + self.height)

rect = Rectangle(width=3, height=4)
print(rect.area)  # 12.0
print(rect.model_dump())  # {'width': 3.0, 'height': 4.0, 'area': 12.0, 'perimeter': 14.0}
```

### Model Serialization

```python
from pydantic import BaseModel, Field
from datetime import datetime

class Event(BaseModel):
    name: str
    timestamp: datetime = Field(default_factory=datetime.now)
    
    model_config = ConfigDict(
        json_encoders={datetime: lambda v: v.isoformat()}
    )

event = Event(name="Launch")

# JSON export
json_str = event.model_dump_json()
print(json_str)

# Custom serialization
print(event.model_dump(
    mode='json',
    exclude_none=True,
    exclude={'timestamp'}
))

# Include only specific fields
print(event.model_dump(include={'name'}))
```

---

## Custom Validators

### Field Validators

```python
from pydantic import BaseModel, field_validator, ValidationInfo

class User(BaseModel):
    name: str
    email: str
    age: int
    
    @field_validator('name')
    @classmethod
    def name_must_not_be_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError('name cannot be empty')
        return v.strip()
    
    @field_validator('email')
    @classmethod
    def email_must_be_valid(cls, v: str) -> str:
        if '@' not in v:
            raise ValueError('email must contain @')
        return v.lower()
    
    @field_validator('age')
    @classmethod
    def age_must_be_positive(cls, v: int) -> int:
        if v < 0:
            raise ValueError('age must be positive')
        return v

# Multiple fields
class Password(BaseModel):
    password: str
    confirm_password: str
    
    @field_validator('confirm_password')
    @classmethod
    def passwords_match(cls, v: str, info: ValidationInfo) -> str:
        if 'password' in info.data and v != info.data['password']:
            raise ValueError('passwords do not match')
        return v
```

### Model Validators

```python
from pydantic import BaseModel, model_validator

class Booking(BaseModel):
    check_in: date
    check_out: date
    guests: int
    
    @model_validator(mode='after')
    def validate_dates(self) -> 'Booking':
        if self.check_out <= self.check_in:
            raise ValueError('check_out must be after check_in')
        if (self.check_out - self.check_in).days > 30:
            raise ValueError('stay cannot exceed 30 days')
        return self

# Before validation (pre-validation)
class Config(BaseModel):
    value: str
    
    @model_validator(mode='before')
    @classmethod
    def convert_none_to_empty(cls, data: Any) -> Any:
        if isinstance(data, dict) and data.get('value') is None:
            data['value'] = ''
        return data
```

### Custom Types

```python
from pydantic import BaseModel
from pydantic.functional_validators import BeforeValidator
from typing import Annotated

# Custom type with validation
def validate_hex(v: str) -> str:
    if not v.startswith('#'):
        v = '#' + v
    if not all(c in '0123456789ABCDEFabcdef' for c in v[1:]):
        raise ValueError('Invalid hex color')
    if len(v) not in (4, 7):
        raise ValueError('Hex color must be 3 or 6 digits')
    return v.upper()

HexColor = Annotated[str, BeforeValidator(validate_hex)]

class Theme(BaseModel):
    primary: HexColor
    secondary: HexColor

theme = Theme(primary="fff", secondary="#000")
print(theme.primary)  # "#FFF"

# Or use TypeAdapter
from pydantic import TypeAdapter

HexColorAdapter = TypeAdapter(HexColor)
print(HexColorAdapter.validate_python("fff"))  # "#FFF"
```

---

## Dataclasses with Validation

### Standard Dataclasses

```python
from dataclasses import dataclass, field
from typing import List

@dataclass
class Person:
    name: str
    age: int
    emails: List[str] = field(default_factory=list)
    
    def __post_init__(self):
        if self.age < 0:
            raise ValueError(f"Age cannot be negative: {self.age}")
        if not self.name.strip():
            raise ValueError("Name cannot be empty")

# Usage
try:
    p = Person(name="", age=-1)
except ValueError as e:
    print(e)
```

### Pydantic Dataclasses

```python
from pydantic.dataclasses import dataclass
from pydantic import Field, field_validator

@dataclass
class Product:
    name: str
    price: float = Field(gt=0)
    quantity: int = Field(ge=0, default=0)
    
    @field_validator('name')
    @classmethod
    def name_not_empty(cls, v):
        if not v.strip():
            raise ValueError('name cannot be empty')
        return v

# Gets Pydantic validation
product = Product(name="Widget", price=10.0)
```

### TypedDict Alternative

```python
from typing import TypedDict, Required, NotRequired

class UserDict(TypedDict):
    """For when you need dict-like behavior with type hints"""
    name: Required[str]
    email: Required[str]
    age: NotRequired[int]
    is_active: NotRequired[bool]

# Validation still manual
def validate_user(data: dict) -> UserDict:
    if 'name' not in data:
        raise ValueError("name is required")
    if 'email' not in data:
        raise ValueError("email is required")
    if '@' not in data['email']:
        raise ValueError("invalid email")
    return {
        'name': str(data['name']),
        'email': str(data['email']),
        **{k: v for k, v in data.items() if k in ('age', 'is_active')}
    }
```

---

## Input Sanitization

### String Sanitization

```python
import html
import re
from typing import Annotated
from pydantic import BaseModel, BeforeValidator

def sanitize_html(v: str) -> str:
    """Remove or escape HTML tags"""
    return html.escape(v)

def strip_whitespace(v: str) -> str:
    """Strip leading/trailing whitespace"""
    if isinstance(v, str):
        return v.strip()
    return v

def normalize_whitespace(v: str) -> str:
    """Collapse multiple whitespace to single space"""
    if isinstance(v, str):
        return ' '.join(v.split())
    return v

SanitizedString = Annotated[
    str,
    BeforeValidator(strip_whitespace),
    BeforeValidator(normalize_whitespace),
    BeforeValidator(sanitize_html)
]

class Comment(BaseModel):
    content: SanitizedString

comment = Comment(content="  <script>alert('xss')</script>  ")
print(comment.content)  # "&lt;script&gt;alert('xss')&lt;/script&gt;"
```

### SQL Injection Prevention

```python
import re

def sanitize_identifier(v: str) -> str:
    """Sanitize SQL identifiers (table/column names)"""
    if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', v):
        raise ValueError(f"Invalid identifier: {v}")
    return v

# Use parameterized queries (never string formatting!)
import sqlite3

def safe_query(conn: sqlite3.Connection, user_id: int) -> list:
    """Always use parameterized queries"""
    cursor = conn.execute(
        "SELECT * FROM users WHERE id = ?",  # Parameterized
        (user_id,)  # Passed as parameter
    )
    return cursor.fetchall()

# NEVER do this:
# cursor.execute(f"SELECT * FROM users WHERE id = {user_id}")  # SQL injection risk!
```

### Path Traversal Prevention

```python
import os
from pathlib import Path

def safe_path(base_dir: Path, user_path: str) -> Path:
    """Prevent path traversal attacks"""
    base_dir = base_dir.resolve()
    target = (base_dir / user_path).resolve()
    
    if not str(target).startswith(str(base_dir)):
        raise ValueError(f"Path traversal detected: {user_path}")
    
    return target

# Usage
base = Path("/app/data")
safe = safe_path(base, "files/document.txt")  # OK
# safe = safe_path(base, "../etc/passwd")  # Raises ValueError
```

---

## Schema Validation Patterns

### API Request Validation

```python
from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum

class SortOrder(str, Enum):
    asc = "asc"
    desc = "desc"

class PaginationParams(BaseModel):
    page: int = Field(ge=1, default=1)
    per_page: int = Field(ge=1, le=100, default=20)
    sort_by: Optional[str] = None
    order: SortOrder = SortOrder.asc

class SearchQuery(BaseModel):
    query: str = Field(min_length=1, max_length=200)
    filters: Optional[dict] = None
    pagination: PaginationParams = PaginationParams()

# FastAPI integration
from fastapi import FastAPI, HTTPException

app = FastAPI()

@app.post("/search")
async def search(search: SearchQuery):
    # Input already validated by Pydantic
    return {"results": [], "query": search.query}
```

### Configuration Validation

```python
from pydantic import BaseModel, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional

class DatabaseConfig(BaseModel):
    host: str = "localhost"
    port: int = Field(ge=1, le=65535, default=5432)
    name: str
    user: str
    password: str
    
    @property
    def url(self) -> str:
        return f"postgresql://{self.user}:{self.password}@{self.host}:{self.port}/{self.name}"

class AppConfig(BaseSettings):
    model_config = SettingsConfigDict(
        env_file='.env',
        env_file_encoding='utf-8',
        case_sensitive=False
    )
    
    app_name: str = "MyApp"
    debug: bool = False
    database: DatabaseConfig
    
    class Config:
        env_nested_delimiter = '__'

# Load from environment variables
# DATABASE__HOST=localhost
# DATABASE__PORT=5432
# DATABASE__NAME=mydb
# DATABASE__USER=user
# DATABASE__PASSWORD=secret

config = AppConfig()
print(config.database.url)
```

### Dynamic Schema

```python
from pydantic import BaseModel, create_model
from typing import Optional

def create_dynamic_model(fields: dict[str, type]) -> type[BaseModel]:
    """Create a Pydantic model dynamically"""
    return create_model(
        'DynamicModel',
        **{name: (typ, None) for name, typ in fields.items()}
)

# Usage
FieldSchema = create_dynamic_model({
    'name': str,
    'age': int,
    'email': str
})

instance = FieldSchema(name="Alice", age=30, email="alice@example.com")
```

---

## Performance Considerations

### Model Creation Performance

```python
from pydantic import BaseModel, Field, ConfigDict

# Fast: Minimal validation
class FastModel(BaseModel):
    model_config = ConfigDict(
        validate_assignment=False,  # Skip validation on assignment
        validate_default=False,     # Skip default validation
    )
    x: int
    y: str

# Slower: Full validation
class StrictModel(BaseModel):
    model_config = ConfigDict(
        validate_assignment=True,
        validate_default=True,
        str_strip_whitespace=True,
    )
    x: int = Field(gt=0)
    y: str = Field(min_length=1)

# For high-performance parsing, use TypeAdapter
from pydantic import TypeAdapter

adapter = TypeAdapter(FastModel)
data = {'x': 1, 'y': 'hello'}

# Reuse adapter for better performance
for _ in range(10000):
    result = adapter.validate_python(data)
```

### Large Collections

```python
from pydantic import BaseModel
from typing import List

class Item(BaseModel):
    id: int
    name: str

class Container(BaseModel):
    items: List[Item]

# For very large collections, validate in chunks
def validate_large_json(data: dict, chunk_size: int = 1000) -> Container:
    items = data['items']
    validated_items = []
    
    for i in range(0, len(items), chunk_size):
        chunk = items[i:i + chunk_size]
        validated_items.extend([Item(**item) for item in chunk])
    
    return Container(items=validated_items)
```

### Schema Generation Caching

```python
from pydantic import BaseModel
import json

class CachedSchema(BaseModel):
    name: str
    value: int

# Cache the JSON schema
_json_schema = None

def get_json_schema():
    global _json_schema
    if _json_schema is None:
        _json_schema = CachedSchema.model_json_schema()
    return _json_schema

# Reuse schema for documentation, validation, etc.
schema = get_json_schema()
```

---

## Quick Reference

| Feature | Syntax | Use Case |
|---------|--------|----------|
| Required field | `name: str` | Field must be provided |
| Optional field | `name: Optional[str] = None` | Field can be omitted |
| Default value | `name: str = "default"` | Default if not provided |
| Field constraints | `Field(gt=0, le=100)` | Numeric bounds |
| String constraints | `Field(min_length=1, max_length=100)` | String length |
| Regex pattern | `Field(pattern=r'^\d+$')` | Pattern matching |
| Custom validator | `@field_validator('field')` | Custom validation logic |
| Model validator | `@model_validator` | Cross-field validation |
| Computed field | `@computed_field` | Derived values |
| JSON schema | `Model.model_json_schema()` | Generate schema |
| Parse JSON | `Model.model_validate_json(str)` | Parse JSON string |
| Export JSON | `model.model_dump_json()` | Export to JSON string |
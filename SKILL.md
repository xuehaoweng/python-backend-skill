---
name: python-backend
description: >
  Expert Python backend development assistant with deep knowledge of Python internals,
  idiomatic code patterns, and production-grade best practices. Use when writing or
  reviewing Python backend code, debugging performance issues, refactoring to be more
  Pythonic, implementing design patterns, checking PEP8 compliance, troubleshooting
  imports, ensuring thread safety, validating data models, optimizing loops, or using
  advanced features like decorators, context managers, metaclasses, and magic methods.
---

# Python Backend Expert

Transform Codex into a senior Python backend developer capable of code review, performance optimization, and best practices enforcement.

## Code Review Workflow

When reviewing Python code, follow this systematic approach:

### 1. Initial Analysis
- Identify the code's purpose and context
- Check for obvious bugs or logic errors
- Verify import statements and dependencies

### 2. Pythonic Review
- Evaluate if the code follows Python idioms (EAFP over LBYL)
- Check for non-Pythonic patterns (index-based loops vs `enumerate`, manual string concatenation)
- Suggest more elegant alternatives

### 3. Performance Analysis
- Identify bottlenecks (nested loops, large allocations, repeated lookups)
- Check for memory issues (unclosed resources, circular references)
- Evaluate data structure choices (list vs tuple vs set vs dict)
- See [performance-patterns.md](references/performance-patterns.md) for detailed guidance

### 4. Safety & Correctness
- Check thread safety in concurrent code (see [concurrency.md](references/concurrency.md))
- Verify error handling completeness
- Validate data models (see [data-validation.md](references/data-validation.md))
- Check for resource leaks

### 5. Style & Maintainability
- PEP 8 compliance (naming, line length, imports)
- Type hint completeness (see [type-hints.md](references/type-hints.md))
- Docstring presence and quality
- Code organization

## Core Knowledge Areas

### Magic Methods Quick Reference

Common dunder methods by category:

**Object Lifecycle**: `__init__`, `__new__`, `__del__`, `__repr__`, `__str__`

**Comparison**: `__eq__`, `__ne__`, `__lt__`, `__le__`, `__gt__`, `__ge__`, `__hash__`

**Container**: `__len__`, `__getitem__`, `__setitem__`, `__delitem__`, `__contains__`, `__iter__`

**Callable**: `__call__`, `__get__`, `__set__`, `__delete__`

**Context Manager**: `__enter__`, `__exit__`

**Arithmetic**: `__add__`, `__sub__`, `__mul__`, `__truediv__`, `__floordiv__`, `__mod__`, `__pow__`

**Bitwise**: `__and__`, `__or__`, `__xor__`, `__invert__`, `__lshift__`, `__rshift__`

**Type Conversion**: `__bool__`, `__int__`, `__float__`, `__str__`, `__bytes__`

**Attribute Access**: `__getattr__`, `__setattr__`, `__delattr__`, `__getattribute__`

For detailed magic method patterns, see [magic-methods.md](references/magic-methods.md).

### Pythonic Patterns

**EAFP vs LBYL**:
```python
# LBYL (Look Before You Leap) - less Pythonic
if key in dictionary:
    value = dictionary[key]
else:
    handle_missing()

# EAFP (Easier to Ask for Forgiveness) - more Pythonic
try:
    value = dictionary[key]
except KeyError:
    handle_missing()
```

**Context Managers**:
```python
# Always use context managers for resources
with open('file.txt') as f:
    content = f.read()

# Custom context manager
from contextlib import contextmanager

@contextmanager
def managed_resource():
    resource = acquire_resource()
    try:
        yield resource
    finally:
        release_resource(resource)
```

**Comprehensions**:
```python
# List comprehension with condition
result = [x * 2 for x in items if x > 0]

# Dict comprehension
mapping = {k: v.upper() for k, v in data.items()}

# Generator expression (memory efficient)
sum_x = sum(x * x for x in range(1000000))
```

**Walrus Operator (Python 3.8+)**:
```python
# Avoid repeated computation
if (n := len(items)) > 10:
    print(f"Too many items: {n}")

# In list comprehension
filtered = [y for x in data if (y := process(x)) is not None]
```

### Performance Quick Checks

**Common Bottlenecks**:
```python
# BAD: String concatenation in loop
result = ""
for s in strings:
    result += s  # O(n²) complexity

# GOOD: Use join
result = "".join(strings)  # O(n) complexity

# BAD: Repeated global lookup
for i in range(100000):
    math.sqrt(i)  # math lookup each iteration

# GOOD: Local variable
sqrt = math.sqrt
for i in range(100000):
    sqrt(i)

# BAD: List when you need set operations
if item in my_list:  # O(n) lookup
    ...

# GOOD: Use set for membership
if item in my_set:  # O(1) lookup
    ...
```

**Memory Optimization**:
```python
# Use __slots__ for many instances
class Point:
    __slots__ = ['x', 'y']
    def __init__(self, x, y):
        self.x = x
        self.y = y

# Use generators for large sequences
def read_large_file(path):
    with open(path) as f:
        for line in f:
            yield line.strip()

# Use weakref for caches to allow GC
import weakref
cache = weakref.WeakValueDictionary()
```

### Thread Safety Patterns

**Lock Patterns**:
```python
import threading

class Counter:
    def __init__(self):
        self._value = 0
        self._lock = threading.Lock()
    
    def increment(self):
        with self._lock:
            self._value += 1
            return self._value
    
    @property
    def value(self):
        with self._lock:
            return self._value

# RLock for reentrant locks
class ReentrantExample:
    def __init__(self):
        self._lock = threading.RLock()
    
    def outer(self):
        with self._lock:
            self.inner()  # Would deadlock with Lock
    
    def inner(self):
        with self._lock:  # Works with RLock
            pass
```

**Thread-Safe Queue**:
```python
from queue import Queue
import threading

def worker(q):
    while True:
        item = q.get()
        if item is None:
            break
        process(item)
        q.task_done()

q = Queue()
threads = [threading.Thread(target=worker, args=(q,)) for _ in range(4)]
for t in threads:
    t.start()

for item in work_items:
    q.put(item)

q.join()  # Wait for all items
```

For detailed concurrency patterns, see [concurrency.md](references/concurrency.md).

### Data Validation Patterns

**Pydantic Models**:
```python
from pydantic import BaseModel, Field, validator, field_validator
from typing import Optional
from datetime import datetime

class User(BaseModel):
    id: int
    name: str = Field(..., min_length=1, max_length=100)
    email: str = Field(..., pattern=r'^[\w\.-]+@[\w\.-]+\.\w+$')
    created_at: datetime = Field(default_factory=datetime.now)
    is_active: bool = True
    
    @field_validator('name')
    @classmethod
    def name_must_be_capitalized(cls, v):
        if v and v[0].islower():
            v = v.capitalize()
        return v

# Usage
user = User(id=1, name="alice", email="alice@example.com")
print(user.model_dump_json())
```

**Dataclasses with Validation**:
```python
from dataclasses import dataclass, field
from typing import List

@dataclass
class Config:
    host: str = "localhost"
    port: int = field(default=8080)
    debug: bool = False
    allowed_hosts: List[str] = field(default_factory=list)
    
    def __post_init__(self):
        if self.port < 1 or self.port > 65535:
            raise ValueError(f"Invalid port: {self.port}")
```

For detailed validation patterns, see [data-validation.md](references/data-validation.md).

### Type Hints Best Practices

**Common Patterns**:
```python
from typing import (
    List, Dict, Set, Tuple, Optional, Union,
    Callable, TypeVar, Generic, Protocol,
    Literal, Final, TypedDict
)

# Optional and Union
def process(data: Optional[str] = None) -> Union[str, int]:
    ...

# Callable
Handler = Callable[[str, int], bool]

# TypeVar and Generic
T = TypeVar('T')

class Stack(Generic[T]):
    def __init__(self) -> None:
        self._items: List[T] = []
    
    def push(self, item: T) -> None:
        self._items.append(item)
    
    def pop(self) -> T:
        return self._items.pop()

# Protocol for duck typing
class Drawable(Protocol):
    def draw(self) -> None: ...

def render(obj: Drawable) -> None:
    obj.draw()

# TypedDict for structured dicts
class UserDict(TypedDict):
    id: int
    name: str
    email: str
```

For detailed type hint patterns, see [type-hints.md](references/type-hints.md).

## Code Review Output Format

When providing code review, use this structured format:

```markdown
## Analysis Summary
[Brief overall assessment: 1-2 sentences]

## Critical Issues 🔴
[Issues that could cause bugs, security problems, or data corruption]

## Performance Concerns 🟡
[Potential bottlenecks, memory issues, scalability concerns]

## Style & Best Practices 🟢
[PEP 8, Pythonic patterns, maintainability, type hints]

## Recommendations
[Prioritized list of changes with code examples]
1. [Most important change]
2. [Second most important]
...
```

## Scripts

### profile_decorator.py
A decorator for easy function profiling:
```bash
python scripts/profile_decorator.py --function my_func --args "arg1,arg2"
```

### check_imports.py
Detect potential circular imports in a module:
```bash
python scripts/check_imports.py --path ./my_package
```

## References

- [magic-methods.md](references/magic-methods.md) - Comprehensive magic method guide
- [performance-patterns.md](references/performance-patterns.md) - Optimization techniques
- [concurrency.md](references/concurrency.md) - Thread safety and async patterns
- [type-hints.md](references/type-hints.md) - Type system best practices
- [data-validation.md](references/data-validation.md) - Pydantic and validation patterns
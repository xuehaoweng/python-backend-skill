# Python Magic Methods Reference

## Table of Contents
1. [Object Lifecycle](#object-lifecycle)
2. [Representation](#representation)
3. [Comparison](#comparison)
4. [Container & Sequence](#container--sequence)
5. [Callable](#callable)
6. [Context Managers](#context-managers)
7. [Attribute Access](#attribute-access)
8. [Descriptors](#descriptors)
9. [Arithmetic Operations](#arithmetic-operations)
10. [Type Conversion](#type-conversion)
11. [Iteration](#iteration)

---

## Object Lifecycle

### `__new__(cls, *args, **kwargs)`
- Called **before** `__init__`
- Responsible for **creating** the instance
- Must return a new instance (or existing one for singletons)
- Use for immutable types, singletons, or custom instance creation

```python
class Singleton:
    _instance = None
    
    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

class ImmutableList:
    def __new__(cls, items):
        instance = super().__new__(cls)
        instance._items = tuple(items)  # Immutable
        return instance
```

### `__init__(self, *args, **kwargs)`
- Called **after** `__new__`
- Responsible for **initializing** the instance
- Must return `None`

```python
class Person:
    def __init__(self, name: str, age: int):
        self.name = name
        self.age = age
```

### `__del__(self)`
- Called when object is about to be destroyed
- **Not reliable** for cleanup (use context managers instead)
- Avoid defining unless absolutely necessary

```python
class Resource:
    def __del__(self):
        # Warning: This might not be called!
        # Use context manager instead
        print("Resource being destroyed")
```

---

## Representation

### `__repr__(self)`
- Official string representation
- Goal: `eval(repr(obj)) == obj` (when possible)
- Used for debugging, logging

```python
class Point:
    def __init__(self, x, y):
        self.x = x
        self.y = y
    
    def __repr__(self):
        return f"Point({self.x!r}, {self.y!r})"

p = Point(1, 2)
repr(p)  # "Point(1, 2)"
```

### `__str__(self)`
- Informal, readable string representation
- Used by `print()`, `str()`
- Falls back to `__repr__` if not defined

```python
class User:
    def __init__(self, name, email):
        self.name = name
        self.email = email
    
    def __str__(self):
        return f"{self.name} <{self.email}>"
    
    def __repr__(self):
        return f"User({self.name!r}, {self.email!r})"
```

### `__format__(self, format_spec)`
- Called by `format()` and f-strings
- Custom formatting behavior

```python
class Money:
    def __init__(self, amount, currency="USD"):
        self.amount = amount
        self.currency = currency
    
    def __format__(self, format_spec):
        if format_spec == 's':
            return f"{self.amount:.2f} {self.currency}"
        return f"{self.amount:{format_spec}}"

money = Money(1234.56)
f"{money:s}"  # "1234.56 USD"
```

---

## Comparison

### `__eq__`, `__ne__`, `__lt__`, `__le__`, `__gt__`, `__ge__`

```python
from functools import total_ordering

@total_ordering
class Version:
    def __init__(self, major, minor, patch):
        self.major = major
        self.minor = minor
        self.patch = patch
    
    def __eq__(self, other):
        if not isinstance(other, Version):
            return NotImplemented
        return (self.major, self.minor, self.patch) == \
               (other.major, other.minor, other.patch)
    
    def __lt__(self, other):
        if not isinstance(other, Version):
            return NotImplemented
        return (self.major, self.minor, self.patch) < \
               (other.major, other.minor, other.patch)

# @total_ordering provides __le__`, `__gt__`, `__ge__` from __eq__ and __lt__
```

### `__hash__(self)`
- Required for use as dict key or in sets
- Must be consistent with `__eq__`
- If `__eq__` is defined, `__hash__` is implicitly set to `None`

```python
class Person:
    def __init__(self, name, id_number):
        self.name = name
        self.id_number = id_number
    
    def __eq__(self, other):
        if not isinstance(other, Person):
            return NotImplemented
        return self.id_number == other.id_number
    
    def __hash__(self):
        return hash(self.id_number)

# Now Person can be used in sets and as dict keys
people = {Person("Alice", 1), Person("Bob", 2)}
```

---

## Container & Sequence

### `__len__(self)`
- Called by `len()`
- Should return non-negative integer

### `__getitem__(self, key)`
- Called for indexing: `obj[key]`
- Supports slicing if you handle slice objects
- Enables iteration if no `__iter__`

### `__setitem__(self, key, value)`
- Called for assignment: `obj[key] = value`

### `__delitem__(self, key)`
- Called for deletion: `del obj[key]`

### `__contains__(self, item)`
- Called by `in` operator
- If not defined, iterates through `__iter__` or `__getitem__`

```python
class SortedList:
    def __init__(self, items=None):
        self._items = sorted(items or [])
    
    def __len__(self):
        return len(self._items)
    
    def __getitem__(self, index):
        if isinstance(index, slice):
            return SortedList(self._items[index])
        return self._items[index]
    
    def __setitem__(self, index, value):
        self._items[index] = value
        self._items.sort()  # Maintain sorted order
    
    def __contains__(self, item):
        # Binary search for efficiency
        import bisect
        i = bisect.bisect_left(self._items, item)
        return i < len(self._items) and self._items[i] == item
    
    def __repr__(self):
        return f"SortedList({self._items!r})"
```

---

## Callable

### `__call__(self, *args, **kwargs)`
- Makes instances callable like functions
- Use for functors, decorators, strategy pattern

```python
class Multiplier:
    def __init__(self, factor):
        self.factor = factor
    
    def __call__(self, x):
        return x * self.factor

double = Multiplier(2)
double(5)  # 10
triple = Multiplier(3)
triple(5)  # 15

# As decorator
class Cache:
    def __init__(self, func):
        self.func = func
        self._cache = {}
    
    def __call__(self, *args):
        if args not in self._cache:
            self._cache[args] = self.func(*args)
        return self._cache[args]

@Cache
def fibonacci(n):
    if n < 2:
        return n
    return fibonacci(n-1) + fibonacci(n-2)
```

---

## Context Managers

### `__enter__(self)`
- Called when entering `with` block
- Returns the context value (usually `self`)

### `__exit__(self, exc_type, exc_val, exc_tb)`
- Called when exiting `with` block
- Receives exception info if exception occurred
- Return `True` to suppress the exception

```python
class Timer:
    def __enter__(self):
        import time
        self.start = time.perf_counter()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        import time
        self.end = time.perf_counter()
        self.elapsed = self.end - self.start
        print(f"Elapsed: {self.elapsed:.4f}s")
        return False  # Don't suppress exceptions

with Timer() as t:
    # do work
    pass

# Alternative using contextlib
from contextlib import contextmanager

@contextmanager
def timer():
    import time
    start = time.perf_counter()
    try:
        yield
    finally:
        end = time.perf_counter()
        print(f"Elapsed: {end - start:.4f}s")
```

---

## Attribute Access

### `__getattr__(self, name)`
- Called when attribute is **not found** normally
- Use for dynamic attributes, proxies

### `__getattribute__(self, name)`
- Called for **every** attribute access
- Be careful to avoid infinite recursion
- Use `super().__getattribute__(name)` to get actual value

### `__setattr__(self, name, value)`
- Called for **every** attribute assignment
- Must use `super().__setattr__(name, value)` or `object.__setattr__`

### `__delattr__(self, name)`
- Called when deleting attribute: `del obj.attr`

```python
class LazyLoader:
    def __init__(self):
        self._data = {}
    
    def __getattr__(self, name):
        if name.startswith('_'):
            raise AttributeError(name)
        if name not in self._data:
            self._data[name] = self._load(name)
        return self._data[name]
    
    def _load(self, name):
        print(f"Loading {name}...")
        return f"value_{name}"

obj = LazyLoader()
obj.foo  # Prints "Loading foo...", returns "value_foo"
obj.foo  # Returns cached value, no print

# Validated attributes
class Validated:
    def __setattr__(self, name, value):
        if name == 'age' and not isinstance(value, int):
            raise TypeError("age must be int")
        if name == 'age' and value < 0:
            raise ValueError("age must be non-negative")
        super().__setattr__(name, value)
```

---

## Descriptors

### `__get__(self, instance, owner)`
- Called when attribute is accessed
- `instance` is the object (None for class access)
- `owner` is the class

### `__set__(self, instance, value)`
- Called when attribute is assigned

### `__delete__(self, instance)`
- Called when attribute is deleted

```python
class ValidatedAttribute:
    def __init__(self, name, validator=None):
        self.name = name
        self.validator = validator
    
    def __set_name__(self, owner, name):
        self.name = name
    
    def __get__(self, instance, owner):
        if instance is None:
            return self
        return instance.__dict__.get(self.name)
    
    def __set__(self, instance, value):
        if self.validator and not self.validator(value):
            raise ValueError(f"Invalid value for {self.name}: {value}")
        instance.__dict__[self.name] = value

class Person:
    age = ValidatedAttribute(validator=lambda x: x >= 0)
    name = ValidatedAttribute(validator=lambda x: len(x) > 0)
    
    def __init__(self, name, age):
        self.name = name
        self.age = age

p = Person("Alice", 30)
p.age = -1  # Raises ValueError
```

---

## Arithmetic Operations

### Left-side operations
- `__add__` (`+`), `__sub__` (`-`), `__mul__` (`*`)
- `__truediv__` (`/`), `__floordiv__` (`//`), `__mod__` (`%`)
- `__pow__` (`**`), `__matmul__` (`@`)

### Right-side operations
- `__radd__`, `__rsub__`, `__rmul__`, etc.
- Called when left operand doesn't support the operation

### In-place operations
- `__iadd__` (`+=`), `__isub__` (`-=`), etc.
- Should modify `self` and return it for efficiency

```python
class Vector:
    def __init__(self, x, y):
        self.x = x
        self.y = y
    
    def __add__(self, other):
        if not isinstance(other, Vector):
            return NotImplemented
        return Vector(self.x + other.x, self.y + other.y)
    
    def __radd__(self, other):
        return self.__add__(other)
    
    def __iadd__(self, other):
        if not isinstance(other, Vector):
            return NotImplemented
        self.x += other.x
        self.y += other.y
        return self
    
    def __mul__(self, scalar):
        if not isinstance(scalar, (int, float)):
            return NotImplemented
        return Vector(self.x * scalar, self.y * scalar)
    
    def __rmul__(self, scalar):
        return self.__mul__(scalar)
    
    def __repr__(self):
        return f"Vector({self.x}, {self.y})"

v1 = Vector(1, 2)
v2 = Vector(3, 4)
v1 + v2  # Vector(4, 6)
v1 * 2   # Vector(2, 4)
2 * v1   # Vector(2, 4) - uses __rmul__
```

---

## Type Conversion

### `__bool__(self)`
- Called by `bool()`, `if`, `while`
- Should return `True` or `False`

### `__int__(self)`, `__float__(self)`, `__complex__(self)`
- Numeric conversion

### `__str__(self)`, `__bytes__(self)`
- String/bytes conversion

### `__index__(self)`
- Called when used as slice index
- Must return integer

```python
class Angle:
    def __init__(self, degrees):
        self.degrees = degrees
    
    def __bool__(self):
        return self.degrees % 360 != 0
    
    def __int__(self):
        return int(self.degrees)
    
    def __float__(self):
        return float(self.degrees)
    
    def __index__(self):
        # Allow use in slicing
        return int(self.degrees) % 360

a = Angle(90)
if a:  # True (90 != 0)
    print(int(a))  # 90
```

---

## Iteration

### `__iter__(self)`
- Should return an iterator
- Called by `iter()` and `for` loops

### `__next__(self)`
- Called on the iterator
- Should return next value or raise `StopIteration`

```python
# Iterator pattern
class Countdown:
    def __init__(self, start):
        self.start = start
    
    def __iter__(self):
        return CountdownIterator(self.start)

class CountdownIterator:
    def __init__(self, start):
        self.current = start
    
    def __iter__(self):
        return self
    
    def __next__(self):
        if self.current <= 0:
            raise StopIteration
        self.current -= 1
        return self.current + 1

# Simpler: generator
def countdown(start):
    current = start
    while current > 0:
        yield current
        current -= 1

# Reversed iteration
class Reversable:
    def __init__(self, items):
        self.items = items
    
    def __iter__(self):
        return iter(self.items)
    
    def __reversed__(self):
        return reversed(self.items)
```

---

## Quick Reference Table

| Method | Called By | Purpose |
|--------|-----------|---------|
| `__new__` | Constructor | Create instance |
| `__init__` | Constructor | Initialize instance |
| `__repr__` | `repr()` | Official representation |
| `__str__` | `str()`, `print()` | String representation |
| `__len__` | `len()` | Length |
| `__getitem__` | `obj[key]` | Indexing |
| `__setitem__` | `obj[key] = value` | Assignment |
| `__delitem__` | `del obj[key]` | Deletion |
| `__contains__` | `item in obj` | Membership |
| `__iter__` | `iter()`, `for` | Iteration |
| `__next__` | `next()` | Next item |
| `__call__` | `obj()` | Callable |
| `__enter__` | `with` statement | Enter context |
| `__exit__` | `with` statement | Exit context |
| `__getattr__` | `obj.attr` (missing) | Fallback attribute |
| `__getattribute__` | `obj.attr` (all) | All attributes |
| `__setattr__` | `obj.attr = value` | Set attribute |
| `__delattr__` | `del obj.attr` | Delete attribute |
| `__eq__` | `==` | Equality |
| `__lt__` | `<` | Less than |
| `__hash__` | `hash()` | Hash value |
| `__bool__` | `bool()`, `if` | Truthiness |
| `__add__`, `__radd__` | `+` | Addition |
| `__mul__`, `__rmul__` | `*` | Multiplication |
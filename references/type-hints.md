# Python Type Hints Reference

## Table of Contents
1. [Basic Types](#basic-types)
2. [Container Types](#container-types)
3. [Optional and Union](#optional-and-union)
4. [Callable Types](#callable-types)
5. [TypeVar and Generic](#typevar-and-generic)
6. [Protocol and Structural Typing](#protocol-and-structural-typing)
7. [Literal and Final](#literal-and-final)
8. [TypedDict](#typeddict)
9. [Advanced Patterns](#advanced-patterns)
10. [Mypy Configuration](#mypy-configuration)

---

## Basic Types

### Primitive Types

```python
from typing import Any, NoReturn

def example(
    a: int,
    b: float,
    c: str,
    d: bytes,
    e: bool,
) -> None:
    pass

# Any type (avoid when possible)
def unsafe(x: Any) -> Any:
    return x

# NoReturn for functions that never return
def raise_error(msg: str) -> NoReturn:
    raise ValueError(msg)
```

### Variable Annotations

```python
# Type annotations for variables
count: int = 0
name: str = "Alice"
ratio: float = 3.14
active: bool = True

# Class attributes
class Entity:
    id: int
    name: str
    
    def __init__(self, id: int, name: str) -> None:
        self.id = id
        self.name = name

# Without default (just annotation, no runtime effect)
x: int  # Declared but not assigned
```

---

## Container Types

### Lists, Sets, Dicts

```python
from typing import List, Set, Dict, Tuple, FrozenSet

# Python 3.9+: Built-in generics
def modern():
    numbers: list[int] = [1, 2, 3]
    names: set[str] = {"Alice", "Bob"}
    scores: dict[str, int] = {"Alice": 90, "Bob": 85}
    
# Python 3.8 and earlier: typing module
def legacy():
    numbers: List[int] = [1, 2, 3]
    names: Set[str] = {"Alice", "Bob"}
    scores: Dict[str, int] = {"Alice": 90}

# Tuples
point: tuple[int, int] = (1, 2)
point_3d: tuple[int, int, int] = (1, 2, 3)

# Variable-length homogeneous tuple
values: tuple[int, ...] = (1, 2, 3, 4)

# Named tuple
from typing import NamedTuple

class Point(NamedTuple):
    x: int
    y: int

p = Point(1, 2)
print(p.x, p.y)
```

### Collections.abc

```python
from collections.abc import (
    Iterable, Iterator, Sequence,
    Mapping, MutableMapping,
    Set as AbstractSet, MutableSet,
    Collection, Reversible
)

# More abstract interfaces
def process_items(items: Iterable[int]) -> list[int]:
    return [x * 2 for x in items]

def process_sequence(seq: Sequence[int]) -> int:
    return seq[0] + seq[-1]  # Supports indexing

def process_mapping(m: Mapping[str, int]) -> int:
    return m.get("key", 0)
```

---

## Optional and Union

### Optional

```python
from typing import Optional

# Optional[X] is Union[X, None]
def find_user(id: int) -> Optional[str]:
    if id > 0:
        return "User"
    return None

# Python 3.10+ union syntax
def modern_find_user(id: int) -> str | None:
    if id > 0:
        return "User"
    return None
```

### Union

```python
from typing import Union

def process(value: Union[int, str, float]) -> str:
    if isinstance(value, int):
        return f"int: {value}"
    elif isinstance(value, str):
        return f"str: {value}"
    else:
        return f"float: {value}"

# Python 3.10+ syntax
def modern_process(value: int | str | float) -> str:
    match value:
        case int():
            return f"int: {value}"
        case str():
            return f"str: {value}"
        case float():
            return f"float: {value}"
        case _:
            return "unknown"
```

### None-aware Patterns

```python
from typing import Optional

def safe_divide(a: float, b: float) -> Optional[float]:
    if b == 0:
        return None
    return a / b

# Usage with None check
result = safe_divide(10, 2)
if result is not None:
    print(result * 2)

# Or use default
value = safe_divide(10, 0) or 0
```

---

## Callable Types

### Basic Callable

```python
from typing import Callable

def apply(func: Callable[[int], int], value: int) -> int:
    return func(value)

# Callable with no args
Callback = Callable[[], None]

# Callable with args and return type
Handler = Callable[[str, int], bool]

# Usage
def square(x: int) -> int:
    return x * x

result = apply(square, 5)  # 25
```

### Callable with Varargs

```python
from typing import Callable, ParamSpec, TypeVar

P = ParamSpec('P')
R = TypeVar('R')

def decorate(func: Callable[P, R]) -> Callable[P, R]:
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        print(f"Calling {func.__name__}")
        return func(*args, **kwargs)
    return wrapper

@decorate
def example(a: int, b: str) -> bool:
    return True
```

---

## TypeVar and Generic

### TypeVar

```python
from typing import TypeVar, Generic

T = TypeVar('T')
K = TypeVar('K')
V = TypeVar('V')

# Generic function
def first(items: list[T]) -> T:
    return items[0]

# Bounded TypeVar
Numeric = TypeVar('Numeric', int, float)

def add(a: Numeric, b: Numeric) -> Numeric:
    return a + b

# TypeVar with bound
class Animal: ...
class Dog(Animal): ...

AnimalType = TypeVar('AnimalType', bound=Animal)

def process(animal: AnimalType) -> AnimalType:
    return animal
```

### Generic Classes

```python
from typing import TypeVar, Generic

T = TypeVar('T')

class Stack(Generic[T]):
    def __init__(self) -> None:
        self._items: list[T] = []
    
    def push(self, item: T) -> None:
        self._items.append(item)
    
    def pop(self) -> T:
        return self._items.pop()
    
    def __len__(self) -> int:
        return len(self._items)

# Usage
int_stack: Stack[int] = Stack()
int_stack.push(1)
int_stack.push("string")  # Type error!

str_stack: Stack[str] = Stack()
str_stack.push("hello")
```

### Generic Methods

```python
from typing import TypeVar, Self

T = TypeVar('T')

class Container(Generic[T]):
    def __init__(self, value: T) -> None:
        self.value = value
    
    def map(self, func: Callable[[T], U]) -> 'Container[U]':
        return Container(func(self.value))
    
    def __repr__(self) -> str:
        return f"Container({self.value!r})"

# Python 3.11+: Self type
class Builder:
    def set_name(self, name: str) -> Self:
        self.name = name
        return self
```

---

## Protocol and Structural Typing

### Defining Protocols

```python
from typing import Protocol, runtime_checkable

class Drawable(Protocol):
    def draw(self) -> None: ...

class Soundable(Protocol):
    def make_sound(self) -> str: ...

# Multiple protocols
class Animal(Drawable, Soundable, Protocol):
    name: str

# Implementation (implicit - no inheritance needed)
class Cat:
    name = "Cat"
    
    def draw(self) -> None:
        print("Drawing cat")
    
    def make_sound(self) -> str:
        return "Meow"

# Works because Cat has the required methods
def render(obj: Drawable) -> None:
    obj.draw()

render(Cat())  # OK
```

### Runtime-checkable Protocols

```python
from typing import Protocol, runtime_checkable

@runtime_checkable
class Sized(Protocol):
    def __len__(self) -> int: ...

# Can use isinstance
assert isinstance([1, 2, 3], Sized)
assert isinstance("hello", Sized)
```

### Callable Protocol

```python
from typing import Protocol

class Comparator(Protocol):
    def __call__(self, a: int, b: int) -> int: ...

def sort_with(comparator: Comparator) -> None:
    # comparator is callable with (int, int) -> int
    pass

def compare(a: int, b: int) -> int:
    return a - b

sort_with(compare)  # OK
```

---

## Literal and Final

### Literal Types

```python
from typing import Literal, overload

def set_mode(mode: Literal["read", "write", "append"]) -> None:
    match mode:
        case "read":
            print("Reading...")
        case "write":
            print("Writing...")
        case "append":
            print("Appending...")

set_mode("read")     # OK
set_mode("invalid")  # Type error!

# Numeric literals
Port = Literal[80, 443, 8080]

def connect(port: Port) -> None:
    pass

connect(80)    # OK
connect(8080)  # OK
connect(3000)  # Type error!
```

### Final

```python
from typing import Final, final

# Final variables (constants)
MAX_SIZE: Final[int] = 100
API_KEY: Final[str] = "secret"

MAX_SIZE = 200  # Type error!

# Final classes (cannot be subclassed)
@final
class Constants:
    PI: Final[float] = 3.14159
    E: Final[float] = 2.71828

# Final methods (cannot be overridden)
class Base:
    @final
    def cannot_override(self) -> None:
        pass

class Derived(Base):
    def cannot_override(self) -> None:  # Type error!
        pass
```

---

## TypedDict

### Basic TypedDict

```python
from typing import TypedDict, Required, NotRequired

class Person(TypedDict):
    name: str
    age: int
    email: str

# Usage
person: Person = {
    "name": "Alice",
    "age": 30,
    "email": "alice@example.com"
}

# Access with type checking
name: str = person["name"]
age: int = person["age"]
```

### Optional Keys

```python
from typing import TypedDict, Required, NotRequired

class User(TypedDict, total=False):
    # All keys optional
    name: str
    email: str

class Config(TypedDict):
    # Mix required and optional
    host: Required[str]
    port: Required[int]
    debug: NotRequired[bool]
    timeout: NotRequired[float]

# Alternative: inheritance
class PersonOptional(TypedDict, total=False):
    nickname: str
    bio: str

class PersonFull(Person, PersonOptional):
    # name and email required, nickname and bio optional
    name: str
    email: str
```

### Read-only TypedDict

```python
from typing import ReadOnly, TypedDict

class ImmutableConfig(TypedDict, ReadOnly=True):
    # All keys read-only
    host: str
    port: int

# Python 3.13+: @readonly decorator
```

---

## Advanced Patterns

### Type Guards

```python
from typing import TypeGuard, TypeIs

def is_string_list(values: list[object]) -> TypeGuard[list[str]]:
    return all(isinstance(v, str) for v in values)

def process(values: list[object]) -> None:
    if is_string_list(values):
        # values is now list[str]
        for s in values:
            print(s.upper())

# Python 3.13+: TypeIs (more precise)
def is_positive(n: int) -> TypeIs[int]:
    return n > 0
```

### Overloads

```python
from typing import overload, Union

@overload
def process(value: int) -> str: ...
@overload
def process(value: str) -> int: ...
@overload
def process(value: list[int]) -> dict[int, str]: ...

def process(value: Union[int, str, list[int]]) -> Union[str, int, dict[int, str]]:
    if isinstance(value, int):
        return str(value)
    elif isinstance(value, str):
        return len(value)
    else:
        return {i: str(i) for i in value}

# Usage - type checker knows return type
a: str = process(42)        # str
b: int = process("hello")   # int
c: dict = process([1, 2])   # dict[int, str]
```

### Unpack

```python
from typing import Unpack

class Point(TypedDict):
    x: int
    y: int

def plot(**kwargs: Unpack[Point]) -> None:
    print(f"Plotting at ({kwargs['x']}, {kwargs['y']})")

plot(x=10, y=20)  # OK
plot(x=10)        # Type error - missing y
```

---

## Mypy Configuration

### pyproject.toml

```toml
[tool.mypy]
python_version = "3.11"
warn_return_any = true
warn_unused_configs = true
disallow_untyped_defs = true
disallow_incomplete_defs = true
check_untyped_defs = true
strict_optional = true
warn_redundant_casts = true
warn_unused_ignores = true
show_error_codes = true

[[tool.mypy.overrides]]
module = "third_party.*"
ignore_missing_imports = true
```

### Common Mypy Errors

```python
# Error: Incompatible types
def add(a: int, b: int) -> int:
    return a + b

add(1, "2")  # Error!

# Fix with cast
from typing import cast
result = add(1, cast(int, float_value))

# Ignore specific line
result = some_untyped_function()  # type: ignore

# Assert type
from typing import assert_type
assert_type(42, int)
```

### Strict Mode

```python
# In strict mode, all functions must have type annotations

# Bad (strict mode error)
def process(data):
    return data.upper()

# Good
def process(data: str) -> str:
    return data.upper()

# All parameters and return types required
class Service:
    def __init__(self, config: dict[str, str]) -> None:
        self.config = config
    
    def get(self, key: str) -> str | None:
        return self.config.get(key)
```

---

## Quick Reference

| Type | Syntax | Use Case |
|------|--------|----------|
| Optional | `Optional[T]` or `T \| None` | May be None |
| Union | `Union[A, B]` or `A \| B` | Multiple types |
| List | `list[T]` or `List[T]` | List of items |
| Dict | `dict[K, V]` or `Dict[K, V]` | Key-value mapping |
| Callable | `Callable[[Args], Return]` | Function type |
| TypeVar | `TypeVar('T')` | Generic type |
| Protocol | `class P(Protocol)` | Structural typing |
| Literal | `Literal["a", "b"]` | Exact values |
| Final | `Final[T]` | Constant |
| TypedDict | `class TD(TypedDict)` | Structured dict |
# Python Performance Patterns

## Table of Contents
1. [Profiling Tools](#profiling-tools)
2. [Common Bottlenecks](#common-bottlenecks)
3. [Data Structure Selection](#data-structure-selection)
4. [Memory Optimization](#memory-optimization)
5. [Loop Optimization](#loop-optimization)
6. [String Operations](#string-operations)
7. [Function Call Overhead](#function-call-overhead)
8. [Caching Strategies](#caching-strategies)
9. [I/O Performance](#io-performance)
10. [NumPy/Pandas Optimization](#numpypandas-optimization)

---

## Profiling Tools

### cProfile (Built-in)

```python
import cProfile
import pstats

# Profile a function
cProfile.run('my_function()', 'profile_stats')

# View results
stats = pstats.Stats('profile_stats')
stats.sort_stats('cumulative')
stats.print_stats(20)

# Profile specific code block
profiler = cProfile.Profile()
profiler.enable()
# ... code to profile ...
profiler.disable()
profiler.print_stats(sort='cumulative')
```

### line_profiler (Line-by-line)

```python
# Install: pip install line_profiler

from line_profiler import LineProfiler

def slow_function():
    total = 0
    for i in range(1000000):
        total += i
    return total

lp = LineProfiler()
lp_wrapper = lp(slow_function)
lp_wrapper()
lp.print_stats()

# Or use decorator
@lp
def another_function():
    pass
```

### memory_profiler

```python
# Install: pip install memory_profiler

from memory_profiler import profile

@profile
def my_function():
    a = [1] * (10 ** 6)  # 8 MB
    b = [2] * (2 * 10 ** 7)  # 160 MB
    del b  # Freed
    return a

my_function()
```

### py-spy (External, no code changes)

```bash
# Install: pip install py-spy

# Profile running process
py-spy record --pid 12345 --output profile.svg

# Top-like view
py-spy top --pid 12345

# Profile script
py-spy record -- python my_script.py
```

---

## Common Bottlenecks

### 1. Global Lookups

```python
# BAD: Global lookup every iteration
import math

def compute_bad(values):
    result = []
    for v in values:
        result.append(math.sqrt(v) * math.pi)
    return result

# GOOD: Local variable (faster)
def compute_good(values):
    sqrt = math.sqrt
    pi = math.pi
    result = []
    for v in values:
        result.append(sqrt(v) * pi)
    return result

# BEST: List comprehension
def compute_best(values):
    sqrt = math.sqrt
    pi = math.pi
    return [sqrt(v) * pi for v in values]
```

### 2. Attribute Access

```python
# BAD: Repeated attribute access
class Processor:
    def process(self, items):
        result = []
        for item in items:
            result.append(item.value * self.multiplier + self.offset)
        return result

# GOOD: Cache attributes
class Processor:
    def process(self, items):
        mult = self.multiplier
        offset = self.offset
        result = []
        append = result.append
        for item in items:
            append(item.value * mult + offset)
        return result
```

### 3. Dictionary `.get()` vs `in` + access

```python
# Slower: Two lookups
if key in my_dict:
    value = my_dict[key]
else:
    value = default

# Faster: One lookup
value = my_dict.get(key, default)

# When default is expensive to compute
value = my_dict.get(key)
if value is None:
    value = expensive_default()
```

---

## Data Structure Selection

### Time Complexity Comparison

| Operation | List | Set | Dict | Tuple |
|-----------|------|-----|------|-------|
| `x in s` | O(n) | O(1) | O(1) | O(n) |
| `s[i]` | O(1) | N/A | O(1) | O(1) |
| `s.append(x)` | O(1) | O(1) | N/A | N/A |
| `del s[i]` | O(n) | O(1) | O(1) | N/A |
| `len(s)` | O(1) | O(1) | O(1) | O(1) |

### When to Use Each

```python
# Use LIST when:
# - Order matters
# - Need indexing
# - Frequent append/pop at end
# - Small collections, membership testing is rare

# Use TUPLE when:
# - Immutable sequence needed
# - Dictionary keys
# - Return multiple values
# - Slightly faster than list for iteration

# Use SET when:
# - Fast membership testing (O(1))
# - Eliminate duplicates
# - Set operations (union, intersection)

# Use DICT when:
# - Key-value mapping
# - Fast lookups by key
# - Sparse data structures

# Use DEQUE when:
# - Append/pop at both ends
# - Queue/stack operations
from collections import deque
queue = deque()
queue.append(1)    # O(1) right append
queue.appendleft(0)  # O(1) left append
queue.pop()        # O(1) right pop
queue.popleft()    # O(1) left pop
```

### Example: Membership Testing

```python
# BAD: O(n) membership check
valid_ids = [1, 2, 3, 4, 5, ...]  # 10000 items
if user_id in valid_ids:  # Linear search
    pass

# GOOD: O(1) membership check
valid_ids = {1, 2, 3, 4, 5, ...}  # Convert to set
if user_id in valid_ids:  # Hash lookup
    pass

# Speedup: ~1000x for 10000 items
```

---

## Memory Optimization

### `__slots__`

```python
# Without __slots__: ~150+ bytes per instance
class Point:
    def __init__(self, x, y):
        self.x = x
        self.y = y

# With __slots__: ~48 bytes per instance
class PointOptimized:
    __slots__ = ['x', 'y']
    
    def __init__(self, x, y):
        self.x = x
        self.y = y

# Memory savings: ~3x for millions of instances
points = [PointOptimized(i, i) for i in range(1000000)]
```

### Generators vs Lists

```python
# BAD: Loads entire file into memory
def read_file_bad(path):
    with open(path) as f:
        return f.readlines()  # All lines in memory

# GOOD: Generator yields one line at a time
def read_file_good(path):
    with open(path) as f:
        for line in f:
            yield line.strip()

# Usage
for line in read_file_good('large_file.txt'):
    process(line)  # Only one line in memory

# Generator expression
sum_squares = sum(x * x for x in range(10000000))  # Memory efficient
# vs
sum_squares = sum([x * x for x in range(10000000)])  # Creates huge list
```

### Weakref for Caches

```python
import weakref

class ExpensiveObject:
    def __init__(self, key):
        self.key = key
        # Expensive computation...
    
    def __repr__(self):
        return f"ExpensiveObject({self.key})"

# WeakValueDictionary allows garbage collection
cache = weakref.WeakValueDictionary()

def get_object(key):
    if key not in cache:
        cache[key] = ExpensiveObject(key)
    return cache[key]

# Objects can be garbage collected when no other references exist
obj = get_object(1)
# Later, if obj goes out of scope, it can be GC'd
```

### Interning Strings

```python
import sys

# For strings that are repeated frequently
class Config:
    def __init__(self, status):
        # Intern common strings to save memory
        self.status = sys.intern(status) if status in ('active', 'inactive') else status

# Or use flyweight pattern
_status_pool = {}

def get_status(s):
    if s not in _status_pool:
        _status_pool[s] = s
    return _status_pool[s]
```

---

## Loop Optimization

### Move Calculations Outside Loops

```python
# BAD: Calculation inside loop
def process_items(items):
    result = []
    for item in items:
        threshold = calculate_threshold()  # Called every iteration
        if item > threshold:
            result.append(item)
    return result

# GOOD: Pre-calculate
def process_items(items):
    threshold = calculate_threshold()  # Called once
    return [item for item in items if item > threshold]
```

### Use Built-in Functions

```python
numbers = [1, 2, 3, 4, 5]

# BAD: Manual loop
total = 0
for n in numbers:
    total += n

# GOOD: Built-in
total = sum(numbers)

# BAD: Manual max
max_val = numbers[0]
for n in numbers:
    if n > max_val:
        max_val = n

# GOOD: Built-in
max_val = max(numbers)
```

### Avoid Repeated Function Calls

```python
# BAD: len() called every iteration
items = list(range(10000))
for i in range(len(items)):
    process(items[i])

# GOOD: Cache length
n = len(items)
for i in range(n):
    process(items[i])

# BEST: Iterate directly
for item in items:
    process(item)
```

### Enumerate for Index

```python
# BAD: Manual index tracking
i = 0
for item in items:
    process(i, item)
    i += 1

# GOOD: enumerate
for i, item in enumerate(items):
    process(i, item)

# With start value
for i, item in enumerate(items, start=1):
    print(f"{i}. {item}")
```

---

## String Operations

### String Concatenation

```python
# BAD: O(n²) - creates new string each time
result = ""
for s in strings:
    result += s

# GOOD: O(n) - join is optimized
result = "".join(strings)

# With separator
result = ", ".join(strings)

# Building complex strings
parts = []
for item in items:
    parts.append(f"{item.name}: {item.value}")
result = "\n".join(parts)
```

### f-strings vs format vs %

```python
# Fastest: f-strings (Python 3.6+)
name = "Alice"
age = 30
s = f"{name} is {age} years old"

# Slower: .format()
s = "{} is {} years old".format(name, age)

# Slowest: %
s = "%s is %d years old" % (name, age)

# f-strings with formatting
value = 1234.5678
print(f"{value:.2f}")      # "1234.57"
print(f"{value:,.2f}")     # "1,234.57"
print(f"{value:>10.2f}")   # "   1234.57"
```

### String Method Chaining

```python
# Efficient: Method chaining creates intermediate strings
text = "  Hello, World!  "
clean = text.strip().lower().replace(',', '')

# For multiple operations, consider regex
import re
pattern = re.compile(r'[^\w\s]')
clean = pattern.sub('', text.strip().lower())
```

---

## Function Call Overhead

### Inline Simple Operations

```python
# BAD: Function call for simple op
def is_positive(x):
    return x > 0

positives = [x for x in numbers if is_positive(x)]

# GOOD: Inline
positives = [x for x in numbers if x > 0]
```

### Use `functools.partial` for Partial Application

```python
from functools import partial

def power(base, exp):
    return base ** exp

# Create specialized functions
square = partial(power, exp=2)
cube = partial(power, exp=3)

[square(x) for x in range(10)]  # Faster than lambda
```

### Local Function References

```python
# BAD: Method lookup each iteration
class Processor:
    def process(self, items):
        result = []
        for item in items:
            result.append(self._transform(item))
        return result

# GOOD: Cache method reference
class Processor:
    def process(self, items):
        transform = self._transform
        result = []
        for item in items:
            result.append(transform(item))
        return result
```

---

## Caching Strategies

### `functools.lru_cache`

```python
from functools import lru_cache

@lru_cache(maxsize=128)
def fibonacci(n):
    if n < 2:
        return n
    return fibonacci(n-1) + fibonacci(n-2)

# First call: computes
fibonacci(100)  # Fast with caching

# Cache info
print(fibonacci.cache_info())  # CacheInfo(hits=..., misses=...)

# Clear cache
fibonacci.cache_clear()

# For expensive computations with same inputs
@lru_cache(maxsize=None)  # Unlimited cache
def expensive_computation(params):
    # ... heavy work ...
    return result
```

### `functools.cached_property`

```python
from functools import cached_property

class DataLoader:
    def __init__(self, path):
        self.path = path
    
    @cached_property
    def data(self):
        print("Loading data...")
        with open(self.path) as f:
            return f.read()

loader = DataLoader('data.txt')
# First access: loads
data = loader.data  # Prints "Loading data..."
# Subsequent accesses: cached
data2 = loader.data  # No print, returns cached
```

### Manual Caching

```python
from functools import wraps

def memoize(func):
    cache = {}
    
    @wraps(func)
    def wrapper(*args):
        if args not in cache:
            cache[args] = func(*args)
        return cache[args]
    
    wrapper.cache = cache
    return wrapper

@memoize
def compute(x, y):
    return x ** y
```

---

## I/O Performance

### Buffered Reading

```python
# BAD: Read entire file
with open('large_file.txt') as f:
    content = f.read()  # All in memory

# GOOD: Read in chunks
def read_in_chunks(file, chunk_size=8192):
    while True:
        chunk = file.read(chunk_size)
        if not chunk:
            break
        yield chunk

with open('large_file.txt') as f:
    for chunk in read_in_chunks(f):
        process(chunk)

# Or iterate by line
with open('large_file.txt') as f:
    for line in f:  # Efficient, buffered
        process(line)
```

### Binary I/O

```python
# For binary files, use binary mode
with open('data.bin', 'rb') as f:
    data = f.read()

# Writing binary
with open('output.bin', 'wb') as f:
    f.write(data)

# Structured binary data
import struct

# Pack/unpack binary data
packed = struct.pack('iif', 1, 2, 3.14)  # int, int, float
a, b, c = struct.unpack('iif', packed)
```

### Async I/O

```python
import aiofiles
import asyncio

async def read_file(path):
    async with aiofiles.open(path, 'r') as f:
        content = await f.read()
    return content

async def read_multiple(paths):
    tasks = [read_file(p) for p in paths]
    return await asyncio.gather(*tasks)

# Run
results = asyncio.run(read_multiple(['file1.txt', 'file2.txt']))
```

---

## NumPy/Pandas Optimization

### Vectorization

```python
import numpy as np

# BAD: Python loop
def compute_python(values):
    result = []
    for v in values:
        result.append(v ** 2 + 2 * v + 1)
    return result

# GOOD: NumPy vectorization (100x faster)
def compute_numpy(values):
    arr = np.array(values)
    return arr ** 2 + 2 * arr + 1

# Avoid loops, use vectorized operations
arr = np.random.rand(1000000)

# Element-wise operations
squared = arr ** 2
log_values = np.log(arr + 1)

# Broadcasting
matrix = np.random.rand(100, 100)
row_means = matrix.mean(axis=1, keepdims=True)
normalized = matrix - row_means  # Broadcasting
```

### Pandas Optimization

```python
import pandas as pd

# BAD: Iterrows (very slow)
for idx, row in df.iterrows():
    df.loc[idx, 'result'] = row['a'] + row['b']

# GOOD: Vectorized operations
df['result'] = df['a'] + df['b']

# Use .values for pure NumPy
result = df['a'].values + df['b'].values

# Efficient filtering
mask = (df['value'] > 0) & (df['category'] == 'A')
filtered = df[mask]

# Avoid chained indexing
# BAD
df[df['a'] > 0]['b'].sum()
# GOOD
df.loc[df['a'] > 0, 'b'].sum()

# Use categorical for low-cardinality strings
df['category'] = df['category'].astype('category')

# Memory-efficient dtypes
df['id'] = df['id'].astype('int32')  # Instead of int64
df['flag'] = df['flag'].astype('bool')  # Instead of int
```

---

## Quick Performance Checklist

- [ ] Use local variables instead of global lookups
- [ ] Choose appropriate data structures (set for membership, deque for queues)
- [ ] Use list comprehensions instead of appending in loops
- [ ] Use `.join()` for string concatenation
- [ ] Use `__slots__` for classes with many instances
- [ ] Use generators for large sequences
- [ ] Cache expensive computations with `@lru_cache`
- [ ] Profile before optimizing (cProfile, line_profiler)
- [ ] Use built-in functions (sum, max, min, any, all)
- [ ] Vectorize with NumPy/Pandas instead of Python loops
- [ ] Move invariant calculations outside loops
- [ ] Use appropriate data types (int32 vs int64, category vs string)
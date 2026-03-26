# Python Concurrency Patterns

## Table of Contents
1. [GIL (Global Interpreter Lock)](#gil-global-interpreter-lock)
2. [Threading](#threading)
3. [Multiprocessing](#multiprocessing)
4. [Asyncio](#asyncio)
5. [Thread Safety Patterns](#thread-safety-patterns)
6. [Common Pitfalls](#common-pitfalls)
7. [When to Use What](#when-to-use-what)

---

## GIL (Global Interpreter Lock)

### What is the GIL?

The GIL is a mutex that protects access to Python objects, preventing multiple native threads from executing Python bytecodes simultaneously.

### Implications

- **CPU-bound tasks**: Multiple threads don't help (they run sequentially due to GIL)
- **I/O-bound tasks**: Threads work well (GIL is released during I/O)
- **Multiprocessing**: Bypasses GIL by using separate processes

```python
# CPU-bound: Threading won't help (GIL blocks)
def cpu_bound(n):
    return sum(i * i for i in range(n))

# I/O-bound: Threading helps (GIL released during I/O)
def io_bound(url):
    response = requests.get(url)  # GIL released
    return response.text
```

---

## Threading

### Basic Threading

```python
import threading
import time

def worker(name, delay):
    print(f"{name} starting")
    time.sleep(delay)
    print(f"{name} finished")

# Create threads
threads = []
for i in range(5):
    t = threading.Thread(target=worker, args=(f"Thread-{i}", 1))
    threads.append(t)
    t.start()

# Wait for all threads
for t in threads:
    t.join()

print("All threads completed")
```

### Thread with Results

```python
from threading import Thread

class WorkerThread(Thread):
    def __init__(self, func, args):
        super().__init__()
        self.func = func
        self.args = args
        self.result = None
    
    def run(self):
        self.result = self.func(*self.args)

threads = [WorkerThread(some_func, (arg,)) for arg in args_list]
for t in threads:
    t.start()
for t in threads:
    t.join()
results = [t.result for t in threads]
```

### ThreadPoolExecutor

```python
from concurrent.futures import ThreadPoolExecutor, as_completed

def process_item(item):
    # I/O-bound work
    time.sleep(0.1)
    return item * 2

items = range(100)

# Context manager ensures cleanup
with ThreadPoolExecutor(max_workers=10) as executor:
    # Submit all tasks
    futures = [executor.submit(process_item, item) for item in items]
    
    # Process as they complete
    for future in as_completed(futures):
        result = future.result()
        print(result)

# Or use map for simple cases
with ThreadPoolExecutor(max_workers=10) as executor:
    results = list(executor.map(process_item, items))
```

### Thread-Local Storage

```python
import threading

# Each thread gets its own copy
local_data = threading.local()

def worker():
    local_data.value = threading.current_thread().name
    print(f"Thread {threading.current_thread().name}: {local_data.value}")

threads = [threading.Thread(target=worker, name=f"T{i}") for i in range(3)]
for t in threads:
    t.start()
```

---

## Multiprocessing

### Basic Multiprocessing

```python
from multiprocessing import Process, Pool
import os

def worker(name):
    print(f"Process {os.getpid()}: {name}")

# Individual processes
processes = [Process(target=worker, args=(f"Task-{i}",)) for i in range(4)]
for p in processes:
    p.start()
for p in processes:
    p.join()
```

### Process Pool

```python
from multiprocessing import Pool, cpu_count

def cpu_intensive(n):
    # GIL doesn't block - each process has its own
    return sum(i * i for i in range(n))

# Use all CPU cores
with Pool(processes=cpu_count()) as pool:
    # Map function across inputs
    results = pool.map(cpu_intensive, [10**6] * 8)
    
    # Or use imap for lazy evaluation
    for result in pool.imap(cpu_intensive, range(10)):
        print(result)
    
    # Async apply
    result = pool.apply_async(cpu_intensive, (10**7,))
    print(result.get(timeout=10))  # Wait with timeout
```

### Sharing Data Between Processes

```python
from multiprocessing import Process, Value, Array, Manager

# Shared values
def increment(counter):
    for _ in range(1000):
        counter.value += 1

counter = Value('i', 0)  # 'i' = signed int
processes = [Process(target=increment, args=(counter,)) for _ in range(4)]
for p in processes:
    p.start()
for p in processes:
    p.join()
print(counter.value)  # May not be 4000 due to race condition!

# With lock
def increment_safe(counter, lock):
    for _ in range(1000):
        with lock:
            counter.value += 1

counter = Value('i', 0)
lock = Lock()
processes = [Process(target=increment_safe, args=(counter, lock)) for _ in range(4)]
# ... start and join ... now counter.value == 4000

# Shared arrays
shared_array = Array('i', [0, 0, 0, 0, 0])

# Manager for complex objects (slower but flexible)
manager = Manager()
shared_dict = manager.dict()
shared_list = manager.list()
```

---

## Asyncio

### Basic Async/Await

```python
import asyncio

async def fetch_data(url):
    print(f"Fetching {url}")
    await asyncio.sleep(1)  # Simulate I/O
    return f"Data from {url}"

async def main():
    # Sequential
    result1 = await fetch_data("url1")
    result2 = await fetch_data("url2")
    
    # Concurrent
    results = await asyncio.gather(
        fetch_data("url1"),
        fetch_data("url2"),
        fetch_data("url3")
    )
    print(results)

# Run async function
asyncio.run(main())
```

### Creating Tasks

```python
async def main():
    # Create task to run concurrently
    task = asyncio.create_task(fetch_data("url1"))
    
    # Do other work
    print("Doing other work...")
    await asyncio.sleep(0.5)
    
    # Wait for task result
    result = await task
    print(result)

asyncio.run(main())
```

### Asyncio Patterns

```python
import asyncio
from aiohttp import ClientSession

# Concurrent HTTP requests
async def fetch_all(urls):
    async with ClientSession() as session:
        tasks = [fetch_one(session, url) for url in urls]
        return await asyncio.gather(*tasks)

async def fetch_one(session, url):
    async with session.get(url) as response:
        return await response.text()

# Timeout
async def fetch_with_timeout(url, timeout=5):
    try:
        return await asyncio.wait_for(fetch_data(url), timeout=timeout)
    except asyncio.TimeoutError:
        print(f"Timeout for {url}")
        return None

# Semaphore for rate limiting
async def fetch_limited(urls, max_concurrent=10):
    semaphore = asyncio.Semaphore(max_concurrent)
    
    async def limited_fetch(url):
        async with semaphore:
            return await fetch_data(url)
    
    return await asyncio.gather(*[limited_fetch(url) for url in urls])

# Queue-based worker pattern
async def worker(queue, results):
    while True:
        item = await queue.get()
        try:
            result = await process(item)
            results.append(result)
        finally:
            queue.task_done()

async def process_queue(items, num_workers=4):
    queue = asyncio.Queue()
    results = []
    
    # Add items
    for item in items:
        await queue.put(item)
    
    # Start workers
    workers = [asyncio.create_task(worker(queue, results)) for _ in range(num_workers)]
    
    # Wait for all items to be processed
    await queue.join()
    
    # Cancel workers
    for w in workers:
        w.cancel()
    
    return results
```

### Async Context Managers

```python
from contextlib import asynccontextmanager

@asynccontextmanager
async def async_resource():
    # Setup
    print("Acquiring resource")
    await asyncio.sleep(0.1)
    try:
        yield "resource"
    finally:
        # Teardown
        print("Releasing resource")
        await asyncio.sleep(0.1)

async def use_resource():
    async with async_resource() as r:
        print(f"Using {r}")

asyncio.run(use_resource())
```

### Async Generators

```python
async def async_stream(n):
    for i in range(n):
        await asyncio.sleep(0.1)
        yield i

async def consume_stream():
    async for value in async_stream(5):
        print(value)

# Or collect all
async def collect_stream():
    result = [value async for value in async_stream(5)]
    return result
```

---

## Thread Safety Patterns

### Lock Patterns

```python
import threading

# Basic Lock
lock = threading.Lock()

def safe_increment(counter):
    with lock:  # Context manager ensures release
        counter[0] += 1

# RLock (Reentrant Lock) - can be acquired multiple times by same thread
rlock = threading.RLock()

def outer():
    with rlock:
        inner()  # Would deadlock with regular Lock

def inner():
    with rlock:  # Works with RLock
        pass

# Lock as instance variable
class ThreadSafeCounter:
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
```

### Condition Variables

```python
import threading

class ProducerConsumer:
    def __init__(self):
        self.buffer = []
        self.condition = threading.Condition()
        self.max_size = 10
    
    def produce(self, item):
        with self.condition:
            while len(self.buffer) >= self.max_size:
                self.condition.wait()  # Release lock and wait
            self.buffer.append(item)
            self.condition.notify()  # Wake one consumer
    
    def consume(self):
        with self.condition:
            while not self.buffer:
                self.condition.wait()  # Wait for items
            item = self.buffer.pop(0)
            self.condition.notify()  # Wake one producer
            return item
```

### Semaphore

```python
import threading

# Limit concurrent access
semaphore = threading.Semaphore(3)  # Max 3 threads

def limited_resource(name):
    with semaphore:
        print(f"{name} accessing resource")
        time.sleep(1)
        print(f"{name} done")

threads = [threading.Thread(target=limited_resource, args=(f"T{i}",)) for i in range(10)]
for t in threads:
    t.start()
```

### Thread-Safe Collections

```python
import queue
from collections import deque

# Queue is thread-safe
q = queue.Queue()
q.put(1)
q.put(2)
item = q.get()  # Blocks if empty
q.task_done()   # Mark as processed
q.join()        # Wait for all items

# Priority queue
pq = queue.PriorityQueue()
pq.put((2, "low priority"))
pq.put((1, "high priority"))

# LIFO queue
stack = queue.LifoQueue()

# Warning: deque is thread-safe for append/pop, but not for iteration!
d = deque()
d.append(1)  # Thread-safe
d.pop()      # Thread-safe
# But iteration is not atomic!
```

---

## Common Pitfalls

### Race Conditions

```python
# BAD: Race condition
counter = [0]

def increment():
    for _ in range(10000):
        counter[0] += 1  # Not atomic!

threads = [threading.Thread(target=increment) for _ in range(10)]
for t in threads:
    t.start()
for t in threads:
    t.join()
print(counter[0])  # Not 100000!

# GOOD: Use lock
counter = [0]
lock = threading.Lock()

def increment_safe():
    for _ in range(10000):
        with lock:
            counter[0] += 1
```

### Deadlock

```python
# DEADLOCK: Two locks acquired in different order
lock_a = threading.Lock()
lock_b = threading.Lock()

def task1():
    with lock_a:
        time.sleep(0.1)
        with lock_b:  # Waiting for lock_b
            pass

def task2():
    with lock_b:
        time.sleep(0.1)
        with lock_a:  # Waiting for lock_a - DEADLOCK!
            pass

# SOLUTION: Always acquire locks in same order
# Or use timeout
def task_safe():
    acquired = lock_a.acquire(timeout=1)
    if acquired:
        try:
            acquired_b = lock_b.acquire(timeout=1)
            if acquired_b:
                try:
                    pass  # Critical section
                finally:
                    lock_b.release()
        finally:
            lock_a.release()
```

### Daemon Threads

```python
# Daemon threads are killed when main thread exits
def background_task():
    while True:
        time.sleep(1)
        print("Background")

t = threading.Thread(target=background_task, daemon=True)
t.start()

# Main exits -> daemon thread is killed immediately
# Non-daemon thread would keep program running
```

### Fork Safety

```python
# BAD: Forking with threads can cause issues
import threading
import os

threading.Thread(target=lambda: None).start()
pid = os.fork()  # May cause deadlock or corruption!

# GOOD: Fork before creating threads
pid = os.fork()
if pid == 0:
    # Child process
    pass
else:
    # Parent process
    pass
```

---

## When to Use What

### Decision Matrix

| Task Type | I/O-bound | CPU-bound | Mixed |
|-----------|-----------|-----------|-------|
| **Threading** | ✅ Best | ❌ No benefit | ⚠️ Limited |
| **Multiprocessing** | ⚠️ Overhead | ✅ Best | ✅ Good |
| **Asyncio** | ✅ Best | ❌ No benefit | ⚠️ With executor |

### Threading
- **Use for**: I/O-bound tasks (file, network, database)
- **Avoid for**: CPU-intensive calculations
- **Overhead**: Low (shared memory)
- **Best practices**: Use `ThreadPoolExecutor`, proper locking

### Multiprocessing
- **Use for**: CPU-bound tasks, need true parallelism
- **Avoid for**: Tasks that need lots of shared data
- **Overhead**: High (process creation, IPC)
- **Best practices**: Use `Pool`, minimize shared state

### Asyncio
- **Use for**: High-concurrency I/O (1000s of connections)
- **Avoid for**: CPU-bound work
- **Overhead**: Lowest for I/O
- **Best practices**: Use `asyncio.gather`, semaphores for rate limiting

### Combining Approaches

```python
import asyncio
from concurrent.futures import ProcessPoolExecutor

async def hybrid_processing(urls):
    # I/O: async
    async def fetch(url):
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as response:
                return await response.text()
    
    # CPU: process pool
    def parse(html):
        # CPU-intensive parsing
        return parsed_data
    
    loop = asyncio.get_event_loop()
    with ProcessPoolExecutor() as process_pool:
        # Fetch asynchronously
        htmls = await asyncio.gather(*[fetch(url) for url in urls])
        
        # Parse in processes (bypasses GIL)
        parse_func = lambda h: loop.run_in_executor(process_pool, parse, h)
        results = await asyncio.gather(*[parse_func(html) for html in htmls])
    
    return results
```
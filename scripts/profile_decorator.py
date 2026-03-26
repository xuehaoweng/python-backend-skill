#!/usr/bin/env python3
"""
Profile Decorator - Easy function profiling for Python

Usage:
    # Decorator usage
    @profile
    def my_function():
        return sum(range(1000000))
    
    # CLI usage
    python profile_decorator.py --function my_func --args "arg1,arg2" --module my_module

Author: Python-backend skill
"""

import cProfile
import pstats
import functools
import sys
import argparse
from io import StringIO
from typing import Callable, Optional, Any
import time


def profile(
    output_file: Optional[str] = None,
    sort_by: str = 'cumulative',
    print_stats: bool = True,
    lines: int = 20
) -> Callable:
    """
    Decorator to profile a function using cProfile.
    
    Args:
        output_file: Path to save profile stats (optional)
        sort_by: How to sort stats ('cumulative', 'time', 'calls', etc.)
        print_stats: Whether to print stats to stdout
        lines: Number of lines to print
    
    Returns:
        Decorated function
    
    Example:
        @profile(output_file='profile.stats', sort_by='time')
        def slow_function():
            time.sleep(1)
            return sum(range(1000000))
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            profiler = cProfile.Profile()
            
            # Profile the function
            result = profiler.runcall(func, *args, **kwargs)
            
            # Create stats
            if output_file:
                profiler.dump_stats(output_file)
                if print_stats:
                    stats = pstats.Stats(output_file)
                    stats.sort_stats(sort_by)
                    stats.print_stats(lines)
            else:
                stream = StringIO()
                stats = pstats.Stats(profiler, stream=stream)
                stats.sort_stats(sort_by)
                stats.print_stats(lines)
                if print_stats:
                    print(stream.getvalue())
            
            return result
        
        return wrapper
    return decorator


def simple_profile(func: Callable) -> Callable:
    """
    Simple timing decorator for quick performance checks.
    
    Example:
        @simple_profile
        def my_function():
            return sum(range(1000000))
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs) -> Any:
        start = time.perf_counter()
        result = func(*args, **kwargs)
        elapsed = time.perf_counter() - start
        
        func_name = func.__qualname__
        print(f"[PROFILE] {func_name} took {elapsed:.4f} seconds")
        
        return result
    return wrapper


def profile_memory(func: Callable) -> Callable:
    """
    Memory profiling decorator (requires memory_profiler).
    
    Example:
        @profile_memory
        def my_function():
            return [i for i in range(1000000)]
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs) -> Any:
        try:
            from memory_profiler import memory_usage
        except ImportError:
            print("Warning: memory_profiler not installed. Install with: pip install memory_profiler")
            return func(*args, **kwargs)
        
        # Measure memory before
        mem_before = memory_usage(-1, interval=0.1, timeout=1)[0]
        
        # Run function
        result = func(*args, **kwargs)
        
        # Measure memory after
        mem_after = memory_usage(-1, interval=0.1, timeout=1)[0]
        
        func_name = func.__qualname__
        mem_diff = mem_after - mem_before
        print(f"[MEMORY] {func_name}: {mem_diff:.2f} MiB change ({mem_before:.2f} -> {mem_after:.2f} MiB)")
        
        return result
    return wrapper


class Profiler:
    """
    Context manager for profiling code blocks.
    
    Example:
        with Profiler('my_operation') as p:
            # code to profile
            result = sum(range(1000000))
        # Prints profiling info
    """
    
    def __init__(self, name: str = 'block', print_stats: bool = True):
        self.name = name
        self.print_stats = print_stats
        self.profiler = cProfile.Profile()
        self.start_time = None
        self.elapsed = None
    
    def __enter__(self) -> 'Profiler':
        self.start_time = time.perf_counter()
        self.profiler.enable()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.profiler.disable()
        self.elapsed = time.perf_counter() - self.start_time
        
        if self.print_stats:
            print(f"\n{'='*60}")
            print(f"Profile: {self.name}")
            print(f"Total time: {self.elapsed:.4f} seconds")
            print(f"{'='*60}")
            
            stream = StringIO()
            stats = pstats.Stats(self.profiler, stream=stream)
            stats.sort_stats('cumulative')
            stats.print_stats(20)
            print(stream.getvalue())


def run_from_cli():
    """CLI interface for profiling functions."""
    parser = argparse.ArgumentParser(
        description='Profile Python functions from the command line',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
    # Profile a function from a module
    python profile_decorator.py --module my_module --function my_func --args "1,2,3"
    
    # Profile with kwargs
    python profile_decorator.py --module my_module --function my_func --kwargs '{"x": 10}'
    
    # Save to file
    python profile_decorator.py --module my_module --function my_func --output profile.stats
        '''
    )
    
    parser.add_argument('--module', '-m', required=True, help='Module containing the function')
    parser.add_argument('--function', '-f', required=True, help='Function name to profile')
    parser.add_argument('--args', '-a', default='', help='Comma-separated positional arguments')
    parser.add_argument('--kwargs', '-k', default='{}', help='JSON string of keyword arguments')
    parser.add_argument('--output', '-o', help='Output file for profile stats')
    parser.add_argument('--sort', '-s', default='cumulative', 
                       choices=['cumulative', 'time', 'calls', 'name'],
                       help='Sort method for stats')
    parser.add_argument('--lines', '-l', type=int, default=20, help='Number of lines to print')
    
    args = parser.parse_args()
    
    # Import module
    try:
        module = __import__(args.module, fromlist=[args.function])
        func = getattr(module, args.function)
    except ImportError as e:
        print(f"Error: Could not import module '{args.module}': {e}")
        sys.exit(1)
    except AttributeError:
        print(f"Error: Function '{args.function}' not found in module '{args.module}'")
        sys.exit(1)
    
    # Parse arguments
    pos_args = [arg.strip() for arg in args.args.split(',') if arg.strip()]
    import json
    try:
        kwargs = json.loads(args.kwargs)
    except json.JSONDecodeError:
        print("Error: Invalid JSON for kwargs")
        sys.exit(1)
    
    # Apply decorator and run
    profiled_func = profile(
        output_file=args.output,
        sort_by=args.sort,
        lines=args.lines
    )(func)
    
    print(f"\nProfiling {args.module}.{args.function}({args.args}, {args.kwargs})...\n")
    result = profiled_func(*pos_args, **kwargs)
    print(f"\nResult: {result}")


if __name__ == '__main__':
    run_from_cli()
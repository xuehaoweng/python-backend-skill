#!/usr/bin/env python3
"""
Import Checker - Detect potential circular imports and import issues

Usage:
    python check_imports.py --path ./my_package
    python check_imports.py --path ./my_package --verbose

Author: Python-backend skill
"""

import ast
import os
import sys
import argparse
from pathlib import Path
from typing import Dict, List, Set, Tuple, Optional
from dataclasses import dataclass, field
from collections import defaultdict


@dataclass
class ImportInfo:
    """Information about an import statement"""
    module: str
    names: List[str] = field(default_factory=list)
    alias: Optional[str] = None
    is_from: bool = False
    line: int = 0
    is_relative: bool = False
    level: int = 0  # Relative import level (1 = ., 2 = .., etc.)


@dataclass
class ModuleInfo:
    """Information about a Python module"""
    path: Path
    imports: List[ImportInfo] = field(default_factory=list)
    exports: Set[str] = field(default_factory=set)  # __all__ or public names
    imported_by: Set[str] = field(default_factory=set)  # Modules that import this
    imports_from: Set[str] = field(default_factory=set)  # Modules this imports from


class ImportAnalyzer:
    """Analyzes Python imports in a codebase"""
    
    def __init__(self, base_path: Path, verbose: bool = False):
        self.base_path = base_path.resolve()
        self.verbose = verbose
        self.modules: Dict[str, ModuleInfo] = {}
        self.import_graph: Dict[str, Set[str]] = defaultdict(set)
    
    def analyze(self) -> Dict[str, List[str]]:
        """
        Analyze all Python files in the base path.
        
        Returns:
            Dictionary with 'circular' and 'warnings' keys
        """
        # Find all Python files
        python_files = list(self.base_path.rglob('*.py'))
        
        if self.verbose:
            print(f"Found {len(python_files)} Python files")
        
        # Parse each file
        for py_file in python_files:
            self._parse_file(py_file)
        
        # Build import graph
        self._build_import_graph()
        
        # Detect issues
        results = {
            'circular': self._detect_circular_imports(),
            'warnings': self._check_import_issues(),
            'stats': {
                'files_analyzed': len(python_files),
                'total_imports': sum(len(m.imports) for m in self.modules.values()),
                'unique_modules': len(self.modules)
            }
        }
        
        return results
    
    def _get_module_name(self, file_path: Path) -> str:
        """Convert file path to module name"""
        rel_path = file_path.relative_to(self.base_path)
        parts = list(rel_path.parts)
        
        if parts[-1] == '__init__.py':
            parts = parts[:-1]
        else:
            parts[-1] = parts[-1][:-3]  # Remove .py
        
        return '.'.join(parts)
    
    def _parse_file(self, file_path: Path) -> None:
        """Parse a Python file and extract import information"""
        module_name = self._get_module_name(file_path)
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                source = f.read()
            
            tree = ast.parse(source)
        except SyntaxError as e:
            if self.verbose:
                print(f"Syntax error in {file_path}: {e}")
            return
        except Exception as e:
            if self.verbose:
                print(f"Error reading {file_path}: {e}")
            return
        
        imports = []
        exports = set()
        
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append(ImportInfo(
                        module=alias.name,
                        alias=alias.asname,
                        line=node.lineno
                    ))
            
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ''
                level = node.level
                
                names = [alias.name for alias in node.names]
                imports.append(ImportInfo(
                    module=module,
                    names=names,
                    is_from=True,
                    line=node.lineno,
                    is_relative=level > 0,
                    level=level
                ))
            
            elif isinstance(node, ast.Assign):
                # Check for __all__ definition
                for target in node.targets:
                    if isinstance(target, ast.Name) and target.id == '__all__':
                        if isinstance(node.value, ast.List):
                            exports.update(
                                elt.value for elt in node.value.elts
                                if isinstance(elt, ast.Constant) and isinstance(elt.value, str)
                            )
        
        self.modules[module_name] = ModuleInfo(
            path=file_path,
            imports=imports,
            exports=exports
        )
    
    def _build_import_graph(self) -> None:
        """Build the import dependency graph"""
        for module_name, info in self.modules.items():
            for imp in info.imports:
                target = imp.module
                
                # Handle relative imports
                if imp.is_relative:
                    parts = module_name.split('.')
                    if imp.level > len(parts):
                        continue  # Invalid relative import
                    
                    base_parts = parts[:-imp.level] if imp.level <= len(parts) else []
                    if imp.module:
                        target = '.'.join(base_parts + imp.module.split('.'))
                    else:
                        target = '.'.join(base_parts)
                
                self.import_graph[module_name].add(target)
                info.imports_from.add(target)
                
                if target in self.modules:
                    self.modules[target].imported_by.add(module_name)
    
    def _detect_circular_imports(self) -> List[Tuple[str, ...]]:
        """
        Detect circular import chains using DFS.
        
        Returns:
            List of circular import chains
        """
        circular = []
        visited = set()
        rec_stack = []
        
        def dfs(node: str) -> None:
            if node in rec_stack:
                # Found cycle
                cycle_start = rec_stack.index(node)
                cycle = tuple(rec_stack[cycle_start:] + [node])
                if len(cycle) > 1 and cycle not in circular:
                    circular.append(cycle)
                return
            
            if node in visited:
                return
            
            visited.add(node)
            rec_stack.append(node)
            
            for neighbor in self.import_graph.get(node, []):
                dfs(neighbor)
            
            rec_stack.pop()
        
        for module in self.modules:
            visited.clear()
            rec_stack.clear()
            dfs(module)
        
        return circular
    
    def _check_import_issues(self) -> List[str]:
        """Check for various import issues"""
        warnings = []
        
        for module_name, info in self.modules.items():
            for imp in info.imports:
                # Check for relative imports in non-package context
                if imp.is_relative and imp.level > 0:
                    parts = module_name.split('.')
                    if imp.level > len(parts):
                        warnings.append(
                            f"{module_name}:{imp.line}: Invalid relative import level {imp.level}"
                        )
                
                # Check for shadowed imports
                if imp.names:
                    for name in imp.names:
                        if name == module_name.split('.')[-1]:
                            warnings.append(
                                f"{module_name}:{imp.line}: Import '{name}' shadows module name"
                            )
        
        return warnings


def print_results(results: Dict) -> None:
    """Print analysis results in a readable format"""
    print("\n" + "=" * 60)
    print("Import Analysis Results")
    print("=" * 60)
    
    # Stats
    stats = results.get('stats', {})
    print(f"\nFiles analyzed: {stats.get('files_analyzed', 0)}")
    print(f"Total imports: {stats.get('total_imports', 0)}")
    print(f"Unique modules: {stats.get('unique_modules', 0)}")
    
    # Circular imports
    circular = results.get('circular', [])
    if circular:
        print(f"\n{'!' * 60}")
        print(f"CIRCULAR IMPORTS DETECTED ({len(circular)} chains)")
        print("!" * 60)
        
        for i, chain in enumerate(circular, 1):
            print(f"\n  Chain {i}:")
            print("    " + " -> ".join(chain))
    else:
        print("\n✅ No circular imports detected")
    
    # Warnings
    warnings = results.get('warnings', [])
    if warnings:
        print(f"\n{'⚠' * 30}")
        print(f"WARNINGS ({len(warnings)})")
        print("⚠" * 30)
        
        for warning in warnings[:10]:  # Show first 10
            print(f"  • {warning}")
        
        if len(warnings) > 10:
            print(f"  ... and {len(warnings) - 10} more")
    
    print("\n" + "=" * 60)


def main():
    parser = argparse.ArgumentParser(
        description='Check Python imports for circular dependencies and issues',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
    python check_imports.py --path ./my_package
    python check_imports.py --path ./my_package --verbose
    python check_imports.py --path ./my_package --output json
        '''
    )
    
    parser.add_argument(
        '--path', '-p',
        required=True,
        help='Path to Python package or directory to analyze'
    )
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Verbose output'
    )
    parser.add_argument(
        '--output', '-o',
        choices=['text', 'json'],
        default='text',
        help='Output format'
    )
    
    args = parser.parse_args()
    
    base_path = Path(args.path)
    
    if not base_path.exists():
        print(f"Error: Path does not exist: {base_path}")
        sys.exit(1)
    
    if not base_path.is_dir():
        print(f"Error: Path is not a directory: {base_path}")
        sys.exit(1)
    
    analyzer = ImportAnalyzer(base_path, verbose=args.verbose)
    results = analyzer.analyze()
    
    if args.output == 'json':
        import json
        # Convert tuples to lists for JSON serialization
        results['circular'] = [list(c) for c in results.get('circular', [])]
        print(json.dumps(results, indent=2))
    else:
        print_results(results)
    
    # Exit with error code if circular imports found
    if results.get('circular'):
        sys.exit(1)


if __name__ == '__main__':
    main()
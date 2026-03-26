# Python Backend Expert Skill

Expert Python backend development assistant with deep knowledge of Python internals, idiomatic code patterns, and production-grade best practices.

## Installation

### Claude Code
```bash
# Method 1: Add from marketplace (after publishing)
/plugin marketplace add YOUR_USERNAME/python-backend-skill
/plugin install python-backend@YOUR_USERNAME-python-backend-skill

# Method 2: Manual install
npx skills add YOUR_USERNAME/python-backend-skill
```

### OpenClaw
```bash
# Copy to skills directory
cp -r python-backend ~/.openclaw/workspace/skills/

# Or use the .skill file
unzip python-backend.skill -d ~/.openclaw/workspace/skills/
```

## Features

- 🔍 **Code Review** - Systematic analysis for bugs, performance, and style
- ⚡ **Performance Patterns** - Profiling, optimization, memory management
- 🧵 **Concurrency** - Threading, multiprocessing, asyncio, thread safety
- 📝 **Type Hints** - TypeVar, Generic, Protocol, TypedDict, mypy
- ✅ **Data Validation** - Pydantic v2, custom validators, dataclasses
- 🎯 **Magic Methods** - Complete reference for 40+ dunder methods

## Usage

When you ask Python-related questions, this skill automatically activates:

- "Review this Python code for performance issues"
- "Make this code more Pythonic"
- "Add proper type hints to this function"
- "Debug this threading issue"
- "Check this code for PEP8 compliance"

## Files

```
python-backend/
├── SKILL.md                          # Main skill definition
├── references/
│   ├── magic-methods.md              # Python magic methods reference
│   ├── performance-patterns.md       # Performance optimization guide
│   ├── concurrency.md                # Threading & async patterns
│   ├── type-hints.md                 # Type annotation best practices
│   └── data-validation.md            # Pydantic & validation patterns
└── scripts/
    ├── profile_decorator.py          # Function profiling tool
    └── check_imports.py              # Circular import detector
```

## Scripts

### Profile Decorator
```bash
# Profile a function
python scripts/profile_decorator.py --module my_module --function my_func

# Or use as decorator
@profile
def my_function():
    ...
```

### Check Imports
```bash
# Detect circular imports
python scripts/check_imports.py --path ./my_package
```

## License

MIT
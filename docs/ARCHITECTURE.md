# System Architecture

Visual explanation of how the config validation system works.

## Overview Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                     Developer Workflow                          │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Git Commit Command                         │
│                                                                 │
│  $ git add projects/*/configs/*.yaml                           │
│  $ git commit -m "Update config"                               │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                  Pre-commit Framework                           │
│                                                                 │
│  Triggers hooks based on .pre-commit-config.yaml               │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│              validate_config.py (Entry Point)                   │
│                                                                 │
│  1. Get staged files from git:                                 │
│     git diff --cached --name-only --diff-filter=ACM            │
│                                                                 │
│  2. Filter for config files:                                   │
│     *.json, *.yaml, *.yml in configs/ directories              │
│                                                                 │
│  3. For each file:                                             │
│     ┌──────────────────────────────────────────────┐           │
│     │ detect_schema() → validate_config()          │           │
│     └──────────────────────────────────────────────┘           │
└───────────────────────────┬─────────────────────────────────────┘
                            │
            ┌───────────────┴───────────────┐
            ▼                               ▼
┌──────────────────────┐        ┌──────────────────────────┐
│  schema_detector.py  │        │  proto_validator.py      │
│                      │        │                          │
│  Convention-based    │        │  Descriptor Pool         │
│  Path Mapping:       │        │                          │
│                      │        │  1. Compile .proto       │
│  Config Path:        │        │     protoc → descriptor   │
│  projects/x/         │        │                          │
│    configs/file.yaml │───────▶│  2. Load Descriptor      │
│                      │        │     descriptor_pool.Add() │
│  Schema Path:        │        │                          │
│  projects/x/         │        │  3. Parse Config         │
│    schemas/*.proto   │        │     yaml/json → dict      │
│                      │        │                          │
│  Returns:            │        │  4. Validate             │
│  (project, schema)   │        │     json_format.Parse()  │
└──────────────────────┘        │                          │
                                │  5. Return Errors        │
                                └──────────────────────────┘
                                            │
                                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Result Processing                           │
│                                                                 │
│  if errors:                                                    │
│    ❌ Print errors, exit 1, block commit                        │
│  else:                                                         │
│    ✅ Print success, exit 0, allow commit                       │
└─────────────────────────────────────────────────────────────────┘
```

## Component Interactions

### 1. Schema Detection Flow

```
Input: "projects/auth-service/configs/database.yaml"

┌─────────────────────────────────────────────────────────────┐
│ Step 1: Parse Path                                          │
│                                                             │
│ parts = ("projects", "auth-service", "configs",            │
│          "database.yaml")                                   │
│                                                             │
│ project_name = "auth-service"                               │
└─────────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│ Step 2: Build Schema Path                                   │
│                                                             │
│ project_dir = "projects/auth-service"                       │
│ schema_dir = "projects/auth-service/schemas"                │
│                                                             │
│ proto_files = ["config.proto", "database.proto"]            │
└─────────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│ Step 3: Select Schema                                       │
│                                                             │
│ "database.yaml" → "database.proto" (match by name)          │
│                                                             │
│ Return: ("auth-service",                                    │
│          Path("projects/auth-service/schemas/database.proto"))│
└─────────────────────────────────────────────────────────────┘
```

### 2. Validation Flow

```
Input: config="database.yaml", schema="database.proto"

┌─────────────────────────────────────────────────────────────┐
│ Step 1: Load Schema (First Time)                           │
│                                                             │
│ $ protoc --descriptor_set_out=/tmp/xxx.pb \                │
│      --include_imports \                                    │
│      projects/auth-service/schemas/database.proto           │
│                                                             │
│ descriptor_data = read("/tmp/xxx.pb")                       │
│ descriptor_pool.Add(descriptor_data)                        │
│                                                             │
│ Cache: ["database.proto:Config"] → descriptor              │
└─────────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│ Step 2: Parse Config File                                   │
│                                                             │
│ config_data = yaml.safe_load("database.yaml")              │
│                                                             │
│ Result: {                                                   │
│   "host": "localhost",                                      │
│   "port": 5432,                                             │
│   "name": "users_db"                                        │
│ }                                                           │
└─────────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│ Step 3: Validate Against Schema                            │
│                                                             │
│ msg = GetMessageClass(descriptor)()                         │
│                                                             │
│ try:                                                        │
│   json_format.Parse(json.dumps(config_data), msg)          │
│   # ✓ Success!                                              │
│ except ParseError as e:                                     │
│   # ❌ Validation failed                                    │
└─────────────────────────────────────────────────────────────┘
```

## Data Flow Example

### Valid Config

```yaml
# projects/auth-service/configs/database.yaml
host: db.example.com
port: 5432
name: users_db
```

```protobuf
# projects/auth-service/schemas/database.proto
syntax = "proto3";

message Config {
  string host = 1;
  int32 port = 2;
  string name = 3;
}
```

**Flow**:
```
1. git commit triggers hook
2. Hook detects: database.yaml → database.proto
3. Compile database.proto to descriptor
4. Parse YAML: {"host": "db.example.com", "port": 5432, "name": "users_db"}
5. Validate: ✓ All fields match schema
6. Result: Success, commit allowed
```

### Invalid Config

```yaml
# projects/auth-service/configs/database.yaml
host: db.example.com
port: "5432"  # Wrong type!
name: users_db
```

**Flow**:
```
1. git commit triggers hook
2. Hook detects: database.yaml → database.proto
3. Compile database.proto to descriptor
4. Parse YAML: {"host": "db.example.com", "port": "5432", "name": "users_db"}
5. Validate: ✗ port is string, expected int32
6. Result: Failure, commit blocked
```

**Error Output**:
```
Config validation failed:
  projects/auth-service/configs/database.yaml:
    - port: Error parsing message: Expected int32, got string

Please fix the errors above before committing.
```

## Parallel Processing

```
┌─────────────────────────────────────────────────────────────┐
│ Main Process (validate_config.py)                          │
│                                                             │
│ config_files = [                                            │
│   "project-a/configs/service.yaml",                         │
│   "project-a/configs/database.yaml",                        │
│   "project-b/configs/api.json",                             │
│   "project-c/configs/cache.yaml",                           │
│   ...  # 10 files total                                     │
│ ]                                                           │
└───────────────────────────┬─────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ ThreadPoolExecutor (max_workers=4)                          │
│                                                             │
│  Worker 1          Worker 2          Worker 3          Worker 4
│      │                 │                 │                 │
│      ▼                 ▼                 ▼                 ▼
│  service.yaml     database.yaml      api.json        cache.yaml
│      │                 │                 │                 │
│      ▼                 ▼                 ▼                 ▼
│  [Detect]        [Detect]         [Detect]        [Detect]
│      │                 │                 │                 │
│      ▼                 ▼                 ▼                 ▼
│  [Validate]      [Validate]      [Validate]      [Validate]
│      │                 │                 │                 │
│      ▼                 ▼                 ▼                 ▼
│  ✓ Success       ✓ Success        ✓ Success       ✓ Success
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
                     All files validated
                     Time: ~125ms (4x faster)
```

## Caching Strategy

```
┌─────────────────────────────────────────────────────────────┐
│ Schema Compilation (Expensive: ~100ms each)                │
└─────────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│ First Run (Cold Start)                                     │
│                                                             │
│ Validate service.yaml:                                      │
│   1. Detect schema: config.proto                            │
│   2. Compile config.proto: 100ms                            │
│   3. Load descriptor: 1ms                                   │
│   4. Validate service.yaml: 50ms                            │
│   Total: 151ms                                              │
│                                                             │
│ Validate database.yaml:                                     │
│   1. Detect schema: database.proto                          │
│   2. Compile database.proto: 100ms                          │
│   3. Load descriptor: 1ms                                   │
│   4. Validate database.yaml: 50ms                           │
│   Total: 151ms                                              │
│                                                             │
│ Total time: 302ms                                           │
└─────────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│ Cache State                                                 │
│                                                             │
│ _loaded_schemas = {                                         │
│   "config.proto:Config": <descriptor1>,                     │
│   "database.proto:Config": <descriptor2>                    │
│ }                                                           │
└─────────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│ Subsequent Runs (Warm Cache)                               │
│                                                             │
│ Validate service.yaml:                                      │
│   1. Detect schema: config.proto                            │
│   2. Cache hit! Load descriptor: <1ms                       │
│   3. Validate service.yaml: 50ms                            │
│   Total: 51ms                                               │
│                                                             │
│ Validate database.yaml:                                     │
│   1. Detect schema: database.proto                          │
│   2. Cache hit! Load descriptor: <1ms                       │
│   3. Validate database.yaml: 50ms                           │
│   Total: 51ms                                               │
│                                                             │
│ Total time: 102ms (3x faster!)                              │
└─────────────────────────────────────────────────────────────┘
```

## File System Layout

```
mono-repo-git-precommit/
│
├── .pre-commit-config.yaml          # Hook registration
├── .git/                            # Git repository
│   └── hooks/                       # Git hooks (symlinks)
│       └── pre-commit → pre-commit framework
│
├── hooks/                           # Validation logic
│   ├── validate_config.py           # Entry point
│   ├── schema_detector.py           # Schema detection
│   └── proto_validator.py           # Validation engine
│
├── projects/                        # Monorepo projects
│   ├── auth-service/
│   │   ├── schemas/                 # Protobuf schemas
│   │   │   ├── config.proto
│   │   │   └── database.proto
│   │   └── configs/                 # Config files
│   │       ├── service.yaml
│   │       └── database.yaml
│   │
│   └── payment-service/
│       ├── schemas/
│       │   └── api.proto
│       └── configs/
│           └── config.json
│
├── docs/                            # Documentation
│   ├── ARCHITECTURE.md              # This file
│   ├── WHY_PROTOBUF_VALIDATION.md   # Advantages explanation
│   └── QUICK_REFERENCE.md           # Common tasks
│
├── test.sh                          # Test script
├── requirements.txt                 # Python dependencies
└── README.md                        # Main documentation
```

## Key Design Patterns

### 1. Convention Over Configuration

```
❌ Explicit Mapping (Not Used)
├── .schema-mapping.yaml
│   - configs/*.yaml → schemas/config.proto
│   - configs/db/*.yaml → schemas/database.proto

✅ Convention-Based (Used)
├── projects/*/configs/*.yaml → projects/*/schemas/*.proto
```

### 2. Lazy Loading with Caching

```
┌─────────────────────────────────────────────────────────────┐
│ Don't: Load all schemas upfront                            │
│ for schema in all_schemas:                                  │
│   compile(schema)  # Slow if many schemas                   │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│ Do: Load on demand, cache results                          │
│ if schema not in cache:                                     │
│   compile(schema)  # Only when needed                       │
│   cache[schema] = descriptor                                │
│ return cache[schema]  # Instant for subsequent calls        │
└─────────────────────────────────────────────────────────────┘
```

### 3. Error Aggregation

```
❌ Fail Fast (Not Used)
for file in files:
  validate(file)
  if errors:
    print(errors)
    exit(1)  # Only shows first error

✅ Collect All Errors (Used)
all_errors = {}
for file in files:
  errors = validate(file)
  if errors:
    all_errors[file] = errors  # Continue validating

if all_errors:
  for file, errors in all_errors.items():
    print(f"{file}: {errors}")  # Show all errors
  exit(1)
```

### 4. Parallel I/O

```
┌─────────────────────────────────────────────────────────────┐
│ Why Threads, Not Processes?                                 │
│                                                             │
│ Threads:                                                    │
│   ✅ Share memory (descriptor pool cache)                   │
│   ✅ Lower overhead                                         │
│   ✅ Good for I/O-bound operations                          │
│                                                             │
│ Processes:                                                  │
│   ❌ Separate memory (cache not shared)                     │
│   ❌ Higher overhead                                        │
│   ✅ Better for CPU-bound operations                        │
│                                                             │
│ Validation is I/O-bound:                                    │
│   - Reading files                                           │
│   - Spawning protoc                                         │
│   - Parsing YAML/JSON                                       │
│                                                             │
│ Therefore: Use threads!                                     │
└─────────────────────────────────────────────────────────────┘
```

## Performance Characteristics

| Metric | Value | Notes |
|--------|-------|-------|
| **Cold start** | ~500ms | First validation, includes compilation |
| **Schema compilation** | ~100ms | One-time per schema |
| **Cached lookup** | <1ms | From memory |
| **Single file validation** | ~50ms | Parse + validate |
| **10 files (parallel)** | ~125ms | 4 workers |
| **10 files (sequential)** | ~500ms | Single thread |
| **Speedup from parallel** | 4x | Limited by I/O |
| **Speedup from cache** | 3x | After first run |

---

## Summary

The system is designed around these principles:

1. **Convention-based**: No configuration files needed
2. **Lazy loading**: Compile schemas on demand, cache results
3. **Parallel processing**: Validate multiple files concurrently
4. **Error aggregation**: Show all errors, not just first
5. **Single source of truth**: Use existing .proto files

This results in a fast, developer-friendly config validation system that integrates seamlessly with existing protobuf ecosystems.

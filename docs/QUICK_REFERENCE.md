# Quick Reference Guide

Quick lookup for common tasks and patterns in the config validation system.

## Table of Contents

- [Directory Structure](#directory-structure)
- [Common Tasks](#common-tasks)
- [Schema Examples](#schema-examples)
- [Validation Rules](#validation-rules)
- [Troubleshooting](#troubleshooting)

---

## Directory Structure

### Required Structure

```
projects/
└── <project-name>/
    ├── schemas/
    │   └── *.proto           # Protobuf schema files
    └── configs/
        └── *.{json,yaml,yml} # Config files to validate
```

### Example

```
projects/
├── auth-service/
│   ├── schemas/
│   │   └── config.proto
│   └── configs/
│       ├── dev.yaml
│       └── prod.yaml
└── payment-service/
    ├── schemas/
    │   └── api.proto
    └── configs/
        └── config.json
```

---

## Common Tasks

### Add a New Project

```bash
# 1. Create directory structure
mkdir -p projects/my-service/{schemas,configs}

# 2. Add protobuf schema
cat > projects/my-service/schemas/config.proto << 'EOF'
syntax = "proto3";

message Config {
  string name = 1;
  int32 port = 2;
}
EOF

# 3. Add config file
cat > projects/my-service/configs/service.yaml << 'EOF'
name: my-service
port: 8080
EOF

# 4. Test validation
./test.sh
```

### Validate All Configs

```bash
# Run pre-commit hook on all files
pre-commit run validate-configs --all-files

# Or run directly
python hooks/validate_config.py
```

### Validate Specific File

```bash
# Single file
python hooks/validate_config.py projects/my-service/configs/service.yaml

# Multiple files
python hooks/validate_config.py \
  projects/my-service/configs/dev.yaml \
  projects/my-service/configs/prod.yaml
```

### Install Pre-commit Hook

```bash
# Install hooks (runs before every commit)
pre-commit install

# Uninstall hooks
pre-commit uninstall
```

---

## Schema Examples

### Basic Schema

```protobuf
syntax = "proto3";

message Config {
  string name = 1;
  int32 port = 2;
  bool enabled = 3;
}
```

### With Nested Messages

```protobuf
syntax = "proto3";

message Config {
  string name = 1;
  DatabaseConfig database = 2;

  message DatabaseConfig {
    string host = 1;
    int32 port = 2;
    string name = 3;
  }
}
```

### With Repeated Fields

```protobuf
syntax = "proto3";

message Config {
  string name = 1;
  repeated string tags = 2;
  repeated int32 ports = 3;
}
```

### With Default Values

```protobuf
syntax = "proto3";

message Config {
  string name = 1;
  int32 port = 2;
  string environment = 3 [default = "dev"];
  bool debug = 4 [default = false];
}
```

### With Enums

```protobuf
syntax = "proto3";

message Config {
  string name = 1;
  Environment env = 2;

  enum Environment {
    DEV = 0;
    STAGING = 1;
    PROD = 2;
  }
}
```

---

## Validation Rules

### Type Validation

```yaml
# Schema: int32 port = 1;
port: 8080        # ✅ Valid
port: "8080"      # ❌ Expected int32, got string
port: 3.14        # ❌ Expected int32, got float
```

### Required Fields

```yaml
# Schema: string name = 1;  # No default = required
name: "service"   # ✅ Valid
# name missing     # ❌ Required field missing
```

### Optional Fields (with defaults)

```yaml
# Schema: string env = 2 [default = "dev"];
env: "prod"       # ✅ Valid
# env missing      # ✅ Valid (uses default "dev")
```

### Nested Messages

```yaml
# Schema:
#   message DatabaseConfig {
#     string host = 1;
#     int32 port = 2;
#   }

database:
  host: localhost  # ✅ Valid
  port: 5432       # ✅ Valid

database: "not-an-object"  # ❌ Expected message, got string
```

### Repeated Fields

```yaml
# Schema: repeated string tags = 1;
tags:
  - web           # ✅ Valid
  - api           # ✅ Valid

tags: "web"       # ❌ Expected array, got string
```

### Enums

```yaml
# Schema:
#   enum Environment {
#     DEV = 0;
#     PROD = 1;
#   }

env: DEV          # ✅ Valid
env: PROD         # ✅ Valid
env: "dev"        # ❌ Expected enum, got string
env: STAGING      # ❌ Invalid enum value
```

---

## Troubleshooting

### "protoc compiler not found"

```bash
# Ubuntu/Debian
sudo apt-get install protobuf-compiler

# macOS
brew install protobuf

# Verify installation
protoc --version
```

### "Could not find matching schema"

**Cause**: Config file doesn't follow directory convention

**Fix**:
```bash
# Ensure structure is:
projects/
  <project>/
    configs/<file>.yaml  # Your config here
    schemas/<file>.proto # Schema here
```

### "Message type 'Config' not found"

**Cause**: Proto file doesn't have a message named `Config`

**Solutions**:

1. Rename your message to `Config`:
```protobuf
message Config {  # Must be named "Config"
  string name = 1;
}
```

2. Or customize the message type in `validate_config.py`:
```python
errors = validator.validate_config(
    config_path,
    str(schema_path),
    message_type="YourMessageName",  # Change this
)
```

### Validation is slow

**First run**: ~500ms (schema compilation)
**Subsequent runs**: ~50ms (cached descriptors)

If still slow, check:
```bash
# Are you validating many files?
find projects -name "*.yaml" -o -name "*.json" | wc -l

# Is protoc slow?
time protoc --descriptor_set_out=/dev/null projects/*/schemas/*.proto
```

### "Validation error: Field number X has already been used"

**Cause**: Duplicate field numbers in proto file

**Fix**:
```protobuf
message Config {
  string name = 1;
  string name = 1;  # ❌ Duplicate!
}

# Should be:
message Config {
  string name = 1;
  string display_name = 2;  # ✅ Different number
}
```

### Config validates but app fails

**Cause**: App expects different field names or types

**Debug**:
```bash
# Check what the app expects
grep -r "port" your-app-code/

# Check what config provides
cat projects/*/configs/*.yaml

# Compare with proto schema
cat projects/*/schemas/*.proto
```

### Hook runs but doesn't catch errors

**Check if hook is installed**:
```bash
pre-commit hooks --list
# Should show: validate-configs
```

**Run manually**:
```bash
# Should show errors if present
pre-commit run validate-configs --all-files
```

**Check file permissions**:
```bash
ls -la hooks/validate_config.py
# Should be executable (rwxr-xr-x)
chmod +x hooks/validate_config.py
```

---

## Performance Tips

### 1. Use Parallel Validation

Already enabled by default (`max_workers=4`).

### 2. Cache Schema Descriptors

Already implemented - schemas cached after first load.

### 3. Validate Only Staged Files

The hook only validates files you're about to commit, not all files.

### 4. Use .gitignore

Add test files to `.gitignore`:
```
# Test configs (not validated)
*-test.yaml
*-invalid.yaml
```

---

## Advanced Usage

### Custom Message Type

```python
# In validate_config.py, change:
message_type="Config"  # Default
# To:
message_type="ApiConfig"  # Custom
```

### Multiple Schemas per Project

```
projects/
  my-service/
    schemas/
      config.proto     # Main config
      database.proto   # Database config
    configs/
      service.yaml     # Uses config.proto
      db.yaml          # Uses database.proto
```

### Explicit Schema Mapping

Add comment to config file:
```yaml
# schema: schemas/database.proto
# message_type: DatabaseConfig

host: localhost
port: 5432
```

Then extend `schema_detector.py` to parse these comments.

---

## Quick Commands Reference

```bash
# Install
pre-commit install

# Validate all
pre-commit run validate-configs --all-files

# Validate specific files
python hooks/validate_config.py path/to/file.yaml

# Test installation
./test.sh

# Check protoc
protoc --version

# List hooks
pre-commit hooks --list

# Uninstall
pre-commit uninstall
```

---

## Further Reading

- [Why Protobuf Validation?](WHY_PROTOBUF_VALIDATION.md) - Detailed explanation
- [README.md](../README.md) - Main documentation
- [Protobuf Language Guide](https://protobuf.dev/programming-guides/proto3/) - Official docs

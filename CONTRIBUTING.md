# Contributing to Protobuf Validations

Thank you for your interest in contributing! This document provides guidelines for contributing to the project.

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [Development Workflow](#development-workflow)
- [Coding Standards](#coding-standards)
- [Testing](#testing)
- [Documentation](#documentation)
- [Submitting Changes](#submitting-changes)

## Code of Conduct

- Be respectful and inclusive
- Provide constructive feedback
- Focus on what is best for the community
- Show empathy towards other community members

## Getting Started

### Prerequisites

1. **Install protoc** (protobuf compiler):
   ```bash
   # Ubuntu/Debian
   sudo apt-get install protobuf-compiler

   # macOS
   brew install protobuf
   ```

2. **Install Python dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Install pre-commit** (for development):
   ```bash
   pip install pre-commit
   pre-commit install
   ```

### Setting Up Development Environment

```bash
# Clone the repository
git clone https://github.com/johnthotekat/protobuf-validations.git
cd protobuf-validations

# Install dependencies
pip install -r requirements.txt

# Run tests to verify setup
./test.sh
```

## Development Workflow

### 1. Fork and Branch

1. Fork the repository on GitHub
2. Create a feature branch:
   ```bash
   git checkout -b feature/your-feature-name
   # or
   git checkout -b fix/your-bug-fix
   ```

### 2. Make Your Changes

- Make clear, focused commits
- Write descriptive commit messages
- Follow coding standards (see below)

### 3. Test Your Changes

```bash
# Run the test script
./test.sh

# Run validation on all files
python hooks/validate_config.py projects/*/configs/*
```

### 4. Update Documentation

- Update README.md if you change user-facing behavior
- Update relevant documentation in docs/
- Add docstrings to new functions

### 5. Submit a Pull Request

1. Push to your fork:
   ```bash
   git push origin feature/your-feature-name
   ```

2. Create a pull request on GitHub
3. Fill out the PR template
4. Wait for review

## Coding Standards

### Python Code

- Follow **PEP 8** style guide
- Use **type hints** for function signatures
- Add **docstrings** to all functions and classes
- Keep functions **focused and small**
- Use **descriptive variable names**

#### Example

```python
def validate_config(
    config_path: str,
    schema_path: str,
    message_type: str = "Config",
) -> list[str]:
    """Validate a config file against a protobuf schema.

    Args:
        config_path: Path to config file (JSON or YAML)
        schema_path: Path to .proto schema file
        message_type: Name of the message type in the schema

    Returns:
        List of error messages (empty if valid)

    Raises:
        ProtoValidationError: If validation cannot be performed
    """
    # Implementation here
    pass
```

### Protobuf Schemas

- Use **proto3** syntax
- Follow **protobuf style guide**
- Use **descriptive field names**
- Add **comments** for complex fields

#### Example

```protobuf
syntax = "proto3";

package myproject;

// Configuration for the service
message Config {
  // Service name (e.g., "user-service")
  string name = 1;

  // Port number (1-65535)
  uint32 port = 2;

  // List of enabled features
  repeated string features = 3;
}
```

### Commit Messages

Follow the **Conventional Commits** specification:

```
<type>(<scope>): <description>

[optional body]

[optional footer]
```

**Types**: `feat`, `fix`, `docs`, `style`, `refactor`, `test`, `chore`

**Examples**:
```
feat(validator): add support for enum validation

fix(schema-detector): handle nested configs correctly

docs(readme): update installation instructions

refactor(validator): extract schema loading to separate method
```

## Testing

### Writing Tests

1. Add sample configs to `projects/*/configs/`
2. Add corresponding schemas to `projects/*/schemas/`
3. Test both valid and invalid cases
4. Update test.sh if needed

### Test Coverage

- Test **happy path** (valid configs)
- Test **error cases** (invalid configs, missing schemas)
- Test **edge cases** (empty files, malformed YAML/JSON)
- Test **schema detection** (different directory structures)

### Running Tests

```bash
# Run all tests
./test.sh

# Test specific validation
python hooks/validate_config.py projects/project-a/configs/valid.yaml

# Test schema detection
python -c "
from hooks.schema_detector import SchemaDetector
detector = SchemaDetector()
print(detector.detect_schema('projects/project-a/configs/valid.yaml'))
"
```

## Documentation

### When to Update Documentation

Update documentation when you:
- Add new features
- Change existing behavior
- Fix bugs
- Update dependencies
- Change configuration options

### Documentation Files

- **README.md**: Main documentation, quick start
- **docs/WHY_PROTOBUF_VALIDATION.md**: Advantages and comparisons
- **docs/ARCHITECTURE.md**: System design and implementation
- **docs/QUICK_REFERENCE.md**: Common tasks and reference
- **CONTRIBUTING.md**: This file

### Writing Style

- Be **clear and concise**
- Use **examples** for complex concepts
- Include **code snippets** where helpful
- Use **tables** for comparisons
- Add **diagrams** for architecture (if needed)

## Submitting Changes

### Pull Request Checklist

Before submitting, ensure:

- [ ] Code follows coding standards
- [ ] Tests pass (`./test.sh`)
- [ ] Documentation is updated
- [ ] Commit messages are clear
- [ ] PR description explains the change
- [ ] No merge conflicts

### Pull Request Template

```markdown
## Description
Brief description of the change

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Breaking change
- [ ] Documentation update

## Testing
How was this tested?

## Checklist
- [ ] Tests pass
- [ ] Documentation updated
- [ ] No breaking changes (or documented)
```

## Getting Help

- **Issues**: Report bugs or request features
- **Discussions**: Ask questions or share ideas
- **Documentation**: Check docs/ folder

## License

By contributing, you agree that your contributions will be licensed under the **MIT License**.

---

Thank you for contributing! 🎉

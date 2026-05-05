#!/bin/bash
# Test script for config validation pre-commit hook
# Run this after installing protoc to verify the setup

set -e

echo "=== Testing Config Validation Pre-commit Hook ==="
echo ""

# Check if protoc is installed
if ! command -v protoc &> /dev/null; then
    echo "❌ protoc not found. Please install:"
    echo "   Ubuntu/Debian: sudo apt-get install protobuf-compiler"
    echo "   macOS: brew install protobuf"
    echo ""
    exit 1
fi

echo "✓ protoc found: $(protoc --version)"
echo ""

# Install dependencies
echo "Installing Python dependencies..."
pip install -q -r requirements.txt
echo "✓ Dependencies installed"
echo ""

# Test valid config
echo "Testing valid YAML config..."
python3 hooks/validate_config.py projects/project-a/configs/valid.yaml
echo ""

# Test valid JSON config
echo "Testing valid JSON config..."
python3 hooks/validate_config.py projects/project-a/configs/valid.json
echo ""

# Test invalid config (should fail)
echo "Testing invalid config (should fail)..."
if python3 hooks/validate_config.py projects/project-a/configs/invalid.yaml 2>&1 | grep -q "Validation failed"; then
    echo "✓ Invalid config correctly rejected"
else
    echo "❌ Invalid config was not rejected"
    exit 1
fi
echo ""

# Test schema detection
echo "Testing schema detection..."
python3 -c "
from hooks.schema_detector import SchemaDetector
detector = SchemaDetector()
result = detector.detect_schema('projects/project-a/configs/valid.yaml')
if result:
    print(f'✓ Schema detected: {result}')
else:
    print('❌ Schema detection failed')
    exit(1)
"
echo ""

echo "=== All Tests Passed! ==="
echo ""
echo "To use the pre-commit hook:"
echo "  1. Run: pre-commit install"
echo "  2. Make changes to config files"
echo "  3. Commit: git commit -m 'your message'"

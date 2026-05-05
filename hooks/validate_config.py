#!/usr/bin/env python3
"""Pre-commit hook for validating config files against protobuf schemas.

This script is called by pre-commit for each commit. It validates all changed
config files against their corresponding protobuf schemas.
"""

import argparse
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from schema_detector import SchemaDetector
from proto_validator import ProtoValidator, ProtoValidationError, check_protoc_installed


def get_staged_files() -> list[str]:
    """Get list of staged files in git.

    Returns:
        List of file paths relative to git root
    """
    try:
        result = subprocess.run(
            ["git", "diff", "--cached", "--name-only", "--diff-filter=ACM"],
            capture_output=True,
            text=True,
            check=True,
        )
        return [line.strip() for line in result.stdout.splitlines() if line.strip()]
    except subprocess.CalledProcessError as e:
        print(f"Error getting staged files: {e}", file=sys.stderr)
        return []


def get_git_root() -> Path:
    """Get the git repository root directory.

    Returns:
        Path to git root
    """
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
            check=True,
        )
        return Path(result.stdout.strip())
    except subprocess.CalledProcessError:
        return Path.cwd()


def validate_single_file(
    config_path: str, detector: SchemaDetector, validator: ProtoValidator
) -> tuple[str, list[str]]:
    """Validate a single config file.

    Args:
        config_path: Path to config file
        detector: SchemaDetector instance
        validator: ProtoValidator instance

    Returns:
        Tuple of (config_path, errors)
    """
    try:
        # Detect schema
        result = detector.detect_schema(config_path)

        if not result:
            return (config_path, ["Could not find matching schema"])

        project_name, schema_path = result

        # Validate config
        errors = validator.validate_config(
            config_path,
            str(schema_path),
            message_type="Config",  # Default message type
        )

        return (config_path, errors)

    except ProtoValidationError as e:
        return (config_path, [str(e)])
    except Exception as e:
        return (config_path, [f"Unexpected error: {str(e)}"])


def main():
    """Main entry point for pre-commit hook."""
    parser = argparse.ArgumentParser(
        description="Validate config files against protobuf schemas"
    )
    parser.add_argument(
        "filenames",
        nargs="*",
        help="Config files to validate (if not provided, validates staged files)",
    )
    parser.add_argument(
        "--message-type",
        default="Config",
        help="Protobuf message type name (default: Config)",
    )
    args = parser.parse_args()

    # Check if protoc is installed
    if not check_protoc_installed():
        print(
            "Error: protoc compiler not found. Please install protobuf compiler:",
            file=sys.stderr,
        )
        print("  - Ubuntu/Debian: apt-get install protobuf-compiler", file=sys.stderr)
        print("  - macOS: brew install protobuf", file=sys.stderr)
        print("  - Or visit: https://grpc.io/docs/protoc-installation/", file=sys.stderr)
        return 1

    # Get files to validate
    if args.filenames:
        config_files = args.filenames
    else:
        config_files = get_staged_files()

    if not config_files:
        return 0

    # Get git root
    git_root = get_git_root()

    # Initialize detector and validator
    detector = SchemaDetector(repo_root=git_root)
    validator = ProtoValidator()

    # Filter for config files
    config_files = [f for f in config_files if detector.is_config_file(f)]

    if not config_files:
        return 0

    # Validate files in parallel
    all_errors = {}
    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = {
            executor.submit(validate_single_file, f, detector, validator): f
            for f in config_files
        }

        for future in as_completed(futures):
            config_path, errors = future.result()
            if errors:
                all_errors[config_path] = errors

    # Report results
    if all_errors:
        print("Config validation failed:", file=sys.stderr)
        print()

        for config_path, errors in sorted(all_errors.items()):
            print(f"  {config_path}:", file=sys.stderr)
            for error in errors:
                print(f"    - {error}", file=sys.stderr)
            print()

        print(
            f"Please fix the errors above before committing.",
            file=sys.stderr,
        )
        return 1

    print(f"✓ All {len(config_files)} config file(s) validated successfully")
    return 0


if __name__ == "__main__":
    sys.exit(main())

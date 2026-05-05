"""Protobuf validation for configuration files.

Validates JSON and YAML configs against protobuf schemas using descriptor pools.
"""

import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Optional

import yaml
from google.protobuf import descriptor_pool, json_format, message
from google.protobuf.descriptor import Descriptor
from google.protobuf.message_factory import MessageFactory


class ProtoValidationError(Exception):
    """Raised when protobuf validation fails."""

    def __init__(self, file_path: str, message: str):
        self.file_path = file_path
        self.message = message
        super().__init__(f"{file_path}: {message}")


class ProtoValidator:
    """Validates config files against protobuf schemas."""

    def __init__(self):
        """Initialize validator with descriptor pool and message factory."""
        self.descriptor_pool = descriptor_pool.DescriptorPool()
        self.message_factory = MessageFactory(self.descriptor_pool)
        self._loaded_schemas: dict[str, Descriptor] = {}

    def load_schema(self, schema_path: str, message_type: str = "Config") -> Descriptor:
        """Load a protobuf schema from a .proto file.

        Args:
            schema_path: Path to .proto file
            message_type: Name of the message type in the schema (default: "Config")

        Returns:
            Descriptor for the message type

        Raises:
            ProtoValidationError: If schema cannot be loaded
        """
        schema_path = str(schema_path)

        # Check cache
        cache_key = f"{schema_path}:{message_type}"
        if cache_key in self._loaded_schemas:
            return self._loaded_schemas[cache_key]

        try:
            # Import protoc module
            from google.protobuf import compiler

            # Read proto file
            proto_file = Path(schema_path)
            if not proto_file.exists():
                raise ProtoValidationError(
                    schema_path, f"Schema file not found: {schema_path}"
                )

            proto_content = proto_file.read_text()

            # Extract package name from proto file
            package_name = None
            for line in proto_content.split('\n'):
                line = line.strip()
                if line.startswith('package '):
                    # Extract package name (e.g., "package mypackage;")
                    package_name = line.replace('package ', '').replace(';', '').strip()
                    break

            # Compile proto to descriptor
            # Note: This requires protoc to be installed
            # Alternative: Use protoc subprocess to generate descriptor
            import tempfile

            with tempfile.NamedTemporaryFile(
                mode="wb", suffix=".pb", delete=False
            ) as f:
                descriptor_file = f.name

            try:
                # Use protoc to compile proto to descriptor set
                result = subprocess.run(
                    [
                        "protoc",
                        "--include_imports",
                        "--descriptor_set_out",
                        descriptor_file,
                        str(proto_file),
                    ],
                    capture_output=True,
                    text=True,
                )

                if result.returncode != 0:
                    raise ProtoValidationError(
                        schema_path,
                        f"Failed to compile schema: {result.stderr}",
                    )

                # Read descriptor
                with open(descriptor_file, "rb") as f:
                    descriptor_data = f.read()

                # Add to descriptor pool
                self.descriptor_pool.Add(descriptor_data)

                # Get message descriptor - try multiple lookup strategies
                message_descriptor = None

                # Strategy 1: Try with package name (if found)
                if package_name:
                    message_descriptor = self.descriptor_pool.FindMessageTypeByName(
                        f"{package_name}.{message_type}"
                    )

                # Strategy 2: Try with proto file stem
                if not message_descriptor:
                    message_descriptor = self.descriptor_pool.FindMessageTypeByName(
                        f"{proto_file.stem}.{message_type}"
                    )

                # Strategy 3: Try with just message type (no prefix)
                if not message_descriptor:
                    message_descriptor = self.descriptor_pool.FindMessageTypeByName(
                        message_type
                    )

                if not message_descriptor:
                    raise ProtoValidationError(
                        schema_path,
                        f"Message type '{message_type}' not found in schema (tried: {package_name + '.' if package_name else ''}{proto_file.stem}.{message_type}, {proto_file.stem}.{message_type}, {message_type})",
                    )

                self._loaded_schemas[cache_key] = message_descriptor
                return message_descriptor

            finally:
                # Cleanup temp file
                try:
                    Path(descriptor_file).unlink()
                except:
                    pass

        except ProtoValidationError:
            raise
        except Exception as e:
            raise ProtoValidationError(
                schema_path, f"Error loading schema: {str(e)}"
            )

    def validate_config(
        self,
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
        config_path = Path(config_path)

        # Load schema
        message_descriptor = self.load_schema(schema_path, message_type)

        # Parse config file
        try:
            if config_path.suffix.lower() == ".json":
                with open(config_path) as f:
                    config_data = json.load(f)
            elif config_path.suffix.lower() in {".yaml", ".yml"}:
                with open(config_path) as f:
                    config_data = yaml.safe_load(f)
            else:
                return [f"Unsupported file extension: {config_path.suffix}"]

            if not isinstance(config_data, dict):
                return [f"Config must be an object/dict, got {type(config_data).__name__}"]

        except json.JSONDecodeError as e:
            return [f"Invalid JSON: {e.msg} at line {e.lineno} column {e.colno}"]
        except yaml.YAMLError as e:
            return [f"Invalid YAML: {str(e)}"]
        except Exception as e:
            return [f"Error reading config: {str(e)}"]

        # Validate against schema
        errors = []
        try:
            # Create message from descriptor
            msg = message.GetMessageClass(message_descriptor)()

            # Parse JSON into message
            json_format.Parse(json.dumps(config_data), msg)

            # Validation successful
            return []

        except json_format.ParseError as e:
            errors.append(f"Validation error: {str(e)}")
        except Exception as e:
            errors.append(f"Unexpected error: {str(e)}")

        return errors

    def validate_configs(
        self, configs: list[tuple[str, str, str]]
    ) -> dict[str, list[str]]:
        """Validate multiple config files.

        Args:
            configs: List of (config_path, schema_path, message_type) tuples

        Returns:
            Dictionary mapping config paths to lists of errors
        """
        results: dict[str, list[str]] = defaultdict(list)

        for config_path, schema_path, message_type in configs:
            try:
                errors = self.validate_config(config_path, schema_path, message_type)
                if errors:
                    results[config_path] = errors
            except ProtoValidationError as e:
                results[config_path] = [str(e)]
            except Exception as e:
                results[config_path] = [f"Validation failed: {str(e)}"]

        return results


def check_protoc_installed() -> bool:
    """Check if protoc compiler is installed."""
    try:
        result = subprocess.run(
            ["protoc", "--version"], capture_output=True, text=True
        )
        return result.returncode == 0
    except FileNotFoundError:
        return False

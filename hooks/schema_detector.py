"""Schema detection for config files.

Maps configuration files to their protobuf schemas using convention-based discovery.
"""

import os
from pathlib import Path
from typing import Optional, Tuple


class SchemaDetector:
    """Detects which protobuf schema corresponds to a config file."""

    def __init__(self, repo_root: Optional[Path] = None):
        """Initialize detector with repository root.

        Args:
            repo_root: Path to repository root. If None, uses current directory.
        """
        self.repo_root = repo_root or Path.cwd()

    def detect_schema(self, config_path: str) -> Optional[Tuple[str, Path]]:
        """Detect the schema for a given config file.

        Args:
            config_path: Path to config file (relative to repo root or absolute)

        Returns:
            Tuple of (project_name, schema_path) if found, None otherwise

        Examples:
            >>> detector = SchemaDetector()
            >>> result = detector.detect_schema("projects/project-a/configs/service.yaml")
            >>> assert result == ("project-a", Path("projects/project-a/schemas/config.proto"))
        """
        config_path = Path(config_path)

        # Convert to absolute if relative
        if not config_path.is_absolute():
            config_path = self.repo_root / config_path

        # Normalize path
        try:
            config_path = config_path.resolve()
        except FileNotFoundError:
            # File doesn't exist yet (staged but not committed)
            config_path = config_path.absolute()

        # Check if path follows convention: .../projects/<project>/configs/...
        parts = config_path.parts
        try:
            projects_idx = parts.index("projects")
            if projects_idx + 2 >= len(parts):
                return None

            project_name = parts[projects_idx + 1]
            configs_idx = parts.index("configs", projects_idx)

            # Build schema path: <repo_root>/projects/<project>/schemas/*.proto
            project_dir = Path(*parts[:projects_idx + 2])
            schema_dir = project_dir / "schemas"

            if not schema_dir.exists():
                return None

            # Find .proto file(s) in schema directory
            proto_files = list(schema_dir.glob("*.proto"))

            if not proto_files:
                return None

            # If multiple proto files, prefer config.proto or match by name
            if len(proto_files) == 1:
                schema_path = proto_files[0]
            else:
                # Try to find config.proto first
                config_proto = schema_dir / "config.proto"
                if config_proto.exists():
                    schema_path = config_proto
                else:
                    # Use first proto file as fallback
                    schema_path = proto_files[0]

            return (project_name, schema_path)

        except (ValueError, IndexError):
            # Path doesn't follow convention
            return None

    def get_all_schemas(self) -> dict[str, list[Path]]:
        """Get all schema files grouped by project.

        Returns:
            Dictionary mapping project names to lists of schema paths

        Examples:
            >>> detector = SchemaDetector()
            >>> schemas = detector.get_all_schemas()
            >>> assert "project-a" in schemas
        """
        schemas: dict[str, list[Path]] = {}

        projects_dir = self.repo_root / "projects"
        if not projects_dir.exists():
            return schemas

        for project_dir in projects_dir.iterdir():
            if not project_dir.is_dir():
                continue

            project_name = project_dir.name
            schema_dir = project_dir / "schemas"

            if schema_dir.exists():
                proto_files = list(schema_dir.glob("*.proto"))
                if proto_files:
                    schemas[project_name] = proto_files

        return schemas

    def is_config_file(self, file_path: str) -> bool:
        """Check if a file is a config file based on extension and location.

        Args:
            file_path: Path to check

        Returns:
            True if file appears to be a config file
        """
        file_path = Path(file_path)
        extensions = {".json", ".yaml", ".yml"}

        # Must have valid extension
        if file_path.suffix.lower() not in extensions:
            return False

        # Convert to absolute if needed
        if not file_path.is_absolute():
            file_path = self.repo_root / file_path

        # Check if it's in a configs/ directory
        parts = file_path.parts
        return "configs" in parts

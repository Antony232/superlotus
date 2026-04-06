"""Project path helpers."""

from __future__ import annotations

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def project_path(*parts: str) -> Path:
    """Return an absolute path inside the project root."""
    return PROJECT_ROOT.joinpath(*parts)


def resolve_project_path(path_like: str | Path) -> Path:
    """Resolve a project-relative path without depending on cwd."""
    path = Path(path_like)
    if path.is_absolute():
        return path
    return project_path(*path.parts)

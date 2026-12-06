"""Vite production manifest loading and asset resolution."""

from __future__ import annotations

import json
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from django.conf import settings

from django_vite_kit.conf import get_config

_MANIFEST_CACHE: dict[Path, dict[str, Any]] = {}
_MANIFEST_LOCK = threading.Lock()


class ViteManifestError(RuntimeError):
    """Raised when the Vite manifest cannot be read or an entry cannot be resolved."""


@dataclass(frozen=True)
class ResolvedEntry:
    """Resolved static asset paths (relative to Django STATIC_URL) for a Vite entry."""

    js_files: list[str] = field(default_factory=list)
    css_files: list[str] = field(default_factory=list)
    preload_files: list[str] = field(default_factory=list)


def clear_manifest_cache() -> None:
    """Clear the in-memory Vite manifest cache."""
    with _MANIFEST_LOCK:
        _MANIFEST_CACHE.clear()


def get_manifest(
    manifest_path: Path | str | None = None,
    *,
    use_cache: bool | None = None,
) -> dict[str, Any]:
    """Load and return the Vite ``manifest.json`` as a dictionary."""
    path = Path(manifest_path) if manifest_path is not None else Path(get_config("DJANGO_VITE_KIT_MANIFEST_PATH"))
    should_cache = (not getattr(settings, "DEBUG", False)) if use_cache is None else use_cache

    if should_cache:
        with _MANIFEST_LOCK:
            cached = _MANIFEST_CACHE.get(path)
            if cached is not None:
                return cached

    if not path.is_file():
        raise ViteManifestError(
            f"Vite manifest not found at '{path}'. "
            "Run `python manage.py vite build` or set DJANGO_VITE_KIT_MANIFEST_PATH."
        )

    try:
        with path.open(encoding="utf-8") as fh:
            manifest = json.load(fh)
    except json.JSONDecodeError as exc:
        raise ViteManifestError(f"Invalid JSON in Vite manifest '{path}': {exc}") from exc

    if not isinstance(manifest, dict):
        raise ViteManifestError(
            f"Invalid Vite manifest '{path}': expected a JSON object at top level."
        )

    if should_cache:
        with _MANIFEST_LOCK:
            _MANIFEST_CACHE[path] = manifest

    return manifest


def _prefix_asset(asset_path: str, prefix: str) -> str:
    clean = asset_path.lstrip("/")
    if not prefix:
        return clean
    return f"{prefix}/{clean}"


def _collect_imported_assets(
    manifest: dict[str, Any],
    entry: str,
    prefix: str,
) -> tuple[list[str], list[str]]:
    visited: set[str] = set()
    css_files: list[str] = []
    preload_files: list[str] = []

    def _visit(chunk_key: str, *, is_root: bool = False) -> None:
        if chunk_key in visited:
            return
        visited.add(chunk_key)

        chunk = manifest.get(chunk_key)
        if not isinstance(chunk, dict):
            return

        for imported in chunk.get("imports", []):
            _visit(imported, is_root=False)

        if not is_root:
            chunk_file = chunk.get("file")
            if isinstance(chunk_file, str) and chunk_file and not chunk_file.lower().endswith(".css"):
                prefixed_js = _prefix_asset(chunk_file, prefix)
                if prefixed_js not in preload_files:
                    preload_files.append(prefixed_js)

        for css in chunk.get("css", []):
            prefixed = _prefix_asset(css, prefix)
            if prefixed not in css_files:
                css_files.append(prefixed)

    _visit(entry, is_root=True)
    return css_files, preload_files


def resolve_entry(
    entry: str = "index.html",
    *,
    manifest: dict[str, Any] | None = None,
    static_prefix: str | None = None,
) -> ResolvedEntry:
    """Resolve JS, CSS, and modulepreload static paths for a Vite manifest entry.

    Also walks transitive ``imports`` chunks so imported CSS and JS chunks are included.
    """
    loaded_manifest = manifest if manifest is not None else get_manifest()
    if entry not in loaded_manifest:
        raise ViteManifestError(
            f"Entry '{entry}' not found in Vite manifest. "
            f"Available entries: {', '.join(sorted(loaded_manifest.keys())) or '(none)'}"
        )

    entry_data = loaded_manifest[entry]
    if not isinstance(entry_data, dict):
        raise ViteManifestError(
            f"Invalid entry '{entry}' in Vite manifest: expected a JSON object."
        )

    prefix = (
        get_config("DJANGO_VITE_KIT_STATIC_URL_PREFIX")
        if static_prefix is None
        else static_prefix.strip("/")
    )

    css_files, preload_files = _collect_imported_assets(loaded_manifest, entry, prefix)

    js_files: list[str] = []
    entry_file = entry_data.get("file")
    if isinstance(entry_file, str) and entry_file:
        prefixed_entry = _prefix_asset(entry_file, prefix)
        if entry_file.lower().endswith(".css"):
            if prefixed_entry not in css_files:
                css_files.append(prefixed_entry)
        else:
            js_files.append(prefixed_entry)

    return ResolvedEntry(
        js_files=js_files,
        css_files=css_files,
        preload_files=preload_files,
    )

"""django-vite-kit — Django connector for Tailwind CSS v4 and modern JavaScript powered by Vite."""

from django_vite_kit.conf import get_config, is_typescript_project
from django_vite_kit.manifest import (
    ViteManifestError,
    clear_manifest_cache,
    get_manifest,
    resolve_entry,
)
from django_vite_kit.npm import NpmManager, NpmPackageSpec, parse_npm_package_spec
from django_vite_kit.presets import PRESETS, PresetDefinition, get_preset, list_presets
from django_vite_kit.registry import register_package, register_preset, unregister_item

__version__ = "0.2.0"

__all__ = [
    "PRESETS",
    "NpmManager",
    "NpmPackageSpec",
    "PresetDefinition",
    "ViteManifestError",
    "__version__",
    "clear_manifest_cache",
    "get_config",
    "get_manifest",
    "get_preset",
    "is_typescript_project",
    "list_presets",
    "parse_npm_package_spec",
    "register_package",
    "register_preset",
    "resolve_entry",
    "unregister_item",
]

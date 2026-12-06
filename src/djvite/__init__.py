"""djvite — Django connector for Tailwind CSS v4 and modern JavaScript powered by Vite."""

from djvite.conf import get_config, is_typescript_project
from djvite.manifest import ViteManifestError, clear_manifest_cache, get_manifest, resolve_entry
from djvite.npm import NpmManager, NpmPackageSpec, parse_npm_package_spec
from djvite.presets import PRESETS, PresetDefinition, get_preset, list_presets
from djvite.registry import register_package, register_preset, unregister_item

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
